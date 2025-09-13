#!/usr/bin/env python3
"""
Beautiful Chess Game - Project Arceus Engine vs Engine
A visually appealing chess interface showing the engine playing against itself
"""

import pygame
import chess
import sys
import os
import time
import threading
from pathlib import Path
from typing import Optional, Dict, Any
import xml.etree.ElementTree as ET

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Try to import the chess engine
ENGINE_AVAILABLE = False
try:
    from ciba_main import CIBAMaster
    from chess_engine import ChessEngine
    ENGINE_AVAILABLE = True
    print("✅ Chess engines loaded successfully")
except ImportError as e:
    print(f"⚠️  Engine modules not available: {e}")

# Initialize Pygame
pygame.init()

# Game constants
BOARD_SIZE = 640
SQUARE_SIZE = BOARD_SIZE // 8
WINDOW_WIDTH = BOARD_SIZE + 300  # Extra space for info panel
WINDOW_HEIGHT = BOARD_SIZE + 100
FPS = 60

# Colors
LIGHT_SQUARE = (240, 217, 181)
DARK_SQUARE = (181, 136, 99)
HIGHLIGHT_COLOR = (255, 255, 0, 128)
LAST_MOVE_COLOR = (255, 255, 0, 80)
CHECK_COLOR = (255, 0, 0, 100)
BACKGROUND = (40, 40, 40)
TEXT_COLOR = (255, 255, 255)
PANEL_COLOR = (60, 60, 60)

# Professional SVG piece file names
PIECE_FILES = {
    chess.PAWN: {'white': 'white_pawn.svg', 'black': 'black_pawn.svg'},
    chess.ROOK: {'white': 'white_rook.svg', 'black': 'black_rook.svg'},
    chess.KNIGHT: {'white': 'white_knight.svg', 'black': 'black_knight.svg'},
    chess.BISHOP: {'white': 'white_bishop.svg', 'black': 'black_bishop.svg'},
    chess.QUEEN: {'white': 'white_queen.svg', 'black': 'black_queen.svg'},
    chess.KING: {'white': 'white_king.svg', 'black': 'black_king.svg'}
}

# Alternative ASCII representation if Unicode fails
ASCII_PIECES = {
    chess.PAWN: {'white': 'P', 'black': 'p'},
    chess.ROOK: {'white': 'R', 'black': 'r'},
    chess.KNIGHT: {'white': 'N', 'black': 'n'},
    chess.BISHOP: {'white': 'B', 'black': 'b'},
    chess.QUEEN: {'white': 'Q', 'black': 'q'},
    chess.KING: {'white': 'K', 'black': 'k'}
}

class SimpleChessEngine:
    """Simple fallback engine"""
    def __init__(self, name="Simple Engine"):
        self.name = name
        import random
        self.random = random

    def get_best_move(self, board, time_control=None):
        """Return a random legal move"""
        legal_moves = list(board.legal_moves)
        if legal_moves:
            return self.random.choice(legal_moves)
        return None

