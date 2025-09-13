"""
Advanced Pruning Techniques for Project Arceus Chess Engine
Implements Multi-cut Pruning and Singular Extensions (Stockfish-style)
"""

import chess
import math
from typing import Optional, Tuple, List, Dict
from constants import *

class AdvancedPruning:
    """
    Advanced pruning techniques for maximum search efficiency:
    - Multi-cut Pruning (Stockfish technique)
    - Singular Extensions (Deep analysis)
    - Internal Iterative Deepening (IID)
    - Enhanced Late Move Pruning
    - Probcut Pruning
    """

    def __init__(self):
        # Multi-cut parameters
        self.multi_cut_depth = 3
        self.multi_cut_margin = 100
        self.multi_cut_tries = 8

        # Singular extension parameters
        self.singular_depth_margin = 2
        self.singular_beta_margin = 50
        self.singular_extension_depth = 1

        # IID parameters
        self.iid_depth_threshold = 4
        self.iid_reduction = 2

        # Probcut parameters
        self.probcut_margin = 200
        self.probcut_depth = 4

        # Statistics
        self.multi_cut_prunes = 0
        self.singular_extensions = 0
        self.iid_searches = 0
        self.probcut_cutoffs = 0

    def try_multi_cut_pruning(self, board: chess.Board, depth: int, beta: int,
                             ply: int, search_func) -> Optional[int]:
        """
        Multi-cut pruning: If several moves fail high, position is likely too good
        Stockfish technique for reducing search tree size
        """

        if depth < self.multi_cut_depth:
            return None

        # Generate and order moves
        moves = self._order_moves_for_multicut(board)
        if len(moves) < self.multi_cut_tries:
            return None

        cutoff_count = 0
        search_depth = depth - self.multi_cut_depth

        # Try first N moves with reduced depth
        for i, move in enumerate(moves[:self.multi_cut_tries]):
            # Validate move is legal first
            if move not in board.legal_moves:
                continue
            board.push(move)

            # Search with reduced depth and narrow window
            score = -search_func(board, search_depth, -beta, -beta + 1, ply + 1, False)[0]

            board.pop()

            # Check for cutoff
            if score >= beta:
                cutoff_count += 1

                # If enough moves cause cutoffs, prune this node
                if cutoff_count >= 3:  # Stockfish uses 3+ cutoffs
                    self.multi_cut_prunes += 1
                    return beta

        return None

    def try_singular_extension(self, board: chess.Board, move: chess.Move,
                              depth: int, beta: int, ply: int,
                              tt_move: Optional[chess.Move],
                              search_func) -> int:
        """
        Singular Extension: Extend search if one move is significantly better
        Deep analysis technique for critical positions
        """

        if (depth < 6 or  # Minimum depth required
            tt_move is None or  # Need TT move
            move != tt_move):  # Only for TT move
            return 0

        # Calculate singular beta (reduced margin)
        singular_beta = beta - self.singular_beta_margin

        # Generate all moves except the TT move
        moves = [m for m in board.legal_moves if m != tt_move]
        if not moves:
            return 0

        # Search all other moves with reduced depth
        reduced_depth = depth - self.singular_depth_margin
        best_score = -INFINITY

        for other_move in moves:
            board.push(other_move)

            score = -search_func(board, reduced_depth, -singular_beta - 1,
                               -singular_beta, ply + 1, False)[0]

            board.pop()

            best_score = max(best_score, score)

            # If any move beats singular beta, no extension
            if score >= singular_beta:
                return 0

        # If no other move is close to TT move, extend
        if best_score < singular_beta:
            self.singular_extensions += 1
            return self.singular_extension_depth

        return 0

    def internal_iterative_deepening(self, board: chess.Board, depth: int,
                                   alpha: int, beta: int, ply: int,
                                   search_func) -> Optional[chess.Move]:
        """
        Internal Iterative Deepening: Get best move estimate for move ordering
        When no TT move available, do shallow search to find good move
        """

        if depth < self.iid_depth_threshold:
            return None

        # Search with reduced depth to get move ordering
        iid_depth = depth - self.iid_reduction
        if iid_depth <= 0:
            return None

        self.iid_searches += 1

        # Perform reduced depth search
        score, best_move = search_func(board, iid_depth, alpha, beta, ply, True)

        return best_move

    def try_probcut_pruning(self, board: chess.Board, depth: int, beta: int,
                           ply: int, search_func) -> Optional[int]:
        """
        Probcut Pruning: If shallow search shows position is much better than beta,
        assume deep search will also beat beta
        """

        if depth < self.probcut_depth:
            return None

        # Calculate probcut beta (higher threshold)
        probcut_beta = beta + self.probcut_margin

        # Get capture moves (most forcing)
        capture_moves = [move for move in board.legal_moves
                        if board.is_capture(move)]

        if not capture_moves:
            return None

        # Search captures with shallow depth
        shallow_depth = depth - 4
        if shallow_depth <= 0:
            return None

        for move in capture_moves[:4]:  # Try first 4 captures
            board.push(move)

            score = -search_func(board, shallow_depth, -probcut_beta - 1,
                               -probcut_beta, ply + 1, False)[0]

            board.pop()

            if score >= probcut_beta:
                self.probcut_cutoffs += 1
                return probcut_beta

        return None

    def enhanced_late_move_pruning(self, board: chess.Board, move: chess.Move,
                                  depth: int, moves_searched: int,
                                  alpha: int, improving: bool) -> bool:
        """
        Enhanced Late Move Pruning with position-dependent thresholds
        """

        if depth >= 6:  # Only for shallow searches
            return False

        if (board.is_capture(move) or  # Don't prune captures
            move.promotion or          # Don't prune promotions
            board.is_check() or        # Don't prune in check
            board.gives_check(move)):  # Don't prune checks
            return False

        # Dynamic threshold based on depth and position
        base_threshold = [0, 3, 6, 12, 18, 27][depth] if depth < 6 else 40

        # Adjust threshold based on position evaluation trend
        threshold = base_threshold
        if not improving:  # Position getting worse
            threshold = int(threshold * 1.5)  # More aggressive pruning

        return moves_searched >= threshold

    def _order_moves_for_multicut(self, board: chess.Board) -> List[chess.Move]:
        """
        Order moves specifically for multi-cut pruning
        Focus on moves most likely to cause cutoffs
        """
        moves = list(board.legal_moves)
        move_scores = []

        for move in moves:
            score = 0

            # Prioritize captures (MVV-LVA)
            if board.is_capture(move):
                victim = board.piece_at(move.to_square)
                attacker = board.piece_at(move.from_square)
                if victim and attacker:
                    victim_value = PIECE_VALUES.get(chess.piece_name(victim.piece_type), 0)
                    attacker_value = PIECE_VALUES.get(chess.piece_name(attacker.piece_type), 0)
                    score = 10000 + victim_value - attacker_value

            # Checks are often good for cutoffs
            if board.gives_check(move):
                score += 5000

            # Promotions
            if move.promotion:
                score += 8000

            # Central moves
            to_file = chess.square_file(move.to_square)
            to_rank = chess.square_rank(move.to_square)
            if 2 <= to_file <= 5 and 2 <= to_rank <= 5:  # Central squares
                score += 100

            move_scores.append((score, move))

        # Sort by score (highest first)
        move_scores.sort(key=lambda x: x[0], reverse=True)
        return [move for score, move in move_scores]

    def should_extend_search(self, board: chess.Board, move: chess.Move,
                           depth: int, ply: int, in_check: bool,
                           tt_move: Optional[chess.Move]) -> int:
        """
        Determine if search should be extended and by how much
        Combines multiple extension techniques
        """
        extension = 0

        # Check extension (most common)
        if in_check:
            extension += 1

        # Singular extension (for TT moves)
        if (tt_move and move == tt_move and depth >= 6):
            # This would need the full singular extension analysis
            # For now, simplified heuristic
            if self._is_likely_singular(board, move):
                extension += 1

        # Passed pawn extension
        if self._is_advanced_passed_pawn(board, move):
            extension += 1

        # Recapture extension
        if self._is_recapture(board, move, ply):
            extension += 1

        # Limit total extensions
        return min(extension, 2)

    def _is_likely_singular(self, board: chess.Board, move: chess.Move) -> bool:
        """
        Heuristic to check if move is likely singular
        (In full implementation, this would use proper singular search)
        """
        # Very forcing moves are often singular
        if (board.gives_check(move) or
            board.is_capture(move) or
            move.promotion):
            return True

        return False

    def _is_advanced_passed_pawn(self, board: chess.Board, move: chess.Move) -> bool:
        """Check if move advances a passed pawn to 6th/7th rank"""
        piece = board.piece_at(move.from_square)
        if not piece or piece.piece_type != chess.PAWN:
            return False

        to_rank = chess.square_rank(move.to_square)

        # White pawn reaching 6th or 7th rank
        if piece.color == chess.WHITE and to_rank >= 5:
            return self._is_passed_pawn(board, move.to_square, chess.WHITE)

        # Black pawn reaching 2nd or 3rd rank
        if piece.color == chess.BLACK and to_rank <= 2:
            return self._is_passed_pawn(board, move.to_square, chess.BLACK)

        return False

    def _is_passed_pawn(self, board: chess.Board, square: int, color: bool) -> bool:
        """Check if pawn is passed (simplified)"""
        file = chess.square_file(square)

        # Check files in front of pawn for enemy pawns
        enemy_color = not color

        if color == chess.WHITE:
            # Check ranks ahead
            for rank in range(chess.square_rank(square) + 1, 8):
                for check_file in [file - 1, file, file + 1]:
                    if 0 <= check_file <= 7:
                        check_square = chess.square(check_file, rank)
                        piece = board.piece_at(check_square)
                        if (piece and piece.color == enemy_color and
                            piece.piece_type == chess.PAWN):
                            return False
        else:
            # Check ranks ahead for black
            for rank in range(chess.square_rank(square) - 1, -1, -1):
                for check_file in [file - 1, file, file + 1]:
                    if 0 <= check_file <= 7:
                        check_square = chess.square(check_file, rank)
                        piece = board.piece_at(check_square)
                        if (piece and piece.color == enemy_color and
                            piece.piece_type == chess.PAWN):
                            return False

        return True

    def _is_recapture(self, board: chess.Board, move: chess.Move, ply: int) -> bool:
        """Check if move is a recapture"""
        if not board.is_capture(move) or ply == 0:
            return False

        # Would need move history to check if this square was just captured
        # For now, simplified heuristic
        return board.is_capture(move)

    def get_pruning_statistics(self) -> Dict[str, int]:
        """Get statistics for all pruning techniques"""
        return {
            'multi_cut_prunes': self.multi_cut_prunes,
            'singular_extensions': self.singular_extensions,
            'iid_searches': self.iid_searches,
            'probcut_cutoffs': self.probcut_cutoffs
        }

    def reset_statistics(self):
        """Reset all pruning statistics"""
        self.multi_cut_prunes = 0
        self.singular_extensions = 0
        self.iid_searches = 0
        self.probcut_cutoffs = 0

