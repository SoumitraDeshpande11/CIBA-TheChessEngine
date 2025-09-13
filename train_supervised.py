from chess_nnue import NNUETrainer
import chess.pgn
import torch
import os
from typing import List, Tuple
from feature_converter import FeatureConverter
from constants import TRAINING_PATHS, TRAINING_PARAMS
import stockfish

class SupervisedTrainer:
    def __init__(self):
        self.trainer = NNUETrainer()
        self.converter = FeatureConverter()
        self.stockfish = stockfish.Stockfish(depth=20)
        
    def load_training_batch(self) -> Tuple[List, List]:
        """Load and prepare training data from PGN files"""
        positions = []
        evaluations = []
        
        pgn_files = os.listdir(TRAINING_PATHS['pgn_database'])
        current_batch_size = 0
        
        for pgn_file in pgn_files:
            with open(os.path.join(TRAINING_PATHS['pgn_database'], pgn_file)) as f:
                while current_batch_size < TRAINING_PARAMS['batch_size']:
                    game = chess.pgn.read_game(f)
                    if game is None:
                        break
                        
                    board = game.board()
                    for move in game.mainline_moves():
                        board.push(move)
                        
                        # Get position data
                        white_pieces, white_locations = self.get_piece_data(board, chess.WHITE)
                        black_pieces, black_locations = self.get_piece_data(board, chess.BLACK)
                        
                        # Get Stockfish evaluation
                        self.stockfish.set_position([move.uci() for move in board.move_stack])
                        eval = self.stockfish.get_evaluation()
                        
                        positions.append((white_pieces, white_locations, black_pieces, black_locations))
                        evaluations.append(eval['value'])
                        current_batch_size += 1
                        
                        if current_batch_size >= TRAINING_PARAMS['batch_size']:
                            break
                            
        return positions, evaluations
        
    def train(self):
        """Run the supervised training loop"""
        for epoch in range(TRAINING_PARAMS['epochs']):
            total_loss = 0
            num_batches = 0
            
            positions, evaluations = self.load_training_batch()
            position_tensors = self.converter.batch_convert(positions)
            evaluation_tensors = torch.tensor(evaluations, dtype=torch.float32)
            
            loss = self.trainer.train_step(position_tensors, evaluation_tensors)
            total_loss += loss
            num_batches += 1
            
            # Save checkpoint
            if (epoch + 1) % 10 == 0:
                self.save_checkpoint(epoch)
                
            print(f"Epoch {epoch+1}/{TRAINING_PARAMS['epochs']}, "
                  f"Average Loss: {total_loss/num_batches:.4f}")
                  
    def save_checkpoint(self, epoch):
        """Save model checkpoint"""
        checkpoint = {
            'epoch': epoch,
            'model_state_dict': self.trainer.model.state_dict(),
            'optimizer_state_dict': self.trainer.optimizer.state_dict(),
        }
        torch.save(checkpoint, 
                  os.path.join(TRAINING_PATHS['model_save'], f'checkpoint_epoch_{epoch}.pt'))

if __name__ == "__main__":
    trainer = SupervisedTrainer()
    trainer.train()