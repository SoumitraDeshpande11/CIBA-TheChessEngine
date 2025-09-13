"""
🚀 PROJECT ARCEUS - PHASE 5: COMPLETE ALPHAZERO NEURAL NETWORK
═══════════════════════════════════════════════════════════════

Complete AlphaZero neural network implementation with ResNet architecture
Integrates with MCTS for self-play learning and position evaluation

Features:
- Deep residual network architecture
- Policy and value heads
- Efficient position encoding
- GPU acceleration support
- Integration with existing hybrid evaluation system

Author: Project Arceus Development Team
Phase: 5 of 8 (MCTS + AlphaZero Learning)
Target ELO: ~3200
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import chess
import numpy as np
from typing import List, Tuple, Dict, Optional
import math

class ResBlock(nn.Module):
    """Residual block for AlphaZero neural network"""
    def __init__(self, channels: int):
        super().__init__()
        self.conv1 = nn.Conv2d(channels, channels, 3, padding=1, bias=False)
        self.bn1 = nn.BatchNorm2d(channels)
        self.conv2 = nn.Conv2d(channels, channels, 3, padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(channels)

    def forward(self, x):
        residual = x
        x = F.relu(self.bn1(self.conv1(x)))
        x = self.bn2(self.conv2(x))
        x += residual
        return F.relu(x)

class CIBAZeroNet(nn.Module):
    """Complete AlphaZero neural network for Project Arceus"""

    def __init__(self, input_channels: int = 119, hidden_channels: int = 256,
                 num_blocks: int = 19, policy_size: int = 4096):
        super().__init__()

        # Input convolution
        self.conv_input = nn.Conv2d(input_channels, hidden_channels, 3, padding=1, bias=False)
        self.bn_input = nn.BatchNorm2d(hidden_channels)

        # Residual tower (like AlphaZero)
        self.residual_blocks = nn.ModuleList([
            ResBlock(hidden_channels) for _ in range(num_blocks)
        ])

        # Policy head
        self.policy_conv = nn.Conv2d(hidden_channels, 32, 1, bias=False)
        self.policy_bn = nn.BatchNorm2d(32)
        self.policy_fc = nn.Linear(32 * 8 * 8, policy_size)

        # Value head
        self.value_conv = nn.Conv2d(hidden_channels, 1, 1, bias=False)
        self.value_bn = nn.BatchNorm2d(1)
        self.value_fc1 = nn.Linear(8 * 8, 256)
        self.value_fc2 = nn.Linear(256, 1)

        # Initialize weights
        self.apply(self._init_weights)

    def _init_weights(self, module):
        """Initialize network weights"""
        if isinstance(module, nn.Conv2d):
            nn.init.kaiming_normal_(module.weight, mode='fan_out', nonlinearity='relu')
        elif isinstance(module, nn.BatchNorm2d):
            nn.init.constant_(module.weight, 1)
            nn.init.constant_(module.bias, 0)
        elif isinstance(module, nn.Linear):
            nn.init.normal_(module.weight, 0, 0.01)
            nn.init.constant_(module.bias, 0)

    def forward(self, x):
        """Forward pass through the network"""
        # Input convolution
        x = F.relu(self.bn_input(self.conv_input(x)))

        # Residual tower
        for block in self.residual_blocks:
            x = block(x)

        # Policy head
        policy = F.relu(self.policy_bn(self.policy_conv(x)))
        policy = policy.view(policy.size(0), -1)  # Flatten
        policy = self.policy_fc(policy)
        policy = F.log_softmax(policy, dim=1)

        # Value head
        value = F.relu(self.value_bn(self.value_conv(x)))
        value = value.view(value.size(0), -1)  # Flatten
        value = F.relu(self.value_fc1(value))
        value = torch.tanh(self.value_fc2(value))

        return policy, value

class ChessPositionEncoder:
    """Encode chess positions for neural network input"""

    def __init__(self):
        self.piece_to_index = {
            chess.PAWN: 0, chess.KNIGHT: 1, chess.BISHOP: 2,
            chess.ROOK: 3, chess.QUEEN: 4, chess.KING: 5
        }

    def board_to_tensor(self, board: chess.Board, history: List[chess.Board] = None) -> torch.Tensor:
        """Convert chess board to neural network input tensor"""
        # 119 channels total:
        # - 12 channels for current position (6 pieces x 2 colors)
        # - 96 channels for 8 historical positions (12 channels each)
        # - 7 channels for metadata (castling, en passant, turn, etc.)
        # - 4 channels for repetition counts

        tensor = torch.zeros(119, 8, 8)

        # Current position (12 channels)
        self._encode_position(board, tensor, 0)

        # Historical positions (96 channels)
        if history:
            for i, hist_board in enumerate(history[-8:]):  # Last 8 positions
                start_channel = 12 + i * 12
                self._encode_position(hist_board, tensor, start_channel)
        else:
            # If no history, repeat current position
            for i in range(8):
                start_channel = 12 + i * 12
                self._encode_position(board, tensor, start_channel)

        # Metadata channels (7 channels starting at index 108)
        self._encode_metadata(board, tensor, 108)

        # Repetition channels (4 channels starting at index 115)
        self._encode_repetitions(board, tensor, 115, history)

        return tensor.unsqueeze(0)  # Add batch dimension

    def _encode_position(self, board: chess.Board, tensor: torch.Tensor, start_channel: int):
        """Encode a single board position into tensor channels"""
        for square, piece in board.piece_map().items():
            row, col = divmod(square, 8)
            piece_idx = self.piece_to_index[piece.piece_type]

            if piece.color == chess.WHITE:
                channel = start_channel + piece_idx
            else:
                channel = start_channel + piece_idx + 6

            tensor[channel, row, col] = 1.0

    def _encode_metadata(self, board: chess.Board, tensor: torch.Tensor, start_channel: int):
        """Encode metadata (castling rights, en passant, etc.)"""
        # Castling rights (4 channels)
        tensor[start_channel, :, :] = 1.0 if board.has_kingside_castling_rights(chess.WHITE) else 0.0
        tensor[start_channel + 1, :, :] = 1.0 if board.has_queenside_castling_rights(chess.WHITE) else 0.0
        tensor[start_channel + 2, :, :] = 1.0 if board.has_kingside_castling_rights(chess.BLACK) else 0.0
        tensor[start_channel + 3, :, :] = 1.0 if board.has_queenside_castling_rights(chess.BLACK) else 0.0

        # En passant square (1 channel)
        if board.ep_square is not None:
            row, col = divmod(board.ep_square, 8)
            tensor[start_channel + 4, row, col] = 1.0

        # Side to move (1 channel)
        tensor[start_channel + 5, :, :] = 1.0 if board.turn == chess.WHITE else 0.0

        # Move count (1 channel, normalized)
        move_count = min(board.fullmove_number / 100.0, 1.0)
        tensor[start_channel + 6, :, :] = move_count

    def _encode_repetitions(self, board: chess.Board, tensor: torch.Tensor,
                          start_channel: int, history: List[chess.Board] = None):
        """Encode position repetition information"""
        if not history:
            return

        current_fen = board.fen().split(' ')[0]  # Just position part

        # Count repetitions in history
        repetitions = 0
        for hist_board in history:
            hist_fen = hist_board.fen().split(' ')[0]
            if hist_fen == current_fen:
                repetitions += 1

        # Encode repetition count (up to 3)
        for i in range(min(repetitions, 4)):
            if i < 4:
                tensor[start_channel + i, :, :] = 1.0

class MoveEncoder:
    """Encode chess moves for neural network policy output"""

    def __init__(self):
        self.move_to_index = {}
        self.index_to_move = {}
        self._build_move_mapping()

    def _build_move_mapping(self):
        """Build mapping between moves and policy indices"""
        index = 0

        # Normal moves (64 * 64 = 4096 possibilities)
        for from_square in range(64):
            for to_square in range(64):
                if from_square != to_square:
                    move_str = f"{chess.square_name(from_square)}{chess.square_name(to_square)}"
                    self.move_to_index[move_str] = index
                    self.index_to_move[index] = move_str
                    index += 1

        # Promotions (under-promotions)
        for from_square in range(48, 56):  # 7th rank for white
            for to_square in range(56, 64):  # 8th rank
                for promotion in ['n', 'b', 'r']:  # Knight, Bishop, Rook
                    move_str = f"{chess.square_name(from_square)}{chess.square_name(to_square)}{promotion}"
                    if index < 4096:
                        self.move_to_index[move_str] = index
                        self.index_to_move[index] = move_str
                        index += 1

        # Black promotions
        for from_square in range(8, 16):  # 2nd rank for black
            for to_square in range(0, 8):   # 1st rank
                for promotion in ['n', 'b', 'r']:
                    move_str = f"{chess.square_name(from_square)}{chess.square_name(to_square)}{promotion}"
                    if index < 4096:
                        self.move_to_index[move_str] = index
                        self.index_to_move[index] = move_str
                        index += 1

    def move_to_policy_index(self, move: chess.Move) -> int:
        """Convert move to policy network index"""
        move_str = str(move)
        return self.move_to_index.get(move_str, 0)  # Default to 0 if not found

    def policy_to_move_probs(self, policy_output: torch.Tensor,
                           legal_moves: List[chess.Move]) -> Dict[chess.Move, float]:
        """Convert policy network output to move probabilities"""
        policy_probs = F.softmax(policy_output, dim=0).cpu().numpy()

        move_probs = {}
        total_prob = 0.0

        for move in legal_moves:
            index = self.move_to_policy_index(move)
            prob = policy_probs[index]
            move_probs[move] = prob
            total_prob += prob

        # Normalize probabilities
        if total_prob > 0:
            move_probs = {move: prob / total_prob for move, prob in move_probs.items()}
        else:
            # Uniform distribution if no valid probabilities
            uniform_prob = 1.0 / len(legal_moves)
            move_probs = {move: uniform_prob for move in legal_moves}

        return move_probs

class AlphaZeroEvaluator:
    """Evaluator using AlphaZero neural network"""

    def __init__(self, model_path: str = None):
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.net = CIBAZeroNet()
        self.net.to(self.device)

        self.encoder = ChessPositionEncoder()
        self.move_encoder = MoveEncoder()

        # Load pre-trained model if available
        if model_path:
            try:
                self.net.load_state_dict(torch.load(model_path, map_location=self.device))
                self.net.eval()
                print(f"✅ Loaded AlphaZero model from {model_path}")
            except Exception as e:
                print(f"⚠️  Could not load model: {e}")

        # Statistics
        self.evaluations = 0
        self.total_time = 0.0

    def evaluate(self, board: chess.Board, history: List[chess.Board] = None) -> Tuple[float, Dict[chess.Move, float]]:
        """Evaluate position using AlphaZero neural network"""
        import time
        start_time = time.time()

        try:
            with torch.no_grad():
                # Encode position
                input_tensor = self.encoder.board_to_tensor(board, history)
                input_tensor = input_tensor.to(self.device)

                # Forward pass
                policy_logits, value = self.net(input_tensor)

                # Extract results
                value = value.cpu().item()

                # Convert policy to move probabilities
                legal_moves = list(board.legal_moves)
                if legal_moves:
                    move_probs = self.move_encoder.policy_to_move_probs(
                        policy_logits[0], legal_moves
                    )
                else:
                    move_probs = {}

                # Update statistics
                self.evaluations += 1
                self.total_time += time.time() - start_time

                return value, move_probs

        except Exception as e:
            print(f"⚠️  AlphaZero evaluation failed: {e}")
            # Fallback evaluation
            return 0.0, {}

    def get_statistics(self) -> Dict[str, float]:
        """Get evaluation statistics"""
        if self.evaluations == 0:
            return {'evaluations': 0, 'avg_time': 0.0, 'evals_per_second': 0.0}

        avg_time = self.total_time / self.evaluations
        evals_per_second = self.evaluations / max(self.total_time, 0.001)

        return {
            'evaluations': self.evaluations,
            'avg_time': avg_time,
            'evals_per_second': evals_per_second,
            'device': str(self.device)
        }

def create_alphazero_model() -> CIBAZeroNet:
    """Create a new AlphaZero model"""
    model = CIBAZeroNet()

    # Initialize with Xavier/Glorot initialization for better training
    def init_weights(m):
        if isinstance(m, nn.Conv2d):
            nn.init.xavier_uniform_(m.weight)
        elif isinstance(m, nn.Linear):
            nn.init.xavier_uniform_(m.weight)
            nn.init.zeros_(m.bias)

    model.apply(init_weights)
    return model

def demo_alphazero_network():
    """Demonstrate AlphaZero network functionality"""
    print("🚀 PROJECT ARCEUS - ALPHAZERO NEURAL NETWORK DEMO")
    print("=" * 60)

    # Create network
    net = CIBAZeroNet()
    total_params = sum(p.numel() for p in net.parameters())
    print(f"📊 Network created with {total_params:,} parameters")

    # Test encoding
    encoder = ChessPositionEncoder()
    board = chess.Board()

    print("🔍 Testing position encoding...")
    tensor = encoder.board_to_tensor(board)
    print(f"  Input tensor shape: {tensor.shape}")

    # Test forward pass
    print("🧠 Testing forward pass...")
    with torch.no_grad():
        policy, value = net(tensor)
        print(f"  Policy shape: {policy.shape}")
        print(f"  Value shape: {value.shape}")
        print(f"  Value: {value.item():.3f}")

    # Test evaluator
    print("⚡ Testing evaluator...")
    evaluator = AlphaZeroEvaluator()
    eval_value, move_probs = evaluator.evaluate(board)

    print(f"  Position value: {eval_value:.3f}")
    print(f"  Move probabilities: {len(move_probs)} legal moves")

    stats = evaluator.get_statistics()
    print(f"  Evaluation time: {stats['avg_time']:.3f}s")
    print(f"  Device: {stats['device']}")

    print("✅ AlphaZero network demonstration completed")

if __name__ == "__main__":
    demo_alphazero_network()
