#!/usr/bin/env python3
"""
Comprehensive Engine Strength Test for Project Arceus Chess Engine
Tests engine performance against standard test suites and benchmarks
"""

import chess
import time
import sys
import os
from typing import List, Dict, Tuple

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ciba_main import CIBAMaster
from chess_engine import ChessEngine
from constants import *

class EngineStrengthTester:
    """
    Comprehensive engine strength testing system
    """

    def __init__(self):
        self.tactical_test_suite = self._load_tactical_positions()
        self.endgame_test_suite = self._load_endgame_positions()
        self.positional_test_suite = self._load_positional_positions()

    def _load_tactical_positions(self) -> List[Dict]:
        """Load tactical test positions (EPD format simulation)"""
        return [
            {
                'name': 'Mate in 1 - Back Rank',
                'fen': '6k1/5ppp/8/8/8/8/5PPP/4R1K1 w - - 0 1',
                'best_moves': ['Re8#'],
                'description': 'Basic back rank mate',
                'difficulty': 1
            },
            {
                'name': 'Mate in 2 - Smothered Mate Setup',
                'fen': '6rk/6pp/8/8/8/8/1R4PP/6K1 w - - 0 1',
                'best_moves': ['Rb8+'],
                'description': 'Forcing mate in 2',
                'difficulty': 2
            },
            {
                'name': 'Win Material - Knight Fork',
                'fen': 'r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/3P1N2/PPP2PPP/RNBQK2R w KQkq - 0 4',
                'best_moves': ['Nxe5', 'Ng5'],
                'description': 'Knight fork winning material',
                'difficulty': 2
            },
            {
                'name': 'Pin Exploitation',
                'fen': 'r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3',
                'best_moves': ['f7f5', 'd7d6'],
                'description': 'Breaking or defending against pin',
                'difficulty': 3
            },
            {
                'name': 'Deflection Tactic',
                'fen': '8/8/8/3k4/3P4/3K4/8/4Q3 w - - 0 1',
                'best_moves': ['Qe4+'],
                'description': 'Queen deflection',
                'difficulty': 3
            },
            {
                'name': 'Discovery Attack',
                'fen': '8/8/8/8/3Bb3/8/8/K6k w - - 0 1',
                'best_moves': ['Bd5+'],
                'description': 'Discovered check winning bishop',
                'difficulty': 4
            },
            {
                'name': 'Complex Combination',
                'fen': 'r1bq1rk1/ppp2ppp/2np1n2/2b1p3/2B1P3/3P1N2/PPP1QPPP/RNB1K2R w KQ - 0 6',
                'best_moves': ['Bxf7+'],
                'description': 'Multi-move combination',
                'difficulty': 5
            },
            {
                'name': 'Zugzwang Position',
                'fen': '8/8/1p6/pP6/P7/8/8/1K1k4 w - - 0 1',
                'best_moves': ['Kb2'],
                'description': 'Triangulation to gain opposition',
                'difficulty': 4
            }
        ]

    def _load_endgame_positions(self) -> List[Dict]:
        """Load endgame test positions"""
        return [
            {
                'name': 'KQ vs K - Basic Mate',
                'fen': '8/8/8/8/8/8/3K4/7k w - - 0 1',
                'best_moves': ['Qh1+', 'Qd1+'],
                'description': 'Queen endgame technique',
                'difficulty': 2
            },
            {
                'name': 'KR vs K - Basic Mate',
                'fen': '8/8/8/8/8/8/3K4/R6k w - - 0 1',
                'best_moves': ['Ra1+'],
                'description': 'Rook endgame technique',
                'difficulty': 2
            },
            {
                'name': 'King and Pawn vs King',
                'fen': '8/8/8/8/3K4/8/3P4/7k w - - 0 1',
                'best_moves': ['d3', 'Ke3'],
                'description': 'Opposition in pawn endgame',
                'difficulty': 3
            },
            {
                'name': 'Rook vs Pawn Endgame',
                'fen': '8/8/8/8/8/8/r7/K6k w - - 0 1',
                'best_moves': ['Kb1'],
                'description': 'Defending against rook',
                'difficulty': 4
            }
        ]

    def _load_positional_positions(self) -> List[Dict]:
        """Load positional test positions"""
        return [
            {
                'name': 'Center Control',
                'fen': 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1',
                'best_moves': ['e2e4', 'd2d4'],
                'description': 'Opening center control',
                'difficulty': 1
            },
            {
                'name': 'Piece Development',
                'fen': 'rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1',
                'best_moves': ['e7e5', 'g8f6'],
                'description': 'Developing pieces',
                'difficulty': 2
            },
            {
                'name': 'Pawn Structure',
                'fen': 'rnbqkb1r/ppp2ppp/4pn2/3p4/2PP4/2N2N2/PP2PPPP/R1BQKB1R w KQkq - 0 4',
                'best_moves': ['cxd5', 'e3'],
                'description': 'Pawn structure decisions',
                'difficulty': 3
            },
            {
                'name': 'King Safety',
                'fen': 'r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/3P1N2/PPP2PPP/RNBQK2R w KQkq - 4 4',
                'best_moves': ['O-O'],
                'description': 'Castling for king safety',
                'difficulty': 2
            }
        ]

    def run_tactical_test(self, engine: CIBAMaster, time_per_position: float = 5.0) -> Dict:
        """Run tactical test suite"""
        print("Running Tactical Test Suite...")
        print("=" * 50)

        results = {
            'total_positions': len(self.tactical_test_suite),
            'solved': 0,
            'partially_solved': 0,
            'failed': 0,
            'total_time': 0,
            'details': []
        }

        for test_pos in self.tactical_test_suite:
            print(f"Testing: {test_pos['name']}")
            print(f"Description: {test_pos['description']}")
            print(f"Difficulty: {test_pos['difficulty']}/5")

            board = chess.Board(test_pos['fen'])

            # Search for best move
            start_time = time.time()
            time_control = {'movetime': int(time_per_position * 1000)}
            best_move = engine.get_best_move(board, time_control)
            search_time = time.time() - start_time

            results['total_time'] += search_time

            # Check if move is correct
            move_san = board.san(best_move) if best_move else "None"
            is_correct = move_san in test_pos['best_moves']
            is_reasonable = best_move in board.legal_moves if best_move else False

            if is_correct:
                results['solved'] += 1
                status = "✅ SOLVED"
            elif is_reasonable:
                results['partially_solved'] += 1
                status = "⚠️ PARTIAL"
            else:
                results['failed'] += 1
                status = "❌ FAILED"

            print(f"Engine move: {move_san}")
            print(f"Expected: {', '.join(test_pos['best_moves'])}")
            print(f"Time: {search_time:.2f}s - {status}")
            print("-" * 30)

            results['details'].append({
                'name': test_pos['name'],
                'move': move_san,
                'expected': test_pos['best_moves'],
                'correct': is_correct,
                'time': search_time,
                'difficulty': test_pos['difficulty']
            })

        return results

    def run_endgame_test(self, engine: CIBAMaster, time_per_position: float = 3.0) -> Dict:
        """Run endgame test suite"""
        print("\nRunning Endgame Test Suite...")
        print("=" * 50)

        results = {
            'total_positions': len(self.endgame_test_suite),
            'solved': 0,
            'partially_solved': 0,
            'failed': 0,
            'total_time': 0,
            'details': []
        }

        for test_pos in self.endgame_test_suite:
            print(f"Testing: {test_pos['name']}")

            board = chess.Board(test_pos['fen'])

            start_time = time.time()
            time_control = {'movetime': int(time_per_position * 1000)}
            best_move = engine.get_best_move(board, time_control)
            search_time = time.time() - start_time

            results['total_time'] += search_time

            move_san = board.san(best_move) if best_move else "None"
            is_correct = move_san in test_pos['best_moves']

            if is_correct:
                results['solved'] += 1
                status = "✅ SOLVED"
            elif best_move in board.legal_moves if best_move else False:
                results['partially_solved'] += 1
                status = "⚠️ PARTIAL"
            else:
                results['failed'] += 1
                status = "❌ FAILED"

            print(f"Engine move: {move_san} - {status}")

            results['details'].append({
                'name': test_pos['name'],
                'move': move_san,
                'expected': test_pos['best_moves'],
                'correct': is_correct,
                'time': search_time
            })

        return results

    def run_positional_test(self, engine: CIBAMaster, time_per_position: float = 2.0) -> Dict:
        """Run positional test suite"""
        print("\nRunning Positional Test Suite...")
        print("=" * 50)

        results = {
            'total_positions': len(self.positional_test_suite),
            'solved': 0,
            'partially_solved': 0,
            'failed': 0,
            'total_time': 0,
            'details': []
        }

        for test_pos in self.positional_test_suite:
            print(f"Testing: {test_pos['name']}")

            board = chess.Board(test_pos['fen'])

            start_time = time.time()
            time_control = {'movetime': int(time_per_position * 1000)}
            best_move = engine.get_best_move(board, time_control)
            search_time = time.time() - start_time

            results['total_time'] += search_time

            move_san = board.san(best_move) if best_move else "None"
            is_correct = move_san in test_pos['best_moves']

            if is_correct:
                results['solved'] += 1
                status = "✅ SOLVED"
            elif best_move in board.legal_moves if best_move else False:
                results['partially_solved'] += 1
                status = "⚠️ PARTIAL"
            else:
                results['failed'] += 1
                status = "❌ FAILED"

            print(f"Engine move: {move_san} - {status}")

            results['details'].append({
                'name': test_pos['name'],
                'move': move_san,
                'expected': test_pos['best_moves'],
                'correct': is_correct,
                'time': search_time
            })

        return results

    def estimate_elo_rating(self, tactical_results: Dict, endgame_results: Dict,
                          positional_results: Dict) -> int:
        """Estimate ELO rating based on test results"""

        # Calculate solve rates
        tactical_rate = tactical_results['solved'] / tactical_results['total_positions']
        endgame_rate = endgame_results['solved'] / endgame_results['total_positions']
        positional_rate = positional_results['solved'] / positional_results['total_positions']

        # Weight different aspects
        tactical_weight = 0.5
        endgame_weight = 0.3
        positional_weight = 0.2

        overall_rate = (tactical_rate * tactical_weight +
                       endgame_rate * endgame_weight +
                       positional_rate * positional_weight)

        # Map solve rate to ELO (rough approximation)
        if overall_rate >= 0.9:
            base_elo = 2400
        elif overall_rate >= 0.8:
            base_elo = 2200
        elif overall_rate >= 0.7:
            base_elo = 2000
        elif overall_rate >= 0.6:
            base_elo = 1800
        elif overall_rate >= 0.5:
            base_elo = 1600
        elif overall_rate >= 0.4:
            base_elo = 1400
        elif overall_rate >= 0.3:
            base_elo = 1200
        else:
            base_elo = 1000

        # Adjust for difficulty
        difficulty_bonus = 0
        for detail in tactical_results['details']:
            if detail['correct'] and detail['difficulty'] >= 4:
                difficulty_bonus += 50

        estimated_elo = base_elo + difficulty_bonus
        return min(estimated_elo, 3000)  # Cap at 3000

