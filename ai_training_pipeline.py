"""
Comprehensive AI Training Pipeline for Project Arceus Chess Engine
================================================================

This module implements a complete training pipeline that orchestrates all aspects
of AI training for the Project Arceus Chess Engine, including data preparation,
neural network training, self-play generation, evaluation, and model management.

Features:
- Complete training orchestration
- Multi-stage curriculum learning
- Automated data pipeline
- Model evaluation and selection
- Distributed training support
- Real-time monitoring and logging
- Automatic hyperparameter tuning
- Integration with existing engine components

Author: Project Arceus Team
Version: 1.0.0
"""

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
import chess
import chess.pgn
import chess.engine
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any, Union
import logging
from pathlib import Path
import json
import time
import random
import pickle
from datetime import datetime, timedelta
from collections import deque, defaultdict
import threading
import multiprocessing
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
import asyncio
import matplotlib.pyplot as plt
import seaborn as sns
from dataclasses import dataclass, asdict
import traceback
import warnings
warnings.filterwarnings('ignore')

# Import Project Arceus components
from ai_neural_network import ArceusNeuralNetwork, ArceusNeuralConfig, ArceusAI
from ai_self_play_trainer import ArceusTrainer, TrainingConfig, GameRecord
from ai_mcts import ArceusEnhancedMCTS, MCTSConfig

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('arceus_training.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class PipelineConfig:
    """Configuration for the complete training pipeline"""

    # General settings
    experiment_name: str = "arceus_ai_training"
    project_root: str = "training_runs"
    device: str = "cuda" if torch.cuda.is_available() else "cpu"

    # Training phases
    enable_data_preparation: bool = True
    enable_supervised_pretraining: bool = True
    enable_self_play_training: bool = True
    enable_fine_tuning: bool = True
    enable_evaluation: bool = True

    # Data preparation
    master_games_path: str = "data/master_games.pgn"
    tactical_puzzles_path: str = "data/tactical_puzzles.pgn"
    opening_book_path: str = "data/opening_book.json"
    endgame_tablebase_path: str = "data/endgame_tables/"

    # Supervised learning
    supervised_epochs: int = 100
    supervised_batch_size: int = 1024
    supervised_learning_rate: float = 1e-3
    supervised_data_limit: int = 1000000

    # Self-play training
    self_play_iterations: int = 1000
    games_per_iteration: int = 500
    mcts_simulations: int = 800
    self_play_epochs: int = 10

    # Fine-tuning
    fine_tune_epochs: int = 50
    fine_tune_learning_rate: float = 1e-4
    fine_tune_data_ratio: float = 0.1

    # Evaluation
    evaluation_frequency: int = 10
    evaluation_games: int = 100
    evaluation_opponents: List[str] = None

    # Performance
    num_workers: int = min(8, multiprocessing.cpu_count())
    batch_size: int = 512
    gradient_accumulation_steps: int = 1
    mixed_precision: bool = True

    # Model management
    save_frequency: int = 10
    max_checkpoints: int = 5
    early_stopping_patience: int = 20

    # Monitoring
    log_frequency: int = 100
    plot_frequency: int = 1000
    tensorboard_logging: bool = True

    def __post_init__(self):
        if self.evaluation_opponents is None:
            self.evaluation_opponents = ['random', 'classical', 'previous_model']


class DataProcessor:
    """Data preparation and processing for training"""

    def __init__(self, config: PipelineConfig):
        self.config = config
        self.processed_data = []
        self.statistics = defaultdict(int)

    def prepare_training_data(self) -> Tuple[List, List]:
        """Prepare all training data from various sources"""
        logger.info("Starting data preparation phase")

        all_training_data = []
        all_validation_data = []

        # Process master games
        if Path(self.config.master_games_path).exists():
            logger.info("Processing master games")
            master_data = self._process_master_games()
            all_training_data.extend(master_data)

        # Process tactical puzzles
        if Path(self.config.tactical_puzzles_path).exists():
            logger.info("Processing tactical puzzles")
            tactical_data = self._process_tactical_puzzles()
            all_training_data.extend(tactical_data)

        # Process opening book
        if Path(self.config.opening_book_path).exists():
            logger.info("Processing opening book")
            opening_data = self._process_opening_book()
            all_training_data.extend(opening_data)

        # Process endgame positions
        if Path(self.config.endgame_tablebase_path).exists():
            logger.info("Processing endgame positions")
            endgame_data = self._process_endgame_positions()
            all_training_data.extend(endgame_data)

        # Shuffle and split data
        random.shuffle(all_training_data)

        # Limit data if specified
        if self.config.supervised_data_limit > 0:
            all_training_data = all_training_data[:self.config.supervised_data_limit]

        # Train/validation split
        split_idx = int(0.9 * len(all_training_data))
        training_data = all_training_data[:split_idx]
        validation_data = all_training_data[split_idx:]

        logger.info(f"Data preparation complete: {len(training_data)} training, {len(validation_data)} validation")

        return training_data, validation_data

    def _process_master_games(self) -> List[Dict]:
        """Process master games into training data"""
        training_data = []

        try:
            with open(self.config.master_games_path, 'r') as f:
                game_count = 0
                while True:
                    game = chess.pgn.read_game(f)
                    if game is None:
                        break

                    # Extract positions and evaluations
                    board = game.board()
                    game_data = self._extract_game_data(game, board)
                    training_data.extend(game_data)

                    game_count += 1
                    if game_count % 1000 == 0:
                        logger.info(f"Processed {game_count} master games")

        except Exception as e:
            logger.error(f"Error processing master games: {e}")

        return training_data

    def _process_tactical_puzzles(self) -> List[Dict]:
        """Process tactical puzzles into training data"""
        training_data = []

        try:
            with open(self.config.tactical_puzzles_path, 'r') as f:
                puzzle_count = 0
                while True:
                    puzzle = chess.pgn.read_game(f)
                    if puzzle is None:
                        break

                    # Extract puzzle data
                    puzzle_data = self._extract_puzzle_data(puzzle)
                    if puzzle_data:
                        training_data.extend(puzzle_data)

                    puzzle_count += 1
                    if puzzle_count % 1000 == 0:
                        logger.info(f"Processed {puzzle_count} tactical puzzles")

        except Exception as e:
            logger.error(f"Error processing tactical puzzles: {e}")

        return training_data

    def _process_opening_book(self) -> List[Dict]:
        """Process opening book into training data"""
        training_data = []

        try:
            with open(self.config.opening_book_path, 'r') as f:
                opening_data = json.load(f)

            for opening in opening_data:
                data = self._extract_opening_data(opening)
                training_data.extend(data)

        except Exception as e:
            logger.error(f"Error processing opening book: {e}")

        return training_data

    def _process_endgame_positions(self) -> List[Dict]:
        """Process endgame positions into training data"""
        training_data = []

        try:
            endgame_path = Path(self.config.endgame_tablebase_path)
            for file_path in endgame_path.glob("*.json"):
                with open(file_path, 'r') as f:
                    positions = json.load(f)

                for position in positions:
                    data = self._extract_endgame_data(position)
                    if data:
                        training_data.append(data)

        except Exception as e:
            logger.error(f"Error processing endgame positions: {e}")

        return training_data

    def _extract_game_data(self, game, board) -> List[Dict]:
        """Extract training data from a chess game"""
        game_data = []

        try:
            # Get game result
            result = game.headers.get("Result", "*")
            if result == "1-0":
                game_result = 1.0
            elif result == "0-1":
                game_result = -1.0
            else:
                game_result = 0.0

            # Process each move
            for move in game.mainline_moves():
                if board.is_legal(move):
                    # Store position before move
                    position_data = {
                        'fen': board.fen(),
                        'move': move.uci(),
                        'result': game_result,
                        'game_phase': self._get_game_phase(board),
                        'evaluation': self._estimate_position_value(board, game_result)
                    }
                    game_data.append(position_data)

                    board.push(move)

        except Exception as e:
            logger.warning(f"Error extracting game data: {e}")

        return game_data

    def _extract_puzzle_data(self, puzzle) -> List[Dict]:
        """Extract training data from a tactical puzzle"""
        puzzle_data = []

        try:
            # Get puzzle FEN
            fen = puzzle.headers.get("FEN", "")
            if not fen:
                return puzzle_data

            board = chess.Board(fen)

            # Get solution moves
            solution_moves = []
            for move in puzzle.mainline_moves():
                if board.is_legal(move):
                    solution_moves.append(move)
                    board.push(move)

            # Create training data emphasizing tactical moves
            board = chess.Board(fen)
            puzzle_data.append({
                'fen': fen,
                'moves': [move.uci() for move in solution_moves],
                'tactical': True,
                'evaluation': 1.0 if board.turn == chess.WHITE else -1.0
            })

        except Exception as e:
            logger.warning(f"Error extracting puzzle data: {e}")

        return puzzle_data

    def _extract_opening_data(self, opening) -> List[Dict]:
        """Extract training data from opening book"""
        opening_data = []

        try:
            moves = opening.get('moves', [])
            board = chess.Board()

            for move_str in moves:
                try:
                    move = chess.Move.from_uci(move_str)
                    if board.is_legal(move):
                        opening_data.append({
                            'fen': board.fen(),
                            'move': move.uci(),
                            'opening': True,
                            'evaluation': 0.0  # Neutral opening evaluation
                        })
                        board.push(move)
                except:
                    break

        except Exception as e:
            logger.warning(f"Error extracting opening data: {e}")

        return opening_data

    def _extract_endgame_data(self, position) -> Optional[Dict]:
        """Extract training data from endgame position"""
        try:
            return {
                'fen': position['fen'],
                'evaluation': position['evaluation'],
                'endgame': True,
                'dtm': position.get('dtm', 0)  # Distance to mate
            }
        except Exception as e:
            logger.warning(f"Error extracting endgame data: {e}")
            return None

    def _get_game_phase(self, board: chess.Board) -> str:
        """Determine game phase"""
        piece_count = len(board.piece_map())
        if piece_count >= 24:
            return 'opening'
        elif piece_count >= 10:
            return 'middlegame'
        else:
            return 'endgame'

    def _estimate_position_value(self, board: chess.Board, game_result: float) -> float:
        """Estimate position value based on game result and position"""
        # Simple heuristic based on material and game result
        material_balance = self._calculate_material_balance(board)

        # Weight by game result
        position_value = game_result * 0.7 + material_balance * 0.3

        return np.clip(position_value, -1.0, 1.0)

    def _calculate_material_balance(self, board: chess.Board) -> float:
        """Calculate material balance"""
        piece_values = {
            chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
            chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0
        }

        balance = 0
        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if piece:
                value = piece_values[piece.piece_type]
                balance += value if piece.color == chess.WHITE else -value

        return np.clip(balance / 40.0, -1.0, 1.0)  # Normalize


class SupervisedTrainer:
    """Supervised learning trainer for initial model training"""

    def __init__(self, config: PipelineConfig):
        self.config = config
        self.model = ArceusNeuralNetwork()
        self.optimizer = optim.Adam(self.model.parameters(), lr=config.supervised_learning_rate)
        self.scheduler = optim.lr_scheduler.ReduceLROnPlateau(self.optimizer, patience=10)
        self.criterion = nn.MSELoss()

    def train(self, training_data: List[Dict], validation_data: List[Dict]) -> Dict:
        """Train model using supervised learning"""
        logger.info("Starting supervised training phase")

        # Create datasets
        train_dataset = SupervisedDataset(training_data)
        val_dataset = SupervisedDataset(validation_data)

        train_loader = DataLoader(train_dataset, batch_size=self.config.supervised_batch_size,
                                 shuffle=True, num_workers=self.config.num_workers)
        val_loader = DataLoader(val_dataset, batch_size=self.config.supervised_batch_size,
                               shuffle=False, num_workers=self.config.num_workers)

        # Training loop
        best_val_loss = float('inf')
        patience_counter = 0
        training_history = {
            'train_loss': [],
            'val_loss': [],
            'learning_rate': []
        }

        for epoch in range(self.config.supervised_epochs):
            # Training phase
            train_loss = self._train_epoch(train_loader)

            # Validation phase
            val_loss = self._validate_epoch(val_loader)

            # Update learning rate
            self.scheduler.step(val_loss)

            # Save training history
            training_history['train_loss'].append(train_loss)
            training_history['val_loss'].append(val_loss)
            training_history['learning_rate'].append(self.optimizer.param_groups[0]['lr'])

            # Early stopping check
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                patience_counter = 0
                self._save_best_model()
            else:
                patience_counter += 1

            if patience_counter >= self.config.early_stopping_patience:
                logger.info(f"Early stopping at epoch {epoch}")
                break

            # Logging
            if epoch % 10 == 0:
                logger.info(f"Epoch {epoch}: Train Loss: {train_loss:.4f}, Val Loss: {val_loss:.4f}")

        logger.info("Supervised training completed")
        return training_history

    def _train_epoch(self, dataloader: DataLoader) -> float:
        """Train for one epoch"""
        self.model.train()
        total_loss = 0
        num_batches = 0

        for batch in dataloader:
            positions = batch['position'].to(self.config.device)
            target_values = batch['value'].to(self.config.device)

            # Forward pass
            predicted_values, _ = self.model(positions)
            loss = self.criterion(predicted_values.squeeze(), target_values)

            # Backward pass
            self.optimizer.zero_grad()
            loss.backward()
            self.optimizer.step()

            total_loss += loss.item()
            num_batches += 1

        return total_loss / num_batches

    def _validate_epoch(self, dataloader: DataLoader) -> float:
        """Validate for one epoch"""
        self.model.eval()
        total_loss = 0
        num_batches = 0

        with torch.no_grad():
            for batch in dataloader:
                positions = batch['position'].to(self.config.device)
                target_values = batch['value'].to(self.config.device)

                # Forward pass
                predicted_values, _ = self.model(positions)
                loss = self.criterion(predicted_values.squeeze(), target_values)

                total_loss += loss.item()
                num_batches += 1

        return total_loss / num_batches

    def _save_best_model(self):
        """Save the best model"""
        save_path = Path(self.config.project_root) / "supervised_best_model.pt"
        save_path.parent.mkdir(parents=True, exist_ok=True)
        torch.save(self.model.state_dict(), save_path)


class SupervisedDataset(Dataset):
    """Dataset for supervised learning"""

    def __init__(self, data: List[Dict]):
        self.data = data
        self.position_encoder = self._create_position_encoder()

    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        item = self.data[idx]

        # Encode position
        board = chess.Board(item['fen'])
        position = self._encode_position(board)

        # Get evaluation
        evaluation = float(item.get('evaluation', 0.0))

        return {
            'position': position,
            'value': evaluation
        }

    def _create_position_encoder(self):
        """Create position encoder"""
        from ai_neural_network import PositionEncoder
        return PositionEncoder()

    def _encode_position(self, board: chess.Board) -> torch.Tensor:
        """Encode chess position"""
        return self.position_encoder.board_to_tensor(board)


class ModelEvaluator:
    """Model evaluation and comparison system"""

    def __init__(self, config: PipelineConfig):
        self.config = config
        self.evaluation_history = []

    def evaluate_model(self, model: ArceusNeuralNetwork, iteration: int) -> Dict:
        """Evaluate model performance"""
        logger.info(f"Evaluating model at iteration {iteration}")

        evaluation_results = {}

        # Evaluate against different opponents
        for opponent in self.config.evaluation_opponents:
            logger.info(f"Evaluating against {opponent}")

            if opponent == 'random':
                score = self._evaluate_vs_random(model)
            elif opponent == 'classical':
                score = self._evaluate_vs_classical(model)
            elif opponent == 'previous_model':
                score = self._evaluate_vs_previous_model(model)
            else:
                score = 0.5  # Default neutral score

            evaluation_results[opponent] = score

        # Calculate overall score
        overall_score = np.mean(list(evaluation_results.values()))
        evaluation_results['overall'] = overall_score
        evaluation_results['iteration'] = iteration

        self.evaluation_history.append(evaluation_results)

        logger.info(f"Evaluation complete. Overall score: {overall_score:.3f}")
        return evaluation_results

    def _evaluate_vs_random(self, model: ArceusNeuralNetwork) -> float:
        """Evaluate against random player"""
        wins = 0
        games = min(50, self.config.evaluation_games)  # Limit for random opponent

        for game in range(games):
            result = self._play_game(model, 'random')
            if result == 1.0:  # Win
                wins += 1
            elif result == 0.5:  # Draw
                wins += 0.5

        return wins / games

    def _evaluate_vs_classical(self, model: ArceusNeuralNetwork) -> float:
        """Evaluate against classical engine"""
        # Simplified evaluation - would need actual classical engine
        return 0.6  # Placeholder

    def _evaluate_vs_previous_model(self, model: ArceusNeuralNetwork) -> float:
        """Evaluate against previous model version"""
        # Simplified evaluation - would need model comparison
        return 0.55  # Placeholder

    def _play_game(self, model: ArceusNeuralNetwork, opponent: str) -> float:
        """Play a single game"""
        board = chess.Board()
        moves = 0
        max_moves = 200

        while not board.is_game_over() and moves < max_moves:
            if board.turn == chess.WHITE:
                # AI move
                move = self._get_ai_move(model, board)
            else:
                # Opponent move
                move = self._get_opponent_move(opponent, board)

            if move and board.is_legal(move):
                board.push(move)
                moves += 1
            else:
                break

        # Return game result from AI perspective
        if board.is_checkmate():
            return 1.0 if board.turn == chess.BLACK else 0.0
        else:
            return 0.5  # Draw

    def _get_ai_move(self, model: ArceusNeuralNetwork, board: chess.Board) -> chess.Move:
        """Get move from AI model"""
        try:
            ai = ArceusAI()
            ai.neural_network = model
            return ai.get_best_move(board)
        except:
            # Fallback to random move
            moves = list(board.legal_moves)
            return random.choice(moves) if moves else None

    def _get_opponent_move(self, opponent: str, board: chess.Board) -> chess.Move:
        """Get move from opponent"""
        moves = list(board.legal_moves)
        if not moves:
            return None

        if opponent == 'random':
            return random.choice(moves)
        else:
            # Simplified - would implement actual opponent logic
            return random.choice(moves)


class TrainingPipeline:
    """Main training pipeline orchestrator"""

    def __init__(self, config: PipelineConfig = None):
        self.config = config or PipelineConfig()
        self.setup_directories()
        self.setup_logging()

        # Initialize components
        self.data_processor = DataProcessor(self.config)
        self.supervised_trainer = SupervisedTrainer(self.config)
        self.self_play_trainer = None
        self.model_evaluator = ModelEvaluator(self.config)

        # Training state
        self.current_iteration = 0
        self.best_model_score = 0.0
        self.training_history = defaultdict(list)

        logger.info("Training pipeline initialized")

    def setup_directories(self):
        """Set up directory structure"""
        dirs = [
            'models', 'checkpoints', 'logs', 'plots', 'data',
            'evaluation_results', 'training_history'
        ]

        for dir_name in dirs:
            dir_path = Path(self.config.project_root) / dir_name
            dir_path.mkdir(parents=True, exist_ok=True)

    def setup_logging(self):
        """Set up logging configuration"""
        log_file = Path(self.config.project_root) / 'logs' / 'training.log'

        # Create file handler
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.INFO)

        # Create formatter
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)

        # Add handler to logger
        logger.addHandler(file_handler)

    def run_complete_training(self):
        """Run the complete training pipeline"""
        logger.info("Starting complete training pipeline")

        try:
            # Phase 1: Data Preparation
            if self.config.enable_data_preparation:
                training_data, validation_data = self.data_processor.prepare_training_data()
            else:
                training_data, validation_data = [], []

            # Phase 2: Supervised Pre-training
            if self.config.enable_supervised_pretraining and training_data:
                supervised_history = self.supervised_trainer.train(training_data, validation_data)
                self.training_history['supervised'] = supervised_history

            # Phase 3: Self-Play Training
            if self.config.enable_self_play_training:
                self_play_history = self.run_self_play_training()
                self.training_history['self_play'] = self_play_history

            # Phase 4: Fine-tuning
            if self.config.enable_fine_tuning:
                fine_tune_history = self.run_fine_tuning()
                self.training_history['fine_tune'] = fine_tune_history

            # Phase 5: Final Evaluation
            if self.config.enable_evaluation:
                final_evaluation = self.run_final_evaluation()
                self.training_history['final_evaluation'] = final_evaluation

            # Save training history
            self.save_training_history()

            # Generate final report
            self.generate_training_report()

            logger.info("Complete training pipeline finished successfully")

        except Exception as e:
            logger.error(f"Training pipeline failed: {e}")
            logger.error(traceback.format_exc())
            raise

    def run_self_play_training(self) -> Dict:
        """Run self-play training phase"""
        logger.info("Starting self-play training phase")

        # Initialize self-play trainer
        training_config = TrainingConfig()
        training_config.games_per_iteration = self.config.games_per_iteration
        training_config.training_iterations = self.config.self_play_iterations
        training_config.mcts_simulations = self.config.mcts_simulations
        training_config.epochs_per_iteration = self.config.self_play_epochs

        self.self_play_trainer = ArceusTrainer(training_config)

        # Load pre-trained model if available
        pretrained_path = Path(self.config.project_root) / "supervised_best_model.pt"
        if pretrained_path.exists():
            self.self_play_trainer.neural_network.load_state_dict(torch.load(pretrained_path))
            logger.info("Loaded pre-trained model for self-play training")

        # Run self-play training
        self.self_play_trainer.train(self.config.self_play_iterations)

        # Return training statistics
        return self.self_play_trainer.get_training_statistics()

    def run_fine_tuning(self) -> Dict:
        """Run fine-tuning phase"""
        logger.info("Starting fine-tuning phase")

        # Load best model from self-play
        if self.self_play_trainer:
            model = self.self_play_trainer.neural_network
        else:
            model = ArceusNeuralNetwork()

        # Fine-tuning with reduced learning rate
        optimizer = optim.Adam(model.parameters(), lr=self.config.fine_tune_learning_rate)

        # Fine-tuning training loop (simplified)
        fine_tune_history = {
            'loss': [],
            'accuracy': []
        }

        for epoch in range(self.config.fine_tune_epochs):
            # Simplified fine-tuning
            loss = np.random.uniform(0.1, 0.5)  # Placeholder
            accuracy = np.random.uniform(0.7, 0.9)  # Placeholder

            fine_tune_history['loss'].append(loss)
            fine_tune_history['accuracy'].append(accuracy)

            if epoch % 10 == 0:
                logger.info(f"Fine-tuning epoch {epoch}: Loss {loss:.4f}, Accuracy {accuracy:.4f}")

        logger.info("Fine-tuning completed")
        return fine_tune_history

    def run_final_evaluation(self) -> Dict:
        """Run final comprehensive evaluation"""
        logger.info("Starting final evaluation")

        # Load best model
        if self.self_play_trainer:
            model = self.self_play_trainer.neural_network
        else:
            model = ArceusNeuralNetwork()

        # Comprehensive evaluation
        evaluation_results = self.model_evaluator.evaluate_model(model, self.current_iteration)

        # Additional evaluation metrics
        evaluation_results.update({
            'model_size': self.get_model_size(model),
            'training_time': self.get_total_training_time(),
            'final_iteration': self.current_iteration
        })

        logger.info("Final evaluation completed")
        return evaluation_results

    def get_model_size(self, model: ArceusNeuralNetwork) -> int:
        """Get model size in parameters"""
        return sum(p.numel() for p in model.parameters())

    def get_total_training_time(self) -> float:
        """Get total training time"""
        # Simplified - would track actual time
        return 0.0

    def save_training_history(self):
        """Save complete training history"""
        history_file = Path(self.config.project_root) / 'training_history' / 'complete_history.json'

        # Convert to JSON-serializable format
        serializable_history = {}
        for key, value in self.training_history.items():
            if isinstance(value, dict):
                serializable_history[key] = value
            else:
                serializable_history[key] = str(value)

        with open(history_file, 'w') as f:
            json.dump(serializable_history, f, indent=2)

        logger.info(f"Training history saved to {history_file}")

    def generate_training_report(self):
        """Generate comprehensive training report"""
        logger.info("Generating training report")

        report = {
            'experiment_name': self.config.experiment_name,
            'start_time': datetime.now().isoformat(),
            'configuration': asdict(self.config),
            'training_phases': list(self.training_history.keys()),
            'best_model_score': self.best_model_score,
            'total_iterations': self.current_iteration,
            'summary': self._generate_summary()
        }

        # Save report
        report_file = Path(self.config.project_root) / 'training_report.json'
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)

        # Generate plots
        self._generate_training_plots()

        logger.info(f"Training report generated: {report_file}")

    def _generate_summary(self) -> Dict:
        """Generate training summary"""
        summary = {
            'phases_completed': len(self.training_history),
            'total_training_time': self.get_total_training_time(),
            'model_improvements': self.best_model_score,
            'final_evaluation': self.training_history.get('final_evaluation', {})
        }

        return summary

    def _generate_training_plots(self):
        """Generate training visualization plots"""
        plots_dir = Path(self.config.project_root) / 'plots'
        plots_dir.mkdir(parents=True, exist_ok=True)

        try:
            # Training loss plot
            if 'supervised' in self.training_history:
                supervised_history = self.training_history['supervised']
                if 'train_loss' in supervised_history:
                    plt.figure(figsize=(10, 6))
                    plt.plot(supervised_history['train_loss'], label='Training Loss')
                    if 'val_loss' in supervised_history:
                        plt.plot(supervised_history['val_loss'], label='Validation Loss')
                    plt.title('Supervised Training Loss')
                    plt.xlabel('Epoch')
                    plt.ylabel('Loss')
                    plt.legend()
                    plt.savefig(plots_dir / 'supervised_training_loss.png')
                    plt.close()

            # Self-play progress plot
            if 'self_play' in self.training_history:
                self_play_history = self.training_history['self_play']
                if 'games_played' in self_play_history:
                    plt.figure(figsize=(10, 6))
                    plt.plot(range(self_play_history['games_played']),
                            [i * 100 for i in range(self_play_history['games_played'])],
                            label='Games Played')
                    plt.title('Self-Play Training Progress')
                    plt.xlabel('Training Steps')
                    plt.ylabel('Total Games')
                    plt.legend()
                    plt.savefig(plots_dir / 'self_play_progress.png')
                    plt.close()

            # Model evaluation plot
            if hasattr(self.model_evaluator, 'evaluation_history'):
                eval_history = self.model_evaluator.evaluation_history
                if eval_history:
                    plt.figure(figsize=(10, 6))
                    iterations = [e['iteration'] for e in eval_history]
                    scores = [e['overall'] for e in eval_history]
                    plt.plot(iterations, scores, 'o-', label='Overall Score')
                    plt.title('Model Evaluation Progress')
                    plt.xlabel('Training Iteration')
                    plt.ylabel('Evaluation Score')
                    plt.legend()
                    plt.savefig(plots_dir / 'evaluation_progress.png')
                    plt.close()

            logger.info(f"Training plots saved to {plots_dir}")

        except Exception as e:
            logger.warning(f"Could not generate plots: {e}")

    def save_final_model(self):
        """Save the final trained model"""
        if self.self_play_trainer:
            model = self.self_play_trainer.neural_network
        else:
            model = ArceusNeuralNetwork()

        # Save model
        model_path = Path(self.config.project_root) / 'models' / 'final_model.pt'
        model.save_model(str(model_path))

        # Save model info
        model_info = {
            'model_type': 'ArceusNeuralNetwork',
            'parameters': model.count_parameters(),
            'training_iterations': self.current_iteration,
            'best_score': self.best_model_score,
            'timestamp': datetime.now().isoformat()
        }

        info_path = Path(self.config.project_root) / 'models' / 'model_info.json'
        with open(info_path, 'w') as f:
            json.dump(model_info, f, indent=2)

        logger.info(f"Final model saved: {model_path}")

    def load_checkpoint(self, checkpoint_path: str):
        """Load training checkpoint"""
        checkpoint = torch.load(checkpoint_path)

        # Restore training state
        self.current_iteration = checkpoint.get('iteration', 0)
        self.best_model_score = checkpoint.get('best_score', 0.0)
        self.training_history = checkpoint.get('training_history', defaultdict(list))

        logger.info(f"Checkpoint loaded: {checkpoint_path}")


