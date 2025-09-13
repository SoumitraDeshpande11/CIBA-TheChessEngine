#!/bin/bash

# Project Arceus Chess Engine Showcase Launcher for macOS
# This script handles Python path issues and provides easy access to demos

echo "🚀 Project Arceus Chess Engine Showcase - macOS Launcher"
echo "=========================================================="

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
cd "$SCRIPT_DIR"

echo "📁 Working directory: $SCRIPT_DIR"

# Find Python 3
PYTHON_CMD=""

for cmd in python3 /usr/bin/python3 /usr/local/bin/python3 python; do
    if command -v "$cmd" &> /dev/null; then
        VERSION=$($cmd --version 2>&1)
        if [[ $VERSION == *"Python 3"* ]]; then
            PYTHON_CMD="$cmd"
            echo "✅ Found Python: $cmd - $VERSION"
            break
        fi
    fi
done

if [ -z "$PYTHON_CMD" ]; then
    echo "❌ Python 3 not found! Please install Python 3.8+"
    echo "   Visit: https://www.python.org/downloads/"
    exit 1
fi

# Check for required files
echo "🔍 Checking showcase files..."
REQUIRED_FILES=("run_showcase.py" "visual_engine_showcase.py" "engine_vs_engine_demo.py" "test_engine_basic.py")

for file in "${REQUIRED_FILES[@]}"; do
    if [ -f "$file" ]; then
        echo "✅ $file"
    else
        echo "❌ Missing: $file"
        exit 1
    fi
done

# Install basic dependencies if needed
echo "📦 Checking dependencies..."
$PYTHON_CMD -c "import chess" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "Installing python-chess..."
    $PYTHON_CMD -m pip install chess
fi

# Show menu and run demos
while true; do
    echo ""
    echo "=========================================================="
    echo "🏆 CHESS ENGINE SHOWCASE MENU"
    echo "=========================================================="
    echo "1. 🧪 Quick Engine Test"
    echo "2. 🎮 Visual Interactive Demo"
    echo "3. 🤖 Engine vs Engine Tournament"
    echo "4. 📊 Full Showcase Menu"
    echo "5. 📚 View Documentation"
    echo "6. 🚪 Exit"
    echo ""

    read -p "Enter your choice (1-6): " choice

    case $choice in
        1)
            echo "🧪 Running basic engine test..."
            $PYTHON_CMD test_engine_basic.py
            ;;
        2)
            echo "🎮 Starting visual demo..."
            echo "Note: Requires pygame - install with: pip3 install pygame"
            $PYTHON_CMD visual_engine_showcase.py
            ;;
        3)
            echo "🤖 Starting engine tournament..."
            $PYTHON_CMD engine_vs_engine_demo.py
            ;;
        4)
            echo "📊 Starting full showcase..."
            $PYTHON_CMD run_showcase.py
            ;;
        5)
            echo "📚 Available Documentation:"
            echo "----------------------------"
            [ -f "README.md" ] && echo "✅ README.md - Setup and usage guide"
            [ -f "ENGINE_ANALYSIS_REPORT.md" ] && echo "✅ ENGINE_ANALYSIS_REPORT.md - Technical analysis"
            [ -f "PROJECT_SUMMARY.md" ] && echo "✅ PROJECT_SUMMARY.md - Final assessment"
            echo ""
            echo "📁 Location: $SCRIPT_DIR"
            echo "💡 Open these files in any text editor or markdown viewer"
            read -p "Press Enter to continue..."
            ;;
        6)
            echo "👋 Thanks for trying Project Arceus Chess Engine!"
            break
            ;;
        *)
            echo "❌ Invalid choice. Please enter 1-6."
            ;;
    esac

    echo ""
    read -p "Press Enter to return to menu..."
done

echo "🎉 Showcase session complete!"
