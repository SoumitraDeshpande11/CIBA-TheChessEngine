import chess
from typing import Tuple

class QuiescenceSearch:
    def __init__(self, evaluator):
        self.evaluator = evaluator
        self.nodes = 0
        self.max_depth = 10  # Maximum quiescence depth
        
    def search(self, position: chess.Board, alpha: float, beta: float, depth: int = 0) -> float:
        """Quiescence search to handle tactical sequences"""
        self.nodes += 1
        
        # Stand-pat score
        stand_pat = self.evaluator.evaluate(position)
        
        # Beta cutoff
        if stand_pat >= beta:
            return beta
            
        # Update alpha
        alpha = max(alpha, stand_pat)
        
        # Maximum depth check
        if depth >= self.max_depth:
            return stand_pat
            
        # Generate and score captures
        captures = self._get_ordered_captures(position)
        
        for move in captures:
            # Delta pruning
            if not self._is_promising_capture(position, move, alpha):
                continue
                
            position.push(move)
            score = -self.search(position, -beta, -alpha, depth + 1)
            position.pop()
            
            if score >= beta:
                return beta
            alpha = max(alpha, score)
            
        return alpha
        
    def _get_ordered_captures(self, position: chess.Board) -> List[chess.Move]:
        """Get and order capture moves"""
        captures = []
        for move in position.legal_moves:
            if position.is_capture(move):
                score = self._score_capture(position, move)
                captures.append((move, score))
                
        captures.sort(key=lambda x: x[1], reverse=True)
        return [move for move, _ in captures]
        
    def _score_capture(self, position: chess.Board, move: chess.Move) -> int:
        """Score captures using MVV-LVA"""
        victim = position.piece_at(move.to_square)
        attacker = position.piece_at(move.from_square)
        
        if not victim or not attacker:
            return 0
            
        return victim.piece_type * 10 - attacker.piece_type 