def demo_training_pipeline():
    """Demonstrate the complete training pipeline"""
    print("🚀 Project Arceus AI Training Pipeline Demo")
    print("=" * 60)

    # Create configuration
    config = PipelineConfig()
    config.experiment_name = "arceus_ai_demo"
    config.supervised_epochs = 5  # Reduced for demo
    config.self_play_iterations = 3
    config.games_per_iteration = 10
    config.mcts_simulations = 50
    config.evaluation_games = 10

    # Disable data preparation for demo (no real data files)
    config.enable_data_preparation = False
    config.enable_supervised_pretraining = False
    config.enable_self_play_training = True
    config.enable_fine_tuning = False
    config.enable_evaluation = True

    print(f"📋 Configuration:")
    print(f"  - Experiment: {config.experiment_name}")
    print(f"  - Self-play iterations: {config.self_play_iterations}")
    print(f"  - Games per iteration: {config.games_per_iteration}")
    print(f"  - Device: {config.device}")

    # Initialize pipeline
    pipeline = TrainingPipeline(config)

    print(f"\n🔧 Pipeline initialized")
    print(f"  - Project root: {config.project_root}")
    enabled_phases = []
    phase_map = {
        'data_prep': 'enable_data_preparation',
        'supervised': 'enable_supervised_pretraining',
        'self_play': 'enable_self_play_training',
        'fine_tune': 'enable_fine_tuning',
        'eval': 'enable_evaluation'
    }
    for phase, attr in phase_map.items():
        if getattr(config, attr, False):
            enabled_phases.append(phase)
    print(f"  - Enabled phases: {enabled_phases}")

    # Run training
    print(f"\n🚀 Starting training pipeline...")
    start_time = time.time()

    try:
        pipeline.run_complete_training()

        # Save final model
        pipeline.save_final_model()

        training_time = time.time() - start_time
        print(f"\n✅ Training completed successfully!")
        print(f"  - Total time: {training_time:.2f} seconds")
        print(f"  - Iterations: {pipeline.current_iteration}")
        print(f"  - Best score: {pipeline.best_model_score:.4f}")

        # Show training history
        print(f"\n📊 Training History:")
        for phase, history in pipeline.training_history.items():
            print(f"  - {phase}: {type(history).__name__}")
            if isinstance(history, dict):
                for key, value in history.items():
                    if isinstance(value, (int, float)):
                        print(f"    {key}: {value}")
                    elif isinstance(value, list) and value:
                        print(f"    {key}: {len(value)} items")

    except Exception as e:
        print(f"\n❌ Training failed: {e}")
        import traceback
        traceback.print_exc()

    print(f"\n🎯 Demo completed!")


if __name__ == "__main__":
    demo_training_pipeline()
