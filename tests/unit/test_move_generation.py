import unittest
from core.magic_moves import MagicMoveGenerator
from core.bitboard import BitBoard

class TestMoveGeneration(unittest.TestCase):
    def setUp(self):
        self.move_generator = MagicMoveGenerator()
        self.bitboard = BitBoard()
    
    def test_pawn_moves(self):
        # Test pawn moves from starting position
        moves = self.move_generator.generate_pawn_moves(self.bitboard, True)  # White pawns
        self.assertEqual(len(moves), 16)  # Each pawn can move 1 or 2 squares forward
        
    def test_knight_moves(self):
        # Test knight moves from starting position
        moves = self.move_generator.generate_knight_moves(self.bitboard, True)  # White knights
        self.assertEqual(len(moves), 4)  # Each knight can move to 2 squares
        
    def test_bishop_moves(self):
        # Test bishop moves from starting position
        moves = self.move_generator.generate_bishop_moves(self.bitboard, True)  # White bishops
        self.assertEqual(len(moves), 0)  # No legal moves for bishops at start
        
    def test_rook_moves(self):
        # Test rook moves from starting position
        moves = self.move_generator.generate_rook_moves(self.bitboard, True)  # White rooks
        self.assertEqual(len(moves), 0)  # No legal moves for rooks at start
        
    def test_queen_moves(self):
        # Test queen moves from starting position
        moves = self.move_generator.generate_queen_moves(self.bitboard, True)  # White queen
        self.assertEqual(len(moves), 0)  # No legal moves for queen at start
        
    def test_king_moves(self):
        # Test king moves from starting position
        moves = self.move_generator.generate_king_moves(self.bitboard, True)  # White king
        self.assertEqual(len(moves), 0)  # No legal moves for king at start

if __name__ == '__main__':
    unittest.main()