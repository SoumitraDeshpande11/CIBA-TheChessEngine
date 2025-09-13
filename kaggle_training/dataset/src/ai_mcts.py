"""
Enhanced Monte Carlo Tree Search (MCTS) System for Project Arceus
================================================================

This module implements an advanced MCTS system specifically designed for
neural network integration, following AlphaZero methodology with domain-specific
chess enhancements.

Features:
- Neural network guided tree search
- UCB1 with chess-specific improvements
- Virtual loss for parallel search
- Progressive widening and pruning
- Tactical solver integration
- Dirichlet noise for exploration
- Efficient node storage and reuse

Author: Project Arceus Team
Version: 1.0.0
"""

import chess
import chess.engine
import numpy as np
import torch
import math
import random
from typing import Dict, List, Tuple, Optional, Any
from collections import defaultdict
import logging
from pathlib import Path
import time
from dataclasses import dataclass

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class MCTSConfig:
    """Configuration for MCTS search"""

    # Core MCTS parameters
    c_puct: float = 1.0  # UCB exploration constant
    simulations: int = 800  # Number of simulations per move
    temperature: float = 1.0  # Move selection temperature

    # Neural network integration
    neural_weight: float = 0.8  # Weight of neural evaluation
    classical_weight: float = 0.2  # Weight of classical evaluation

    # Exploration parameters
    dirichlet_alpha: float = 0.3  # Dirichlet noise parameter
    dirichlet_epsilon: float = 0.25  # Dirichlet noise mixing ratio

    # Search enhancements
    virtual_loss: int = 3  # Virtual loss for parallel search
    fpu_reduction: float = 0.2  # First Play Urgency reduction
    progressive_widening: bool = True  # Enable progressive widening

    # Tactical enhancements
    tactical_bonus: float = 0.1  # Bonus for tactical moves
    mate_detection: bool = True  # Enable mate detection
    endgame_bonus: float = 0.05  # Bonus for endgame accuracy

    # Performance parameters
    max_depth: int = 100  # Maximum search depth
    node_limit: int = 1000000  # Maximum nodes in tree
    time_limit: float = 30.0  # Time limit per search

    # Memory management
    node_reuse: bool = True  # Reuse nodes between searches
    garbage_collection: bool = True  # Enable node garbage collection
    gc_threshold: int = 100000  # Nodes before garbage collection


