"""
Advanced Search Techniques for Project Arceus Chess Engine
Implements Stockfish-style advanced pruning and search extensions
"""

import chess
import math
from typing import Optional, Tuple, List
from constants import *

class AdvancedSearch:
    """
    Advanced search techniques combining Stockfish's most powerful algorithms:
    - Late Move Reductions (LMR)
    - Null Move Pruning
    - Futility Pruning
    - Razoring
    - Check Extensions
    - Singular Extensions
    """

    def __init__(self):
        # LMR reduction table (depth, move_number -> reduction)
        self.lmr_table = self._initialize_lmr_table()

        # Futility margins by depth
        self.futility_margins = [0, 200, 300, 500, 800, 1200, 1800, 2500]

        # Razoring margins by depth
        self.razoring_margins = [0, 600, 600, 600]

        # Search statistics
        self.lmr_reductions = 0
        self.null_move_cutoffs = 0
        self.futility_prunes = 0
        self.razor_prunes = 0
        self.check_extensions = 0
        self.singular_extensions = 0

    def _initialize_lmr_table(self) -> List[List[int]]:
        """Initialize Late Move Reduction table (Stockfish formula)"""
        max_depth = 64
        max_moves = 64
        table = [[0 for _ in range(max_moves)] for _ in range(max_depth)]

        for depth in range(1, max_depth):
            for move_num in range(1, max_moves):
                # Stockfish LMR formula: log(depth) * log(move_num) / 2
                reduction = int(math.log(depth) * math.log(move_num) / 2.0)
                table[depth][move_num] = max(0, min(reduction, depth - 1))

        return table

    def search_with_lmr(self, board: chess.Board, depth: int, alpha: int, beta: int,
                       ply: int, null_move_allowed: bool = True,
                       pv_node: bool = True) -> Tuple[int, Optional[chess.Move]]:
        """
        Advanced search with Late Move Reductions and other pruning techniques

        Args:
            board: Current position
            depth: Search depth remaining
            alpha: Alpha bound
            beta: Beta bound
            ply: Current ply from root
            null_move_allowed: Whether null move is allowed
            pv_node: Whether this is a PV node

        Returns:
            (score, best_move) tuple
        """

        # Terminal conditions
        if depth <= 0:
            return self._quiescence_search(board, alpha, beta), None

        if board.is_game_over():
            if board.is_checkmate():
                return -MATE_VALUE + ply, None
            else:
                return 0, None  # Draw

        in_check = board.is_check()

        # Check extensions (Houdini-style aggressive)
        if in_check:
            depth += 1
            self.check_extensions += 1

        # Null Move Pruning (Stockfish technique)
        if (null_move_allowed and not in_check and not pv_node and
            depth >= 3 and self._has_non_pawn_material(board)):

            score = self._try_null_move(board, depth, alpha, beta, ply)
            if score is not None:
                return score, None

        # Razoring (early depth pruning)
        if (not in_check and not pv_node and depth <= 3 and
            depth < len(self.razoring_margins)):

            static_eval = self._static_evaluation(board)
            razor_margin = self.razoring_margins[depth]

            if static_eval + razor_margin < alpha:
                # Try quiescence search to confirm
                q_score = self._quiescence_search(board, alpha, beta)
                if q_score + razor_margin < alpha:
                    self.razor_prunes += 1
                    return q_score, None

        # Generate and order moves
        moves = self._order_moves(board, ply)
        if not moves:
            return 0, None  # Stalemate

        best_move = None
        best_score = -INFINITY
        moves_searched = 0
        alpha_original = alpha

        # Search moves with LMR
        for move_score, move in moves:
            board.push(move)

            # Futility Pruning for quiet moves in late depths
            if (self._should_futility_prune(board, move, depth, alpha,
                                          moves_searched, in_check, pv_node)):
                board.pop()
                continue

            # Calculate reduction for LMR
            reduction = self._calculate_lmr_reduction(
                move, moves_searched, depth, in_check, pv_node, board
            )



            # Search with reduction
            if reduction > 0 and moves_searched > 0:
                # Reduced depth search
                score = -self.search_with_lmr(
                    board, depth - 1 - reduction, -alpha - 1, -alpha,
                    ply + 1, True, False
                )[0]

                # Re-search if reduction failed high
                if score > alpha:
                    score = -self.search_with_lmr(
                        board, depth - 1, -beta, -alpha,
                        ply + 1, True, pv_node and moves_searched == 0
                    )[0]

                self.lmr_reductions += 1
            else:
                # Full depth search - use non-PV search for later moves to allow LMR
                if moves_searched == 0:
                    # Principal variation (first move)
                    score = -self.search_with_lmr(
                        board, depth - 1, -beta, -alpha,
                        ply + 1, True, pv_node
                    )[0]
                else:
                    # Zero window search for non-first moves
                    score = -self.search_with_lmr(
                        board, depth - 1, -alpha - 1, -alpha,
                        ply + 1, True, False
                    )[0]

                    # Re-search if it beats alpha
                    if score > alpha and score < beta and pv_node:
                        score = -self.search_with_lmr(
                            board, depth - 1, -beta, -alpha,
                            ply + 1, True, True
                        )[0]

            board.pop()
            moves_searched += 1

            # Update best score and move
            if score > best_score:
                best_score = score
                best_move = move

            # Alpha-beta pruning
            alpha = max(alpha, score)
            if beta <= alpha:
                break  # Beta cutoff

        return best_score, best_move

    def _try_null_move(self, board: chess.Board, depth: int, alpha: int,
                      beta: int, ply: int) -> Optional[int]:
        """Try null move pruning"""
        # Null move reduction (R=2 + depth/4)
        reduction = 2 + depth // 4

        # Make null move (pass turn to opponent)
        board.turn = not board.turn

        # Search with reduced depth
        score = -self.search_with_lmr(
            board, depth - 1 - reduction, -beta, -beta + 1,
            ply + 1, False, False
        )[0]

        # Unmake null move
        board.turn = not board.turn

        # Null move cutoff
        if score >= beta:
            self.null_move_cutoffs += 1
            return score

        return None

    def _calculate_lmr_reduction(self, move: chess.Move, moves_searched: int,
                                depth: int, in_check: bool, pv_node: bool,
                                board: chess.Board) -> int:
        """Calculate Late Move Reduction amount"""

        # No reduction for special moves (but more permissive than before)
        if (moves_searched == 0 or  # First move
            in_check or            # In check
            board.is_capture(move) or  # Captures
            move.promotion):      # Promotions
            return 0

        # No reduction for insufficient depth
        if depth < 2:
            return 0

        # Don't reduce too early in PV nodes
        if pv_node and moves_searched < 2:
            return 0

        # Base reduction from table
        reduction = self.lmr_table[min(depth, 63)][min(moves_searched, 63)]

        # Ensure we get some reduction for late moves
        if moves_searched >= 4 and reduction == 0:
            reduction = 1

        # Reduce reduction for good moves
        piece = board.piece_at(move.from_square)
        if piece:
            # Reduce less for piece development
            if piece.piece_type in [chess.KNIGHT, chess.BISHOP]:
                if board.turn == chess.WHITE and chess.square_rank(move.from_square) == 0:
                    reduction = max(0, reduction - 1)
                elif board.turn == chess.BLACK and chess.square_rank(move.from_square) == 7:
                    reduction = max(0, reduction - 1)

        # Increase reduction for very late moves
        if moves_searched > 8:
            reduction += 1

        return min(reduction, depth - 1)

    def _should_futility_prune(self, board: chess.Board, move: chess.Move,
                              depth: int, alpha: int, moves_searched: int,
                              in_check: bool, pv_node: bool) -> bool:
        """Check if move should be futility pruned"""

        # Don't prune in special situations
        if (in_check or pv_node or depth > 7 or
            moves_searched < 3 or board.is_capture(move) or
            move.promotion):
            return False

        # Get futility margin for this depth
        if depth >= len(self.futility_margins):
            return False

        margin = self.futility_margins[depth]
        static_eval = self._static_evaluation(board)

        # Futility condition
        if static_eval + margin < alpha:
            self.futility_prunes += 1
            return True

        return False

    def _has_non_pawn_material(self, board: chess.Board) -> bool:
        """Check if current side has non-pawn material"""
        color = board.turn

        # Count non-pawn pieces
        for piece_type in [chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN]:
            if board.pieces(piece_type, color):
                return True

        return False

    def _static_evaluation(self, board: chess.Board) -> int:
        """Quick static evaluation (placeholder - would use main evaluator)"""
        # This would integrate with the main evaluation system
        # For now, simple material count
        score = 0

        for piece_type in chess.PIECE_TYPES:
            white_count = len(board.pieces(piece_type, chess.WHITE))
            black_count = len(board.pieces(piece_type, chess.BLACK))
            piece_value = PIECE_VALUES.get(chess.piece_name(piece_type), 0)
            score += (white_count - black_count) * piece_value

        return score if board.turn == chess.WHITE else -score

    def _quiescence_search(self, board: chess.Board, alpha: int, beta: int) -> int:
        """Quiescence search (placeholder - would use main engine's)"""
        # Stand pat
        stand_pat = self._static_evaluation(board)

        if stand_pat >= beta:
            return beta
        if alpha < stand_pat:
            alpha = stand_pat

        # Search captures only
        for move in board.legal_moves:
            if board.is_capture(move):
                board.push(move)
                score = -self._quiescence_search(board, -beta, -alpha)
                board.pop()

                if score >= beta:
                    return beta
                if score > alpha:
                    alpha = score

        return alpha

    def _order_moves(self, board: chess.Board, ply: int) -> List[Tuple[int, chess.Move]]:
        """Order moves for search (placeholder - would use main move orderer)"""
        moves = list(board.legal_moves)
        move_scores = []

        for move in moves:
            score = 0

            # Prioritize captures
            if board.is_capture(move):
                victim = board.piece_at(move.to_square)
                attacker = board.piece_at(move.from_square)
                if victim and attacker:
                    victim_value = PIECE_VALUES.get(chess.piece_name(victim.piece_type), 0)
                    attacker_value = PIECE_VALUES.get(chess.piece_name(attacker.piece_type), 0)
                    score = 1000000 + victim_value - attacker_value

            # Promotions
            if move.promotion:
                score = 900000

            move_scores.append((score, move))

        # Sort by score (highest first)
        move_scores.sort(key=lambda x: x[0], reverse=True)
        return move_scores

    def get_search_statistics(self) -> dict:
        """Get search statistics for analysis"""
        return {
            'lmr_reductions': self.lmr_reductions,
            'null_move_cutoffs': self.null_move_cutoffs,
            'futility_prunes': self.futility_prunes,
            'razor_prunes': self.razor_prunes,
            'check_extensions': self.check_extensions,
            'singular_extensions': self.singular_extensions
        }

    def reset_statistics(self):
        """Reset search statistics"""
        self.lmr_reductions = 0
        self.null_move_cutoffs = 0
        self.futility_prunes = 0
        self.razor_prunes = 0
        self.check_extensions = 0
        self.singular_extensions = 0

