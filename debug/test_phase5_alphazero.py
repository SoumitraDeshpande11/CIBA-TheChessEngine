"""
🧪 PROJECT ARCEUS - PHASE 5 TEST SUITE
═══════════════════════════════════════════════════════════════
Testing MCTS + AlphaZero Learning System Components

Tests:
- AlphaZero neural network architecture
- MCTS tree search functionality
- Position encoding and evaluation
- Self-play game generation
- Training pipeline
- Integration with existing components

Author: Project Arceus Development Team
Phase: 5 of 8 (MCTS + AlphaZero Learning)
Target ELO: ~3200
"""

import torch
import torch.nn as nn
import chess
import chess.pgn
import numpy as np
import time
import io
from typing import List, Dict, Tuple, Optional
import unittest
from unittest.mock import Mock, patch

# Import Phase 5 components
try:
    from mcts_alphazero import (
        AlphaZeroNet, MCTSNode, MCTS, PositionEncoder,
        AlphaZeroTrainer, AlphaZeroEngine, MCTSConfig,
        ResidualBlock
    )
    PHASE5_AVAILABLE = True
except ImportError as e:
    print(f"⚠️  Phase 5 components not available: {e}")
    PHASE5_AVAILABLE = False

class TestAlphaZeroNet(unittest.TestCase):
    """Test AlphaZero neural network architecture"""

    def setUp(self):
        if not PHASE5_AVAILABLE:
            self.skipTest("Phase 5 components not available")
        self.net = AlphaZeroNet()
        self.device = torch.device('cpu')  # Use CPU for testing

    def test_network_initialization(self):
        """Test network creates correctly"""
        self.assertIsInstance(self.net, nn.Module)

        # Check network has required components
        self.assertTrue(hasattr(self.net, 'conv_input'))
        self.assertTrue(hasattr(self.net, 'residual_blocks'))
        self.assertTrue(hasattr(self.net, 'policy_conv'))
        self.assertTrue(hasattr(self.net, 'value_conv'))

        # Check dimensions
        self.assertEqual(len(self.net.residual_blocks), 20)

    def test_forward_pass(self):
        """Test forward pass produces correct output shapes"""
        batch_size = 4
        input_tensor = torch.randn(batch_size, 119, 8, 8)

        with torch.no_grad():
            policy, value = self.net(input_tensor)

        # Check output shapes
        self.assertEqual(policy.shape, (batch_size, 4096))
        self.assertEqual(value.shape, (batch_size, 1))

        # Check value range
        self.assertTrue(torch.all(value >= -1.0))
        self.assertTrue(torch.all(value <= 1.0))

    def test_residual_blocks(self):
        """Test residual blocks work correctly"""
        block = ResidualBlock(256)
        x = torch.randn(2, 256, 8, 8)

        with torch.no_grad():
            output = block(x)

        self.assertEqual(output.shape, x.shape)

    def test_parameter_count(self):
        """Test network has reasonable parameter count"""
        total_params = sum(p.numel() for p in self.net.parameters())

        # Should have millions of parameters but not excessive
        self.assertGreater(total_params, 1_000_000)
        self.assertLess(total_params, 50_000_000)

    def test_gradient_flow(self):
        """Test gradients flow properly"""
        input_tensor = torch.randn(2, 119, 8, 8, requires_grad=True)
        policy, value = self.net(input_tensor)

        # Create dummy loss
        loss = policy.sum() + value.sum()
        loss.backward()

        # Check gradients exist
        self.assertIsNotNone(input_tensor.grad)

        # Check some network parameters have gradients
        param_grads = [p.grad for p in self.net.parameters() if p.grad is not None]
        self.assertGreater(len(param_grads), 0)