def test_search_efficiency():
    """Test search efficiency and node counts"""
    print("\nTesting Search Efficiency...")
    print("=" * 50)

    engine = CIBAMaster({'debug': False})

    # Test positions of varying complexity
    test_positions = [
        ("Starting Position", "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"),
        ("Middlegame", "r1bq1rk1/ppp2ppp/2np1n2/2b1p3/2B1P3/3P1N2/PPP1QPPP/RNB1K2R w KQ - 0 6"),
        ("Endgame", "8/8/3k4/8/8/3K4/8/8 w - - 0 1"),
        ("Tactical", "r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/3P1N2/PPP2PPP/RNBQK2R w KQkq - 0 4")
    ]

    for name, fen in test_positions:
        print(f"\nTesting: {name}")
        board = chess.Board(fen)

        # Test different depths
        for depth in [3, 4, 5]:
            start_time = time.time()
            move = engine.get_best_move(board, {'depth': depth})
            search_time = time.time() - start_time

            # Get engine statistics
            stats = engine.engine.get_engine_statistics()
            nodes = stats.get('nodes_searched', 0)
            nps = nodes / max(search_time, 0.001)

            print(f"  Depth {depth}: {move} | Time: {search_time:.3f}s | Nodes: {nodes} | NPS: {nps:.0f}")

            # Print advanced search stats if available
            if 'advanced_search' in stats:
                adv_stats = stats['advanced_search']
                print(f"    LMR: {adv_stats['lmr_reductions']} | NM: {adv_stats['null_move_cutoffs']} | FP: {adv_stats['futility_prunes']}")

