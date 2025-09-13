import chess.pgn
import torch
import numpy as np
from typing import List, Tuple
from collections import deque
import random

class SelfPlayLearner:
    def __init__(self, master, buffer_size: int = 100000):
        self.master = master
        self.experience_buffer = deque(maxlen=buffer_size)
        self.min_buffer_size = 10000
        self.batch_size = 1024
        
    def learn_from_game(self, game_moves: List[Tuple[chess.Board, chess.Move, float]]):
        """Learn from a played game"""
        # Add positions to experience buffer
        for board, move, reward in game_moves:
            features = self.master.evaluator.board_to_features(board)
            self.experience_buffer.append((features, move, reward))
            
        # Train when buffer is sufficiently full
        if len(self.experience_buffer) >= self.min_buffer_size:
            self._train_batch()
            
    def _train_batch(self):
        """Train on a batch of positions"""
        batch = random.sample(self.experience_buffer, self.batch_size)
        features, moves, rewards = zip(*batch)
        
        # Convert to tensors
        feature_tensor = torch.stack([torch.from_numpy(f) for f in features])
        reward_tensor = torch.tensor(rewards, dtype=torch.float32)
        
        # Update network
        self.master.network.train()
        value_pred, policy_pred = self.master.network(feature_tensor)
        
        # Calculate losses
        value_loss = torch.mean((value_pred - reward_tensor) ** 2)
        policy_loss = self._calculate_policy_loss(policy_pred, moves)
        
        total_loss = value_loss + policy_loss
        
        # Optimize
        self.master.network.optimizer.zero_grad()
        total_loss.backward()
        self.master.network.optimizer.step()
        
        self.master.network.eval()
        
    def _calculate_policy_loss(self, policy_pred, moves):
        """Calculate policy loss using cross-entropy"""
        # Convert moves to policy targets
        targets = torch.zeros_like(policy_pred)
        for i, move in enumerate(moves):
            move_idx = self._move_to_index(move)
            targets[i, move_idx] = 1
            
        return torch.nn.functional.cross_entropy(policy_pred, targets)
        
    def _move_to_index(self, move: chess.Move) -> int:
        """Convert chess move to policy index"""
        # Simple mapping: from_square * 64 + to_square
        return move.from_square * 64 + move.to_square 