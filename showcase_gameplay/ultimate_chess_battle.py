#!/usr/bin/env python3
"""
Ultimate Chess Battle - Project Arceus Engine Showcase
Chess game with simple geometric pieces that render on all systems
"""

import pygame
import chess
import sys
import os
import time
import threading
import math
from pathlib import Path
from typing import Optional, Tuple

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Import your engines
try:
    from ciba_main import CIBAMaster
    from chess_engine import ChessEngine
    ENGINES_AVAILABLE = True
    print("✅ Project Arceus engines loaded!")
except ImportError as e:
    print(f"⚠️  Using fallback engines: {e}")
    ENGINES_AVAILABLE = False

# Initialize Pygame
pygame.init()

# Game settings
BOARD_SIZE = 640
SQUARE_SIZE = BOARD_SIZE // 8
INFO_PANEL_WIDTH = 300
WINDOW_WIDTH = BOARD_SIZE + INFO_PANEL_WIDTH
WINDOW_HEIGHT = BOARD_SIZE + 60
FPS = 30

# Colors
LIGHT_SQUARE = (240, 217, 181)
DARK_SQUARE = (181, 136, 99)
WHITE_PIECE = (255, 255, 255)
BLACK_PIECE = (50, 50, 50)
OUTLINE_COLOR = (100, 100, 100)
PANEL_BG = (40, 40, 40)
TEXT_COLOR = (255, 255, 255)
ACCENT_COLOR = (100, 200, 255)
SUCCESS_COLOR = (100, 255, 100)
WARNING_COLOR = (255, 200, 100)

class EngineWrapper:
    """Wrapper for engine interfaces"""

    def __init__(self, engine, name: str):
        self.engine = engine
        self.name = name
        self.nodes_searched = 0
        self.search_depth = 0
        self.thinking_time = 0.0

    def get_best_move(self, board: chess.Board, time_control: dict = None) -> Optional[chess.Move]:
        """Get best move from engine"""
        start_time = time.time()
        time_limit = 2.0

        if time_control and 'movetime' in time_control:
            time_limit = time_control['movetime'] / 1000.0

        try:
            if hasattr(self.engine, 'get_best_move'):
                move = self.engine.get_best_move(board, time_control or {'movetime': int(time_limit * 1000)})
            elif hasattr(self.engine, 'search'):
                result = self.engine.search(board, depth=10, time_limit=time_limit)
                move = result[0] if isinstance(result, tuple) else result
            else:
                # Fallback
                moves = list(board.legal_moves)
                move = moves[0] if moves else None

            self.thinking_time = time.time() - start_time

            # Update stats
            if hasattr(self.engine, 'nodes_searched'):
                self.nodes_searched = self.engine.nodes_searched
            if hasattr(self.engine, 'search_depth'):
                self.search_depth = self.engine.search_depth
            elif hasattr(self.engine, 'max_depth_reached'):
                self.search_depth = self.engine.max_depth_reached

            return move

        except Exception as e:
            print(f"Engine {self.name} error: {e}")
            # Emergency fallback
            moves = list(board.legal_moves)
            import random
            return random.choice(moves) if moves else None

