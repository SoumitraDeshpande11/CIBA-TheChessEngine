import chess
import numpy as np
from typing import Dict, List, Tuple
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from constants import *

class Evaluation:
    """
    Comprehensive chess position evaluation system
    Combines material, positional, tactical, and strategic factors
    """

    def __init__(self):
        # Evaluation weights for different phases
        self.phase_weights = {
            'opening': {'material': 0.8, 'development': 0.4, 'king_safety': 0.3, 'center': 0.3},
            'middlegame': {'material': 1.0, 'tactics': 0.6, 'king_safety': 0.8, 'pawn_structure': 0.5},
            'endgame': {'material': 1.0, 'king_activity': 0.7, 'pawn_promotion': 0.9, 'opposition': 0.4}
        }

        # Cached evaluations to avoid recomputation
        self.eval_cache = {}
        self.pawn_cache = {}

        # Piece activity bonuses
        self.piece_mobility_bonus = {
            chess.KNIGHT: 4,
            chess.BISHOP: 3,
            chess.ROOK: 2,
            chess.QUEEN: 1
        }

    def evaluate(self, board: chess.Board) -> float:
        """
        Main evaluation function
        Returns evaluation in centipawns from white's perspective
        """
        # Check for terminal positions
        if board.is_checkmate():
            return -MATE_VALUE if board.turn == chess.WHITE else MATE_VALUE

        if board.is_stalemate() or board.is_insufficient_material():
            return 0

        # Check cache
        fen = board.fen()
        if fen in self.eval_cache:
            return self.eval_cache[fen]

        # Determine game phase
        phase = self._get_game_phase(board)

        # Component evaluations
        material_score = self._evaluate_material(board)
        positional_score = self._evaluate_positional(board)
        tactical_score = self._evaluate_tactical(board)
        strategic_score = self._evaluate_strategic(board, phase)

        # Combine scores based on game phase
        total_score = (
            material_score +
            positional_score +
            tactical_score +
            strategic_score
        )

        # Cache the result
        self.eval_cache[fen] = total_score

        return total_score

    def _get_game_phase(self, board: chess.Board) -> str:
        """Determine the current game phase"""
        # Count total material (excluding kings and pawns)
        total_material = 0
        for piece_type in [chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT]:
            total_material += len(board.pieces(piece_type, chess.WHITE)) * PIECE_VALUES[chess.piece_name(piece_type)]
            total_material += len(board.pieces(piece_type, chess.BLACK)) * PIECE_VALUES[chess.piece_name(piece_type)]

        # Phase boundaries
        if total_material > 2600:  # Opening/early middlegame
            return 'opening'
        elif total_material > 1300:  # Middlegame
            return 'middlegame'
        else:  # Endgame
            return 'endgame'

    def _evaluate_material(self, board: chess.Board) -> float:
        """Evaluate material balance"""
        score = 0

        for piece_type in chess.PIECE_TYPES:
            white_count = len(board.pieces(piece_type, chess.WHITE))
            black_count = len(board.pieces(piece_type, chess.BLACK))

            piece_value = PIECE_VALUES[chess.piece_name(piece_type)]
            score += (white_count - black_count) * piece_value

        return score

    def _evaluate_positional(self, board: chess.Board) -> float:
        """Evaluate positional factors using piece-square tables"""
        score = 0

        # Determine if we're in endgame for king evaluation
        is_endgame = self._get_game_phase(board) == 'endgame'

        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if piece is None:
                continue

            piece_name = chess.piece_name(piece.piece_type)

            # Get appropriate piece-square table
            if piece_name == 'king':
                table = KING_TABLE_ENDGAME if is_endgame else KING_TABLE_MIDDLEGAME
            else:
                table = PIECE_SQUARE_TABLES.get(piece_name, [0] * 64)

            # Apply positional bonus
            if piece.color == chess.WHITE:
                score += table[square]
            else:
                # Flip square for black pieces
                flipped_square = chess.square_mirror(square)
                score -= table[flipped_square]

        return score

    def _evaluate_tactical(self, board: chess.Board) -> float:
        """Evaluate tactical factors"""
        score = 0

        # Mobility evaluation
        score += self._evaluate_mobility(board)

        # Piece activity
        score += self._evaluate_piece_activity(board)

        # Threats and pins
        score += self._evaluate_threats_and_pins(board)

        return score

    def _evaluate_strategic(self, board: chess.Board, phase: str) -> float:
        """Evaluate strategic factors based on game phase"""
        score = 0

        if phase == 'opening':
            score += self._evaluate_development(board)
            score += self._evaluate_center_control(board)
            score += self._evaluate_king_safety_opening(board)

        elif phase == 'middlegame':
            score += self._evaluate_pawn_structure(board)
            score += self._evaluate_king_safety_middlegame(board)
            score += self._evaluate_piece_coordination(board)

        else:  # endgame
            score += self._evaluate_king_activity_endgame(board)
            score += self._evaluate_pawn_promotion_potential(board)
            score += self._evaluate_opposition(board)

        return score

    def _evaluate_mobility(self, board: chess.Board) -> float:
        """Evaluate piece mobility"""
        original_turn = board.turn

        # White mobility
        board.turn = chess.WHITE
        white_moves = len(list(board.legal_moves))

        # Black mobility
        board.turn = chess.BLACK
        black_moves = len(list(board.legal_moves))

        board.turn = original_turn

        return (white_moves - black_moves) * MOBILITY_WEIGHT

    def _evaluate_piece_activity(self, board: chess.Board) -> float:
        """Evaluate how active pieces are"""
        score = 0

        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if piece is None or piece.piece_type == chess.PAWN or piece.piece_type == chess.KING:
                continue

            # Count squares the piece can move to
            original_turn = board.turn
            board.turn = piece.color

            piece_moves = [move for move in board.legal_moves if move.from_square == square]
            activity_bonus = len(piece_moves) * self.piece_mobility_bonus.get(piece.piece_type, 0)

            if piece.color == chess.WHITE:
                score += activity_bonus
            else:
                score -= activity_bonus

            board.turn = original_turn

        return score

    def _evaluate_threats_and_pins(self, board: chess.Board) -> float:
        """Evaluate threats, pins, and tactical motifs"""
        score = 0

        # Check for pinned pieces
        for color in [chess.WHITE, chess.BLACK]:
            pinned_pieces = board.pin_mask(color, board.king(color))
            pin_penalty = bin(pinned_pieces).count('1') * 15

            if color == chess.WHITE:
                score -= pin_penalty
            else:
                score += pin_penalty

        # Evaluate checks and check threats
        if board.is_check():
            if board.turn == chess.WHITE:
                score -= 20  # Being in check is bad
            else:
                score += 20

        return score

    def _evaluate_development(self, board: chess.Board) -> float:
        """Evaluate piece development in opening"""
        score = 0

        # Knights and bishops should be developed
        for color in [chess.WHITE, chess.BLACK]:
            developed_pieces = 0

            # Check knights
            knights = board.pieces(chess.KNIGHT, color)
            for knight_square in knights:
                if color == chess.WHITE:
                    if chess.square_rank(knight_square) > 0:  # Not on back rank
                        developed_pieces += 1
                else:
                    if chess.square_rank(knight_square) < 7:  # Not on back rank
                        developed_pieces += 1

            # Check bishops
            bishops = board.pieces(chess.BISHOP, color)
            for bishop_square in bishops:
                if color == chess.WHITE:
                    if chess.square_rank(bishop_square) > 0:
                        developed_pieces += 1
                else:
                    if chess.square_rank(bishop_square) < 7:
                        developed_pieces += 1

            development_bonus = developed_pieces * DEVELOPMENT_WEIGHT

            if color == chess.WHITE:
                score += development_bonus
            else:
                score -= development_bonus

        return score

    def _evaluate_center_control(self, board: chess.Board) -> float:
        """Evaluate control of center squares"""
        center_squares = [chess.D4, chess.D5, chess.E4, chess.E5]
        score = 0

        for square in center_squares:
            white_attackers = len(board.attackers(chess.WHITE, square))
            black_attackers = len(board.attackers(chess.BLACK, square))

            score += (white_attackers - black_attackers) * 5

        return score

    def _evaluate_king_safety_opening(self, board: chess.Board) -> float:
        """Evaluate king safety in opening"""
        score = 0

        for color in [chess.WHITE, chess.BLACK]:
            king_square = board.king(color)
            if king_square is None:
                continue

            # Encourage castling
            if board.has_castling_rights(color):
                castling_bonus = 30 if color == chess.WHITE else -30
                score += castling_bonus

            # Penalize king in center
            king_file = chess.square_file(king_square)
            if king_file in [3, 4]:  # d, e files
                center_penalty = 25 if color == chess.WHITE else -25
                score -= center_penalty

        return score

    def _evaluate_pawn_structure(self, board: chess.Board) -> float:
        """Evaluate pawn structure"""
        fen = board.fen()
        if fen in self.pawn_cache:
            return self.pawn_cache[fen]

        score = 0

        # Analyze pawn structure for both sides
        for color in [chess.WHITE, chess.BLACK]:
            pawns = board.pieces(chess.PAWN, color)

            # Check for doubled pawns
            files_with_pawns = {}
            for pawn_square in pawns:
                file = chess.square_file(pawn_square)
                files_with_pawns[file] = files_with_pawns.get(file, 0) + 1

            # Penalty for doubled pawns
            for file, count in files_with_pawns.items():
                if count > 1:
                    doubled_penalty = (count - 1) * 25
                    if color == chess.WHITE:
                        score -= doubled_penalty
                    else:
                        score += doubled_penalty

            # Check for isolated pawns
            for pawn_square in pawns:
                file = chess.square_file(pawn_square)
                is_isolated = True

                # Check adjacent files for pawns
                for adjacent_file in [file - 1, file + 1]:
                    if 0 <= adjacent_file <= 7:
                        adjacent_pawns = board.pieces(chess.PAWN, color) & chess.BB_FILES[adjacent_file]
                        if adjacent_pawns:
                            is_isolated = False
                            break

                if is_isolated:
                    isolated_penalty = 20
                    if color == chess.WHITE:
                        score -= isolated_penalty
                    else:
                        score += isolated_penalty

        self.pawn_cache[fen] = score
        return score

    def _evaluate_king_safety_middlegame(self, board: chess.Board) -> float:
        """Evaluate king safety in middlegame"""
        score = 0

        for color in [chess.WHITE, chess.BLACK]:
            king_square = board.king(color)
            if king_square is None:
                continue

            # Count attackers near king
            king_zone = self._get_king_zone(king_square)
            enemy_attackers = 0

            enemy_color = not color
            for square in king_zone:
                attackers = board.attackers(enemy_color, square)
                enemy_attackers += len(attackers)

            # Apply safety penalty based on number of attackers
            safety_penalty = enemy_attackers * 10

            if color == chess.WHITE:
                score -= safety_penalty
            else:
                score += safety_penalty

        return score

    def _get_king_zone(self, king_square: int) -> List[int]:
        """Get squares in the king's safety zone"""
        king_file = chess.square_file(king_square)
        king_rank = chess.square_rank(king_square)

        zone = []
        for file_offset in [-1, 0, 1]:
            for rank_offset in [-1, 0, 1]:
                new_file = king_file + file_offset
                new_rank = king_rank + rank_offset

                if 0 <= new_file <= 7 and 0 <= new_rank <= 7:
                    zone.append(chess.square(new_file, new_rank))

        return zone

    def _evaluate_piece_coordination(self, board: chess.Board) -> float:
        """Evaluate how well pieces work together"""
        score = 0

        # Simple coordination: pieces defending each other
        for color in [chess.WHITE, chess.BLACK]:
            defended_pieces = 0

            for square in chess.SQUARES:
                piece = board.piece_at(square)
                if piece and piece.color == color:
                    defenders = board.attackers(color, square)
                    if len(defenders) > 1:  # Defended by at least one other piece
                        defended_pieces += 1

            coordination_bonus = defended_pieces * 3

            if color == chess.WHITE:
                score += coordination_bonus
            else:
                score -= coordination_bonus

        return score

    def _evaluate_king_activity_endgame(self, board: chess.Board) -> float:
        """Evaluate king activity in endgame"""
        score = 0

        for color in [chess.WHITE, chess.BLACK]:
            king_square = board.king(color)
            if king_square is None:
                continue

            # Active kings should be centralized in endgame
            king_file = chess.square_file(king_square)
            king_rank = chess.square_rank(king_square)

            # Distance from center
            center_distance = abs(king_file - 3.5) + abs(king_rank - 3.5)
            activity_bonus = (7 - center_distance) * 5

            if color == chess.WHITE:
                score += activity_bonus
            else:
                score -= activity_bonus

        return score

    def _evaluate_pawn_promotion_potential(self, board: chess.Board) -> float:
        """Evaluate pawn promotion potential in endgame"""
        score = 0

        for color in [chess.WHITE, chess.BLACK]:
            pawns = board.pieces(chess.PAWN, color)

            for pawn_square in pawns:
                rank = chess.square_rank(pawn_square)

                # Distance to promotion
                if color == chess.WHITE:
                    distance_to_promotion = 7 - rank
                else:
                    distance_to_promotion = rank

                # Bonus for advanced pawns
                promotion_bonus = (7 - distance_to_promotion) * 10

                # Check if pawn is passed
                if self._is_passed_pawn(board, pawn_square, color):
                    promotion_bonus *= 2

                if color == chess.WHITE:
                    score += promotion_bonus
                else:
                    score -= promotion_bonus

        return score

    def _is_passed_pawn(self, board: chess.Board, pawn_square: int, color: bool) -> bool:
        """Check if a pawn is passed"""
        file = chess.square_file(pawn_square)
        rank = chess.square_rank(pawn_square)

        enemy_color = not color
        enemy_pawns = board.pieces(chess.PAWN, enemy_color)

        # Check if there are enemy pawns blocking this pawn's path
        if color == chess.WHITE:
            # Check files and ranks ahead
            for check_rank in range(rank + 1, 8):
                for check_file in [file - 1, file, file + 1]:
                    if 0 <= check_file <= 7:
                        check_square = chess.square(check_file, check_rank)
                        if check_square in enemy_pawns:
                            return False
        else:
            # Check files and ranks ahead for black
            for check_rank in range(rank - 1, -1, -1):
                for check_file in [file - 1, file, file + 1]:
                    if 0 <= check_file <= 7:
                        check_square = chess.square(check_file, check_rank)
                        if check_square in enemy_pawns:
                            return False

        return True

    def _evaluate_opposition(self, board: chess.Board) -> float:
        """Evaluate king opposition in endgame"""
        white_king = board.king(chess.WHITE)
        black_king = board.king(chess.BLACK)

        if white_king is None or black_king is None:
            return 0

        white_file = chess.square_file(white_king)
        white_rank = chess.square_rank(white_king)
        black_file = chess.square_file(black_king)
        black_rank = chess.square_rank(black_king)

        # Check for opposition (kings facing each other with one square between)
        file_diff = abs(white_file - black_file)
        rank_diff = abs(white_rank - black_rank)

        if (file_diff == 0 and rank_diff == 2) or (file_diff == 2 and rank_diff == 0):
            # Opposition exists, benefit goes to the side to move
            opposition_bonus = 15
            return opposition_bonus if board.turn == chess.WHITE else -opposition_bonus

        return 0

    def clear_cache(self):
        """Clear evaluation caches"""
        self.eval_cache.clear()
        self.pawn_cache.clear()
