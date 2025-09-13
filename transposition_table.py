import chess
import chess.polyglot
from typing import Optional, Tuple, Dict, List
from dataclasses import dataclass
from constants import TT_CONFIG

@dataclass
class TTEntry:
    """Compact representation of transposition table entry"""
    depth: int
    score: float
    move: Optional[chess.Move]
    node_type: int
    age: int
    
    def __sizeof__(self):
        return 32  # Approximate size in bytes

class TranspositionTable:
    def __init__(self, size_mb: int = TT_CONFIG['default_size_mb']):
        """Initialize the transposition table with given size in MB"""
        self.size = (size_mb * 1024 * 1024) // TTEntry(0, 0.0, None, 0, 0).__sizeof__()
        self.table: Dict[int, TTEntry] = {}
        self.age = 0
        self.hits = 0
        self.misses = 0
        
    def store(self, board: chess.Board, depth: int, score: float, 
             move: Optional[chess.Move], node_type: int) -> None:
        """Store a position in the transposition table"""
        key = self._get_hash(board)
        entry = TTEntry(depth, score, move, node_type, self.age)
        
        if key in self.table:
            old_entry = self.table[key]
            if self._should_replace(old_entry, entry):
                self.table[key] = entry
        elif len(self.table) < self.size:
            self.table[key] = entry
        else:
            # Table is full, try cleanup
            self._cleanup()
            if len(self.table) < self.size:
                self.table[key] = entry
                
    def lookup(self, board: chess.Board) -> Optional[TTEntry]:
        """Retrieve a position from the transposition table"""
        key = self._get_hash(board)
        entry = self.table.get(key)
        
        if entry:
            self.hits += 1
            return entry
        
        self.misses += 1
        return None
        
    def _should_replace(self, old: TTEntry, new: TTEntry) -> bool:
        """Determine if old entry should be replaced with new entry"""
        if old.age + TT_CONFIG['replacement_strategy']['always_replace_age'] < self.age:
            return True
            
        # Calculate replacement score
        old_score = (old.depth * TT_CONFIG['replacement_strategy']['depth_bonus'] -
                    (self.age - old.age) * TT_CONFIG['replacement_strategy']['age_penalty'])
        new_score = new.depth * TT_CONFIG['replacement_strategy']['depth_bonus']
        
        return new_score > old_score
        
    def _get_hash(self, board: chess.Board) -> int:
        """Generate Zobrist hash for the position"""
        return chess.polyglot.zobrist_hash(board)
        
    def new_search(self) -> None:
        """Prepare table for a new search"""
        self.age += 1
        self.hits = 0
        self.misses = 0
        
        if self.age % 100 == 0:
            self._cleanup()
            
    def _cleanup(self) -> None:
        """Remove old entries when table is full"""
        if len(self.table) >= self.size * TT_CONFIG['cleanup_threshold']:
            current_age = self.age
            self.table = {
                k: v for k, v in self.table.items()
                if current_age - v.age <= 2
            }
            
    def get_pv_line(self, board: chess.Board) -> List[chess.Move]:
        """Extract principal variation from transposition table"""
        pv = []
        seen_positions = set()
        temp_board = board.copy()
        
        for _ in range(TT_CONFIG['pv_search_depth']):
            entry = self.lookup(temp_board)
            if not entry or not entry.move or temp_board.fen() in seen_positions:
                break
                
            if not temp_board.is_legal(entry.move):
                break
                
            pv.append(entry.move)
            seen_positions.add(temp_board.fen())
            temp_board.push(entry.move)
            
        return pv
        
    def prefetch(self, board: chess.Board, moves: List[chess.Move]) -> None:
        """Prefetch likely positions into CPU cache"""
        temp_board = board.copy()
        for move in moves[:TT_CONFIG['prefetch_count']]:
            temp_board.push(move)
            key = self._get_hash(temp_board)
            if key in self.table:
                _ = self.table[key]  # Access to bring into cache
            temp_board.pop()
            
    def get_stats(self) -> Dict[str, float]:
        """Get table statistics"""
        total_lookups = self.hits + self.misses
        return {
            'size': len(self.table) / self.size,  # Fill ratio
            'hit_rate': self.hits / total_lookups if total_lookups > 0 else 0,
            'age': self.age
        }
        
    def clear(self) -> None:
        """Clear the table"""
        self.table.clear()
        self.age = 0
        self.hits = 0
        self.misses = 0 