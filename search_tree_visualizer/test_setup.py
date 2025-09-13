#!/usr/bin/env python3
"""
Chess Search Tree Visualizer Setup Validation
"""

import sys
import os
import time
import json
from pathlib import Path

# Add project directories to path
script_dir = Path(__file__).parent
sys.path.insert(0, str(script_dir.parent))
sys.path.insert(0, str(script_dir / 'backend'))

def test_imports():
    """Test that all required modules can be imported"""
    print("🔍 Testing imports...")

    tests = [
        ("fastapi", "FastAPI web framework"),
        ("uvicorn", "ASGI server"),
        ("websockets", "WebSocket support"),
        ("chess", "Python chess library"),
        ("pydantic", "Data validation"),
        ("asyncio", "Async support")
    ]

    failed = []

    for module, description in tests:
        try:
            __import__(module.replace('-', '_'))
            print(f"  ✓ {module} - {description}")
        except ImportError as e:
            print(f"  ✗ {module} - {description} - ERROR: {e}")
            failed.append(module)

    return failed

def test_chess_engine():
    """Test chess engine functionality"""
    print("\n🔍 Testing chess engine...")

    try:
        from chess_engine import ChessEngine
        import chess

        # Create engine
        engine = ChessEngine()
        print("  ✓ Engine created successfully")

        # Test basic search
        board = chess.Board()
        best_move, score = engine.search(board, 3, 1.0)

        if best_move:
            print(f"  ✓ Basic search works - Move: {best_move}, Score: {score}")
        else:
            print("  ⚠ Search completed but no move found")

        return True

    except Exception as e:
        print(f"  ✗ Chess engine test failed: {e}")
        return False

