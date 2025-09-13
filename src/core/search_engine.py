import chess
from typing import Tuple, List, Optional
import numpy as np

class SearchEngine:
    def __init__(self):
        self.nodes = 0
        self.tt = {}  # Transposition table
        self.pv_table: List[chess.Move] = []
        self.killer_moves = [[None, None] for _ in range(128)]
        self.history_table = np.zeros((2, 64, 64), dtype=np.int32)
        
    def search(self, position: chess.Board, depth: int) -> Tuple[chess.Move, float]:
        """Main search function"""
        self.nodes = 0
        alpha = float('-inf')
        beta = float('inf')
        
        # Iterative deepening
        for current_depth in range(1, depth + 1):
            score = self._alpha_beta(position, current_depth, alpha, beta, True)
            
            # Store principal variation
            self.pv_table = self._extract_pv(position)
            
            # Update aspiration windows
            alpha = score - 50
            beta = score + 50
            
        return self.pv_table[0], score
        
    def _alpha_beta(self, position: chess.Board, depth: int, alpha: float, beta: float, is_pv: bool) -> float:
        """Alpha-beta search with pruning"""
        self.nodes += 1
        
        # Base cases
        if depth <= 0:
            return self._quiescence(position, alpha, beta)
            
        if position.is_game_over():
            return self._evaluate_terminal(position)
            
        # Null move pruning
        if not is_pv and depth >= 3 and not position.is_check():
            position.push(chess.Move.null())
            null_score = -self._alpha_beta(position, depth - 3, -beta, -beta + 1, False)
            position.pop()
            if null_score >= beta:
                return beta
                
        # Move ordering
        moves = self._order_moves(position)
        best_score = float('-inf')
        
        # Search all moves
        for move in moves:
            position.push(move)
            score = -self._alpha_beta(position, depth - 1, -beta, -alpha, is_pv)
            position.pop()
            
            if score > best_score:
                best_score = score
                if score > alpha:
                    alpha = score
                    if score >= beta:
                        # Update killer moves and history
                        self._update_killers(move, depth)
                        self._update_history(move, depth)
                        return beta
                        
        return best_score 