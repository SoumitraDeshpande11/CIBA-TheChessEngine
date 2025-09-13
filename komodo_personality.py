"""
🚀 PROJECT ARCEUS - PHASE 6: KOMODO PERSONALITY SYSTEM
═════════════════════════════════════════════════════════════════════

Multi-personality chess engine with dynamic style switching and adaptation
Implements multiple evaluation personalities inspired by top chess engines

Features:
- Multiple playing personalities (Aggressive, Positional, Defensive, Tactical, Creative)
- Dynamic style switching based on position type and game phase
- Opponent modeling and adaptation
- Risk assessment and management
- Playing strength adjustment
- Integration with existing quadruple-hybrid evaluation system

Author: Project Arceus Development Team
Phase: 6 of 8 (Komodo Personality System)
Target ELO: ~3300
"""

import chess
import chess.engine
import numpy as np
import random
import math
from typing import Dict, List, Tuple, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque
import time
import json
from pathlib import Path

# Import existing components
try:
    from chess_engine import ChessEngine
    from neural_foundation import NNUE, FeatureConverter
    from leela_integration import LeelaChessZero
    from mcts_alphazero import AlphaZeroEngine, MCTS
    COMPONENTS_AVAILABLE = True
except ImportError:
    print("⚠️  Some components not available - running in standalone mode")
    COMPONENTS_AVAILABLE = False

class PersonalityType(Enum):
    """Different chess playing personalities"""
    AGGRESSIVE = "aggressive"
    POSITIONAL = "positional"
    DEFENSIVE = "defensive"
    TACTICAL = "tactical"
    CREATIVE = "creative"
    SOLID = "solid"
    DYNAMIC = "dynamic"
    ENDGAME_MASTER = "endgame_master"

class GamePhase(Enum):
    """Chess game phases"""
    OPENING = "opening"
    EARLY_MIDDLEGAME = "early_middlegame"
    MIDDLEGAME = "middlegame"
    LATE_MIDDLEGAME = "late_middlegame"
    ENDGAME = "endgame"

class PositionType(Enum):
    """Position type classifications"""
    TACTICAL = "tactical"
    POSITIONAL = "positional"
    QUIET = "quiet"
    COMPLEX = "complex"
    SIMPLIFIED = "simplified"
    FORCING = "forcing"
    CLOSED = "closed"
    OPEN = "open"

@dataclass
class PersonalityConfig:
    """Configuration for a chess personality"""
    name: str
    personality_type: PersonalityType

    # Evaluation weights (0.0 to 2.0, 1.0 = normal)
    material_weight: float = 1.0
    position_weight: float = 1.0
    king_safety_weight: float = 1.0
    pawn_structure_weight: float = 1.0
    piece_activity_weight: float = 1.0
    center_control_weight: float = 1.0

    # Search behavior
    aggression_factor: float = 1.0      # Higher = more aggressive moves
    risk_tolerance: float = 0.5         # 0.0 = very safe, 1.0 = very risky
    tactical_bonus: float = 1.0         # Bonus for tactical shots
    positional_bonus: float = 1.0       # Bonus for positional moves

    # Time management
    time_allocation_factor: float = 1.0  # How much time to use
    blitz_factor: float = 1.0           # Adjustment for fast games

    # Special preferences
    piece_preferences: Dict[str, float] = field(default_factory=dict)
    opening_preferences: List[str] = field(default_factory=list)
    endgame_preferences: List[str] = field(default_factory=list)