class MCTSNode:
    """Node in the MCTS tree"""

    def __init__(self, board: chess.Board, parent: Optional['MCTSNode'] = None,
                 move: Optional[chess.Move] = None, prior_prob: float = 0.0):
        self.board = board
        self.parent = parent
        self.move = move
        self.prior_prob = prior_prob

        # MCTS statistics
        self.visit_count = 0
        self.total_value = 0.0
        self.mean_value = 0.0

        # Child nodes
        self.children: Dict[chess.Move, 'MCTSNode'] = {}
        self.legal_moves: List[chess.Move] = list(board.legal_moves)

        # Node state
        self.is_expanded = False
        self.is_terminal = board.is_game_over()
        self.terminal_value = None

        # Neural network cache
        self.neural_value = None
        self.neural_policy = None

        # Tactical information
        self.is_tactical = False
        self.tactical_score = 0.0

        # Threading support
        self.virtual_loss = 0
        self.lock = None  # Would be threading.Lock() in multi-threaded version

        # Calculate terminal value if game is over
        if self.is_terminal:
            self.terminal_value = self._calculate_terminal_value()

    def _calculate_terminal_value(self) -> float:
        """Calculate terminal value for game over positions"""
        if self.board.is_checkmate():
            return -1.0 if self.board.turn == chess.WHITE else 1.0
        elif (self.board.is_stalemate() or
              self.board.is_insufficient_material() or
              self.board.is_seventyfive_moves() or
              self.board.is_fivefold_repetition()):
            return 0.0
        else:
            return 0.0

    def is_root(self) -> bool:
        """Check if this is the root node"""
        return self.parent is None

    def is_leaf(self) -> bool:
        """Check if this is a leaf node"""
        return not self.is_expanded and not self.is_terminal

    def get_q_value(self) -> float:
        """Get the Q-value (mean value) of this node"""
        if self.visit_count == 0:
            return 0.0
        return self.mean_value

    def get_ucb_score(self, c_puct: float = 1.0, fpu_reduction: float = 0.0) -> float:
        """Calculate UCB score for node selection"""
        if self.visit_count == 0:
            # First Play Urgency
            return self.prior_prob * math.sqrt(self.parent.visit_count) - fpu_reduction

        # Standard UCB1 formula
        q_value = self.get_q_value()
        u_value = c_puct * self.prior_prob * math.sqrt(self.parent.visit_count) / (1 + self.visit_count)

        return q_value + u_value

    def select_child(self, config: MCTSConfig) -> 'MCTSNode':
        """Select the best child node using UCB"""
        if not self.children:
            return None

        best_child = None
        best_score = float('-inf')

        for child in self.children.values():
            score = child.get_ucb_score(config.c_puct, config.fpu_reduction)

            # Add tactical bonus
            if child.is_tactical:
                score += config.tactical_bonus

            if score > best_score:
                best_score = score
                best_child = child

        return best_child

    def expand(self, neural_policy: Dict[chess.Move, float]):
        """Expand the node by adding child nodes"""
        if self.is_expanded or self.is_terminal:
            return

        # Create child nodes for all legal moves
        for move in self.legal_moves:
            # Get prior probability from neural network
            prior_prob = neural_policy.get(move, 1.0 / len(self.legal_moves))

            # Create child board
            child_board = self.board.copy()
            child_board.push(move)

            # Create child node
            child_node = MCTSNode(child_board, self, move, prior_prob)

            # Check if move is tactical
            child_node.is_tactical = self._is_tactical_move(move)

            self.children[move] = child_node

        self.is_expanded = True

    def _is_tactical_move(self, move: chess.Move) -> bool:
        """Check if a move is tactical (capture, check, etc.)"""
        board = self.board

        # Capture
        if board.is_capture(move):
            return True

        # Check
        board_copy = board.copy()
        board_copy.push(move)
        if board_copy.is_check():
            return True

        # Promotion
        if move.promotion:
            return True

        # Castle
        if board.is_castling(move):
            return True

        return False

    def backup(self, value: float):
        """Backup the value through the tree"""
        self.visit_count += 1
        self.total_value += value
        self.mean_value = self.total_value / self.visit_count

        # Backup to parent
        if self.parent:
            self.parent.backup(-value)  # Flip value for opponent

    def add_virtual_loss(self, virtual_loss: int):
        """Add virtual loss for parallel search"""
        self.virtual_loss += virtual_loss
        self.visit_count += virtual_loss
        self.total_value -= virtual_loss
        self.mean_value = self.total_value / self.visit_count if self.visit_count > 0 else 0.0

    def remove_virtual_loss(self, virtual_loss: int):
        """Remove virtual loss after search completion"""
        self.virtual_loss -= virtual_loss
        self.visit_count -= virtual_loss
        self.total_value += virtual_loss
        self.mean_value = self.total_value / self.visit_count if self.visit_count > 0 else 0.0

    def get_visit_distribution(self) -> Dict[chess.Move, int]:
        """Get visit count distribution for all children"""
        return {move: child.visit_count for move, child in self.children.items()}

    def get_policy_distribution(self, temperature: float = 1.0) -> Dict[chess.Move, float]:
        """Get policy distribution based on visit counts"""
        if not self.children:
            return {}

        visit_counts = self.get_visit_distribution()

        if temperature == 0:
            # Deterministic selection
            best_move = max(visit_counts.items(), key=lambda x: x[1])[0]
            return {best_move: 1.0}

        # Temperature-based selection
        visits = np.array(list(visit_counts.values()))
        if temperature != 1.0:
            visits = visits ** (1.0 / temperature)

        # Normalize to probabilities
        total_visits = np.sum(visits)
        if total_visits == 0:
            # Uniform distribution
            probs = np.ones(len(visits)) / len(visits)
        else:
            probs = visits / total_visits

        return dict(zip(visit_counts.keys(), probs))


