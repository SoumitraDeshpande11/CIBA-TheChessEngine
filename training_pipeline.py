import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
import chess
import chess.pgn
import numpy as np
from typing import Dict, List, Tuple
from pathlib import Path
import logging
from datetime import datetime
from neural_eval import NNUE, PositionalNet
from database_manager import DatabaseManager
import multiprocessing
from tqdm import tqdm

class TrainingPipeline:
    def __init__(self, config: Dict = None):
        self.config = config or {
            'batch_size': 1024,
            'epochs': 100,
            'learning_rate': 1e-4,
            'num_workers': multiprocessing.cpu_count(),
            'validation_split': 0.1,
            'checkpoint_frequency': 10,
            'device': 'cuda' if torch.cuda.is_available() else 'cpu'
        }
        
        # Initialize models
        self.nnue = NNUE().to(self.config['device'])
        self.positional_net = PositionalNet().to(self.config['device'])
        
        # Initialize optimizers
        self.nnue_optimizer = optim.Adam(
            self.nnue.parameters(),
            lr=self.config['learning_rate']
        )
        self.positional_optimizer = optim.Adam(
            self.positional_net.parameters(),
            lr=self.config['learning_rate']
        )
        
        # Initialize database
        self.db_manager = DatabaseManager()
        
        # Setup logging
        self.logger = self._setup_logger()
        
    def train(self, data_dir: str, output_dir: str):
        """Main training loop"""
        # Prepare datasets
        train_data, val_data = self._prepare_datasets(data_dir)
        
        train_loader = DataLoader(
            train_data,
            batch_size=self.config['batch_size'],
            shuffle=True,
            num_workers=self.config['num_workers']
        )
        
        val_loader = DataLoader(
            val_data,
            batch_size=self.config['batch_size'],
            shuffle=False,
            num_workers=self.config['num_workers']
        )
        
        # Training loop
        best_val_loss = float('inf')
        
        for epoch in range(self.config['epochs']):
            # Train
            train_loss = self._train_epoch(train_loader)
            
            # Validate
            val_loss = self._validate(val_loader)
            
            # Log progress
            self.logger.info(
                f"Epoch {epoch+1}/{self.config['epochs']} - "
                f"Train Loss: {train_loss:.4f}, Val Loss: {val_loss:.4f}"
            )
            
            # Save checkpoint
            if (epoch + 1) % self.config['checkpoint_frequency'] == 0:
                self._save_checkpoint(
                    epoch,
                    train_loss,
                    val_loss,
                    output_dir
                )
                
            # Save best model
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                self._save_models(output_dir, "best")
                
        # Save final models
        self._save_models(output_dir, "final")
        
    def _train_epoch(self, dataloader: DataLoader) -> float:
        """Train for one epoch"""
        self.nnue.train()
        self.positional_net.train()
        
        total_loss = 0
        num_batches = len(dataloader)
        
        for batch in tqdm(dataloader, desc="Training"):
            # Move data to device
            features = {k: v.to(self.config['device']) for k, v in batch['features'].items()}
            target = batch['eval'].to(self.config['device'])
            
            # Forward pass
            nnue_eval = self.nnue(
                features['white_pieces'],
                features['black_pieces']
            )
            
            pos_eval = self.positional_net(features['board_state'])
            
            # Combined loss
            loss = nn.MSELoss()(nnue_eval, target) + nn.MSELoss()(pos_eval, target)
            
            # Backward pass
            self.nnue_optimizer.zero_grad()
            self.positional_optimizer.zero_grad()
            loss.backward()
            
            # Update weights
            self.nnue_optimizer.step()
            self.positional_optimizer.step()
            
            total_loss += loss.item()
            
        return total_loss / num_batches
        
    def _validate(self, dataloader: DataLoader) -> float:
        """Validate models"""
        self.nnue.eval()
        self.positional_net.eval()
        
        total_loss = 0
        num_batches = len(dataloader)
        
        with torch.no_grad():
            for batch in dataloader:
                features = {k: v.to(self.config['device']) for k, v in batch['features'].items()}
                target = batch['eval'].to(self.config['device'])
                
                nnue_eval = self.nnue(
                    features['white_pieces'],
                    features['black_pieces']
                )
                
                pos_eval = self.positional_net(features['board_state'])
                
                loss = nn.MSELoss()(nnue_eval, target) + nn.MSELoss()(pos_eval, target)
                total_loss += loss.item()
                
        return total_loss / num_batches
        
    def _prepare_datasets(self, data_dir: str) -> Tuple[Dataset, Dataset]:
        """Prepare training and validation datasets"""
        # Load positions from database
        positions = self._load_training_positions()
        
        # Split data
        split_idx = int(len(positions) * (1 - self.config['validation_split']))
        train_positions = positions[:split_idx]
        val_positions = positions[split_idx:]
        
        return (
            ChessDataset(train_positions),
            ChessDataset(val_positions)
        )
        
    def _save_checkpoint(self, epoch: int, train_loss: float,
                        val_loss: float, output_dir: str):
        """Save training checkpoint"""
        checkpoint = {
            'epoch': epoch,
            'nnue_state_dict': self.nnue.state_dict(),
            'positional_state_dict': self.positional_net.state_dict(),
            'nnue_optimizer': self.nnue_optimizer.state_dict(),
            'positional_optimizer': self.positional_optimizer.state_dict(),
            'train_loss': train_loss,
            'val_loss': val_loss,
            'config': self.config
        }
        
        path = Path(output_dir) / f"checkpoint_epoch_{epoch+1}.pt"
        torch.save(checkpoint, path)
        
    def _save_models(self, output_dir: str, prefix: str):
        """Save model weights"""
        path = Path(output_dir)
        torch.save(self.nnue.state_dict(), path / f"{prefix}_nnue.pt")
        torch.save(self.positional_net.state_dict(), path / f"{prefix}_positional.pt")
        
    def _setup_logger(self) -> logging.Logger:
        """Setup logging"""
        logger = logging.getLogger('CIBA_TRAINING')
        logger.setLevel(logging.INFO)
        
        handler = logging.FileHandler('training.log')
        handler.setFormatter(
            logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        )
        logger.addHandler(handler)
        
        return logger

