#!/usr/bin/env python3
"""
Web-Chess Demo Runner
===================

This script helps you run and explore the Benjamin Fisher Web-Chess game
that we've cloned into your project. It provides easy access to the game
and demonstrates how to integrate it with your existing chess engine.

Author: AI Assistant
Date: January 2025
"""

import os
import sys
import webbrowser
import http.server
import socketserver
import threading
import time
from pathlib import Path

class WebChessDemo:
    """Demo runner for the Web-Chess repository"""

    def __init__(self):
        self.base_dir = Path(__file__).parent
        self.web_chess_dir = self.base_dir / "Web-Chess"
        self.port = 8080

    def check_installation(self):
        """Check if Web-Chess is properly installed"""
        if not self.web_chess_dir.exists():
            print("❌ Web-Chess directory not found!")
            print("Please ensure you've cloned the repository:")
            print("git clone https://github.com/benjaminfisher/Web-Chess.git")
            return False

        required_files = [
            "index.html",
            "js/chess.js",
            "css/style.css",
            "images/king_white.png",
            "images/queen_black.png"
        ]

        missing_files = []
        for file_path in required_files:
            if not (self.web_chess_dir / file_path).exists():
                missing_files.append(file_path)

        if missing_files:
            print(f"❌ Missing required files: {missing_files}")
            return False

        print("✅ Web-Chess installation verified!")
        return True

    def start_server(self):
        """Start a local web server to serve the Web-Chess game"""
        try:
            # Change to the Web-Chess directory
            os.chdir(self.web_chess_dir)

            # Create a simple HTTP server
            handler = http.server.SimpleHTTPRequestHandler

            with socketserver.TCPServer(("", self.port), handler) as httpd:
                print(f"🚀 Starting Web-Chess server on port {self.port}")
                print(f"📁 Serving files from: {self.web_chess_dir}")
                print(f"🌐 Game URL: http://localhost:{self.port}")
                print("Press Ctrl+C to stop the server")

                # Start server in a separate thread
                server_thread = threading.Thread(target=httpd.serve_forever)
                server_thread.daemon = True
                server_thread.start()

                # Wait a moment for server to start
                time.sleep(2)

                # Open browser
                webbrowser.open(f"http://localhost:{self.port}")

                try:
                    # Keep the main thread alive
                    while True:
                        time.sleep(1)
                except KeyboardInterrupt:
                    print("\n🛑 Stopping server...")
                    httpd.shutdown()

        except OSError as e:
            if "Address already in use" in str(e):
                print(f"❌ Port {self.port} is already in use!")
                print("Try a different port or stop the existing server.")
            else:
                print(f"❌ Server error: {e}")

    def show_info(self):
        """Display information about the Web-Chess game"""
        info = """
🎮 Web-Chess Game Information
============================

📊 Game Features:
  ✅ Complete chess rules implementation
  ✅ Castling, En Passant, Pawn Promotion
  ✅ Check, Checkmate, Stalemate detection
  ✅ Beautiful marble board design
  ✅ Move history logging
  ✅ Captured pieces display
  ✅ Two-player hot-seat gameplay

🎨 Visual Features:
  ✅ Marble background texture
  ✅ Classic PNG chess pieces
  ✅ Semi-transparent square overlays
  ✅ Hover effects and highlighting
  ✅ Professional color scheme

🛠️ Technical Details:
  ✅ Pure HTML5/CSS3/JavaScript
  ✅ jQuery-based interactions
  ✅ Object-oriented architecture
  ✅ Modular piece classes
  ✅ No server-side dependencies

📁 Assets Available:
  🖼️ 12 PNG chess pieces (optimized sizes)
  🎨 Marble board background
  📝 Complete CSS styling
  🧩 Modular JavaScript components

🔗 Integration with Your Engine:
  📋 Compare with your CBurnett SVG pieces
  🎨 Learn from the marble board styling
  📊 Study the move logging system
  🎯 Understand the click-based interface
        """
        print(info)

    def compare_pieces(self):
        """Compare Web-Chess pieces with your existing pieces"""
        print("\n🔍 Chess Piece Comparison")
        print("=" * 50)

        # Check your current pieces
        your_pieces_dir = self.base_dir / "assets" / "pieces"
        web_pieces_dir = self.web_chess_dir / "images"

        print(f"📁 Your pieces (SVG): {your_pieces_dir}")
        print(f"📁 Web-Chess pieces (PNG): {web_pieces_dir}")
        print()

        # List piece files
        piece_types = ['king', 'queen', 'rook', 'bishop', 'knight', 'pawn']
        colors = ['white', 'black']

        print("| Piece Type | Your SVG | Web-Chess PNG | Size Comparison |")
        print("|------------|----------|---------------|-----------------|")

        for color in colors:
            for piece in piece_types:
                your_piece = your_pieces_dir / f"{color}_{piece}.svg"
                web_piece = web_pieces_dir / f"{piece}_{color}.png"

                your_size = "✅" if your_piece.exists() else "❌"
                web_size = "✅" if web_piece.exists() else "❌"

                if web_piece.exists():
                    size_kb = web_piece.stat().st_size / 1024
                    size_info = f"{size_kb:.1f}KB"
                else:
                    size_info = "N/A"

                print(f"| {color.title()} {piece.title()} | {your_size} | {web_size} | {size_info} |")

    def extract_pieces(self):
        """Extract Web-Chess pieces to your assets directory"""
        print("\n📦 Extracting Web-Chess pieces...")

        source_dir = self.web_chess_dir / "images"
        target_dir = self.base_dir / "assets" / "web_chess_pieces"

        # Create target directory
        target_dir.mkdir(exist_ok=True)

        piece_files = [
            'bishop_black.png', 'bishop_white.png',
            'king_black.png', 'king_white.png',
            'knight_black.png', 'knight_white.png',
            'pawn_black.png', 'pawn_white.png',
            'queen_black.png', 'queen_white.png',
            'rook_black.png', 'rook_white.png'
        ]

        copied_files = []
        for piece_file in piece_files:
            source_path = source_dir / piece_file
            target_path = target_dir / piece_file

            if source_path.exists():
                # Copy file content
                with open(source_path, 'rb') as src, open(target_path, 'wb') as dst:
                    dst.write(src.read())
                copied_files.append(piece_file)
                print(f"  ✅ Copied: {piece_file}")
            else:
                print(f"  ❌ Missing: {piece_file}")

        print(f"\n🎉 Successfully copied {len(copied_files)}/12 piece files!")
        print(f"📁 Files saved to: {target_dir}")

        # Also copy the marble background
        marble_source = source_dir / "marble.jpg"
        marble_target = target_dir / "marble.jpg"

        if marble_source.exists():
            with open(marble_source, 'rb') as src, open(marble_target, 'wb') as dst:
                dst.write(src.read())
            print(f"  ✅ Bonus: marble.jpg background copied!")

def main():
    """Main function to run the Web-Chess demo"""
    demo = WebChessDemo()

    if len(sys.argv) < 2:
        print("🎮 Web-Chess Demo Runner")
        print("=" * 30)
        print("Available commands:")
        print("  python run_web_chess_demo.py start     - Start the game server")
        print("  python run_web_chess_demo.py info      - Show game information")
        print("  python run_web_chess_demo.py compare   - Compare piece assets")
        print("  python run_web_chess_demo.py extract   - Extract pieces to your assets")
        print("  python run_web_chess_demo.py check     - Verify installation")
        return

    command = sys.argv[1].lower()

    if command == "check":
        demo.check_installation()
    elif command == "start":
        if demo.check_installation():
            demo.start_server()
    elif command == "info":
        demo.show_info()
    elif command == "compare":
        demo.compare_pieces()
    elif command == "extract":
        demo.extract_pieces()
    else:
        print(f"❌ Unknown command: {command}")
        print("Use 'python run_web_chess_demo.py' to see available commands")

if __name__ == "__main__":
    main()
