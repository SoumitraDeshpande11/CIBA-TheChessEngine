import chess
import chess.pgn
import unittest
import tempfile
import json
from pathlib import Path
from typing import Dict, List
from tests.base_test import CIBABaseTest, resource_check

from integration_manager import IntegrationManager
from tournament_manager import TournamentManager, TournamentConfig
from analysis_manager import AnalysisManager, AnalysisConfig
from uci_handler import UCIHandler

class TestFinalIntegration(CIBABaseTest):
    """Final integration tests for complete engine functionality"""
    
    def setUp(self):
        super().setUp()
        self.integration_manager = IntegrationManager()
        self.temp_dir = tempfile.mkdtemp()
        
        # Test positions
        self.test_positions = {
            'initial': chess.Board(),
            'midgame': chess.Board("r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4"),
            'endgame': chess.Board("4k3/4P3/8/8/8/8/8/4K3 w - - 0 1")
        }
    
    @resource_check
    def test_component_initialization(self):
        """Test all components initialize correctly"""
        # Initialize components
        success = self.integration_manager.initialize_components()
        self.assertTrue(success)
        
        # Verify component status
        status = self.integration_manager.status
        for component, is_ready in status.items():
            self.assertTrue(is_ready, f"Component {component} failed to initialize")
    
    @resource_check
    def test_tournament_mode(self):
        """Test tournament mode functionality"""
        # Configure tournament
        config = TournamentConfig(
            time_control={
                'wtime': 10000,  # 10 seconds
                'btime': 10000,
                'winc': 100,
                'binc': 100
            },
            rounds=2,
            games_per_match=2,
            concurrency=2
        )
        
        manager = TournamentManager(config)
        
        # Run mini tournament
        results = manager.run_tournament()
        
        # Verify results
        self.assertIsNotNone(results)
        self.assertIn('summary', results)
        self.assertIn('games', results)
        
        # Check game count
        expected_games = config.rounds * config.games_per_match
        self.assertEqual(results['summary']['total_games'], expected_games)
        
        # Verify game validity
        for game in results['games']:
            self.assertIn('result', game)
            self.assertIn('moves', game)
            self.assertTrue(len(game['moves']) > 0)
    
    @resource_check
    def test_analysis_mode(self):
        """Test analysis mode functionality"""
        config = AnalysisConfig(
            depth=10,
            multi_pv=2,
            min_time=0.1,
            max_time=1.0
        )
        
        manager = AnalysisManager(config)
        
        # Test position analysis
        for position_name, board in self.test_positions.items():
            result = manager.analyze_position(board)
            
            # Verify analysis results
            self.assertEqual(result.fen, board.fen())
            self.assertGreater(result.depth, 0)
            self.assertTrue(hasattr(result, 'score'))
            self.assertTrue(len(result.principal_variation) > 0)
            self.assertEqual(len(result.multipv), config.multi_pv - 1)
    
    @resource_check
    def test_uci_protocol(self):
        """Test UCI protocol compliance"""
        handler = UCIHandler()
        
        # Test UCI initialization
        handler.process_command("uci")
        handler.process_command("isready")
        
        # Test position setting
        handler.process_command("position startpos")
        self.assertEqual(handler.board.fen(), chess.STARTING_FEN)
        
        # Test custom position
        test_fen = "r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4"
        handler.process_command(f"position fen {test_fen}")
        self.assertEqual(handler.board.fen(), test_fen)
        
        # Test move generation
        handler.process_command("go depth 5")
        # Note: actual move verification would need output capture
    
    @resource_check
    def test_cross_component_interaction(self):
        """Test interaction between components"""
        # Setup components
        tournament_config = TournamentConfig(
            time_control={'wtime': 5000, 'btime': 5000, 'winc': 100, 'binc': 100},
            rounds=1,
            games_per_match=1
        )
        
        analysis_config = AnalysisConfig(
            depth=10,
            multi_pv=2,
            save_analysis=True
        )
        
        tournament_manager = TournamentManager(tournament_config)
        analysis_manager = AnalysisManager(analysis_config)
        
        # Run tournament and analyze games
        tournament_results = tournament_manager.run_tournament()
        self.assertTrue(len(tournament_results['games']) > 0)
        
        # Create temporary PGN
        pgn_path = Path(self.temp_dir) / "test_game.pgn"
        with open(pgn_path, 'w') as f:
            game = chess.pgn.Game()
            # Add some moves
            node = game
            board = chess.Board()
            for move_uci in tournament_results['games'][0]['moves'][:5]:  # First 5 moves
                move = chess.Move.from_uci(move_uci)
                node = node.add_variation(move)
                board.push(move)
            print(game, file=f)
        
        # Analyze the game
        analysis_results = analysis_manager.analyze_game(str(pgn_path))
        
        # Verify analysis
        self.assertTrue(len(analysis_results) > 0)
        for position in analysis_results:
            self.assertIn('fen', position)
            self.assertIn('eval_before', position)
            self.assertIn('best_line', position)
    
    @resource_check
    def test_error_handling(self):
        """Test error handling and recovery"""
        # Test invalid position handling
        invalid_fen = "invalid fen string"
        with self.assertRaises(Exception):
            self.integration_manager.get_best_move(chess.Board(invalid_fen))
        
        # Test recovery after error
        valid_board = chess.Board()
        move = self.integration_manager.get_best_move(valid_board)
        self.assertIsNotNone(move)
        
        # Test tournament error handling
        config = TournamentConfig(rounds=1)
        manager = TournamentManager(config)
        results = manager.run_tournament()
        self.assertIsNotNone(results)
    
    def tearDown(self):
        """Cleanup after tests"""
        super().tearDown()
        self.integration_manager.cleanup()
        
        # Cleanup temporary files
        import shutil
        shutil.rmtree(self.temp_dir)

def main():
    unittest.main() 