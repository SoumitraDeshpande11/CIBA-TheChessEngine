#!/usr/bin/env python3
"""
Chess Search Tree Visualizer Startup Script

This script starts the visualization server and handles all the necessary
setup including dependency checking and environment configuration.
"""

import sys
import os
import subprocess
import time
import argparse
import signal
from pathlib import Path

# Add the chess engine to the path
script_dir = Path(__file__).parent
engine_dir = script_dir.parent
sys.path.insert(0, str(engine_dir))

def check_dependencies():
    """Check if all required dependencies are installed"""
    required_packages = [
        'fastapi',
        'uvicorn',
        'websockets',
        'chess',
        'pydantic',
        'asyncio-mqtt',
        'aiofiles'
    ]

    missing_packages = []

    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing_packages.append(package)

    return missing_packages

def install_dependencies(missing_packages):
    """Install missing dependencies"""
    print("Installing missing dependencies...")

    requirements_file = script_dir / 'requirements.txt'

    try:
        subprocess.check_call([
            sys.executable, '-m', 'pip', 'install', '-r', str(requirements_file)
        ])
        print("✓ Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Error installing dependencies: {e}")
        return False

def check_chess_engine():
    """Check if the chess engine is available"""
    try:
        from chess_engine import ChessEngine
        engine = ChessEngine()
        print("✓ Chess engine loaded successfully")
        return True
    except ImportError as e:
        print(f"✗ Error loading chess engine: {e}")
        return False
    except Exception as e:
        print(f"✗ Error initializing chess engine: {e}")
        return False

def setup_environment():
    """Setup the environment for the visualizer"""
    # Change to backend directory
    backend_dir = script_dir / 'backend'
    if backend_dir.exists():
        os.chdir(backend_dir)

    # Add backend to Python path
    sys.path.insert(0, str(backend_dir))

    return True

def start_server(host='0.0.0.0', port=8000, reload=False, log_level='info'):
    """Start the FastAPI server"""
    try:
        import uvicorn
        from server import app

        print(f"🚀 Starting Chess Search Tree Visualizer...")
        print(f"📡 Server will be available at: http://localhost:{port}")
        print(f"🌐 External access at: http://{host}:{port}")
        print("📊 Open the URL in your browser to use the visualizer")
        print("🔄 Press Ctrl+C to stop the server")
        print("-" * 60)

        # Start the server
        uvicorn.run(
            "server:app",
            host=host,
            port=port,
            reload=reload,
            log_level=log_level,
            access_log=True
        )

    except ImportError as e:
        print(f"✗ Error importing server module: {e}")
        return False
    except Exception as e:
        print(f"✗ Error starting server: {e}")
        return False

def signal_handler(signum, frame):
    """Handle shutdown signals"""
    print("\n🛑 Received shutdown signal. Stopping server...")
    sys.exit(0)

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Chess Search Tree Visualizer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                    # Start with default settings
  %(prog)s --port 8080        # Start on port 8080
  %(prog)s --host 127.0.0.1   # Start on localhost only
  %(prog)s --dev              # Start in development mode with auto-reload
  %(prog)s --check-only       # Only check dependencies
        """
    )

    parser.add_argument(
        '--host',
        default='0.0.0.0',
        help='Host to bind the server to (default: 0.0.0.0)'
    )

    parser.add_argument(
        '--port',
        type=int,
        default=8000,
        help='Port to bind the server to (default: 8000)'
    )

    parser.add_argument(
        '--dev',
        action='store_true',
        help='Run in development mode with auto-reload'
    )

    parser.add_argument(
        '--log-level',
        choices=['critical', 'error', 'warning', 'info', 'debug', 'trace'],
        default='info',
        help='Log level (default: info)'
    )

    parser.add_argument(
        '--check-only',
        action='store_true',
        help='Only check dependencies and engine, don\'t start server'
    )

    parser.add_argument(
        '--install-deps',
        action='store_true',
        help='Install missing dependencies automatically'
    )

    args = parser.parse_args()

    # Print header
    print("=" * 60)
    print("🏁 Chess Search Tree Visualizer")
    print("=" * 60)

    # Setup signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Check dependencies
    print("🔍 Checking dependencies...")
    missing_deps = check_dependencies()

    if missing_deps:
        print(f"✗ Missing dependencies: {', '.join(missing_deps)}")

        if args.install_deps:
            if not install_dependencies(missing_deps):
                return 1
        else:
            print("💡 Run with --install-deps to install them automatically")
            print(f"💡 Or manually install: pip install -r {script_dir / 'requirements.txt'}")
            return 1
    else:
        print("✓ All dependencies are installed")

    # Check chess engine
    print("🔍 Checking chess engine...")
    if not check_chess_engine():
        print("💡 Make sure the chess engine is properly configured")
        return 1

    # Setup environment
    print("🔧 Setting up environment...")
    if not setup_environment():
        return 1

    print("✓ Environment setup complete")

    # Exit if only checking
    if args.check_only:
        print("✅ All checks passed!")
        return 0

    # Start server
    try:
        start_server(
            host=args.host,
            port=args.port,
            reload=args.dev,
            log_level=args.log_level
        )
    except KeyboardInterrupt:
        print("\n👋 Server stopped by user")
        return 0
    except Exception as e:
        print(f"💥 Unexpected error: {e}")
        return 1

    return 0

if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n👋 Interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"💥 Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