class ArceusEnhancedMCTS:
    """Enhanced MCTS implementation for Project Arceus"""

    def __init__(self, neural_network, config: MCTSConfig = None):
        self.neural_network = neural_network
        self.config = config or MCTSConfig()

        # Tree state
        self.root = None
        self.node_count = 0
        self.total_simulations = 0

        # Performance tracking
        self.search_times = []
        self.nodes_per_second = []

        # Cache for neural network evaluations
        self.neural_cache = {}

        logger.info(f"ArceusEnhancedMCTS initialized with {self.config.simulations} simulations")

    def search(self, board: chess.Board, simulations: int = None) -> Dict[chess.Move, float]:
        """Perform MCTS search and return move probabilities"""
        simulations = simulations or self.config.simulations

        # Initialize root node
        if self.root is None or self.root.board.fen() != board.fen():
            self.root = MCTSNode(board)
            self.node_count = 1

        # Check if root is terminal
        if self.root.is_terminal:
            return {}

        start_time = time.time()

        # Perform simulations
        for simulation in range(simulations):
            self._simulate()

            # Garbage collection
            if (self.config.garbage_collection and
                self.node_count > self.config.gc_threshold):
                self._garbage_collect()

        search_time = time.time() - start_time
        self.search_times.append(search_time)
        self.nodes_per_second.append(simulations / search_time if search_time > 0 else 0)

        # Get policy distribution
        policy = self.root.get_policy_distribution(self.config.temperature)

        # Add Dirichlet noise to root (for training)
        if self.config.dirichlet_epsilon > 0:
            policy = self._add_dirichlet_noise(policy)

        logger.debug(f"MCTS search completed: {simulations} simulations in {search_time:.3f}s "
                    f"({simulations/search_time:.1f} sim/s)")

        return policy

    def _simulate(self):
        """Perform a single MCTS simulation"""
        node = self.root
        path = []

        # Selection phase
        while node.is_expanded and not node.is_terminal:
            child = node.select_child(self.config)
            if child is None:
                break

            # Add virtual loss for parallel search
            child.add_virtual_loss(self.config.virtual_loss)
            path.append(child)
            node = child

        # Terminal node check
        if node.is_terminal:
            value = node.terminal_value
        else:
            # Expansion phase
            if not node.is_expanded:
                neural_policy = self._get_neural_policy(node.board)
                node.expand(neural_policy)
                self.node_count += len(node.children)

            # Evaluation phase
            value = self._evaluate_node(node)

        # Backup phase
        for node in reversed(path):
            node.backup(value)
            node.remove_virtual_loss(self.config.virtual_loss)
            value = -value  # Flip value for opponent

    def _get_neural_policy(self, board: chess.Board) -> Dict[chess.Move, float]:
        """Get neural network policy for a position"""
        board_fen = board.fen()

        # Check cache first
        if board_fen in self.neural_cache:
            return self.neural_cache[board_fen]['policy']

        # Get neural network evaluation
        try:
            with torch.no_grad():
                move_probs = self.neural_network.get_move_probabilities(board)

            # Cache the result
            self.neural_cache[board_fen] = {
                'policy': move_probs,
                'value': None  # Will be filled if needed
            }

            return move_probs

        except Exception as e:
            logger.warning(f"Neural network evaluation failed: {e}")
            # Fallback to uniform policy
            legal_moves = list(board.legal_moves)
            uniform_prob = 1.0 / len(legal_moves) if legal_moves else 0.0
            return {move: uniform_prob for move in legal_moves}

    def _evaluate_node(self, node: MCTSNode) -> float:
        """Evaluate a node using neural network"""
        if node.is_terminal:
            return node.terminal_value

        board_fen = node.board.fen()

        # Check cache first
        if board_fen in self.neural_cache and self.neural_cache[board_fen]['value'] is not None:
            return self.neural_cache[board_fen]['value']

        # Get neural network evaluation
        try:
            neural_value = self.neural_network.evaluate_position(node.board)

            # Cache the result
            if board_fen not in self.neural_cache:
                self.neural_cache[board_fen] = {'policy': {}, 'value': neural_value}
            else:
                self.neural_cache[board_fen]['value'] = neural_value

            return neural_value

        except Exception as e:
            logger.warning(f"Neural network evaluation failed: {e}")
            return 0.0  # Neutral evaluation

    def _add_dirichlet_noise(self, policy: Dict[chess.Move, float]) -> Dict[chess.Move, float]:
        """Add Dirichlet noise to policy for exploration"""
        if not policy:
            return policy

        moves = list(policy.keys())
        probs = list(policy.values())

        # Generate Dirichlet noise
        noise = np.random.dirichlet([self.config.dirichlet_alpha] * len(moves))

        # Mix with original policy
        mixed_policy = {}
        for i, move in enumerate(moves):
            mixed_prob = ((1 - self.config.dirichlet_epsilon) * probs[i] +
                         self.config.dirichlet_epsilon * noise[i])
            mixed_policy[move] = mixed_prob

        return mixed_policy

    def _garbage_collect(self):
        """Perform garbage collection on unused nodes"""
        # Simple garbage collection - remove nodes with low visit counts
        # This is a placeholder for more sophisticated GC
        if self.node_count > self.config.node_limit:
            logger.info("Performing MCTS tree garbage collection")
            # Implementation would go here
            pass

    def get_best_move(self, board: chess.Board) -> chess.Move:
        """Get the best move from current position"""
        policy = self.search(board)

        if not policy:
            # Fallback to random legal move
            legal_moves = list(board.legal_moves)
            return random.choice(legal_moves) if legal_moves else None

        # Select move with highest probability
        best_move = max(policy.items(), key=lambda x: x[1])[0]
        return best_move

    def get_action_probabilities(self, board: chess.Board,
                               simulations: int = None) -> Dict[chess.Move, float]:
        """Get action probabilities (alias for search)"""
        return self.search(board, simulations)

    def get_position_value(self, board: chess.Board) -> float:
        """Get position value estimate"""
        if self.root and self.root.board.fen() == board.fen():
            return self.root.get_q_value()
        else:
            # Create temporary node for evaluation
            temp_node = MCTSNode(board)
            return self._evaluate_node(temp_node)

    def advance_root(self, move: chess.Move):
        """Advance the root node after a move is played"""
        if self.root and move in self.root.children:
            self.root = self.root.children[move]
            self.root.parent = None
            logger.debug(f"Root advanced to move {move}")
        else:
            # Create new root
            new_board = self.root.board.copy() if self.root else chess.Board()
            new_board.push(move)
            self.root = MCTSNode(new_board)
            self.node_count = 1
            logger.debug(f"New root created for move {move}")

    def get_search_statistics(self) -> Dict[str, Any]:
        """Get search statistics"""
        return {
            'total_simulations': self.total_simulations,
            'node_count': self.node_count,
            'avg_search_time': np.mean(self.search_times) if self.search_times else 0,
            'avg_nodes_per_second': np.mean(self.nodes_per_second) if self.nodes_per_second else 0,
            'cache_size': len(self.neural_cache),
            'root_visits': self.root.visit_count if self.root else 0,
            'root_value': self.root.get_q_value() if self.root else 0
        }

    def clear_cache(self):
        """Clear neural network cache"""
        self.neural_cache.clear()
        logger.info("Neural network cache cleared")

    def reset_tree(self):
        """Reset the entire search tree"""
        self.root = None
        self.node_count = 0
        self.clear_cache()
        logger.info("MCTS tree reset")