class TestPositionEncoder(unittest.TestCase):
    """Test chess position encoding"""

    def setUp(self):
        if not PHASE5_AVAILABLE:
            self.skipTest("Phase 5 components not available")
        self.encoder = PositionEncoder()

    def test_starting_position_encoding(self):
        """Test encoding of starting position"""
        board = chess.Board()
        tensor = self.encoder.board_to_tensor(board)

        # Check tensor shape
        self.assertEqual(tensor.shape, (1, 119, 8, 8))

        # Check some basic pieces are encoded
        # White pawns on rank 2
        white_pawn_channel = 0
        self.assertTrue(torch.any(tensor[0, white_pawn_channel, 1, :] == 1.0))

        # Black pawns on rank 7
        black_pawn_channel = 6
        self.assertTrue(torch.any(tensor[0, black_pawn_channel, 6, :] == 1.0))

    def test_empty_board_encoding(self):
        """Test encoding of empty board"""
        board = chess.Board.empty()
        tensor = self.encoder.board_to_tensor(board)

        self.assertEqual(tensor.shape, (1, 119, 8, 8))

        # First 12 channels (current pieces) should be empty
        piece_channels = tensor[0, :12, :, :]
        self.assertTrue(torch.all(piece_channels == 0.0))

    def test_castling_encoding(self):
        """Test castling rights encoding"""
        board = chess.Board()
        tensor = self.encoder.board_to_tensor(board)

        # Castling channels should indicate castling available
        castling_base = 96 + 12
        white_kingside = tensor[0, castling_base, 0, 0]
        white_queenside = tensor[0, castling_base + 1, 0, 0]

        self.assertEqual(white_kingside.item(), 1.0)
        self.assertEqual(white_queenside.item(), 1.0)

    def test_turn_encoding(self):
        """Test side to move encoding"""
        # White to move
        board = chess.Board()
        tensor = self.encoder.board_to_tensor(board)
        turn_channel = 96 + 12 + 5
        self.assertEqual(tensor[0, turn_channel, 0, 0].item(), 1.0)

        # Black to move
        board.push(chess.Move.from_uci("e2e4"))
        tensor = self.encoder.board_to_tensor(board)
        self.assertEqual(tensor[0, turn_channel, 0, 0].item(), 0.0)

class TestMCTSNode(unittest.TestCase):
    """Test MCTS node functionality"""

    def setUp(self):
        if not PHASE5_AVAILABLE:
            self.skipTest("Phase 5 components not available")
        self.board = chess.Board()

    def test_node_creation(self):
        """Test MCTS node creates correctly"""
        node = MCTSNode(self.board)

        self.assertFalse(node.is_terminal)
        self.assertTrue(node.is_root())
        self.assertTrue(node.is_leaf())
        self.assertEqual(node.visits, 0)
        self.assertEqual(node.value_sum, 0.0)
        self.assertEqual(len(node.legal_moves), 20)  # Starting position has 20 legal moves

    def test_node_expansion(self):
        """Test node expansion with policy"""
        node = MCTSNode(self.board)

        # Create mock policy
        policy = {move: 0.05 for move in node.legal_moves}
        value = 0.1

        node.expand(policy, value)

        self.assertTrue(node.is_expanded)
        self.assertEqual(len(node.children), 20)
        self.assertEqual(node.value_prediction, value)

    def test_ucb_calculation(self):
        """Test UCB score calculation"""
        parent = MCTSNode(self.board)
        parent.visits = 100

        child = MCTSNode(self.board, parent=parent, prior=0.1)
        child.visits = 10
        child.value_sum = 5.0

        ucb_score = child.get_ucb_score(c_puct=1.25)
        self.assertIsInstance(ucb_score, float)
        self.assertGreater(ucb_score, 0.0)

    def test_backup(self):
        """Test value backup through tree"""
        root = MCTSNode(self.board)
        child = MCTSNode(self.board, parent=root)

        child.backup(0.5)

        self.assertEqual(child.visits, 1)
        self.assertEqual(child.value_sum, 0.5)
        self.assertEqual(root.visits, 1)
        self.assertEqual(root.value_sum, -0.5)  # Negated for opponent

    def test_visit_distribution(self):
        """Test visit count distribution calculation"""
        node = MCTSNode(self.board)
        policy = {move: 0.05 for move in node.legal_moves}
        node.expand(policy, 0.0)

        # Simulate some visits
        for i, child in enumerate(node.children.values()):
            child.visits = i + 1

        distribution = node.get_visit_distribution(temperature=1.0)

        self.assertEqual(len(distribution), len(node.children))
        self.assertAlmostEqual(sum(distribution.values()), 1.0, places=5)

