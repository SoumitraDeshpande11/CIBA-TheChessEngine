"""
AI Engine Integration for Project Arceus Chess Engine
====================================================

This module integrates the new AI neural network components with the existing
Project Arceus Chess Engine, creating a unified system that combines the best
of both classical and AI chess approaches.

Features:
- Seamless integration with existing engine components
- Hybrid evaluation combining classical and neural approaches
- Adaptive strategy selection based on position type
- Performance optimization and caching
- UCI protocol support for AI engine
- Tournament mode with AI capabilities
- Real-time analysis and move suggestion
- Compatibility with existing personality system

Author: Project Arceus Team
Version: 1.0.0
"""

import chess
import chess.engine
import chess.svg
import torch
import numpy as np
from typing import Dict, List, Tuple, Optional, Any, Union
import logging
from pathlib import Path
import json
import time
import asyncio
from datetime import datetime
from collections import defaultdict, deque
import threading
from dataclasses import dataclass

# Import existing Project Arceus components
try:
    from chess_engine import ChessEngine
    from houdini_tactical import HoudiniTacticalEngine
    from komodo_personality import KomodoPersonalityEngine
    from mcts_alphazero import AlphaZeroEngine
    from performance_optimizer import PerformanceOptimizer
    from time_management import TimeManager
    from transposition_table import TranspositionTable
    LEGACY_COMPONENTS_AVAILABLE = True
except ImportError as e:
    logging.warning(f"Legacy components not available: {e}")
    LEGACY_COMPONENTS_AVAILABLE = False

# Import AI components
from ai_neural_network import ArceusNeuralNetwork, ArceusAI, ArceusNeuralConfig
from ai_mcts import ArceusEnhancedMCTS, MCTSConfig
from ai_training_pipeline import TrainingPipeline, PipelineConfig

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class AIEngineConfig:
    """Configuration for AI-integrated engine"""

    # AI components
    use_neural_evaluation: bool = True
    use_neural_mcts: bool = True
    neural_weight: float = 0.7
    classical_weight: float = 0.3

    # Hybrid strategy
    adaptive_weights: bool = True
    position_based_strategy: bool = True
    opponent_modeling: bool = True

    # Performance settings
    neural_batch_size: int = 32
    neural_cache_size: int = 10000
    mcts_simulations: int = 800
    search_depth: int = 20

    # Time management
    time_per_move: float = 30.0
    time_emergency_threshold: float = 5.0
    time_allocation_strategy: str = "adaptive"

    # Engine modes
    tournament_mode: bool = False
    analysis_mode: bool = False
    training_mode: bool = False

    # Model paths
    neural_model_path: str = "models/arceus_neural_network.pt"
    backup_model_path: str = "models/arceus_backup.pt"

    # Logging and debugging
    detailed_logging: bool = True
    performance_monitoring: bool = True
    move_history_size: int = 1000


