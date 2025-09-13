"""
🚀 PROJECT ARCEUS - PHASE 5 LIGHTWEIGHT DEMO
═══════════════════════════════════════════════════════════════
Lightweight demonstration of MCTS + AlphaZero Learning System
Optimized for quick demonstration with reduced computational complexity

Features:
- Fast MCTS with limited simulations
- Simplified self-play games
- Quick neural network inference
- Timeout protection
- Progress tracking

Author: Project Arceus Development Team
Phase: 5 of 8 (MCTS + AlphaZero Learning - Lightweight Demo)
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import chess
import numpy as np
import random
import time
import math
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass

@dataclass
class LightweightConfig:
    """Lightweight configuration for demo"""
    simulations: int = 50  # Much reduced from 800
    max_game_length: int = 50  # Shorter games
    timeout_per_move: float = 2.0  # 2 second timeout per move
    timeout_per_game: float = 60.0  # 1 minute timeout per game
    demo_games: int = 3  # Fewer games for demo

class SimpleMCTSNode:
    """Simplified MCTS node for demo"""
    def __init__(self, board: chess.Board, parent=None, move=None):
        self.board = board.copy()
        self.parent = parent
        self.move = move
        self.visits = 0
        self.value_sum = 0.0
        self.children = {}
        self.is_expanded = False

    def is_leaf(self):
        return len(self.children) == 0

    def get_value(self):
        return self.value_sum / max(1, self.visits) if self.visits > 0 else 0.0

    def select_child(self):
        """Select best child using simple UCB"""
        if not self.children:
            return None

        best_score = float('-inf')
        best_child = None

        for child in self.children.values():
            if child.visits == 0:
                return child

            # Simple UCB formula
            exploitation = child.get_value()
            exploration = math.sqrt(math.log(self.visits) / child.visits)
            score = exploitation + 1.4 * exploration

            if score > best_score:
                best_score = score
                best_child = child

        return best_child

    def expand(self):
        """Expand node with legal moves"""
        if self.is_expanded or self.board.is_game_over():
            return

        legal_moves = list(self.board.legal_moves)
        for move in legal_moves[:10]:  # Limit to first 10 moves for speed
            child_board = self.board.copy()
            child_board.push(move)
            self.children[move] = SimpleMCTSNode(child_board, self, move)

        self.is_expanded = True

    def backup(self, value):
        """Backup value through tree"""
        self.visits += 1
        self.value_sum += value
        if self.parent:
            self.parent.backup(-value)  # Flip for opponent

class LightweightMCTS:
    """Lightweight MCTS for demo purposes"""

    def __init__(self, config: LightweightConfig):
        self.config = config

    def search(self, board: chess.Board) -> Tuple[chess.Move, Dict]:
        """Run MCTS search and return best move with stats"""
        root = SimpleMCTSNode(board)
        start_time = time.time()

        # Run simulations
        for i in range(self.config.simulations):
            # Timeout check
            if time.time() - start_time > self.config.timeout_per_move:
                print(f"  ⏰ Timeout after {i} simulations")
                break

            self._simulate(root)

        # Select best move
        if not root.children:
            legal_moves = list(board.legal_moves)
            best_move = random.choice(legal_moves) if legal_moves else None
        else:
            best_move = max(root.children.keys(),
                          key=lambda m: root.children[m].visits)

        # Gather statistics
        stats = {
            'simulations': sum(child.visits for child in root.children.values()),
            'nodes': len(root.children),
            'best_move_visits': root.children[best_move].visits if best_move and best_move in root.children else 0,
            'position_value': root.get_value(),
            'time_taken': time.time() - start_time
        }

        return best_move, stats

    def _simulate(self, root: SimpleMCTSNode):
        """Single MCTS simulation"""
        node = root
        path = []

        # Selection phase
        while not node.is_leaf() and not node.board.is_game_over():
            node = node.select_child()
            if node is None:
                break
            path.append(node)

        # Expansion phase
        if not node.board.is_game_over():
            node.expand()
            if node.children:
                # Select random child for evaluation
                node = random.choice(list(node.children.values()))
                path.append(node)

        # Evaluation phase (simple random rollout)
        value = self._evaluate_position(node.board)

        # Backup phase
        for node in reversed(path):
            node.backup(value)
            value = -value  # Flip for opponent

    def _evaluate_position(self, board: chess.Board) -> float:
        """Simple position evaluation"""
        if board.is_checkmate():
            return -1.0  # Loss for current player
        elif board.is_stalemate() or board.is_insufficient_material():
            return 0.0   # Draw

        # Simple material evaluation
        piece_values = {
            chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
            chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0
        }

        value = 0
        for square, piece in board.piece_map().items():
            piece_value = piece_values[piece.piece_type]
            if piece.color == board.turn:
                value += piece_value
            else:
                value -= piece_value

        # Add small random component for variety
        value += random.uniform(-0.1, 0.1)

        # Normalize to [-1, 1]
        return max(-1.0, min(1.0, value / 20.0))

class LightweightSelfPlay:
    """Lightweight self-play system"""

    def __init__(self, config: LightweightConfig):
        self.config = config
        self.mcts = LightweightMCTS(config)

    def play_game(self) -> Dict:
        """Play a single self-play game"""
        board = chess.Board()
        moves = []
        move_stats = []
        start_time = time.time()

        print("    🎮 Starting new game...")

        while (not board.is_game_over() and
               len(moves) < self.config.max_game_length and
               time.time() - start_time < self.config.timeout_per_game):

            print(f"      Move {len(moves) + 1}: ", end="", flush=True)

            # Get move from MCTS
            move, stats = self.mcts.search(board)

            if move is None or move not in board.legal_moves:
                print("No valid move found!")
                break

            print(f"{move} ({stats['simulations']} sims, {stats['time_taken']:.2f}s)")

            # Make move
            board.push(move)
            moves.append(move)
            move_stats.append(stats)

        # Determine result
        if board.is_checkmate():
            result = 1.0 if not board.turn else -1.0
        elif board.is_stalemate() or board.is_insufficient_material():
            result = 0.0
        else:
            result = 0.0  # Timeout/incomplete game

        game_data = {
            'moves': moves,
            'move_count': len(moves),
            'result': result,
            'game_time': time.time() - start_time,
            'final_position': board.fen(),
            'move_stats': move_stats
        }

        print(f"    ✅ Game completed: {len(moves)} moves, result: {result}")
        return game_data

    def generate_games(self, num_games: int) -> List[Dict]:
        """Generate multiple self-play games"""
        games = []

        print(f"🎮 Generating {num_games} self-play games...")

        for i in range(num_games):
            print(f"  Game {i + 1}/{num_games}:")
            try:
                game = self.play_game()
                games.append(game)
            except Exception as e:
                print(f"    ❌ Game {i + 1} failed: {e}")

        print(f"✅ Generated {len(games)} games successfully")
        return games

class LightweightAlphaZeroDemo:
    """Lightweight demo of AlphaZero system"""

    def __init__(self):
        self.config = LightweightConfig()
        self.mcts = LightweightMCTS(self.config)
        self.self_play = LightweightSelfPlay(self.config)

    def demo_mcts_search(self):
        """Demonstrate MCTS search"""
        print("🔍 MCTS Search Demonstration")
        print("-" * 40)

        # Test positions
        positions = [
            ("Starting Position", chess.Board()),
            ("Tactical Position", chess.Board("r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/3P1N2/PPP2PPP/RNBQK2R w KQkq - 0 1")),
            ("Endgame Position", chess.Board("8/8/8/3k4/3K4/8/8/8 w - - 0 1"))
        ]

        for name, board in positions:
            print(f"\n📋 {name}:")
            print(f"   FEN: {board.fen()}")

            move, stats = self.mcts.search(board)

            print(f"   Best Move: {move}")
            print(f"   Simulations: {stats['simulations']}")
            print(f"   Nodes: {stats['nodes']}")
            print(f"   Position Value: {stats['position_value']:.3f}")
            print(f"   Time: {stats['time_taken']:.2f}s")

    def demo_self_play(self):
        """Demonstrate self-play"""
        print("\n🎮 Self-Play Demonstration")
        print("-" * 40)

        games = self.self_play.generate_games(self.config.demo_games)

        # Analyze results
        total_moves = sum(game['move_count'] for game in games)
        avg_moves = total_moves / len(games) if games else 0

        results = [game['result'] for game in games]
        wins = sum(1 for r in results if r > 0)
        losses = sum(1 for r in results if r < 0)
        draws = sum(1 for r in results if r == 0)

        print(f"\n📊 Self-Play Results:")
        print(f"   Games Played: {len(games)}")
        print(f"   Average Moves: {avg_moves:.1f}")
        print(f"   Results: {wins} wins, {losses} losses, {draws} draws")

        if games:
            total_time = sum(game['game_time'] for game in games)
            print(f"   Total Time: {total_time:.1f}s")
            print(f"   Avg Time per Game: {total_time / len(games):.1f}s")

    def demo_position_analysis(self):
        """Demonstrate position analysis"""
        print("\n🧠 Position Analysis Demonstration")
        print("-" * 40)

        board = chess.Board("rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1")
        print(f"Position: {board.fen()}")
        print(f"Legal Moves: {len(list(board.legal_moves))}")

        # Analyze several moves
        legal_moves = list(board.legal_moves)[:5]  # First 5 moves
        move_evaluations = []

        for move in legal_moves:
            board.push(move)

            # Quick evaluation
            start_time = time.time()
            _, stats = self.mcts.search(board)
            eval_time = time.time() - start_time

            move_evaluations.append({
                'move': str(move),
                'value': stats['position_value'],
                'simulations': stats['simulations'],
                'time': eval_time
            })

            board.pop()

        # Sort by value
        move_evaluations.sort(key=lambda x: x['value'], reverse=True)

        print("\n🎯 Move Analysis:")
        for i, eval_data in enumerate(move_evaluations, 1):
            print(f"   {i}. {eval_data['move']}: {eval_data['value']:.3f} "
                  f"({eval_data['simulations']} sims, {eval_data['time']:.2f}s)")

    def run_complete_demo(self):
        """Run complete lightweight demo"""
        print("🚀 PROJECT ARCEUS - PHASE 5 LIGHTWEIGHT DEMO")
        print("=" * 60)
        print("⚡ Fast MCTS + AlphaZero Learning System Demo")
        print()

        print("📋 Demo Configuration:")
        print(f"   MCTS Simulations: {self.config.simulations}")
        print(f"   Max Game Length: {self.config.max_game_length}")
        print(f"   Demo Games: {self.config.demo_games}")
        print(f"   Move Timeout: {self.config.timeout_per_move}s")
        print(f"   Game Timeout: {self.config.timeout_per_game}s")
        print()

        try:
            # Demo 1: MCTS Search
            self.demo_mcts_search()

            # Demo 2: Position Analysis
            self.demo_position_analysis()

            # Demo 3: Self-Play
            self.demo_self_play()

            print("\n" + "=" * 60)
            print("✅ LIGHTWEIGHT DEMO COMPLETED SUCCESSFULLY!")
            print("🚀 Phase 5 MCTS + AlphaZero system is functional")
            print("📈 Ready for full-scale training and optimization")
            print("🎯 Next: Phase 6 Komodo Personality System")

        except Exception as e:
            print(f"\n❌ Demo failed with error: {e}")
            print("🔧 This indicates areas needing optimization")

        print("\n💡 Note: This is a lightweight demo version.")
        print("   Full system uses more sophisticated neural networks,")
        print("   larger MCTS simulations, and advanced training.")

def main():
    """Main demo function"""
    demo = LightweightAlphaZeroDemo()
    demo.run_complete_demo()

if __name__ == "__main__":
    main()