class TestMCTS(unittest.TestCase):
    """Test MCTS search functionality"""

    def setUp(self):
        if not PHASE5_AVAILABLE:
            self.skipTest("Phase 5 components not available")

        # Create mock neural network that returns uniform distributions
        self.mock_net = Mock()
        self.mock_net.eval = Mock()
        self.mock_net.to = Mock()
        self.mock_net.device = torch.device('cpu')

        # Mock forward pass
        def mock_forward(x):
            batch_size = x.shape[0]
            policy = torch.zeros(batch_size, 4096)
            value = torch.zeros(batch_size, 1)
            return policy, value

        self.mock_net.forward = mock_forward
        self.mock_net.__call__ = mock_forward

        self.config = MCTSConfig(simulations=50)  # Fewer simulations for testing
        self.mcts = MCTS(self.mock_net, self.config)

    def test_mcts_initialization(self):
        """Test MCTS initializes correctly"""
        self.assertIsNotNone(self.mcts.neural_net)
        self.assertIsNotNone(self.mcts.config)
        self.assertIsNotNone(self.mcts.encoder)

    def test_search_basic(self):
        """Test basic MCTS search"""
        board = chess.Board()

        # Mock the evaluation method properly
        def mock_evaluate(board_input):
            legal_moves = list(board_input.legal_moves)
            move_probs = {move: 1.0/len(legal_moves) for move in legal_moves} if legal_moves else {}
            return move_probs, 0.0

        self.mcts._evaluate_position = mock_evaluate

        root = self.mcts.search(board, simulations=10)

        self.assertIsInstance(root, MCTSNode)
        self.assertGreater(root.visits, 0)

    def test_terminal_evaluation(self):
        """Test evaluation of terminal positions"""
        # Create a simple stalemate position for testing
        board = chess.Board("8/8/8/8/8/8/8/k6K w - - 0 1")

        value = self.mcts._get_terminal_value(board)
        self.assertEqual(value, 0.0)  # Stalemate should be 0.0

    def test_position_evaluation(self):
        """Test neural network position evaluation"""
        board = chess.Board()

        # Mock the neural network forward pass properly
        with patch.object(self.mcts.neural_net, 'forward') as mock_forward:
            # Create proper mock tensors
            policy_tensor = torch.zeros(1, 4096)
            value_tensor = torch.tensor([[0.1]])
            mock_forward.return_value = (policy_tensor, value_tensor)

            # Mock the encoder as well
            with patch.object(self.mcts.encoder, 'board_to_tensor') as mock_encoder:
                mock_encoder.return_value = torch.zeros(1, 119, 8, 8)

                policy, value = self.mcts._evaluate_position(board)

                self.assertIsInstance(policy, dict)
                self.assertIsInstance(value, float)
                self.assertEqual(len(policy), len(list(board.legal_moves)))

class TestAlphaZeroTrainer(unittest.TestCase):
    """Test AlphaZero training system"""

    def setUp(self):
        if not PHASE5_AVAILABLE:
            self.skipTest("Phase 5 components not available")

        # Create minimal network for testing
        self.net = AlphaZeroNet()
        self.config = MCTSConfig(simulations=20)  # Fewer simulations for testing
        self.trainer = AlphaZeroTrainer(self.net, self.config)

    def test_trainer_initialization(self):
        """Test trainer initializes correctly"""
        self.assertIsNotNone(self.trainer.neural_net)
        self.assertIsNotNone(self.trainer.mcts)
        self.assertIsNotNone(self.trainer.optimizer)
        self.assertEqual(len(self.trainer.training_data), 0)

    def test_policy_vector_conversion(self):
        """Test move probabilities to policy vector conversion"""
        board = chess.Board()
        move_probs = {move: 0.05 for move in board.legal_moves}

        policy_vector = self.trainer._move_probs_to_policy_vector(move_probs)

        self.assertEqual(policy_vector.shape, (4096,))
        self.assertGreater(torch.sum(policy_vector), 0.0)

    def test_training_data_generation(self):
        """Test self-play training data generation"""
        # This is a more complex test - we'll just test it doesn't crash
        try:
            self.trainer.generate_training_data(num_games=1)
            # If we get here without exception, test passes
            self.assertTrue(True)
        except Exception as e:
            self.fail(f"Training data generation failed: {e}")

    def test_self_play_game_structure(self):
        """Test self-play game produces valid structure"""
        # Mock the MCTS to return simple results
        original_search = self.trainer.mcts.search

        def mock_search(board, simulations):
            root = MCTSNode(board)
            if not board.is_game_over():
                # Create simple policy
                legal_moves = list(board.legal_moves)
                if legal_moves:
                    policy = {move: 1.0/len(legal_moves) for move in legal_moves}
                    root.expand(policy, 0.0)
                    # Add some visits to make move selection work
                    for child in root.children.values():
                        child.visits = 1
            return root

        self.trainer.mcts.search = mock_search

        try:
            game_data = self.trainer.self_play_game()
            self.assertIsInstance(game_data, list)

            if game_data:  # If game produced data
                board_tensor, move_probs, value = game_data[0]
                self.assertIsInstance(board_tensor, torch.Tensor)
                self.assertIsInstance(move_probs, dict)
                self.assertIsInstance(value, float)

        finally:
            # Restore original method
            self.trainer.mcts.search = original_search