def test_instrumented_engine():
    """Test instrumented engine for visualization"""
    print("\n🔍 Testing instrumented engine...")

    try:
        from instrumented_engine import InstrumentedChessEngine
        from protocol import search_tree_protocol
        import chess

        # Create instrumented engine
        engine = InstrumentedChessEngine()
        print("  ✓ Instrumented engine created")

        # Test event capture
        events_captured = []

        def capture_events(events):
            events_captured.extend(events)

        search_tree_protocol.subscribe_to_events(capture_events)

        # Run short search
        board = chess.Board()
        best_move, score = engine.search_with_visualization(board, 2, 0.5)

        # Wait for events
        time.sleep(0.1)

        if events_captured:
            print(f"  ✓ Events captured: {len(events_captured)} events")

            # Show event types
            event_types = set(event.event_type.value if hasattr(event, 'event_type') else 'unknown'
                            for event in events_captured)
            print(f"  ✓ Event types: {', '.join(sorted(event_types))}")
        else:
            print("  ⚠ No events captured")

        return True

    except Exception as e:
        print(f"  ✗ Instrumented engine test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_protocol():
    """Test event protocol"""
    print("\n🔍 Testing event protocol...")

    try:
        from protocol import (
            SearchEvent, EventType, NodeData, NodeState,
            Position, Move, SearchStartEvent
        )

        # Test event creation
        event = SearchStartEvent(
            "test_search",
            Position(
                fen="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
                move_number=1,
                side_to_move="white",
                castling_rights="KQkq",
                en_passant=None,
                halfmove_clock=0
            ),
            6,
            5.0
        )

        print("  ✓ Event created successfully")

        # Test JSON serialization
        json_str = event.to_json()
        parsed = json.loads(json_str)

        print("  ✓ JSON serialization works")
        print(f"  ✓ Event type: {parsed['event_type']}")

        return True

    except Exception as e:
        print(f"  ✗ Protocol test failed: {e}")
        return False

def test_server_imports():
    """Test server module imports"""
    print("\n🔍 Testing server imports...")

    try:
        from server import app
        print("  ✓ FastAPI app imported")

        # Test app creation
        if hasattr(app, 'routes'):
            route_count = len(app.routes)
            print(f"  ✓ App has {route_count} routes")

        return True

    except Exception as e:
        print(f"  ✗ Server import test failed: {e}")
        return False

def test_file_structure():
    """Test that all required files exist"""
    print("\n🔍 Testing file structure...")

    required_files = [
        "backend/server.py",
        "backend/protocol.py",
        "backend/instrumented_engine.py",
        "frontend/index.html",
        "frontend/static/js/app.js",
        "frontend/static/js/websocket.js",
        "frontend/static/js/tree-visualizer.js",
        "frontend/static/js/chessboard-handler.js",
        "requirements.txt",
        "start_visualizer.py"
    ]

    missing = []

    for file_path in required_files:
        full_path = script_dir / file_path
        if full_path.exists():
            print(f"  ✓ {file_path}")
        else:
            print(f"  ✗ {file_path} - MISSING")
            missing.append(file_path)

    return missing

def run_basic_functionality_test():
    """Run a basic end-to-end functionality test"""
    print("\n🔍 Running basic functionality test...")

    try:
        from instrumented_engine import InstrumentedChessEngine
        from protocol import search_tree_protocol
        import chess

        # Setup event capture
        captured_events = []

        def event_handler(events):
            captured_events.extend(events)

        search_tree_protocol.subscribe_to_events(event_handler)

        # Create engine and run search
        engine = InstrumentedChessEngine()
        board = chess.Board("rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1")

        print("  → Starting search...")
        start_time = time.time()

        best_move, score = engine.search_with_visualization(board, 3, 1.0)

        search_time = time.time() - start_time

        # Wait for events to be processed
        time.sleep(0.2)

        # Analyze results
        print(f"  ✓ Search completed in {search_time:.2f}s")
        print(f"  ✓ Best move: {best_move}")
        print(f"  ✓ Score: {score}")
        print(f"  ✓ Events captured: {len(captured_events)}")

        # Check for different event types
        event_types = {}
        for event in captured_events:
            event_type = event.event_type.value if hasattr(event, 'event_type') else str(type(event))
            event_types[event_type] = event_types.get(event_type, 0) + 1

        if event_types:
            print("  ✓ Event breakdown:")
            for event_type, count in sorted(event_types.items()):
                print(f"    - {event_type}: {count}")

        # Basic validation
        if best_move and len(captured_events) > 0:
            print("  ✅ Basic functionality test PASSED")
            return True
        else:
            print("  ⚠ Basic functionality test completed with warnings")
            return False

    except Exception as e:
        print(f"  ✗ Basic functionality test FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

def print_system_info():
    """Print system information"""
    print("🖥️  System Information:")
    print(f"  Python version: {sys.version}")
    print(f"  Platform: {sys.platform}")
    print(f"  Script directory: {script_dir}")
    print(f"  Working directory: {os.getcwd()}")

def main():
    """Run all validation tests"""
    print("=" * 70)
    print("🚀 CHESS SEARCH TREE VISUALIZER - SETUP VALIDATION")
    print("=" * 70)

    print_system_info()
    print()

    # Run all tests
    all_passed = True

    # File structure
    missing_files = test_file_structure()
    if missing_files:
        all_passed = False
        print(f"\n❌ Missing files: {len(missing_files)}")

    # Imports
    failed_imports = test_imports()
    if failed_imports:
        all_passed = False
        print(f"\n❌ Failed imports: {', '.join(failed_imports)}")
        print("💡 Install missing packages with: pip install -r requirements.txt")

    # Core components
    if not test_chess_engine():
        all_passed = False

    if not test_protocol():
        all_passed = False

    if not test_instrumented_engine():
        all_passed = False

    if not test_server_imports():
        all_passed = False

    # Functionality test
    if not run_basic_functionality_test():
        all_passed = False

    # Final result
    print("\n" + "=" * 70)
    if all_passed:
        print("✅ ALL TESTS PASSED!")
        print("\n🎉 The Chess Search Tree Visualizer is ready to use!")
        print("\n🚀 To start the visualizer:")
        print("   python start_visualizer.py")
        print("\n🌐 Then open http://localhost:8000 in your browser")
        print("\n💡 Run the demo with:")
        print("   python demo.py")
    else:
        print("❌ SOME TESTS FAILED!")
        print("\n🔧 Please fix the issues above before using the visualizer")
        print("\n💡 Common fixes:")
        print("   - Install dependencies: pip install -r requirements.txt")
        print("   - Check Python version (3.8+ required)")
        print("   - Ensure chess engine files are present")

    print("=" * 70)

    return 0 if all_passed else 1

if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n👋 Test interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n💥 Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
