import unittest
import time
import chess
from functools import wraps
from typing import Callable, Any
from tests.config import check_resource_limits, RESOURCE_LIMITS, get_system_resources

def resource_check(func: Callable) -> Callable:
    """Decorator to check resource usage before and after each test"""
    @wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        if not check_resource_limits():
            raise unittest.SkipTest("System resources exceeded limits")
        
        start_time = time.time()
        start_resources = get_system_resources()
        
        try:
            result = func(*args, **kwargs)
            
            # Check test duration
            duration = time.time() - start_time
            if duration > RESOURCE_LIMITS['max_test_time']:
                raise TimeoutError(f"Test exceeded time limit: {duration:.2f}s")
            
            # Check resource usage
            end_resources = get_system_resources()
            if end_resources['memory_gb'] - start_resources['memory_gb'] > 1.0:
                print(f"Warning: High memory usage in {func.__name__}")
            
            return result
            
        except Exception as e:
            print(f"Resource usage at failure: {get_system_resources()}")
            raise e
            
    return wrapper

class CIBABaseTest(unittest.TestCase):
    """Base test class for all CIBA engine tests"""
    
    @classmethod
    def setUpClass(cls):
        """Set up test class - called once before all tests"""
        cls.start_time = time.time()
        cls.initial_resources = get_system_resources()
    
    @classmethod
    def tearDownClass(cls):
        """Clean up after all tests - check total resource usage"""
        duration = time.time() - cls.start_time
        final_resources = get_system_resources()
        
        print(f"\nTest Suite Duration: {duration:.2f}s")
        print(f"Peak Memory Usage: {final_resources['memory_gb']:.2f}GB")
        print(f"Average CPU Usage: {final_resources['cpu_percent']:.1f}%")
    
    def setUp(self):
        """Set up each test"""
        self.test_start_time = time.time()
        self.board = chess.Board()  # Fresh board for each test
    
    def tearDown(self):
        """Clean up after each test"""
        duration = time.time() - self.test_start_time
        print(f"{self._testMethodName}: {duration:.2f}s")
    
    def assertMoveValid(self, move: chess.Move, board: chess.Board):
        """Assert that a move is legal in the given position"""
        self.assertIn(move, board.legal_moves)
    
    def assertPositionReached(self, target_fen: str, moves: list):
        """Assert that a sequence of moves leads to the expected position"""
        board = chess.Board()
        for move in moves:
            board.push(chess.Move.from_uci(move))
        self.assertEqual(board.fen(), target_fen)
    
    def assertEvalInRange(self, eval_score: float, min_score: float, max_score: float):
        """Assert that an evaluation score is within expected range"""
        self.assertGreaterEqual(eval_score, min_score)
        self.assertLessEqual(eval_score, max_score)
    
    def assertTimeInBudget(self, start_time: float, budget: float):
        """Assert that operation completed within time budget"""
        duration = time.time() - start_time
        self.assertLessEqual(duration, budget) 