import chess
import chess.pgn
import unittest
import time
from typing import List, Dict, Optional
from ciba_interface import CIBAInterface
from magic_moves import MagicMoveGenerator
import numpy as np
import logging
from pathlib import Path

class CIBATestSuite:
    def __init__(self):
        self.engine = CIBAInterface()
        self.move_generator = MagicMoveGenerator()
        self.test_positions = self._load_test_positions()
        self.logger = self._setup_logger()
        
    def run_all_tests(self) -> Dict:
        """Run all test suites"""
        results = {
            'tactical_tests': self.run_tactical_tests(),
            'positional_tests': self.run_positional_tests(),
            'endgame_tests': self.run_endgame_tests(),
            'performance_tests': self.run_performance_tests(),
            'regression_tests': self.run_regression_tests()
        }
        
        self._log_results(results)
        return results
        
    def run_tactical_tests(self) -> Dict:
        """Test tactical ability"""
        tactical_positions = self._load_test_suite('tactical')
        results = {
            'mate_in_one': self._test_mate_sequences(tactical_positions['mate_in_one'], 1),
            'mate_in_two': self._test_mate_sequences(tactical_positions['mate_in_two'], 2),
            'captures': self._test_captures(tactical_positions['captures']),
            'pins_and_skewers': self._test_tactical_motifs(tactical_positions['pins'])
        }
        
        return results
        
    def run_positional_tests(self) -> Dict:
        """Test positional understanding"""
        positional_positions = self._load_test_suite('positional')
        results = {
            'pawn_structure': self._test_pawn_structure(positional_positions['pawns']),
            'piece_placement': self._test_piece_placement(positional_positions['pieces']),
            'king_safety': self._test_king_safety(positional_positions['king_safety'])
        }
        
        return results
        
    def run_endgame_tests(self) -> Dict:
        """Test endgame technique"""
        endgame_positions = self._load_test_suite('endgame')
        results = {
            'basic_mates': self._test_basic_mates(endgame_positions['basic_mates']),
            'pawn_endings': self._test_pawn_endings(endgame_positions['pawn_endings']),
            'rook_endings': self._test_rook_endings(endgame_positions['rook_endings'])
        }
        
        return results
        
    def run_performance_tests(self) -> Dict:
        """Test engine performance"""
        results = {
            'perft': self._run_perft_tests(),
            'nps': self._measure_nps(),
            'memory_usage': self._measure_memory_usage(),
            'batch_efficiency': self._test_batch_processing()
        }
        
        return results
        
    def _test_mate_sequences(self, positions: List[Dict], depth: int) -> Dict:
        """Test mate in N positions"""
        results = {'passed': 0, 'failed': 0, 'details': []}
        
        for pos in positions:
            board = chess.Board(pos['fen'])
            start_time = time.time()
            
            # Search for mate
            move = self.engine.get_best_move(
                board,
                depth=depth*2,  # Double depth for mate search
                mate_search=True
            )
            
            # Verify solution
            if move and str(move) == pos['best_move']:
                results['passed'] += 1
                status = 'PASS'
            else:
                results['failed'] += 1
                status = 'FAIL'
                
            results['details'].append({
                'fen': pos['fen'],
                'expected': pos['best_move'],
                'got': str(move),
                'time': time.time() - start_time,
                'status': status
            })
            
        return results
        
    def _test_captures(self, positions: List[Dict]) -> Dict:
        """Test capture sequence evaluation"""
        results = {'passed': 0, 'failed': 0, 'details': []}
        
        for pos in positions:
            board = chess.Board(pos['fen'])
            move = self.engine.get_best_move(board, depth=8)
            
            # Verify if engine finds the best capture
            if move and str(move) == pos['best_move']:
                results['passed'] += 1
            else:
                results['failed'] += 1
                
        return results
        
    def _run_perft_tests(self) -> Dict:
        """Run performance test positions"""
        test_positions = [
            ("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", 5, 4865609),
            ("r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1", 4, 4085603)
        ]
        
        results = {'passed': 0, 'failed': 0, 'details': []}
        
        for fen, depth, expected_nodes in test_positions:
            board = chess.Board(fen)
            nodes = self.move_generator.perft(board, depth)
            
            if nodes == expected_nodes:
                results['passed'] += 1
            else:
                results['failed'] += 1
                results['details'].append({
                    'fen': fen,
                    'depth': depth,
                    'expected': expected_nodes,
                    'got': nodes
                })
                
        return results
        
    def _measure_nps(self) -> int:
        """Measure nodes per second"""
        board = chess.Board()
        start_time = time.time()
        nodes = 0
        
        # Search for 1 second
        while time.time() - start_time < 1:
            self.engine.get_best_move(board, depth=1)
            nodes += self.engine.get_stats()['nodes']
            
        return nodes
        
    def _setup_logger(self) -> logging.Logger:
        """Setup logging"""
        logger = logging.getLogger('CIBA_TEST')
        logger.setLevel(logging.INFO)
        
        handler = logging.FileHandler('test_results.log')
        handler.setFormatter(
            logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        )
        logger.addHandler(handler)
        
        return logger
        
    def _log_results(self, results: Dict):
        """Log test results"""
        self.logger.info("=== CIBA Test Results ===")
        
        for suite, suite_results in results.items():
            self.logger.info(f"\n{suite.upper()}:")
            passed = suite_results.get('passed', 0)
            failed = suite_results.get('failed', 0)
            total = passed + failed
            
            if total > 0:
                success_rate = (passed / total) * 100
                self.logger.info(f"Success Rate: {success_rate:.2f}%")
                self.logger.info(f"Passed: {passed}, Failed: {failed}")
                
            if 'details' in suite_results:
                for detail in suite_results['details']:
                    if detail.get('status') == 'FAIL':
                        self.logger.warning(f"Failed Test: {detail}") 