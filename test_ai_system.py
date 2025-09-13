"""
Simple AI System Test for Project Arceus Chess Engine
====================================================

This script tests the core AI system functionality to ensure all components
are working correctly before moving to Kaggle for training.

Author: Project Arceus Team
Version: 1.0.0
"""

import chess
import torch
import time
import sys
from pathlib import Path

def test_neural_network():
    """Test neural network functionality"""
    print("🧠 Testing Neural Network...")

    try:
        from ai_neural_network import ArceusNeuralNetwork, ArceusAI

        # Initialize AI
        ai = ArceusAI()

        # Test positions
        test_boards = [
            chess.Board(),  # Starting position
            chess.Board("rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1"),  # After e4
        ]

        for i, board in enumerate(test_boards):
            print(f"  📋 Position {i+1}: {board.fen()[:20]}...")

            # Test evaluation
            start_time = time.time()
            evaluation = ai.neural_network.evaluate_position(board)
            eval_time = time.time() - start_time

            print(f"    - Evaluation: {evaluation:.4f}")
            print(f"    - Time: {eval_time:.4f}s")

            # Test move probabilities
            start_time = time.time()
            move_probs = ai.neural_network.get_move_probabilities(board)
            prob_time = time.time() - start_time

            print(f"    - Legal moves: {len(move_probs)}")
            print(f"    - Probability time: {prob_time:.4f}s")

            if move_probs:
                top_move = max(move_probs.items(), key=lambda x: x[1])
                print(f"    - Top move: {top_move[0]} ({top_move[1]:.4f})")

        print("  ✅ Neural Network Test Passed")
        return True

    except Exception as e:
        print(f"  ❌ Neural Network Test Failed: {e}")
        return False

def test_mcts():
    """Test MCTS functionality"""
    print("🎯 Testing MCTS...")

    try:
        from ai_mcts import ArceusEnhancedMCTS, MCTSConfig
        from ai_neural_network import ArceusNeuralNetwork

        # Initialize components
        neural_net = ArceusNeuralNetwork()
        config = MCTSConfig()
        config.simulations = 50  # Reduced for testing

        mcts = ArceusEnhancedMCTS(neural_net, config)

        # Test search
        board = chess.Board()
        print(f"  📋 Testing search on starting position...")

        start_time = time.time()
        policy = mcts.search(board)
        search_time = time.time() - start_time

        print(f"    - Search time: {search_time:.4f}s")
        print(f"    - Moves evaluated: {len(policy)}")

        if policy:
            best_move = max(policy.items(), key=lambda x: x[1])
            print(f"    - Best move: {best_move[0]} ({best_move[1]:.4f})")

        print("  ✅ MCTS Test Passed")
        return True

    except Exception as e:
        print(f"  ❌ MCTS Test Failed: {e}")
        return False

def test_self_play():
    """Test self-play training components"""
    print("🤖 Testing Self-Play Training...")

    try:
        from ai_self_play_trainer import ArceusTrainer, TrainingConfig

        # Configure for quick test
        config = TrainingConfig()
        config.games_per_iteration = 2
        config.training_iterations = 1
        config.epochs_per_iteration = 1
        config.mcts_simulations = 20
        config.min_games_before_training = 1

        trainer = ArceusTrainer(config)

        print(f"  📋 Testing game generation...")

        # Generate a few games
        start_time = time.time()
        trainer._generate_self_play_games()
        generation_time = time.time() - start_time

        print(f"    - Games generated: {config.games_per_iteration}")
        print(f"    - Generation time: {generation_time:.2f}s")
        print(f"    - Training data size: {len(trainer.training_data)}")

        # Test training if enough data
        if len(trainer.training_data) >= config.min_games_before_training:
            print(f"  🧠 Testing neural network training...")

            start_time = time.time()
            trainer._train_neural_network()
            training_time = time.time() - start_time

            print(f"    - Training time: {training_time:.2f}s")

            # Get statistics
            stats = trainer.get_training_statistics()
            print(f"    - Training loss: {stats['latest_training_loss']:.4f}")

        print("  ✅ Self-Play Training Test Passed")
        return True

    except Exception as e:
        print(f"  ❌ Self-Play Training Test Failed: {e}")
        return False

def test_hybrid_evaluation():
    """Test hybrid evaluation system"""
    print("🔄 Testing Hybrid Evaluation...")

    try:
        from ai_engine_integration import HybridEvaluationSystem, AIEngineConfig

        # Initialize system
        config = AIEngineConfig()
        evaluation_system = HybridEvaluationSystem(config)

        # Test evaluation
        board = chess.Board()
        print(f"  📋 Testing evaluation on starting position...")

        start_time = time.time()
        evaluation = evaluation_system.evaluate_position(board)
        eval_time = time.time() - start_time

        print(f"    - Evaluation: {evaluation['evaluation']:.4f}")
        print(f"    - Confidence: {evaluation['confidence']:.4f}")
        print(f"    - Position type: {evaluation['position_type']}")
        print(f"    - Evaluation time: {eval_time:.4f}s")
        print(f"    - Components used: {len(evaluation['components_used'])}")

        print("  ✅ Hybrid Evaluation Test Passed")
        return True

    except Exception as e:
        print(f"  ❌ Hybrid Evaluation Test Failed: {e}")
        return False

