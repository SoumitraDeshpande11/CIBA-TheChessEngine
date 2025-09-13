import threading
import numpy as np
from typing import List, Dict, Set
import chess
from constants import SEARCH_CONFIG

class LazySMPManager:
    """Lazy SMP (Shared Memory Parallel) implementation"""
    def __init__(self, master, num_threads: int = 4):
        self.master = master
        self.num_threads = num_threads
        self.threads: List[threading.Thread] = []
        self.shared_data = {
            'best_move': None,
            'best_score': float('-inf'),
            'nodes_searched': 0,
            'stop_search': False
        }
        self.lock = threading.Lock()
        
    def start_search(self, board: chess.Board, depth: int):
        """Start parallel search with all threads"""
        self.shared_data['stop_search'] = False
        self.shared_data['best_move'] = None
        self.shared_data['best_score'] = float('-inf')
        self.shared_data['nodes_searched'] = 0
        
        # Create and start threads
        for thread_id in range(self.num_threads):
            thread = threading.Thread(
                target=self._thread_search,
                args=(board.copy(), depth, thread_id)
            )
            self.threads.append(thread)
            thread.start()
            
        # Wait for all threads to complete
        for thread in self.threads:
            thread.join()
            
        return self.shared_data['best_move']
        
    def _thread_search(self, board: chess.Board, depth: int, thread_id: int):
        """Individual thread search function"""
        # Each thread searches with slightly different parameters
        aspiration_window = 10 + thread_id * 2
        null_move_R = 2 + (thread_id % 2)
        
        alpha = -float('inf')
        beta = float('inf')
        
        while not self.shared_data['stop_search']:
            score = self._aspiration_search(board, depth, aspiration_window, null_move_R)
            
            with self.lock:
                if score > self.shared_data['best_score']:
                    self.shared_data['best_score'] = score
                    self.shared_data['best_move'] = self.master.tt.get_pv_line(board)[0]
                    
    def _aspiration_search(self, board: chess.Board, depth: int, 
                          aspiration_window: int, null_move_R: int) -> float:
        """Aspiration window search with thread-specific parameters"""
        alpha = -aspiration_window
        beta = aspiration_window
        
        while True:
            score = self.master.engine._pvs(
                board, depth, alpha, beta, True, 
                null_move_R=null_move_R
            )
            
            if score <= alpha:
                alpha = -float('inf')
                continue
            if score >= beta:
                beta = float('inf')
                continue
                
            return score 