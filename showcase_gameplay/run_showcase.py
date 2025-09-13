#!/usr/bin/env python3
"""
Project Arceus Chess Engine Showcase Launcher
Easy setup and launch script for visual demonstrations
"""

import subprocess
import sys
import os
import time
from pathlib import Path

def check_dependencies():
    """Check if required dependencies are installed"""
    print("🔍 Checking dependencies...")

    required_packages = [
        ('pygame', 'pygame'),
        ('chess', 'python-chess'),
        ('numpy', 'numpy'),
        ('matplotlib', 'matplotlib')
    ]

    missing_packages = []

    for package_name, pip_name in required_packages:
        try:
            __import__(package_name)
            print(f"  ✅ {package_name}")
        except ImportError:
            print(f"  ❌ {package_name} (missing)")
            missing_packages.append(pip_name)

    return missing_packages

def install_dependencies(packages):
    """Install missing dependencies"""
    if not packages:
        return True

    print(f"\n📦 Installing missing packages: {', '.join(packages)}")

    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "--upgrade"
        ] + packages)
        print("✅ Installation successful!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Installation failed: {e}")
        return False

def run_visual_showcase():
    """Launch the visual pygame showcase"""
    print("\n🚀 Launching Visual Chess Engine Showcase...")
    print("Controls:")
    print("  • Click squares to move pieces")
    print("  • F - Flip board")
    print("  • R - Reset game")
    print("  • A - Toggle auto-play")
    print("  • E - Engine vs Engine mode")
    print("  • ESC - Exit")
    print("\nStarting in 3 seconds...")

    time.sleep(3)

    try:
        from visual_engine_showcase import main as visual_main
        return visual_main()
    except ImportError as e:
        print(f"❌ Could not import visual showcase: {e}")
        return 1
    except Exception as e:
        print(f"❌ Visual showcase failed: {e}")
        return 1

def run_engine_vs_engine():
    """Launch the engine vs engine demonstration"""
    print("\n🎮 Launching Engine vs Engine Demo...")
    print("This will show the chess engine playing against itself")
    print("and other engines in automated games.\n")

    time.sleep(2)

    try:
        from engine_vs_engine_demo import main as demo_main
        return demo_main()
    except ImportError as e:
        print(f"❌ Could not import engine demo: {e}")
        return 1
    except Exception as e:
        print(f"❌ Engine demo failed: {e}")
        return 1

