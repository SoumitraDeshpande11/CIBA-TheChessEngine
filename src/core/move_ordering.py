import chess
from typing import List, Tuple, Optional

class MoveOrdering:
    def __init__(self):
        self.history_table = {}
        self.killer_moves = [[None, None] for _ in range(128)]
        
    def order_moves(self, position: chess.Board, moves: List[chess.Move], 
                   tt_move: Optional[chess.Move], ply: int) -> List[chess.Move]:
        """Order moves for better pruning"""
        move_scores: List[Tuple[chess.Move, int]] = []
        
        for move in moves:
            score = 0
            
            # TT move gets highest priority
            if tt_move and move == tt_move:
                score = 2000000
                
            # Captures ordered by MVV-LVA
            elif position.is_capture(move):
                victim = position.piece_at(move.to_square)
                attacker = position.piece_at(move.from_square)
                if victim and attacker:
                    score = 1000000 + (victim.piece_type * 10 - attacker.piece_type)
                    
            # Killer moves
            elif move in self.killer_moves[ply]:
                score = 900000 + self.killer_moves[ply].index(move)
                
            # History heuristic
            else:
                score = self.history_table.get((position.turn, move.from_square, move.to_square), 0)
                
            move_scores.append((move, score))
            
        # Sort moves by score
        move_scores.sort(key=lambda x: x[1], reverse=True)
        return [move for move, _ in move_scores]
        
    def update_history(self, position: chess.Board, move: chess.Move, depth: int):
        """Update history heuristic"""
        key = (position.turn, move.from_square, move.to_square)
        self.history_table[key] = self.history_table.get(key, 0) + depth * depth
        
    def update_killers(self, move: chess.Move, ply: int):
        """Update killer moves"""
        if move != self.killer_moves[ply][0]:
            self.killer_moves[ply][1] = self.killer_moves[ply][0]
            self.killer_moves[ply][0] = move