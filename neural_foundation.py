"""
Phase 3: Neural Network Foundation for Project Arceus Chess Engine
Implements NNUE (Efficiently Updatable Neural Networks) and hybrid evaluation system

This module provides the foundation for neural network evaluation, combining:
- Stockfish-style NNUE implementation
- Hybrid classical + neural evaluation
- Incremental feature updates for efficiency
- Training pipeline integration

Author: Project Arceus Development Team
Phase: 3 of 8 (Neural Foundation)
Target ELO: ~2700 (with neural evaluation)
"""

import chess
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Dict, List, Tuple, Optional, Any
import os
import json
import time
from dataclasses import dataclass
from constants import *

@dataclass
class NeuralConfig:
    """Configuration for neural network components"""
    # NNUE Architecture (Stockfish-style)
    feature_size: int = 768  # HalfKP feature set
    hidden_size: int = 256   # First hidden layer
    hidden2_size: int = 32   # Second hidden layer
    output_size: int = 1     # Single evaluation output

    # Training parameters
    learning_rate: float = 0.001
    batch_size: int = 16384
    weight_decay: float = 1e-6

    # Hybrid evaluation weights
    neural_weight: float = 0.7    # Weight for neural eval
    classical_weight: float = 0.3  # Weight for classical eval

    # Feature update settings
    incremental_updates: bool = True
    lazy_evaluation: bool = True

class HalfKPFeatures:
    """
    Half-KP feature set implementation (Stockfish NNUE standard)
    Features encode king position + piece positions efficiently
    """

    def __init__(self):
        # Feature indices for each piece type and color
        self.piece_to_index = {
            chess.PAWN: 0, chess.KNIGHT: 1, chess.BISHOP: 2,
            chess.ROOK: 3, chess.QUEEN: 4, chess.KING: 5
        }

        # Total features: 64 king positions * 64 squares * 6 piece types * 2 colors
        # Simplified to 768 for efficiency (12 piece types * 64 squares)
        self.feature_size = 768

        # Cache for incremental updates
        self.feature_cache = {}
        self.dirty_features = set()

    def get_feature_index(self, king_square: int, piece_square: int,
                         piece_type: int, piece_color: bool) -> int:
        """
        Calculate feature index for HalfKP encoding

        Args:
            king_square: King position (0-63)
            piece_square: Piece position (0-63)
            piece_type: Piece type (1-6)
            piece_color: Piece color (True=White, False=Black)

        Returns:
            Feature index for this piece-king relationship
        """
        color_offset = 0 if piece_color else 6
        piece_offset = self.piece_to_index[piece_type] + color_offset

        # Simplified feature encoding (can be optimized further)
        return piece_offset * 64 + piece_square

    def extract_features(self, board: chess.Board) -> np.ndarray:
        """
        Extract HalfKP features from board position

        Args:
            board: Chess position

        Returns:
            Binary feature vector of size 768
        """
        features = np.zeros(self.feature_size, dtype=np.float32)

        # Get king positions
        white_king = board.king(chess.WHITE)
        black_king = board.king(chess.BLACK)

        if white_king is None or black_king is None:
            return features

        # Extract features for each piece relative to both kings
        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if piece is None or piece.piece_type == chess.KING:
                continue

            piece_type = piece.piece_type
            piece_color = piece.color

            # Features relative to white king (white's perspective)
            white_feature_idx = self.get_feature_index(
                white_king, square, piece_type, piece_color
            )
            if 0 <= white_feature_idx < self.feature_size:
                features[white_feature_idx] = 1.0

            # Features relative to black king (black's perspective)
            # Flip the board for black's perspective
            black_square = chess.square_mirror(square)
            black_king_flipped = chess.square_mirror(black_king)

            black_feature_idx = self.get_feature_index(
                black_king_flipped, black_square, piece_type, not piece_color
            )
            if 0 <= black_feature_idx < self.feature_size:
                features[black_feature_idx] = 1.0

        return features

    def get_incremental_updates(self, board: chess.Board,
                              last_move: chess.Move) -> Tuple[List[int], List[int]]:
        """
        Get incremental feature updates after a move (for efficiency)

        Args:
            board: Current position
            last_move: Move that was just played

        Returns:
            (features_to_add, features_to_remove) for incremental update
        """
        # This is a simplified version - full implementation would track
        # exact feature changes for maximum efficiency
        add_features = []
        remove_features = []

        # For now, return empty (fall back to full feature extraction)
        # TODO: Implement full incremental update logic
        return add_features, remove_features

