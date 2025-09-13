import chess
from typing import Optional, Tuple, NamedTuple
from enum import Enum

class NodeType(Enum):
    EXACT = 0    # Exact score
    ALPHA = 1    # Upper bound
    BETA = 2     # Lower bound

class TTEntry(NamedTuple):
    key: int
    depth: int
    score: float
    move: Optional[chess.Move]
    node_type: NodeType
    age: int

class TranspositionTable:
    def __init__(self, size_mb: int = 64):
        self.size = (size_mb * 1024 * 1024) // 32  # Each entry is roughly 32 bytes
        self.table = {}
        self.age = 0
        
    def store(self, position: chess.Board, depth: int, score: float, 
             move: Optional[chess.Move], node_type: NodeType) -> None:
        """Store a position in the transposition table"""
        key = self._get_hash(position)
        entry = TTEntry(key, depth, score, move, node_type, self.age)
        
        # Replacement strategy
        if key in self.table:
            old_entry = self.table[key]
            if old_entry.depth <= depth or old_entry.age < self.age - 2:
                self.table[key] = entry
        elif len(self.table) < self.size:
            self.table[key] = entry
            
    def lookup(self, position: chess.Board) -> Optional[TTEntry]:
        """Retrieve a position from the transposition table"""
        key = self._get_hash(position)
        entry = self.table.get(key)
        
        if entry and entry.key == key:  # Verify no hash collision
            return entry
        return None
        
    def _get_hash(self, position: chess.Board) -> int:
        """Get Zobrist hash of position"""
        return chess.polyglot.zobrist_hash(position)
        
    def new_search(self) -> None:
        """Update table for a new search"""
        self.age += 1
        if self.age % 100 == 0:
            self._cleanup()
            
    def _cleanup(self) -> None:
        """Remove old entries"""
        if len(self.table) >= self.size * 0.9:  # Clean when 90% full
            current_age = self.age
            self.table = {
                k: v for k, v in self.table.items()
                if current_age - v.age <= 2  # Keep recent entries
            } 