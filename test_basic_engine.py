#!/usr/bin/env python3
"""
Basic engine functionality test
Tests the core components of CIBA² chess engine
"""

import chess
import time
import sys
import os

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ciba_main import CIBAMaster
from chess_engine import ChessEngine
from src.core.evaluation import Evaluation
from move_ordering import MoveOrdering
from time_management import TimeManager
from constants import *

def test_evaluation():
    """Test the evaluation function"""
    print("Testing evaluation function...")

    evaluator = Evaluation()

    # Test starting position (should be close to 0)
    board = chess.Board()
    eval_start = evaluator.evaluate(board)
    print(f"Starting position evaluation: {eval_start}")
    assert abs(eval_start) < 100, f"Starting position should be near 0, got {eval_start}"

    # Test position with material advantage
    board = chess.Board("rnbqkb1r/pppp1ppp/5n2/4p3/2B1P3/8/PPPP1PPP/RNBQK1NR w KQkq - 2 3")
    eval_material = evaluator.evaluate(board)
    print(f"Position with slight advantage: {eval_material}")

    # Test checkmate
    board = chess.Board("rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3")
    if board.is_checkmate():
        eval_mate = evaluator.evaluate(board)
        print(f"Checkmate evaluation: {eval_mate}")
        assert abs(eval_mate) > 20000, f"Checkmate should have high evaluation, got {eval_mate}"

    print("✓ Evaluation tests passed")

def test_move_ordering():
    """Test move ordering"""
    print("Testing move ordering...")

    move_orderer = MoveOrdering()
    board = chess.Board()

    # Get all legal moves
    moves = list(board.legal_moves)
    print(f"Legal moves from starting position: {len(moves)}")

    # Order the moves
    ordered_moves = move_orderer.order_moves(board, moves)
    print(f"First few ordered moves: {[str(move[1]) for move in ordered_moves[:5]]}")

    assert len(ordered_moves) == len(moves), "All moves should be ordered"

    # Test with a tactical position
    board = chess.Board("r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/3P1N2/PPP2PPP/RNBQK2R b KQkq - 0 4")
    moves = list(board.legal_moves)
    ordered_moves = move_orderer.order_moves(board, moves)

    # Captures should be ordered highly
    captures = [move for score, move in ordered_moves if board.is_capture(move)]
    print(f"Captures found and ordered: {len(captures)}")

    print("✓ Move ordering tests passed")

def test_time_management():
    """Test time management"""
    print("Testing time management...")

    time_mgr = TimeManager()

    # Test basic time allocation
    time_control = {
        'wtime': 300000,  # 5 minutes in milliseconds
        'btime': 300000,
        'winc': 5000,     # 5 second increment
        'binc': 5000,
        'side': chess.WHITE
    }

    allocated = time_mgr.start_search(time_control)
    print(f"Allocated time: {allocated:.2f} seconds")
    assert allocated > 0, "Should allocate positive time"
    assert allocated < 60, "Should not allocate too much time at once"

    # Test time limit checking
    time.sleep(0.1)  # Wait a bit
    should_stop = time_mgr.should_stop_search()
    print(f"Should stop after 0.1s: {should_stop}")

    print("✓ Time management tests passed")

def test_basic_search():
    """Test basic search functionality"""
    print("Testing basic search...")

    engine = ChessEngine()
    board = chess.Board()

    # Test depth 1 search
    best_move, score = engine.search(board, depth=1, time_limit=1.0)
    print(f"Depth 1 search result: {best_move} (score: {score})")
    assert best_move is not None, "Should find a move"
    assert best_move in board.legal_moves, "Move should be legal"

    # Test depth 3 search
    start_time = time.time()
    best_move, score = engine.search(board, depth=3, time_limit=5.0)
    search_time = time.time() - start_time
    print(f"Depth 3 search result: {best_move} (score: {score}) in {search_time:.3f}s")
    print(f"Nodes searched: {engine.nodes_searched}")

    assert best_move is not None, "Should find a move"
    assert engine.nodes_searched > 0, "Should search some nodes"

    print("✓ Basic search tests passed")

def test_engine_integration():
    """Test full engine integration"""
    print("Testing engine integration...")

    ciba = CIBAMaster()
    board = chess.Board()

    # Test get_best_move
    time_control = {'movetime': 1000}  # 1 second
    start_time = time.time()
    best_move = ciba.get_best_move(board, time_control)
    search_time = time.time() - start_time

    print(f"Engine best move: {best_move} in {search_time:.3f}s")
    assert best_move is not None, "Engine should find a move"
    assert best_move in board.legal_moves, "Move should be legal"

    # Test evaluation
    eval_score = ciba.evaluate_position(board)
    print(f"Position evaluation: {eval_score}")

    # Test engine info
    info = ciba.get_engine_info()
    print(f"Engine info: {info['name']} by {info['author']}")

    print("✓ Engine integration tests passed")

def test_tactical_position():
    """Test engine on a tactical position"""
    print("Testing engine on tactical position...")

    ciba = CIBAMaster({'debug': True})

    # Famous "Scholar's Mate" trap position
    board = chess.Board("rnbqkb1r/pppp1ppp/5n2/4p3/2B1P3/8/PPPP1PPP/RNBQK1NR w KQkq - 2 3")

    time_control = {'depth': 5}
    best_move = ciba.get_best_move(board, time_control)

    print(f"Best move in tactical position: {best_move}")

    # Make the move and evaluate
    if best_move:
        board.push(best_move)
        eval_after = ciba.evaluate_position(board)
        print(f"Evaluation after best move: {eval_after}")
        board.pop()

    print("✓ Tactical position test completed")

def test_perft():
    """Test move generation accuracy with perft"""
    print("Testing move generation with perft...")

    ciba = CIBAMaster()
    board = chess.Board()

    # Perft test from starting position
    expected_perft = {
        1: 20,
        2: 400,
        3: 8902,
        4: 197281
    }

    for depth in range(1, 4):  # Test up to depth 3 for speed
        start_time = time.time()
        nodes = ciba.perft(board, depth)
        perft_time = time.time() - start_time

        print(f"Perft({depth}): {nodes} nodes in {perft_time:.3f}s")

        if depth in expected_perft:
            expected = expected_perft[depth]
            assert nodes == expected, f"Perft({depth}) should be {expected}, got {nodes}"

    print("✓ Perft tests passed")

def play_sample_game():
    """Play a short sample game"""
    print("Playing sample game...")

    ciba = CIBAMaster({'debug': False})
    board = chess.Board()

    move_count = 0
    max_moves = 10  # Play first 10 moves

    while not board.is_game_over() and move_count < max_moves:
        # Get move from engine
        time_control = {'movetime': 500}  # 0.5 seconds per move
        move = ciba.get_best_move(board, time_control)

        if move:
            print(f"Move {move_count + 1}: {move}")
            board.push(move)
            move_count += 1
        else:
            print("No move found!")
            break

    print(f"Game played {move_count} moves")
    print(f"Final position FEN: {board.fen()}")
    print("✓ Sample game completed")

def run_all_tests():
    """Run all tests"""
    print("=" * 60)
    print("CIBA² Chess Engine Basic Functionality Tests")
    print("=" * 60)

    tests = [
        test_evaluation,
        test_move_ordering,
        test_time_management,
        test_basic_search,
        test_engine_integration,
        test_tactical_position,
        test_perft,
        play_sample_game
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
            failed += 1

    print()
    print("=" * 60)
    print(f"Test Results: {passed} passed, {failed} failed")
    print("=" * 60)

    return failed == 0

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