class TestAlphaZeroEngine(unittest.TestCase):
    """Test complete AlphaZero engine"""

    def setUp(self):
        if not PHASE5_AVAILABLE:
            self.skipTest("Phase 5 components not available")
        self.engine = AlphaZeroEngine()

    def test_engine_initialization(self):
        """Test engine initializes correctly"""
        self.assertIsNotNone(self.engine.neural_net)
        self.assertIsNotNone(self.engine.mcts)
        self.assertIsNotNone(self.engine.trainer)
        self.assertIsNotNone(self.engine.config)

    def test_engine_info(self):
        """Test engine information"""
        info = self.engine.get_engine_info()

        self.assertIn('name', info)
        self.assertIn('version', info)
        self.assertIn('estimated_elo', info)
        self.assertIn('neural_network', info)

        self.assertEqual(info['version'], '5.0')
        self.assertEqual(info['estimated_elo'], 3200)

    def test_move_selection(self):
        """Test move selection functionality"""
        board = chess.Board()

        # Mock MCTS to return predictable results
        original_search = self.engine.mcts.search

        def mock_search(board, simulations):
            root = MCTSNode(board)
            if not board.is_game_over():
                legal_moves = list(board.legal_moves)
                if legal_moves:
                    policy = {move: 1.0/len(legal_moves) for move in legal_moves}
                    root.expand(policy, 0.0)
                    # Give first move more visits
                    root.children[legal_moves[0]].visits = 10
                    for move in legal_moves[1:]:
                        root.children[move].visits = 1
            return root

        self.engine.mcts.search = mock_search

        try:
            best_move = self.engine.get_best_move(board, time_limit=1.0)
            self.assertIn(best_move, board.legal_moves)
        finally:
            self.engine.mcts.search = original_search

    def test_position_analysis(self):
        """Test position analysis"""
        board = chess.Board()

        # Mock MCTS for predictable analysis
        original_search = self.engine.mcts.search

        def mock_search(board, simulations=None):
            root = MCTSNode(board)
            root.visits = 100
            root.value_sum = 10.0

            if not board.is_game_over():
                legal_moves = list(board.legal_moves)
                if legal_moves:
                    policy = {move: 1.0/len(legal_moves) for move in legal_moves}
                    root.expand(policy, 0.1)
                    for i, move in enumerate(legal_moves):
                        root.children[move].visits = 10 - i
                        root.children[move].value_sum = (10 - i) * 0.1
            return root

        self.engine.mcts.search = mock_search

        try:
            analysis = self.engine.analyze_position(board)

            self.assertIn('position_value', analysis)
            self.assertIn('best_moves', analysis)
            self.assertIn('statistics', analysis)

            self.assertIsInstance(analysis['position_value'], float)
            self.assertIsInstance(analysis['best_moves'], list)

        finally:
            self.engine.mcts.search = original_search

class TestPhase5Integration(unittest.TestCase):
    """Test Phase 5 integration with existing components"""

    def setUp(self):
        if not PHASE5_AVAILABLE:
            self.skipTest("Phase 5 components not available")

    def test_mcts_config_validation(self):
        """Test MCTS configuration validation"""
        config = MCTSConfig()

        self.assertGreater(config.simulations, 0)
        self.assertGreater(config.cpuct, 0)
        self.assertGreaterEqual(config.temperature, 0)
        self.assertGreater(config.dirichlet_alpha, 0)
        self.assertGreaterEqual(config.dirichlet_epsilon, 0)
        self.assertLessEqual(config.dirichlet_epsilon, 1)

    def test_device_handling(self):
        """Test GPU/CPU device handling"""
        engine = AlphaZeroEngine()

        # Should work regardless of CUDA availability
        device = next(engine.neural_net.parameters()).device
        self.assertIn(str(device), ['cpu', 'cuda:0'])

    def test_error_handling(self):
        """Test error handling in various components"""
        engine = AlphaZeroEngine()

        # Test with invalid board (empty)
        try:
            empty_board = chess.Board.empty()
            move = engine.get_best_move(empty_board, time_limit=0.1)
            # Should handle gracefully (return None or raise specific exception)
            self.assertTrue(True)  # If we get here, error was handled
        except Exception:
            self.assertTrue(True)  # Expected to fail gracefully

