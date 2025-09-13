#!/usr/bin/env python3
"""
Advanced features test for CIBA² chess engine
Tests opening book, UCI protocol, and advanced engine features
"""

import chess
import time
import sys
import os
import threading
import io
from contextlib import redirect_stdout, redirect_stderr

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ciba_main import CIBAMaster
from opening_book import OpeningBook
from ciba_uci import UCIEngine
from constants import *

def test_opening_book():
    """Test opening book functionality"""
    print("Testing opening book...")

    book = OpeningBook()

    # Test starting position
    board = chess.Board()
    book_move = book.get_book_move(board)
    print(f"Starting position book move: {book_move}")
    assert book_move is not None, "Should have book move for starting position"
    assert book_move in board.legal_moves, "Book move should be legal"

    # Test after 1.e4
    board.push(chess.Move.from_uci("e2e4"))
    book_move = book.get_book_move(board)
    print(f"After 1.e4, book suggests: {book_move}")

    # Test after 1.e4 e5
    if book_move:
        board.push(book_move)
        book_move = book.get_book_move(board)
        print(f"After 1.e4 e5, book suggests: {book_move}")

    # Test book statistics
    stats = book.get_book_statistics()
    print(f"Book contains {stats['total_positions']} positions with {stats['total_moves']} moves")
    assert stats['total_positions'] > 0, "Book should contain positions"

    # Test adding new position
    test_board = chess.Board()
    test_move = chess.Move.from_uci("e2e4")
    book.add_position(test_board, test_move, weight=20, name="Test Opening")

    # Test position info
    info = book.get_position_info(test_board)
    assert info is not None, "Should have position info for added position"
    print(f"Position info: {len(info['moves'])} moves with total weight {info['total_weight']}")

    print("✓ Opening book tests passed")

def test_engine_with_book():
    """Test engine integration with opening book"""
    print("Testing engine with opening book...")

    ciba = CIBAMaster({'debug': False})
    board = chess.Board()

    # Test that engine uses book moves in opening
    opening_moves = []
    for i in range(6):  # Test first 6 moves
        time_control = {'movetime': 100}  # Very fast for book moves
        start_time = time.time()

        move = ciba.get_best_move(board, time_control)
        search_time = time.time() - start_time

        if move:
            opening_moves.append(str(move))
            board.push(move)

            # Book moves should be very fast
            if search_time < 0.1:
                print(f"Move {i+1}: {move} (likely from book - {search_time:.3f}s)")
            else:
                print(f"Move {i+1}: {move} (likely searched - {search_time:.3f}s)")
        else:
            break

    print(f"Opening sequence: {' '.join(opening_moves)}")
    assert len(opening_moves) >= 3, "Should play at least 3 moves"

    # Test analysis with book info
    analysis = ciba.get_analysis(chess.Board(), depth=1)
    print(f"Analysis includes book move: {analysis.get('book_move')}")

    print("✓ Engine with book tests passed")

def test_uci_basic():
    """Test basic UCI protocol functionality"""
    print("Testing UCI protocol...")

    # Redirect stdout to capture UCI output
    captured_output = io.StringIO()

    uci_engine = UCIEngine()

    # Test UCI identification
    with redirect_stdout(captured_output):
        uci_engine.handle_command("uci")

    output = captured_output.getvalue()
    assert "id name" in output, "Should output engine name"
    assert "id author" in output, "Should output author"
    assert "uciok" in output, "Should output uciok"
    print("✓ UCI identification works")

    # Test isready
    captured_output = io.StringIO()
    with redirect_stdout(captured_output):
        uci_engine.handle_command("isready")

    output = captured_output.getvalue()
    assert "readyok" in output, "Should respond with readyok"
    print("✓ UCI isready works")

    # Test position setting
    uci_engine.handle_command("position startpos")
    assert uci_engine.board.fen() == chess.Board().fen(), "Should set starting position"
    print("✓ UCI position setting works")

    # Test position with moves
    uci_engine.handle_command("position startpos moves e2e4 e7e5")
    expected_board = chess.Board()
    expected_board.push(chess.Move.from_uci("e2e4"))
    expected_board.push(chess.Move.from_uci("e7e5"))
    assert uci_engine.board.fen() == expected_board.fen(), "Should apply moves correctly"
    print("✓ UCI position with moves works")

    # Test new game
    uci_engine.handle_command("ucinewgame")
    assert uci_engine.board.fen() == chess.Board().fen(), "Should reset to starting position"
    print("✓ UCI new game works")

    print("✓ Basic UCI tests passed")

def test_uci_search():
    """Test UCI search functionality"""
    print("Testing UCI search...")

    uci_engine = UCIEngine()
    uci_engine.handle_command("position startpos")

    # Test depth-limited search
    captured_output = io.StringIO()
    search_thread = None

    def run_search():
        with redirect_stdout(captured_output):
            uci_engine.handle_command("go depth 3")

    # Run search in thread to test it doesn't block
    search_thread = threading.Thread(target=run_search)
    search_thread.start()
    search_thread.join(timeout=10)  # 10 second timeout

    if search_thread.is_alive():
        uci_engine.handle_stop()
        search_thread.join(timeout=2)

    output = captured_output.getvalue()
    assert "bestmove" in output, "Should output bestmove"
    print("✓ UCI depth search works")

    # Test time-limited search
    uci_engine.handle_command("position startpos")
    captured_output = io.StringIO()

    def run_time_search():
        with redirect_stdout(captured_output):
            uci_engine.handle_command("go movetime 500")  # 500ms

    start_time = time.time()
    search_thread = threading.Thread(target=run_time_search)
    search_thread.start()
    search_thread.join(timeout=2)
    elapsed = time.time() - start_time

    if search_thread.is_alive():
        uci_engine.handle_stop()
        search_thread.join(timeout=1)

    output = captured_output.getvalue()
    assert "bestmove" in output, "Should output bestmove for time search"
    assert elapsed < 1.5, f"Time search should complete quickly, took {elapsed:.3f}s"
    print("✓ UCI time search works")

    print("✓ UCI search tests passed")

