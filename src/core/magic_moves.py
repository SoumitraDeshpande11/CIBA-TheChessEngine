import numpy as np
from typing import List, Dict, Set

class MagicMoveGenerator:
    def __init__(self):
        # Pre-calculated magic numbers for optimal performance
        self.rook_magics = self._init_rook_magics()
        self.bishop_magics = self._init_bishop_magics()
        
        # Attack lookup tables
        self.rook_attacks = {}
        self.bishop_attacks = {}
        
        # Initialize attack tables
        self._init_attack_tables()
        
    def _init_attack_tables(self):
        """Initialize lookup tables for move generation"""
        for square in range(64):
            # Rook moves
            occupancy_variations = self._get_occupancy_variations(square, "rook")
            for occupancy in occupancy_variations:
                magic_index = self._get_magic_index(occupancy, self.rook_magics[square])
                self.rook_attacks[(square, magic_index)] = self._generate_rook_attacks(square, occupancy)
            
            # Bishop moves
            occupancy_variations = self._get_occupancy_variations(square, "bishop")
            for occupancy in occupancy_variations:
                magic_index = self._get_magic_index(occupancy, self.bishop_magics[square])
                self.bishop_attacks[(square, magic_index)] = self._generate_bishop_attacks(square, occupancy)
    
    def get_moves(self, piece_type: str, square: int, occupancy: int) -> int:
        """Get legal moves for a piece"""
        if piece_type == "rook":
            magic_index = self._get_magic_index(occupancy, self.rook_magics[square])
            return self.rook_attacks[(square, magic_index)]
        elif piece_type == "bishop":
            magic_index = self._get_magic_index(occupancy, self.bishop_magics[square])
            return self.bishop_attacks[(square, magic_index)]
        elif piece_type == "queen":
            return self.get_moves("rook", square, occupancy) | self.get_moves("bishop", square, occupancy)
        
        return 0  # For other pieces