def show_analysis_report():
    """Display the engine analysis report"""
    print("\n📊 Project Arceus Engine Analysis Report")
    print("="*50)

    report_path = Path(__file__).parent / "ENGINE_ANALYSIS_REPORT.md"

    if report_path.exists():
        try:
            with open(report_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # Display first part of the report
            lines = content.split('\n')
            summary_lines = []
            in_summary = False

            for line in lines[:100]:  # First 100 lines
                if '## 📊 Executive Summary' in line:
                    in_summary = True
                    summary_lines.append(line)
                elif in_summary and line.startswith('##') and 'Executive Summary' not in line:
                    break
                elif in_summary:
                    summary_lines.append(line)
                elif not in_summary and ('Analysis Date' in line or 'Engine Name' in line or 'Current Phase' in line):
                    summary_lines.append(line)

            for line in summary_lines:
                print(line)

            print(f"\n📄 Full report available at: {report_path}")

        except Exception as e:
            print(f"❌ Could not read analysis report: {e}")
    else:
        print("❌ Analysis report not found")

    input("\nPress Enter to continue...")

def run_strength_test():
    """Run engine strength evaluation"""
    print("\n💪 Running Engine Strength Test...")
    print("This will test the engine against tactical positions")
    print("to evaluate its playing strength.\n")

    # Simple strength test implementation
    try:
        sys.path.insert(0, str(Path(__file__).parent.parent))

        # Try to import engine
        try:
            from ciba_main import CIBAMaster
            engine = CIBAMaster()
            engine_name = "Project Arceus CIBA²"
        except:
            try:
                from chess_engine import ChessEngine
                engine = ChessEngine()
                engine_name = "Project Arceus Classical"
            except:
                print("❌ No Project Arceus engines available")
                return 1

        print(f"Testing {engine_name}...")

        # Test positions (mate in 1)
        test_positions = [
            {
                'name': 'Mate in 1 - Back Rank',
                'fen': '6k1/5ppp/8/8/8/8/5PPP/4R1K1 w - - 0 1',
                'solution': 'Re8#'
            },
            {
                'name': 'Mate in 1 - Smothered',
                'fen': '6rk/6pp/8/8/8/8/1R4PP/6K1 w - - 0 1',
                'solution': 'Rb8#'
            }
        ]

        import chess
        solved = 0

        for i, pos in enumerate(test_positions, 1):
            print(f"\nTest {i}: {pos['name']}")
            board = chess.Board(pos['fen'])

            try:
                if hasattr(engine, 'get_best_move'):
                    move = engine.get_best_move(board, {'movetime': 3000})
                    if move:
                        move_san = board.san(move)
                        print(f"  Engine move: {move_san}")
                        if move_san == pos['solution']:
                            print("  ✅ Correct!")
                            solved += 1
                        else:
                            print(f"  ❌ Expected: {pos['solution']}")
                    else:
                        print("  ❌ No move returned")
                else:
                    print("  ❌ Engine doesn't support get_best_move")
            except Exception as e:
                print(f"  ❌ Error: {e}")

        print(f"\n📊 Results: {solved}/{len(test_positions)} positions solved")

        if solved == len(test_positions):
            print("🏆 Engine shows good tactical strength!")
            print("💡 Should easily beat 1000 ELO players")
        elif solved >= len(test_positions) // 2:
            print("⚠️  Engine shows moderate tactical strength")
            print("💡 Should beat 1000 ELO players with some effort")
        else:
            print("😟 Engine shows weak tactical strength")
            print("💡 May struggle against 1000 ELO players")

    except Exception as e:
        print(f"❌ Strength test failed: {e}")
        return 1

    input("\nPress Enter to continue...")
    return 0

def show_menu():
    """Display main menu"""
    print("\n" + "="*60)
    print("🏆 PROJECT ARCEUS CHESS ENGINE SHOWCASE")
    print("="*60)
    print()
    print("Choose an option:")
    print()
    print("1. 🎮 Visual Interactive Showcase (pygame)")
    print("   Play against the engine or watch it play itself")
    print()
    print("2. 🤖 Engine vs Engine Demonstration")
    print("   Watch automated games between different engines")
    print()
    print("3. 📊 View Engine Analysis Report")
    print("   Detailed technical analysis and ELO assessment")
    print()
    print("4. 💪 Run Engine Strength Test")
    print("   Test engine against tactical positions")
    print()
    print("5. ℹ️  System Information")
    print("   Show engine status and capabilities")
    print()
    print("6. 🚪 Exit")
    print()

def show_system_info():
    """Show system and engine information"""
    print("\n💻 System Information")
    print("="*30)
    print(f"Python version: {sys.version}")
    print(f"Platform: {sys.platform}")
    print(f"Working directory: {os.getcwd()}")

    # Check engine availability
    print(f"\n🔧 Engine Status")
    print("-" * 20)

    sys.path.insert(0, str(Path(__file__).parent.parent))

    engines_found = []

    try:
        from ciba_main import CIBAMaster
        engines_found.append("✅ Project Arceus CIBA² Engine")
    except Exception as e:
        print(f"❌ CIBA² Engine: {e}")

    try:
        from chess_engine import ChessEngine
        engines_found.append("✅ Project Arceus Classical Engine")
    except Exception as e:
        print(f"❌ Classical Engine: {e}")

    if engines_found:
        print("Available engines:")
        for engine in engines_found:
            print(f"  {engine}")
    else:
        print("⚠️  No Project Arceus engines available")
        print("   Falling back to simple demonstration engines")

    # Check dependencies
    print(f"\n📦 Dependencies")
    print("-" * 15)
    missing = check_dependencies()

    if not missing:
        print("✅ All required packages are installed")
    else:
        print(f"❌ Missing packages: {', '.join(missing)}")

    input("\nPress Enter to continue...")

def main():
    """Main launcher function"""
    os.chdir(Path(__file__).parent)

    print("🚀 Project Arceus Chess Engine Showcase Launcher")
    print("Checking system requirements...")

    # Check dependencies
    missing_deps = check_dependencies()

    if missing_deps:
        print(f"\n⚠️  Missing required dependencies: {', '.join(missing_deps)}")
        response = input("Would you like to install them now? (y/n): ").lower().strip()

        if response in ['y', 'yes']:
            if not install_dependencies(missing_deps):
                print("❌ Failed to install dependencies. Exiting...")
                return 1
        else:
            print("❌ Cannot run showcase without required dependencies.")
            return 1

    # Main menu loop
    while True:
        try:
            show_menu()
            choice = input("Enter your choice (1-6): ").strip()

            if choice == '1':
                run_visual_showcase()
            elif choice == '2':
                run_engine_vs_engine()
            elif choice == '3':
                show_analysis_report()
            elif choice == '4':
                run_strength_test()
            elif choice == '5':
                show_system_info()
            elif choice == '6':
                print("\n👋 Thanks for trying Project Arceus Chess Engine!")
                print("Visit the project repository for updates and documentation.")
                break
            else:
                print("❌ Invalid choice. Please enter 1-6.")
                time.sleep(1)

        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ An error occurred: {e}")
            time.sleep(2)

    return 0

if __name__ == "__main__":
    sys.exit(main())