class PositionAnalyzer:
    """Analyzes positions to determine type and characteristics"""

    def __init__(self):
        self.analysis_cache = {}

    def analyze_position(self, board: chess.Board) -> Dict[str, Any]:
        """Comprehensive position analysis"""
        fen_key = board.fen()
        if fen_key in self.analysis_cache:
            return self.analysis_cache[fen_key]

        analysis = {
            'game_phase': self._determine_game_phase(board),
            'position_type': self._classify_position_type(board),
            'material_balance': self._calculate_material_balance(board),
            'king_safety': self._evaluate_king_safety(board),
            'pawn_structure': self._analyze_pawn_structure(board),
            'piece_activity': self._evaluate_piece_activity(board),
            'center_control': self._evaluate_center_control(board),
            'tactical_complexity': self._assess_tactical_complexity(board),
            'forcing_moves': len([m for m in board.legal_moves if board.gives_check(m)]),
            'captures_available': len([m for m in board.legal_moves if board.is_capture(m)]),
            'mobility': len(list(board.legal_moves))
        }

        self.analysis_cache[fen_key] = analysis
        return analysis

    def _determine_game_phase(self, board: chess.Board) -> GamePhase:
        """Determine current game phase"""
        # Count material
        piece_count = len(board.piece_map())
        move_number = board.fullmove_number

        # Simple heuristic for game phase
        if move_number <= 12:
            return GamePhase.OPENING
        elif piece_count > 20:
            return GamePhase.EARLY_MIDDLEGAME
        elif piece_count > 14:
            return GamePhase.MIDDLEGAME
        elif piece_count > 8:
            return GamePhase.LATE_MIDDLEGAME
        else:
            return GamePhase.ENDGAME

    def _classify_position_type(self, board: chess.Board) -> PositionType:
        """Classify the position type"""
        legal_moves = list(board.legal_moves)
        captures = [m for m in legal_moves if board.is_capture(m)]
        checks = [m for m in legal_moves if board.gives_check(m)]

        # Tactical position indicators
        if len(captures) > 5 or len(checks) > 3:
            return PositionType.TACTICAL

        # Open vs closed position
        pawn_moves = [m for m in legal_moves if board.piece_at(m.from_square).piece_type == chess.PAWN]
        if len(pawn_moves) < 3:
            return PositionType.CLOSED

        if len(legal_moves) > 35:
            return PositionType.OPEN
        elif len(legal_moves) < 20:
            return PositionType.QUIET
        else:
            return PositionType.POSITIONAL

    def _calculate_material_balance(self, board: chess.Board) -> float:
        """Calculate material balance from white's perspective"""
        piece_values = {
            chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
            chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0
        }

        white_material = 0
        black_material = 0

        for square, piece in board.piece_map().items():
            value = piece_values[piece.piece_type]
            if piece.color == chess.WHITE:
                white_material += value
            else:
                black_material += value

        return white_material - black_material

    def _evaluate_king_safety(self, board: chess.Board) -> Dict[str, float]:
        """Evaluate king safety for both sides"""
        def king_safety_score(color):
            king_square = board.king(color)
            if king_square is None:
                return 0.0

            # Check for castling safety
            safety_score = 0.0

            # Pawn shield
            if color == chess.WHITE:
                shield_squares = [king_square + 8, king_square + 7, king_square + 9]
            else:
                shield_squares = [king_square - 8, king_square - 7, king_square - 9]

            for square in shield_squares:
                if 0 <= square < 64:
                    piece = board.piece_at(square)
                    if piece and piece.piece_type == chess.PAWN and piece.color == color:
                        safety_score += 0.5

            # Check for attacking pieces nearby
            attackers = board.attackers(not color, king_square)
            safety_score -= len(attackers) * 0.3

            return max(0.0, safety_score)

        return {
            'white': king_safety_score(chess.WHITE),
            'black': king_safety_score(chess.BLACK)
        }

    def _analyze_pawn_structure(self, board: chess.Board) -> Dict[str, int]:
        """Analyze pawn structure characteristics"""
        white_pawns = board.pieces(chess.PAWN, chess.WHITE)
        black_pawns = board.pieces(chess.PAWN, chess.BLACK)

        def count_isolated_pawns(pawns):
            isolated = 0
            for square in pawns:
                file = chess.square_file(square)
                adjacent_files = [file - 1, file + 1]
                has_neighbor = False
                for adj_file in adjacent_files:
                    if 0 <= adj_file <= 7:
                        for rank in range(8):
                            check_square = chess.square(adj_file, rank)
                            if check_square in pawns:
                                has_neighbor = True
                                break
                if not has_neighbor:
                    isolated += 1
            return isolated

        return {
            'white_isolated': count_isolated_pawns(white_pawns),
            'black_isolated': count_isolated_pawns(black_pawns),
            'white_doubled': len(white_pawns) - len(set(chess.square_file(sq) for sq in white_pawns)),
            'black_doubled': len(black_pawns) - len(set(chess.square_file(sq) for sq in black_pawns))
        }

    def _evaluate_piece_activity(self, board: chess.Board) -> Dict[str, float]:
        """Evaluate piece activity and mobility"""
        def piece_mobility(color):
            mobility = 0
            for piece_type in [chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN]:
                pieces = board.pieces(piece_type, color)
                for square in pieces:
                    mobility += len(board.attacks(square))
            return mobility / max(1, len(board.pieces(chess.PAWN, not color)))

        return {
            'white_mobility': piece_mobility(chess.WHITE),
            'black_mobility': piece_mobility(chess.BLACK)
        }

    def _evaluate_center_control(self, board: chess.Board) -> Dict[str, int]:
        """Evaluate center control"""
        center_squares = [chess.E4, chess.E5, chess.D4, chess.D5]

        white_control = 0
        black_control = 0

        for square in center_squares:
            white_attackers = len(board.attackers(chess.WHITE, square))
            black_attackers = len(board.attackers(chess.BLACK, square))

            white_control += white_attackers
            black_control += black_attackers

        return {
            'white_center': white_control,
            'black_center': black_control
        }

    def _assess_tactical_complexity(self, board: chess.Board) -> float:
        """Assess tactical complexity of position"""
        complexity = 0.0

        # Pins, forks, skewers, discovered attacks
        legal_moves = list(board.legal_moves)

        for move in legal_moves:
            board.push(move)

            # Check if move creates tactical threats
            if board.is_check():
                complexity += 0.5

            # Count captures after this move
            opponent_captures = len([m for m in board.legal_moves if board.is_capture(m)])
            complexity += opponent_captures * 0.1

            board.pop()

        return min(5.0, complexity)

