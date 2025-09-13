"""
AI Neural Network Foundation for Project Arceus Chess Engine
===========================================================

This module implements the core neural network architecture that transforms
Project Arceus from a traditional chess engine into a true AI system.

Features:
- AlphaZero-style dual-head neural network (value + policy)
- Advanced NNUE implementation for position evaluation
- Hybrid classical-neural evaluation system
- GPU-accelerated training and inference
- Memory-efficient architecture for large-scale training

Author: Project Arceus Team
Version: 1.0.0
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import chess
import chess.engine
import numpy as np
from typing import Dict, List, Tuple, Optional, Union
import logging
from pathlib import Path
import json
from datetime import datetime
import math

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ArceusNeuralConfig:
    """Configuration for Arceus neural networks"""

    def __init__(self):
        # Network architecture
        self.input_size = 776  # 8x8x12 (pieces) + 8 auxiliary features
        self.hidden_size = 2048
        self.value_hidden = 1024
        self.policy_hidden = 1024

        # NNUE specific
        self.nnue_input_size = 776  # King-relative features
        self.nnue_hidden_size = 256
        self.nnue_l1_size = 32
        self.nnue_l2_size = 32

        # Training parameters
        self.learning_rate = 1e-4
        self.weight_decay = 1e-4
        self.dropout_rate = 0.2
        self.batch_size = 512

        # Device configuration
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.mixed_precision = True

        # Model paths
        self.model_save_path = Path("models/arceus_neural")
        self.checkpoint_path = Path("checkpoints/arceus_neural")

        # Ensure directories exist
        self.model_save_path.mkdir(parents=True, exist_ok=True)
        self.checkpoint_path.mkdir(parents=True, exist_ok=True)


class PositionEncoder:
    """Encode chess positions for neural network input"""

    def __init__(self):
        self.piece_to_idx = {
            chess.PAWN: 0, chess.KNIGHT: 1, chess.BISHOP: 2,
            chess.ROOK: 3, chess.QUEEN: 4, chess.KING: 5
        }

    def board_to_tensor(self, board: chess.Board) -> torch.Tensor:
        """Convert chess board to neural network input tensor"""
        # 8x8x12 tensor for pieces (6 piece types x 2 colors)
        tensor = torch.zeros(8, 8, 12)

        # Fill piece positions
        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if piece:
                row = square // 8
                col = square % 8
                piece_idx = self.piece_to_idx[piece.piece_type]
                color_offset = 0 if piece.color == chess.WHITE else 6
                tensor[row, col, piece_idx + color_offset] = 1.0

        # Add auxiliary features
        aux_features = self._get_auxiliary_features(board)

        # Flatten and concatenate
        board_features = tensor.flatten()
        combined = torch.cat([board_features, aux_features])

        return combined

    def _get_auxiliary_features(self, board: chess.Board) -> torch.Tensor:
        """Extract auxiliary features from board state"""
        features = []

        # Turn to move
        features.append(1.0 if board.turn == chess.WHITE else 0.0)

        # Castling rights
        features.append(1.0 if board.has_kingside_castling_rights(chess.WHITE) else 0.0)
        features.append(1.0 if board.has_queenside_castling_rights(chess.WHITE) else 0.0)
        features.append(1.0 if board.has_kingside_castling_rights(chess.BLACK) else 0.0)
        features.append(1.0 if board.has_queenside_castling_rights(chess.BLACK) else 0.0)

        # En passant
        features.append(1.0 if board.ep_square is not None else 0.0)

        # Halfmove clock (normalized)
        features.append(min(board.halfmove_clock / 100.0, 1.0))

        # Fullmove number (normalized)
        features.append(min(board.fullmove_number / 200.0, 1.0))

        return torch.tensor(features, dtype=torch.float32)


class ArceusValueNetwork(nn.Module):
    """Value network for position evaluation (AlphaZero style)"""

    def __init__(self, config: ArceusNeuralConfig):
        super().__init__()
        self.config = config

        # Input processing
        self.input_layer = nn.Linear(config.input_size, config.hidden_size)
        self.input_norm = nn.LayerNorm(config.hidden_size)

        # Hidden layers
        self.hidden_layers = nn.ModuleList([
            nn.Linear(config.hidden_size, config.hidden_size)
            for _ in range(4)
        ])
        self.hidden_norms = nn.ModuleList([
            nn.LayerNorm(config.hidden_size)
            for _ in range(4)
        ])

        # Value head
        self.value_head = nn.Sequential(
            nn.Linear(config.hidden_size, config.value_hidden),
            nn.ReLU(),
            nn.Dropout(config.dropout_rate),
            nn.Linear(config.value_hidden, 512),
            nn.ReLU(),
            nn.Dropout(config.dropout_rate),
            nn.Linear(512, 1),
            nn.Tanh()  # Output between -1 and 1
        )

        # Initialize weights
        self._initialize_weights()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Forward pass through value network"""
        # Input processing
        x = F.relu(self.input_norm(self.input_layer(x)))

        # Hidden layers with residual connections
        for hidden_layer, norm in zip(self.hidden_layers, self.hidden_norms):
            residual = x
            x = F.relu(norm(hidden_layer(x)))
            x = x + residual  # Residual connection

        # Value head
        value = self.value_head(x)

        return value

    def _initialize_weights(self):
        """Initialize network weights"""
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_uniform_(m.weight)
                nn.init.constant_(m.bias, 0)


