from typing import List, Set
import numpy as np

class BitBoard:
    def __init__(self):
        # Initialize piece bitboards
        self.white_pawns = 0xFF00
        self.white_knights = 0x42
        self.white_bishops = 0x24
        self.white_rooks = 0x81
        self.white_queens = 0x8
        self.white_king = 0x10
        
        self.black_pawns = 0xFF000000000000
        self.black_knights = 0x4200000000000000
        self.black_bishops = 0x2400000000000000
        self.black_rooks = 0x8100000000000000
        self.black_queens = 0x800000000000000
        self.black_king = 0x1000000000000000
        
        # Combined occupancy bitboards
        self.white_pieces = 0xFFFF
        self.black_pieces = 0xFFFF000000000000
        self.all_pieces = self.white_pieces | self.black_pieces
        
    def get_piece_at(self, square: int) -> int:
        """Get piece type at given square (0-63)"""
        mask = 1 << square
        
        if self.white_pawns & mask: return 1
        if self.white_knights & mask: return 2
        if self.white_bishops & mask: return 3
        if self.white_rooks & mask: return 4
        if self.white_queens & mask: return 5
        if self.white_king & mask: return 6
        
        if self.black_pawns & mask: return -1
        if self.black_knights & mask: return -2
        if self.black_bishops & mask: return -3
        if self.black_rooks & mask: return -4
        if self.black_queens & mask: return -5
        if self.black_king & mask: return -6
        
        return 0
        
    def make_move(self, from_square: int, to_square: int) -> None:
        """Make a move on the bitboard"""
        from_mask = 1 << from_square
        to_mask = 1 << to_square
        move_mask = from_mask | to_mask
        
        # Update piece bitboards
        for board in [
            self.white_pawns, self.white_knights, self.white_bishops,
            self.white_rooks, self.white_queens, self.white_king,
            self.black_pawns, self.black_knights, self.black_bishops,
            self.black_rooks, self.black_queens, self.black_king
        ]:
            if board & from_mask:
                board ^= move_mask
                
        # Update occupancy bitboards
        self._update_occupancy()
        
    def _update_occupancy(self) -> None:
        """Update combined occupancy bitboards"""
        self.white_pieces = (
            self.white_pawns | self.white_knights | self.white_bishops |
            self.white_rooks | self.white_queens | self.white_king
        )
        self.black_pieces = (
            self.black_pawns | self.black_knights | self.black_bishops |
            self.black_rooks | self.black_queens | self.black_king
        )
        self.all_pieces = self.white_pieces | self.black_pieces