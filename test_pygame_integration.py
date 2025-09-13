"""
Test script for pygame chess engine integration
This script tests the basic functionality before running the full game
"""

import sys
import os
import pygame
import chess

def test_pygame_installation():
    """Test if pygame is properly installed"""
    try:
        pygame.init()
        print("✓ Pygame installation: OK")
        return True
    except Exception as e:
        print(f"✗ Pygame installation: FAILED - {e}")
        return False

def test_chess_library():
    """Test if python-chess library is available"""
    try:
        board = chess.Board()
        moves = list(board.legal_moves)
        print(f"✓ Chess library: OK - {len(moves)} legal moves in starting position")
        return True
    except Exception as e:
        print(f"✗ Chess library: FAILED - {e}")
        return False

def test_engine_imports():
    """Test if chess engine modules can be imported"""
    engines_status = {}

    # Test basic chess engine
    try:
        from chess_engine import ChessEngine
        engine = ChessEngine()
        engines_status['ChessEngine'] = 'OK'
        print("✓ ChessEngine: OK")
    except Exception as e:
        engines_status['ChessEngine'] = f'FAILED - {e}'
        print(f"✗ ChessEngine: FAILED - {e}")

    # Test advanced AI engine
    try:
        from ai_engine_integration import ArceusAIEngine
        engines_status['ArceusAIEngine'] = 'OK'
        print("✓ ArceusAIEngine: OK")
    except Exception as e:
        engines_status['ArceusAIEngine'] = f'FAILED - {e}'
        print(f"✗ ArceusAIEngine: FAILED - {e}")

    # Test CIBA engine
    try:
        from ciba_main import CIBAMaster
        engines_status['CIBAMaster'] = 'OK'
        print("✓ CIBAMaster: OK")
    except Exception as e:
        engines_status['CIBAMaster'] = f'FAILED - {e}'
        print(f"✗ CIBAMaster: FAILED - {e}")

    return engines_status

def test_pygame_resources():
    """Test if pygame-chess resources are available"""
    resources = {
        'board.png': os.path.join('pygame-chess', 'res', 'board.png'),
        'pieces.png': os.path.join('pygame-chess', 'res', 'pieces.png'),
        'chess_icon.png': os.path.join('pygame-chess', 'res', 'chess_icon.png')
    }

    available_resources = {}
    for name, path in resources.items():
        if os.path.exists(path):
            available_resources[name] = 'OK'
            print(f"✓ Resource {name}: OK")
        else:
            available_resources[name] = 'MISSING'
            print(f"✗ Resource {name}: MISSING - {path}")

    return available_resources

def test_basic_engine_move():
    """Test if basic engine can generate a move"""
    try:
        from chess_engine import ChessEngine
        engine = ChessEngine()
        board = chess.Board()

        # Try to get a move
        move, score = engine.search(board, depth=2, time_limit=1.0)

        if move and move in board.legal_moves:
            print(f"✓ Engine move generation: OK - suggested {move} (score: {score})")
            return True
        else:
            print("✗ Engine move generation: FAILED - invalid move returned")
            return False
    except Exception as e:
        print(f"✗ Engine move generation: FAILED - {e}")
        return False

def test_pygame_display():
    """Test if pygame can create a display"""
    try:
        pygame.init()
        screen = pygame.display.set_mode((400, 400))
        pygame.display.set_caption("Test")

        # Draw something simple
        screen.fill((255, 255, 255))
        pygame.draw.circle(screen, (0, 0, 0), (200, 200), 50)
        pygame.display.flip()

        # Wait briefly then close
        pygame.time.wait(500)
        pygame.quit()

        print("✓ Pygame display: OK")
        return True
    except Exception as e:
        print(f"✗ Pygame display: FAILED - {e}")
        return False

def create_minimal_integration_test():
    """Create a minimal version of the integration for testing"""
    try:
        from pygame_engine_integration import PygameChessUI

        # Test instantiation
        game = PygameChessUI(engine_type="basic")
        print("✓ PygameChessUI instantiation: OK")

        # Test basic methods
        coords = game.square_to_coords(chess.A1)
        square = game.coords_to_square(coords[0], coords[1])

        if square == chess.A1:
            print("✓ Coordinate conversion: OK")
        else:
            print("✗ Coordinate conversion: FAILED")
            return False

        return True
    except Exception as e:
        print(f"✗ PygameChessUI integration: FAILED - {e}")
        return False

def main():
    """Run all tests"""
    print("Chess Engine Pygame Integration - Test Suite")
    print("=" * 50)

    tests = [
        ("Pygame Installation", test_pygame_installation),
        ("Chess Library", test_chess_library),
        ("Pygame Display", test_pygame_display),
        ("Engine Imports", test_engine_imports),
        ("Pygame Resources", test_pygame_resources),
        ("Basic Engine Move", test_basic_engine_move),
        ("Integration Test", create_minimal_integration_test)
    ]

    results = {}
    passed = 0
    total = len(tests)

    for test_name, test_func in tests:
        print(f"\n--- Testing {test_name} ---")
        try:
            result = test_func()
            results[test_name] = result
            if result:
                passed += 1
        except Exception as e:
            print(f"✗ {test_name}: EXCEPTION - {e}")
            results[test_name] = False

    # Summary
    print("\n" + "=" * 50)
    print("TEST SUMMARY")
    print("=" * 50)

    for test_name, result in results.items():
        status = "PASS" if result else "FAIL"
        print(f"{test_name:.<30} {status}")

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("🎉 All tests passed! Ready to run the full integration.")
        print("\nTo start the game, run:")
        print("python pygame_engine_integration.py")
    else:
        print("⚠️  Some tests failed. Check the issues above before running the full game.")

        # Provide suggestions based on failed tests
        if not results.get("Pygame Installation", True):
            print("\n💡 Install pygame: pip install pygame")

        if not results.get("Chess Library", True):
            print("💡 Install python-chess: pip install chess")

        if not results.get("Pygame Resources", True):
            print("💡 Make sure pygame-chess directory is present with resources")

        if not results.get("Engine Imports", True):
            print("💡 Some engine modules may not be available - basic engine will be used as fallback")

if __name__ == "__main__":
    main()
