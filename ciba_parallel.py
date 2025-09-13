import threading
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict
import chess
from constants import SEARCH_CONFIG

class SearchWorker:
    def __init__(self, master, thread_id: int):
        self.master = master
        self.thread_id = thread_id
        self.current_board = None
        self.current_depth = 0
        self.best_move = None
        
    def search_position(self, board: chess.Board, depth: int, alpha: float, beta: float):
        """Search a position with specific bounds"""
        self.current_board = board.copy()
        self.current_depth = depth
        
        # Each thread searches different moves first
        moves = list(board.legal_moves)
        start_idx = self.thread_id % len(moves)
        moves = moves[start_idx:] + moves[:start_idx]
        
        best_score = float('-inf')
        best_move = None
        
        for move in moves:
            board.push(move)
            score = -self.master.engine._pvs(board, depth-1, -beta, -alpha, True)
            board.pop()
            
            if score > best_score:
                best_score = score
                best_move = move
                
            alpha = max(alpha, score)
            if alpha >= beta:
                break
                
        return best_score, best_move

class ParallelSearchManager:
    def __init__(self, master, num_threads: int = 4):
        self.master = master
        self.num_threads = num_threads
        self.workers = [SearchWorker(master, i) for i in range(num_threads)]
        self.thread_pool = ThreadPoolExecutor(max_workers=num_threads)
        self.shared_tt = master.tt  # Shared transposition table
        
    def parallel_search(self, board: chess.Board, depth: int) -> chess.Move:
        """Perform parallel search using multiple threads"""
        futures = []
        split_width = 4  # Number of moves to search in parallel
        
        # Get top moves to search in parallel
        moves = list(board.legal_moves)
        ordered_moves = self.master.move_ordering.order_moves(board, moves, 0)
        top_moves = ordered_moves[:split_width]
        
        # Launch parallel searches
        alpha = float('-inf')
        beta = float('inf')
        step = (beta - alpha) / self.num_threads
        
        for i, move in enumerate(top_moves):
            temp_board = board.copy()
            temp_board.push(move)
            
            # Each thread gets different alpha-beta bounds
            thread_alpha = alpha + i * step
            thread_beta = alpha + (i + 1) * step
            
            future = self.thread_pool.submit(
                self.workers[i % self.num_threads].search_position,
                temp_board, depth-1, thread_alpha, thread_beta
            )
            futures.append((move, future))
            
        # Collect results
        best_score = float('-inf')
        best_move = None
        
        for move, future in futures:
            score, _ = future.result()
            if score > best_score:
                best_score = score
                best_move = move
                
        return best_move 