class BeautifulChessGame:
    """Beautiful chess game showing engine vs engine"""

    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("🏆 Project Arceus Chess Engine - Engine vs Engine")

        self.clock = pygame.time.Clock()
        self.board = chess.Board()
        self.last_move = None
        self.thinking = False
        self.game_over = False

        # Font setup
        try:
            self.piece_font = pygame.font.Font(None, 60)
            self.info_font = pygame.font.Font(None, 24)
            self.title_font = pygame.font.Font(None, 32)
            self.small_font = pygame.font.Font(None, 18)
        except:
            self.piece_font = pygame.font.SysFont('Arial', 60)
            self.info_font = pygame.font.SysFont('Arial', 24)
            self.title_font = pygame.font.SysFont('Arial', 32)
            self.small_font = pygame.font.SysFont('Arial', 18)

        # Load SVG pieces
        self.piece_surfaces = {}
        self.load_piece_images()

        # Initialize engines
        self.white_engine = self._create_engine("White Engine")
        self.black_engine = self._create_engine("Black Engine")

        # Game state
        self.move_history = []
        self.move_times = []
        self.auto_play = True
        self.move_delay = 1.5  # Delay between moves for visual effect
        self.last_move_time = time.time()

        print("🎮 Beautiful Chess Game initialized!")
        print("🤖 Engines ready for battle!")
        print("🎨 Professional chess pieces loaded!")

    def _create_engine(self, name):
        """Create the best available engine"""
        if ENGINE_AVAILABLE:
            try:
                engine = CIBAMaster()
                engine.name = f"Arceus {name}"
                return engine
            except:
                try:
                    engine = ChessEngine()
                    engine.name = f"Classical {name}"
                    return engine
                except:
                    pass

        # Fallback to simple engine
        return SimpleChessEngine(f"Simple {name}")

    def load_piece_images(self):
        """Load professional SVG pieces and convert to pygame surfaces"""
        pieces_dir = Path(__file__).parent.parent / "assets" / "pieces"

        for piece_type in [chess.PAWN, chess.ROOK, chess.KNIGHT, chess.BISHOP, chess.QUEEN, chess.KING]:
            for color in ['white', 'black']:
                filename = PIECE_FILES[piece_type][color]
                filepath = pieces_dir / filename

                try:
                    if filepath.exists():
                        # Load SVG and convert to surface
                        surface = self.svg_to_surface(str(filepath), SQUARE_SIZE - 10)
                        self.piece_surfaces[(piece_type, color == 'white')] = surface
                    else:
                        print(f"⚠️  Piece file not found: {filepath}")
                        # Create fallback colored circle
                        surface = pygame.Surface((SQUARE_SIZE - 10, SQUARE_SIZE - 10), pygame.SRCALPHA)
                        color_rgb = (255, 255, 255, 200) if color == 'white' else (50, 50, 50, 200)
                        pygame.draw.circle(surface, color_rgb,
                                        (surface.get_width()//2, surface.get_height()//2),
                                        surface.get_width()//3)
                        self.piece_surfaces[(piece_type, color == 'white')] = surface

                except Exception as e:
                    print(f"⚠️  Error loading {filename}: {e}")
                    # Create fallback
                    surface = pygame.Surface((SQUARE_SIZE - 10, SQUARE_SIZE - 10), pygame.SRCALPHA)
                    color_rgb = (255, 255, 255, 200) if color == 'white' else (50, 50, 50, 200)
                    pygame.draw.circle(surface, color_rgb,
                                    (surface.get_width()//2, surface.get_height()//2),
                                    surface.get_width()//3)
                    self.piece_surfaces[(piece_type, color == 'white')] = surface

    def svg_to_surface(self, svg_path: str, size: int) -> pygame.Surface:
        """Convert SVG to pygame surface (simplified approach)"""
        try:
            # Try to use pygame_svg if available
            try:
                import pygame_svg
                surface = pygame_svg.load(svg_path)
                return pygame.transform.scale(surface, (size, size))
            except ImportError:
                pass

            # Fallback: try to render with cairo/rsvg if available
            try:
                import cairo
                import rsvg

                svg = rsvg.Handle(file=svg_path)
                width, height = svg.get_dimension_data()[:2]

                surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
                ctx = cairo.Context(surface)

                scale_x = size / width
                scale_y = size / height
                scale = min(scale_x, scale_y)

                ctx.scale(scale, scale)
                svg.render_cairo(ctx)

                # Convert to pygame surface
                buf = surface.get_data()
                img = pygame.image.frombuffer(buf, (size, size), 'ARGB')
                return img

            except ImportError:
                pass

            # Final fallback: create a simple geometric shape based on piece type
            surface = pygame.Surface((size, size), pygame.SRCALPHA)
            center = (size // 2, size // 2)

            # Different shapes for different pieces (very basic)
            if 'king' in svg_path.lower():
                pygame.draw.polygon(surface, (100, 100, 200),
                                  [(center[0], center[1]-size//3),
                                   (center[0]-size//4, center[1]+size//3),
                                   (center[0]+size//4, center[1]+size//3)])
            elif 'queen' in svg_path.lower():
                pygame.draw.circle(surface, (200, 100, 200), center, size//3)
                for i in range(5):
                    angle = i * 72
                    import math
                    x = center[0] + int(size//4 * math.cos(math.radians(angle)))
                    y = center[1] + int(size//4 * math.sin(math.radians(angle)))
                    pygame.draw.circle(surface, (200, 100, 200), (x, y), size//12)
            else:
                # Default circle for other pieces
                color = (240, 240, 240) if 'white' in svg_path else (40, 40, 40)
                pygame.draw.circle(surface, color, center, size//3)
                pygame.draw.circle(surface, (100, 100, 100), center, size//3, 2)

            return surface

        except Exception as e:
            print(f"Error converting SVG {svg_path}: {e}")
            # Ultimate fallback
            surface = pygame.Surface((size, size), pygame.SRCALPHA)
            color = (200, 200, 200) if 'white' in svg_path else (80, 80, 80)
            pygame.draw.circle(surface, color, (size//2, size//2), size//3)
            return surface

    def square_to_coords(self, square):
        """Convert chess square to screen coordinates"""
        file = square % 8
        rank = 7 - (square // 8)  # Flip rank for display
        x = file * SQUARE_SIZE
        y = rank * SQUARE_SIZE
        return x, y

    def draw_board(self):
        """Draw the chess board with coordinates"""
        for rank in range(8):
            for file in range(8):
                x = file * SQUARE_SIZE
                y = rank * SQUARE_SIZE

                # Determine square color
                is_light = (rank + file) % 2 == 0
                color = LIGHT_SQUARE if is_light else DARK_SQUARE

                # Draw square
                pygame.draw.rect(self.screen, color, (x, y, SQUARE_SIZE, SQUARE_SIZE))

                # Highlight last move
                if self.last_move:
                    square = (7 - rank) * 8 + file
                    if square == self.last_move.from_square or square == self.last_move.to_square:
                        overlay = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE))
                        overlay.set_alpha(80)
                        overlay.fill((255, 255, 0))
                        self.screen.blit(overlay, (x, y))

        # Draw coordinate labels
        for i in range(8):
            # Files (a-h)
            file_label = chr(ord('a') + i)
            text = self.small_font.render(file_label, True, (100, 100, 100))
            self.screen.blit(text, (i * SQUARE_SIZE + 5, BOARD_SIZE - 20))

            # Ranks (1-8)
            rank_label = str(8 - i)
            text = self.small_font.render(rank_label, True, (100, 100, 100))
            self.screen.blit(text, (5, i * SQUARE_SIZE + 5))

    def draw_pieces(self):
        """Draw professional chess pieces on the board"""
        for square in chess.SQUARES:
            piece = self.board.piece_at(square)
            if piece:
                x, y = self.square_to_coords(square)

                # Get the piece surface
                piece_key = (piece.piece_type, piece.color)
                if piece_key in self.piece_surfaces:
                    surface = self.piece_surfaces[piece_key]
                    # Center the piece on the square
                    piece_rect = surface.get_rect()
                    piece_rect.center = (x + SQUARE_SIZE//2, y + SQUARE_SIZE//2)
                    self.screen.blit(surface, piece_rect)
                else:
                    # Fallback to colored circles if piece surface not available
                    color = (255, 255, 255) if piece.color else (100, 100, 100)
                    pygame.draw.circle(self.screen, color,
                                     (x + SQUARE_SIZE//2, y + SQUARE_SIZE//2),
                                     SQUARE_SIZE//3)

    def draw_info_panel(self):
        """Draw game information panel"""
        panel_x = BOARD_SIZE + 10
        panel_y = 10
        panel_width = 280
        panel_height = BOARD_SIZE - 20

        # Draw panel background
        pygame.draw.rect(self.screen, PANEL_COLOR,
                        (panel_x, panel_y, panel_width, panel_height))
        pygame.draw.rect(self.screen, (100, 100, 100),
                        (panel_x, panel_y, panel_width, panel_height), 2)

        y_offset = panel_y + 20

        # Title
        title = self.title_font.render("🏆 Engine Battle", True, TEXT_COLOR)
        self.screen.blit(title, (panel_x + 10, y_offset))
        y_offset += 50

        # Current player
        current_player = "White" if self.board.turn else "Black"
        engine_name = self.white_engine.name if self.board.turn else self.black_engine.name

        player_text = f"Turn: {current_player}"
        engine_text = f"Engine: {engine_name[:20]}"

        text1 = self.info_font.render(player_text, True, TEXT_COLOR)
        text2 = self.info_font.render(engine_text, True, (200, 200, 200))
        self.screen.blit(text1, (panel_x + 10, y_offset))
        self.screen.blit(text2, (panel_x + 10, y_offset + 25))
        y_offset += 70

        # Game status
        if self.thinking:
            status = "🤔 Thinking..."
            color = (255, 255, 0)
        elif self.game_over:
            status = "🏁 Game Over!"
            color = (255, 100, 100)
        else:
            status = "🎮 Playing..."
            color = (100, 255, 100)

        status_text = self.info_font.render(status, True, color)
        self.screen.blit(status_text, (panel_x + 10, y_offset))
        y_offset += 40

        # Move counter
        move_text = f"Move: {self.board.fullmove_number}"
        halfmove_text = f"Half-moves: {self.board.halfmove_clock}"

        text1 = self.info_font.render(move_text, True, TEXT_COLOR)
        text2 = self.info_font.render(halfmove_text, True, (200, 200, 200))
        self.screen.blit(text1, (panel_x + 10, y_offset))
        self.screen.blit(text2, (panel_x + 10, y_offset + 25))
        y_offset += 60

        # Game result
        if self.board.is_checkmate():
            winner = "Black" if self.board.turn else "White"
            result = f"Checkmate! {winner} wins!"
            color = (255, 100, 100)
        elif self.board.is_stalemate():
            result = "Stalemate! Draw!"
            color = (255, 255, 100)
        elif self.board.is_check():
            result = f"{current_player} in check!"
            color = (255, 200, 100)
        else:
            result = "Game in progress"
            color = (200, 200, 200)

        result_text = self.info_font.render(result, True, color)
        self.screen.blit(result_text, (panel_x + 10, y_offset))
        y_offset += 40

        # Last move
        if self.last_move and self.move_history:
            try:
                # Create a copy of the board before the last move to get SAN notation
                temp_board = chess.Board()
                for move in self.move_history[:-1]:  # All moves except the last one
                    temp_board.push(move)
                last_move_san = temp_board.san(self.last_move)
            except:
                last_move_san = str(self.last_move)

            move_text = f"Last: {last_move_san}"
            text = self.info_font.render(move_text, True, (200, 255, 200))
            self.screen.blit(text, (panel_x + 10, y_offset))

        y_offset += 40

        # Performance stats
        if self.move_times:
            avg_time = sum(self.move_times) / len(self.move_times)
            time_text = f"Avg time: {avg_time:.2f}s"
            text = self.small_font.render(time_text, True, (150, 150, 150))
            self.screen.blit(text, (panel_x + 10, y_offset))

        # Controls
        y_offset = panel_y + panel_height - 100
        controls = [
            "SPACE - Pause/Resume",
            "R - Restart Game",
            "ESC - Exit"
        ]

        for i, control in enumerate(controls):
            text = self.small_font.render(control, True, (150, 150, 150))
            self.screen.blit(text, (panel_x + 10, y_offset + i * 20))

    def get_engine_move(self):
        """Get move from current engine"""
        if self.game_over or self.thinking:
            return None

        current_engine = self.white_engine if self.board.turn else self.black_engine

        def think():
            self.thinking = True
            start_time = time.time()

            try:
                if hasattr(current_engine, 'get_best_move'):
                    move = current_engine.get_best_move(self.board, {'movetime': 2000})
                else:
                    # Simple fallback
                    legal_moves = list(self.board.legal_moves)
                    move = legal_moves[0] if legal_moves else None

                if move and move in self.board.legal_moves:
                    # Record timing
                    move_time = time.time() - start_time
                    self.move_times.append(move_time)

                    # Make the move
                    self.last_move = move
                    self.move_history.append(move)
                    self.board.push(move)

                    # Check for game over
                    if self.board.is_game_over():
                        self.game_over = True

            except Exception as e:
                print(f"Engine error: {e}")

            finally:
                self.thinking = False

        # Start thinking in background thread
        threading.Thread(target=think, daemon=True).start()

    def reset_game(self):
        """Reset the game to starting position"""
        self.board = chess.Board()
        self.last_move = None
        self.thinking = False
        self.game_over = False
        self.move_history = []
        self.move_times = []
        self.last_move_time = time.time()
        print("🔄 Game reset!")

    def handle_events(self):
        """Handle pygame events"""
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
        print("🚀 Starting beautiful chess game!")
        print("Controls: SPACE=Pause, R=Reset, ESC=Exit")

        running = True

        while running:
            # Handle events
            running = self.handle_events()

            # Auto-play logic
            if (self.auto_play and
                not self.thinking and
                not self.game_over and
                time.time() - self.last_move_time > self.move_delay):

                self.get_engine_move()
                self.last_move_time = time.time()

            # Draw everything
            self.screen.fill(BACKGROUND)
            self.draw_board()
            self.draw_pieces()
            self.draw_info_panel()

            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()
        print("👋 Game ended!")

def main():
    """Main function"""
    print("🏆 Project Arceus - Beautiful Chess Engine Battle")
    print("=" * 50)

    try:
        game = BeautifulChessGame()
        game.run()
    except Exception as e:
        print(f"❌ Game failed to start: {e}")
        print("Make sure pygame is installed: pip3 install pygame")
        return 1

    return 0

if __name__ == "__main__":
    sys.exit(main())
