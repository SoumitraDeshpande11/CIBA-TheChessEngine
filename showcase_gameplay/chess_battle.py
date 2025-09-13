#!/usr/bin/env python3
"""
Chess Battle - Project Arceus Engine Showcase
A visual chess interface showing two AI engines battling against each other
"""

import pygame
import chess
import sys
import os
import time
import threading
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Import professional pieces loader
try:
    from professional_pieces import get_piece_loader
    PROFESSIONAL_PIECES_AVAILABLE = True
    print("✅ Professional chess pieces loader imported")
except ImportError:
    PROFESSIONAL_PIECES_AVAILABLE = False
    print("⚠️  Professional pieces not available, using fallback")

# Try to import engines
try:
    from ciba_main import CIBAMaster
    from chess_engine import ChessEngine
    ENGINES_AVAILABLE = True
except ImportError:
    ENGINES_AVAILABLE = False

# Initialize Pygame
pygame.init()

# Game settings
BOARD_SIZE = 640
SQUARE_SIZE = BOARD_SIZE // 8
INFO_PANEL_WIDTH = 300
WINDOW_WIDTH = BOARD_SIZE + INFO_PANEL_WIDTH
WINDOW_HEIGHT = BOARD_SIZE
FPS = 30

# Colors
LIGHT_SQUARE = (240, 217, 181)
DARK_SQUARE = (181, 136, 99)
HIGHLIGHT_COLOR = (255, 255, 0, 80)
PANEL_BG = (45, 45, 45)
TEXT_COLOR = (255, 255, 255)
ACCENT_COLOR = (100, 200, 255)

class SimpleEngine:
    """Fallback engine when main engines aren't available"""
    def __init__(self, name):
        self.name = name
        import random
        self.random = random

    def get_best_move(self, board, time_control=None):
        """Get a random legal move"""
        moves = list(board.legal_moves)
        return self.random.choice(moves) if moves else None

