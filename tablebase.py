import chess
import chess.syzygy
import os
from typing import Optional, Tuple, Dict
from concurrent.futures import ThreadPoolExecutor
import threading

class TablebaseManager:
    def __init__(self, path: str = "tablebases/syzygy"):
        self.tablebase = chess.syzygy.open_tablebase(path)
        self.max_pieces = 7  # Maximum number of pieces supported
        self.cache = {}  # Cache for frequently accessed positions
        self.cache_lock = threading.Lock()
        self.probe_stats = {
            'hits': 0,
            'misses': 0,
            'failures': 0
        }
        
        # Prefetch common endgames
        self.prefetch_common_endgames()
        
    def get_wdl(self, board: chess.Board) -> Optional[int]:
        """Get win-draw-loss value from tablebase"""
        if not self._can_probe(board):
            return None
            
        # Check cache first
        key = board.epd()
        with self.cache_lock:
            if key in self.cache:
                self.probe_stats['hits'] += 1
                return self.cache[key]['wdl']
                
        try:
            wdl = self.tablebase.probe_wdl(board)
            
            # Cache the result
            with self.cache_lock:
                self.cache[key] = {'wdl': wdl}
                self.probe_stats['misses'] += 1
                
            return wdl
            
        except Exception as e:
            self.probe_stats['failures'] += 1
            return None
            
    def get_dtz(self, board: chess.Board) -> Optional[int]:
        """Get distance-to-zero value from tablebase"""
        if not self._can_probe(board):
            return None
            
        key = board.epd()
        with self.cache_lock:
            if key in self.cache and 'dtz' in self.cache[key]:
                self.probe_stats['hits'] += 1
                return self.cache[key]['dtz']
                
        try:
            dtz = self.tablebase.probe_dtz(board)
            
            # Cache the result
            with self.cache_lock:
                if key not in self.cache:
                    self.cache[key] = {}
                self.cache[key]['dtz'] = dtz
                self.probe_stats['misses'] += 1
                
            return dtz
            
        except Exception as e:
            self.probe_stats['failures'] += 1
            return None
            
    def get_best_move(self, board: chess.Board) -> Optional[chess.Move]:
        """Get best move from tablebase"""
        if not self._can_probe(board):
            return None
            
        best_wdl = -2 if board.turn == chess.WHITE else 2
        best_dtz = float('inf')
        best_move = None
        
        for move in board.legal_moves:
            board.push(move)
            
            wdl = self.get_wdl(board)
            if wdl is not None:
                wdl = -wdl
                
                # Better WDL score
                if ((board.turn == chess.WHITE and wdl > best_wdl) or
                    (board.turn == chess.BLACK and wdl < best_wdl)):
                    best_wdl = wdl
                    best_dtz = float('inf')
                    best_move = move
                    
                # Same WDL score, check DTZ
                elif wdl == best_wdl:
                    dtz = self.get_dtz(board)
                    if dtz is not None and abs(dtz) < abs(best_dtz):
                        best_dtz = dtz
                        best_move = move
                        
            board.pop()
            
        return best_move
        
    def prefetch_common_endgames(self):
        """Prefetch common endgame positions"""
        common_endgames = [
            "4k3/8/8/8/8/8/4P3/4K3 w - - 0 1",  # KPvK
            "8/8/8/8/8/8/1k6/R3K3 w - - 0 1",   # KRvK
            "8/8/8/8/8/8/1k6/2B1K3 w - - 0 1",  # KBvK
            # Add more common endgames
        ]
        
        with ThreadPoolExecutor(max_workers=4) as executor:
            for fen in common_endgames:
                board = chess.Board(fen)
                executor.submit(self._prefetch_position, board)
                
    def _prefetch_position(self, board: chess.Board):
        """Prefetch a single position and its variations"""
        if not self._can_probe(board):
            return
            
        key = board.epd()
        if key in self.cache:
            return
            
        # Get WDL and DTZ
        wdl = self.tablebase.probe_wdl(board)
        dtz = self.tablebase.probe_dtz(board)
        
        # Cache results
        with self.cache_lock:
            self.cache[key] = {
                'wdl': wdl,
                'dtz': dtz
            }
            
    def _can_probe(self, board: chess.Board) -> bool:
        """Check if position can be probed"""
        return (chess.popcount(board.occupied) <= self.max_pieces and
                not board.castling_rights and
                not board.ep_square)
                
    def cleanup_cache(self, max_size: int = 1000000):
        """Clean up cache if it gets too large"""
        with self.cache_lock:
            if len(self.cache) > max_size:
                # Keep only the most recently accessed positions
                sorted_cache = sorted(
                    self.cache.items(),
                    key=lambda x: x[1].get('last_access', 0),
                    reverse=True
                )
                self.cache = dict(sorted_cache[:max_size]) 