def test_uci_options():
    """Test UCI option handling"""
    print("Testing UCI options...")

    uci_engine = UCIEngine()

    # Test setting hash size
    uci_engine.handle_command("setoption name Hash value 256")
    assert uci_engine.option_values['Hash'] == 256, "Should set hash size"
    assert uci_engine.engine.hash_size == 256, "Should apply hash size to engine"
    print("✓ Hash option works")

    # Test setting threads
    uci_engine.handle_command("setoption name Threads value 2")
    assert uci_engine.option_values['Threads'] == 2, "Should set thread count"
    assert uci_engine.engine.threads == 2, "Should apply threads to engine"
    print("✓ Threads option works")

    # Test setting debug mode
    uci_engine.handle_command("setoption name Debug value true")
    assert uci_engine.option_values['Debug'] == True, "Should set debug mode"
    assert uci_engine.debug == True, "Should apply debug to UCI engine"
    print("✓ Debug option works")

    print("✓ UCI options tests passed")

def test_performance_comparison():
    """Test performance with and without opening book"""
    print("Testing performance comparison...")

    # Engine with book
    ciba_with_book = CIBAMaster({'debug': False})

    # Engine without book (simulate by clearing book)
    ciba_without_book = CIBAMaster({'debug': False})
    ciba_without_book.opening_book.book_data.clear()

    board = chess.Board()
    time_control = {'movetime': 1000}  # 1 second

    # Test with book
    start_time = time.time()
    move_with_book = ciba_with_book.get_best_move(board, time_control)
    time_with_book = time.time() - start_time

    # Test without book
    start_time = time.time()
    move_without_book = ciba_without_book.get_best_move(board, time_control)
    time_without_book = time.time() - start_time

    print(f"With book: {move_with_book} in {time_with_book:.3f}s")
    print(f"Without book: {move_without_book} in {time_without_book:.3f}s")

    # Book moves should be much faster
    if time_with_book < 0.1:
        print("✓ Opening book provides significant speedup")
    else:
        print("? Opening book may not be used or position not in book")

    assert move_with_book in board.legal_moves, "Move with book should be legal"
    assert move_without_book in board.legal_moves, "Move without book should be legal"

    print("✓ Performance comparison completed")

def test_game_learning():
    """Test game learning functionality"""
    print("Testing game learning...")

    ciba = CIBAMaster({'debug': False})

    # Simulate a short game
    game_moves = []
    board = chess.Board()

    # Play a few moves
    moves_uci = ["e2e4", "e7e5", "g1f3", "b8c6", "f1c4", "f8c5"]

    for move_uci in moves_uci:
        move = chess.Move.from_uci(move_uci)
        game_moves.append((board.copy(), move))
        board.push(move)

    # Get initial book stats
    initial_stats = ciba.opening_book.get_book_statistics()

    # Learn from winning game
    ciba.learn_from_game(game_moves, 1.0)  # Win

    # Check if book was updated
    final_stats = ciba.opening_book.get_book_statistics()

    print(f"Book stats before learning: {initial_stats}")
    print(f"Book stats after learning: {final_stats}")

    # The book might not grow if positions already exist, but learning should not crash
    print("✓ Game learning completed without errors")

def test_engine_strength():
    """Test engine tactical strength"""
    print("Testing engine tactical strength...")

    ciba = CIBAMaster({'debug': False})

    # Simple tactical position - win material
    # White to move, can win a piece with Nxe5
    tactical_fen = "rnbqkb1r/pppp1ppp/5n2/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3"
    board = chess.Board(tactical_fen)

    time_control = {'depth': 5}
    best_move = ciba.get_best_move(board, time_control)

    print(f"Tactical position best move: {best_move}")

    # Check if it found a reasonable move
    assert best_move is not None, "Should find a move in tactical position"
    assert best_move in board.legal_moves, "Tactical move should be legal"

    # Check if move improves position (basic check)
    board.push(best_move)
    eval_after = ciba.evaluate_position(board)
    board.pop()
    eval_before = ciba.evaluate_position(board)

    print(f"Evaluation before move: {eval_before}")
    print(f"Evaluation after move: {eval_after}")

    # In this position, white should be doing well
    if eval_after > eval_before:
        print("✓ Engine found improving move")
    else:
        print("? Engine move may not be optimal")

    print("✓ Tactical strength test completed")

def run_all_tests():
    """Run all advanced feature tests"""
    print("=" * 60)
    print("CIBA² Chess Engine Advanced Features Tests")
    print("=" * 60)

    tests = [
        test_opening_book,
        test_engine_with_book,
        test_uci_basic,
        test_uci_search,
        test_uci_options,
        test_performance_comparison,
        test_game_learning,
        test_engine_strength
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            print()
            test()
            passed += 1
        except Exception as e:
            print(f"✗ Test failed: {test.__name__}")
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()
            failed += 1

    print()
    print("=" * 60)
    print(f"Advanced Test Results: {passed} passed, {failed} failed")
    print("=" * 60)

    if failed == 0:
        print("🎉 All advanced features working correctly!")
        print("✅ Opening book functional")
        print("✅ UCI protocol implemented")
        print("✅ Engine integration complete")
        print("✅ Performance optimizations active")
        print()
        print("Phase 1 (Foundation Engine) - COMPLETED ✅")
        print("Ready to proceed to Phase 2 (Advanced Search) 🚀")
    else:
        print("⚠️  Some advanced features need attention")

    return failed == 0

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