def test_complete_engine():
    """Test complete AI engine"""
    print("🔌 Testing Complete AI Engine...")

    try:
        from ai_engine_integration import ArceusAIEngine, AIEngineConfig

        # Initialize engine
        config = AIEngineConfig()
        config.mcts_simulations = 50  # Reduced for testing

        engine = ArceusAIEngine(config)

        # Test move generation
        board = chess.Board()
        print(f"  📋 Testing move generation...")

        start_time = time.time()
        result = engine.get_best_move(board, time_limit=2.0)
        move_time = time.time() - start_time

        print(f"    - Best move: {result['move']}")
        print(f"    - Evaluation: {result['evaluation']['evaluation']:.4f}")
        print(f"    - Search time: {move_time:.3f}s")
        print(f"    - Search method: {result['search_info'].get('method', 'unknown')}")

        # Test position analysis
        print(f"  🔍 Testing position analysis...")

        start_time = time.time()
        analysis = engine.analyze_position(board)
        analysis_time = time.time() - start_time

        print(f"    - Analysis time: {analysis_time:.3f}s")
        print(f"    - Position type: {analysis['position_classification']}")
        print(f"    - Candidate moves: {len(analysis['candidate_moves'])}")

        print("  ✅ Complete Engine Test Passed")
        return True

    except Exception as e:
        print(f"  ❌ Complete Engine Test Failed: {e}")
        return False

def test_training_pipeline():
    """Test training pipeline components"""
    print("📚 Testing Training Pipeline...")

    try:
        from ai_training_pipeline import TrainingPipeline, PipelineConfig

        # Configure for quick test
        config = PipelineConfig()
        config.experiment_name = "test_pipeline"
        config.enable_data_preparation = False
        config.enable_supervised_pretraining = False
        config.enable_self_play_training = True
        config.enable_fine_tuning = False
        config.enable_evaluation = False

        # Reduced parameters for testing
        config.self_play_iterations = 1
        config.games_per_iteration = 2
        config.mcts_simulations = 20

        pipeline = TrainingPipeline(config)

        print(f"  📋 Testing pipeline initialization...")
        print(f"    - Experiment: {config.experiment_name}")
        print(f"    - Project root: {config.project_root}")

        # Test self-play training component
        print(f"  🤖 Testing self-play component...")

        start_time = time.time()
        self_play_history = pipeline.run_self_play_training()
        pipeline_time = time.time() - start_time

        print(f"    - Pipeline time: {pipeline_time:.2f}s")
        print(f"    - Games played: {self_play_history.get('games_played', 0)}")
        print(f"    - Training loss: {self_play_history.get('latest_training_loss', 0):.4f}")

        print("  ✅ Training Pipeline Test Passed")
        return True

    except Exception as e:
        print(f"  ❌ Training Pipeline Test Failed: {e}")
        return False

def main():
    """Run all AI system tests"""
    print("🚀 Project Arceus AI System Test Suite")
    print("=" * 60)

    # Check PyTorch availability
    print(f"🔧 System Information:")
    print(f"  - PyTorch version: {torch.__version__}")
    print(f"  - CUDA available: {torch.cuda.is_available()}")
    print(f"  - Device: {'cuda' if torch.cuda.is_available() else 'cpu'}")

    # Run tests
    tests = [
        ("Neural Network", test_neural_network),
        ("MCTS", test_mcts),
        ("Self-Play Training", test_self_play),
        ("Hybrid Evaluation", test_hybrid_evaluation),
        ("Complete Engine", test_complete_engine),
        ("Training Pipeline", test_training_pipeline),
    ]

    print(f"\n🧪 Running {len(tests)} test suites...")
    print("=" * 60)

    passed = 0
    total = len(tests)

    for test_name, test_func in tests:
        print(f"\n🔍 {test_name} Test Suite")
        print("-" * 40)

        try:
            if test_func():
                passed += 1
            else:
                print(f"  ⚠️  {test_name} test had issues")
        except Exception as e:
            print(f"  ❌ {test_name} test failed with exception: {e}")

    # Final results
    print(f"\n📊 TEST RESULTS")
    print("=" * 60)
    print(f"✅ Passed: {passed}/{total} ({passed/total*100:.1f}%)")
    print(f"❌ Failed: {total-passed}/{total}")

    if passed == total:
        print(f"\n🎉 ALL TESTS PASSED! AI System is ready for Kaggle training!")
        print("🚀 Next steps:")
        print("  1. Upload AI components to Kaggle as dataset")
        print("  2. Create training notebooks")
        print("  3. Begin AlphaZero-style training")
        print("  4. Monitor training progress")
        print("  5. Evaluate and deploy trained model")
    else:
        print(f"\n⚠️  Some tests failed. Review issues before proceeding to Kaggle.")

    print("=" * 60)
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
