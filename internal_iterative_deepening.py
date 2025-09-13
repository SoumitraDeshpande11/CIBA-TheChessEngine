"""
Internal Iterative Deepening (IID) for Project Arceus Chess Engine
Implements Stockfish-style IID for better move ordering when no hash move available
"""

import chess
import time
from typing import Optional, Tuple, List, Dict, Any
from constants import *

class InternalIterativeDeepening:
    """
    Internal Iterative Deepening implementation
    Used when no transposition table move is available for move ordering
    """

    def __init__(self):
        # IID parameters
        self.min_depth_for_iid = 4
        self.iid_reduction = 2
        self.max_iid_depth = 8

        # PV-node vs non-PV parameters
        self.pv_iid_depth_threshold = 5
        self.non_pv_iid_depth_threshold = 8

        # Statistics
        self.iid_calls = 0
        self.iid_successes = 0
        self.iid_time_spent = 0.0
        self.iid_nodes_searched = 0

    def should_do_iid(self, depth: int, is_pv_node: bool, tt_move: Optional[chess.Move],
                     in_check: bool) -> bool:
        """
        Determine if Internal Iterative Deepening should be performed

        Args:
            depth: Current search depth
            is_pv_node: Whether this is a PV node
            tt_move: Move from transposition table (None if no hash move)
            in_check: Whether position is in check

        Returns:
            True if IID should be performed
        """

        # Don't do IID if we already have a hash move
        if tt_move is not None:
            return False

        # Don't do IID in check (too dangerous to spend time)
        if in_check:
            return False

        # Different thresholds for PV vs non-PV nodes
        if is_pv_node:
            return depth >= self.pv_iid_depth_threshold
        else:
            return depth >= self.non_pv_iid_depth_threshold

    def perform_iid(self, board: chess.Board, depth: int, alpha: int, beta: int,
                   ply: int, is_pv_node: bool, search_function) -> Optional[chess.Move]:
        """
        Perform Internal Iterative Deepening to find best move for ordering

        Args:
            board: Current position
            depth: Current search depth
            alpha: Alpha bound
            beta: Beta bound
            ply: Current ply from root
            is_pv_node: Whether this is a PV node
            search_function: The main search function to use

        Returns:
            Best move found by IID, or None if no move found
        """

        start_time = time.time()
        self.iid_calls += 1

        # Calculate IID depth
        iid_depth = max(1, depth - self.iid_reduction)
        iid_depth = min(iid_depth, self.max_iid_depth)

        # Different search parameters for PV vs non-PV
        if is_pv_node:
            # Full window search for PV nodes
            score, best_move = search_function(board, iid_depth, alpha, beta, ply)
        else:
            # Null window search for non-PV nodes (faster)
            score, best_move = search_function(board, iid_depth, beta - 1, beta, ply)

        # Record statistics
        self.iid_time_spent += time.time() - start_time
        if best_move is not None:
            self.iid_successes += 1

        return best_move

    def enhanced_iid_with_staged_search(self, board: chess.Board, depth: int,
                                      alpha: int, beta: int, ply: int,
                                      is_pv_node: bool, search_function) -> Tuple[Optional[chess.Move], List[chess.Move]]:
        """
        Enhanced IID that returns both best move and ordered move list
        Uses staged deepening for better move ordering

        Returns:
            Tuple of (best_move, ordered_moves_list)
        """

        start_time = time.time()
        self.iid_calls += 1

        # Start with basic move ordering
        moves = self._get_basic_ordered_moves(board)
        if not moves:
            return None, []

        best_move = None
        move_scores = {}

        # Staged deepening: search at increasing depths
        max_iid_depth = min(depth - 1, self.max_iid_depth)

        for current_depth in range(1, max_iid_depth + 1):
            if time.time() - start_time > 0.1:  # Time limit for IID
                break

            # Search current depth
            temp_best = None
            temp_best_score = -INFINITY

            # Try moves in current order
            for move in moves[:8]:  # Limit to top 8 moves for efficiency
                board.push(move)

                if is_pv_node and move == moves[0]:
                    # Full window for first move in PV
                    score = -search_function(board, current_depth - 1, -beta, -alpha, ply + 1)[0]
                else:
                    # Null window search
                    score = -search_function(board, current_depth - 1, -alpha - 1, -alpha, ply + 1)[0]

                board.pop()

                move_scores[move] = score

                if score > temp_best_score:
                    temp_best_score = score
                    temp_best = move

            # Update best move
            if temp_best is not None:
                best_move = temp_best

            # Re-order moves based on scores
            moves = self._reorder_moves_by_scores(moves, move_scores)

        # Record statistics
        self.iid_time_spent += time.time() - start_time
        if best_move is not None:
            self.iid_successes += 1

        return best_move, moves

    def _get_basic_ordered_moves(self, board: chess.Board) -> List[chess.Move]:
        """
        Get basic move ordering for IID
        """
        moves = list(board.legal_moves)
        move_scores = []

        for move in moves:
            score = 0

            # Captures (MVV-LVA)
            if board.is_capture(move):
                victim = board.piece_at(move.to_square)
                attacker = board.piece_at(move.from_square)
                if victim and attacker:
                    victim_value = PIECE_VALUES.get(chess.piece_name(victim.piece_type), 0)
                    attacker_value = PIECE_VALUES.get(chess.piece_name(attacker.piece_type), 0)
                    score = 10000 + victim_value - attacker_value

            # Promotions
            if move.promotion:
                promotion_value = PIECE_VALUES.get(chess.piece_name(move.promotion), 0)
                score = 9000 + promotion_value

            # Checks
            if board.gives_check(move):
                score += 5000

            # Castle
            if board.is_castling(move):
                score += 3000

            # Center control
            to_square = move.to_square
            file, rank = chess.square_file(to_square), chess.square_rank(to_square)
            if 2 <= file <= 5 and 2 <= rank <= 5:
                score += 100

            move_scores.append((score, move))

        # Sort by score
        move_scores.sort(key=lambda x: x[0], reverse=True)
        return [move for score, move in move_scores]

    def _reorder_moves_by_scores(self, moves: List[chess.Move],
                               scores: Dict[chess.Move, int]) -> List[chess.Move]:
        """
        Reorder moves based on search scores
        """
        move_score_pairs = []

        for move in moves:
            score = scores.get(move, -INFINITY)
            move_score_pairs.append((score, move))

        # Sort by score (highest first)
        move_score_pairs.sort(key=lambda x: x[0], reverse=True)
        return [move for score, move in move_score_pairs]

    def get_iid_statistics(self) -> Dict[str, Any]:
        """
        Get IID statistics for analysis
        """
        success_rate = (self.iid_successes / self.iid_calls * 100) if self.iid_calls > 0 else 0
        avg_time = self.iid_time_spent / self.iid_calls if self.iid_calls > 0 else 0

        return {
            'iid_calls': self.iid_calls,
            'iid_successes': self.iid_successes,
            'success_rate': f"{success_rate:.1f}%",
            'total_time_spent': f"{self.iid_time_spent:.3f}s",
            'average_time_per_call': f"{avg_time:.4f}s",
            'nodes_searched': self.iid_nodes_searched
        }

    def reset_statistics(self):
        """Reset IID statistics"""
        self.iid_calls = 0
        self.iid_successes = 0
        self.iid_time_spent = 0.0
        self.iid_nodes_searched = 0

