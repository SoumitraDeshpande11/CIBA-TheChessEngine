#!/usr/bin/env python3
"""
Visual Chess Engine Showcase - Project Arceus
Interactive demonstration of chess engine capabilities with visual gameplay
"""

import pygame
import chess
import chess.svg
import sys
import os
import time
import threading
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
import json

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Chess engine imports with fallbacks
ENGINE_AVAILABLE = False
try:
    from ciba_main import CIBAMaster
    from chess_engine import ChessEngine
    ENGINE_AVAILABLE = True
    print("✅ Project Arceus engine modules loaded successfully")
except ImportError as e:
    print(f"⚠️  Engine modules not available: {e}")
    print("🔄 Running in demo mode with basic engine")

# Initialize Pygame
pygame.init()

# Constants
BOARD_SIZE = 640
SQUARE_SIZE = BOARD_SIZE // 8
INFO_PANEL_WIDTH = 300
WINDOW_WIDTH = BOARD_SIZE + INFO_PANEL_WIDTH
WINDOW_HEIGHT = BOARD_SIZE + 100  # Extra space for controls

# Colors
WHITE = (240, 217, 181)
BLACK = (181, 136, 99)
HIGHLIGHT = (255, 255, 0, 128)
MOVE_HIGHLIGHT = (0, 255, 0, 128)
CAPTURE_HIGHLIGHT = (255, 0, 0, 128)
LAST_MOVE = (255, 255, 0, 64)
CHECK_COLOR = (255, 0, 0, 128)

# Piece symbols to Unicode
PIECE_SYMBOLS = {
    'P': '♙', 'N': '♘', 'B': '♗', 'R': '♖', 'Q': '♕', 'K': '♔',
    'p': '♟', 'n': '♞', 'b': '♝', 'r': '♜', 'q': '♛', 'k': '♚'
}


class SimpleChessEngine:
    """Fallback chess engine for when main engine is unavailable"""

    def __init__(self):
        self.name = "Simple Engine"
        self.nodes_searched = 0
        self.search_time = 0

    def get_best_move(self, board: chess.Board, time_limit: float = 1.0) -> Optional[chess.Move]:
        """Get best move using simple evaluation"""
        start_time = time.time()
        self.nodes_searched = 0

        legal_moves = list(board.legal_moves)
        if not legal_moves:
            return None

        best_move = None
        best_score = float('-inf') if board.turn else float('inf')

        for move in legal_moves:
            if time.time() - start_time > time_limit:
                break

            board.push(move)
            score = self._evaluate_position(board)
            self.nodes_searched += 1
            board.pop()

            if board.turn:  # White to move
                if score > best_score:
                    best_score = score
                    best_move = move
            else:  # Black to move
                if score < best_score:
                    best_score = score
                    best_move = move

        self.search_time = time.time() - start_time
        return best_move

    def _evaluate_position(self, board: chess.Board) -> float:
        """Simple material evaluation"""
        if board.is_checkmate():
            return -9999 if board.turn else 9999
        if board.is_stalemate():
            return 0

        piece_values = {'p': 1, 'n': 3, 'b': 3, 'r': 5, 'q': 9, 'k': 0}
        score = 0

        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if piece:
                value = piece_values.get(piece.symbol().lower(), 0)
                score += value if piece.color else -value

        return score


