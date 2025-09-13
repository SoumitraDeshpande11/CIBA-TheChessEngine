#!/usr/bin/env python3
"""
Simple Chess Engine Battle Starter
Quick launcher for AI vs AI chess battles
"""

import os
import sys

def main():
    print("🏆 CHESS ENGINE BATTLE ARENA 🏆")
    print("=" * 50)
    print("Watch your chess engines battle each other!")
    print()

    print("Available battle modes:")
    print("1. Quick Battle (Basic engines, 2s thinking)")
    print("2. Advanced Battle (AI engines, 5s thinking)")
    print("3. Tournament Battle (Best engines, 10s thinking)")
    print()

    try:
        choice = input("Choose battle mode (1-3) or Enter for Quick: ").strip()

        if choice == "2":
            engine_type = "advanced"
            thinking_time = 5.0
            print("🧠 Starting Advanced AI Battle...")
        elif choice == "3":
            engine_type = "ciba"
            thinking_time = 10.0
            print("🏆 Starting Tournament Battle...")
        else:
            engine_type = "basic"
            thinking_time = 2.0
            print("⚡ Starting Quick Battle...")

        print(f"Thinking time: {thinking_time} seconds per move")
        print()
        print("Game Controls:")
        print("- SPACE: New game")
        print("- A: Toggle auto-play")
        print("- ESC: Exit")
        print()
        input("Press Enter to launch the battle...")

        # Import and run the game
        try:
            from pygame_engine_integration import PygameChessUI

            game = PygameChessUI(engine_type=engine_type)
            game.thinking_time = thinking_time
            game.auto_play = True

            print("🚀 Battle starting! Close window to exit.")
            game.run()

        except ImportError as e:
            print(f"❌ Could not import game: {e}")
            print("Make sure pygame_engine_integration.py is in the same directory")
        except Exception as e:
            print(f"❌ Game error: {e}")

    except KeyboardInterrupt:
        print("\n👋 Battle cancelled!")
    except Exception as e:
        print(f"❌ Error: {e}")

    print("\nThanks for playing! ♟️")

if __name__ == "__main__":
    main()