class EnhancedSearchInfrastructure:
    """
    Enhanced search infrastructure combining IID with other search improvements
    """

    def __init__(self):
        self.iid = InternalIterativeDeepening()

        # Search parameters
        self.enable_iid = True
        self.enable_probcut = True
        self.enable_multi_cut = True

        # Move ordering improvements
        self.killer_moves = {}  # ply -> [move1, move2]
        self.history_scores = {}  # (from_square, to_square) -> score
        self.counter_moves = {}  # last_move -> counter_move

        # Search statistics
        self.nodes_searched = 0
        self.cutoffs_at_first_move = 0
        self.total_cutoffs = 0

    def enhanced_move_ordering(self, board: chess.Board, ply: int,
                             tt_move: Optional[chess.Move],
                             last_move: Optional[chess.Move]) -> List[chess.Move]:
        """
        Enhanced move ordering using multiple techniques
        """
        moves = list(board.legal_moves)
        if not moves:
            return []

        move_scores = []

        for move in moves:
            score = 0

            # Transposition table move (highest priority)
            if tt_move and move == tt_move:
                score = 1000000

            # Captures (MVV-LVA)
            elif board.is_capture(move):
                victim = board.piece_at(move.to_square)
                attacker = board.piece_at(move.from_square)
                if victim and attacker:
                    victim_value = PIECE_VALUES.get(chess.piece_name(victim.piece_type), 0)
                    attacker_value = PIECE_VALUES.get(chess.piece_name(attacker.piece_type), 0)
                    score = 100000 + victim_value - attacker_value

            # Killer moves
            elif ply in self.killer_moves:
                killers = self.killer_moves[ply]
                if move in killers:
                    score = 90000 - killers.index(move) * 1000

            # Counter moves
            elif last_move and last_move in self.counter_moves:
                if move == self.counter_moves[last_move]:
                    score = 80000

            # History heuristic
            else:
                history_key = (move.from_square, move.to_square)
                score = self.history_scores.get(history_key, 0)

            # Add positional bonuses
            score += self._get_positional_bonus(board, move)

            move_scores.append((score, move))

        # Sort by score (highest first)
        move_scores.sort(key=lambda x: x[0], reverse=True)
        return [move for score, move in move_scores]

    def _get_positional_bonus(self, board: chess.Board, move: chess.Move) -> int:
        """
        Get positional bonus for move ordering
        """
        bonus = 0

        # Promotions
        if move.promotion:
            promotion_value = PIECE_VALUES.get(chess.piece_name(move.promotion), 0)
            bonus += 5000 + promotion_value

        # Checks
        if board.gives_check(move):
            bonus += 4000

        # Castling
        if board.is_castling(move):
            bonus += 3000

        # Piece development (early game)
        piece = board.piece_at(move.from_square)
        if piece and piece.piece_type in [chess.KNIGHT, chess.BISHOP]:
            from_rank = chess.square_rank(move.from_square)
            if ((piece.color == chess.WHITE and from_rank == 0) or
                (piece.color == chess.BLACK and from_rank == 7)):
                bonus += 1000

        # Center control
        to_file = chess.square_file(move.to_square)
        to_rank = chess.square_rank(move.to_square)
        if 2 <= to_file <= 5 and 2 <= to_rank <= 5:
            bonus += 200

        return bonus

    def update_killer_moves(self, ply: int, move: chess.Move):
        """
        Update killer moves heuristic
        """
        if ply not in self.killer_moves:
            self.killer_moves[ply] = []

        killers = self.killer_moves[ply]

        # Add new killer, maintaining max 2 killers per ply
        if move not in killers:
            killers.insert(0, move)
            if len(killers) > 2:
                killers.pop()

    def update_history_scores(self, move: chess.Move, depth: int, cutoff: bool):
        """
        Update history scores for move ordering
        """
        history_key = (move.from_square, move.to_square)

        if history_key not in self.history_scores:
            self.history_scores[history_key] = 0

        # Increase score for moves that cause cutoffs
        if cutoff:
            self.history_scores[history_key] += depth * depth
        else:
            # Decrease score for moves that don't cause cutoffs
            self.history_scores[history_key] -= depth

        # Prevent scores from growing too large
        if abs(self.history_scores[history_key]) > 10000:
            self.history_scores[history_key] //= 2

    def update_counter_moves(self, last_move: chess.Move, counter_move: chess.Move):
        """
        Update counter move heuristic
        """
        self.counter_moves[last_move] = counter_move

    def record_cutoff(self, move_number: int):
        """
        Record beta cutoff statistics
        """
        self.total_cutoffs += 1
        if move_number == 0:
            self.cutoffs_at_first_move += 1

    def get_move_ordering_statistics(self) -> Dict[str, Any]:
        """
        Get move ordering statistics
        """
        first_move_cutoff_rate = 0
        if self.total_cutoffs > 0:
            first_move_cutoff_rate = self.cutoffs_at_first_move / self.total_cutoffs * 100

        return {
            'total_cutoffs': self.total_cutoffs,
            'first_move_cutoffs': self.cutoffs_at_first_move,
            'first_move_cutoff_rate': f"{first_move_cutoff_rate:.1f}%",
            'killer_moves_stored': len(self.killer_moves),
            'history_entries': len(self.history_scores),
            'counter_moves_stored': len(self.counter_moves),
            'nodes_searched': self.nodes_searched
        }

    def clear_search_data(self):
        """
        Clear search data (typically called between games)
        """
        self.killer_moves.clear()
        self.history_scores.clear()
        self.counter_moves.clear()
        self.nodes_searched = 0
        self.cutoffs_at_first_move = 0
        self.total_cutoffs = 0
        self.iid.reset_statistics()

    def age_history_scores(self, factor: float = 0.9):
        """
        Age history scores to prevent old data from dominating
        """
        for key in self.history_scores:
            self.history_scores[key] = int(self.history_scores[key] * factor)

        # Remove very small scores
        keys_to_remove = [key for key, score in self.history_scores.items()
                         if abs(score) < 10]
        for key in keys_to_remove:
            del self.history_scores[key]

    def get_comprehensive_statistics(self) -> Dict[str, Any]:
        """
        Get comprehensive statistics for all search infrastructure components
        """
        stats = {
            'iid_stats': self.iid.get_iid_statistics(),
            'move_ordering_stats': self.get_move_ordering_statistics()
        }

        return stats