class ChessDataset(Dataset):
    def __init__(self, positions: List[Tuple[chess.Board, float]]):
        self.positions = positions
        
    def __len__(self):
        return len(self.positions)
        
    def __getitem__(self, idx):
        board, eval_score = self.positions[idx]
        
        return {
            'features': self._extract_features(board),
            'eval': torch.tensor(eval_score, dtype=torch.float32)
        }
        
    def _extract_features(self, board: chess.Board) -> Dict[str, torch.Tensor]:
        """Extract features for neural networks"""
        # NNUE features
        white_pieces = torch.zeros(768)  # 64 squares * 12 piece types
        black_pieces = torch.zeros(768)
        
        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if piece:
                piece_idx = (piece.piece_type - 1) + (6 if piece.color else 0)
                if piece.color == chess.WHITE:
                    white_pieces[square * 12 + piece_idx] = 1
                else:
                    black_pieces[square * 12 + piece_idx] = 1
                    
        # Positional features
        board_state = torch.zeros(19, 8, 8)  # 12 piece planes + 7 auxiliary planes
        
        # Piece planes
        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if piece:
                rank, file = square // 8, square % 8
                piece_plane = (piece.piece_type - 1) + (6 if piece.color else 0)
                board_state[piece_plane][rank][file] = 1
                
        # Auxiliary planes
        board_state[12] = torch.tensor(board.turn).float()
        board_state[13:17] = torch.tensor(board.castling_rights).float()
        if board.ep_square:
            rank, file = board.ep_square // 8, board.ep_square % 8
            board_state[17][rank][file] = 1
            
        return {
            'white_pieces': white_pieces,
            'black_pieces': black_pieces,
            'board_state': board_state
        } 