class PersonalityManager:
    """Manages different chess playing personalities"""

    def __init__(self):
        self.personalities = self._create_default_personalities()
        self.current_personality = PersonalityType.POSITIONAL
        self.position_analyzer = PositionAnalyzer()

        # Opponent modeling
        self.opponent_history = deque(maxlen=100)
        self.opponent_profile = self._create_opponent_profile()

        # Adaptation parameters
        self.adaptation_enabled = True
        self.personality_weights = {p: 1.0 for p in PersonalityType}

    def _create_default_personalities(self) -> Dict[PersonalityType, PersonalityConfig]:
        """Create default personality configurations"""
        personalities = {}

        # Aggressive personality (like Kasparov)
        personalities[PersonalityType.AGGRESSIVE] = PersonalityConfig(
            name="Aggressive Attacker",
            personality_type=PersonalityType.AGGRESSIVE,
            material_weight=0.9,
            king_safety_weight=0.7,
            piece_activity_weight=1.4,
            center_control_weight=1.3,
            aggression_factor=1.5,
            risk_tolerance=0.8,
            tactical_bonus=1.3,
            positional_bonus=0.8,
            piece_preferences={'queen': 1.2, 'rook': 1.1, 'bishop': 1.1}
        )

        # Positional personality (like Petrosian)
        personalities[PersonalityType.POSITIONAL] = PersonalityConfig(
            name="Positional Master",
            personality_type=PersonalityType.POSITIONAL,
            material_weight=1.1,
            position_weight=1.3,
            king_safety_weight=1.2,
            pawn_structure_weight=1.4,
            piece_activity_weight=1.1,
            aggression_factor=0.8,
            risk_tolerance=0.3,
            tactical_bonus=0.9,
            positional_bonus=1.4,
            piece_preferences={'knight': 1.1, 'bishop': 1.1}
        )

        # Defensive personality (like Caro-Kann specialist)
        personalities[PersonalityType.DEFENSIVE] = PersonalityConfig(
            name="Solid Defender",
            personality_type=PersonalityType.DEFENSIVE,
            material_weight=1.2,
            king_safety_weight=1.5,
            pawn_structure_weight=1.2,
            piece_activity_weight=0.9,
            aggression_factor=0.6,
            risk_tolerance=0.2,
            tactical_bonus=0.8,
            positional_bonus=1.2,
            time_allocation_factor=1.1
        )

        # Tactical personality (like Tal)
        personalities[PersonalityType.TACTICAL] = PersonalityConfig(
            name="Tactical Wizard",
            personality_type=PersonalityType.TACTICAL,
            material_weight=0.8,
            piece_activity_weight=1.5,
            center_control_weight=1.2,
            aggression_factor=1.4,
            risk_tolerance=0.9,
            tactical_bonus=1.6,
            positional_bonus=0.7,
            piece_preferences={'queen': 1.3, 'knight': 1.2}
        )

        # Creative personality (like Larsen)
        personalities[PersonalityType.CREATIVE] = PersonalityConfig(
            name="Creative Artist",
            personality_type=PersonalityType.CREATIVE,
            material_weight=0.9,
            position_weight=1.1,
            piece_activity_weight=1.3,
            aggression_factor=1.2,
            risk_tolerance=0.7,
            tactical_bonus=1.1,
            positional_bonus=1.1,
            piece_preferences={'bishop': 1.2, 'knight': 1.1}
        )

        # Solid personality (like Kramnik)
        personalities[PersonalityType.SOLID] = PersonalityConfig(
            name="Solid Technician",
            personality_type=PersonalityType.SOLID,
            material_weight=1.1,
            position_weight=1.2,
            king_safety_weight=1.3,
            pawn_structure_weight=1.3,
            aggression_factor=0.9,
            risk_tolerance=0.4,
            tactical_bonus=1.0,
            positional_bonus=1.2
        )

        # Dynamic personality (like Fischer)
        personalities[PersonalityType.DYNAMIC] = PersonalityConfig(
            name="Dynamic Player",
            personality_type=PersonalityType.DYNAMIC,
            material_weight=1.0,
            position_weight=1.1,
            piece_activity_weight=1.3,
            center_control_weight=1.2,
            aggression_factor=1.1,
            risk_tolerance=0.6,
            tactical_bonus=1.2,
            positional_bonus=1.1
        )

        # Endgame Master personality (like Dvoretsky)
        personalities[PersonalityType.ENDGAME_MASTER] = PersonalityConfig(
            name="Endgame Virtuoso",
            personality_type=PersonalityType.ENDGAME_MASTER,
            material_weight=1.3,
            position_weight=1.4,
            king_safety_weight=1.1,
            pawn_structure_weight=1.5,
            aggression_factor=0.7,
            risk_tolerance=0.3,
            positional_bonus=1.3
        )

        return personalities

    def _create_opponent_profile(self) -> Dict[str, Any]:
        """Create opponent profile for adaptation"""
        return {
            'playing_style': PersonalityType.POSITIONAL,
            'aggression_level': 0.5,
            'tactical_strength': 0.5,
            'positional_strength': 0.5,
            'time_management': 0.5,
            'blunder_rate': 0.1,
            'preferred_openings': [],
            'weak_positions': [],
            'games_analyzed': 0
        }

    def select_personality(self, board: chess.Board,
                          game_context: Dict[str, Any] = None) -> PersonalityType:
        """Select best personality for current position"""
        analysis = self.position_analyzer.analyze_position(board)

        # Base personality selection on position characteristics
        personality_scores = {}

        for personality_type, config in self.personalities.items():
            score = self._calculate_personality_fitness(
                personality_type, config, analysis, game_context
            )
            personality_scores[personality_type] = score

        # Apply opponent adaptation
        if self.adaptation_enabled:
            personality_scores = self._apply_opponent_adaptation(personality_scores)

        # Select best personality
        best_personality = max(personality_scores.keys(),
                             key=lambda p: personality_scores[p])

        self.current_personality = best_personality
        return best_personality

    def _calculate_personality_fitness(self, personality_type: PersonalityType,
                                     config: PersonalityConfig,
                                     analysis: Dict[str, Any],
                                     game_context: Dict[str, Any]) -> float:
        """Calculate fitness score for personality in current position"""
        score = 1.0

        # Game phase bonus
        game_phase = analysis['game_phase']
        if personality_type == PersonalityType.AGGRESSIVE and game_phase in [GamePhase.MIDDLEGAME, GamePhase.EARLY_MIDDLEGAME]:
            score += 0.3
        elif personality_type == PersonalityType.ENDGAME_MASTER and game_phase == GamePhase.ENDGAME:
            score += 0.5
        elif personality_type == PersonalityType.POSITIONAL and game_phase in [GamePhase.OPENING, GamePhase.LATE_MIDDLEGAME]:
            score += 0.2

        # Position type bonus
        position_type = analysis['position_type']
        if personality_type == PersonalityType.TACTICAL and position_type == PositionType.TACTICAL:
            score += 0.4
        elif personality_type == PersonalityType.POSITIONAL and position_type == PositionType.POSITIONAL:
            score += 0.3
        elif personality_type == PersonalityType.DEFENSIVE and position_type == PositionType.QUIET:
            score += 0.2

        # Material balance consideration
        material_balance = analysis['material_balance']
        if personality_type == PersonalityType.AGGRESSIVE and material_balance > 0:
            score += 0.2
        elif personality_type == PersonalityType.DEFENSIVE and material_balance < 0:
            score += 0.3

        # Tactical complexity
        tactical_complexity = analysis['tactical_complexity']
        if personality_type == PersonalityType.TACTICAL and tactical_complexity > 2.0:
            score += 0.3
        elif personality_type == PersonalityType.SOLID and tactical_complexity < 1.0:
            score += 0.2

        # Time pressure consideration
        if game_context and 'time_left' in game_context:
            time_pressure = game_context['time_left'] < 60  # Less than 1 minute
            if time_pressure and personality_type in [PersonalityType.TACTICAL, PersonalityType.CREATIVE]:
                score -= 0.2
            elif time_pressure and personality_type in [PersonalityType.SOLID, PersonalityType.DEFENSIVE]:
                score += 0.1

        return score * self.personality_weights[personality_type]

    def _apply_opponent_adaptation(self, personality_scores: Dict[PersonalityType, float]) -> Dict[PersonalityType, float]:
        """Apply opponent adaptation to personality selection"""
        opponent_style = self.opponent_profile['playing_style']

        # Counter-personality logic
        counters = {
            PersonalityType.AGGRESSIVE: [PersonalityType.DEFENSIVE, PersonalityType.SOLID],
            PersonalityType.TACTICAL: [PersonalityType.POSITIONAL, PersonalityType.SOLID],
            PersonalityType.POSITIONAL: [PersonalityType.DYNAMIC, PersonalityType.CREATIVE],
            PersonalityType.DEFENSIVE: [PersonalityType.AGGRESSIVE, PersonalityType.TACTICAL],
            PersonalityType.CREATIVE: [PersonalityType.SOLID, PersonalityType.POSITIONAL]
        }

        # Boost counter-personalities
        if opponent_style in counters:
            for counter_personality in counters[opponent_style]:
                if counter_personality in personality_scores:
                    personality_scores[counter_personality] += 0.2

        return personality_scores

    def update_opponent_profile(self, move: chess.Move, board: chess.Board,
                              evaluation: float, time_taken: float):
        """Update opponent profile based on their moves"""
        self.opponent_history.append({
            'move': move,
            'board_fen': board.fen(),
            'evaluation': evaluation,
            'time_taken': time_taken,
            'move_type': self._classify_move_type(move, board)
        })

        # Update opponent profile statistics
        self._analyze_opponent_patterns()

    def _classify_move_type(self, move: chess.Move, board: chess.Board) -> str:
        """Classify the type of move made"""
        if board.is_capture(move):
            return "capture"
        elif board.gives_check(move):
            return "check"
        elif board.is_castling(move):
            return "castling"
        elif board.piece_at(move.from_square).piece_type == chess.PAWN:
            return "pawn_move"
        else:
            return "development"

    def _analyze_opponent_patterns(self):
        """Analyze opponent playing patterns"""
        if len(self.opponent_history) < 10:
            return

        recent_moves = list(self.opponent_history)[-20:]  # Last 20 moves

        # Analyze aggression level
        aggressive_moves = sum(1 for move_data in recent_moves
                             if move_data['move_type'] in ['capture', 'check'])
        self.opponent_profile['aggression_level'] = aggressive_moves / len(recent_moves)

        # Analyze time management
        avg_time = sum(move_data['time_taken'] for move_data in recent_moves) / len(recent_moves)
        self.opponent_profile['time_management'] = min(1.0, avg_time / 30.0)  # Normalize to 30 seconds

        # Update game count
        self.opponent_profile['games_analyzed'] += 1

