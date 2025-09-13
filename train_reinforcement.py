import torch
import chess
from typing import List, Tuple
from chess_nnue import NNUE
from feature_converter import FeatureConverter

class ReinforcementTrainer:
    def __init__(self):
        self.model = NNUE()
        self.converter = FeatureConverter()
        self.gamma = 0.99  # Discount factor
        self.tau = 0.001   # Soft update parameter
        
        # Create target network
        self.target_model = NNUE()
        self.target_model.load_state_dict(self.model.state_dict())
        
    def self_play_game(self) -> List[Tuple]:
        """Play a game against itself and return state-action-reward tuples"""
        board = chess.Board()
        game_memory = []
        
        while not board.is_game_over():
            # Get current state
            white_pieces, white_locations = self.get_piece_data(board, chess.WHITE)
            black_pieces, black_locations = self.get_piece_data(board, chess.BLACK)
            
            # Get model's move prediction
            state_tensor = self.converter.position_to_features(
                white_pieces, white_locations, black_pieces, black_locations
            )
            
            # Get legal moves and their evaluations
            legal_moves = list(board.legal_moves)
            move_evaluations = []
            
            for move in legal_moves:
                board.push(move)
                eval = self.evaluate_position(board)
                move_evaluations.append(eval)
                board.pop()
                
            # Select move (epsilon-greedy)
            if np.random.random() < self.epsilon:
                move_idx = np.random.randint(len(legal_moves))
            else:
                move_idx = np.argmax(move_evaluations)
                
            selected_move = legal_moves[move_idx]
            board.push(selected_move)
            
            # Store transition
            game_memory.append((
                state_tensor,
                selected_move,
                self.get_reward(board)
            ))
            
        return game_memory
        
    def train_reinforcement(self, num_episodes: int):
        """Train using reinforcement learning"""
        for episode in range(num_episodes):
            game_memory = self.self_play_game()
            
            # Calculate returns
            returns = self.calculate_returns(game_memory)
            
            # Update network
            self.update_network(game_memory, returns)
            
            # Soft update target network
            self.soft_update_target()
            
            if (episode + 1) % 100 == 0:
                self.save_model(f"rl_model_{episode+1}")
                
    def soft_update_target(self):
        """Soft update target network parameters"""
        for target_param, param in zip(self.target_model.parameters(), 
                                     self.model.parameters()):
            target_param.data.copy_(
                self.tau * param.data + (1.0 - self.tau) * target_param.data
            ) 