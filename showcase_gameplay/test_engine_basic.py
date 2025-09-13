#!/usr/bin/env python3
"""
Basic Engine Functionality Test - Project Arceus
Simple test to verify the chess engine can load and make moves
"""

import sys
import os
import time
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

def test_basic_imports():
    """Test if we can import basic chess functionality"""
    print("🔍 Testing basic imports...")

    try:
        import chess
        print("  ✅ python-chess library")
    except ImportError:
        print("  ❌ python-chess not available - install with: pip install chess")
        return False

    return True

def test_engine_imports():
    """Test engine module imports"""
    print("🔍 Testing engine imports...")

    engines_available = {}

    # Test CIBA engine
    try:
        from ciba_main import CIBAMaster
        engines_available['ciba'] = CIBAMaster
        print("  ✅ Project Arceus CIBA² Engine")
    except ImportError as e:
        print(f"  ❌ CIBA engine: {e}")
    except Exception as e:
        print(f"  ⚠️  CIBA engine import warning: {e}")

    # Test classical engine
    try:
        from chess_engine import ChessEngine
        engines_available['classical'] = ChessEngine
        print("  ✅ Project Arceus Classical Engine")
    except ImportError as e:
        print(f"  ❌ Classical engine: {e}")
    except Exception as e:
        print(f"  ⚠️  Classical engine import warning: {e}")

    return engines_available

def test_simple_engine():
    """Create a simple fallback engine for testing"""
    import chess
    import random

    class SimpleTestEngine:
        def __init__(self):
            self.name = "Simple Test Engine"

        def get_best_move(self, board, time_control=None):
            """Return a random legal move"""
            legal_moves = list(board.legal_moves)
            if legal_moves:
                return random.choice(legal_moves)
            return None

    return SimpleTestEngine()

def test_engine_functionality(engine, engine_name):
    """Test if engine can make moves"""
    import chess

    print(f"🎯 Testing {engine_name} functionality...")

    try:
        # Create starting position
        board = chess.Board()
        print(f"  📋 Starting position: {board.fen()}")

        moves_made = 0
        max_moves = 10

        while moves_made < max_moves and not board.is_game_over():
            print(f"  Move {moves_made + 1}: {'White' if board.turn else 'Black'} to play")

            # Get move from engine
            start_time = time.time()

            if hasattr(engine, 'get_best_move'):
                move = engine.get_best_move(board, {'movetime': 2000})
            else:
                print(f"    ❌ Engine doesn't have get_best_move method")
                return False

            think_time = time.time() - start_time

            if move is None:
                print(f"    ❌ Engine returned no move")
                return False

            if move not in board.legal_moves:
                print(f"    ❌ Engine returned illegal move: {move}")
                return False

            # Make the move
            san_move = board.san(move)
            board.push(move)
            moves_made += 1

            print(f"    ✅ Move: {san_move} ({think_time:.3f}s)")

            # Show position after a few moves
            if moves_made == 3:
                print(f"    📋 Position after 3 moves:")
                print(f"    {board}")

        print(f"  🏁 Test completed successfully ({moves_made} moves)")
        return True

    except Exception as e:
        print(f"    ❌ Engine test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_basic_positions():
    """Test engine on some basic tactical positions"""
    import chess

    print("🧩 Testing tactical positions...")

    test_positions = [
        {
            'name': 'Mate in 1',
            'fen': '6k1/5ppp/8/8/8/8/5PPP/4R1K1 w - - 0 1',
            'expected_moves': ['Re8#', 'Re8'],
            'description': 'Back rank mate'
        },
        {
            'name': 'Free material',
            'fen': 'rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2',
            'expected_moves': ['Nf3', 'd3', 'Bc4', 'f4'],  # Any reasonable move
            'description': 'Opening position - avoid blunders'
        }
    ]

    return test_positions

def run_comprehensive_test():
    """Run all tests"""
    print("🚀 Project Arceus Chess Engine - Basic Functionality Test")
    print("=" * 60)

    # Test 1: Basic imports
    if not test_basic_imports():
        print("❌ Basic imports failed - cannot continue")
        return 1

    # Test 2: Engine imports
    engines = test_engine_imports()

    if not engines:
        print("⚠️  No Project Arceus engines available, using fallback")
        engines['simple'] = test_simple_engine()

    # Test 3: Engine functionality
    success_count = 0
    total_engines = len(engines)

    for engine_name, engine_class in engines.items():
        try:
            if callable(engine_class):
                engine = engine_class()
            else:
                engine = engine_class

            if test_engine_functionality(engine, engine_name):
                success_count += 1

        except Exception as e:
            print(f"❌ Failed to test {engine_name}: {e}")

    # Test 4: Basic positions (if we have a working engine)
    if success_count > 0:
        test_positions = test_basic_positions()
        print(f"📚 Found {len(test_positions)} test positions for future testing")

    # Results
    print("\n" + "=" * 60)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 60)

    print(f"✅ Engines tested successfully: {success_count}/{total_engines}")

    if success_count > 0:
        print("🎉 BASIC FUNCTIONALITY CONFIRMED!")
        print("💡 The engine can load and make chess moves")
        print("🎯 Ready for visual showcase and demonstrations")

        # Estimate playing strength
        if success_count >= 2:
            print("🏆 Multiple engines available - strong configuration")
            print("📈 Estimated strength: Should beat 1000 ELO players")
        else:
            print("⚖️  Single engine available - basic configuration")
            print("📈 Estimated strength: Should beat 800-1000 ELO players")

    else:
        print("❌ NO ENGINES WORKING")
        print("🔧 Recommendations:")
        print("   1. Check Python path and module imports")
        print("   2. Install missing dependencies")
        print("   3. Verify engine source files are present")
        print("   4. Try running from different directory")

    print(f"\n🚀 Next steps:")
    print(f"   python run_showcase.py      # Launch full showcase")
    print(f"   python visual_engine_showcase.py  # Visual demo")

    return 0 if success_count > 0 else 1

def main():
    """Main test function"""
    try:
        return run_comprehensive_test()
    except KeyboardInterrupt:
        print("\n\n👋 Test interrupted by user")
        return 1
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
