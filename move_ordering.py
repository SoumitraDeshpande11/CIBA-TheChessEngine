import chess
from typing import List, Tuple, Dict, Optional
from constants import *

class MoveOrdering:
    """
    Move ordering system for efficient alpha-beta search
    Better move ordering leads to more cutoffs and faster search
    """

    def __init__(self):
        # Killer moves - non-capturing moves that caused beta cutoffs
        self.killer_moves: List[List[Optional[chess.Move]]] = [[None, None] for _ in range(MAX_DEPTH)]

        # History heuristic - how often moves are good
        self.history_table = {}

        # Counter-move heuristic - what move follows another move
        self.counter_moves = {}

        # Follow-up move heuristic
        self.followup_moves = {}

        # Piece-to-square history
        self.piece_to_square_history = {}

        # Capture history for MVV-LVA ordering
        self.capture_history = {}

        # Principal variation moves
        self.pv_moves = {}

        # Transposition table move
        self.tt_move = None

    def order_moves(self, board: chess.Board, moves: List[chess.Move],
                   ply: int = 0, tt_move: chess.Move = None,
                   previous_move: chess.Move = None) -> List[Tuple[int, chess.Move]]:
        """
        Order moves by their expected strength
        Returns list of (score, move) tuples sorted by score (highest first)
        """
        if not moves:
            return []

        move_scores = []

        for move in moves:
            score = self._score_move(board, move, ply, tt_move, previous_move)
            move_scores.append((score, move))

        # Sort by score (highest first)
        move_scores.sort(key=lambda x: x[0], reverse=True)
        return move_scores

    def _score_move(self, board: chess.Board, move: chess.Move, ply: int,
                   tt_move: chess.Move = None, previous_move: chess.Move = None) -> int:
        """Score a single move for ordering purposes"""

        # 1. Principal Variation move (from transposition table)
        if tt_move and move == tt_move:
            return SCORE_PV

        # 2. Captures - use MVV-LVA (Most Valuable Victim - Least Valuable Attacker)
        if board.is_capture(move):
            return self._score_capture(board, move)

        # 3. Promotions
        if move.promotion:
            return self._score_promotion(move)

        # 4. Killer moves
        killer_score = self._score_killer_move(move, ply)
        if killer_score > 0:
            return killer_score

        # 5. Counter moves
        if previous_move:
            counter_score = self._score_counter_move(move, previous_move)
            if counter_score > 0:
                return counter_score

        # 6. History heuristic
        history_score = self._score_history_move(board, move)

        # 7. Piece-to-square history
        piece_square_score = self._score_piece_to_square(board, move)

        # 8. Positional scoring for quiet moves
        positional_score = self._score_positional_move(board, move)

        return history_score + piece_square_score + positional_score

    def _score_capture(self, board: chess.Board, move: chess.Move) -> int:
        """Score captures using MVV-LVA and capture history"""
        victim_piece = board.piece_at(move.to_square)
        attacker_piece = board.piece_at(move.from_square)

        if not victim_piece or not attacker_piece:
            return SCORE_CAPTURE

        # Basic MVV-LVA score
        victim_value = PIECE_VALUES.get(chess.piece_name(victim_piece.piece_type), 0)
        attacker_value = PIECE_VALUES.get(chess.piece_name(attacker_piece.piece_type), 0)

        mvv_lva_score = victim_value - (attacker_value // 10)

        # Add capture history bonus
        capture_key = (attacker_piece.piece_type, move.to_square, victim_piece.piece_type)
        capture_bonus = self.capture_history.get(capture_key, 0)

        # Check if capture is safe using Static Exchange Evaluation approximation
        see_score = self._approximate_see(board, move)

        return SCORE_CAPTURE + mvv_lva_score + capture_bonus + see_score

    def _score_promotion(self, move: chess.Move) -> int:
        """Score promotion moves"""
        if not move.promotion:
            return 0

        promotion_piece = move.promotion
        base_score = SCORE_CAPTURE - 100000  # Slightly less than captures

        # Queen promotion is best
        if promotion_piece == chess.QUEEN:
            return base_score + 900
        elif promotion_piece == chess.ROOK:
            return base_score + 500
        elif promotion_piece == chess.BISHOP:
            return base_score + 330
        elif promotion_piece == chess.KNIGHT:
            return base_score + 320
        else:
            return base_score

    def _score_killer_move(self, move: chess.Move, ply: int) -> int:
        """Score killer moves"""
        if ply >= len(self.killer_moves):
            return 0

        if move == self.killer_moves[ply][0]:
            return SCORE_KILLER_1
        elif move == self.killer_moves[ply][1]:
            return SCORE_KILLER_2

        return 0

    def _score_counter_move(self, move: chess.Move, previous_move: chess.Move) -> int:
        """Score counter moves"""
        counter_key = (previous_move.from_square, previous_move.to_square)
        expected_counter = self.counter_moves.get(counter_key)

        if expected_counter and move == expected_counter:
            return SCORE_COUNTER

        return 0

    def _score_history_move(self, board: chess.Board, move: chess.Move) -> int:
        """Score moves based on history heuristic"""
        piece = board.piece_at(move.from_square)
        if not piece:
            return 0

        # History key: (piece_type, color, to_square)
        history_key = (piece.piece_type, piece.color, move.to_square)
        history_score = self.history_table.get(history_key, 0)

        # Normalize to reasonable range
        return min(history_score, SCORE_HISTORY_MAX)

    def _score_piece_to_square(self, board: chess.Board, move: chess.Move) -> int:
        """Score based on piece-to-square history"""
        piece = board.piece_at(move.from_square)
        if not piece:
            return 0

        pts_key = (piece.piece_type, move.to_square)
        return self.piece_to_square_history.get(pts_key, 0)

    def _score_positional_move(self, board: chess.Board, move: chess.Move) -> int:
        """Basic positional scoring for quiet moves"""
        piece = board.piece_at(move.from_square)
        if not piece:
            return 0

        score = 0

        # Prefer moving pieces towards the center
        to_file = chess.square_file(move.to_square)
        to_rank = chess.square_rank(move.to_square)

        # Distance from center (3.5, 3.5)
        center_distance = abs(to_file - 3.5) + abs(to_rank - 3.5)
        center_bonus = int((7 - center_distance) * 2)
        score += center_bonus

        # Prefer advancing pawns
        if piece.piece_type == chess.PAWN:
            if piece.color == chess.WHITE:
                advancement_bonus = chess.square_rank(move.to_square) * 3
            else:
                advancement_bonus = (7 - chess.square_rank(move.to_square)) * 3
            score += advancement_bonus

        # Prefer developing knights and bishops in opening
        if piece.piece_type in [chess.KNIGHT, chess.BISHOP]:
            if piece.color == chess.WHITE:
                if chess.square_rank(move.from_square) == 0:  # From back rank
                    score += 15
            else:
                if chess.square_rank(move.from_square) == 7:  # From back rank
                    score += 15

        return score

    def _approximate_see(self, board: chess.Board, move: chess.Move) -> int:
        """
        Approximate Static Exchange Evaluation
        Simplified version - just check if the square is defended
        """
        if not board.is_capture(move):
            return 0

        # Check if the to_square is defended by opponent
        opponent_color = not board.turn
        defenders = board.attackers(opponent_color, move.to_square)

        if not defenders:
            return 50  # Safe capture

        attacker_piece = board.piece_at(move.from_square)
        victim_piece = board.piece_at(move.to_square)

        if not attacker_piece or not victim_piece:
            return 0

        attacker_value = PIECE_VALUES.get(chess.piece_name(attacker_piece.piece_type), 0)
        victim_value = PIECE_VALUES.get(chess.piece_name(victim_piece.piece_type), 0)

        # Simple approximation: if victim is more valuable, probably good
        if victim_value > attacker_value:
            return 25
        elif victim_value < attacker_value:
            return -25
        else:
            return 0

    def update_killer_move(self, move: chess.Move, ply: int):
        """Update killer moves table"""
        if ply >= len(self.killer_moves):
            return

        # Don't store captures as killer moves
        # (they're already ordered highly)
        killers = self.killer_moves[ply]

        if move != killers[0]:
            killers[1] = killers[0]
            killers[0] = move

    def update_history(self, board: chess.Board, move: chess.Move, depth: int, cutoff: bool):
        """Update history heuristic"""
        piece = board.piece_at(move.from_square)
        if not piece:
            return

        history_key = (piece.piece_type, piece.color, move.to_square)

        if cutoff:
            # Good move - increase history score
            bonus = depth * depth
            self.history_table[history_key] = self.history_table.get(history_key, 0) + bonus
        else:
            # Bad move - decrease history score
            penalty = depth
            self.history_table[history_key] = self.history_table.get(history_key, 0) - penalty

        # Prevent overflow
        self.history_table[history_key] = max(-SCORE_HISTORY_MAX,
                                            min(SCORE_HISTORY_MAX,
                                               self.history_table[history_key]))

    def update_counter_move(self, move: chess.Move, previous_move: chess.Move):
        """Update counter move heuristic"""
        if previous_move:
            counter_key = (previous_move.from_square, previous_move.to_square)
            self.counter_moves[counter_key] = move

    def update_capture_history(self, board: chess.Board, move: chess.Move, good_capture: bool):
        """Update capture history"""
        if not board.is_capture(move):
            return

        attacker_piece = board.piece_at(move.from_square)
        victim_piece = board.piece_at(move.to_square)

        if not attacker_piece or not victim_piece:
            return

        capture_key = (attacker_piece.piece_type, move.to_square, victim_piece.piece_type)

        if good_capture:
            self.capture_history[capture_key] = self.capture_history.get(capture_key, 0) + 1
        else:
            self.capture_history[capture_key] = self.capture_history.get(capture_key, 0) - 1

    def clear_history(self):
        """Clear all history tables (call between games)"""
        self.history_table.clear()
        self.counter_moves.clear()
        self.followup_moves.clear()
        self.piece_to_square_history.clear()
        self.capture_history.clear()

        # Reset killer moves
        for i in range(len(self.killer_moves)):
            self.killer_moves[i] = [None, None]

    def age_history(self, factor: float = 0.9):
        """Age history tables to prevent old data from dominating"""
        # Age history heuristic
        for key in self.history_table:
            self.history_table[key] = int(self.history_table[key] * factor)

        # Age capture history
        for key in self.capture_history:
            self.capture_history[key] = int(self.capture_history[key] * factor)

    def get_move_score_breakdown(self, board: chess.Board, move: chess.Move, ply: int) -> Dict[str, int]:
        """Get detailed breakdown of move scoring (for debugging)"""
        breakdown = {}

        if board.is_capture(move):
            breakdown['capture'] = self._score_capture(board, move)
        else:
            breakdown['capture'] = 0

        if move.promotion:
            breakdown['promotion'] = self._score_promotion(move)
        else:
            breakdown['promotion'] = 0

        breakdown['killer'] = self._score_killer_move(move, ply)
        breakdown['history'] = self._score_history_move(board, move)
        breakdown['piece_to_square'] = self._score_piece_to_square(board, move)
        breakdown['positional'] = self._score_positional_move(board, move)

        breakdown['total'] = sum(breakdown.values())

        return breakdown