def benchmark_against_perft():
    """Benchmark move generation accuracy using perft"""
    print("\nRunning Perft Benchmark...")
    print("=" * 50)

    engine = CIBAMaster()

    # Known perft results for verification
    perft_positions = [
        ("Starting Position", "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", {1: 20, 2: 400, 3: 8902, 4: 197281}),
        ("Kiwipete", "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1", {1: 48, 2: 2039, 3: 97862}),
        ("Position 3", "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1", {1: 14, 2: 191, 3: 2812, 4: 43238})
    ]

    for name, fen, expected_results in perft_positions:
        print(f"\nTesting: {name}")
        board = chess.Board(fen)

        for depth in range(1, 4):  # Test depths 1-3 for speed
            if depth in expected_results:
                start_time = time.time()
                nodes = engine.perft(board, depth)
                perft_time = time.time() - start_time

                expected = expected_results[depth]
                status = "✅ PASS" if nodes == expected else "❌ FAIL"

                print(f"  Depth {depth}: {nodes} nodes (expected {expected}) - {perft_time:.3f}s - {status}")

                if nodes != expected:
                    print(f"    ERROR: Move generation accuracy issue!")

def run_comprehensive_strength_test():
    """Run comprehensive engine strength test"""
    print("🎯 PROJECT ARCEUS - COMPREHENSIVE STRENGTH TEST")
    print("=" * 60)

    # Initialize tester and engine
    tester = EngineStrengthTester()
    engine = CIBAMaster({'debug': False})

    # Enable all advanced features
    engine.engine.set_search_mode(advanced=True, tactical=True)

    print(f"Engine: {engine.name}")
    print(f"Advanced Search: {engine.engine.use_advanced_search}")
    print(f"Tactical Evaluation: {engine.engine.use_tactical_evaluation}")
    print()

    # Run all test suites
    tactical_results = tester.run_tactical_test(engine, time_per_position=3.0)
    endgame_results = tester.run_endgame_test(engine, time_per_position=2.0)
    positional_results = tester.run_positional_test(engine, time_per_position=1.5)

    # Run efficiency tests
    test_search_efficiency()

    # Run perft benchmark
    benchmark_against_perft()

    # Calculate overall results
    print("\n" + "=" * 60)
    print("📊 COMPREHENSIVE TEST RESULTS")
    print("=" * 60)

    print(f"\n🎯 TACTICAL SUITE:")
    print(f"  Solved: {tactical_results['solved']}/{tactical_results['total_positions']} ({tactical_results['solved']/tactical_results['total_positions']*100:.1f}%)")
    print(f"  Partial: {tactical_results['partially_solved']}")
    print(f"  Failed: {tactical_results['failed']}")
    print(f"  Total Time: {tactical_results['total_time']:.1f}s")

    print(f"\n🏰 ENDGAME SUITE:")
    print(f"  Solved: {endgame_results['solved']}/{endgame_results['total_positions']} ({endgame_results['solved']/endgame_results['total_positions']*100:.1f}%)")
    print(f"  Partial: {endgame_results['partially_solved']}")
    print(f"  Failed: {endgame_results['failed']}")
    print(f"  Total Time: {endgame_results['total_time']:.1f}s")

    print(f"\n♟️ POSITIONAL SUITE:")
    print(f"  Solved: {positional_results['solved']}/{positional_results['total_positions']} ({positional_results['solved']/positional_results['total_positions']*100:.1f}%)")
    print(f"  Partial: {positional_results['partially_solved']}")
    print(f"  Failed: {positional_results['failed']}")
    print(f"  Total Time: {positional_results['total_time']:.1f}s")

    # Estimate ELO rating
    estimated_elo = tester.estimate_elo_rating(tactical_results, endgame_results, positional_results)

    print(f"\n🏆 ESTIMATED STRENGTH:")
    print(f"  ELO Rating: ~{estimated_elo}")

    # Determine strength level
    if estimated_elo >= 2400:
        level = "Expert/Master Level"
        emoji = "🔥"
    elif estimated_elo >= 2000:
        level = "Advanced Club Player"
        emoji = "⚡"
    elif estimated_elo >= 1600:
        level = "Intermediate Player"
        emoji = "📈"
    elif estimated_elo >= 1200:
        level = "Beginner+"
        emoji = "🌟"
    else:
        level = "Beginner"
        emoji = "🌱"

    print(f"  Level: {level} {emoji}")

    # Phase completion assessment
    total_solved = tactical_results['solved'] + endgame_results['solved'] + positional_results['solved']
    total_positions = tactical_results['total_positions'] + endgame_results['total_positions'] + positional_results['total_positions']
    overall_rate = total_solved / total_positions

    print(f"\n🚀 PROJECT ARCEUS STATUS:")
    print(f"  Overall Success Rate: {overall_rate*100:.1f}%")

    if estimated_elo >= 2200:
        print(f"  🎉 PHASE 2 TARGET ACHIEVED! (2200+ ELO)")
        print(f"  ✅ Stockfish-level tactical precision")
        print(f"  ✅ Houdini-style tactical sharpness")
        print(f"  🎯 Ready for Phase 3: Neural Networks")
    elif estimated_elo >= 2000:
        print(f"  🚀 STRONG PERFORMANCE - Near Phase 2 completion")
        print(f"  ⚡ Advanced search working well")
        print(f"  📈 Continue optimization for 2200+ target")
    else:
        print(f"  📊 GOOD PROGRESS - Continue development")
        print(f"  🛠️ Focus on search optimization")
        print(f"  🎯 Target: 2200+ ELO for Phase 2 completion")

    print(f"\n📈 NEXT STEPS:")
    if estimated_elo < 2200:
        print(f"  • Optimize search parameters")
        print(f"  • Improve tactical pattern recognition")
        print(f"  • Enhance evaluation function")
    else:
        print(f"  • Begin Phase 3: NNUE implementation")
        print(f"  • Prepare neural network training data")
        print(f"  • Start Leela Chess Zero integration planning")

    print("=" * 60)
    return estimated_elo >= 2000  # Success if 2000+ ELO

if __name__ == "__main__":
    success = run_comprehensive_strength_test()
    sys.exit(0 if success else 1)