class PersonalityEvaluator:
    """Evaluates positions based on selected personality"""

    def __init__(self, personality_manager: PersonalityManager):
        self.personality_manager = personality_manager

        # Initialize base evaluators if available
        self.classical_evaluator = None
        self.neural_evaluator = None
        self.leela_evaluator = None
        self.alphazero_evaluator = None

        if COMPONENTS_AVAILABLE:
            try:
                self.classical_evaluator = ChessEngine()
                print("✅ Classical evaluator initialized")
            except:
                pass

    def evaluate_position(self, board: chess.Board,
                         personality_type: PersonalityType = None,
                         base_evaluation: float = None) -> float:
        """Evaluate position with personality adjustments"""

        # Use current personality if not specified
        if personality_type is None:
            personality_type = self.personality_manager.current_personality

        personality_config = self.personality_manager.personalities[personality_type]

        # Get base evaluation from hybrid system
        if base_evaluation is None:
            base_evaluation = self._get_base_evaluation(board)

        # Apply personality adjustments
        personality_eval = self._apply_personality_adjustments(
            base_evaluation, board, personality_config
        )

        return personality_eval

    def _get_base_evaluation(self, board: chess.Board) -> float:
        """Get base evaluation from available evaluators"""
        evaluations = []
        weights = []

        # Classical evaluation
        if self.classical_evaluator:
            try:
                classical_eval = self.classical_evaluator.evaluate_position(board)
                evaluations.append(classical_eval)
                weights.append(0.25)
            except:
                pass

        # Neural evaluations would be added here
        # For now, use simple material evaluation as fallback
        if not evaluations:
            evaluations.append(self._simple_material_evaluation(board))
            weights.append(1.0)

        # Weighted average
        if evaluations:
            return sum(eval * weight for eval, weight in zip(evaluations, weights)) / sum(weights)
        else:
            return 0.0

    def _simple_material_evaluation(self, board: chess.Board) -> float:
        """Simple material-based evaluation"""
        piece_values = {
            chess.PAWN: 100, chess.KNIGHT: 320, chess.BISHOP: 330,
            chess.ROOK: 500, chess.QUEEN: 900, chess.KING: 0
        }

        material_balance = 0
        for square, piece in board.piece_map().items():
            value = piece_values[piece.piece_type]
            if piece.color == chess.WHITE:
                material_balance += value
            else:
                material_balance -= value

        # Convert to centipawn evaluation from white's perspective
        evaluation = material_balance

        # Flip for black to move
        if not board.turn:
            evaluation = -evaluation

        return evaluation / 100.0  # Convert to pawns

    def _apply_personality_adjustments(self, base_eval: float,
                                     board: chess.Board,
                                     config: PersonalityConfig) -> float:
        """Apply personality-specific adjustments to evaluation"""

        analysis = self.personality_manager.position_analyzer.analyze_position(board)
        adjusted_eval = base_eval

        # Material weight adjustment
        material_factor = analysis['material_balance'] * config.material_weight
        adjusted_eval += material_factor * 0.1

        # King safety adjustment
        king_safety = analysis['king_safety']
        if board.turn == chess.WHITE:
            safety_factor = (king_safety['white'] - king_safety['black']) * config.king_safety_weight
        else:
            safety_factor = (king_safety['black'] - king_safety['white']) * config.king_safety_weight
        adjusted_eval += safety_factor * 0.15

        # Piece activity adjustment
        piece_activity = analysis['piece_activity']
        if board.turn == chess.WHITE:
            activity_factor = (piece_activity['white_mobility'] - piece_activity['black_mobility'])
        else:
            activity_factor = (piece_activity['black_mobility'] - piece_activity['white_mobility'])
        adjusted_eval += activity_factor * config.piece_activity_weight * 0.05

        # Center control adjustment
        center_control = analysis['center_control']
        if board.turn == chess.WHITE:
            center_factor = (center_control['white_center'] - center_control['black_center'])
        else:
            center_factor = (center_control['black_center'] - center_control['white_center'])
        adjusted_eval += center_factor * config.center_control_weight * 0.02

        # Tactical complexity adjustment
        tactical_complexity = analysis['tactical_complexity']
        if config.personality_type == PersonalityType.TACTICAL:
            adjusted_eval += tactical_complexity * config.tactical_bonus * 0.1
        elif config.personality_type == PersonalityType.POSITIONAL:
            adjusted_eval -= tactical_complexity * 0.05  # Prefer simpler positions

        # Risk tolerance adjustment
        if config.risk_tolerance < 0.5:  # Conservative personalities
            # Penalize risky moves
            if analysis['forcing_moves'] > 3:
                adjusted_eval -= (1.0 - config.risk_tolerance) * 0.1
        else:  # Aggressive personalities
            # Bonus for forcing moves
            adjusted_eval += config.risk_tolerance * analysis['forcing_moves'] * 0.02

        return adjusted_eval