class VisualChessShowcase:
    """Visual chess engine demonstration system"""

    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Project Arceus Chess Engine Showcase")

        self.board = chess.Board()
        self.selected_square = None
        self.legal_moves = []
        self.last_move = None
        self.flip_board = False

        # Engine setup
        self.engine = None
        self.engine_stats = {
            'name': 'Initializing...',
            'nodes_per_second': 0,
            'search_depth': 0,
            'evaluation': 0.0,
            'best_move': 'None',
            'thinking_time': 0.0
        }

        # Game state
        self.game_mode = 'human_vs_engine'  # human_vs_engine, engine_vs_engine, analysis
        self.engine_thinking = False
        self.auto_play = False
        self.move_history = []
        self.position_evaluations = []

        # UI elements
        self.font = pygame.font.Font(None, 24)
        self.title_font = pygame.font.Font(None, 32)
        self.piece_font = pygame.font.Font(None, 72)

        # Initialize engine
        self._initialize_engine()

    def _initialize_engine(self):
        """Initialize the chess engine"""
        if ENGINE_AVAILABLE:
            try:
                # Try to use the main Project Arceus engine
                self.engine = CIBAMaster()
                self.engine_stats['name'] = 'Project Arceus CIBA²'
                print("✅ Project Arceus engine initialized")
            except Exception as e:
                try:
                    # Fallback to basic chess engine
                    self.engine = ChessEngine()
                    self.engine_stats['name'] = 'Project Arceus Classical'
                    print(f"✅ Classical engine initialized (main engine failed: {e})")
                except Exception as e2:
                    print(f"❌ All engines failed: {e2}")
                    self.engine = SimpleChessEngine()
                    self.engine_stats['name'] = 'Simple Fallback Engine'
        else:
            self.engine = SimpleChessEngine()
            self.engine_stats['name'] = 'Simple Fallback Engine'

    def square_to_coords(self, square: int) -> Tuple[int, int]:
        """Convert chess square to screen coordinates"""
        file = square % 8
        rank = square // 8

        if self.flip_board:
            file = 7 - file
            rank = 7 - rank

        x = file * SQUARE_SIZE
        y = (7 - rank) * SQUARE_SIZE
        return x, y

    def coords_to_square(self, x: int, y: int) -> Optional[int]:
        """Convert screen coordinates to chess square"""
        if x < 0 or x >= BOARD_SIZE or y < 0 or y >= BOARD_SIZE:
            return None

        file = x // SQUARE_SIZE
        rank = 7 - (y // SQUARE_SIZE)

        if self.flip_board:
            file = 7 - file
            rank = 7 - rank

        return rank * 8 + file

    def draw_board(self):
        """Draw the chess board"""
        for rank in range(8):
            for file in range(8):
                square = rank * 8 + file
                x, y = self.square_to_coords(square)

                # Board colors
                color = WHITE if (rank + file) % 2 == 0 else BLACK
                pygame.draw.rect(self.screen, color, (x, y, SQUARE_SIZE, SQUARE_SIZE))

                # Highlight selected square
                if square == self.selected_square:
                    s = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE))
                    s.set_alpha(128)
                    s.fill((255, 255, 0))
                    self.screen.blit(s, (x, y))

                # Highlight last move
                if self.last_move and (square == self.last_move.from_square or square == self.last_move.to_square):
                    s = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE))
                    s.set_alpha(64)
                    s.fill((255, 255, 0))
                    self.screen.blit(s, (x, y))

                # Highlight legal moves
                if square in [move.to_square for move in self.legal_moves]:
                    pygame.draw.circle(self.screen, (0, 255, 0, 128),
                                     (x + SQUARE_SIZE//2, y + SQUARE_SIZE//2),
                                     SQUARE_SIZE//6, 3)

                # Highlight check
                piece = self.board.piece_at(square)
                if piece and piece.piece_type == chess.KING and self.board.is_check():
                    if piece.color == self.board.turn:
                        s = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE))
                        s.set_alpha(128)
                        s.fill((255, 0, 0))
                        self.screen.blit(s, (x, y))

    def draw_pieces(self):
        """Draw chess pieces"""
        for square in chess.SQUARES:
            piece = self.board.piece_at(square)
            if piece:
                x, y = self.square_to_coords(square)
                symbol = PIECE_SYMBOLS.get(piece.symbol(), piece.symbol())

                text = self.piece_font.render(symbol, True, (0, 0, 0))
                text_rect = text.get_rect(center=(x + SQUARE_SIZE//2, y + SQUARE_SIZE//2))
                self.screen.blit(text, text_rect)

    def draw_info_panel(self):
        """Draw information panel"""
        panel_x = BOARD_SIZE + 10
        y_offset = 10

        # Title
        title_text = self.title_font.render("Engine Showcase", True, (0, 0, 0))
        self.screen.blit(title_text, (panel_x, y_offset))
        y_offset += 40

        # Engine info
        info_lines = [
            f"Engine: {self.engine_stats['name']}",
            f"Mode: {self.game_mode.replace('_', ' ').title()}",
            f"Turn: {'White' if self.board.turn else 'Black'}",
            "",
            "Engine Statistics:",
            f"Nodes/sec: {self.engine_stats['nodes_per_second']:,}",
            f"Depth: {self.engine_stats['search_depth']}",
            f"Eval: {self.engine_stats['evaluation']:+.2f}",
            f"Best: {self.engine_stats['best_move']}",
            f"Time: {self.engine_stats['thinking_time']:.3f}s",
            "",
            "Game Status:",
            f"Moves: {self.board.fullmove_number}",
            f"Half-moves: {self.board.halfmove_clock}",
        ]

        if self.board.is_check():
            info_lines.append("Status: CHECK!")
        elif self.board.is_checkmate():
            winner = "Black" if self.board.turn else "White"
            info_lines.append(f"CHECKMATE! {winner} wins!")
        elif self.board.is_stalemate():
            info_lines.append("Status: STALEMATE!")
        elif self.board.is_insufficient_material():
            info_lines.append("Status: Draw - Insufficient material")

        for i, line in enumerate(info_lines):
            if line.startswith("Engine Statistics:") or line.startswith("Game Status:"):
                text = self.font.render(line, True, (0, 0, 150))
            elif "CHECK" in line or "CHECKMATE" in line:
                text = self.font.render(line, True, (255, 0, 0))
            elif line.startswith("Status:") and "Draw" in line:
                text = self.font.render(line, True, (150, 150, 0))
            else:
                text = self.font.render(line, True, (0, 0, 0))
            self.screen.blit(text, (panel_x, y_offset + i * 25))

    def draw_controls(self):
        """Draw control buttons"""
        y_pos = BOARD_SIZE + 10

        controls = [
            "F - Flip Board | R - Reset | A - Auto Play | S - Stop | E - Engine vs Engine"
        ]

        for i, control in enumerate(controls):
            text = self.font.render(control, True, (0, 0, 0))
            self.screen.blit(text, (10, y_pos + i * 30))

    def handle_square_click(self, square: int):
        """Handle clicking on a board square"""
        if self.engine_thinking:
            return

        piece = self.board.piece_at(square)

        # If no square selected, select this square if it has a piece of current player
        if self.selected_square is None:
            if piece and piece.color == self.board.turn:
                self.selected_square = square
                self.legal_moves = [move for move in self.board.legal_moves
                                  if move.from_square == square]
        else:
            # Try to make a move
            move = chess.Move(self.selected_square, square)

            # Handle promotion (default to queen)
            if (piece and piece.piece_type == chess.PAWN and
                (square // 8 == 7 or square // 8 == 0)):
                move = chess.Move(self.selected_square, square, promotion=chess.QUEEN)

            if move in self.board.legal_moves:
                self.make_move(move)
            else:
                # Select new square if it has a piece of current player
                if piece and piece.color == self.board.turn:
                    self.selected_square = square
                    self.legal_moves = [move for move in self.board.legal_moves
                                      if move.from_square == square]
                else:
                    self.selected_square = None
                    self.legal_moves = []

    def make_move(self, move: chess.Move):
        """Make a move on the board"""
        self.board.push(move)
        self.last_move = move
        self.selected_square = None
        self.legal_moves = []
        self.move_history.append(move)

        # Update display
        pygame.display.flip()

    def get_engine_move(self):
        """Get move from engine in separate thread"""
        if not self.engine or self.engine_thinking:
            return

        self.engine_thinking = True

        def think():
            try:
                start_time = time.time()

                # Get move from engine
                if hasattr(self.engine, 'get_best_move'):
                    if isinstance(self.engine, SimpleChessEngine):
                        move = self.engine.get_best_move(self.board, 2.0)
                        self.engine_stats.update({
                            'nodes_per_second': int(self.engine.nodes_searched / max(self.engine.search_time, 0.001)),
                            'search_depth': 3,  # Estimated
                            'thinking_time': self.engine.search_time,
                            'best_move': move.uci() if move else 'None'
                        })
                    else:
                        # Project Arceus engine
                        time_control = {'movetime': 2000}  # 2 seconds
                        move = self.engine.get_best_move(self.board, time_control)
                        thinking_time = time.time() - start_time

                        self.engine_stats.update({
                            'nodes_per_second': getattr(self.engine, 'nodes_searched', 0) // max(thinking_time, 0.001),
                            'search_depth': getattr(self.engine, 'search_depth', 8),
                            'thinking_time': thinking_time,
                            'best_move': move.uci() if move else 'None'
                        })
                else:
                    # Fallback for engines without get_best_move
                    legal_moves = list(self.board.legal_moves)
                    move = legal_moves[0] if legal_moves else None

                if move and move in self.board.legal_moves:
                    self.make_move(move)

            except Exception as e:
                print(f"Engine error: {e}")
            finally:
                self.engine_thinking = False

        threading.Thread(target=think, daemon=True).start()

    def reset_game(self):
        """Reset the game to starting position"""
        self.board = chess.Board()
        self.selected_square = None
        self.legal_moves = []
        self.last_move = None
        self.move_history = []
        self.position_evaluations = []
        self.engine_thinking = False

    def run_showcase(self):
        """Main showcase loop"""
        clock = pygame.time.Clock()
        running = True

        print("🚀 Visual Chess Engine Showcase Started!")
        print("Controls:")
        print("  Click squares to move pieces")
        print("  F - Flip board")
        print("  R - Reset game")
        print("  A - Toggle auto-play")
        print("  E - Engine vs Engine mode")
        print("  ESC - Exit")

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_f:
                        self.flip_board = not self.flip_board
                    elif event.key == pygame.K_r:
                        self.reset_game()
                    elif event.key == pygame.K_a:
                        self.auto_play = not self.auto_play
                    elif event.key == pygame.K_e:
                        self.game_mode = 'engine_vs_engine'
                        self.auto_play = True
                    elif event.key == pygame.K_s:
                        self.auto_play = False

                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:  # Left click
                        x, y = event.pos
                        if x < BOARD_SIZE and y < BOARD_SIZE:
                            square = self.coords_to_square(x, y)
                            if square is not None:
                                self.handle_square_click(square)

            # Auto-play logic
            if (self.auto_play and not self.engine_thinking and
                not self.board.is_game_over()):

                if (self.game_mode == 'engine_vs_engine' or
                    (self.game_mode == 'human_vs_engine' and not self.board.turn)):
                    self.get_engine_move()

            # Draw everything
            self.screen.fill((255, 255, 255))
            self.draw_board()
            self.draw_pieces()
            self.draw_info_panel()
            self.draw_controls()

            # Show thinking indicator
            if self.engine_thinking:
                thinking_text = self.font.render("Engine thinking...", True, (255, 0, 0))
                self.screen.blit(thinking_text, (10, BOARD_SIZE + 60))

            pygame.display.flip()
            clock.tick(30)  # 30 FPS

        pygame.quit()


def main():
    """Main function"""
    print("🏆 Project Arceus Chess Engine - Visual Showcase")
    print("=" * 50)

    try:
        showcase = VisualChessShowcase()
        showcase.run_showcase()
    except Exception as e:
        print(f"❌ Showcase failed to start: {e}")
        print("Ensure pygame is installed: pip install pygame")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