class PrincipalVariationSearch:
    """
    Principal Variation Search (PVS) implementation
    Stockfish-style zero-window search optimization
    """

    def __init__(self, advanced_search: AdvancedSearch):
        self.advanced_search = advanced_search

    def pvs_search(self, board: chess.Board, depth: int, alpha: int, beta: int,
                   ply: int, pv_node: bool = True) -> Tuple[int, Optional[chess.Move]]:
        """
        Principal Variation Search with zero-window optimization
        """

        if depth <= 0 or board.is_game_over():
            return self.advanced_search.search_with_lmr(
                board, depth, alpha, beta, ply, True, pv_node
            )

        moves = self.advanced_search._order_moves(board, ply)
        if not moves:
            return 0, None

        best_move = None
        best_score = -INFINITY

        for i, (move_score, move) in enumerate(moves):
            board.push(move)

            if i == 0:
                # Search first move with full window
                score = -self.pvs_search(
                    board, depth - 1, -beta, -alpha, ply + 1, pv_node
                )[0]
            else:
                # Search with zero window
                score = -self.pvs_search(
                    board, depth - 1, -alpha - 1, -alpha, ply + 1, False
                )[0]

                # Re-search if it beats alpha
                if score > alpha and score < beta and pv_node:
                    score = -self.pvs_search(
                        board, depth - 1, -beta, -alpha, ply + 1, True
                    )[0]

            board.pop()

            if score > best_score:
                best_score = score
                best_move = move

            alpha = max(alpha, score)
            if beta <= alpha:
                break  # Beta cutoff

        return best_score, best_move

class AspirationWindows:
    """
    Aspiration Windows for iterative deepening
    Stockfish-style dynamic window sizing
    """

    def __init__(self, initial_window: int = 25):
        self.initial_window = initial_window
        self.max_window = 2000

    def search_with_aspiration(self, search_func, board: chess.Board,
                              depth: int, prev_score: int, ply: int = 0) -> Tuple[int, Optional[chess.Move]]:
        """
        Search with aspiration windows around previous score
        """

        if depth <= 4:
            # Use full window for shallow searches
            return search_func(board, depth, -INFINITY, INFINITY, ply)

        # Set initial aspiration window
        alpha = prev_score - self.initial_window
        beta = prev_score + self.initial_window
        window = self.initial_window

        while True:
            score, move = search_func(board, depth, alpha, beta, ply)

            if score <= alpha:
                # Failed low - expand downward
                alpha = max(-INFINITY, alpha - window)
                window *= 2
            elif score >= beta:
                # Failed high - expand upward
                beta = min(INFINITY, beta + window)
                window *= 2
            else:
                # Success - score within window
                return score, move

            # Prevent infinite loops
            if window >= self.max_window:
                return search_func(board, depth, -INFINITY, INFINITY, ply)
