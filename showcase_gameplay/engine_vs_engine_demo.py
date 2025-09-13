#!/usr/bin/env python3
"""
Engine vs Engine Demonstration - Project Arceus
Automated gameplay showcase showing the engine playing against itself
"""

import chess
import chess.pgn
import sys
import os
import time
import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime
import asyncio

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Engine imports with fallbacks
ENGINE_AVAILABLE = False
try:
    from ciba_main import CIBAMaster
    from chess_engine import ChessEngine
    ENGINE_AVAILABLE = True
    print("✅ Project Arceus engine modules loaded successfully")
except ImportError as e:
    print(f"⚠️  Engine modules not available: {e}")
    print("🔄 Running with fallback engines")


class SimpleEngine:
    """Simple fallback engine for demonstration"""

    def __init__(self, name: str, style: str = "balanced"):
        self.name = name
        self.style = style
        self.nodes_searched = 0
        self.search_depth = 4

        # Style parameters
        if style == "aggressive":
            self.aggression = 1.5
            self.piece_values = {'p': 1, 'n': 3.2, 'b': 3.3, 'r': 5.1, 'q': 9.5}
        elif style == "defensive":
            self.aggression = 0.7
            self.piece_values = {'p': 1.1, 'n': 3, 'b': 3.1, 'r': 5, 'q': 8.8}
        else:  # balanced
            self.aggression = 1.0
            self.piece_values = {'p': 1, 'n': 3, 'b': 3, 'r': 5, 'q': 9}

    def get_best_move(self, board: chess.Board, time_control: Dict = None) -> Optional[chess.Move]:
        """Get best move using minimax with alpha-beta pruning"""
        time_limit = 2.0
        if time_control and 'movetime' in time_control:
            time_limit = time_control['movetime'] / 1000.0

        start_time = time.time()
        self.nodes_searched = 0

        best_move, _ = self._minimax(board, self.search_depth, float('-inf'), float('inf'),
                                   board.turn, start_time, time_limit)
        return best_move

    def _minimax(self, board: chess.Board, depth: int, alpha: float, beta: float,
                maximizing: bool, start_time: float, time_limit: float) -> tuple:
        """Minimax search with alpha-beta pruning"""
        if time.time() - start_time > time_limit:
            return None, self._evaluate_position(board)

        if depth == 0 or board.is_game_over():
            return None, self._evaluate_position(board)

        self.nodes_searched += 1
        legal_moves = list(board.legal_moves)

        if maximizing:
            max_eval = float('-inf')
            best_move = None

            for move in legal_moves:
                board.push(move)
                _, eval_score = self._minimax(board, depth - 1, alpha, beta, False,
                                            start_time, time_limit)
                board.pop()

                if eval_score > max_eval:
                    max_eval = eval_score
                    best_move = move

                alpha = max(alpha, eval_score)
                if beta <= alpha:
                    break  # Alpha-beta pruning

            return best_move, max_eval
        else:
            min_eval = float('inf')
            best_move = None

            for move in legal_moves:
                board.push(move)
                _, eval_score = self._minimax(board, depth - 1, alpha, beta, True,
                                            start_time, time_limit)
                board.pop()

                if eval_score < min_eval:
                    min_eval = eval_score
                    best_move = move

                beta = min(beta, eval_score)
                if beta <= alpha:
                    break  # Alpha-beta pruning

            return best_move, min_eval

    def _evaluate_position(self, board: chess.Board) -> float:
        """Evaluate current position"""
        if board.is_checkmate():
            return -9999 if board.turn else 9999
        if board.is_stalemate() or board.is_insufficient_material():
            return 0

        score = 0

        # Material evaluation
        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if piece:
                value = self.piece_values.get(piece.symbol().lower(), 0)
                if piece.color:  # White
                    score += value
                else:  # Black
                    score -= value

        # Style adjustments
        if self.style == "aggressive":
            # Prefer forward pawns and pieces
            for square in chess.SQUARES:
                piece = board.piece_at(square)
                if piece and piece.piece_type == chess.PAWN:
                    rank = square // 8
                    if piece.color:  # White pawns
                        score += (rank - 1) * 0.1 * self.aggression
                    else:  # Black pawns
                        score -= (6 - rank) * 0.1 * self.aggression

        elif self.style == "defensive":
            # Prefer king safety
            white_king = board.king(chess.WHITE)
            black_king = board.king(chess.BLACK)

            if white_king:
                # Penalty for exposed king
                king_file = white_king % 8
                if king_file > 2 and king_file < 5:  # Center files
                    score -= 0.5

            if black_king:
                king_file = black_king % 8
                if king_file > 2 and king_file < 5:  # Center files
                    score += 0.5

        return score