class ChessBattle:
    """Beautiful chess engine battle interface"""

    def __init__(self):
        # Set up display
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("🏆 Project Arceus Chess Engine Battle")
        self.clock = pygame.time.Clock()

        # Game state
        self.board = chess.Board()
        self.last_move = None
        self.game_over = False
        self.thinking = False
        self.auto_play = True

        # Timing
        self.move_delay = 2.0  # seconds between moves
        self.last_move_time = time.time()
        self.move_times = []

        # Initialize fonts
        try:
            self.piece_font = pygame.font.Font(None, 72)
            self.title_font = pygame.font.Font(None, 36)
            self.info_font = pygame.font.Font(None, 24)
            self.small_font = pygame.font.Font(None, 18)
        except:
            # Fallback fonts
            self.piece_font = pygame.font.SysFont('Arial', 72)
            self.title_font = pygame.font.SysFont('Arial', 36)
            self.info_font = pygame.font.SysFont('Arial', 24)
            self.small_font = pygame.font.SysFont('Arial', 18)

        # Initialize professional piece loader
        self.piece_loader = None
        if PROFESSIONAL_PIECES_AVAILABLE:
            try:
                self.piece_loader = get_piece_loader(SQUARE_SIZE - 10)
                print("🎨 Professional chess pieces loaded!")
            except Exception as e:
                print(f"⚠️  Failed to load professional pieces: {e}")
                self.piece_loader = None
        else:
            print("📝 Using Unicode chess symbols")

        # Initialize engines
        self.white_engine = self._create_engine("White")
        self.black_engine = self._create_engine("Black")

        print(f"🤖 White: {self.white_engine.name}")
        print(f"🤖 Black: {self.black_engine.name}")
        print("🎮 Press SPACE to pause, R to restart, ESC to exit")

    def _create_engine(self, color):
        """Create the best available engine"""
        if ENGINES_AVAILABLE:
            try:
                if color == "White":
                    engine = CIBAMaster()
                    engine.name = "Arceus CIBA² (White)"
                    return engine
                else:
                    engine = ChessEngine()
                    engine.name = "Arceus Classical (Black)"
                    return engine
            except Exception as e:
                print(f"⚠️  Failed to create {color} engine: {e}")

        # Fallback
        return SimpleEngine(f"Simple {color}")

    def square_to_coords(self, square):
        """Convert chess square to screen coordinates"""
        file = square % 8
        rank = 7 - (square // 8)
        return file * SQUARE_SIZE, rank * SQUARE_SIZE

    def draw_board(self):
        """Draw the chessboard"""
        for rank in range(8):
            for file in range(8):
                x, y = file * SQUARE_SIZE, rank * SQUARE_SIZE

                # Determine square color
                is_light = (rank + file) % 2 == 0
                color = LIGHT_SQUARE if is_light else DARK_SQUARE

                # Draw square
                pygame.draw.rect(self.screen, color, (x, y, SQUARE_SIZE, SQUARE_SIZE))

                # Highlight last move
                if self.last_move:
                    square = (7 - rank) * 8 + file
                    if square in [self.last_move.from_square, self.last_move.to_square]:
                        highlight = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE))
                        highlight.set_alpha(80)
                        highlight.fill((255, 255, 0))
                        self.screen.blit(highlight, (x, y))

    def draw_pieces(self):
        """Draw chess pieces using professional assets or Unicode fallback"""
        for square in chess.SQUARES:
            piece = self.board.piece_at(square)
            if piece:
                x, y = self.square_to_coords(square)
                center_pos = (x + SQUARE_SIZE//2, y + SQUARE_SIZE//2)

                # Use professional pieces if available
                if self.piece_loader:
                    self.piece_loader.render_piece_on_surface(
                        self.screen, piece.piece_type, piece.color, center_pos, self.piece_font
                    )
                else:
                    # Fallback to Unicode symbols
                    piece_symbols = {
                        (chess.PAWN, True): '♙', (chess.PAWN, False): '♟',
                        (chess.ROOK, True): '♖', (chess.ROOK, False): '♜',
                        (chess.KNIGHT, True): '♘', (chess.KNIGHT, False): '♞',
                        (chess.BISHOP, True): '♗', (chess.BISHOP, False): '♝',
                        (chess.QUEEN, True): '♕', (chess.QUEEN, False): '♛',
                        (chess.KING, True): '♔', (chess.KING, False): '♚'
                    }

                    # Get piece symbol
                    symbol = piece_symbols.get((piece.piece_type, piece.color), '?')

                    # Choose color
                    piece_color = (255, 255, 255) if piece.color else (50, 50, 50)

                    # Render piece with shadow for depth
                    shadow = self.piece_font.render(symbol, True, (128, 128, 128))
                    shadow_rect = shadow.get_rect(center=(x + SQUARE_SIZE//2 + 2, y + SQUARE_SIZE//2 + 2))
                    self.screen.blit(shadow, shadow_rect)

                    piece_text = self.piece_font.render(symbol, True, piece_color)
                    piece_rect = piece_text.get_rect(center=(x + SQUARE_SIZE//2, y + SQUARE_SIZE//2))
                    self.screen.blit(piece_text, piece_rect)

    def draw_info_panel(self):
        """Draw game information panel"""
        # Panel background
        panel_rect = pygame.Rect(BOARD_SIZE, 0, INFO_PANEL_WIDTH, WINDOW_HEIGHT)
        pygame.draw.rect(self.screen, PANEL_BG, panel_rect)
        pygame.draw.line(self.screen, ACCENT_COLOR, (BOARD_SIZE, 0), (BOARD_SIZE, WINDOW_HEIGHT), 3)

        # Title
        y = 30
        title = self.title_font.render("🏆 ENGINE BATTLE", True, ACCENT_COLOR)
        title_rect = title.get_rect(centerx=BOARD_SIZE + INFO_PANEL_WIDTH//2, y=y)
        self.screen.blit(title, title_rect)

        # Game info
        y = 100
        current_player = "White ♔" if self.board.turn else "Black ♚"
        engine_name = self.white_engine.name if self.board.turn else self.black_engine.name

        info_lines = [
            f"Turn: {current_player}",
            f"Move: {self.board.fullmove_number}",
            "",
            "Engines:",
            f"♔ {self.white_engine.name[:25]}",
            f"♚ {self.black_engine.name[:25]}",
            ""
        ]

        # Game status
        if self.thinking:
            info_lines.append("🤔 Thinking...")
        elif self.game_over:
            if self.board.is_checkmate():
                winner = "Black" if self.board.turn else "White"
                info_lines.extend(["🏆 CHECKMATE!", f"{winner} Wins!"])
            elif self.board.is_stalemate():
                info_lines.extend(["🤝 STALEMATE!", "Draw!"])
        elif self.board.is_check():
            info_lines.append("⚔️ CHECK!")

        # Last move
        if self.last_move:
            try:
                san_move = self.board.san(self.last_move) if self.board.move_stack else "..."
                info_lines.extend(["", f"Last: {san_move}"])
            except:
                pass

        # Performance
        if self.move_times:
            avg_time = sum(self.move_times) / len(self.move_times)
            info_lines.extend(["", f"Avg: {avg_time:.2f}s", f"Moves: {len(self.move_times)}"])

        # Draw info text
        for i, line in enumerate(info_lines):
            if "🏆" in line or "Wins" in line:
                color = (255, 215, 0)  # Gold
            elif "🤝" in line or "Draw" in line:
                color = (200, 200, 200)  # Silver
            elif "⚔️" in line or "CHECK" in line:
                color = (255, 100, 100)  # Red
            elif "🤔" in line:
                color = ACCENT_COLOR
            elif line.endswith(":"):
                color = ACCENT_COLOR
            else:
                color = TEXT_COLOR

            text = self.info_font.render(line, True, color)
            self.screen.blit(text, (BOARD_SIZE + 15, y + i * 25))

        # Controls
        y = WINDOW_HEIGHT - 100
        controls = ["SPACE - Pause/Resume", "R - Restart", "ESC - Exit"]
        for i, control in enumerate(controls):
            text = self.small_font.render(control, True, (150, 150, 150))
            self.screen.blit(text, (BOARD_SIZE + 15, y + i * 20))

    def make_engine_move(self):
        """Get and make a move from the current engine"""
        if self.thinking or self.game_over:
            return

        current_engine = self.white_engine if self.board.turn else self.black_engine

        def think():
            self.thinking = True
            start_time = time.time()

            try:
                move = current_engine.get_best_move(self.board, {'movetime': 2000})
                think_time = time.time() - start_time

                if move and move in self.board.legal_moves:
                    # Make the move
                    self.board.push(move)
                    self.last_move = move
                    self.move_times.append(think_time)

                    # Check for game end
                    if self.board.is_game_over():
                        self.game_over = True

                    # Print move to console
                    player = "Black" if self.board.turn else "White"
                    try:
                        san = self.board.san(move) if not self.board.move_stack else move.uci()
                        print(f"{player}: {san} ({think_time:.2f}s)")
                    except:
                        print(f"{player}: {move} ({think_time:.2f}s)")

            except Exception as e:
                print(f"Engine error: {e}")

            finally:
                self.thinking = False

        threading.Thread(target=think, daemon=True).start()

    def reset_game(self):
        """Reset to starting position"""
        self.board = chess.Board()
        self.last_move = None
        self.game_over = False
        self.thinking = False
        self.move_times = []
        self.last_move_time = time.time()
        print("🔄 Game reset!")

    def handle_events(self):
        """Handle user input"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                elif event.key == pygame.K_SPACE:
                    self.auto_play = not self.auto_play
                    print(f"Auto-play: {'ON' if self.auto_play else 'OFF'}")
                elif event.key == pygame.K_r:
                    self.reset_game()
        return True

    def run(self):
        """Main game loop"""
        print("🚀 Chess battle started!")
        running = True

        while running:
            # Handle events
            running = self.handle_events()

            # Auto-play logic
            if (self.auto_play and not self.thinking and not self.game_over and
                time.time() - self.last_move_time > self.move_delay):
                self.make_engine_move()
                self.last_move_time = time.time()

            # Draw everything
            self.screen.fill((30, 30, 30))
            self.draw_board()
            self.draw_pieces()
            self.draw_info_panel()

            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()
        print("👋 Game ended!")

def main():
    """Main function"""
    print("🏆 Project Arceus Chess Engine Battle")
    print("=" * 40)

    # Check pygame
    try:
        import pygame
    except ImportError:
        print("❌ Pygame not found! Install with: pip3 install pygame")
        return 1

    try:
        game = ChessBattle()
        game.run()
        return 0
    except Exception as e:
        print(f"❌ Game failed: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