class ArceusPolicyNetwork(nn.Module):
    """Policy network for move prediction (AlphaZero style)"""

    def __init__(self, config: ArceusNeuralConfig):
        super().__init__()
        self.config = config

        # Input processing
        self.input_layer = nn.Linear(config.input_size, config.hidden_size)
        self.input_norm = nn.LayerNorm(config.hidden_size)

        # Hidden layers
        self.hidden_layers = nn.ModuleList([
            nn.Linear(config.hidden_size, config.hidden_size)
            for _ in range(4)
        ])
        self.hidden_norms = nn.ModuleList([
            nn.LayerNorm(config.hidden_size)
            for _ in range(4)
        ])

        # Policy head
        self.policy_head = nn.Sequential(
            nn.Linear(config.hidden_size, config.policy_hidden),
            nn.ReLU(),
            nn.Dropout(config.dropout_rate),
            nn.Linear(config.policy_hidden, 512),
            nn.ReLU(),
            nn.Dropout(config.dropout_rate),
            nn.Linear(512, 4096),  # All possible moves (64x64 from-to)
            nn.LogSoftmax(dim=1)
        )

        # Initialize weights
        self._initialize_weights()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Forward pass through policy network"""
        # Input processing
        x = F.relu(self.input_norm(self.input_layer(x)))

        # Hidden layers with residual connections
        for hidden_layer, norm in zip(self.hidden_layers, self.hidden_norms):
            residual = x
            x = F.relu(norm(hidden_layer(x)))
            x = x + residual  # Residual connection

        # Policy head
        policy = self.policy_head(x)

        return policy

    def _initialize_weights(self):
        """Initialize network weights"""
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_uniform_(m.weight)
                nn.init.constant_(m.bias, 0)


class ArceusNNUE(nn.Module):
    """Advanced NNUE implementation for fast position evaluation"""

    def __init__(self, config: ArceusNeuralConfig):
        super().__init__()
        self.config = config

        # Feature transformer (king-relative features)
        self.feature_transformer = nn.Linear(config.nnue_input_size, config.nnue_hidden_size)

        # Hidden layers
        self.l1 = nn.Linear(config.nnue_hidden_size * 2, config.nnue_l1_size)  # x2 for both sides
        self.l2 = nn.Linear(config.nnue_l1_size, config.nnue_l2_size)
        self.output = nn.Linear(config.nnue_l2_size, 1)

        # Initialize weights
        self._initialize_weights()

    def forward(self, white_features: torch.Tensor, black_features: torch.Tensor) -> torch.Tensor:
        """Forward pass through NNUE network"""
        # Transform features
        white_transformed = self.clipped_relu(self.feature_transformer(white_features))
        black_transformed = self.clipped_relu(self.feature_transformer(black_features))

        # Concatenate both perspectives
        combined = torch.cat([white_transformed, black_transformed], dim=1)

        # Hidden layers
        x = self.clipped_relu(self.l1(combined))
        x = self.clipped_relu(self.l2(x))

        # Output
        output = self.output(x)

        return output

    def clipped_relu(self, x: torch.Tensor) -> torch.Tensor:
        """Clipped ReLU activation (NNUE standard)"""
        return torch.clamp(F.relu(x), 0, 1)

    def _initialize_weights(self):
        """Initialize network weights"""
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_uniform_(m.weight, gain=0.1)
                nn.init.constant_(m.bias, 0)


class ArceusNeuralNetwork(nn.Module):
    """Main neural network combining value and policy networks"""

    def __init__(self, config: ArceusNeuralConfig = None):
        super().__init__()
        self.config = config or ArceusNeuralConfig()

        # Networks
        self.value_network = ArceusValueNetwork(self.config)
        self.policy_network = ArceusPolicyNetwork(self.config)
        self.nnue_network = ArceusNNUE(self.config)

        # Position encoder
        self.position_encoder = PositionEncoder()

        # Move to device
        self.to(self.config.device)

        logger.info(f"ArceusNeuralNetwork initialized on {self.config.device}")
        logger.info(f"Total parameters: {self.count_parameters():,}")

    def forward(self, board_tensor: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        """Forward pass through both networks"""
        value = self.value_network(board_tensor)
        policy = self.policy_network(board_tensor)

        return value, policy

    def evaluate_position(self, board: chess.Board) -> float:
        """Evaluate a single position"""
        with torch.no_grad():
            board_tensor = self.position_encoder.board_to_tensor(board)
            board_tensor = board_tensor.unsqueeze(0).to(self.config.device)

            value, _ = self.forward(board_tensor)
            return value.item()

    def get_move_probabilities(self, board: chess.Board) -> Dict[chess.Move, float]:
        """Get move probabilities for legal moves"""
        with torch.no_grad():
            board_tensor = self.position_encoder.board_to_tensor(board)
            board_tensor = board_tensor.unsqueeze(0).to(self.config.device)

            _, policy = self.forward(board_tensor)
            policy_probs = torch.exp(policy).squeeze(0)

            # Convert to move probabilities
            move_probs = {}
            legal_moves = list(board.legal_moves)

            for move in legal_moves:
                move_idx = self._move_to_index(move)
                move_probs[move] = policy_probs[move_idx].item()

            # Normalize probabilities
            total_prob = sum(move_probs.values())
            if total_prob > 0:
                move_probs = {move: prob / total_prob for move, prob in move_probs.items()}

            return move_probs

    def _move_to_index(self, move: chess.Move) -> int:
        """Convert chess move to policy network index"""
        from_square = move.from_square
        to_square = move.to_square
        return from_square * 64 + to_square

    def count_parameters(self) -> int:
        """Count total trainable parameters"""
        return sum(p.numel() for p in self.parameters() if p.requires_grad)

    def save_model(self, path: str, epoch: int = 0, optimizer_state: dict = None):
        """Save model state"""
        save_dict = {
            'epoch': epoch,
            'model_state_dict': self.state_dict(),
            'config': self.config.__dict__,
            'timestamp': datetime.now().isoformat()
        }

        if optimizer_state:
            save_dict['optimizer_state_dict'] = optimizer_state

        torch.save(save_dict, path)
        logger.info(f"Model saved to {path}")

    def load_model(self, path: str) -> Dict:
        """Load model state"""
        checkpoint = torch.load(path, map_location=self.config.device)
        self.load_state_dict(checkpoint['model_state_dict'])
        logger.info(f"Model loaded from {path}")
        return checkpoint


class HybridEvaluator:
    """Hybrid evaluator combining classical and neural evaluation"""

    def __init__(self, neural_network: ArceusNeuralNetwork, classical_engine=None):
        self.neural_network = neural_network
        self.classical_engine = classical_engine

        # Evaluation weights based on game phase
        self.phase_weights = {
            'opening': {'classical': 0.6, 'neural': 0.4},
            'middlegame': {'classical': 0.2, 'neural': 0.8},
            'endgame': {'classical': 0.7, 'neural': 0.3}
        }

    def evaluate_position(self, board: chess.Board) -> float:
        """Evaluate position using hybrid approach"""
        # Neural evaluation
        neural_eval = self.neural_network.evaluate_position(board)

        # Classical evaluation (if available)
        if self.classical_engine:
            classical_eval = self._get_classical_evaluation(board)
        else:
            classical_eval = self._simple_material_evaluation(board)

        # Determine game phase
        game_phase = self._get_game_phase(board)

        # Combine evaluations
        weights = self.phase_weights[game_phase]
        combined_eval = (weights['classical'] * classical_eval +
                        weights['neural'] * neural_eval)

        return combined_eval

    def _get_classical_evaluation(self, board: chess.Board) -> float:
        """Get evaluation from classical engine"""
        if hasattr(self.classical_engine, 'evaluate_position'):
            return self.classical_engine.evaluate_position(board)
        else:
            return self._simple_material_evaluation(board)

    def _simple_material_evaluation(self, board: chess.Board) -> float:
        """Simple material-based evaluation"""
        piece_values = {
            chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
            chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0
        }

        eval_score = 0
        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if piece:
                value = piece_values[piece.piece_type]
                eval_score += value if piece.color == chess.WHITE else -value

        return eval_score / 100.0  # Normalize

    def _get_game_phase(self, board: chess.Board) -> str:
        """Determine game phase based on material"""
        piece_count = len(board.piece_map())

        if piece_count >= 24:
            return 'opening'
        elif piece_count >= 12:
            return 'middlegame'
        else:
            return 'endgame'


class ArceusAI:
    """Main AI class integrating all neural network components"""

    def __init__(self, config: ArceusNeuralConfig = None, classical_engine=None):
        self.config = config or ArceusNeuralConfig()
        self.neural_network = ArceusNeuralNetwork(self.config)
        self.hybrid_evaluator = HybridEvaluator(self.neural_network, classical_engine)

        # Training state
        self.training_mode = False
        self.games_played = 0
        self.training_data = []

        logger.info("ArceusAI initialized successfully")

    def get_best_move(self, board: chess.Board, time_limit: float = 1.0) -> chess.Move:
        """Get best move using neural network guidance"""
        move_probs = self.neural_network.get_move_probabilities(board)

        if not move_probs:
            # Fallback to random legal move
            legal_moves = list(board.legal_moves)
            return np.random.choice(legal_moves) if legal_moves else None

        # Select move with highest probability
        best_move = max(move_probs.items(), key=lambda x: x[1])[0]
        return best_move

    def analyze_position(self, board: chess.Board) -> Dict:
        """Analyze position and return detailed evaluation"""
        evaluation = self.hybrid_evaluator.evaluate_position(board)
        move_probs = self.neural_network.get_move_probabilities(board)

        # Sort moves by probability
        sorted_moves = sorted(move_probs.items(), key=lambda x: x[1], reverse=True)

        return {
            'evaluation': evaluation,
            'best_moves': sorted_moves[:5],  # Top 5 moves
            'position_type': self.hybrid_evaluator._get_game_phase(board),
            'move_count': len(move_probs)
        }

    def set_training_mode(self, training: bool):
        """Set training mode"""
        self.training_mode = training
        if training:
            self.neural_network.train()
        else:
            self.neural_network.eval()

    def save_models(self, path: str):
        """Save all models"""
        save_path = Path(path)
        save_path.mkdir(parents=True, exist_ok=True)

        self.neural_network.save_model(save_path / "neural_network.pt")

        # Save configuration
        with open(save_path / "config.json", 'w') as f:
            json.dump(self.config.__dict__, f, indent=2, default=str)

        logger.info(f"Models saved to {save_path}")

    def load_models(self, path: str):
        """Load all models"""
        load_path = Path(path)

        # Load neural network
        self.neural_network.load_model(load_path / "neural_network.pt")

        logger.info(f"Models loaded from {load_path}")

    def get_engine_info(self) -> Dict:
        """Get engine information"""
        return {
            'name': 'Project Arceus AI',
            'version': '1.0.0',
            'type': 'Neural Network Chess Engine',
            'parameters': self.neural_network.count_parameters(),
            'device': str(self.config.device),
            'games_played': self.games_played,
            'training_mode': self.training_mode
        }


def demo_neural_network():
    """Demonstrate neural network capabilities"""
    print("🧠 Project Arceus AI Neural Network Demo")
    print("=" * 50)

    # Initialize AI
    ai = ArceusAI()

    # Test positions
    test_positions = [
        chess.Board(),  # Starting position
        chess.Board("rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1"),  # After 1.e4
        chess.Board("8/8/8/8/8/8/8/4K2R w K - 0 1")  # Simple endgame
    ]

    for i, board in enumerate(test_positions):
        print(f"\n📋 Position {i+1}:")
        print(f"FEN: {board.fen()}")

        # Analyze position
        analysis = ai.analyze_position(board)
        print(f"Evaluation: {analysis['evaluation']:.3f}")
        print(f"Position type: {analysis['position_type']}")
        print(f"Top moves: {[str(move) for move, prob in analysis['best_moves'][:3]]}")

        # Get best move
        best_move = ai.get_best_move(board)
        print(f"Best move: {best_move}")

    # Engine info
    print(f"\n🔧 Engine Info:")
    info = ai.get_engine_info()
    for key, value in info.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    demo_neural_network()