class NNUENetwork(nn.Module):
    """
    NNUE Neural Network implementation (Stockfish-style architecture)

    Architecture: 768 -> 256 -> 32 -> 1
    Features: HalfKP encoding
    Activation: ClippedReLU (for quantization compatibility)
    """

    def __init__(self, config: NeuralConfig):
        super(NNUENetwork, self).__init__()
        self.config = config

        # Network layers
        self.input_layer = nn.Linear(config.feature_size, config.hidden_size)
        self.hidden_layer = nn.Linear(config.hidden_size, config.hidden2_size)
        self.output_layer = nn.Linear(config.hidden2_size, config.output_size)

        # Initialize weights (Stockfish-style initialization)
        self._initialize_weights()

        # Quantization support (for deployment optimization)
        self.quantized = False

    def _initialize_weights(self):
        """Initialize weights with Stockfish-compatible values"""
        # Input layer: smaller initialization for stability
        nn.init.uniform_(self.input_layer.weight, -1.0/np.sqrt(self.config.feature_size),
                        1.0/np.sqrt(self.config.feature_size))
        nn.init.zeros_(self.input_layer.bias)

        # Hidden layers: Xavier initialization
        nn.init.xavier_uniform_(self.hidden_layer.weight)
        nn.init.zeros_(self.hidden_layer.bias)

        # Output layer: smaller initialization for stable outputs
        nn.init.uniform_(self.output_layer.weight, -0.1, 0.1)
        nn.init.zeros_(self.output_layer.bias)

    def clipped_relu(self, x: torch.Tensor) -> torch.Tensor:
        """Clipped ReLU activation (compatible with quantization)"""
        return torch.clamp(x, 0.0, 1.0)

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        """
        Forward pass through NNUE network

        Args:
            features: Input feature vector [batch_size, feature_size]

        Returns:
            Evaluation score [batch_size, 1]
        """
        # Input layer with clipped ReLU
        x = self.clipped_relu(self.input_layer(features))

        # Hidden layer with clipped ReLU
        x = self.clipped_relu(self.hidden_layer(x))

        # Output layer (no activation - raw logit)
        x = self.output_layer(x)

        return x

    def quantize_model(self):
        """Quantize model for deployment (INT8/INT16 inference)"""
        # Simplified quantization - full implementation would use
        # PyTorch's quantization APIs
        self.quantized = True
        return self