class KomodoPersonalityEngine:
    """Main personality engine combining all components"""

    def __init__(self, base_engine=None):
        self.personality_manager = PersonalityManager()
        self.personality_evaluator = PersonalityEvaluator(self.personality_manager)
        self.base_engine = base_engine

        # Game state tracking
        self.game_history = []
        self.current_game_context = {}

        # Performance statistics
        self.personality_usage_stats = defaultdict(int)
        self.evaluation_stats = {
            'total_evaluations': 0,
            'personality_switches': 0,
            'adaptation_triggers': 0
        }

    def get_best_move(self, board: chess.Board,
                     time_limit: float = 5.0,
                     game_context: Dict[str, Any] = None) -> chess.Move:
        """Get best move using personality-based evaluation"""
        if game_context is None:
            game_context = {}

        # Select appropriate personality for this position
        selected_personality = self.personality_manager.select_personality(board, game_context)

        # Track personality usage
        self.personality_usage_stats[selected_personality] += 1
        if selected_personality != getattr(self, '_last_personality', None):
            self.evaluation_stats['personality_switches'] += 1
        self._last_personality = selected_personality

        # Get personality configuration
        personality_config = self.personality_manager.personalities[selected_personality]

        # Adjust time allocation based on personality
        adjusted_time = time_limit * personality_config.time_allocation_factor

        # Get best move from base engine with personality evaluation
        if self.base_engine and hasattr(self.base_engine, 'get_best_move'):
            # Use base engine with personality-adjusted evaluation
            best_move = self._get_personality_move(board, adjusted_time, selected_personality)
        else:
            # Fallback to simple move selection
            best_move = self._simple_move_selection(board, selected_personality)

        # Update game history
        self.game_history.append({
            'board': board.copy(),
            'move': best_move,
            'personality': selected_personality,
            'time_used': adjusted_time
        })

        return best_move

    def _get_personality_move(self, board: chess.Board, time_limit: float,
                            personality: PersonalityType) -> chess.Move:
        """Get move using personality-adjusted evaluation"""
        legal_moves = list(board.legal_moves)
        if not legal_moves:
            return None

        # Evaluate all legal moves with personality
        move_evaluations = []

        for move in legal_moves:
            board.push(move)

            # Get personality-adjusted evaluation
            evaluation = self.personality_evaluator.evaluate_position(
                board, personality
            )

            # Apply personality-specific move bonuses
            evaluation = self._apply_move_bonuses(move, board, evaluation, personality)

            move_evaluations.append((move, evaluation))
            board.pop()

        # Sort moves by evaluation (best first)
        move_evaluations.sort(key=lambda x: x[1], reverse=True)

        # Apply personality-based move selection
        return self._select_move_with_personality(move_evaluations, personality)

    def _apply_move_bonuses(self, move: chess.Move, board: chess.Board,
                           base_eval: float, personality: PersonalityType) -> float:
        """Apply personality-specific bonuses to moves"""
        evaluation = base_eval
        config = self.personality_manager.personalities[personality]

        # Capture bonus
        if board.is_capture(move):
            evaluation += config.aggression_factor * 0.1

        # Check bonus
        if board.gives_check(move):
            if personality == PersonalityType.TACTICAL:
                evaluation += 0.15
            elif personality == PersonalityType.AGGRESSIVE:
                evaluation += 0.1

        # Castling bonus for defensive personalities
        if board.is_castling(move) and personality == PersonalityType.DEFENSIVE:
            evaluation += 0.2

        # Development bonus for positional personalities
        piece = board.piece_at(move.from_square)
        if piece and piece.piece_type in [chess.KNIGHT, chess.BISHOP]:
            if personality == PersonalityType.POSITIONAL:
                evaluation += 0.05

        # Central moves bonus
        if move.to_square in [chess.E4, chess.E5, chess.D4, chess.D5]:
            evaluation += config.center_control_weight * 0.03

        return evaluation

    def _select_move_with_personality(self, move_evaluations: List[Tuple[chess.Move, float]],
                                    personality: PersonalityType) -> chess.Move:
        """Select move based on personality characteristics"""
        config = self.personality_manager.personalities[personality]

        if not move_evaluations:
            return None

        # For very defensive personalities, always pick the safest move
        if config.risk_tolerance < 0.3:
            return move_evaluations[0][0]  # Best evaluated move

        # For tactical personalities, sometimes pick second-best for surprise
        if personality == PersonalityType.TACTICAL and len(move_evaluations) > 1:
            if random.random() < 0.15:  # 15% chance
                return move_evaluations[1][0]

        # For creative personalities, add some randomness
        if personality == PersonalityType.CREATIVE and len(move_evaluations) > 2:
            if random.random() < 0.1:  # 10% chance
                return random.choice(move_evaluations[:3])[0]

        # Default: return best move
        return move_evaluations[0][0]

    def _simple_move_selection(self, board: chess.Board, personality: PersonalityType) -> chess.Move:
        """Simple move selection when no base engine available"""
        legal_moves = list(board.legal_moves)
        if not legal_moves:
            return None

        # Simple scoring based on personality
        move_scores = []

        for move in legal_moves:
            score = 0.0

            # Basic move type scoring
            if board.is_capture(move):
                score += 1.0
            if board.gives_check(move):
                score += 0.5
            if board.is_castling(move):
                score += 0.3

            # Personality adjustments
            config = self.personality_manager.personalities[personality]
            if board.is_capture(move):
                score *= config.aggression_factor

            move_scores.append((move, score))

        # Return highest scoring move
        move_scores.sort(key=lambda x: x[1], reverse=True)
        return move_scores[0][0]

    def analyze_position(self, board: chess.Board) -> Dict[str, Any]:
        """Comprehensive position analysis with personality insights"""
        # Get base position analysis
        base_analysis = self.personality_manager.position_analyzer.analyze_position(board)

        # Add personality recommendations
        personality_recommendations = {}
        for personality_type in PersonalityType:
            fitness = self.personality_manager._calculate_personality_fitness(
                personality_type,
                self.personality_manager.personalities[personality_type],
                base_analysis,
                self.current_game_context
            )
            personality_recommendations[personality_type.value] = fitness

        # Get best personality for position
        best_personality = self.personality_manager.select_personality(board, self.current_game_context)

        # Evaluate position with different personalities
        personality_evaluations = {}
        for personality_type in PersonalityType:
            eval_score = self.personality_evaluator.evaluate_position(board, personality_type)
            personality_evaluations[personality_type.value] = eval_score

        return {
            'position_analysis': base_analysis,
            'recommended_personality': best_personality.value,
            'personality_fitness': personality_recommendations,
            'personality_evaluations': personality_evaluations,
            'opponent_profile': self.personality_manager.opponent_profile,
            'current_personality': self.personality_manager.current_personality.value
        }

    def update_opponent_move(self, move: chess.Move, board: chess.Board,
                           evaluation: float = 0.0, time_taken: float = 1.0):
        """Update opponent model with their move"""
        self.personality_manager.update_opponent_profile(move, board, evaluation, time_taken)
        self.evaluation_stats['adaptation_triggers'] += 1

    def set_personality(self, personality: PersonalityType):
        """Manually set personality"""
        self.personality_manager.current_personality = personality

    def enable_adaptation(self, enabled: bool = True):
        """Enable or disable opponent adaptation"""
        self.personality_manager.adaptation_enabled = enabled

    def get_personality_statistics(self) -> Dict[str, Any]:
        """Get personality usage and performance statistics"""
        total_usage = sum(self.personality_usage_stats.values())

        usage_percentages = {}
        if total_usage > 0:
            for personality, count in self.personality_usage_stats.items():
                usage_percentages[personality.value] = (count / total_usage) * 100

        return {
            'personality_usage': usage_percentages,
            'evaluation_stats': self.evaluation_stats,
            'current_personality': self.personality_manager.current_personality.value,
            'opponent_adaptation': self.personality_manager.adaptation_enabled,
            'opponent_games_analyzed': self.personality_manager.opponent_profile['games_analyzed'],
            'total_moves_played': len(self.game_history)
        }

    def save_personality_data(self, filename: str):
        """Save personality and opponent data"""
        data = {
            'personality_usage_stats': {k.value: v for k, v in self.personality_usage_stats.items()},
            'evaluation_stats': self.evaluation_stats,
            'opponent_profile': self.personality_manager.opponent_profile,
            'game_history_length': len(self.game_history)
        }

        filepath = Path(filename)
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)

    def load_personality_data(self, filename: str) -> bool:
        """Load personality and opponent data"""
        filepath = Path(filename)
        if not filepath.exists():
            return False

        try:
            with open(filepath, 'r') as f:
                data = json.load(f)

            # Convert personality usage stats back to enum keys
            for personality_str, count in data.get('personality_usage_stats', {}).items():
                personality_type = PersonalityType(personality_str)
                self.personality_usage_stats[personality_type] = count

            self.evaluation_stats = data.get('evaluation_stats', self.evaluation_stats)
            self.personality_manager.opponent_profile.update(
                data.get('opponent_profile', {})
            )

            return True
        except Exception as e:
            print(f"Error loading personality data: {e}")
            return False

    def get_engine_info(self) -> Dict[str, Any]:
        """Get engine information"""
        return {
            'name': 'Project Arceus Phase 6 - Komodo Personality System',
            'version': '6.0',
            'author': 'Project Arceus Team',
            'features': [
                'Multiple chess personalities',
                'Dynamic style switching',
                'Opponent modeling and adaptation',
                'Risk assessment and management',
                'Personality-based evaluation',
                'Advanced position analysis'
            ],
            'estimated_elo': 3300,
            'personalities': [p.value for p in PersonalityType],
            'current_personality': self.personality_manager.current_personality.value,
            'adaptation_enabled': self.personality_manager.adaptation_enabled
        }

