import time
from typing import Optional
from constants import *
import chess
import math
from typing import Dict, List

class TimeManager:
    """
    Time management system for chess engine
    Handles time allocation and search time limits
    """

    def __init__(self):
        self.start_time = 0.0
        self.allocated_time = 0.0
        self.time_left = 0.0
        self.increment = 0.0
        self.moves_to_go = 0
        self.move_time = 0.0
        self.infinite = False
        self.nodes_limit = 0
        self.depth_limit = 0

        # Time management parameters
        self.time_buffer = TIME_BUFFER
        self.panic_time_threshold = 0.1  # 10% of allocated time
        self.time_usage_history = []
        self.average_time_per_move = 1.0

        # Search stability tracking
        self.best_move_changes = 0
        self.last_best_move = None

        # Adaptive time management
        self.position_complexity_cache = {}
        self.time_multipliers = {
            'opening': 0.3,     # Use less time in opening
            'middlegame': 1.0,  # Normal time usage
            'endgame': 1.2,     # Slightly more time in endgame
            'tactical': 1.5,    # More time for tactical positions
            'critical': 2.0     # Much more time for critical positions
        }

        # Game phase tracking
        self.game_phase = 'opening'
        self.move_count = 0

    def start_search(self, time_control: dict, board: chess.Board = None) -> float:
        """
        Start time management for a new search with adaptive allocation
        Returns allocated time for this move
        """
        self.start_time = time.time()
        self.infinite = time_control.get('infinite', False)

        if self.infinite:
            self.allocated_time = float('inf')
            return float('inf')

        # Extract time control parameters
        self.time_left = time_control.get('wtime' if time_control.get('side') == chess.WHITE else 'btime', 0) / 1000.0
        self.increment = time_control.get('winc' if time_control.get('side') == chess.WHITE else 'binc', 0) / 1000.0
        self.moves_to_go = time_control.get('movestogo', 0)
        self.move_time = time_control.get('movetime', 0) / 1000.0
        self.nodes_limit = time_control.get('nodes', 0)

        # Calculate adaptive time allocation
        if board:
            self.allocated_time = self.calculate_adaptive_time(board)
        else:
            self.allocated_time = self.calculate_basic_time()
        self.depth_limit = time_control.get('depth', 0)

        return self.allocated_time

    def calculate_adaptive_time(self, board: chess.Board) -> float:
        """Calculate time allocation based on position complexity"""
        # Get base time allocation
        base_time = self.calculate_basic_time()

        # Calculate position complexity
        complexity = self.calculate_position_complexity(board)

        # Determine game phase
        self.game_phase = self.determine_game_phase(board)

        # Apply multipliers
        phase_multiplier = self.time_multipliers.get(self.game_phase, 1.0)
        complexity_multiplier = 1.0 + (complexity - 0.5) * 0.5  # Scale complexity

        # Calculate final time
        final_time = base_time * phase_multiplier * complexity_multiplier

        # Apply safety limits
        max_time = self.time_left * 0.25  # Never use more than 25% of remaining time
        min_time = 0.1  # At least 100ms

        return max(min_time, min(final_time, max_time))

    def calculate_basic_time(self) -> float:
        """Calculate basic time allocation without position analysis"""
        # Fixed move time
        if self.move_time > 0:
            return self.move_time - self.time_buffer

        # Tournament time control
        if self.moves_to_go > 0:
            # Calculate time per move with some buffer
            moves_remaining = max(self.moves_to_go, 5)  # Assume at least 5 moves
            time_per_move = self.time_left / moves_remaining
            return max(0.1, time_per_move * 0.8)  # Use 80% of calculated time

        # Increment time control
        if self.increment > 0:
            # Use increment plus some of the remaining time
            base_time = self.increment + (self.time_left / 40)  # Assume 40 more moves
            return max(0.1, base_time * 0.9)

        # Fallback: use a fraction of remaining time
        return max(0.1, self.time_left / 30)

    def calculate_position_complexity(self, board: chess.Board) -> float:
        """Calculate position complexity (0.0 to 1.0)"""
        # Check cache first
        fen = board.fen()
        if fen in self.position_complexity_cache:
            return self.position_complexity_cache[fen]

        complexity = 0.0

        # Number of legal moves (mobility)
        legal_moves = len(list(board.legal_moves))
        complexity += min(legal_moves / 40.0, 1.0) * 0.3  # Normalize to 0.3

        # Number of pieces (more pieces = more complexity)
        piece_count = len(board.piece_map())
        complexity += min(piece_count / 32.0, 1.0) * 0.2  # Normalize to 0.2

        # Tactical indicators
        if board.is_check():
            complexity += 0.2

        # Count attacks and defenses
        attacks = 0
        for square in chess.SQUARES:
            if board.piece_at(square):
                attacks += len(board.attacks(square))
        complexity += min(attacks / 100.0, 1.0) * 0.2  # Normalize to 0.2

        # King safety
        white_king = board.king(chess.WHITE)
        black_king = board.king(chess.BLACK)

        if white_king and black_king:
            # Check if kings are in danger
            white_attackers = len(board.attackers(chess.BLACK, white_king))
            black_attackers = len(board.attackers(chess.WHITE, black_king))
            complexity += min((white_attackers + black_attackers) / 8.0, 1.0) * 0.1

        # Cache the result
        complexity = min(complexity, 1.0)
        self.position_complexity_cache[fen] = complexity

        return complexity

    def determine_game_phase(self, board: chess.Board) -> str:
        """Determine current game phase"""
        # Count pieces
        piece_count = len(board.piece_map())

        # Count major pieces (queens, rooks)
        major_pieces = 0
        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if piece and piece.piece_type in [chess.QUEEN, chess.ROOK]:
                major_pieces += 1

        # Opening phase
        if piece_count >= 28:
            return 'opening'

        # Endgame phase
        if piece_count <= 12 or major_pieces <= 2:
            return 'endgame'

        # Check for tactical positions
        if board.is_check() or self.is_tactical_position(board):
            return 'tactical'

        # Check for critical positions
        if self.is_critical_position(board):
            return 'critical'

        # Default to middlegame
        return 'middlegame'

    def is_tactical_position(self, board: chess.Board) -> bool:
        """Check if position has tactical elements"""
        # Check for hanging pieces
        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if piece:
                attackers = board.attackers(not piece.color, square)
                defenders = board.attackers(piece.color, square)
                if len(attackers) > len(defenders):
                    return True

        # Check for pins and forks (simplified)
        for move in board.legal_moves:
            if board.is_capture(move):
                return True

        return False

    def is_critical_position(self, board: chess.Board) -> bool:
        """Check if position is critical (mate threats, etc.)"""
        # Check for mate in few moves
        if board.is_checkmate():
            return True

        # Check for stalemate threats
        if board.is_stalemate():
            return True

        # Check for insufficient material
        if board.is_insufficient_material():
            return True

        # Check for repeated positions
        if board.is_repetition():
            return True

        return False

        # Calculate allocated time
        if self.move_time > 0:
            # Fixed time per move
            self.allocated_time = self.move_time
        elif self.nodes_limit > 0 or self.depth_limit > 0:
            # Node or depth limited search
            self.allocated_time = float('inf')
        else:
            # Time control based allocation
            self.allocated_time = self._calculate_time_allocation()

        return self.allocated_time

    def _calculate_time_allocation(self) -> float:
        """Calculate time allocation based on time control"""
        if self.time_left <= 0:
            return DEFAULT_MOVE_TIME

        # Basic time allocation strategies
        if self.moves_to_go > 0:
            # Tournament time control (e.g., 40 moves in 2 hours)
            return self._calculate_tournament_time()
        else:
            # Sudden death or increment time control
            return self._calculate_increment_time()

    def _calculate_tournament_time(self) -> float:
        """Calculate time for tournament time control"""
        # Reserve some time for later moves
        safety_factor = 0.95

        # Basic allocation: divide remaining time by remaining moves
        base_time = (self.time_left * safety_factor) / max(self.moves_to_go, 1)

        # Add increment
        base_time += self.increment

        # Apply time buffer
        return max(base_time - self.time_buffer, 0.1)

    def _calculate_increment_time(self) -> float:
        """Calculate time for increment/sudden death time control"""
        # Estimate moves remaining in game (typical game has 40-80 moves)
        estimated_moves_remaining = 30

        # Use a portion of remaining time plus increment
        time_per_move = self.time_left / estimated_moves_remaining

        # Add increment (can use most of it since we get it back)
        time_per_move += self.increment * 0.8

        # Emergency time management
        if self.time_left < 60:  # Less than 1 minute
            time_per_move = min(time_per_move, self.time_left * 0.1)
        elif self.time_left < 300:  # Less than 5 minutes
            time_per_move = min(time_per_move, self.time_left * 0.05)

        return max(time_per_move - self.time_buffer, 0.1)

    def should_stop_search(self, depth: int = 0, nodes: int = 0,
                          best_move: chess.Move = None) -> bool:
        """Check if search should be stopped"""
        if self.infinite:
            return False

        current_time = time.time()
        elapsed_time = current_time - self.start_time

        # Hard time limit
        if elapsed_time >= self.allocated_time:
            return True

        # Node limit
        if self.nodes_limit > 0 and nodes >= self.nodes_limit:
            return True

        # Depth limit
        if self.depth_limit > 0 and depth >= self.depth_limit:
            return True

        # Soft time limit with search stability
        if elapsed_time >= self.allocated_time * 0.7:
            if self._is_search_stable(best_move):
                return True

        # Emergency stop if running out of time
        if self.time_left > 0 and elapsed_time >= self.time_left * 0.9:
            return True

        return False

    def _is_search_stable(self, best_move: chess.Move) -> bool:
        """Check if search is stable (best move not changing)"""
        if best_move != self.last_best_move:
            self.best_move_changes += 1
            self.last_best_move = best_move

        # Search is stable if best move hasn't changed recently
        return self.best_move_changes <= 2

    def update_time_usage(self, search_time: float):
        """Update time usage statistics"""
        self.time_usage_history.append(search_time)

        # Keep only recent history
        if len(self.time_usage_history) > 20:
            self.time_usage_history.pop(0)

        # Update average time per move
        if self.time_usage_history:
            self.average_time_per_move = sum(self.time_usage_history) / len(self.time_usage_history)

    def get_elapsed_time(self) -> float:
        """Get elapsed time since search start"""
        return time.time() - self.start_time

    def get_remaining_time(self) -> float:
        """Get remaining allocated time"""
        if self.infinite:
            return float('inf')
        return max(0, self.allocated_time - self.get_elapsed_time())

    def is_panic_time(self) -> bool:
        """Check if we're in panic time (very low on time)"""
        if self.infinite:
            return False
        return self.get_remaining_time() < self.panic_time_threshold

    def should_extend_time(self, position_complexity: float = 1.0) -> bool:
        """Check if time should be extended for complex positions"""
        if self.infinite or self.move_time > 0:
            return False

        # Extend time for complex positions if we have time available
        if position_complexity > 1.5 and self.time_left > self.allocated_time * 5:
            return True

        return False

    def get_time_for_depth(self, target_depth: int, current_depth: int) -> float:
        """Estimate time needed to reach target depth"""
        if current_depth <= 0:
            return self.allocated_time

        # Assume exponential time growth (rough approximation)
        time_per_depth = self.get_elapsed_time() / current_depth
        remaining_depths = target_depth - current_depth

        return time_per_depth * (2 ** remaining_depths)

    def adjust_time_for_position(self, board: chess.Board) -> float:
        """Adjust allocated time based on position characteristics"""
        complexity_factor = self._assess_position_complexity(board)

        # Adjust time allocation
        adjusted_time = self.allocated_time * complexity_factor

        # Ensure we don't exceed available time
        max_time = self.time_left * 0.5 if self.time_left > 0 else self.allocated_time

        return min(adjusted_time, max_time)

    def _assess_position_complexity(self, board: chess.Board) -> float:
        """Assess position complexity to adjust time allocation"""
        complexity = 1.0

        # More complex if in check
        if board.is_check():
            complexity *= 1.3

        # More complex with many pieces
        piece_count = len(board.piece_map())
        if piece_count > 24:  # Opening/middlegame
            complexity *= 1.2
        elif piece_count < 10:  # Endgame
            complexity *= 0.8

        # More complex with many legal moves
        legal_moves = len(list(board.legal_moves))
        if legal_moves > 35:
            complexity *= 1.1
        elif legal_moves < 15:
            complexity *= 0.9

        # More complex in tactical positions (approximation)
        captures = len([move for move in board.legal_moves if board.is_capture(move)])
        if captures > 5:
            complexity *= 1.15

        return complexity

    def reset_for_new_game(self):
        """Reset time manager for new game"""
        self.time_usage_history.clear()
        self.average_time_per_move = 1.0
        self.best_move_changes = 0
        self.last_best_move = None

    def get_time_control_string(self) -> str:
        """Get time control as string for display"""
        if self.infinite:
            return "Infinite"
        elif self.move_time > 0:
            return f"{self.move_time:.1f}s per move"
        elif self.nodes_limit > 0:
            return f"{self.nodes_limit} nodes"
        elif self.depth_limit > 0:
            return f"Depth {self.depth_limit}"
        else:
            time_str = f"{self.time_left:.1f}s"
            if self.increment > 0:
                time_str += f" + {self.increment:.1f}s"
            if self.moves_to_go > 0:
                time_str += f" for {self.moves_to_go} moves"
            return time_str

    def get_time_statistics(self) -> dict:
        """Get time usage statistics"""
        return {
            'allocated_time': self.allocated_time,
            'elapsed_time': self.get_elapsed_time(),
            'remaining_time': self.get_remaining_time(),
            'average_time_per_move': self.average_time_per_move,
            'time_usage_history': self.time_usage_history.copy(),
            'best_move_changes': self.best_move_changes,
            'is_panic_time': self.is_panic_time()
        }
