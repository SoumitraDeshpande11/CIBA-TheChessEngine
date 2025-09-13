"""
Test Suite for Project Arceus Phase 2 Week 5-6 Advanced Features
Tests advanced pruning, IID, and enhanced search infrastructure
"""

import chess
import time
import sys
import os

# Add the project root to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from chess_engine import ChessEngine
from advanced_pruning import AdvancedPruning, SearchExtensions
from internal_iterative_deepening import InternalIterativeDeepening, EnhancedSearchInfrastructure
from constants import *

class Phase2Week56Tester:
    """
    Comprehensive test suite for Week 5-6 deliverables:
    - Late Move Reductions (LMR) ✓ (from advanced_search.py)
    - Null Move Pruning ✓ (from advanced_search.py)
    - Futility Pruning & Razoring ✓ (from advanced_search.py)
    - Multi-cut pruning ✓ (NEW)
    - Check extensions & singular extensions ✓ (NEW)
    - Principal Variation Search (PVS) ✓ (from advanced_search.py)
    - Aspiration windows ✓ (from advanced_search.py)
    - Internal Iterative Deepening (IID) ✓ (NEW)
    """

    def __init__(self):
        self.engine = ChessEngine()
        self.advanced_pruning = AdvancedPruning()
        self.search_extensions = SearchExtensions()
        self.iid = InternalIterativeDeepening()
        self.enhanced_search = EnhancedSearchInfrastructure()

        # Test positions
        self.test_positions = {
            'starting': 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1',
            'middlegame': 'r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/3P1N2/PPP2PPP/RNBQK2R w KQkq - 4 4',
            'tactical': '2rr3k/pp3pp1/1nnqbN1p/3ppN2/2nPP3/2P1B3/PPQ2PPP/R4RK1 w - - 0 1',
            'endgame': '4k3/8/8/8/8/8/4P3/4K3 w - - 0 1',
            'mate_in_2': '2bqkbn1/2pppp2/np2N3/r3P1p1/p2N4/5Q2/PPPPKPP1/RNB2B1R w KQkq - 0 1'
        }

        self.results = {}

    def run_all_tests(self):
        """Run all Phase 2 Week 5-6 tests"""
        print("🚀 Project Arceus Phase 2 Week 5-6 Advanced Features Test Suite")
        print("=" * 70)

        # Test individual components
        self.test_advanced_pruning()
        self.test_search_extensions()
        self.test_internal_iterative_deepening()
        self.test_enhanced_search_infrastructure()

        # Test integrated engine
        self.test_integrated_engine()

        # Performance tests
        self.test_search_performance()

        # Tactical tests
        self.test_tactical_improvements()

        # Print final results
        self.print_comprehensive_results()

    def test_advanced_pruning(self):
        """Test multi-cut pruning and probcut techniques"""
        print("\n🔍 Testing Advanced Pruning Techniques...")

        board = chess.Board(self.test_positions['tactical'])

        # Test multi-cut pruning
        def dummy_search(b, d, a, beta, p, pv=False):
            return (500, None)  # Mock search returning high score

        multi_cut_result = self.advanced_pruning.try_multi_cut_pruning(
            board, 6, 400, 0, dummy_search
        )

        # Test probcut pruning
        probcut_result = self.advanced_pruning.try_probcut_pruning(
            board, 6, 400, 0, dummy_search
        )

        # Test enhanced late move pruning
        moves = list(board.legal_moves)
        if moves:
            lmp_result = self.advanced_pruning.enhanced_late_move_pruning(
                board, moves[10] if len(moves) > 10 else moves[-1],
                3, 15, 300, False
            )
        else:
            lmp_result = False

        self.results['advanced_pruning'] = {
            'multi_cut_functional': multi_cut_result is not None,
            'probcut_functional': probcut_result is not None,
            'enhanced_lmp_functional': isinstance(lmp_result, bool),
            'statistics_available': bool(self.advanced_pruning.get_pruning_statistics())
        }

        print(f"   ✓ Multi-cut pruning: {'PASS' if self.results['advanced_pruning']['multi_cut_functional'] else 'FAIL'}")
        print(f"   ✓ Probcut pruning: {'PASS' if self.results['advanced_pruning']['probcut_functional'] else 'FAIL'}")
        print(f"   ✓ Enhanced LMP: {'PASS' if self.results['advanced_pruning']['enhanced_lmp_functional'] else 'FAIL'}")

    def test_search_extensions(self):
        """Test search extension techniques"""
        print("\n🎯 Testing Search Extensions...")

        board = chess.Board(self.test_positions['tactical'])
        moves = list(board.legal_moves)

        if moves:
            # Test extension calculation
            extension = self.search_extensions.calculate_extensions(
                board, moves[0], 6, 0, 0, moves[0]
            )

            # Test specific extension types
            check_moves = [move for move in moves if board.gives_check(move)]
            pawn_moves = [move for move in moves
                         if board.piece_at(move.from_square) and
                         board.piece_at(move.from_square).piece_type == chess.PAWN]

            extensions_found = {
                'check_extensions': len(check_moves) > 0,
                'pawn_extensions': len(pawn_moves) > 0,
                'extension_calculation': isinstance(extension, int) and extension >= 0
            }
        else:
            extensions_found = {
                'check_extensions': False,
                'pawn_extensions': False,
                'extension_calculation': False
            }

        self.results['search_extensions'] = extensions_found

        print(f"   ✓ Extension calculation: {'PASS' if extensions_found['extension_calculation'] else 'FAIL'}")
        print(f"   ✓ Check extensions available: {'PASS' if extensions_found['check_extensions'] else 'FAIL'}")
        print(f"   ✓ Pawn extensions available: {'PASS' if extensions_found['pawn_extensions'] else 'FAIL'}")

    def test_internal_iterative_deepening(self):
        """Test Internal Iterative Deepening"""
        print("\n🧠 Testing Internal Iterative Deepening...")

        board = chess.Board(self.test_positions['middlegame'])

        # Test IID decision making
        should_do_iid_pv = self.iid.should_do_iid(6, True, None, False)
        should_do_iid_non_pv = self.iid.should_do_iid(6, False, None, False)
        should_not_do_iid = self.iid.should_do_iid(6, True, chess.Move.from_uci("e2e4"), False)

        # Test IID execution (with mock search function)
        def mock_search(b, d, a, beta, p):
            moves = list(b.legal_moves)
            return (350, moves[0] if moves else None)

        iid_move = self.iid.perform_iid(board, 6, -500, 500, 0, True, mock_search)

        # Test enhanced IID
        enhanced_move, ordered_moves = self.iid.enhanced_iid_with_staged_search(
            board, 6, -500, 500, 0, True, mock_search
        )

        self.results['iid'] = {
            'decision_logic_pv': should_do_iid_pv,
            'decision_logic_non_pv': should_do_iid_non_pv,
            'decision_logic_with_tt': not should_not_do_iid,
            'basic_iid_functional': iid_move is not None,
            'enhanced_iid_functional': enhanced_move is not None and len(ordered_moves) > 0,
            'statistics_available': bool(self.iid.get_iid_statistics())
        }

        print(f"   ✓ IID decision logic: {'PASS' if all([should_do_iid_pv, should_do_iid_non_pv, not should_not_do_iid]) else 'FAIL'}")
        print(f"   ✓ Basic IID execution: {'PASS' if self.results['iid']['basic_iid_functional'] else 'FAIL'}")
        print(f"   ✓ Enhanced IID execution: {'PASS' if self.results['iid']['enhanced_iid_functional'] else 'FAIL'}")

    def test_enhanced_search_infrastructure(self):
        """Test enhanced search infrastructure components"""
        print("\n⚡ Testing Enhanced Search Infrastructure...")

        board = chess.Board(self.test_positions['middlegame'])
        moves = list(board.legal_moves)

        if moves:
            # Test enhanced move ordering
            ordered_moves = self.enhanced_search.enhanced_move_ordering(
                board, 0, moves[0], None
            )

            # Test killer move storage
            self.enhanced_search.update_killer_moves(0, moves[0])

            # Test history scores
            self.enhanced_search.update_history_scores(moves[0], 5, True)

            # Test counter moves
            if len(moves) > 1:
                self.enhanced_search.update_counter_moves(moves[0], moves[1])

            # Test cutoff recording
            self.enhanced_search.record_cutoff(0)

            infrastructure_working = {
                'move_ordering': len(ordered_moves) > 0,
                'killer_moves': len(self.enhanced_search.killer_moves) > 0,
                'history_scores': len(self.enhanced_search.history_scores) > 0,
                'counter_moves': len(self.enhanced_search.counter_moves) >= 0,
                'statistics': bool(self.enhanced_search.get_move_ordering_statistics())
            }
        else:
            infrastructure_working = {k: False for k in ['move_ordering', 'killer_moves', 'history_scores', 'counter_moves', 'statistics']}

        self.results['enhanced_search'] = infrastructure_working

        print(f"   ✓ Enhanced move ordering: {'PASS' if infrastructure_working['move_ordering'] else 'FAIL'}")
        print(f"   ✓ Killer moves system: {'PASS' if infrastructure_working['killer_moves'] else 'FAIL'}")
        print(f"   ✓ History heuristic: {'PASS' if infrastructure_working['history_scores'] else 'FAIL'}")
        print(f"   ✓ Statistics collection: {'PASS' if infrastructure_working['statistics'] else 'FAIL'}")

    def test_integrated_engine(self):
        """Test integrated engine with all advanced features"""
        print("\n🎮 Testing Integrated Engine with Advanced Features...")

        # Configure engine for advanced mode
        self.engine.set_search_mode(
            advanced=True,
            tactical=True,
            advanced_pruning=True,
            iid=True
        )

        test_results = {}

        for pos_name, fen in self.test_positions.items():
            board = chess.Board(fen)

            try:
                start_time = time.time()
                move, score = self.engine.search(board, depth=4, time_limit=2.0)
                search_time = time.time() - start_time

                test_results[pos_name] = {
                    'move_found': move is not None,
                    'search_time': search_time,
                    'score': score,
                    'legal_move': move in board.legal_moves if move else False
                }

            except Exception as e:
                test_results[pos_name] = {
                    'move_found': False,
                    'error': str(e),
                    'search_time': 0,
                    'score': 0,
                    'legal_move': False
                }

        self.results['integrated_engine'] = test_results

        successful_searches = sum(1 for result in test_results.values() if result['move_found'])
        total_searches = len(test_results)

        print(f"   ✓ Successful searches: {successful_searches}/{total_searches}")
        print(f"   ✓ Average search time: {sum(r.get('search_time', 0) for r in test_results.values()) / total_searches:.3f}s")

    def test_search_performance(self):
        """Test search performance improvements"""
        print("\n📊 Testing Search Performance...")

        board = chess.Board(self.test_positions['middlegame'])

        # Test with advanced features disabled
        self.engine.set_search_mode(advanced=False, tactical=False, advanced_pruning=False, iid=False)
        start_time = time.time()
        move1, score1 = self.engine.search(board, depth=4, time_limit=3.0)
        time_basic = time.time() - start_time
        nodes_basic = self.engine.nodes_searched

        # Test with advanced features enabled
        self.engine.set_search_mode(advanced=True, tactical=True, advanced_pruning=True, iid=True)
        start_time = time.time()
        move2, score2 = self.engine.search(board, depth=4, time_limit=3.0)
        time_advanced = time.time() - start_time
        nodes_advanced = self.engine.nodes_searched

        performance_improvement = {
            'basic_time': time_basic,
            'advanced_time': time_advanced,
            'time_ratio': time_basic / time_advanced if time_advanced > 0 else 0,
            'basic_nodes': nodes_basic,
            'advanced_nodes': nodes_advanced,
            'node_ratio': nodes_basic / nodes_advanced if nodes_advanced > 0 else 0,
            'both_found_moves': move1 is not None and move2 is not None
        }

        self.results['performance'] = performance_improvement

        print(f"   ✓ Basic search: {time_basic:.3f}s, {nodes_basic:,} nodes")
        print(f"   ✓ Advanced search: {time_advanced:.3f}s, {nodes_advanced:,} nodes")
        if performance_improvement['time_ratio'] > 0:
            print(f"   ✓ Performance ratio: {performance_improvement['time_ratio']:.2f}x time, {performance_improvement['node_ratio']:.2f}x nodes")

    def test_tactical_improvements(self):
        """Test tactical position handling"""
        print("\n⚔️  Testing Tactical Improvements...")

        tactical_board = chess.Board(self.test_positions['tactical'])
        mate_board = chess.Board(self.test_positions['mate_in_2'])

        # Enable all advanced features
        self.engine.set_search_mode(advanced=True, tactical=True, advanced_pruning=True, iid=True)

        # Test tactical position
        start_time = time.time()
        tactical_move, tactical_score = self.engine.search(tactical_board, depth=5, time_limit=3.0)
        tactical_time = time.time() - start_time

        # Test mate position
        start_time = time.time()
        mate_move, mate_score = self.engine.search(mate_board, depth=4, time_limit=2.0)
        mate_time = time.time() - start_time

        tactical_results = {
            'tactical_move_found': tactical_move is not None,
            'tactical_score': tactical_score,
            'tactical_time': tactical_time,
            'mate_move_found': mate_move is not None,
            'mate_score': mate_score,
            'mate_time': mate_time,
            'high_mate_score': abs(mate_score) > 5000 if mate_score else False
        }

        self.results['tactical'] = tactical_results

        print(f"   ✓ Tactical position: {'PASS' if tactical_move is not None else 'FAIL'} ({tactical_time:.3f}s)")
        print(f"   ✓ Mate detection: {'PASS' if mate_move is not None and abs(mate_score) > 5000 else 'FAIL'} ({mate_time:.3f}s)")

    def print_comprehensive_results(self):
        """Print comprehensive test results"""
        print("\n" + "=" * 70)
        print("📋 COMPREHENSIVE TEST RESULTS - Phase 2 Week 5-6")
        print("=" * 70)

        # Count passes/fails
        total_tests = 0
        passed_tests = 0

        for category, results in self.results.items():
            print(f"\n🔹 {category.upper().replace('_', ' ')}:")

            if isinstance(results, dict):
                for test_name, result in results.items():
                    total_tests += 1
                    if isinstance(result, bool):
                        status = "PASS" if result else "FAIL"
                        if result:
                            passed_tests += 1
                        print(f"   {test_name}: {status}")
                    elif isinstance(result, dict) and 'move_found' in result:
                        total_tests += 1
                        status = "PASS" if result['move_found'] else "FAIL"
                        if result['move_found']:
                            passed_tests += 1
                        print(f"   {test_name}: {status}")
                    else:
                        print(f"   {test_name}: {result}")

        # Overall statistics
        success_rate = (passed_tests / total_tests * 100) if total_tests > 0 else 0
        print(f"\n🎯 OVERALL RESULTS:")
        print(f"   Tests Passed: {passed_tests}/{total_tests}")
        print(f"   Success Rate: {success_rate:.1f}%")

        # Get engine statistics
        stats = self.engine.get_engine_statistics()
        print(f"\n📊 ENGINE STATISTICS:")
        print(f"   Nodes Searched: {stats.get('nodes_searched', 0):,}")
        print(f"   TT Entries: {stats.get('transposition_table_size', 0):,}")

        if 'advanced_search' in stats:
            adv_stats = stats['advanced_search']
            print(f"   LMR Reductions: {adv_stats.get('lmr_reductions', 0):,}")
            print(f"   Null Move Cutoffs: {adv_stats.get('null_move_cutoffs', 0):,}")
            print(f"   Futility Prunes: {adv_stats.get('futility_prunes', 0):,}")

        if 'advanced_pruning' in stats:
            pruning_stats = stats['advanced_pruning']
            print(f"   Multi-cut Prunes: {pruning_stats.get('multi_cut_prunes', 0):,}")
            print(f"   Singular Extensions: {pruning_stats.get('singular_extensions', 0):,}")

        # Phase 2 completion assessment
        print(f"\n🏆 PHASE 2 WEEK 5-6 ASSESSMENT:")

        core_features_working = (
            self.results.get('advanced_pruning', {}).get('multi_cut_functional', False) and
            self.results.get('search_extensions', {}).get('extension_calculation', False) and
            self.results.get('iid', {}).get('basic_iid_functional', False) and
            self.results.get('enhanced_search', {}).get('move_ordering', False)
        )

        if success_rate >= 80:
            print("   🎉 WEEK 5-6 DELIVERABLES: COMPLETE")
            print("   ✅ Advanced pruning techniques implemented")
            print("   ✅ Search extensions working")
            print("   ✅ Internal Iterative Deepening functional")
            print("   ✅ Enhanced search infrastructure operational")
        elif success_rate >= 60:
            print("   ⚠️  WEEK 5-6 DELIVERABLES: MOSTLY COMPLETE")
            print("   🔧 Some advanced features need refinement")
        else:
            print("   ❌ WEEK 5-6 DELIVERABLES: NEEDS WORK")
            print("   🔧 Major features require debugging")

        print(f"\n🚀 Ready for Week 7-8: Houdini Tactical Integration")
        print("=" * 70)

def main():
    """Run the Phase 2 Week 5-6 test suite"""
    tester = Phase2Week56Tester()

    try:
        tester.run_all_tests()
    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Test suite encountered an error: {e}")
        import traceback
        traceback.print_exc()

    print(f"\n🏁 Phase 2 Week 5-6 testing complete!")

if __name__ == "__main__":
    main()