class SimplePieceRenderer:
    """Renders pieces using simple geometric shapes"""

    def __init__(self):
        self.piece_size = SQUARE_SIZE - 8

    def draw_piece(self, surface, piece_type: int, is_white: bool, center_x: int, center_y: int):
        """Draw piece using simple shapes"""
        color = WHITE_PIECE if is_white else BLACK_PIECE
        outline = OUTLINE_COLOR

        if piece_type == chess.KING:
            # King - Large circle with crown
            pygame.draw.circle(surface, color, (center_x, center_y + 5), 25)
            pygame.draw.circle(surface, outline, (center_x, center_y + 5), 25, 3)
            # Crown
            points = [(center_x-15, center_y-15), (center_x-5, center_y-25),
                     (center_x+5, center_y-25), (center_x+15, center_y-15)]
            pygame.draw.polygon(surface, color, points)
            pygame.draw.polygon(surface, outline, points, 2)

        elif piece_type == chess.QUEEN:
            # Queen - Circle with multiple points
            pygame.draw.circle(surface, color, (center_x, center_y + 3), 22)
            pygame.draw.circle(surface, outline, (center_x, center_y + 3), 22, 3)
            # Crown points
            for i in range(5):
                angle = i * 72 - 90
                x = center_x + 18 * math.cos(math.radians(angle))
                y = center_y - 12 + 12 * math.sin(math.radians(angle))
                pygame.draw.circle(surface, color, (int(x), int(y)), 4)
                pygame.draw.circle(surface, outline, (int(x), int(y)), 4, 2)

        elif piece_type == chess.ROOK:
            # Rook - Rectangle with battlements
            pygame.draw.rect(surface, color, (center_x-18, center_y-10, 36, 35))
            pygame.draw.rect(surface, outline, (center_x-18, center_y-10, 36, 35), 3)
            # Battlements
            for i in range(3):
                x = center_x - 12 + i * 12
                pygame.draw.rect(surface, color, (x, center_y-18, 8, 12))
                pygame.draw.rect(surface, outline, (x, center_y-18, 8, 12), 2)

        elif piece_type == chess.BISHOP:
            # Bishop - Triangle with circle on top
            points = [(center_x, center_y-20), (center_x-15, center_y+15), (center_x+15, center_y+15)]
            pygame.draw.polygon(surface, color, points)
            pygame.draw.polygon(surface, outline, points, 3)
            pygame.draw.circle(surface, color, (center_x, center_y-15), 6)
            pygame.draw.circle(surface, outline, (center_x, center_y-15), 6, 2)

        elif piece_type == chess.KNIGHT:
            # Knight - L-shaped figure
            points = [(center_x-10, center_y+20), (center_x-15, center_y), (center_x-8, center_y-18),
                     (center_x+8, center_y-15), (center_x+15, center_y-5), (center_x+10, center_y+20)]
            pygame.draw.polygon(surface, color, points)
            pygame.draw.polygon(surface, outline, points, 3)
            # Eye
            pygame.draw.circle(surface, outline, (center_x-3, center_y-5), 2)

        elif piece_type == chess.PAWN:
            # Pawn - Small circle on rectangle
            pygame.draw.circle(surface, color, (center_x, center_y-8), 10)
            pygame.draw.circle(surface, outline, (center_x, center_y-8), 10, 2)
            pygame.draw.ellipse(surface, color, (center_x-12, center_y+2, 24, 18))
            pygame.draw.ellipse(surface, outline, (center_x-12, center_y+2, 24, 18), 2)

