#!/usr/bin/env python3
"""
Chess AI Battle Arena
Enhanced launcher for chess engine battles with multiple options
"""

import os
import sys
import json
import pygame
from datetime import datetime
from typing import Dict, Any, Optional
import threading
import time

# Import the pygame integration
from pygame_engine_integration import PygameChessUI

class ChessAIBattleArena:
    """Main launcher for chess AI battles"""

    def __init__(self):
        self.battle_configs = {
            "quick_battle": {
                "name": "Quick Battle",
                "description": "Fast 2-second thinking time",
                "thinking_time": 2.0,
                "engine_type": "basic"
            },
            "standard_battle": {
                "name": "Standard Battle",
                "description": "Standard 5-second thinking time",
                "thinking_time": 5.0,
                "engine_type": "basic"
            },
            "advanced_battle": {
                "name": "Advanced AI Battle",
                "description": "Advanced engines with 10-second thinking",
                "thinking_time": 10.0,
                "engine_type": "advanced"
            },
            "tournament_battle": {
                "name": "Tournament Battle",
                "description": "CIBA engines with 15-second thinking",
                "thinking_time": 15.0,
                "engine_type": "ciba"
            },
            "blitz_battle": {
                "name": "Blitz Battle",
                "description": "Lightning fast 1-second thinking",
                "thinking_time": 1.0,
                "engine_type": "basic"
            }
        }

        self.match_history = []
        self.load_match_history()

    def display_banner(self):
        """Display the application banner"""
        print("\n" + "=" * 60)
        print("🏆  CHESS AI BATTLE ARENA  🏆")
        print("=" * 60)
        print("Watch AI engines battle against each other!")
        print("Professional chess with visual gameplay")
        print("=" * 60)

    def display_menu(self):
        """Display the main menu"""
        print("\n📋 BATTLE OPTIONS:")
        print("-" * 40)

        for i, (key, config) in enumerate(self.battle_configs.items(), 1):
            print(f"{i}. {config['name']}")
            print(f"   {config['description']}")
            print(f"   Engine: {config['engine_type'].title()}, Time: {config['thinking_time']}s")
            print()

        print("0. Custom Battle Configuration")
        print("h. View Match History")
        print("s. Statistics Summary")
        print("q. Quit")
        print("-" * 40)

    def get_user_choice(self):
        """Get user menu choice"""
        while True:
            try:
                choice = input("Select option: ").strip().lower()
                if choice == 'q':
                    return 'quit'
                elif choice == 'h':
                    return 'history'
                elif choice == 's':
                    return 'stats'
                elif choice == '0':
                    return 'custom'
                elif choice.isdigit():
                    num = int(choice)
                    if 1 <= num <= len(self.battle_configs):
                        keys = list(self.battle_configs.keys())
                        return keys[num - 1]

                print("Invalid choice. Please try again.")
            except (ValueError, KeyboardInterrupt):
                print("\nOperation cancelled.")
                return 'quit'

    def create_custom_battle(self):
        """Create a custom battle configuration"""
        print("\n🔧 CUSTOM BATTLE SETUP")
        print("-" * 30)

        try:
            # Engine type selection
            print("Engine Types:")
            print("1. Basic Engine (Fast, Good for beginners)")
            print("2. Advanced Engine (Neural Network + MCTS)")
            print("3. CIBA Engine (Tournament Level)")

            engine_choice = input("Choose engine type (1-3): ").strip()
            engine_map = {"1": "basic", "2": "advanced", "3": "ciba"}
            engine_type = engine_map.get(engine_choice, "basic")

            # Thinking time
            time_input = input("Thinking time per move (1-60 seconds): ").strip()
            try:
                thinking_time = float(time_input)
                thinking_time = max(1.0, min(60.0, thinking_time))
            except ValueError:
                thinking_time = 5.0
                print(f"Invalid time, using default: {thinking_time}s")

            # Game mode
            print("\nGame Modes:")
            print("1. AI vs AI (Auto-play)")
            print("2. Human vs AI")
            print("3. Human vs Human")

            mode_choice = input("Choose game mode (1-3): ").strip()
            mode_map = {"1": "ai_vs_ai", "2": "human_vs_ai", "3": "human_vs_human"}
            game_mode = mode_map.get(mode_choice, "ai_vs_ai")

            return {
                "engine_type": engine_type,
                "thinking_time": thinking_time,
                "game_mode": game_mode,
                "name": f"Custom {engine_type.title()} Battle",
                "description": f"Custom battle with {thinking_time}s thinking time"
            }

        except KeyboardInterrupt:
            print("\nCustom battle cancelled.")
            return None

    def show_match_history(self):
        """Display recent match history"""
        print("\n📊 RECENT MATCH HISTORY")
        print("-" * 50)

        if not self.match_history:
            print("No matches played yet.")
            return

        # Show last 10 matches
        recent_matches = self.match_history[-10:]

        for i, match in enumerate(reversed(recent_matches), 1):
            timestamp = match.get('timestamp', 'Unknown')
            winner = match.get('winner', 'Draw')
            moves = match.get('moves', 0)
            engine_white = match.get('engine_white', 'Unknown')
            engine_black = match.get('engine_black', 'Unknown')

            print(f"{i:2d}. {timestamp}")
            print(f"    {engine_white} vs {engine_black}")
            print(f"    Winner: {winner}, Moves: {moves}")
            print()

    def show_statistics(self):
        """Display battle statistics"""
        print("\n📈 BATTLE STATISTICS")
        print("-" * 40)

        if not self.match_history:
            print("No matches played yet.")
            return

        total_games = len(self.match_history)
        white_wins = sum(1 for m in self.match_history if m.get('winner') == 'White')
        black_wins = sum(1 for m in self.match_history if m.get('winner') == 'Black')
        draws = sum(1 for m in self.match_history if m.get('winner') is None or m.get('winner') == 'Draw')

        avg_moves = sum(m.get('moves', 0) for m in self.match_history) / total_games if total_games > 0 else 0

        # Engine statistics
        engine_stats = {}
        for match in self.match_history:
            white_engine = match.get('engine_white', 'Unknown')
            black_engine = match.get('engine_black', 'Unknown')
            winner = match.get('winner')

            if white_engine not in engine_stats:
                engine_stats[white_engine] = {'games': 0, 'wins': 0}
            if black_engine not in engine_stats:
                engine_stats[black_engine] = {'games': 0, 'wins': 0}

            engine_stats[white_engine]['games'] += 1
            engine_stats[black_engine]['games'] += 1

            if winner == 'White':
                engine_stats[white_engine]['wins'] += 1
            elif winner == 'Black':
                engine_stats[black_engine]['wins'] += 1

        print(f"Total Games Played: {total_games}")
        print(f"White Victories: {white_wins} ({white_wins/total_games*100:.1f}%)")
        print(f"Black Victories: {black_wins} ({black_wins/total_games*100:.1f}%)")
        print(f"Draws: {draws} ({draws/total_games*100:.1f}%)")
        print(f"Average Game Length: {avg_moves:.1f} moves")
        print()

        if engine_stats:
            print("Engine Performance:")
            for engine, stats in engine_stats.items():
                win_rate = stats['wins'] / stats['games'] * 100 if stats['games'] > 0 else 0
                print(f"  {engine}: {stats['wins']}/{stats['games']} ({win_rate:.1f}%)")

    def load_match_history(self):
        """Load match history from game logs"""
        logs_dir = "game_logs"
        if not os.path.exists(logs_dir):
            return

        try:
            for filename in sorted(os.listdir(logs_dir)):
                if filename.endswith('.json'):
                    filepath = os.path.join(logs_dir, filename)
                    try:
                        with open(filepath, 'r') as f:
                            match_data = json.load(f)
                            self.match_history.append(match_data)
                    except Exception as e:
                        continue  # Skip corrupted files
        except Exception as e:
            print(f"Warning: Could not load match history: {e}")

    def start_battle(self, config):
        """Start a chess battle with the given configuration"""
        print(f"\n🎮 Starting {config['name']}...")
        print(f"📝 {config['description']}")
        print(f"⚡ Thinking time: {config['thinking_time']}s")
        print(f"🤖 Engine: {config['engine_type'].title()}")
        print()
        print("Controls during game:")
        print("  SPACE - New Game")
        print("  A - Toggle Auto-play")
        print("  ESC - Exit to menu")
        print()

        input("Press Enter to start the battle...")

        try:
            # Create and configure the game
            game = PygameChessUI(engine_type=config['engine_type'])
            game.thinking_time = config['thinking_time']
            game.game_mode = config.get('game_mode', 'ai_vs_ai')
            game.auto_play = True  # Start with auto-play enabled

            print(f"🚀 Launching {config['name']}!")
            print("Close the game window to return to menu.")

            # Run the game
            game.run()

            # Update match history after game ends
            self.load_match_history()

        except KeyboardInterrupt:
            print("\n⏹️  Battle interrupted by user.")
        except Exception as e:
            print(f"❌ Battle error: {e}")
            import traceback
            traceback.print_exc()

    def run(self):
        """Main application loop"""
        self.display_banner()

        while True:
            try:
                self.display_menu()
                choice = self.get_user_choice()

                if choice == 'quit':
                    print("\n👋 Thanks for using Chess AI Battle Arena!")
                    print("May your algorithms be ever victorious! ♟️")
                    break
                elif choice == 'history':
                    self.show_match_history()
                    input("\nPress Enter to continue...")
                elif choice == 'stats':
                    self.show_statistics()
                    input("\nPress Enter to continue...")
                elif choice == 'custom':
                    custom_config = self.create_custom_battle()
                    if custom_config:
                        self.start_battle(custom_config)
                elif choice in self.battle_configs:
                    config = self.battle_configs[choice]
                    self.start_battle(config)
                else:
                    print("Unknown option. Please try again.")

            except KeyboardInterrupt:
                print("\n\n👋 Goodbye!")
                break
            except Exception as e:
                print(f"\n❌ Unexpected error: {e}")
                print("Returning to main menu...")
                continue

def main():
    """Main entry point"""
    # Check if we can run the application
    try:
        import pygame
        import chess
    except ImportError as e:
        print(f"❌ Missing required dependency: {e}")
        print("Please install required packages:")
        print("  pip install pygame chess")
        return

    # Create and run the battle arena
    arena = ChessAIBattleArena()
    arena.run()

if __name__ == "__main__":
    main()