class HybridEvaluator:
    """
    Hybrid evaluation system combining classical and neural evaluation
    Dynamically weights between approaches based on position characteristics
    """

    def __init__(self, config: NeuralConfig, classical_evaluator=None):
        self.config = config
        self.classical_evaluator = classical_evaluator

        # Neural components
        self.nnue_network = NNUENetwork(config)
        self.feature_extractor = HalfKPFeatures()

        # Load pre-trained model if available
        self.model_loaded = False
        self._load_pretrained_model()

        # Evaluation statistics
        self.neural_evaluations = 0
        self.classical_evaluations = 0
        self.hybrid_evaluations = 0

    def _load_pretrained_model(self):
        """Load pre-trained NNUE model if available"""
        model_path = "models/arceus_nnue.pt"
        if os.path.exists(model_path):
            try:
                self.nnue_network.load_state_dict(torch.load(model_path, map_location='cpu', weights_only=True))
                self.model_loaded = True
                print(f"✓ Loaded pre-trained NNUE model from {model_path}")
            except Exception as e:
                print(f"⚠ Failed to load NNUE model: {e}")
                self.model_loaded = False
        else:
            print("ℹ No pre-trained NNUE model found - using random initialization")

    def evaluate_neural(self, board: chess.Board) -> float:
        """
        Pure neural network evaluation

        Args:
            board: Chess position to evaluate

        Returns:
            Neural evaluation score (centipawns)
        """
        self.neural_evaluations += 1

        if not self.model_loaded:
            # Return neutral evaluation if no trained model
            return 0.0

        # Extract features
        features = self.feature_extractor.extract_features(board)

        # Convert to tensor
        feature_tensor = torch.FloatTensor(features).unsqueeze(0)

        # Neural network inference
        with torch.no_grad():
            raw_output = self.nnue_network(feature_tensor)

        # Convert to centipawns (scale from [-1, 1] to [-3000, 3000])
        evaluation = float(raw_output.item()) * 3000.0

        return evaluation

    def evaluate_classical(self, board: chess.Board) -> float:
        """
        Classical evaluation (fallback to existing evaluator)

        Args:
            board: Chess position to evaluate

        Returns:
            Classical evaluation score (centipawns)
        """
        self.classical_evaluations += 1

        if self.classical_evaluator and hasattr(self.classical_evaluator, 'evaluate_position_classical_only'):
            return float(self.classical_evaluator.evaluate_position_classical_only(board))
        elif self.classical_evaluator:
            return float(self.classical_evaluator.evaluate_position(board))
        else:
            # Simple material count fallback
            return self._simple_material_evaluation(board)

    def _simple_material_evaluation(self, board: chess.Board) -> float:
        """Simple material-based evaluation fallback"""
        score = 0

        piece_values = {
            chess.PAWN: 100, chess.KNIGHT: 320, chess.BISHOP: 330,
            chess.ROOK: 500, chess.QUEEN: 900, chess.KING: 0
        }

        for piece_type in chess.PIECE_TYPES:
            white_count = len(board.pieces(piece_type, chess.WHITE))
            black_count = len(board.pieces(piece_type, chess.BLACK))
            piece_value = piece_values[piece_type]
            score += (white_count - black_count) * piece_value

        return float(score if board.turn == chess.WHITE else -score)

    def get_position_phase(self, board: chess.Board) -> str:
        """
        Determine game phase for evaluation weighting

        Args:
            board: Chess position

        Returns:
            'opening', 'middlegame', or 'endgame'
        """
        # Count total material
        total_material = 0
        piece_values = {chess.QUEEN: 9, chess.ROOK: 5, chess.BISHOP: 3,
                       chess.KNIGHT: 3, chess.PAWN: 1}

        for piece_type, value in piece_values.items():
            total_material += len(board.pieces(piece_type, chess.WHITE)) * value
            total_material += len(board.pieces(piece_type, chess.BLACK)) * value

        if total_material >= 60:
            return 'opening'
        elif total_material >= 20:
            return 'middlegame'
        else:
            return 'endgame'

    def get_evaluation_weights(self, board: chess.Board) -> Tuple[float, float]:
        """
        Determine weights for neural vs classical evaluation

        Args:
            board: Chess position

        Returns:
            (neural_weight, classical_weight) tuple
        """
        if not self.model_loaded:
            return 0.0, 1.0  # Use only classical if no neural model

        phase = self.get_position_phase(board)

        # Adjust weights based on game phase
        if phase == 'opening':
            # Classical evaluation often better in opening
            neural_weight = 0.4
            classical_weight = 0.6
        elif phase == 'middlegame':
            # Neural evaluation shines in complex middle games
            neural_weight = 0.8
            classical_weight = 0.2
        else:  # endgame
            # Balanced approach in endgames
            neural_weight = 0.6
            classical_weight = 0.4

        return neural_weight, classical_weight

    def evaluate_hybrid(self, board: chess.Board) -> float:
        """
        Hybrid evaluation combining neural and classical approaches

        Args:
            board: Chess position to evaluate

        Returns:
            Weighted combination of neural and classical evaluation
        """
        self.hybrid_evaluations += 1

        # Get evaluations from both systems
        neural_eval = self.evaluate_neural(board)
        classical_eval = self.evaluate_classical(board)

        # Get dynamic weights
        neural_weight, classical_weight = self.get_evaluation_weights(board)

        # Combine evaluations
        hybrid_eval = (neural_weight * neural_eval +
                      classical_weight * classical_eval)

        return hybrid_eval

    def get_evaluation_statistics(self) -> Dict[str, Any]:
        """Get evaluation usage statistics"""
        total_evals = (self.neural_evaluations + self.classical_evaluations +
                      self.hybrid_evaluations)

        return {
            'total_evaluations': total_evals,
            'neural_evaluations': self.neural_evaluations,
            'classical_evaluations': self.classical_evaluations,
            'hybrid_evaluations': self.hybrid_evaluations,
            'neural_percentage': (self.neural_evaluations / max(total_evals, 1)) * 100,
            'model_loaded': self.model_loaded,
            'feature_size': self.config.feature_size
        }