class UltimateChessBattle:
    """Ultimate chess battle with guaranteed piece rendering"""

    def __init__(self):
        # Display setup
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("🏆 Project Arceus - Ultimate Chess Battle")
        self.clock = pygame.time.Clock()

        # Game state
        self.board = chess.Board()
        self.last_move = None
        self.game_over = False
        self.thinking = False
        self.auto_play = True
        self.paused = False

        # Timing
        self.move_delay = 2.0
        self.last_move_time = time.time()
        self.game_start_time = time.time()

        # Statistics
        self.move_history = []
        self.move_times = []

        # Initialize piece renderer
        self.piece_renderer = SimplePieceRenderer()

        # Initialize fonts
        try:
            self.title_font = pygame.font.Font(None, 36)
            self.info_font = pygame.font.Font(None, 24)
            self.small_font = pygame.font.Font(None, 18)
        except:
            self.title_font = pygame.font.SysFont('Arial', 36)
            self.info_font = pygame.font.SysFont('Arial', 24)
            self.small_font = pygame.font.SysFont('Arial', 18)

        # Create engines
        self.white_engine = self._create_engine("White")
        self.black_engine = self._create_engine("Black")

        print(f"\n🏆 ULTIMATE CHESS BATTLE")
        print(f"White: {self.white_engine.name}")
        print(f"Black: {self.black_engine.name}")
        print(f"Controls: SPACE=Pause, R=Restart, ESC=Exit")

    def _create_engine(self, color: str) -> EngineWrapper:
        """Create best available engine"""
        if ENGINES_AVAILABLE:
            try:
                if color == "White":
                    engine = CIBAMaster()
                    return EngineWrapper(engine, f"Arceus CIBA² ({color})")
                else:
                    engine = ChessEngine()
                    return EngineWrapper(engine, f"Arceus Classical ({color})")
            except Exception as e:
                print(f"Advanced engine failed for {color}: {e}")

        # Simple fallback
        class SimpleEngine:
            def get_best_move(self, board, time_control=None):
                import random
                moves = list(board.legal_moves)
                return random.choice(moves) if moves else None

        return EngineWrapper(SimpleEngine(), f"Simple {color}")

    def square_to_coords(self, square: int) -> Tuple[int, int]:
        """Convert chess square to screen coordinates"""
        file = square % 8
        rank = 7 - (square // 8)
        return file * SQUARE_SIZE, rank * SQUARE_SIZE

    def draw_board(self):
        """Draw chess board"""
        for rank in range(8):
            for file in range(8):
                x, y = file * SQUARE_SIZE, rank * SQUARE_SIZE

                # Square color
                is_light = (rank + file) % 2 == 0
                color = LIGHT_SQUARE if is_light else DARK_SQUARE
                pygame.draw.rect(self.screen, color, (x, y, SQUARE_SIZE, SQUARE_SIZE))

                # Coordinates
                if rank == 7:
                    label = chr(ord('a') + file)
                    text = self.small_font.render(label, True, (100, 100, 100))
                    self.screen.blit(text, (x + 3, y + SQUARE_SIZE - 15))

                if file == 0:
                    label = str(8 - rank)
                    text = self.small_font.render(label, True, (100, 100, 100))
                    self.screen.blit(text, (x + 3, y + 3))

                # Last move highlight
                if self.last_move:
                    square_idx = (7 - rank) * 8 + file
                    if square_idx in [self.last_move.from_square, self.last_move.to_square]:
                        highlight = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE))
                        highlight.set_alpha(120)
                        highlight.fill((255, 255, 0))
                        self.screen.blit(highlight, (x, y))

        # Check highlight
        if self.board.is_check():
            king_square = self.board.king(self.board.turn)
            if king_square is not None:
                x, y = self.square_to_coords(king_square)
                check_surface = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE))
                check_surface.set_alpha(150)
                check_surface.fill((255, 0, 0))
                self.screen.blit(check_surface, (x, y))

    def draw_pieces(self):
        """Draw all pieces using simple geometric shapes"""
        for square in chess.SQUARES:
            piece = self.board.piece_at(square)
            if piece:
                x, y = self.square_to_coords(square)
                center_x = x + SQUARE_SIZE // 2
                center_y = y + SQUARE_SIZE // 2
                self.piece_renderer.draw_piece(self.screen, piece.piece_type, piece.color, center_x, center_y)

    def draw_info_panel(self):
        """Draw game information panel"""
        # Panel background
        panel_rect = pygame.Rect(BOARD_SIZE, 0, INFO_PANEL_WIDTH, WINDOW_HEIGHT)
        pygame.draw.rect(self.screen, PANEL_BG, panel_rect)
        pygame.draw.line(self.screen, ACCENT_COLOR, (BOARD_SIZE, 0), (BOARD_SIZE, WINDOW_HEIGHT), 3)

        x_margin = BOARD_SIZE + 10
        y = 20

        # Title
        title = self.title_font.render("🏆 ENGINE BATTLE", True, ACCENT_COLOR)
        self.screen.blit(title, (x_margin, y))
        y += 50

        # Current player
        current_player = "White" if self.board.turn else "Black"
        current_engine = self.white_engine if self.board.turn else self.black_engine

        player_text = self.info_font.render(f"Turn: {current_player}", True, TEXT_COLOR)
        self.screen.blit(player_text, (x_margin, y))
        y += 25

        engine_text = self.info_font.render(f"{current_engine.name[:25]}", True, (200, 200, 200))
        self.screen.blit(engine_text, (x_margin, y))
        y += 40

        # Status
        if self.thinking:
            status = "🤔 Thinking..."
            color = WARNING_COLOR
        elif self.paused:
            status = "⏸️ Paused"
            color = TEXT_COLOR
        elif self.game_over:
            if self.board.is_checkmate():
                winner = "Black" if self.board.turn else "White"
                status = f"🏆 {winner} Wins!"
                color = SUCCESS_COLOR
            else:
                status = "🏁 Game Over"
                color = TEXT_COLOR
        else:
            status = "⚔️ Battle in Progress"
            color = SUCCESS_COLOR

        status_text = self.info_font.render(status, True, color)
        self.screen.blit(status_text, (x_margin, y))
        y += 50

        # Stats
        stats_title = self.info_font.render("📊 Game Stats", True, ACCENT_COLOR)
        self.screen.blit(stats_title, (x_margin, y))
        y += 30

        stats = [
            f"Move: {self.board.fullmove_number}",
            f"Total: {len(self.move_history)}",
            f"Time: {time.time() - self.game_start_time:.0f}s"
        ]

        if self.move_times:
            avg_time = sum(self.move_times) / len(self.move_times)
            stats.append(f"Avg: {avg_time:.2f}s")

        for stat in stats:
            text = self.info_font.render(stat, True, TEXT_COLOR)
            self.screen.blit(text, (x_margin, y))
            y += 22

        y += 20

        # Engine performance
        if current_engine.thinking_time > 0:
            perf_title = self.info_font.render("⚡ Performance", True, ACCENT_COLOR)
            self.screen.blit(perf_title, (x_margin, y))
            y += 25

            perf_stats = [
                f"Depth: {current_engine.search_depth}",
                f"Nodes: {current_engine.nodes_searched:,}",
                f"Time: {current_engine.thinking_time:.2f}s"
            ]

            if current_engine.nodes_searched > 0:
                nps = int(current_engine.nodes_searched / max(current_engine.thinking_time, 0.001))
                perf_stats.append(f"NPS: {nps:,}")

            for stat in perf_stats:
                text = self.info_font.render(stat, True, SUCCESS_COLOR)
                self.screen.blit(text, (x_margin, y))
                y += 20

        # Last move
        if self.last_move:
            y = WINDOW_HEIGHT - 120
            move_title = self.info_font.render("📝 Last Move", True, ACCENT_COLOR)
            self.screen.blit(move_title, (x_margin, y))
            y += 25

            try:
                temp_board = chess.Board()
                for move in self.move_history[:-1]:
                    temp_board.push(move)
                san_move = temp_board.san(self.last_move)
                move_text = self.info_font.render(san_move, True, SUCCESS_COLOR)
                self.screen.blit(move_text, (x_margin, y))
            except:
                move_text = self.info_font.render(self.last_move.uci(), True, SUCCESS_COLOR)
                self.screen.blit(move_text, (x_margin, y))

        # Controls
        y = WINDOW_HEIGHT - 60
        controls = ["SPACE-Pause", "R-Restart", "ESC-Exit"]
        for i, control in enumerate(controls):
            text = self.small_font.render(control, True, (150, 150, 150))
            self.screen.blit(text, (x_margin, y + i * 15))

    def make_engine_move(self):
        """Get and make engine move"""
        if self.thinking or self.game_over or self.paused:
            return

        current_engine = self.white_engine if self.board.turn else self.black_engine
        player_name = "White" if self.board.turn else "Black"

        def think():
            self.thinking = True
            try:
                move = current_engine.get_best_move(self.board, {'movetime': 2000})

                if move and move in self.board.legal_moves:
                    try:
                        san_move = self.board.san(move)
                    except:
                        san_move = move.uci()

                    self.board.push(move)
                    self.last_move = move
                    self.move_history.append(move)
                    self.move_times.append(current_engine.thinking_time)

                    print(f"✅ {player_name}: {san_move} ({current_engine.thinking_time:.2f}s)")

                    if self.board.is_checkmate():
                        winner = "Black" if self.board.turn else "White"
                        print(f"🏆 CHECKMATE! {winner} wins!")
                        self.game_over = True
                    elif self.board.is_stalemate():
                        print("🤝 STALEMATE!")
                        self.game_over = True

                else:
                    print(f"❌ Invalid move from {player_name}")

            except Exception as e:
                print(f"❌ Engine error: {e}")
            finally:
                self.thinking = False

        threading.Thread(target=think, daemon=True).start()

    def handle_events(self):
        """Handle user input"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                elif event.key == pygame.K_SPACE:
                    self.paused = not self.paused
                    print(f"Game {'PAUSED' if self.paused else 'RESUMED'}")
                elif event.key == pygame.K_r:
                    self.reset_game()
        return True

    def reset_game(self):
        """Reset game"""
        self.board = chess.Board()
        self.last_move = None
        self.game_over = False
        self.thinking = False
        self.paused = False
        self.move_history = []
        self.move_times = []
        self.last_move_time = time.time()
        self.game_start_time = time.time()
        print("🔄 Game reset!")

    def run(self):
        """Main game loop"""
        print("🚀 Ultimate Chess Battle started!")
        running = True

        while running:
            running = self.handle_events()

            # Auto-play
            if (self.auto_play and not self.thinking and not self.game_over
                and not self.paused and time.time() - self.last_move_time > self.move_delay):
                self.make_engine_move()
                self.last_move_time = time.time()

            # Draw everything
            self.screen.fill((25, 25, 25))
            self.draw_board()
            self.draw_pieces()
            self.draw_info_panel()

            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()
        print("👋 Battle ended!")

def main():
    """Main function"""
    print("🏆 Project Arceus - Ultimate Chess Battle")
    print("=" * 45)

    try:
        game = UltimateChessBattle()
        game.run()
        return 0
    except Exception as e:
        print(f"❌ Game failed: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
