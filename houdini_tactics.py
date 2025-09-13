"""
Houdini-Style Tactical Pattern Recognition and King Safety for Project Arceus
Implements aggressive tactical detection and sharp position handling
"""

import chess
from typing import List, Dict, Set, Tuple, Optional
from constants import *

class HoudiniTactics:
    """
    Houdini-inspired tactical pattern recognition system
    Features:
    - Advanced tactical motif detection (pins, forks, skewers, discoveries)
    - Aggressive king safety evaluation
    - Sacrifice evaluation and initiative assessment
    - Sharp position detection and handling
    - Attack coordination evaluation
    """

    def __init__(self):
        # Tactical pattern weights
        self.tactical_weights = {
            'pin': 150,
            'fork': 200,
            'skewer': 180,
            'discovery': 160,
            'double_attack': 140,
            'deflection': 120,
            'decoy': 110,
            'clearance': 100,
            'interference': 90,
            'x_ray': 85
        }

        # King safety parameters (Houdini-style aggressive)
        self.king_safety_weights = {
            'open_files': -50,
            'weak_squares': -40,
            'missing_defenders': -35,
            'attacking_pieces': -30,
            'pawn_storm': -25,
            'castling_safety': 40,
            'king_activity_endgame': 20
        }

        # Attack evaluation parameters
        self.attack_weights = {
            'queen_attack': 50,
            'rook_attack': 35,
            'bishop_attack': 25,
            'knight_attack': 20,
            'pawn_attack': 10,
            'multiple_attackers': 30,
            'undefended_pieces': 40
        }

    def evaluate_tactical_features(self, board: chess.Board) -> int:
        """
        Main tactical evaluation function
        Returns tactical score from current player's perspective
        """
        score = 0

        # Detect tactical patterns
        pins = self._detect_pins(board)
        score += sum(pin['value'] for pin in pins) if isinstance(pins, list) else pins

        forks = self._detect_forks(board)
        score += sum(fork['value'] for fork in forks) if isinstance(forks, list) else forks

        skewers = self._detect_skewers(board)
        score += skewers if isinstance(skewers, (int, float)) else 0

        discoveries = self._detect_discoveries(board)
        score += discoveries if isinstance(discoveries, (int, float)) else 0

        double_attacks = self._detect_double_attacks(board)
        score += double_attacks if isinstance(double_attacks, (int, float)) else 0

        # Evaluate piece activity and coordination
        activity = self._evaluate_piece_activity(board)
        score += activity if isinstance(activity, (int, float)) else 0

        coordination = self._evaluate_piece_coordination(board)
        score += coordination if isinstance(coordination, (int, float)) else 0

        # Check for sacrificial opportunities
        sacrifices = self._evaluate_sacrifices(board)
        score += sacrifices if isinstance(sacrifices, (int, float)) else 0

        # Evaluate initiative and tempo
        score += self._evaluate_initiative(board)

        return score

    def evaluate_king_safety(self, board: chess.Board, color: chess.Color = None) -> float:
        """
        Houdini-style aggressive king safety evaluation
        """
        safety_score = 0.0

        colors_to_check = [color] if color is not None else [chess.WHITE, chess.BLACK]

        for check_color in colors_to_check:
            multiplier = 1.0 if check_color == board.turn else -1.0
            king_square = board.king(check_color)

            if king_square is None:
                continue

            safety_score = 0

            local_safety_score = 0

            # Evaluate king exposure
            local_safety_score += self._evaluate_king_exposure(board, king_square, check_color)

            # Check for attacking pieces near king
            local_safety_score += self._evaluate_king_attackers(board, king_square, check_color)

            # Evaluate pawn shield
            local_safety_score += self._evaluate_pawn_shield(board, king_square, check_color)

            # Check for open files and diagonals
            local_safety_score += self._evaluate_open_lines_to_king(board, king_square, check_color)

            # Evaluate king activity in endgame
            if self._is_endgame(board):
                local_safety_score += self._evaluate_king_activity_endgame(board, king_square, check_color)

            safety_score += local_safety_score * multiplier

        return safety_score

    def _detect_pins(self, board: chess.Board, color: chess.Color = None) -> list:
        """Detect pins and evaluate their tactical value"""
        pins = []

        colors_to_check = [color] if color is not None else [chess.WHITE, chess.BLACK]

        for check_color in colors_to_check:
            enemy_color = not check_color

            # Find sliding pieces that could create pins
            sliding_pieces = (board.pieces(chess.QUEEN, check_color) |
                            board.pieces(chess.ROOK, check_color) |
                            board.pieces(chess.BISHOP, check_color))

            for piece_square in sliding_pieces:
                piece = board.piece_at(piece_square)
                if not piece:
                    continue

                # Check each direction for pins
                directions = self._get_piece_directions(piece.piece_type)

                for direction in directions:
                    current_square = piece_square
                    pieces_in_line = []

                    # Walk along the direction to find pieces
                    for step in range(1, 8):
                        current_square += direction
                        if not (0 <= current_square < 64):
                            break

                        # Check if we've moved off the board
                        if abs((current_square % 8) - ((current_square - direction) % 8)) > 1:
                            if direction not in [8, -8]:  # Not a vertical move
                                break

                        piece_at_square = board.piece_at(current_square)
                        if piece_at_square:
                            pieces_in_line.append((current_square, piece_at_square))
                            if len(pieces_in_line) >= 2:
                                break

                    # Check for pin pattern: enemy piece, our piece, valuable our piece
                    if len(pieces_in_line) >= 2:
                        first_piece = pieces_in_line[0][1]
                        second_piece = pieces_in_line[1][1]

                        if (first_piece.color == enemy_color and
                            second_piece.color == first_piece.color and
                            self._get_piece_value(second_piece) > self._get_piece_value(first_piece)):

                            pin_value = self._evaluate_pin(board, piece_square, pieces_in_line[0][0], check_color)
                            pins.append({
                                'attacker_square': piece_square,
                                'pinned_square': pieces_in_line[0][0],
                                'protected_square': pieces_in_line[1][0],
                                'value': pin_value,
                                'color': check_color
                            })

        return pins

    def _get_piece_directions(self, piece_type: int) -> list:
        """Get movement directions for a piece type"""
        if piece_type == chess.ROOK:
            return [1, -1, 8, -8]  # Horizontal and vertical
        elif piece_type == chess.BISHOP:
            return [7, -7, 9, -9]  # Diagonal
        elif piece_type == chess.QUEEN:
            return [1, -1, 8, -8, 7, -7, 9, -9]  # All directions
        return []

    def _get_piece_value(self, piece):
        """Get piece value for tactical calculations"""
        values = {
            chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
            chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 100
        }
        return values.get(piece.piece_type, 0)

    def _evaluate_pin(self, board: chess.Board, attacker_square: int,
                     target_square: int, attacker_color: bool) -> int:
        """Evaluate the value of a specific pin"""

        # Create a copy to test the pin
        temp_board = board.copy()

        # Remove the potentially pinned piece
        pinned_piece = temp_board.piece_at(target_square)
        if not pinned_piece:
            return 0

        temp_board.remove_piece_at(target_square)

        # Check if the attacker now attacks a more valuable piece
        attacks = temp_board.attacks(attacker_square)

        pin_value = 0
        for attack_square in attacks:
            attacked_piece = temp_board.piece_at(attack_square)
            if (attacked_piece and attacked_piece.color != attacker_color):

                pinned_value = PIECE_VALUES.get(chess.piece_name(pinned_piece.piece_type), 0)
                attacked_value = PIECE_VALUES.get(chess.piece_name(attacked_piece.piece_type), 0)

                # Pin is valuable if the attacked piece is more valuable than pinned piece
                if attacked_value > pinned_value:
                    pin_value = max(pin_value, self.tactical_weights['pin'] *
                                  (attacked_value - pinned_value) // 100)

        return pin_value

    def _detect_forks(self, board: chess.Board, color: chess.Color = None) -> list:
        """Detect fork patterns"""
        forks = []

        colors_to_check = [color] if color is not None else [chess.WHITE, chess.BLACK]

        for check_color in colors_to_check:
            multiplier = 1 if check_color == board.turn else -1

            # Check for knight forks
            knights = board.pieces(chess.KNIGHT, check_color)
            for knight_square in knights:
                knight_score = self._evaluate_knight_forks(board, knight_square, check_color)
                if knight_score > 0:
                    forks.append({
                        'piece': 'knight',
                        'square': knight_square,
                        'value': knight_score,
                        'color': check_color
                    })

            # Check other piece forks (pawns, bishops, etc.)
            other_fork_score = self._evaluate_other_forks(board, check_color)
            if other_fork_score > 0:
                forks.append({
                    'piece': 'other',
                    'square': None,
                    'value': other_fork_score,
                    'color': check_color
                })

        return forks

    def _evaluate_knight_forks(self, board: chess.Board, knight_square: int, color: bool) -> int:
        """Evaluate potential knight forks from a square"""
        fork_value = 0
        knight_attacks = board.attacks(knight_square)

        # Find enemy pieces attacked by the knight
        attacked_pieces = []
        for attack_square in knight_attacks:
            piece = board.piece_at(attack_square)
            if piece and piece.color != color:
                attacked_pieces.append((attack_square, piece))

        # Evaluate forks (attacking 2+ pieces)
        if len(attacked_pieces) >= 2:
            total_value = sum(PIECE_VALUES.get(chess.piece_name(piece.piece_type), 0)
                            for _, piece in attacked_pieces)

            # Special bonus for king + piece forks
            has_king = any(piece.piece_type == chess.KING for _, piece in attacked_pieces)
            if has_king:
                fork_value += self.tactical_weights['fork'] + total_value // 4
            else:
                fork_value += self.tactical_weights['fork'] * len(attacked_pieces) // 2

        return fork_value

    def _evaluate_other_forks(self, board: chess.Board, color: bool) -> int:
        """Evaluate forks by other pieces (pawns, bishops, etc.)"""
        score = 0

        # Pawn forks
        pawns = board.pieces(chess.PAWN, color)
        for pawn_square in pawns:
            pawn_attacks = board.attacks(pawn_square)
            attacked_pieces = [board.piece_at(sq) for sq in pawn_attacks
                             if board.piece_at(sq) and board.piece_at(sq).color != color]

            if len(attacked_pieces) >= 2:
                score += self.tactical_weights['fork'] // 2

        return score

    def _detect_skewers(self, board: chess.Board, color: chess.Color = None) -> float:
        """Detect skewer patterns"""
        score = 0.0

        colors_to_check = [color] if color is not None else [chess.WHITE, chess.BLACK]

        for check_color in colors_to_check:
            multiplier = 1 if check_color == board.turn else -1

            # Check for skewers by sliding pieces
            sliding_pieces = (board.pieces(chess.QUEEN, check_color) |
                            board.pieces(chess.ROOK, check_color) |
                            board.pieces(chess.BISHOP, check_color))

            for piece_square in sliding_pieces:
                skewer_score = self._evaluate_skewers_from_square(board, piece_square, check_color)
                score += skewer_score * multiplier

        return score

    def _evaluate_skewers_from_square(self, board: chess.Board, piece_square: int, color: bool) -> int:
        """Evaluate potential skewers from a specific square"""
        skewer_value = 0
        piece = board.piece_at(piece_square)
        if not piece:
            return 0

        # Check all directions for potential skewers
        directions = []
        if piece.piece_type in [chess.QUEEN, chess.ROOK]:
            directions.extend([(1, 0), (-1, 0), (0, 1), (0, -1)])
        if piece.piece_type in [chess.QUEEN, chess.BISHOP]:
            directions.extend([(1, 1), (1, -1), (-1, 1), (-1, -1)])

        for dx, dy in directions:
            file, rank = chess.square_file(piece_square), chess.square_rank(piece_square)
            pieces_in_line = []

            # Scan along the direction
            for i in range(1, 8):
                new_file, new_rank = file + i * dx, rank + i * dy
                if not (0 <= new_file <= 7 and 0 <= new_rank <= 7):
                    break

                target_square = chess.square(new_file, new_rank)
                target_piece = board.piece_at(target_square)

                if target_piece:
                    if target_piece.color != color:
                        pieces_in_line.append(target_piece)
                    if len(pieces_in_line) >= 2:
                        break

            # Evaluate skewer if we have 2+ enemy pieces in line
            if len(pieces_in_line) >= 2:
                front_piece = pieces_in_line[0]
                back_piece = pieces_in_line[1]

                front_value = PIECE_VALUES.get(chess.piece_name(front_piece.piece_type), 0)
                back_value = PIECE_VALUES.get(chess.piece_name(back_piece.piece_type), 0)

                # Skewer is valuable if back piece is more valuable
                if back_value > front_value:
                    skewer_value += self.tactical_weights['skewer']

        return skewer_value

    def _detect_discoveries(self, board: chess.Board, color: chess.Color = None) -> float:
        """Detect discovered attack patterns"""
        score = 0.0

        colors_to_check = [color] if color is not None else [chess.WHITE, chess.BLACK]

        for check_color in colors_to_check:
            multiplier = 1 if check_color == board.turn else -1

            # Look for pieces that can move to create discovered attacks
            for square in chess.SQUARES:
                piece = board.piece_at(square)
                if not piece or piece.color != color:
                    continue

                # Try moving this piece and see if it creates discovered attacks
                for move in board.legal_moves:
                    if move.from_square == square:
                        discovery_value = self._evaluate_discovered_attack(board, move, color)
                        score += discovery_value * multiplier

        return score

    def _evaluate_discovered_attack(self, board: chess.Board, move: chess.Move, color: bool) -> int:
        """Evaluate the value of a discovered attack"""
        # Make the move temporarily
        board.push(move)

        discovery_value = 0

        # Check if moving this piece revealed an attack
        # Look for friendly sliding pieces that now attack enemy pieces
        sliding_pieces = (board.pieces(chess.QUEEN, color) |
                        board.pieces(chess.ROOK, color) |
                        board.pieces(chess.BISHOP, color))

        for piece_square in sliding_pieces:
            if piece_square == move.to_square:
                continue  # Skip the piece that just moved

            attacks = board.attacks(piece_square)
            for attack_square in attacks:
                attacked_piece = board.piece_at(attack_square)
                if attacked_piece and attacked_piece.color != color:
                    # This is a discovered attack
                    piece_value = PIECE_VALUES.get(chess.piece_name(attacked_piece.piece_type), 0)
                    discovery_value += self.tactical_weights['discovery'] * piece_value // 500

        board.pop()
        return discovery_value

    def _detect_double_attacks(self, board: chess.Board) -> int:
        """Detect double attack patterns"""
        score = 0

        for color in [chess.WHITE, chess.BLACK]:
            multiplier = 1 if color == board.turn else -1

            # Look for pieces that attack multiple enemy pieces
            for square in chess.SQUARES:
                piece = board.piece_at(square)
                if not piece or piece.color != color:
                    continue

                attacks = board.attacks(square)
                attacked_pieces = []

                for attack_square in attacks:
                    attacked_piece = board.piece_at(attack_square)
                    if attacked_piece and attacked_piece.color != color:
                        attacked_pieces.append(attacked_piece)

                # Double attack bonus
                if len(attacked_pieces) >= 2:
                    total_value = sum(PIECE_VALUES.get(chess.piece_name(p.piece_type), 0)
                                    for p in attacked_pieces)
                    score += self.tactical_weights['double_attack'] * total_value // 1000 * multiplier

        return score

    def _evaluate_piece_activity(self, board: chess.Board, color: chess.Color = None) -> float:
        """Evaluate piece activity and coordination"""
        score = 0.0

        colors_to_check = [color] if color is not None else [chess.WHITE, chess.BLACK]

        for check_color in colors_to_check:
            multiplier = 1 if check_color == board.turn else -1

            total_mobility = 0
            piece_count = 0

            for square in chess.SQUARES:
                piece = board.piece_at(square)
                if not piece or piece.color != color:
                    continue

                if piece.piece_type == chess.PAWN:
                    continue  # Skip pawns for mobility

                mobility = len(board.attacks(square))

                # Bonus for centralized pieces
                file, rank = chess.square_file(square), chess.square_rank(square)
                center_distance = abs(file - 3.5) + abs(rank - 3.5)
                centralization_bonus = max(0, 7 - center_distance) * 2

                total_mobility += mobility + centralization_bonus
                piece_count += 1

            if piece_count > 0:
                avg_mobility = total_mobility / piece_count
                score += int(avg_mobility * 3) * multiplier

        return score

    def _evaluate_piece_coordination(self, board: chess.Board) -> int:
        """Evaluate how well pieces work together"""
        score = 0

        for color in [chess.WHITE, chess.BLACK]:
            multiplier = 1 if color == board.turn else -1

            coordination_score = 0

            # Count defended pieces
            defended_pieces = 0
            total_pieces = 0

            for square in chess.SQUARES:
                piece = board.piece_at(square)
                if not piece or piece.color != color:
                    continue

                total_pieces += 1

                # Check if this piece is defended
                defenders = board.attackers(color, square)
                if len(defenders) > 0:
                    defended_pieces += 1
                    coordination_score += len(defenders) * 5

            # Coordination ratio bonus
            if total_pieces > 0:
                coordination_ratio = defended_pieces / total_pieces
                coordination_score += int(coordination_ratio * 50)

            score += coordination_score * multiplier

        return score

    def _evaluate_sacrifices(self, board: chess.Board, color: chess.Color = None) -> float:
        """Evaluate sacrifice opportunities (Houdini specialty)"""
        score = 0.0

        if not self._is_tactical_position(board):
            return 0

        for color in [chess.WHITE, chess.BLACK]:
            multiplier = 1 if color == board.turn else -1

            # Look for sacrificial patterns
            sacrifice_value = 0

            # Check for typical sacrificial squares near enemy king
            enemy_king = board.king(not color)
            if enemy_king is not None:
                king_zone = self._get_king_zone(enemy_king)

                for move in board.legal_moves:
                    if move.to_square in king_zone and board.is_capture(move):
                        # Potential sacrifice near enemy king
                        captured_piece = board.piece_at(move.to_square)
                        moving_piece = board.piece_at(move.from_square)

                        if captured_piece and moving_piece:
                            captured_value = PIECE_VALUES.get(chess.piece_name(captured_piece.piece_type), 0)
                            moving_value = PIECE_VALUES.get(chess.piece_name(moving_piece.piece_type), 0)

                            # If we're sacrificing more material, check for compensation
                            if moving_value > captured_value:
                                compensation = self._evaluate_sacrifice_compensation(board, move)
                                if compensation > moving_value - captured_value:
                                    sacrifice_value += 100  # Good sacrifice

            score += sacrifice_value * multiplier

        return score

    def _evaluate_sacrifice_compensation(self, board: chess.Board, move: chess.Move) -> int:
        """Evaluate compensation for a sacrifice"""
        compensation = 0

        # Make the sacrifice
        board.push(move)

        # Check for immediate tactical gains
        if board.is_check():
            compensation += 200  # Check bonus

        # Count new attacks created
        attacking_squares = 0
        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if piece and piece.color == board.turn:
                attacking_squares += len(board.attacks(square))

        compensation += attacking_squares * 5

        board.pop()
        return compensation

    def _evaluate_initiative(self, board: chess.Board) -> int:
        """Evaluate initiative and tempo"""
        score = 0

        # Check if current player has initiative
        if board.is_check():
            score += 50  # Being able to give check indicates initiative

        # Count attacking moves vs defensive moves
        attacking_moves = 0
        total_moves = 0

        for move in board.legal_moves:
            total_moves += 1

            if (board.is_capture(move) or
                board.gives_check(move) or
                move.promotion):
                attacking_moves += 1

        if total_moves > 0:
            aggression_ratio = attacking_moves / total_moves
            score += int(aggression_ratio * 30)

        return score

    def _evaluate_king_exposure(self, board: chess.Board, king_square: int, color: bool) -> int:
        """Evaluate how exposed the king is"""
        exposure_penalty = 0

        # Check for open files and diagonals to king
        king_file = chess.square_file(king_square)
        king_rank = chess.square_rank(king_square)

        # Penalty for king on open files
        if not self._has_friendly_pawns_on_file(board, king_file, color):
            exposure_penalty += self.king_safety_weights['open_files']

        # Check for weak squares around king
        weak_squares = 0
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx == 0 and dy == 0:
                    continue

                new_file, new_rank = king_file + dx, king_rank + dy
                if 0 <= new_file <= 7 and 0 <= new_rank <= 7:
                    square = chess.square(new_file, new_rank)
                    if not board.is_attacked_by(color, square):
                        weak_squares += 1

        exposure_penalty += weak_squares * self.king_safety_weights['weak_squares']

        return exposure_penalty

    def _evaluate_king_attackers(self, board: chess.Board, king_square: int, color: bool) -> int:
        """Count and evaluate pieces attacking the king zone"""
        attack_penalty = 0
        enemy_color = not color

        king_zone = self._get_king_zone(king_square)

        # Count enemy pieces attacking king zone
        attacking_pieces = set()
        total_attacks = 0

        for zone_square in king_zone:
            attackers = board.attackers(enemy_color, zone_square)
            attacking_pieces.update(attackers)
            total_attacks += len(attackers)

        # Apply penalties based on attacking pieces
        for attacker_square in attacking_pieces:
            attacker = board.piece_at(attacker_square)
            if attacker:
                piece_type = attacker.piece_type
                attack_penalty += self.attack_weights.get(f'{chess.piece_name(piece_type)}_attack', 0)

        # Bonus penalty for multiple attackers
        if len(attacking_pieces) >= 2:
            attack_penalty += self.attack_weights['multiple_attackers'] * len(attacking_pieces)

        return attack_penalty

    def _evaluate_pawn_shield(self, board: chess.Board, king_square: int, color: bool) -> int:
        """Evaluate the pawn shield protecting the king"""
        shield_bonus = 0

        king_file = chess.square_file(king_square)
        king_rank = chess.square_rank(king_square)

        # Check pawns in front of king
        pawn_direction = 1 if color == chess.WHITE else -1

        for file_offset in [-1, 0, 1]:
            check_file = king_file + file_offset
            if 0 <= check_file <= 7:

                # Look for pawn shield in 2-3 ranks ahead
                for rank_offset in [1, 2]:
                    check_rank = king_rank + rank_offset * pawn_direction
                    if 0 <= check_rank <= 7:
                        check_square = chess.square(check_file, check_rank)
                        piece = board.piece_at(check_square)

                        if (piece and piece.piece_type == chess.PAWN and
                            piece.color == color):
                            shield_bonus += 15
                            break  # Found pawn on this file

        return shield_bonus

    def _evaluate_open_lines_to_king(self, board: chess.Board, king_square: int, color: bool) -> int:
        """Evaluate open files and diagonals pointing to the king"""
        danger_penalty = 0
        enemy_color = not color

        # Check for enemy rooks/queens on same file
        king_file = chess.square_file(king_square)
        for rank in range(8):
            check_square = chess.square(king_file, rank)
            piece = board.piece_at(check_square)

            if (piece and piece.color == enemy_color and
                piece.piece_type in [chess.ROOK, chess.QUEEN]):

                # Check if there's a clear path to king
                if self._has_clear_path(board, check_square, king_square):
                    danger_penalty += 40

        # Check diagonals
        king_file, king_rank = chess.square_file(king_square), chess.square_rank(king_square)

        for dx, dy in [(1, 1), (1, -1), (-1, 1), (-1, -1)]:
            for i in range(1, 8):
                check_file, check_rank = king_file + i * dx, king_rank + i * dy
                if not (0 <= check_file <= 7 and 0 <= check_rank <= 7):
                    break

                check_square = chess.square(check_file, check_rank)
                piece = board.piece_at(check_square)

                if piece:
                    if (piece.color == enemy_color and
                        piece.piece_type in [chess.BISHOP, chess.QUEEN]):
                        danger_penalty += 30
                    break  # Diagonal blocked

        return danger_penalty

    def _evaluate_king_activity_endgame(self, board: chess.Board, king_square: int, color: bool) -> int:
        """Evaluate king activity in endgame (Houdini prefers active kings)"""
        if not self._is_endgame(board):
            return 0

        activity_bonus = 0

        # Centralization bonus
        king_file, king_rank = chess.square_file(king_square), chess.square_rank(king_square)
        center_distance = abs(king_file - 3.5) + abs(king_rank - 3.5)
        activity_bonus += int((7 - center_distance) * 5)

        # Mobility bonus
        king_mobility = len(board.attacks(king_square))
        activity_bonus += king_mobility * 3

        return activity_bonus

    def _get_king_zone(self, king_square: int) -> List[int]:
        """Get squares in the king's safety zone"""
        zone = []
        king_file, king_rank = chess.square_file(king_square), chess.square_rank(king_square)

        for dx in range(-2, 3):
            for dy in range(-2, 3):
                new_file, new_rank = king_file + dx, king_rank + dy
                if 0 <= new_file <= 7 and 0 <= new_rank <= 7:
                    zone.append(chess.square(new_file, new_rank))

        return zone

    def _has_friendly_pawns_on_file(self, board: chess.Board, file: int, color: bool) -> bool:
        """Check if there are friendly pawns on the given file"""
        for rank in range(8):
            square = chess.square(file, rank)
            piece = board.piece_at(square)
            if piece and piece.piece_type == chess.PAWN and piece.color == color:
                return True
        return False

    def _has_clear_path(self, board: chess.Board, from_square: int, to_square: int) -> bool:
        """Check if there's a clear path between two squares"""
        # This is a simplified implementation
        from_file, from_rank = chess.square_file(from_square), chess.square_rank(from_square)
        to_file, to_rank = chess.square_file(to_square), chess.square_rank(to_square)

        # Only check straight lines and diagonals
        dx = 0 if from_file == to_file else (1 if to_file > from_file else -1)
        dy = 0 if from_rank == to_rank else (1 if to_rank > from_rank else -1)

        if dx == 0 and dy == 0:
            return True

        current_file, current_rank = from_file + dx, from_rank + dy

        while (current_file, current_rank) != (to_file, to_rank):
            if not (0 <= current_file <= 7 and 0 <= current_rank <= 7):
                return False

            check_square = chess.square(current_file, current_rank)
            if board.piece_at(check_square):
                return False  # Path blocked

            current_file += dx
            current_rank += dy

        return True

    def _is_endgame(self, board: chess.Board) -> bool:
        """Determine if position is in endgame"""
        # Count total material (excluding kings and pawns)
        total_material = 0
        for piece_type in [chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT]:
            for color in [chess.WHITE, chess.BLACK]:
                piece_count = len(board.pieces(piece_type, color))
                piece_value = PIECE_VALUES[chess.piece_name(piece_type)]
                total_material += piece_count * piece_value

        return total_material < 1300  # Endgame threshold

    def _is_tactical_position(self, board: chess.Board) -> bool:
        """Check if position is tactically sharp"""
        # Count captures, checks, and threats
        tactical_moves = 0
        total_moves = 0

        for move in board.legal_moves:
            total_moves += 1
            if (board.is_capture(move) or
                board.gives_check(move) or
                move.promotion):
                tactical_moves += 1

        return total_moves > 0 and tactical_moves / total_moves > 0.3

    def get_tactical_statistics(self) -> Dict[str, int]:
        """Get tactical evaluation statistics"""
        return {
            'pins_detected': 0,
            'forks_detected': 0,
            'skewers_detected': 0,
            'discoveries_detected': 0,
            'sacrifices_evaluated': 0,
            'tactical_weights': self.tactical_weights.copy(),
            'king_safety_weights': self.king_safety_weights.copy(),
            'attack_weights': self.attack_weights.copy()
        }