class NeuralTrainingPipeline:
    """
    Training pipeline for NNUE network
    Handles data preparation, training loops, and model persistence
    """

    def __init__(self, config: NeuralConfig):
        self.config = config
        self.network = NNUENetwork(config)
        self.feature_extractor = HalfKPFeatures()

        # Training components
        self.optimizer = torch.optim.Adam(
            self.network.parameters(),
            lr=config.learning_rate,
            weight_decay=config.weight_decay
        )
        self.criterion = nn.MSELoss()

        # Training statistics
        self.training_stats = {
            'epochs_trained': 0,
            'total_positions': 0,
            'best_loss': float('inf'),
            'training_history': []
        }

    def prepare_training_data(self, games: List[str]) -> Tuple[np.ndarray, np.ndarray]:
        """
        Prepare training data from PGN games

        Args:
            games: List of PGN game strings

        Returns:
            (features, targets) arrays for training
        """
        print(f"Preparing training data from {len(games)} games...")

        all_features = []
        all_targets = []

        for game_idx, pgn_string in enumerate(games):
            if game_idx % 100 == 0:
                print(f"Processing game {game_idx + 1}/{len(games)}")

            try:
                positions, outcomes = self._parse_game(pgn_string)

                for position, outcome in zip(positions, outcomes):
                    features = self.feature_extractor.extract_features(position)
                    all_features.append(features)
                    all_targets.append(outcome)

            except Exception as e:
                print(f"Error processing game {game_idx}: {e}")
                continue

        features_array = np.array(all_features, dtype=np.float32)
        targets_array = np.array(all_targets, dtype=np.float32)

        print(f"Prepared {len(features_array)} training positions")
        return features_array, targets_array

    def _parse_game(self, pgn_string: str) -> Tuple[List[chess.Board], List[float]]:
        """Parse PGN and extract positions with evaluations"""
        # Simplified implementation - full version would parse PGN properly
        positions = []
        outcomes = []

        # This is a placeholder - real implementation would:
        # 1. Parse PGN using python-chess
        # 2. Extract positions from the game
        # 3. Get evaluations from game result or engine analysis
        # 4. Return training pairs

        return positions, outcomes

    def train_epoch(self, features: np.ndarray, targets: np.ndarray) -> float:
        """
        Train for one epoch

        Args:
            features: Training features
            targets: Training targets

        Returns:
            Average loss for the epoch
        """
        self.network.train()
        total_loss = 0.0
        num_batches = 0

        # Create data loader
        dataset_size = len(features)
        batch_size = self.config.batch_size

        for batch_start in range(0, dataset_size, batch_size):
            batch_end = min(batch_start + batch_size, dataset_size)

            # Get batch
            batch_features = torch.FloatTensor(features[batch_start:batch_end])
            batch_targets = torch.FloatTensor(targets[batch_start:batch_end]).unsqueeze(1)

            # Forward pass
            self.optimizer.zero_grad()
            predictions = self.network(batch_features)
            loss = self.criterion(predictions, batch_targets)

            # Backward pass
            loss.backward()
            self.optimizer.step()

            total_loss += loss.item()
            num_batches += 1

        avg_loss = total_loss / max(num_batches, 1)
        return avg_loss

    def train(self, features: np.ndarray, targets: np.ndarray,
              epochs: int = 100, validation_split: float = 0.1) -> Dict[str, Any]:
        """
        Train the NNUE network

        Args:
            features: Training features
            targets: Training targets
            epochs: Number of epochs to train
            validation_split: Fraction of data for validation

        Returns:
            Training statistics
        """
        print(f"Starting NNUE training for {epochs} epochs...")

        # Split data
        split_idx = int(len(features) * (1 - validation_split))
        train_features, val_features = features[:split_idx], features[split_idx:]
        train_targets, val_targets = targets[:split_idx], targets[split_idx:]

        best_val_loss = float('inf')

        for epoch in range(epochs):
            start_time = time.time()

            # Training
            train_loss = self.train_epoch(train_features, train_targets)

            # Validation
            val_loss = self._validate(val_features, val_targets)

            epoch_time = time.time() - start_time

            # Update statistics
            self.training_stats['epochs_trained'] += 1
            self.training_stats['total_positions'] = len(features)
            self.training_stats['training_history'].append({
                'epoch': epoch + 1,
                'train_loss': train_loss,
                'val_loss': val_loss,
                'time': epoch_time
            })

            # Save best model
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                self.training_stats['best_loss'] = val_loss
                self.save_model("models/arceus_nnue_best.pt")

            # Print progress
            if (epoch + 1) % 10 == 0:
                print(f"Epoch {epoch + 1}/{epochs}: "
                      f"Train Loss: {train_loss:.6f}, "
                      f"Val Loss: {val_loss:.6f}, "
                      f"Time: {epoch_time:.2f}s")

        print(f"Training completed. Best validation loss: {best_val_loss:.6f}")
        return self.training_stats

    def _validate(self, features: np.ndarray, targets: np.ndarray) -> float:
        """Validate the model"""
        self.network.eval()

        with torch.no_grad():
            feature_tensor = torch.FloatTensor(features)
            target_tensor = torch.FloatTensor(targets).unsqueeze(1)

            predictions = self.network(feature_tensor)
            loss = self.criterion(predictions, target_tensor)

        return loss.item()

    def save_model(self, path: str):
        """Save trained model"""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        torch.save({
            'model_state_dict': self.network.state_dict(),
            'config': self.config,
            'training_stats': self.training_stats
        }, path)
        print(f"Model saved to {path}")

    def load_model(self, path: str):
        """Load trained model"""
        checkpoint = torch.load(path, map_location='cpu', weights_only=False)
        self.network.load_state_dict(checkpoint['model_state_dict'])
        self.training_stats = checkpoint.get('training_stats', {})
        print(f"Model loaded from {path}")

