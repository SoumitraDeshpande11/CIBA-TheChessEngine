#!/usr/bin/env python3
"""
macOS-Compatible Launcher for Project Arceus Chess Engine Showcase
Works from any directory and handles Python path issues
"""

import subprocess
import sys
import os
from pathlib import Path

def main():
    """Main launcher function for macOS"""
    print("🚀 Project Arceus Chess Engine Showcase - macOS Launcher")
    print("=" * 60)

    # Get the script directory
    script_dir = Path(__file__).parent.absolute()

    # Change to the correct directory
    os.chdir(script_dir)

    print(f"📁 Working directory: {script_dir}")
    print(f"🐍 Python version: {sys.version}")

    # Check if we have Python 3
    python_cmd = None

    # Try different Python commands
    for cmd in ['python3', 'python', '/usr/bin/python3']:
        try:
            result = subprocess.run([cmd, '--version'],
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0 and '3.' in result.stdout:
                python_cmd = cmd
                print(f"✅ Found Python: {cmd} - {result.stdout.strip()}")
                break
        except (subprocess.TimeoutExpired, FileNotFoundError):
            continue

    if not python_cmd:
        print("❌ Python 3 not found! Please install Python 3.8+")
        return 1

    # Check if required files exist
    required_files = [
        'run_showcase.py',
        'visual_engine_showcase.py',
        'engine_vs_engine_demo.py',
        'test_engine_basic.py'
    ]

    missing_files = []
    for file in required_files:
        if not (script_dir / file).exists():
            missing_files.append(file)

    if missing_files:
        print(f"❌ Missing files: {', '.join(missing_files)}")
        return 1

    print("✅ All showcase files found")

    # Try to install chess library if missing
    print("\n🔍 Checking dependencies...")
    try:
        import chess
        print("✅ python-chess library available")
    except ImportError:
        print("📦 Installing python-chess...")
        try:
            subprocess.check_call([python_cmd, '-m', 'pip', 'install', 'chess'])
            print("✅ python-chess installed successfully")
        except subprocess.CalledProcessError:
            print("⚠️  Could not install python-chess automatically")
            print("Please run: pip3 install chess")

    # Show menu
    while True:
        print("\n" + "=" * 60)
        print("🏆 CHESS ENGINE SHOWCASE MENU")
        print("=" * 60)
        print("1. 🧪 Basic Engine Test (Quick check)")
        print("2. 🎮 Visual Interactive Demo (if pygame available)")
        print("3. 🤖 Engine vs Engine Demo")
        print("4. 📚 Show Documentation")
        print("5. 🚪 Exit")
        print()

        try:
            choice = input("Enter your choice (1-5): ").strip()

            if choice == '1':
                print("\n🧪 Running Basic Engine Test...")
                try:
                    subprocess.run([python_cmd, 'test_engine_basic.py'])
                except KeyboardInterrupt:
                    print("\n⏹️  Test interrupted")

            elif choice == '2':
                print("\n🎮 Starting Visual Demo...")
                print("Note: This requires pygame. Install with: pip3 install pygame")
                try:
                    subprocess.run([python_cmd, 'visual_engine_showcase.py'])
                except KeyboardInterrupt:
                    print("\n⏹️  Demo interrupted")

            elif choice == '3':
                print("\n🤖 Starting Engine vs Engine Demo...")
                try:
                    subprocess.run([python_cmd, 'engine_vs_engine_demo.py'])
                except KeyboardInterrupt:
                    print("\n⏹️  Demo interrupted")

            elif choice == '4':
                print("\n📚 Documentation Files:")
                print("-" * 30)
                docs = [
                    ('README.md', 'Complete setup and usage guide'),
                    ('ENGINE_ANALYSIS_REPORT.md', 'Technical analysis of engine capabilities'),
                    ('PROJECT_SUMMARY.md', 'Final assessment and can it beat 1000 ELO?')
                ]

                for filename, description in docs:
                    if (script_dir / filename).exists():
                        print(f"✅ {filename} - {description}")
                    else:
                        print(f"❌ {filename} - Missing")

                print(f"\n📁 Files located in: {script_dir}")
                input("Press Enter to continue...")

            elif choice == '5':
                print("\n👋 Thanks for trying Project Arceus Chess Engine!")
                break

            else:
                print("❌ Invalid choice. Please enter 1-5.")

        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ An error occurred: {e}")

    return 0

if __name__ == "__main__":
    sys.exit(main())