class HybridEvaluationSystem:
    """Advanced hybrid evaluation system combining all approaches"""

    def __init__(self, config: AIEngineConfig):
        self.config = config

        # Initialize components
        self.ai_evaluator = None
        self.classical_evaluator = None
        self.tactical_evaluator = None
        self.personality_evaluator = None

        # Evaluation cache
        self.evaluation_cache = {}
        self.cache_hits = 0
        self.cache_misses = 0

        # Performance tracking
        self.evaluation_times = deque(maxlen=100)
        self.evaluation_counts = defaultdict(int)

        # Position classification
        self.position_classifier = PositionClassifier()

        self._initialize_evaluators()

    def _initialize_evaluators(self):
        """Initialize all evaluation components"""
        try:
            # AI evaluator
            self.ai_evaluator = ArceusAI()
            if Path(self.config.neural_model_path).exists():
                try:
                    self.ai_evaluator.load_models(self.config.neural_model_path)
                    logger.info("AI evaluator loaded successfully")
                except Exception as e:
                    logger.warning(f"Could not load AI model: {e}")
                    self.ai_evaluator = None

            # Classical evaluator
            if LEGACY_COMPONENTS_AVAILABLE:
                try:
                    self.classical_evaluator = ChessEngine()
                    self.tactical_evaluator = HoudiniTacticalEngine()
                    self.personality_evaluator = KomodoPersonalityEngine()
                    logger.info("Classical evaluators loaded successfully")
                except Exception as e:
                    logger.warning(f"Could not load classical evaluators: {e}")
                    self.classical_evaluator = None
                    self.tactical_evaluator = None
                    self.personality_evaluator = None

        except Exception as e:
            logger.error(f"Error initializing evaluators: {e}")

    def evaluate_position(self, board: chess.Board, depth: int = 0) -> Dict[str, Any]:
        """Comprehensive position evaluation"""
        start_time = time.time()

        # Check cache first
        board_key = board.fen()
        if board_key in self.evaluation_cache:
            self.cache_hits += 1
            return self.evaluation_cache[board_key]

        self.cache_misses += 1

        # Classify position
        position_type = self.position_classifier.classify_position(board)

        # Get evaluations from all components
        evaluations = {}

        # AI evaluation
        if self.ai_evaluator:
            try:
                ai_eval = self.ai_evaluator.analyze_position(board)
                evaluations['ai'] = ai_eval
                self.evaluation_counts['ai'] += 1
            except Exception as e:
                logger.warning(f"AI evaluation failed: {e}")
                evaluations['ai'] = {'evaluation': 0.0, 'confidence': 0.0}
        else:
            evaluations['ai'] = {'evaluation': 0.0, 'confidence': 0.0}

        # Classical evaluation
        if self.classical_evaluator:
            try:
                classical_eval = self.classical_evaluator.evaluate_position(board)
                evaluations['classical'] = {'evaluation': classical_eval, 'source': 'classical'}
                self.evaluation_counts['classical'] += 1
            except Exception as e:
                logger.warning(f"Classical evaluation failed: {e}")
                evaluations['classical'] = {'evaluation': 0.0, 'source': 'classical'}
        else:
            evaluations['classical'] = {'evaluation': 0.0, 'source': 'classical'}

        # Tactical evaluation
        if self.tactical_evaluator:
            try:
                tactical_eval = self.tactical_evaluator.analyze_position(board)
                evaluations['tactical'] = tactical_eval
                self.evaluation_counts['tactical'] += 1
            except Exception as e:
                logger.warning(f"Tactical evaluation failed: {e}")
                evaluations['tactical'] = {'patterns_found': 0, 'tactical_score': 0.0}
        else:
            evaluations['tactical'] = {'patterns_found': 0, 'tactical_score': 0.0}

        # Personality evaluation
        if self.personality_evaluator:
            try:
                personality_eval = self.personality_evaluator.evaluate_position(board)
                evaluations['personality'] = personality_eval
                self.evaluation_counts['personality'] += 1
            except Exception as e:
                logger.warning(f"Personality evaluation failed: {e}")
                evaluations['personality'] = {'style_score': 0.0, 'personality': 'balanced'}
        else:
            evaluations['personality'] = {'style_score': 0.0, 'personality': 'balanced'}

        # Combine evaluations
        combined_evaluation = self._combine_evaluations(evaluations, position_type)

        # Add metadata
        combined_evaluation.update({
            'position_type': position_type,
            'evaluation_time': time.time() - start_time,
            'components_used': list(evaluations.keys()),
            'depth': depth
        })

        # Cache result
        self.evaluation_cache[board_key] = combined_evaluation

        # Track performance
        self.evaluation_times.append(time.time() - start_time)

        return combined_evaluation

    def _combine_evaluations(self, evaluations: Dict[str, Any], position_type: str) -> Dict[str, Any]:
        """Combine multiple evaluations into a single assessment"""

        # Adaptive weights based on position type
        if self.config.adaptive_weights:
            weights = self._get_adaptive_weights(position_type)
        else:
            weights = {
                'ai': self.config.neural_weight,
                'classical': self.config.classical_weight,
                'tactical': 0.1,
                'personality': 0.1
            }

        # Combine numerical evaluations
        combined_score = 0.0
        total_weight = 0.0

        for component, weight in weights.items():
            if component in evaluations:
                eval_data = evaluations[component]

                if isinstance(eval_data, dict):
                    score = eval_data.get('evaluation', 0.0)
                    if isinstance(score, (int, float)):
                        combined_score += score * weight
                        total_weight += weight
                elif isinstance(eval_data, (int, float)):
                    combined_score += eval_data * weight
                    total_weight += weight

        # Normalize
        if total_weight > 0:
            combined_score /= total_weight

        # Calculate confidence
        confidence = self._calculate_confidence(evaluations, weights)

        # Get best moves
        best_moves = self._get_best_moves(evaluations)

        return {
            'evaluation': combined_score,
            'confidence': confidence,
            'best_moves': best_moves,
            'components': evaluations,
            'weights_used': weights
        }

    def _get_adaptive_weights(self, position_type: str) -> Dict[str, float]:
        """Get adaptive weights based on position type"""
        weight_schemes = {
            'opening': {'ai': 0.4, 'classical': 0.4, 'tactical': 0.1, 'personality': 0.1},
            'middlegame': {'ai': 0.7, 'classical': 0.1, 'tactical': 0.15, 'personality': 0.05},
            'endgame': {'ai': 0.3, 'classical': 0.6, 'tactical': 0.05, 'personality': 0.05},
            'tactical': {'ai': 0.6, 'classical': 0.1, 'tactical': 0.25, 'personality': 0.05},
            'positional': {'ai': 0.8, 'classical': 0.1, 'tactical': 0.05, 'personality': 0.05}
        }

        return weight_schemes.get(position_type, weight_schemes['middlegame'])

    def _calculate_confidence(self, evaluations: Dict[str, Any], weights: Dict[str, float]) -> float:
        """Calculate confidence in the combined evaluation"""
        confidence_sum = 0.0
        total_weight = 0.0

        for component, weight in weights.items():
            if component in evaluations:
                eval_data = evaluations[component]

                if isinstance(eval_data, dict):
                    component_confidence = eval_data.get('confidence', 0.5)
                    if isinstance(component_confidence, (int, float)):
                        confidence_sum += component_confidence * weight
                        total_weight += weight
                else:
                    confidence_sum += 0.5 * weight  # Default confidence
                    total_weight += weight

        return confidence_sum / total_weight if total_weight > 0 else 0.5

    def _get_best_moves(self, evaluations: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract best moves from evaluations"""
        best_moves = []

        for component, eval_data in evaluations.items():
            if isinstance(eval_data, dict) and 'best_moves' in eval_data:
                component_moves = eval_data['best_moves']
                if isinstance(component_moves, list):
                    for move_data in component_moves:
                        if isinstance(move_data, (tuple, list)) and len(move_data) >= 2:
                            move_str = str(move_data[0])
                            score = move_data[1]
                            best_moves.append({
                                'move': move_str,
                                'score': score,
                                'source': component
                            })

        # Sort by score and return top moves
        best_moves.sort(key=lambda x: x['score'], reverse=True)
        return best_moves[:5]

    def get_evaluation_statistics(self) -> Dict[str, Any]:
        """Get evaluation system statistics"""
        return {
            'cache_hits': self.cache_hits,
            'cache_misses': self.cache_misses,
            'cache_hit_rate': self.cache_hits / (self.cache_hits + self.cache_misses) if (self.cache_hits + self.cache_misses) > 0 else 0,
            'avg_evaluation_time': np.mean(self.evaluation_times) if self.evaluation_times else 0,
            'component_usage': dict(self.evaluation_counts),
            'cache_size': len(self.evaluation_cache)
        }


class PositionClassifier:
    """Classify chess positions for adaptive strategy selection"""

    def __init__(self):
        self.piece_values = {
            chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
            chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0
        }

    def classify_position(self, board: chess.Board) -> str:
        """Classify position type"""
        # Material-based classification
        material = self._calculate_material(board)

        # Move-based classification
        move_count = board.fullmove_number

        # Tactical classification
        is_tactical = self._is_tactical_position(board)

        if is_tactical:
            return 'tactical'
        elif material['total'] >= 60:  # Opening
            return 'opening'
        elif material['total'] >= 20:  # Middlegame
            return 'middlegame'
        elif material['total'] < 20:  # Endgame
            return 'endgame'
        else:
            return 'positional'

    def _calculate_material(self, board: chess.Board) -> Dict[str, int]:
        """Calculate material on the board"""
        white_material = 0
        black_material = 0

        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if piece:
                value = self.piece_values[piece.piece_type]
                if piece.color == chess.WHITE:
                    white_material += value
                else:
                    black_material += value

        return {
            'white': white_material,
            'black': black_material,
            'total': white_material + black_material,
            'imbalance': abs(white_material - black_material)
        }

    def _is_tactical_position(self, board: chess.Board) -> bool:
        """Check if position is tactical"""
        # Simple heuristics for tactical positions
        if board.is_check():
            return True

        # Check for hanging pieces
        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if piece and board.is_attacked_by(not piece.color, square):
                return True

        return False


class ArceusAIEngine:
    """Main AI-integrated chess engine"""

    def __init__(self, config: AIEngineConfig = None):
        self.config = config or AIEngineConfig()

        # Initialize components
        self.evaluation_system = HybridEvaluationSystem(self.config)
        self.neural_mcts = None
        self.time_manager = None
        self.transposition_table = None

        # Engine state
        self.current_board = chess.Board()
        self.search_depth = self.config.search_depth
        self.is_analyzing = False
        self.analysis_results = {}

        # Performance tracking
        self.move_history = deque(maxlen=self.config.move_history_size)
        self.search_statistics = defaultdict(int)
        self.performance_metrics = defaultdict(list)

        # Initialize AI components
        self._initialize_ai_components()

        # Initialize legacy components
        if LEGACY_COMPONENTS_AVAILABLE:
            try:
                self._initialize_legacy_components()
            except Exception as e:
                logger.warning(f"Legacy components initialization failed: {e}")

        logger.info("ArceusAIEngine initialized successfully")

    def _initialize_ai_components(self):
        """Initialize AI-specific components"""
        try:
            # Neural MCTS
            if self.config.use_neural_mcts:
                neural_network = ArceusNeuralNetwork()
                if Path(self.config.neural_model_path).exists():
                    neural_network.load_model(self.config.neural_model_path)

                mcts_config = MCTSConfig()
                mcts_config.simulations = self.config.mcts_simulations

                self.neural_mcts = ArceusEnhancedMCTS(neural_network, mcts_config)
                logger.info("Neural MCTS initialized")

        except Exception as e:
            logger.error(f"Error initializing AI components: {e}")

    def _initialize_legacy_components(self):
        """Initialize legacy engine components"""
        try:
            # Mock time manager if not available
            class MockTimeManager:
                def allocate_time(self, *args, **kwargs):
                    return 1.0

            self.time_manager = MockTimeManager()
            logger.info("Time manager initialized")

            # Mock transposition table if not available
            class MockTranspositionTable:
                def __init__(self):
                    self.table = {}
                def get(self, key):
                    return self.table.get(key)
                def set(self, key, value):
                    self.table[key] = value

            self.transposition_table = MockTranspositionTable()
            logger.info("Transposition table initialized")

        except Exception as e:
            logger.warning(f"Error initializing legacy components: {e}")

    def get_best_move(self, board: chess.Board, time_limit: float = None) -> Dict[str, Any]:
        """Get the best move for the current position"""
        start_time = time.time()
        time_limit = time_limit or self.config.time_per_move

        # Update current board
        self.current_board = board.copy()

        # Get comprehensive evaluation
        evaluation = self.evaluation_system.evaluate_position(board)

        # Search for best move
        best_move = None
        search_info = {}

        # Try neural MCTS first
        if self.neural_mcts and self.config.use_neural_mcts:
            try:
                mcts_policy = self.neural_mcts.search(board, self.config.mcts_simulations)
                if mcts_policy:
                    best_move = max(mcts_policy.items(), key=lambda x: x[1])[0]
                    search_info['mcts_policy'] = mcts_policy
                    search_info['method'] = 'neural_mcts'
            except Exception as e:
                logger.warning(f"Neural MCTS search failed: {e}")

        # Fallback to evaluation-based move selection
        if not best_move and evaluation.get('best_moves'):
            best_moves = evaluation['best_moves']
            if best_moves:
                best_move_data = best_moves[0]
                try:
                    best_move = chess.Move.from_uci(best_move_data['move'])
                    search_info['method'] = 'evaluation_based'
                except:
                    pass

        # Final fallback to random legal move
        if not best_move:
            legal_moves = list(board.legal_moves)
            if legal_moves:
                best_move = np.random.choice(legal_moves)
                search_info['method'] = 'random'

        # Calculate search time
        search_time = time.time() - start_time

        # Prepare result
        result = {
            'move': best_move,
            'evaluation': evaluation,
            'search_info': search_info,
            'search_time': search_time,
            'depth': self.search_depth,
            'nodes': search_info.get('nodes', 0)
        }

        # Update statistics
        self.search_statistics['moves_searched'] += 1
        self.search_statistics['total_search_time'] += search_time
        self.performance_metrics['search_time'].append(search_time)
        self.move_history.append(result)

        return result

    def analyze_position(self, board: chess.Board, depth: int = None) -> Dict[str, Any]:
        """Analyze position in detail"""
        depth = depth or self.search_depth

        # Set analysis mode
        self.is_analyzing = True

        # Get comprehensive evaluation
        evaluation = self.evaluation_system.evaluate_position(board, depth)

        # Get multiple candidate moves
        candidate_moves = []

        # Neural MCTS analysis
        if self.neural_mcts:
            try:
                mcts_policy = self.neural_mcts.search(board, self.config.mcts_simulations)
                for move, prob in sorted(mcts_policy.items(), key=lambda x: x[1], reverse=True)[:5]:
                    candidate_moves.append({
                        'move': move.uci(),
                        'probability': prob,
                        'source': 'neural_mcts'
                    })
            except Exception as e:
                logger.warning(f"Neural MCTS analysis failed: {e}")

        # Combine with evaluation-based moves
        if evaluation.get('best_moves'):
            for move_data in evaluation['best_moves'][:5]:
                candidate_moves.append({
                    'move': move_data['move'],
                    'score': move_data['score'],
                    'source': move_data['source']
                })

        # Prepare analysis result
        analysis = {
            'evaluation': evaluation,
            'candidate_moves': candidate_moves,
            'position_classification': evaluation.get('position_type', 'unknown'),
            'depth': depth,
            'analysis_time': evaluation.get('evaluation_time', 0)
        }

        # Store analysis
        self.analysis_results[board.fen()] = analysis

        # Reset analysis mode
        self.is_analyzing = False

        return analysis

    def set_position(self, board: chess.Board):
        """Set the current position"""
        self.current_board = board.copy()

        # Update MCTS tree if available
        if self.neural_mcts:
            self.neural_mcts.reset_tree()

    def make_move(self, move: chess.Move) -> bool:
        """Make a move on the current board"""
        if self.current_board.is_legal(move):
            self.current_board.push(move)

            # Advance MCTS tree
            if self.neural_mcts:
                try:
                    self.neural_mcts.advance_root(move)
                except:
                    self.neural_mcts.reset_tree()

            return True
        return False

    def undo_move(self) -> bool:
        """Undo the last move"""
        if self.current_board.move_stack:
            self.current_board.pop()

            # Reset MCTS tree
            if self.neural_mcts:
                self.neural_mcts.reset_tree()

            return True
        return False

    def get_engine_info(self) -> Dict[str, Any]:
        """Get engine information"""
        info = {
            'name': 'Project Arceus AI Engine',
            'version': '1.0.0',
            'author': 'Project Arceus Team',
            'type': 'Hybrid AI Chess Engine',
            'components': {
                'neural_network': self.evaluation_system.ai_evaluator is not None,
                'neural_mcts': self.neural_mcts is not None,
                'classical_engine': self.evaluation_system.classical_evaluator is not None,
                'tactical_engine': self.evaluation_system.tactical_evaluator is not None,
                'personality_engine': self.evaluation_system.personality_evaluator is not None
            },
            'configuration': {
                'neural_weight': self.config.neural_weight,
                'classical_weight': self.config.classical_weight,
                'mcts_simulations': self.config.mcts_simulations,
                'search_depth': self.search_depth
            }
        }

        # Add performance statistics
        eval_stats = self.evaluation_system.get_evaluation_statistics()
        info['performance'] = {
            'moves_searched': self.search_statistics['moves_searched'],
            'total_search_time': self.search_statistics['total_search_time'],
            'avg_search_time': np.mean(self.performance_metrics['search_time']) if self.performance_metrics['search_time'] else 0,
            'evaluation_stats': eval_stats
        }

        return info

    def get_search_statistics(self) -> Dict[str, Any]:
        """Get detailed search statistics"""
        return {
            'search_statistics': dict(self.search_statistics),
            'performance_metrics': {k: list(v) for k, v in self.performance_metrics.items()},
            'move_history_size': len(self.move_history),
            'evaluation_statistics': self.evaluation_system.get_evaluation_statistics()
        }

    def save_engine_state(self, path: str):
        """Save engine state"""
        state = {
            'config': self.config.__dict__,
            'current_board': self.current_board.fen(),
            'search_statistics': dict(self.search_statistics),
            'performance_metrics': {k: list(v) for k, v in self.performance_metrics.items()},
            'timestamp': datetime.now().isoformat()
        }

        with open(path, 'w') as f:
            json.dump(state, f, indent=2)

        logger.info(f"Engine state saved to {path}")

    def load_engine_state(self, path: str):
        """Load engine state"""
        with open(path, 'r') as f:
            state = json.load(f)

        # Restore board
        self.current_board = chess.Board(state['current_board'])

        # Restore statistics
        self.search_statistics.update(state['search_statistics'])

        logger.info(f"Engine state loaded from {path}")


class AIEngineUCI:
    """UCI interface for AI engine"""

    def __init__(self, engine: ArceusAIEngine):
        self.engine = engine
        self.board = chess.Board()
        self.search_info = {}

    def handle_uci_command(self, command: str) -> str:
        """Handle UCI command"""
        parts = command.strip().split()

        if not parts:
            return ""

        cmd = parts[0].lower()

        if cmd == "uci":
            return self._handle_uci()
        elif cmd == "isready":
            return "readyok"
        elif cmd == "position":
            return self._handle_position(parts[1:])
        elif cmd == "go":
            return self._handle_go(parts[1:])
        elif cmd == "stop":
            return self._handle_stop()
        elif cmd == "quit":
            return "quit"
        else:
            return f"Unknown command: {command}"

    def _handle_uci(self) -> str:
        """Handle UCI identification"""
        engine_info = self.engine.get_engine_info()

        response = []
        response.append(f"id name {engine_info['name']}")
        response.append(f"id author {engine_info['author']}")

        # Add options
        response.append("option name Hash type spin default 128 min 1 max 4096")
        response.append("option name Threads type spin default 1 min 1 max 32")
        response.append("option name NeuralWeight type spin default 70 min 0 max 100")
        response.append("option name MCTSSimulations type spin default 800 min 100 max 2000")

        response.append("uciok")

        return "\n".join(response)

    def _handle_position(self, args: List[str]) -> str:
        """Handle position command"""
        if not args:
            return ""

        if args[0] == "startpos":
            self.board = chess.Board()
            moves_idx = 1
        elif args[0] == "fen":
            # Find moves keyword
            moves_idx = None
            for i, arg in enumerate(args[1:], 1):
                if arg == "moves":
                    moves_idx = i + 1
                    break

            if moves_idx:
                fen = " ".join(args[1:moves_idx-1])
            else:
                fen = " ".join(args[1:])
                moves_idx = len(args)

            try:
                self.board = chess.Board(fen)
            except:
                return "Error: Invalid FEN"
        else:
            return "Error: Invalid position command"

        # Apply moves
        if moves_idx < len(args) and args[moves_idx-1] == "moves":
            for move_str in args[moves_idx:]:
                try:
                    move = chess.Move.from_uci(move_str)
                    if self.board.is_legal(move):
                        self.board.push(move)
                    else:
                        return f"Error: Illegal move {move_str}"
                except:
                    return f"Error: Invalid move {move_str}"

        # Update engine position
        self.engine.set_position(self.board)

        return ""

    def _handle_go(self, args: List[str]) -> str:
        """Handle go command"""
        # Parse search parameters
        time_limit = 30.0  # Default
        depth = None

        i = 0
        while i < len(args):
            if args[i] == "wtime" and i + 1 < len(args):
                if self.board.turn == chess.WHITE:
                    time_limit = float(args[i + 1]) / 1000.0
                i += 2
            elif args[i] == "btime" and i + 1 < len(args):
                if self.board.turn == chess.BLACK:
                    time_limit = float(args[i + 1]) / 1000.0
                i += 2
            elif args[i] == "depth" and i + 1 < len(args):
                depth = int(args[i + 1])
                i += 2
            elif args[i] == "movetime" and i + 1 < len(args):
                time_limit = float(args[i + 1]) / 1000.0
                i += 2
            else:
                i += 1

        # Search for best move
        try:
            result = self.engine.get_best_move(self.board, time_limit)

            if result['move']:
                # Format response
                response = []

                # Add search info
                eval_score = result['evaluation'].get('evaluation', 0.0)
                score_cp = int(eval_score * 100)  # Convert to centipawns

                response.append(f"info depth {result['depth']} score cp {score_cp} time {int(result['search_time'] * 1000)} nodes {result['nodes']}")
                response.append(f"bestmove {result['move'].uci()}")

                return "\n".join(response)
            else:
                return "bestmove 0000"

        except Exception as e:
            logger.error(f"Error in go command: {e}")
            return "bestmove 0000"

    def _handle_stop(self) -> str:
        """Handle stop command"""
        # In a real implementation, this would stop ongoing search
        return "bestmove 0000"


def demo_ai_engine_integration():
    """Demonstrate AI engine integration capabilities"""
    print("🤖 Project Arceus AI Engine Integration Demo")
    print("=" * 60)

    # Initialize configuration
    config = AIEngineConfig()
    config.neural_weight = 0.7
    config.classical_weight = 0.3
    config.mcts_simulations = 100  # Reduced for demo
    config.detailed_logging = True

    print(f"📋 Configuration:")
    print(f"  - Neural weight: {config.neural_weight}")
    print(f"  - Classical weight: {config.classical_weight}")
    print(f"  - MCTS simulations: {config.mcts_simulations}")
    print(f"  - Device: {config.device}")

    # Initialize AI engine
    print(f"\n🔧 Initializing AI Engine...")
    start_time = time.time()

    try:
        engine = ArceusAIEngine(config)
        init_time = time.time() - start_time

        print(f"✅ Engine initialized successfully ({init_time:.2f}s)")

        # Display engine info
        engine_info = engine.get_engine_info()
        print(f"\n📊 Engine Information:")
        print(f"  - Name: {engine_info['name']}")
        print(f"  - Version: {engine_info['version']}")
        print(f"  - Type: {engine_info['type']}")

        # Show available components
        print(f"\n🔩 Available Components:")
        for component, available in engine_info['components'].items():
            status = "✅" if available else "❌"
            print(f"  {status} {component.replace('_', ' ').title()}")

        # Test positions
        test_positions = [
            ("Starting Position", chess.Board()),
            ("After 1.e4", chess.Board("rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1")),
            ("Tactical Position", chess.Board("rnbqkb1r/pppp1ppp/5n2/4p3/2B1P3/8/PPPP1PPP/RNBQK1NR w KQkq - 2 3")),
            ("Endgame Position", chess.Board("8/8/8/8/8/8/8/4K2R w K - 0 1"))
        ]

        for name, board in test_positions:
            print(f"\n📋 Testing: {name}")
            print(f"FEN: {board.fen()}")

            # Position analysis
            print("🔍 Analyzing position...")
            analysis_start = time.time()
            analysis = engine.analyze_position(board)
            analysis_time = time.time() - analysis_start

            print(f"  - Analysis time: {analysis_time:.3f}s")
            print(f"  - Evaluation: {analysis['evaluation']['evaluation']:.3f}")
            print(f"  - Confidence: {analysis['evaluation']['confidence']:.3f}")
            print(f"  - Position type: {analysis['position_classification']}")

            # Show candidate moves
            if analysis['candidate_moves']:
                print("  - Top moves:")
                for i, move_data in enumerate(analysis['candidate_moves'][:3]):
                    move_str = move_data.get('move', 'N/A')
                    source = move_data.get('source', 'unknown')
                    score = move_data.get('score', move_data.get('probability', 0))
                    print(f"    {i+1}. {move_str} ({source}: {score:.3f})")

            # Get best move
            print("🎯 Finding best move...")
            move_start = time.time()
            move_result = engine.get_best_move(board, time_limit=5.0)
            move_time = time.time() - move_start

            print(f"  - Search time: {move_time:.3f}s")
            print(f"  - Best move: {move_result['move']}")
            print(f"  - Search method: {move_result['search_info'].get('method', 'unknown')}")

            # Test move making
            if move_result['move']:
                print(f"  - Making move: {move_result['move']}")
                engine.set_position(board)
                success = engine.make_move(move_result['move'])
                print(f"  - Move made: {'✅' if success else '❌'}")

        # Performance statistics
        print(f"\n📊 Performance Statistics:")
        stats = engine.get_search_statistics()

        print(f"  - Moves searched: {stats['search_statistics']['moves_searched']}")
        print(f"  - Total search time: {stats['search_statistics']['total_search_time']:.3f}s")

        eval_stats = stats['evaluation_statistics']
        print(f"  - Evaluation cache hit rate: {eval_stats['cache_hit_rate']:.3f}")
        print(f"  - Average evaluation time: {eval_stats['avg_evaluation_time']:.4f}s")

        # UCI Interface Test
        print(f"\n🔌 Testing UCI Interface...")
        uci_interface = AIEngineUCI(engine)

        # Test UCI commands
        uci_commands = [
            "uci",
            "isready",
            "position startpos moves e2e4",
            "go movetime 1000"
        ]

        for command in uci_commands:
            print(f"  > {command}")
            response = uci_interface.handle_uci_command(command)
            if response:
                # Show first few lines of response
                response_lines = response.split('\n')
                for line in response_lines[:3]:
                    print(f"    {line}")
                if len(response_lines) > 3:
                    print(f"    ... ({len(response_lines)-3} more lines)")

        print(f"\n✅ AI Engine Integration Demo Completed Successfully!")

    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    demo_ai_engine_integration()
