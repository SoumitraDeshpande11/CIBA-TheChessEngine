import chess
import time
from tests.base_test import CIBABaseTest, resource_check
from ciba_engine import CIBAEngine
from neural_eval import NeuralEvaluator
from search_engine import SearchEngine
from transposition_table import TranspositionTable

class TestEngineIntegration(CIBABaseTest):
    """Integration tests for core engine components"""
    
    def setUp(self):
        super().setUp()
        self.engine = CIBAEngine()
        self.evaluator = NeuralEvaluator()
        self.search = SearchEngine()
        self.tt = TranspositionTable()
    
    @resource_check
    def test_search_with_eval(self):
        """Test search engine integration with evaluator"""
        # Test position: white to move with clear best move
        fen = "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 0 4"
        self.board.set_fen(fen)
        
        # Get best move using full engine pipeline
        start_time = time.time()
        best_move = self.engine.get_best_move(self.board, depth=4)
        duration = time.time() - start_time
        
        # Verify reasonable time taken
        self.assertTimeInBudget(start_time, 5.0)
        
        # Verify move is legal
        self.assertMoveValid(best_move, self.board)
        
        # Verify transposition table was used
        self.assertGreater(self.tt.get_stats()['hits'], 0)
    
    @resource_check
    def test_evaluation_consistency(self):
        """Test evaluation consistency across different methods"""
        positions = [
            "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",  # Initial
            "rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2",  # Open game
            "rnbqkb1r/pppp1ppp/5n2/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3"  # Complex
        ]
        
        for fen in positions:
            self.board.set_fen(fen)
            
            # Get evaluations from different methods
            classical_eval = self.engine.evaluate_position(self.board)
            neural_eval = self.evaluator.evaluate(self.board)
            search_eval = self.search.evaluate_position(self.board, depth=3)
            
            # Verify evaluations are within reasonable range of each other
            self.assertEvalInRange(neural_eval, classical_eval - 0.5, classical_eval + 0.5)
            self.assertEvalInRange(search_eval, classical_eval - 1.0, classical_eval + 1.0)
    
    @resource_check
    def test_search_depth_quality(self):
        """Test search quality at different depths"""
        # Position with tactical sequence
        fen = "r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4"
        self.board.set_fen(fen)
        
        prev_eval = float('-inf')
        prev_nodes = 0
        
        # Test increasing depths
        for depth in range(1, 5):
            start_time = time.time()
            result = self.search.search(self.board, depth)
            duration = time.time() - start_time
            
            # Verify search improves with depth
            self.assertGreater(result.eval, prev_eval)
            self.assertGreater(result.nodes, prev_nodes)
            self.assertTimeInBudget(start_time, depth * 2.0)  # Reasonable time per depth
            
            prev_eval = result.eval
            prev_nodes = result.nodes
    
    @resource_check
    def test_parallel_search(self):
        """Test parallel search functionality"""
        fen = "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 0 4"
        self.board.set_fen(fen)
        
        # Compare serial vs parallel search
        serial_start = time.time()
        serial_result = self.search.search(self.board, depth=4, parallel=False)
        serial_time = time.time() - serial_start
        
        parallel_start = time.time()
        parallel_result = self.search.search(self.board, depth=4, parallel=True)
        parallel_time = time.time() - parallel_start
        
        # Verify parallel search is faster but gives similar results
        self.assertLess(parallel_time, serial_time)
        self.assertEvalInRange(parallel_result.eval, 
                             serial_result.eval - 0.1, 
                             serial_result.eval + 0.1)
    
    @resource_check
    def test_time_management(self):
        """Test engine time management"""
        fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
        self.board.set_fen(fen)
        
        time_controls = [
            {'wtime': 180000, 'btime': 180000, 'winc': 2000, 'binc': 2000},  # Classical
            {'wtime': 60000, 'btime': 60000, 'winc': 0, 'binc': 0},          # Rapid
            {'wtime': 10000, 'btime': 10000, 'winc': 100, 'binc': 100}       # Blitz
        ]
        
        for tc in time_controls:
            start_time = time.time()
            move = self.engine.get_best_move(self.board, time_control=tc)
            duration = time.time() - start_time
            
            # Verify move is legal and time usage is reasonable
            self.assertMoveValid(move, self.board)
            expected_time = tc['wtime'] * 0.02  # Expect ~2% of total time used
            self.assertTimeInBudget(start_time, expected_time)
    
    @resource_check
    def test_opening_book_integration(self):
        """Test opening book integration"""
        # Test common opening positions
        openings = [
            ("rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1", "e7e5"),  # King's Pawn
            ("rnbqkbnr/pppppppp/8/8/3P4/8/PPP1PPPP/RNBQKBNR b KQkq - 0 1", "d7d5"),  # Queen's Pawn
        ]
        
        for fen, expected_move in openings:
            self.board.set_fen(fen)
            book_move = self.engine.get_book_move(self.board)
            
            if book_move:  # Book move should be found and match theory
                self.assertEqual(str(book_move), expected_move)
            
            # Verify engine still gives reasonable move if no book move
            engine_move = self.engine.get_best_move(self.board, depth=4)
            self.assertMoveValid(engine_move, self.board) 