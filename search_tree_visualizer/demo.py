#!/usr/bin/env python3
"""
Chess Search Tree Visualizer Demo Script

This script demonstrates the key features of the search tree visualizer
by running automated searches on interesting chess positions.
"""

import asyncio
import json
import time
import sys
import os
from pathlib import Path
from typing import List, Dict, Any

# Add the project to path
script_dir = Path(__file__).parent
sys.path.insert(0, str(script_dir.parent))
sys.path.insert(0, str(script_dir / 'backend'))

try:
    from instrumented_engine import InstrumentedChessEngine, SearchTreeCapture
    from protocol import search_tree_protocol
    import chess
except ImportError as e:
    print(f"Error importing required modules: {e}")
    print("Please ensure all dependencies are installed: pip install -r requirements.txt")
    sys.exit(1)


class VisualizerDemo:
    """Demo class for showcasing visualizer features"""

    def __init__(self):
        self.engine = InstrumentedChessEngine()
        self.capture = SearchTreeCapture()

        # Demo positions with interesting characteristics
        self.demo_positions = [
            {
                'name': 'Starting Position',
                'fen': 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1',
                'description': 'Classic opening position - shows basic tree exploration',
                'depth': 5,
                'time_limit': 3.0
            },
            {
                'name': 'Tactical Position',
                'fen': 'r1bqkb1r/pppp1ppp/2n2n2/1B2p3/4P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4',
                'description': 'Italian Game - tactical opportunities and pruning',
                'depth': 6,
                'time_limit': 5.0
            },
            {
                'name': 'Endgame Position',
                'fen': '8/8/8/4k3/4K3/8/6Q1/8 w - - 0 1',
                'description': 'King and Queen vs King - deep search with mate threats',
                'depth': 8,
                'time_limit': 4.0
            },
            {
                'name': 'Complex Middlegame',
                'fen': 'r2q1rk1/ppp2ppp/2n1bn2/2bpp3/3PP3/2N2N2/PPP1BPPP/R1BQK2R w KQ - 0 8',
                'description': 'Rich position with many candidate moves and evaluations',
                'depth': 5,
                'time_limit': 6.0
            },
            {
                'name': 'Forced Mate',
                'fen': '6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1',
                'description': 'Back-rank mate pattern - shows mate detection',
                'depth': 4,
                'time_limit': 2.0
            }
        ]

    def print_banner(self):
        """Print demo banner"""
        print("=" * 80)
        print("🚀 CHESS SEARCH TREE VISUALIZER DEMO")
        print("=" * 80)
        print()
        print("This demo will showcase the visualizer by analyzing several interesting")
        print("chess positions. Each position demonstrates different aspects of the")
        print("search tree visualization:")
        print()
        print("🌳 Tree structure and node expansion")
        print("🔍 Search algorithms and pruning")
        print("📊 Evaluation scores and statistics")
        print("⚡ Real-time updates and animations")
        print("🎯 Principal variation and best moves")
        print()
        print("=" * 80)

    def print_position_info(self, position: Dict[str, Any], index: int):
        """Print information about a demo position"""
        print(f"\n📍 Position {index + 1}: {position['name']}")
        print(f"   Description: {position['description']}")
        print(f"   FEN: {position['fen']}")
        print(f"   Search depth: {position['depth']}")
        print(f"   Time limit: {position['time_limit']}s")
        print("-" * 60)

    def analyze_position(self, position: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze a single position and return results"""
        print(f"🔍 Starting analysis of {position['name']}...")

        # Create chess board
        board = chess.Board(position['fen'])

        # Start capturing events
        self.capture.start_capture()

        # Perform search
        start_time = time.time()
        try:
            best_move, best_score = self.engine.search_with_visualization(
                board, position['depth'], position['time_limit']
            )
        except Exception as e:
            print(f"❌ Error during search: {e}")
            return None
        finally:
            self.capture.stop_capture()

        end_time = time.time()
        search_time = end_time - start_time

        # Get engine statistics
        stats = self.engine.get_engine_stats()

        # Get captured events
        search_tree = None
        if self.engine.current_search_id:
            search_tree = self.capture.get_search_tree(self.engine.current_search_id)

        return {
            'position': position,
            'best_move': best_move,
            'best_score': best_score,
            'search_time': search_time,
            'stats': stats,
            'search_tree': search_tree,
            'board': board
        }

    def print_analysis_results(self, result: Dict[str, Any]):
        """Print analysis results"""
        if not result:
            return

        position = result['position']
        best_move = result['best_move']
        best_score = result['best_score']
        search_time = result['search_time']
        stats = result['stats']
        board = result['board']

        print(f"✅ Analysis of {position['name']} completed!")
        print()

        # Best move
        if best_move:
            try:
                move_san = board.san(best_move)
                print(f"🎯 Best move: {move_san} ({best_move.uci()})")
            except:
                print(f"🎯 Best move: {best_move.uci()}")
        else:
            print("🎯 Best move: None found")

        # Score
        score_str = self.format_score(best_score)
        print(f"📊 Evaluation: {score_str}")

        # Statistics
        print(f"⏱️  Search time: {search_time:.2f}s")
        print(f"🔢 Nodes searched: {stats.get('nodes_searched', 0):,}")

        if search_time > 0:
            nps = stats.get('nodes_searched', 0) / search_time
            print(f"🚀 Nodes per second: {nps:,.0f}")

        print(f"📏 Max depth reached: {stats.get('max_depth_reached', 0)}")

        # Tree statistics
        search_tree = result.get('search_tree')
        if search_tree:
            node_count = len(search_tree.get('nodes', {}))
            print(f"🌳 Tree nodes created: {node_count}")

            # Count events by type
            events = search_tree.get('events', [])
            event_counts = {}
            for event in events:
                # Handle both dict and dataclass objects
                if hasattr(event, 'event_type'):
                    event_type = event.event_type.value if hasattr(event.event_type, 'value') else str(event.event_type)
                elif isinstance(event, dict):
                    event_type = event.get('event_type', 'unknown')
                else:
                    event_type = 'unknown'
                event_counts[event_type] = event_counts.get(event_type, 0) + 1

            if event_counts:
                print("📈 Events captured:")
                for event_type, count in sorted(event_counts.items()):
                    print(f"   {event_type}: {count}")

    def format_score(self, score: int) -> str:
        """Format score for display"""
        if score is None:
            return "N/A"

        # Handle mate scores
        if abs(score) > 9000:
            mate_in = (10000 - abs(score)) // 2
            if score > 0:
                return f"Mate in {mate_in}"
            else:
                return f"Mated in {mate_in}"

        # Regular scores (centipawns)
        pawns = score / 100.0
        if pawns >= 0:
            return f"+{pawns:.2f}"
        else:
            return f"{pawns:.2f}"

    def export_demo_data(self, results: List[Dict[str, Any]]):
        """Export demo results to JSON file"""
        export_data = {
            'demo_timestamp': time.time(),
            'demo_date': time.strftime('%Y-%m-%d %H:%M:%S'),
            'total_positions': len(results),
            'positions': []
        }

        for result in results:
            if not result:
                continue

            position_data = {
                'name': result['position']['name'],
                'fen': result['position']['fen'],
                'description': result['position']['description'],
                'best_move_uci': result['best_move'].uci() if result['best_move'] else None,
                'best_score': result['best_score'],
                'search_time': result['search_time'],
                'nodes_searched': result['stats'].get('nodes_searched', 0),
                'max_depth': result['stats'].get('max_depth_reached', 0)
            }

            # Add tree statistics if available
            search_tree = result.get('search_tree')
            if search_tree:
                position_data['tree_nodes'] = len(search_tree.get('nodes', {}))
                position_data['total_events'] = len(search_tree.get('events', []))

            export_data['positions'].append(position_data)

        # Save to file
        output_file = script_dir / 'demo_results.json'
        try:
            with open(output_file, 'w') as f:
                json.dump(export_data, f, indent=2)
            print(f"📁 Demo results exported to: {output_file}")
        except Exception as e:
            print(f"❌ Error exporting results: {e}")

    def run_interactive_demo(self):
        """Run interactive demo where user chooses positions"""
        self.print_banner()

        results = []

        while True:
            print("\n🎮 Interactive Demo Menu:")
            print("=" * 40)

            for i, pos in enumerate(self.demo_positions):
                print(f"{i + 1}. {pos['name']}")

            print("0. Run all positions")
            print("q. Quit demo")
            print("-" * 40)

            try:
                choice = input("Select a position to analyze (1-5, 0, q): ").strip().lower()

                if choice == 'q':
                    break
                elif choice == '0':
                    # Run all positions
                    for i, position in enumerate(self.demo_positions):
                        self.print_position_info(position, i)
                        result = self.analyze_position(position)
                        if result:
                            self.print_analysis_results(result)
                            results.append(result)
                        print()
                    break
                else:
                    # Run specific position
                    pos_idx = int(choice) - 1
                    if 0 <= pos_idx < len(self.demo_positions):
                        position = self.demo_positions[pos_idx]
                        self.print_position_info(position, pos_idx)

                        result = self.analyze_position(position)
                        if result:
                            self.print_analysis_results(result)
                            results.append(result)
                    else:
                        print("❌ Invalid selection. Please try again.")

            except (ValueError, KeyboardInterrupt):
                print("\n👋 Demo interrupted by user")
                break

        # Export results if any
        if results:
            print(f"\n📋 Demo Summary: Analyzed {len(results)} positions")
            self.export_demo_data(results)

        print("\n🎉 Demo completed! Thank you for trying the Chess Search Tree Visualizer!")

    def run_automated_demo(self):
        """Run automated demo of all positions"""
        self.print_banner()

        print("🤖 Running automated demo of all positions...\n")

        results = []

        for i, position in enumerate(self.demo_positions):
            self.print_position_info(position, i)

            result = self.analyze_position(position)
            if result:
                self.print_analysis_results(result)
                results.append(result)

            print("\n" + "=" * 60)

            # Small delay between positions
            if i < len(self.demo_positions) - 1:
                time.sleep(1)

        # Final summary
        print(f"\n🎊 Automated demo completed!")
        print(f"📋 Successfully analyzed {len(results)} out of {len(self.demo_positions)} positions")

        if results:
            self.export_demo_data(results)

        print("\n💡 To see the visualizations in action, start the web server:")
        print("   python start_visualizer.py")
        print("   Then visit http://localhost:8000 in your browser!")


def main():
    """Main demo entry point"""
    import argparse

    parser = argparse.ArgumentParser(
        description="Chess Search Tree Visualizer Demo",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                    # Interactive demo
  %(prog)s --auto             # Automated demo
  %(prog)s --position 1       # Analyze specific position
        """
    )

    parser.add_argument(
        '--auto',
        action='store_true',
        help='Run automated demo of all positions'
    )

    parser.add_argument(
        '--position',
        type=int,
        metavar='N',
        help='Analyze specific position (1-5)'
    )

    args = parser.parse_args()

    try:
        demo = VisualizerDemo()

        if args.position:
            # Analyze specific position
            if 1 <= args.position <= len(demo.demo_positions):
                pos_idx = args.position - 1
                position = demo.demo_positions[pos_idx]

                demo.print_banner()
                demo.print_position_info(position, pos_idx)

                result = demo.analyze_position(position)
                if result:
                    demo.print_analysis_results(result)
                    demo.export_demo_data([result])
            else:
                print(f"❌ Invalid position number. Please use 1-{len(demo.demo_positions)}")
                return 1

        elif args.auto:
            # Run automated demo
            demo.run_automated_demo()
        else:
            # Run interactive demo
            demo.run_interactive_demo()

    except KeyboardInterrupt:
        print("\n👋 Demo interrupted by user")
        return 0
    except Exception as e:
        print(f"💥 Demo error: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
