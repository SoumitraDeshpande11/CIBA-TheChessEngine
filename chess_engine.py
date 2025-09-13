from constants import *
import numpy as np
import chess
import hashlib
from typing import List, Tuple, Dict, Optional
import time
from advanced_search import AdvancedSearch, PrincipalVariationSearch, AspirationWindows
from houdini_tactics import HoudiniTactics
from neural_foundation import NeuralFoundation
from leela_integration import LeelaIntegration, LeelaConfig
from advanced_pruning import AdvancedPruning, SearchExtensions
from internal_iterative_deepening import InternalIterativeDeepening, EnhancedSearchInfrastructure

class ChessEngine:
    def __init__(self):
        # Principal Variation Table for move ordering
        self.pv_table: Dict[str, Tuple[int, int]] = {}

        # Transposition table for caching positions
        self.transposition_table: Dict[str, Tuple[int, int, int, chess.Move]] = {}

        # Killer moves table for move ordering
        self.killer_moves: List[List[Optional[chess.Move]]] = [[None, None] for _ in range(MAX_DEPTH)]

        # History heuristic table
        self.history_table = np.zeros((64, 64), dtype=np.int32)

        # Search statistics
        self.nodes_searched = 0
        self.time_start = 0
        self.time_allocated = 0
        self.search_depth = 0  # Track actual depth reached
        self.max_depth_reached = 0  # Track maximum depth reached

        # Current search state
        self.current_board = None
        self.ply = 0

        # Advanced search components (Project Arceus Phase 2)
        self.advanced_search = AdvancedSearch()
        self.pvs_search = PrincipalVariationSearch(self.advanced_search)
        self.aspiration_windows = AspirationWindows()
        self.houdini_tactics = HoudiniTactics()

        # Phase 2 Week 5-6 Components: Advanced Pruning & IID
        self.advanced_pruning = AdvancedPruning()
        self.search_extensions = SearchExtensions()
        self.enhanced_search = EnhancedSearchInfrastructure()

        # Search mode selection
        self.use_advanced_search = True
        self.use_tactical_evaluation = True
        self.use_neural_evaluation = True
        self.use_leela_evaluation = True

        # Neural Foundation (Project Arceus Phase 3) - use classical-only evaluator to avoid recursion
        self.neural_foundation = NeuralFoundation(classical_evaluator=self)

        # Leela Integration (Project Arceus Phase 4)
        self.leela_integration = LeelaIntegration(LeelaConfig())
        self.use_advanced_pruning = True
        self.use_iid = True

    def get_board_hash(self, board: chess.Board) -> str:
        """Generate a unique hash for the current board position"""
        # Use FEN string as basis for hash, but exclude move counters for better caching
        fen_parts = board.fen().split(' ')
        position_fen = ' '.join(fen_parts[:4])  # Position, turn, castling, en passant
        return hashlib.md5(position_fen.encode()).hexdigest()

    def evaluate_position(self, board: chess.Board) -> int:
        """Evaluate the current position using multiple features"""
        if board.is_checkmate():
            return -MATE_VALUE if board.turn else MATE_VALUE

        if board.is_stalemate() or board.is_insufficient_material():
            return 0

        score = 0

        # Material evaluation
        score += self._evaluate_material(board)

        # Positional evaluation using piece-square tables
        score += self._evaluate_position_tables(board)

        # Mobility evaluation
        score += self._evaluate_mobility(board)

        # Pawn structure
        score += self._evaluate_pawn_structure(board)

        # King safety
        score += self._evaluate_king_safety(board)

        # Houdini-style tactical evaluation (Project Arceus enhancement)
        if self.use_tactical_evaluation:
            score += self.houdini_tactics.evaluate_tactical_features(board)
            score += self.houdini_tactics.evaluate_king_safety(board)

        # Neural evaluation (Project Arceus Phase 3)
        if self.use_neural_evaluation:
            neural_score = self.neural_foundation.evaluate_position(board, 'neural')
            # Blend neural and classical evaluation
            score = 0.5 * neural_score + 0.5 * score

        # Leela evaluation (Project Arceus Phase 4)
        if self.use_leela_evaluation:
            leela_score = self.leela_integration.evaluate_position(board)
            # Blend Leela with existing score
            score = 0.6 * leela_score + 0.4 * score

        # Return score from current player's perspective
        return score if board.turn == chess.WHITE else -score

    def evaluate_position_classical_only(self, board: chess.Board) -> int:
        """Evaluate position using only classical methods (no neural evaluation)"""
        if board.is_checkmate():
            return -MATE_VALUE if board.turn else MATE_VALUE

        if board.is_stalemate() or board.is_insufficient_material():
            return 0

        score = 0

        # Material evaluation
        score += self._evaluate_material(board)

        # Positional evaluation using piece-square tables
        score += self._evaluate_position_tables(board)

        # Mobility evaluation
        score += self._evaluate_mobility(board)

        # Pawn structure
        score += self._evaluate_pawn_structure(board)

        # King safety
        score += self._evaluate_king_safety(board)

        # Houdini-style tactical evaluation
        if self.use_tactical_evaluation:
            score += self.houdini_tactics.evaluate_tactical_features(board)
            score += self.houdini_tactics.evaluate_king_safety(board)

        # Return score from current player's perspective
        return score if board.turn == chess.WHITE else -score

    def _evaluate_material(self, board: chess.Board) -> int:
        """Evaluate material balance"""
        score = 0

        for piece_type in chess.PIECE_TYPES:
            white_count = len(board.pieces(piece_type, chess.WHITE))
            black_count = len(board.pieces(piece_type, chess.BLACK))

            piece_name = chess.piece_name(piece_type)
            piece_value = PIECE_VALUES.get(piece_name, 0)

            score += (white_count - black_count) * piece_value

        return score

    def _evaluate_position_tables(self, board: chess.Board) -> int:
        """Evaluate piece positions using piece-square tables"""
        score = 0

        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if piece:
                piece_name = chess.piece_name(piece.piece_type)
                table = PIECE_SQUARE_TABLES.get(piece_name, [0] * 64)

                if piece.color == chess.WHITE:
                    score += table[square]
                else:
                    # Flip the square for black pieces
                    flipped_square = chess.square_mirror(square)
                    score -= table[flipped_square]

        return score

    def _evaluate_mobility(self, board: chess.Board) -> int:
        """Evaluate piece mobility"""
        # Store original turn
        original_turn = board.turn

        # Count white mobility
        board.turn = chess.WHITE
        white_mobility = len(list(board.legal_moves))

        # Count black mobility
        board.turn = chess.BLACK
        black_mobility = len(list(board.legal_moves))

        # Restore original turn
        board.turn = original_turn

        return (white_mobility - black_mobility) * MOBILITY_WEIGHT

    def _evaluate_pawn_structure(self, board: chess.Board) -> int:
        """Evaluate pawn structure (basic implementation)"""
        score = 0

        # Count doubled pawns
        for file in range(8):
            white_pawns_on_file = len([sq for sq in chess.SquareSet(chess.BB_FILES[file])
                                     if board.piece_at(sq) and board.piece_at(sq).piece_type == chess.PAWN
                                     and board.piece_at(sq).color == chess.WHITE])
            black_pawns_on_file = len([sq for sq in chess.SquareSet(chess.BB_FILES[file])
                                     if board.piece_at(sq) and board.piece_at(sq).piece_type == chess.PAWN
                                     and board.piece_at(sq).color == chess.BLACK])

            # Penalty for doubled pawns
            if white_pawns_on_file > 1:
                score -= (white_pawns_on_file - 1) * 20
            if black_pawns_on_file > 1:
                score += (black_pawns_on_file - 1) * 20

        return score

    def _evaluate_king_safety(self, board: chess.Board) -> int:
        """Evaluate king safety (basic implementation)"""
        score = 0

        white_king_square = board.king(chess.WHITE)
        black_king_square = board.king(chess.BLACK)

        if white_king_square and black_king_square:
            # Penalty for exposed kings in the center during middlegame
            white_king_file = chess.square_file(white_king_square)
            black_king_file = chess.square_file(black_king_square)

            # Prefer kings on the sides during middlegame
            if white_king_file in [3, 4]:  # e, d files
                score -= 10
            if black_king_file in [3, 4]:
                score += 10

        return score

    def negamax_alphabeta(self, board: chess.Board, depth: int, alpha: int, beta: int,
                         color: int, ply: int = 0, tt_move: Optional[chess.Move] = None,
                         last_move: Optional[chess.Move] = None) -> Tuple[int, Optional[chess.Move]]:
        """Enhanced negamax search with Phase 2 advanced techniques"""

        # Use enhanced search with advanced pruning (Project Arceus Phase 2)
        if self.use_advanced_search and depth >= 3:
            return self._enhanced_negamax_search(board, depth, alpha, beta, ply, tt_move, last_move)

        # Fallback to classic negamax for shallow depths
        self.nodes_searched += 1

        # Check time limit
        if self.time_allocated > 0:
            elapsed = time.time() - self.time_start
            if elapsed > self.time_allocated:
                return alpha, None

        # Terminal node evaluation
        if depth == 0:
            return self.quiescence_search(board, alpha, beta), None

        # Check for game over
        if board.is_game_over():
            if board.is_checkmate():
                return -MATE_VALUE + ply, None
            else:
                return 0, None  # Draw

        # Transposition table lookup
        board_hash = self.get_board_hash(board)
        if board_hash in self.transposition_table:
            stored_depth, stored_score, tt_type, stored_move = self.transposition_table[board_hash]
            if stored_depth >= depth:
                if tt_type == TT_EXACT:
                    return stored_score, stored_move
                elif tt_type == TT_ALPHA and stored_score <= alpha:
                    return alpha, stored_move
                elif tt_type == TT_BETA and stored_score >= beta:
                    return beta, stored_move

        best_move = None
        best_score = -INFINITY
        alpha_original = alpha

        # Enhanced move ordering with IID
        moves = self._enhanced_move_ordering(board, ply, tt_move, last_move)

        # If no moves available, this is checkmate or stalemate
        if not moves:
            if board.is_checkmate():
                return -MATE_VALUE + ply, None
            else:
                return 0, None  # Stalemate

        for move_idx, move in enumerate(moves):
            # Validate move is legal before processing
            if move not in board.legal_moves:
                continue

            board.push(move)

            # Calculate search extensions
            extension = 0
            if self.use_advanced_pruning:
                extension = self.search_extensions.calculate_extensions(
                    board, move, depth, ply, 0, tt_move
                )

            score, _ = self.negamax_alphabeta(board, depth - 1 + extension, -beta, -alpha, -color, ply + 1, None, move)
            score = -score
            board.pop()

            if score > best_score:
                best_score = score
                best_move = move

            alpha = max(alpha, score)

            # Beta cutoff
            if beta <= alpha:
                # Update search heuristics
                if not board.is_capture(move):
                    self._store_killer_move(move, ply)
                    self.enhanced_search.update_killer_moves(ply, move)
                    self.enhanced_search.update_history_scores(move, depth, True)

                self.enhanced_search.record_cutoff(move_idx)
                break
            else:
                # Update history for non-cutoff moves
                if not board.is_capture(move):
                    self.enhanced_search.update_history_scores(move, depth, False)

        # Store in transposition table
        tt_type = TT_EXACT
        if best_score <= alpha_original:
            tt_type = TT_ALPHA
        elif best_score >= beta:
            tt_type = TT_BETA

        self.transposition_table[board_hash] = (depth, best_score, tt_type, best_move)

        # If no move was found, return a legal move as fallback
        if best_move is None and moves:
            legal_moves = list(board.legal_moves)
            if legal_moves:
                best_move = legal_moves[0]

        return best_score, best_move

    def _enhanced_negamax_search(self, board: chess.Board, depth: int, alpha: int, beta: int,
                               ply: int, tt_move: Optional[chess.Move],
                               last_move: Optional[chess.Move]) -> Tuple[int, Optional[chess.Move]]:
        """Enhanced search with advanced pruning techniques"""
        self.nodes_searched += 1

        # Check time limit
        if self.time_allocated > 0:
            elapsed = time.time() - self.time_start
            if elapsed > self.time_allocated:
                return alpha, None

        # Terminal conditions
        if depth <= 0:
            return self.quiescence_search(board, alpha, beta), None

        if board.is_game_over():
            if board.is_checkmate():
                return -MATE_VALUE + ply, None
            else:
                return 0, None

        in_check = board.is_check()
        is_pv_node = (beta - alpha) > 1

        # Transposition table lookup
        board_hash = self.get_board_hash(board)
        stored_move = None
        if board_hash in self.transposition_table:
            stored_depth, stored_score, tt_type, stored_move = self.transposition_table[board_hash]
            if stored_depth >= depth:
                if tt_type == TT_EXACT:
                    return stored_score, stored_move
                elif tt_type == TT_ALPHA and stored_score <= alpha:
                    return alpha, stored_move
                elif tt_type == TT_BETA and stored_score >= beta:
                    return beta, stored_move

        # Use TT move if available, otherwise stored move
        if tt_move is None:
            tt_move = stored_move

        # Advanced pruning techniques
        if self.use_advanced_pruning and not in_check and not is_pv_node:

            # Multi-cut pruning
            multi_cut_score = self.advanced_pruning.try_multi_cut_pruning(
                board, depth, beta, ply, self._search_wrapper
            )
            if multi_cut_score is not None:
                return multi_cut_score, None

            # Probcut pruning
            probcut_score = self.advanced_pruning.try_probcut_pruning(
                board, depth, beta, ply, self._search_wrapper
            )
            if probcut_score is not None:
                return probcut_score, None

        # Internal Iterative Deepening
        if (self.use_iid and tt_move is None and
            self.enhanced_search.iid.should_do_iid(depth, is_pv_node, tt_move, in_check)):

            tt_move = self.enhanced_search.iid.perform_iid(
                board, depth, alpha, beta, ply, is_pv_node, self._search_wrapper
            )

        # Enhanced move ordering
        moves = self.enhanced_search.enhanced_move_ordering(board, ply, tt_move, last_move)
        if not moves:
            return 0, None

        best_move = None
        best_score = -INFINITY
        alpha_original = alpha
        moves_searched = 0

        # Main search loop with advanced techniques
        for move in moves:
            board.push(move)

            # Enhanced Late Move Pruning
            if (self.use_advanced_pruning and moves_searched > 0 and
                self.advanced_pruning.enhanced_late_move_pruning(
                    board, move, depth, moves_searched, alpha, False)):
                board.pop()
                continue

            # Calculate extensions
            extension = 0
            if self.use_advanced_pruning:
                extension = self.search_extensions.calculate_extensions(
                    board, move, depth, ply, 0, tt_move
                )

            # Search with advanced techniques
            if moves_searched == 0 or is_pv_node:
                # Full window search for first move or PV
                score, _ = self._enhanced_negamax_search(
                    board, depth - 1 + extension, -beta, -alpha, ply + 1, None, move
                )
            else:
                # Zero window search
                score, _ = self._enhanced_negamax_search(
                    board, depth - 1 + extension, -alpha - 1, -alpha, ply + 1, None, move
                )
                # Re-search if it beats alpha
                if score > alpha and score < beta:
                    score, _ = self._enhanced_negamax_search(
                        board, depth - 1 + extension, -beta, -alpha, ply + 1, None, move
                    )

            score = -score
            board.pop()
            moves_searched += 1

            if score > best_score:
                best_score = score
                best_move = move

            alpha = max(alpha, score)

            if beta <= alpha:
                # Update search heuristics
                if not board.is_capture(move):
                    self.enhanced_search.update_killer_moves(ply, move)
                    self.enhanced_search.update_history_scores(move, depth, True)
                    if last_move:
                        self.enhanced_search.update_counter_moves(last_move, move)

                self.enhanced_search.record_cutoff(moves_searched - 1)
                break

        # Store in transposition table
        tt_type = TT_EXACT
        if best_score <= alpha_original:
            tt_type = TT_ALPHA
        elif best_score >= beta:
            tt_type = TT_BETA

        self.transposition_table[board_hash] = (depth, best_score, tt_type, best_move)

        return best_score, best_move

    def _search_wrapper(self, board: chess.Board, depth: int, alpha: int, beta: int, ply: int) -> Tuple[int, Optional[chess.Move]]:
        """Wrapper for search function used by advanced pruning techniques"""
        return self.negamax_alphabeta(board, depth, alpha, beta, 1, ply)

    def _enhanced_move_ordering(self, board: chess.Board, ply: int,
                              tt_move: Optional[chess.Move],
                              last_move: Optional[chess.Move]) -> List[chess.Move]:
        """Enhanced move ordering using all available heuristics"""
        if self.use_iid and self.use_advanced_pruning:
            return self.enhanced_search.enhanced_move_ordering(board, ply, tt_move, last_move)
        else:
            return self._order_moves(board, ply)

    def quiescence_search(self, board: chess.Board, alpha: int, beta: int) -> int:
        """Quiescence search to avoid horizon effect"""
        self.nodes_searched += 1

        # Stand pat score
        stand_pat = self.evaluate_position(board)

        if stand_pat >= beta:
            return beta
        if alpha < stand_pat:
            alpha = stand_pat

        # Generate capture moves only
        captures = [move for move in board.legal_moves if board.is_capture(move)]

        for move in captures:
            board.push(move)
            score = -self.quiescence_search(board, -beta, -alpha)
            board.pop()

            if score >= beta:
                return beta
            if score > alpha:
                alpha = score

        return alpha

    def _order_moves(self, board: chess.Board, ply: int) -> List[chess.Move]:
        """Order moves for better alpha-beta pruning"""
        moves = list(board.legal_moves)
        move_scores = []

        for move in moves:
            score = 0

            # Prioritize captures
            if board.is_capture(move):
                captured_piece = board.piece_at(move.to_square)
                if captured_piece:
                    moving_piece = board.piece_at(move.from_square)
                    if moving_piece:
                        # MVV-LVA (Most Valuable Victim - Least Valuable Attacker)
                        victim_value = PIECE_VALUES.get(chess.piece_name(captured_piece.piece_type), 0)
                        attacker_value = PIECE_VALUES.get(chess.piece_name(moving_piece.piece_type), 0)
                        score = SCORE_CAPTURE + victim_value - attacker_value

            # Killer moves
            if ply < len(self.killer_moves):
                if move == self.killer_moves[ply][0]:
                    score = SCORE_KILLER_1
                elif move == self.killer_moves[ply][1]:
                    score = SCORE_KILLER_2

            # History heuristic
            if score == 0:  # Only for quiet moves
                score = self.history_table[move.from_square][move.to_square]

            move_scores.append((score, move))

        # Sort by score (highest first)
        move_scores.sort(key=lambda x: x[0], reverse=True)
        return [move for score, move in move_scores]

    def _store_killer_move(self, move: chess.Move, ply: int):
        """Store killer move for move ordering"""
        if ply < len(self.killer_moves):
            if move != self.killer_moves[ply][0]:
                self.killer_moves[ply][1] = self.killer_moves[ply][0]
                self.killer_moves[ply][0] = move

    def search(self, board: chess.Board, depth: int, time_limit: float = None) -> Tuple[chess.Move, int]:
        """Main search interface with iterative deepening and aspiration windows"""
        self.current_board = board.copy()
        self.nodes_searched = 0
        self.time_start = time.time()
        self.time_allocated = time_limit or DEFAULT_MOVE_TIME
        self.search_depth = 0  # Reset search depth
        self.max_depth_reached = 0

        best_move = None
        best_score = 0
        prev_score = 0

        # Reset advanced search statistics
        if self.use_advanced_search:
            self.advanced_search.reset_statistics()

        if self.use_advanced_pruning:
            self.advanced_pruning.reset_statistics()
            self.search_extensions.reset_statistics()
            self.enhanced_search.iid.reset_statistics()

        # Iterative deepening with aspiration windows
        for current_depth in range(1, depth + 1):
            search_start_time = time.time()

            # Use aspiration windows for deeper searches
            if current_depth >= 5 and best_move:
                if self.use_advanced_search:
                    score, move = self.aspiration_windows.search_with_aspiration(
                        lambda b, d, a, beta, p: self.advanced_search.search_with_lmr(b, d, a, beta, p, True, True),
                        board, current_depth, prev_score
                    )
                else:
                    score, move = self.aspiration_windows.search_with_aspiration(
                        lambda b, d, a, beta, p: self.negamax_alphabeta(b, d, a, beta, 1, p),
                        board, current_depth, prev_score
                    )
            else:
                # Use advanced search with LMR if enabled
                if self.use_advanced_search:
                    score, move = self.advanced_search.search_with_lmr(
                        board, current_depth, -INFINITY, INFINITY, 0, True, True
                    )
                else:
                    # Full window search for shallow depths
                    score, move = self.negamax_alphabeta(board, current_depth, -INFINITY, INFINITY, 1, 0, None, None)

            # Check if we ran out of time
            elapsed = time.time() - self.time_start
            search_elapsed = time.time() - search_start_time

            if self.time_allocated > 0 and elapsed > self.time_allocated * 0.8:
                # If we ran out of time, don't update the result
                break

            if move:
                best_move = move
                best_score = score
                prev_score = score
                self.search_depth = current_depth  # Update actual depth reached
                self.max_depth_reached = max(self.max_depth_reached, current_depth)

            # Print search info (optional)
            if DEBUG_SEARCH:
                stats = ""
                if self.use_advanced_search:
                    search_stats = self.advanced_search.get_search_statistics()
                    stats = f" LMR:{search_stats['lmr_reductions']} NM:{search_stats['null_move_cutoffs']}"

                if self.use_advanced_pruning:
                    pruning_stats = self.advanced_pruning.get_pruning_statistics()
                    stats += f" MC:{pruning_stats['multi_cut_prunes']} SE:{pruning_stats['singular_extensions']}"

                nps = self.nodes_searched / max(search_elapsed, 0.001)
                print(f"Depth {current_depth}: {move} ({score}) - {self.nodes_searched} nodes - {nps:.0f} NPS{stats}")

            # Early exit if we have a forced mate
            if abs(best_score) >= MATE_VALUE - 100:
                break

        return best_move, best_score

    def set_search_mode(self, advanced: bool = True, tactical: bool = True,
                       advanced_pruning: bool = True, iid: bool = True,
                       neural: bool = True, leela: bool = True):
        """Configure search mode (Project Arceus Phase 2, 3 & 4 features)"""
        self.use_advanced_search = advanced
        self.use_tactical_evaluation = tactical
        self.use_advanced_pruning = advanced_pruning
        self.use_iid = iid
        self.use_neural_evaluation = neural
        self.use_leela_evaluation = leela

    def get_engine_statistics(self) -> Dict:
        """Get comprehensive engine statistics"""
        time_elapsed = time.time() - self.time_start if self.time_start > 0 else 0
        nps = self.nodes_searched / max(time_elapsed, 0.001)

        stats = {
            'nodes_searched': self.nodes_searched,
            'time_elapsed': time_elapsed,
            'nps': nps,
            'search_depth': self.search_depth,
            'max_depth_reached': self.max_depth_reached,
            'transposition_table_size': len(self.transposition_table),
            'search_mode': {
                'advanced_search': self.use_advanced_search,
                'tactical_evaluation': self.use_tactical_evaluation,
                'advanced_pruning': self.use_advanced_pruning,
                'iid_enabled': self.use_iid,
                'neural_evaluation': self.use_neural_evaluation,
                'leela_evaluation': self.use_leela_evaluation
            }
        }

        if self.use_advanced_search:
            stats['advanced_search'] = self.advanced_search.get_search_statistics()

        if self.use_tactical_evaluation:
            stats['tactical_features'] = self.houdini_tactics.get_tactical_statistics()

        if self.use_advanced_pruning:
            stats['advanced_pruning'] = self.advanced_pruning.get_pruning_statistics()
            stats['search_extensions'] = self.search_extensions.get_extension_statistics()

        if self.use_iid:
            stats['enhanced_search'] = self.enhanced_search.get_comprehensive_statistics()

        # Neural Foundation statistics (Phase 3)
        if self.use_neural_evaluation:
            stats['neural_foundation'] = self.neural_foundation.get_neural_statistics()

        # Leela Integration statistics (Phase 4)
        if self.use_leela_evaluation:
            stats['leela_integration'] = self.leela_integration.get_integration_statistics()

        return stats