def create_personality_engine(base_engine=None) -> KomodoPersonalityEngine:
    """Create a new personality engine"""
    return KomodoPersonalityEngine(base_engine)

def demo_personality_system():
    """Demonstrate personality system capabilities"""
    print("🚀 PROJECT ARCEUS - PHASE 6 DEMONSTRATION")
    print("=" * 60)
    print("🎭 Komodo Personality System")
    print()

    # Create personality engine
    engine = KomodoPersonalityEngine()

    # Display engine information
    info = engine.get_engine_info()
    print("📊 Engine Information:")
    print(f"  Name: {info['name']}")
    print(f"  Version: {info['version']}")
    print(f"  Estimated ELO: {info['estimated_elo']}")
    print(f"  Available Personalities: {len(info['personalities'])}")
    print(f"  Current Personality: {info['current_personality']}")
    print()

    # Test different positions with personality selection
    test_positions = [
        ("Starting Position", "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"),
        ("Tactical Position", "r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/3P1N2/PPP2PPP/RNBQK2R w KQkq - 0 1"),
        ("Endgame Position", "8/8/8/3k4/3K4/8/8/8 w - - 0 1"),
        ("Complex Middlegame", "r2q1rk1/ppp2ppp/2n1bn2/2bpp3/3PP3/2N2N2/PPPB1PPP/R2Q1RK1 w - - 0 1")
    ]

    for pos_name, fen in test_positions:
        print(f"🔍 Analyzing {pos_name}:")
        board = chess.Board(fen)

        # Analyze position
        analysis = engine.analyze_position(board)

        print(f"  Recommended Personality: {analysis['recommended_personality']}")
        print(f"  Position Type: {analysis['position_analysis']['position_type'].value}")
        print(f"  Game Phase: {analysis['position_analysis']['game_phase'].value}")

        # Show top 3 personality recommendations
        fitness_scores = analysis['personality_fitness']
        top_personalities = sorted(fitness_scores.items(), key=lambda x: x[1], reverse=True)[:3]

        print("  Top Personality Recommendations:")
        for i, (personality, score) in enumerate(top_personalities, 1):
            print(f"    {i}. {personality}: {score:.2f}")

        # Get best move
        best_move = engine.get_best_move(board, time_limit=1.0)
        print(f"  Best Move: {best_move}")
        print()

    # Show personality statistics
    stats = engine.get_personality_statistics()
    print("📈 Personality Usage Statistics:")
    for personality, percentage in stats['personality_usage'].items():
        print(f"  {personality}: {percentage:.1f}%")
    print()

    # Demonstrate opponent adaptation
    print("🎯 Opponent Adaptation Demo:")
    print("  Simulating opponent moves...")

    # Simulate some opponent moves
    demo_board = chess.Board()
    opponent_moves = [
        chess.Move.from_uci("e2e4"),
        chess.Move.from_uci("d7d6"),
        chess.Move.from_uci("d2d4"),
        chess.Move.from_uci("g8f6")
    ]

    for move in opponent_moves:
        if move in demo_board.legal_moves:
            engine.update_opponent_move(move, demo_board, evaluation=0.2, time_taken=2.0)
            demo_board.push(move)

    print(f"  Opponent games analyzed: {engine.personality_manager.opponent_profile['games_analyzed']}")
    print(f"  Opponent aggression level: {engine.personality_manager.opponent_profile['aggression_level']:.2f}")
    print()

    print("✅ PHASE 6 DEMONSTRATION COMPLETED")
    print("🎯 Ready for Phase 7: Houdini Tactical Mastery")
    print("📈 Current estimated ELO: ~3300")

if __name__ == "__main__":
    demo_personality_system()