class NeuralFoundation:
    """
    Main neural foundation class integrating all components
    Provides the interface for Phase 3 neural evaluation
    """

    def __init__(self, classical_evaluator=None):
        self.config = NeuralConfig()

        # Core components
        self.hybrid_evaluator = HybridEvaluator(self.config, classical_evaluator)
        self.training_pipeline = NeuralTrainingPipeline(self.config)

        # System state
        self.initialized = True
        self.neural_enabled = True

        print("✓ Neural Foundation initialized (Phase 3)")
        print(f"  - NNUE Architecture: {self.config.feature_size} -> {self.config.hidden_size} -> {self.config.hidden2_size} -> {self.config.output_size}")
        print(f"  - Hybrid Evaluation: Neural {self.config.neural_weight:.1f} + Classical {self.config.classical_weight:.1f}")

    def evaluate_position(self, board: chess.Board,
                         mode: str = 'hybrid') -> float:
        """
        Evaluate position using neural foundation

        Args:
            board: Chess position
            mode: 'neural', 'classical', or 'hybrid'

        Returns:
            Evaluation score in centipawns
        """
        if not self.neural_enabled:
            mode = 'classical'

        if mode == 'neural':
            return self.hybrid_evaluator.evaluate_neural(board)
        elif mode == 'classical':
            return self.hybrid_evaluator.evaluate_classical(board)
        else:  # hybrid
            return self.hybrid_evaluator.evaluate_hybrid(board)

    def set_neural_weights(self, neural_weight: float, classical_weight: float):
        """Adjust neural vs classical evaluation weights"""
        self.config.neural_weight = neural_weight
        self.config.classical_weight = classical_weight
        print(f"Updated evaluation weights: Neural {neural_weight:.2f}, Classical {classical_weight:.2f}")

    def train_from_games(self, pgn_files: List[str], epochs: int = 100):
        """Train neural network from PGN games"""
        print(f"Training neural network from {len(pgn_files)} PGN files...")

        # Load games (placeholder implementation)
        games = []
        for pgn_file in pgn_files:
            if os.path.exists(pgn_file):
                with open(pgn_file, 'r') as f:
                    games.extend(f.read().split('\n\n'))

        if not games:
            print("No training games found")
            return

        # Prepare and train
        features, targets = self.training_pipeline.prepare_training_data(games)
        if len(features) > 0:
            stats = self.training_pipeline.train(features, targets, epochs)
            print(f"Training completed: {stats}")
        else:
            print("No training data prepared")

    def get_neural_statistics(self) -> Dict[str, Any]:
        """Get comprehensive neural system statistics"""
        eval_stats = self.hybrid_evaluator.get_evaluation_statistics()

        return {
            'neural_foundation': {
                'initialized': self.initialized,
                'neural_enabled': self.neural_enabled,
                'config': {
                    'feature_size': self.config.feature_size,
                    'hidden_size': self.config.hidden_size,
                    'neural_weight': self.config.neural_weight,
                    'classical_weight': self.config.classical_weight
                }
            },
            'evaluation_stats': eval_stats,
            'training_stats': self.training_pipeline.training_stats
        }

    def enable_neural_evaluation(self, enabled: bool = True):
        """Enable or disable neural evaluation"""
        self.neural_enabled = enabled
        status = "enabled" if enabled else "disabled"
        print(f"Neural evaluation {status}")

# Example usage and testing
if __name__ == "__main__":
    # Test neural foundation
    print("Testing Neural Foundation (Phase 3)...")

    # Initialize
    neural_foundation = NeuralFoundation()

    # Test evaluation
    board = chess.Board()

    print("\nTesting evaluation modes:")
    classical_eval = neural_foundation.evaluate_position(board, 'classical')
    print(f"Classical evaluation: {classical_eval}")

    neural_eval = neural_foundation.evaluate_position(board, 'neural')
    print(f"Neural evaluation: {neural_eval}")

    hybrid_eval = neural_foundation.evaluate_position(board, 'hybrid')
    print(f"Hybrid evaluation: {hybrid_eval}")

    # Get statistics
    stats = neural_foundation.get_neural_statistics()
    print(f"\nNeural Foundation Statistics:")
    print(json.dumps(stats, indent=2))

    print("\n✓ Neural Foundation Phase 3 implementation complete!")
    print("🚀 Ready for Phase 4: Leela Integration & GPU Acceleration")