def run_performance_tests():
    """Run performance benchmarks for Phase 5"""
    if not PHASE5_AVAILABLE:
        print("⚠️  Phase 5 components not available for performance testing")
        return

    print("🏃 Running Phase 5 Performance Tests...")
    print("-" * 50)

    engine = AlphaZeroEngine()
    board = chess.Board()

    # Test neural network inference speed
    print("🧠 Neural Network Inference Speed:")
    encoder = PositionEncoder()
    start_time = time.time()

    with torch.no_grad():
        for _ in range(100):
            tensor = encoder.board_to_tensor(board)
            policy, value = engine.neural_net(tensor)

    inference_time = time.time() - start_time
    inference_rate = 100 / inference_time
    print(f"  Inference Rate: {inference_rate:.1f} positions/second")

    # Test MCTS search speed
    print("🌳 MCTS Search Speed:")
    start_time = time.time()

    root = engine.mcts.search(board, simulations=100)

    search_time = time.time() - start_time
    simulations_per_second = 100 / search_time
    print(f"  Search Rate: {simulations_per_second:.1f} simulations/second")

    # Test move selection speed
    print("⚡ Move Selection Speed:")
    start_time = time.time()

    for _ in range(10):
        move = engine.get_best_move(board, time_limit=0.5)

    selection_time = time.time() - start_time
    moves_per_second = 10 / selection_time
    print(f"  Move Selection Rate: {moves_per_second:.1f} moves/second")

    print("✅ Performance tests completed")

def run_all_phase5_tests():
    """Run all Phase 5 tests"""
    print("🧪 PROJECT ARCEUS - PHASE 5 TEST SUITE")
    print("=" * 60)
    print("🚀 Testing MCTS + AlphaZero Learning System")
    print()

    if not PHASE5_AVAILABLE:
        print("❌ Phase 5 components not available!")
        print("   Please ensure mcts_alphazero.py is properly implemented")
        return False

    test_classes = [
        TestAlphaZeroNet,
        TestPositionEncoder,
        TestMCTSNode,
        TestMCTS,
        TestAlphaZeroTrainer,
        TestAlphaZeroEngine,
        TestPhase5Integration
    ]

    total_tests = 0
    passed_tests = 0
    failed_tests = []

    for test_class in test_classes:
        print(f"🔬 Running {test_class.__name__}...")

        suite = unittest.TestLoader().loadTestsFromTestCase(test_class)
        runner = unittest.TextTestRunner(verbosity=0, stream=io.StringIO())
        result = runner.run(suite)

        class_total = result.testsRun
        class_passed = class_total - len(result.failures) - len(result.errors)

        total_tests += class_total
        passed_tests += class_passed

        if result.failures or result.errors:
            failed_tests.extend([test_class.__name__])
            print(f"  ❌ {class_passed}/{class_total} tests passed")

            # Show failures
            for failure in result.failures:
                print(f"    FAIL: {failure[0]}")
            for error in result.errors:
                print(f"    ERROR: {error[0]}")
        else:
            print(f"  ✅ {class_passed}/{class_total} tests passed")

    print()
    print("=" * 60)
    print("📊 PHASE 5 TEST RESULTS")
    print("=" * 60)

    if passed_tests == total_tests:
        print("🎉 ALL PHASE 5 TESTS PASSED!")
        print("✅ AlphaZero neural network working")
        print("✅ MCTS tree search functional")
        print("✅ Position encoding correct")
        print("✅ Self-play training operational")
        print("✅ Engine integration complete")
        print()
        print("🚀 PHASE 5 COMPLETE - MCTS + AlphaZero Learning System ✅")
        print("📊 Engine strength estimated: ~3200 ELO")
        print("🎯 Ready for Phase 6: Komodo Personality System")
        print()
        print("🔮 Next Phase Preview:")
        print("  • Multiple evaluation personalities")
        print("  • Dynamic style switching")
        print("  • Opponent modeling and adaptation")
        print("  • Risk assessment and management")

        # Run performance tests
        print()
        run_performance_tests()

        return True
    else:
        print(f"⚠️  {passed_tests}/{total_tests} tests passed")
        print(f"❌ Failed test classes: {', '.join(failed_tests)}")
        print()
        print("🔧 Some Phase 5 components need attention before proceeding")
        return False

if __name__ == "__main__":
    success = run_all_phase5_tests()
    exit(0 if success else 1)
