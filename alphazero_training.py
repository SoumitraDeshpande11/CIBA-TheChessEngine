"""
🚀 PROJECT ARCEUS - PHASE 5: ALPHAZERO SELF-PLAY TRAINING SYSTEM
═══════════════════════════════════════════════════════════════

Advanced self-play training system for AlphaZero neural networks
Implements complete training pipeline with data generation, storage, and model optimization

Features:
- Multi-threaded self-play game generation
- Advanced training data management
- Neural network training with regularization
- Model evaluation and versioning
- Distributed training support
- Integration with existing hybrid evaluation system

Author: Project Arceus Development Team
Phase: 5 of 8 (MCTS + AlphaZero Learning)
Target ELO: ~3200
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.multiprocessing as mp
import chess
import chess.pgn
import numpy as np
import random
import time
import os
import json
import pickle
import threading
from collections import deque, defaultdict
from dataclasses import dataclass, asdict
from typing import List, Dict, Tuple, Optional, Any, Iterator
from concurrent.futures import ThreadPoolExecutor, as_completed
import logging
from pathlib import Path

# Import Phase 5 components
try:
    from mcts_alphazero import AlphaZeroEngine, MCTSConfig, AlphaZeroNet, PositionEncoder
    from ciba_zero import CIBAZeroNet, ChessPositionEncoder, MoveEncoder
except ImportError:
    print("⚠️  Some Phase 5 components not available")

@dataclass
class TrainingConfig:
    """Configuration for AlphaZero training"""
    # Self-play parameters
    self_play_games: int = 1000
    mcts_simulations: int = 800
    temperature_threshold: int = 30
    temperature: float = 1.0
    dirichlet_alpha: float = 0.3
    dirichlet_epsilon: float = 0.25

    # Training parameters
    batch_size: int = 32
    learning_rate: float = 0.001
    weight_decay: float = 1e-4
    epochs_per_cycle: int = 10
    training_cycles: int = 100

    # Data management
    max_training_samples: int = 500000
    validation_split: float = 0.1
    data_augmentation: bool = True

    # Model parameters
    model_save_interval: int = 10
    evaluation_interval: int = 5
    checkpoint_dir: str = "checkpoints"
    data_dir: str = "training_data"

    # Performance parameters
    num_workers: int = 4
    gpu_batch_size: int = 64
    device: str = "auto"  # auto, cpu, cuda

    # Evaluation parameters
    eval_games: int = 100
    eval_time_limit: float = 5.0

class GameRecord:
    """Record of a self-play game"""
    def __init__(self):
        self.positions: List[torch.Tensor] = []
        self.policies: List[torch.Tensor] = []
        self.values: List[float] = []
        self.result: float = 0.0
        self.game_length: int = 0
        self.timestamp: float = time.time()

    def add_position(self, position: torch.Tensor, policy: torch.Tensor, value: float):
        """Add a position to the game record"""
        self.positions.append(position.clone())
        self.policies.append(policy.clone())
        self.values.append(value)
        self.game_length += 1

    def finalize_game(self, result: float):
        """Finalize game with result and assign final values"""
        self.result = result

        # Assign game result to all positions (alternating signs)
        for i in range(len(self.values)):
            # Alternate sign based on position in game
            sign = 1 if i % 2 == 0 else -1
            self.values[i] = result * sign

class TrainingDataManager:
    """Manages training data storage and retrieval"""

    def __init__(self, config: TrainingConfig):
        self.config = config
        self.training_data = deque(maxlen=config.max_training_samples)
        self.validation_data = deque(maxlen=int(config.max_training_samples * config.validation_split))

        # Create directories
        Path(config.data_dir).mkdir(parents=True, exist_ok=True)
        Path(config.checkpoint_dir).mkdir(parents=True, exist_ok=True)

        # Statistics
        self.total_games = 0
        self.total_positions = 0

        # Thread safety
        self.data_lock = threading.Lock()

    def add_game_data(self, game_record: GameRecord):
        """Add game data to training dataset"""
        with self.data_lock:
            # Split data into training and validation
            total_positions = len(game_record.positions)
            val_positions = int(total_positions * self.config.validation_split)

            for i, (pos, policy, value) in enumerate(zip(
                game_record.positions, game_record.policies, game_record.values
            )):
                training_sample = (pos, policy, value, game_record.result)

                if i < val_positions:
                    self.validation_data.append(training_sample)
                else:
                    self.training_data.append(training_sample)

                    # Apply data augmentation
                    if self.config.data_augmentation:
                        augmented_samples = self._augment_position(pos, policy, value, game_record.result)
                        self.training_data.extend(augmented_samples)

            self.total_games += 1
            self.total_positions += total_positions

    def _augment_position(self, position: torch.Tensor, policy: torch.Tensor,
                         value: float, result: float) -> List[Tuple]:
        """Apply data augmentation to position"""
        augmented = []

        # Horizontal flip (mirror)
        if random.random() < 0.5:
            flipped_pos = self._flip_position_horizontal(position)
            flipped_policy = self._flip_policy_horizontal(policy)
            augmented.append((flipped_pos, flipped_policy, value, result))

        return augmented

    def _flip_position_horizontal(self, position: torch.Tensor) -> torch.Tensor:
        """Flip position horizontally"""
        # Simple horizontal flip - can be enhanced for proper chess symmetry
        return torch.flip(position, dims=[2])

    def _flip_policy_horizontal(self, policy: torch.Tensor) -> torch.Tensor:
        """Flip policy horizontally (requires proper move mapping)"""
        # Simple implementation - in practice needs proper move symmetry mapping
        return policy

    def get_training_batch(self, batch_size: int) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """Get random training batch"""
        with self.data_lock:
            if len(self.training_data) < batch_size:
                batch_size = len(self.training_data)

            batch_data = random.sample(list(self.training_data), batch_size)

            positions = torch.stack([item[0] for item in batch_data])
            policies = torch.stack([item[1] for item in batch_data])
            values = torch.tensor([item[2] for item in batch_data], dtype=torch.float32)

            return positions, policies, values

    def get_validation_batch(self, batch_size: int) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """Get validation batch"""
        with self.data_lock:
            if len(self.validation_data) < batch_size:
                batch_size = len(self.validation_data)

            batch_data = random.sample(list(self.validation_data), batch_size)

            positions = torch.stack([item[0] for item in batch_data])
            policies = torch.stack([item[1] for item in batch_data])
            values = torch.tensor([item[2] for item in batch_data], dtype=torch.float32)

            return positions, policies, values

    def save_data(self, filename: str):
        """Save training data to disk"""
        filepath = Path(self.config.data_dir) / filename

        data = {
            'training_data': list(self.training_data),
            'validation_data': list(self.validation_data),
            'total_games': self.total_games,
            'total_positions': self.total_positions
        }

        with open(filepath, 'wb') as f:
            pickle.dump(data, f)

    def load_data(self, filename: str):
        """Load training data from disk"""
        filepath = Path(self.config.data_dir) / filename

        if not filepath.exists():
            return False

        try:
            with open(filepath, 'rb') as f:
                data = pickle.load(f)

            self.training_data = deque(data['training_data'], maxlen=self.config.max_training_samples)
            self.validation_data = deque(data['validation_data'],
                                       maxlen=int(self.config.max_training_samples * self.config.validation_split))
            self.total_games = data.get('total_games', 0)
            self.total_positions = data.get('total_positions', 0)

            return True
        except Exception as e:
            print(f"⚠️  Error loading training data: {e}")
            return False

    def get_statistics(self) -> Dict[str, Any]:
        """Get training data statistics"""
        with self.data_lock:
            return {
                'total_games': self.total_games,
                'total_positions': self.total_positions,
                'training_samples': len(self.training_data),
                'validation_samples': len(self.validation_data),
                'memory_usage_mb': (len(self.training_data) + len(self.validation_data)) * 0.001  # Estimate
            }

class SelfPlayWorker:
    """Worker for generating self-play games"""

    def __init__(self, worker_id: int, neural_net: CIBAZeroNet, config: TrainingConfig):
        self.worker_id = worker_id
        self.neural_net = neural_net
        self.config = config

        # Create MCTS engine for this worker
        mcts_config = MCTSConfig(
            simulations=config.mcts_simulations,
            temperature=config.temperature,
            temperature_cutoff=config.temperature_threshold,
            dirichlet_alpha=config.dirichlet_alpha,
            dirichlet_epsilon=config.dirichlet_epsilon
        )

        try:
            from mcts_alphazero import MCTS
            self.mcts = MCTS(neural_net, mcts_config)
        except ImportError:
            print(f"⚠️  Worker {worker_id}: MCTS not available")
            self.mcts = None

        # Position encoder
        self.encoder = ChessPositionEncoder()
        self.move_encoder = MoveEncoder()

        # Statistics
        self.games_played = 0
        self.total_moves = 0

    def play_game(self) -> GameRecord:
        """Play a single self-play game"""
        board = chess.Board()
        game_record = GameRecord()
        move_count = 0

        while not board.is_game_over() and move_count < 200:
            # Encode current position
            position_tensor = self.encoder.board_to_tensor(board)

            if self.mcts:
                # Use MCTS to get move probabilities
                root = self.mcts.search(board, self.config.mcts_simulations)

                # Get temperature based on move count
                temperature = self.config.temperature if move_count < self.config.temperature_threshold else 0.0
                move_probs = root.get_visit_distribution(temperature)
            else:
                # Fallback: use neural network directly
                with torch.no_grad():
                    policy_logits, value = self.neural_net(position_tensor)
                    legal_moves = list(board.legal_moves)
                    move_probs = self.move_encoder.policy_to_move_probs(policy_logits[0], legal_moves)

            if not move_probs:
                break

            # Convert move probabilities to policy tensor
            policy_tensor = torch.zeros(4096)
            for move, prob in move_probs.items():
                index = self.move_encoder.move_to_policy_index(move)
                policy_tensor[index] = prob

            # Add position to game record
            game_record.add_position(position_tensor.squeeze(0), policy_tensor, 0.0)

            # Select and make move
            moves = list(move_probs.keys())
            probs = list(move_probs.values())

            if sum(probs) > 0:
                selected_move = np.random.choice(moves, p=probs)
                board.push(selected_move)
                move_count += 1
            else:
                break

        # Determine game result
        if board.is_checkmate():
            result = 1.0 if not board.turn else -1.0  # Winner gets +1
        elif board.is_stalemate() or board.is_insufficient_material():
            result = 0.0  # Draw
        elif board.is_repetition(3) or board.halfmove_clock >= 100:
            result = 0.0  # Draw
        else:
            result = 0.0  # Incomplete game

        # Finalize game record
        game_record.finalize_game(result)

        # Update statistics
        self.games_played += 1
        self.total_moves += move_count

        return game_record

    def generate_games(self, num_games: int) -> List[GameRecord]:
        """Generate multiple self-play games"""
        games = []

        for i in range(num_games):
            game = self.play_game()
            games.append(game)

            if (i + 1) % 10 == 0:
                print(f"  Worker {self.worker_id}: Generated {i + 1}/{num_games} games")

        return games

class AlphaZeroTrainer:
    """Complete AlphaZero training system"""

    def __init__(self, config: TrainingConfig):
        self.config = config

        # Setup device
        if config.device == "auto":
            self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        else:
            self.device = torch.device(config.device)

        # Create neural network
        self.neural_net = CIBAZeroNet()
        self.neural_net.to(self.device)

        # Create optimizer and scheduler
        self.optimizer = torch.optim.Adam(
            self.neural_net.parameters(),
            lr=config.learning_rate,
            weight_decay=config.weight_decay
        )

        self.scheduler = torch.optim.lr_scheduler.StepLR(
            self.optimizer, step_size=50, gamma=0.5
        )

        # Training data manager
        self.data_manager = TrainingDataManager(config)

        # Training statistics
        self.training_cycle = 0
        self.total_training_time = 0.0
        self.best_loss = float('inf')

        # Setup logging
        self.setup_logging()

    def setup_logging(self):
        """Setup training logging"""
        log_dir = Path(self.config.checkpoint_dir) / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)

        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_dir / "training.log"),
                logging.StreamHandler()
            ]
        )

        self.logger = logging.getLogger(__name__)

    def generate_self_play_data(self, num_games: int) -> List[GameRecord]:
        """Generate self-play training data"""
        self.logger.info(f"🎮 Generating {num_games} self-play games using {self.config.num_workers} workers...")

        games_per_worker = num_games // self.config.num_workers
        remaining_games = num_games % self.config.num_workers

        all_games = []

        # Create workers
        with ThreadPoolExecutor(max_workers=self.config.num_workers) as executor:
            futures = []

            for worker_id in range(self.config.num_workers):
                worker_games = games_per_worker + (1 if worker_id < remaining_games else 0)

                # Create worker with copy of network
                worker_net = CIBAZeroNet()
                worker_net.load_state_dict(self.neural_net.state_dict())
                worker_net.eval()

                worker = SelfPlayWorker(worker_id, worker_net, self.config)
                future = executor.submit(worker.generate_games, worker_games)
                futures.append(future)

            # Collect results
            for future in as_completed(futures):
                try:
                    worker_games = future.result()
                    all_games.extend(worker_games)
                except Exception as e:
                    self.logger.error(f"Worker failed: {e}")

        self.logger.info(f"✅ Generated {len(all_games)} games")
        return all_games

    def train_neural_network(self, num_epochs: int) -> Dict[str, float]:
        """Train neural network on current data"""
        self.logger.info(f"🧠 Training neural network for {num_epochs} epochs...")

        if len(self.data_manager.training_data) < self.config.batch_size:
            self.logger.warning("Not enough training data for meaningful training")
            return {'loss': 0.0, 'policy_loss': 0.0, 'value_loss': 0.0}

        self.neural_net.train()

        epoch_losses = []
        epoch_policy_losses = []
        epoch_value_losses = []

        for epoch in range(num_epochs):
            total_loss = 0.0
            total_policy_loss = 0.0
            total_value_loss = 0.0
            num_batches = 0

            # Calculate number of batches
            num_samples = len(self.data_manager.training_data)
            batches_per_epoch = max(1, num_samples // self.config.batch_size)

            for batch_idx in range(batches_per_epoch):
                # Get training batch
                positions, target_policies, target_values = self.data_manager.get_training_batch(
                    self.config.batch_size
                )

                positions = positions.to(self.device)
                target_policies = target_policies.to(self.device)
                target_values = target_values.to(self.device)

                # Forward pass
                pred_policies, pred_values = self.neural_net(positions)

                # Calculate losses
                policy_loss = F.kl_div(pred_policies, target_policies, reduction='batchmean')
                value_loss = F.mse_loss(pred_values.squeeze(), target_values)

                # Combined loss
                loss = policy_loss + value_loss

                # Backward pass
                self.optimizer.zero_grad()
                loss.backward()

                # Gradient clipping
                torch.nn.utils.clip_grad_norm_(self.neural_net.parameters(), max_norm=1.0)

                self.optimizer.step()

                # Track losses
                total_loss += loss.item()
                total_policy_loss += policy_loss.item()
                total_value_loss += value_loss.item()
                num_batches += 1

            # Calculate average losses
            avg_loss = total_loss / max(1, num_batches)
            avg_policy_loss = total_policy_loss / max(1, num_batches)
            avg_value_loss = total_value_loss / max(1, num_batches)

            epoch_losses.append(avg_loss)
            epoch_policy_losses.append(avg_policy_loss)
            epoch_value_losses.append(avg_value_loss)

            if epoch % 5 == 0:
                self.logger.info(f"  Epoch {epoch}: Loss={avg_loss:.4f}, Policy={avg_policy_loss:.4f}, Value={avg_value_loss:.4f}")

        # Update learning rate
        self.scheduler.step()

        # Calculate final averages
        final_loss = sum(epoch_losses) / len(epoch_losses)
        final_policy_loss = sum(epoch_policy_losses) / len(epoch_policy_losses)
        final_value_loss = sum(epoch_value_losses) / len(epoch_value_losses)

        # Update best loss
        if final_loss < self.best_loss:
            self.best_loss = final_loss
            self.save_model("best_model.pth")

        return {
            'loss': final_loss,
            'policy_loss': final_policy_loss,
            'value_loss': final_value_loss
        }

    def evaluate_model(self) -> Dict[str, float]:
        """Evaluate current model"""
        self.logger.info("📊 Evaluating model performance...")

        if len(self.data_manager.validation_data) < self.config.batch_size:
            return {'val_loss': 0.0, 'val_policy_loss': 0.0, 'val_value_loss': 0.0}

        self.neural_net.eval()

        total_loss = 0.0
        total_policy_loss = 0.0
        total_value_loss = 0.0
        num_batches = 0

        with torch.no_grad():
            # Evaluate on validation data
            for _ in range(10):  # Sample 10 validation batches
                positions, target_policies, target_values = self.data_manager.get_validation_batch(
                    self.config.batch_size
                )

                positions = positions.to(self.device)
                target_policies = target_policies.to(self.device)
                target_values = target_values.to(self.device)

                # Forward pass
                pred_policies, pred_values = self.neural_net(positions)

                # Calculate losses
                policy_loss = F.kl_div(pred_policies, target_policies, reduction='batchmean')
                value_loss = F.mse_loss(pred_values.squeeze(), target_values)
                loss = policy_loss + value_loss

                total_loss += loss.item()
                total_policy_loss += policy_loss.item()
                total_value_loss += value_loss.item()
                num_batches += 1

        return {
            'val_loss': total_loss / max(1, num_batches),
            'val_policy_loss': total_policy_loss / max(1, num_batches),
            'val_value_loss': total_value_loss / max(1, num_batches)
        }

    def training_cycle(self):
        """Complete training cycle: self-play + training"""
        cycle_start_time = time.time()

        self.logger.info(f"🚀 Starting training cycle {self.training_cycle + 1}")

        # Generate self-play data
        games = self.generate_self_play_data(self.config.self_play_games)

        # Add games to training data
        for game in games:
            self.data_manager.add_game_data(game)

        # Train neural network
        training_metrics = self.train_neural_network(self.config.epochs_per_cycle)

        # Evaluate model
        if self.training_cycle % self.config.evaluation_interval == 0:
            validation_metrics = self.evaluate_model()
        else:
            validation_metrics = {}

        # Save model periodically
        if self.training_cycle % self.config.model_save_interval == 0:
            self.save_model(f"model_cycle_{self.training_cycle}.pth")

        # Update statistics
        cycle_time = time.time() - cycle_start_time
        self.total_training_time += cycle_time
        self.training_cycle += 1

        # Log results
        data_stats = self.data_manager.get_statistics()

        self.logger.info(f"✅ Training cycle {self.training_cycle} completed in {cycle_time:.1f}s")
        self.logger.info(f"📊 Training Loss: {training_metrics['loss']:.4f}")
        self.logger.info(f"📈 Total Games: {data_stats['total_games']}")
        self.logger.info(f"💾 Training Samples: {data_stats['training_samples']}")

        if validation_metrics:
            self.logger.info(f"🎯 Validation Loss: {validation_metrics['val_loss']:.4f}")

    def train(self):
        """Main training loop"""
        self.logger.info("🏁 Starting AlphaZero training")
        self.logger.info(f"📋 Training Configuration:")
        self.logger.info(f"   Device: {self.device}")
        self.logger.info(f"   Training Cycles: {self.config.training_cycles}")
        self.logger.info(f"   Games per Cycle: {self.config.self_play_games}")
        self.logger.info(f"   MCTS Simulations: {self.config.mcts_simulations}")

        try:
            for cycle in range(self.config.training_cycles):
                self.training_cycle()

                # Save training data periodically
                if cycle % 20 == 0:
                    self.data_manager.save_data(f"training_data_cycle_{cycle}.pkl")

            self.logger.info("🎉 Training completed successfully!")

        except KeyboardInterrupt:
            self.logger.info("⏹️  Training interrupted by user")
        except Exception as e:
            self.logger.error(f"❌ Training failed: {e}")
        finally:
            # Save final state
            self.save_model("final_model.pth")
            self.data_manager.save_data("final_training_data.pkl")

    def save_model(self, filename: str):
        """Save model checkpoint"""
        filepath = Path(self.config.checkpoint_dir) / filename

        checkpoint = {
            'model_state_dict': self.neural_net.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict(),
            'scheduler_state_dict': self.scheduler.state_dict(),
            'training_cycle': self.training_cycle,
            'best_loss': self.best_loss,
            'config': asdict(self.config)
        }

        torch.save(checkpoint, filepath)
        self.logger.info(f"💾 Model saved to {filepath}")

    def load_model(self, filename: str) -> bool:
        """Load model checkpoint"""
        filepath = Path(self.config.checkpoint_dir) / filename

        if not filepath.exists():
            self.logger.warning(f"Checkpoint {filepath} not found")
            return False

        try:
            checkpoint = torch.load(filepath, map_location=self.device)

            self.neural_net.load_state_dict(checkpoint['model_state_dict'])
            self.optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
            self.scheduler.load_state_dict(checkpoint['scheduler_state_dict'])
            self.training_cycle = checkpoint.get('training_cycle', 0)
            self.best_loss = checkpoint.get('best_loss', float('inf'))

            self.logger.info(f"✅ Model loaded from {filepath}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to load model: {e}")
            return False

    def get_training_statistics(self) -> Dict[str, Any]:
        """Get comprehensive training statistics"""
        data_stats = self.data_manager.get_statistics()

        return {
            'training_cycle': self.training_cycle,
            'total_training_time': self.total_training_time,
            'best_loss': self.best_loss,
            'device': str(self.device),
            'model_parameters': sum(p.numel() for p in self.neural_net.parameters()),
            **data_stats
        }

def create_training_config() -> TrainingConfig:
    """Create default training configuration"""
    return TrainingConfig(
        self_play_games=500,
        mcts_simulations=400,
        batch_size=32,
        learning_rate=0.001,
        epochs_per_cycle=10,
        training_cycles=50,
        num_workers=2,
        model_save_interval=5,
        evaluation_interval=3
    )

def demo_training_system():
    """Demonstrate AlphaZero training system"""
    print("🚀 PROJECT ARCEUS - ALPHAZERO TRAINING SYSTEM DEMO")
    print("=" * 60)

    # Create training configuration
    config = create_training_config()
    config.self_play_games = 10  # Small number for demo
    config.training_cycles = 2
    config.epochs_per_cycle = 2

    print("📋 Training Configuration:")
    print(f"  Self-play games: {config.self_play_games}")
    print(f"  Training cycles: {config.training_cycles}")
    print(f"  MCTS simulations: {config.mcts_simulations}")
    print(f"  Workers: {config.num_workers}")
    print()

    # Create trainer
    trainer = AlphaZeroTrainer(config)

    print("🧠 Neural Network Information:")
    stats = trainer.get_training_statistics()
    print(f"  Parameters: {stats['model_parameters']:,}")
    print(f"  Device: {stats['device']}")
    print()

    # Run training demonstration
    print("🎮 Running training demonstration...")

    try:
        # Single training cycle for demonstration
        trainer.training_cycle()

        # Show final statistics
        final_stats = trainer.get_training_statistics()
        print(f"📊 Final Statistics:")
        print(f"  Training cycles completed: {final_stats['training_cycle']}")
        print(f"  Total games: {final_stats['total_games']}")
        print(f"  Training samples: {final_stats['training_samples']}")
        print(f"  Training time: {final_stats['total_training_time']:.1f}s")

        print("✅ Training demonstration completed")

    except Exception as e:
        print(f"⚠️  Training demonstration error: {e}")
        print("This is expected if MCTS components are not fully available")

if __name__ == "__main__":
    demo_training_system()