class EngineVsEngineDemo:
    """Demonstration of engine playing against itself"""

    def __init__(self):
        self.games_played = 0
        self.results = {"white_wins": 0, "black_wins": 0, "draws": 0}
        self.game_records = []

        # Initialize engines
        self.engines = self._initialize_engines()

    def _initialize_engines(self) -> Dict[str, Any]:
        """Initialize available engines"""
        engines = {}

        if ENGINE_AVAILABLE:
            try:
                # Try to create Project Arceus engines with different configurations
                engines["arceus_tactical"] = CIBAMaster()
                print("✅ Arceus Tactical engine ready")
            except Exception as e:
                print(f"⚠️  Arceus engine failed: {e}")

            try:
                engines["arceus_classical"] = ChessEngine()
                print("✅ Arceus Classical engine ready")
            except Exception as e:
                print(f"⚠️  Classical engine failed: {e}")

        # Add fallback engines with different styles
        engines["aggressive"] = SimpleEngine("Aggressive Engine", "aggressive")
        engines["defensive"] = SimpleEngine("Defensive Engine", "defensive")
        engines["balanced"] = SimpleEngine("Balanced Engine", "balanced")

        print(f"📊 {len(engines)} engines available for demonstration")
        return engines

    def play_game(self, white_engine_name: str, black_engine_name: str,
                  time_control: Dict = None, show_moves: bool = True) -> Dict[str, Any]:
        """Play a single game between two engines"""

        if time_control is None:
            time_control = {"movetime": 2000}  # 2 seconds per move

        board = chess.Board()
        game = chess.pgn.Game()

        white_engine = self.engines[white_engine_name]
        black_engine = self.engines[black_engine_name]

        # Set up game headers
        game.headers["Event"] = "Project Arceus Engine Demonstration"
        game.headers["Date"] = datetime.now().strftime("%Y.%m.%d")
        game.headers["White"] = getattr(white_engine, 'name', white_engine_name)
        game.headers["Black"] = getattr(black_engine, 'name', black_engine_name)

        node = game
        move_count = 0
        game_start_time = time.time()
        move_times = []

        print(f"\n🎮 Game {self.games_played + 1}: {white_engine_name} (White) vs {black_engine_name} (Black)")
        print("=" * 60)

        if show_moves:
            print(f"Starting position:\n{board}\n")

        while not board.is_game_over() and move_count < 200:  # Limit game length
            current_engine = white_engine if board.turn else black_engine
            engine_name = white_engine_name if board.turn else black_engine_name

            if show_moves:
                player = "White" if board.turn else "Black"
                print(f"Move {board.fullmove_number}, {player} ({engine_name}) thinking...")

            # Get move from engine
            move_start = time.time()
            try:
                move = current_engine.get_best_move(board, time_control)
                move_time = time.time() - move_start
                move_times.append(move_time)

                if move and move in board.legal_moves:
                    board.push(move)
                    node = node.add_variation(move)
                    move_count += 1

                    if show_moves:
                        nodes_searched = getattr(current_engine, 'nodes_searched', 0)
                        nps = int(nodes_searched / max(move_time, 0.001))

                        print(f"  Move: {move} ({move_time:.2f}s, {nodes_searched} nodes, {nps:,} NPS)")

                        # Show position after significant moves
                        if board.is_check():
                            print("  CHECK!")

                        if move_count % 10 == 0 or board.is_game_over():
                            print(f"  Position after move {move_count}:")
                            print(f"  {board.fen()}")
                            print()
                else:
                    print(f"❌ Engine {engine_name} returned invalid move: {move}")
                    break

            except Exception as e:
                print(f"❌ Engine {engine_name} error: {e}")
                break

        # Game result
        result = board.result()
        game_duration = time.time() - game_start_time

        game_record = {
            "game_number": self.games_played + 1,
            "white": white_engine_name,
            "black": black_engine_name,
            "result": result,
            "moves": move_count,
            "duration": game_duration,
            "average_move_time": sum(move_times) / len(move_times) if move_times else 0,
            "final_position": board.fen(),
            "pgn": str(game)
        }

        # Update statistics
        if result == "1-0":
            self.results["white_wins"] += 1
        elif result == "0-1":
            self.results["black_wins"] += 1
        else:
            self.results["draws"] += 1

        self.games_played += 1
        self.game_records.append(game_record)

        # Print game summary
        print("\n" + "="*60)
        print(f"🏁 Game {self.games_played} Complete!")
        print(f"Result: {result}")

        if result == "1-0":
            print(f"🏆 {white_engine_name} (White) wins!")
        elif result == "0-1":
            print(f"🏆 {black_engine_name} (Black) wins!")
        else:
            print("🤝 Draw!")

        print(f"Moves played: {move_count}")
        print(f"Game duration: {game_duration:.1f} seconds")
        print(f"Average time per move: {sum(move_times) / len(move_times):.2f}s")

        if board.is_checkmate():
            winner = "Black" if board.turn else "White"
            print(f"Finish: Checkmate! {winner} wins.")
        elif board.is_stalemate():
            print("Finish: Stalemate!")
        elif board.is_insufficient_material():
            print("Finish: Draw by insufficient material")
        elif board.is_seventyfive_moves():
            print("Finish: Draw by 75-move rule")
        elif board.is_fivefold_repetition():
            print("Finish: Draw by fivefold repetition")

        return game_record

    def run_tournament(self, num_games: int = 4, show_moves: bool = False):
        """Run a tournament between available engines"""

        print("🏆 Project Arceus Engine Tournament")
        print("=" * 50)
        print(f"Engines: {list(self.engines.keys())}")
        print(f"Games per matchup: {num_games}")
        print()

        engine_names = list(self.engines.keys())
        matchups = []

        # Create all possible matchups
        for i, white in enumerate(engine_names):
            for j, black in enumerate(engine_names):
                if i != j:  # Don't play against self
                    matchups.append((white, black))

        total_games = min(num_games, len(matchups))
        print(f"🎮 Playing {total_games} games...")

        for game_num in range(total_games):
            white_engine, black_engine = matchups[game_num % len(matchups)]

            time_control = {"movetime": 1000}  # 1 second for tournament

            try:
                self.play_game(white_engine, black_engine, time_control, show_moves)
                time.sleep(1)  # Brief pause between games
            except Exception as e:
                print(f"❌ Game {game_num + 1} failed: {e}")

        self.print_tournament_summary()

    def run_showcase(self, detailed: bool = True):
        """Run a comprehensive showcase"""

        print("🚀 Project Arceus Chess Engine Showcase")
        print("=" * 60)
        print()

        # Single game with detailed output
        if detailed:
            print("🎯 Detailed Game Demonstration")
            print("-" * 30)

            engine_names = list(self.engines.keys())
            if len(engine_names) >= 2:
                white = engine_names[0]
                black = engine_names[1] if len(engine_names) > 1 else engine_names[0]

                self.play_game(white, black, {"movetime": 3000}, show_moves=True)
                time.sleep(2)

        # Quick tournament
        print("\n🏆 Quick Tournament")
        print("-" * 20)
        self.run_tournament(num_games=6, show_moves=False)

    def print_tournament_summary(self):
        """Print tournament statistics"""

        print("\n" + "="*60)
        print("📊 TOURNAMENT SUMMARY")
        print("="*60)

        print(f"Total games played: {self.games_played}")
        print(f"White wins: {self.results['white_wins']} ({self.results['white_wins']/max(self.games_played,1)*100:.1f}%)")
        print(f"Black wins: {self.results['black_wins']} ({self.results['black_wins']/max(self.games_played,1)*100:.1f}%)")
        print(f"Draws: {self.results['draws']} ({self.results['draws']/max(self.games_played,1)*100:.1f}%)")

        if self.game_records:
            avg_moves = sum(record['moves'] for record in self.game_records) / len(self.game_records)
            avg_duration = sum(record['duration'] for record in self.game_records) / len(self.game_records)
            avg_move_time = sum(record['average_move_time'] for record in self.game_records) / len(self.game_records)

            print(f"\nGame Statistics:")
            print(f"Average moves per game: {avg_moves:.1f}")
            print(f"Average game duration: {avg_duration:.1f} seconds")
            print(f"Average time per move: {avg_move_time:.2f} seconds")

        # Engine performance
        engine_stats = {}
        for record in self.game_records:
            white = record['white']
            black = record['black']
            result = record['result']

            if white not in engine_stats:
                engine_stats[white] = {'wins': 0, 'losses': 0, 'draws': 0, 'games': 0}
            if black not in engine_stats:
                engine_stats[black] = {'wins': 0, 'losses': 0, 'draws': 0, 'games': 0}

            engine_stats[white]['games'] += 1
            engine_stats[black]['games'] += 1

            if result == '1-0':
                engine_stats[white]['wins'] += 1
                engine_stats[black]['losses'] += 1
            elif result == '0-1':
                engine_stats[black]['wins'] += 1
                engine_stats[white]['losses'] += 1
            else:
                engine_stats[white]['draws'] += 1
                engine_stats[black]['draws'] += 1

        print(f"\n📈 Engine Performance:")
        print(f"{'Engine':<20} {'Games':<6} {'Wins':<5} {'Draws':<5} {'Losses':<6} {'Score':<6}")
        print("-" * 60)

        for engine, stats in sorted(engine_stats.items(),
                                  key=lambda x: x[1]['wins'] + 0.5*x[1]['draws'],
                                  reverse=True):
            if stats['games'] > 0:
                score = (stats['wins'] + 0.5*stats['draws']) / stats['games']
                print(f"{engine:<20} {stats['games']:<6} {stats['wins']:<5} {stats['draws']:<5} {stats['losses']:<6} {score:.3f}")

    def save_results(self, filename: str = None):
        """Save tournament results to JSON file"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"engine_tournament_{timestamp}.json"

        results_data = {
            "timestamp": datetime.now().isoformat(),
            "engines_used": list(self.engines.keys()),
            "total_games": self.games_played,
            "results": self.results,
            "games": self.game_records
        }

        filepath = Path(__file__).parent / filename
        with open(filepath, 'w') as f:
            json.dump(results_data, f, indent=2)

        print(f"💾 Results saved to: {filepath}")


def main():
    """Main demonstration function"""

    print("🏆 Project Arceus Chess Engine - Engine vs Engine Demo")
    print("=" * 60)
    print("This demo showcases the chess engine playing against itself")
    print("and other engines to demonstrate its capabilities.")
    print()

    try:
        demo = EngineVsEngineDemo()

        if len(demo.engines) < 2:
            print("⚠️  Need at least 2 engines for demonstration")
            print("Available engines:", list(demo.engines.keys()))
            return 1

        # Run the showcase
        demo.run_showcase(detailed=True)

        # Save results
        demo.save_results()

        print("\n🎉 Engine vs Engine demonstration complete!")
        print("Check the generated JSON file for detailed results.")

    except Exception as e:
        print(f"❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