class SearchExtensions:
    """
    Comprehensive search extension system
    Implements all major extension techniques used in top engines
    """

    def __init__(self):
        # Extension limits
        self.max_extensions = 16  # Maximum extensions in any line
        self.check_extension = 1
        self.singular_extension = 1
        self.passed_pawn_extension = 1
        self.recapture_extension = 1
        self.mate_threat_extension = 1

        # Statistics
        self.total_extensions = 0
        self.extension_types = {
            'check': 0,
            'singular': 0,
            'passed_pawn': 0,
            'recapture': 0,
            'mate_threat': 0
        }

    def calculate_extensions(self, board: chess.Board, move: chess.Move,
                           depth: int, ply: int, extensions_so_far: int,
                           tt_move: Optional[chess.Move] = None) -> int:
        """
        Calculate total extensions for this move
        """
        if extensions_so_far >= self.max_extensions:
            return 0

        total_extension = 0

        # Check extension - verify move is legal first
        if move in board.legal_moves:
            board.push(move)
            if board.is_check():
                total_extension += self.check_extension
                self.extension_types['check'] += 1
            board.pop()


        # Don't stack too many extensions
        if total_extension > 0:
            self.total_extensions += total_extension
            return min(total_extension, 2)

        # Other extensions only if no check extension

        # Passed pawn extension
        if self._is_critical_pawn_move(board, move):
            total_extension += self.passed_pawn_extension
            self.extension_types['passed_pawn'] += 1

        # Recapture extension
        if self._is_important_recapture(board, move, ply):
            total_extension += self.recapture_extension
            self.extension_types['recapture'] += 1

        # Mate threat extension
        if self._creates_mate_threat(board, move):
            total_extension += self.mate_threat_extension
            self.extension_types['mate_threat'] += 1

        # Limit total extensions
        final_extension = min(total_extension, 2)
        if final_extension > 0:
            self.total_extensions += final_extension

        return final_extension

    def _is_critical_pawn_move(self, board: chess.Board, move: chess.Move) -> bool:
        """Check if pawn move is critical (promotion threat, passed pawn push)"""
        piece = board.piece_at(move.from_square)
        if not piece or piece.piece_type != chess.PAWN:
            return False

        to_rank = chess.square_rank(move.to_square)

        # Promotion threats
        if ((piece.color == chess.WHITE and to_rank == 6) or
            (piece.color == chess.BLACK and to_rank == 1)):
            return True

        # Advanced passed pawn
        if ((piece.color == chess.WHITE and to_rank >= 4) or
            (piece.color == chess.BLACK and to_rank <= 3)):
            return self._is_passed_pawn_simple(board, move)

        return False

    def _is_passed_pawn_simple(self, board: chess.Board, move: chess.Move) -> bool:
        """Simplified passed pawn detection"""
        piece = board.piece_at(move.from_square)
        if not piece or piece.piece_type != chess.PAWN:
            return False

        file = chess.square_file(move.to_square)
        enemy_color = not piece.color

        # Check for enemy pawns that can stop this pawn
        if piece.color == chess.WHITE:
            for rank in range(chess.square_rank(move.to_square), 8):
                for check_file in [file - 1, file, file + 1]:
                    if 0 <= check_file <= 7:
                        square = chess.square(check_file, rank)
                        enemy_piece = board.piece_at(square)
                        if (enemy_piece and enemy_piece.color == enemy_color and
                            enemy_piece.piece_type == chess.PAWN):
                            return False
        else:
            for rank in range(chess.square_rank(move.to_square), -1, -1):
                for check_file in [file - 1, file, file + 1]:
                    if 0 <= check_file <= 7:
                        square = chess.square(check_file, rank)
                        enemy_piece = board.piece_at(square)
                        if (enemy_piece and enemy_piece.color == enemy_color and
                            enemy_piece.piece_type == chess.PAWN):
                            return False

        return True

    def _is_important_recapture(self, board: chess.Board, move: chess.Move, ply: int) -> bool:
        """Check if this is an important recapture"""
        if not board.is_capture(move) or ply < 2:
            return False

        victim = board.piece_at(move.to_square)
        if not victim:
            return False

        # High value recaptures are important
        victim_value = PIECE_VALUES.get(chess.piece_name(victim.piece_type), 0)
        return victim_value >= 500  # Rook or Queen recapture

    def _creates_mate_threat(self, board: chess.Board, move: chess.Move) -> bool:
        """Check if move creates a mate threat"""
        # Validate move is legal first
        if move not in board.legal_moves:
            return False

        board.push(move)

        # Look for mate in 1 threats
        mate_threat = False
        for response in board.legal_moves:
            board.push(response)
            if board.is_checkmate():
                mate_threat = True
                board.pop()
                break
            board.pop()

        board.pop()
        return mate_threat

    def get_extension_statistics(self) -> Dict[str, int]:
        """Get extension statistics"""
        stats = self.extension_types.copy()
        stats['total_extensions'] = self.total_extensions
        return stats

    def reset_statistics(self):
        """Reset extension statistics"""
        self.total_extensions = 0
        for key in self.extension_types:
            self.extension_types[key] = 0