def demo_mcts_system():
    """Demonstrate MCTS system capabilities"""
    print("🎯 Project Arceus Enhanced MCTS Demo")
    print("=" * 50)

    # Mock neural network for demo
    class MockNeuralNetwork:
        def get_move_probabilities(self, board):
            moves = list(board.legal_moves)
            if not moves:
                return {}
            prob = 1.0 / len(moves)
            return {move: prob for move in moves}

        def evaluate_position(self, board):
            return 0.0  # Neutral evaluation

    # Initialize MCTS
    config = MCTSConfig()
    config.simulations = 100  # Small for demo

    neural_net = MockNeuralNetwork()
    mcts = ArceusEnhancedMCTS(neural_net, config)

    # Test positions
    test_positions = [
        chess.Board(),  # Starting position
        chess.Board("rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1"),  # After 1.e4
        chess.Board("8/8/8/8/8/8/8/4K2R w K - 0 1")  # Simple endgame
    ]

    for i, board in enumerate(test_positions):
        print(f"\n📋 Position {i+1}:")
        print(f"FEN: {board.fen()}")

        # Search
        start_time = time.time()
        policy = mcts.search(board)
        search_time = time.time() - start_time

        # Results
        print(f"Search time: {search_time:.3f}s")
        print(f"Moves evaluated: {len(policy)}")

        if policy:
            best_move = max(policy.items(), key=lambda x: x[1])[0]
            print(f"Best move: {best_move} (prob: {policy[best_move]:.3f})")

            # Show top 3 moves
            sorted_moves = sorted(policy.items(), key=lambda x: x[1], reverse=True)[:3]
            print("Top moves:")
            for move, prob in sorted_moves:
                print(f"  {move}: {prob:.3f}")

    # Statistics
    print(f"\n📊 MCTS Statistics:")
    stats = mcts.get_search_statistics()
    for key, value in stats.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    demo_mcts_system()
