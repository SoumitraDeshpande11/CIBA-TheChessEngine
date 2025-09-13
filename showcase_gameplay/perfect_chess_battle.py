#!/usr/bin/env python3
"""
Perfect Chess Battle - Project Arceus Engine Showcase
Chess game with custom drawn pieces that render properly on all systems
"""

import pygame
import chess
import sys
import os
import time
import threading
import math
from pathlib import Path
from typing import Optional, Tuple, Dict

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Import your advanced engines
try:
    from ciba_main import CIBAMaster
    from chess_engine import ChessEngine
    ADVANCED_ENGINES = True
    print("✅ Advanced Project Arceus engines loaded!")
except ImportError as e:
    print(f"⚠️  Advanced engines not available: {e}")
    ADVANCED_ENGINES = False

# Initialize Pygame
pygame.init()

# Game settings
BOARD_SIZE = 720
SQUARE_SIZE = BOARD_SIZE // 8
INFO_PANEL_WIDTH = 350
WINDOW_WIDTH = BOARD_SIZE + INFO_PANEL_WIDTH
WINDOW_HEIGHT = BOARD_SIZE + 80
FPS = 30

# Colors - Professional chess theme
LIGHT_SQUARE = (240, 217, 181)    # Cream
DARK_SQUARE = (181, 136, 99)      # Brown
HIGHLIGHT = (255, 255, 0, 100)    # Yellow highlight
LAST_MOVE = (255, 255, 100, 80)   # Last move
CHECK_COLOR = (255, 100, 100)     # Check warning
PANEL_BG = (40, 40, 40)           # Dark panel
TEXT_COLOR = (255, 255, 255)      # White text
ACCENT_COLOR = (100, 200, 255)    # Blue accent
SUCCESS_COLOR = (100, 255, 100)   # Green

# Piece colors
WHITE_PIECE = (255, 255, 255)
BLACK_PIECE = (50, 50, 50)
PIECE_OUTLINE = (100, 100, 100)

class AdvancedEngineWrapper:
    """Wrapper to standardize engine interfaces"""

    def __init__(self, engine, name: str):
        self.engine = engine
        self.name = name
        self.nodes_searched = 0
        self.search_depth = 0
        self.evaluation = 0.0
        self.thinking_time = 0.0

    def get_best_move(self, board: chess.Board, time_control: dict = None) -> Optional[chess.Move]:
        """Get best move from the engine using its actual interface"""
        start_time = time.time()
        time_limit = 2.0

        if time_control and 'movetime' in time_control:
            time_limit = time_control['movetime'] / 1000.0

        try:
            if hasattr(self.engine, 'get_best_move'):
                move = self.engine.get_best_move(board, time_control or {'movetime': int(time_limit * 1000)})
            elif hasattr(self.engine, 'search'):
                result = self.engine.search(board, depth=12, time_limit=time_limit)
                if isinstance(result, tuple):
                    move, score = result
                    self.evaluation = score / 100.0
                else:
                    move = result
            else:
                legal_moves = list(board.legal_moves)
                move = legal_moves[0] if legal_moves else None

            self.thinking_time = time.time() - start_time

            # Update stats if available
            if hasattr(self.engine, 'nodes_searched'):
                self.nodes_searched = self.engine.nodes_searched
            if hasattr(self.engine, 'search_depth'):
                self.search_depth = self.engine.search_depth
            elif hasattr(self.engine, 'max_depth_reached'):
                self.search_depth = self.engine.max_depth_reached

            return move

        except Exception as e:
            print(f"Engine {self.name} error: {e}")
            legal_moves = list(board.legal_moves)
            return legal_moves[0] if legal_moves else None

class PieceRenderer:
    """Renders chess pieces using custom graphics instead of fonts"""

    def __init__(self):
        self.piece_size = SQUARE_SIZE - 10
        self.piece_cache = {}

    def draw_king(self, surface, color):
        """Draw a king piece"""
        center_x, center_y = self.piece_size // 2, self.piece_size // 2

        # Crown base
        pygame.draw.ellipse(surface, color, (center_x - 25, center_y - 10, 50, 20))
        pygame.draw.ellipse(surface, PIECE_OUTLINE, (center_x - 25, center_y - 10, 50, 20), 2)

        # Crown points
        points = [
            (center_x - 20, center_y - 10),
            (center_x - 10, center_y - 25),
            (center_x, center_y - 15),
            (center_x + 10, center_y - 25),
            (center_x + 20, center_y - 10)
        ]
        pygame.draw.polygon(surface, color, points)
        pygame.draw.polygon(surface, PIECE_OUTLINE, points, 2)

        # Cross on top
        pygame.draw.line(surface, PIECE_OUTLINE, (center_x - 5, center_y - 30), (center_x + 5, center_y - 30), 3)
        pygame.draw.line(surface, PIECE_OUTLINE, (center_x, center_y - 35), (center_x, center_y - 25), 3)

        # Body
        pygame.draw.ellipse(surface, color, (center_x - 20, center_y - 5, 40, 30))
        pygame.draw.ellipse(surface, PIECE_OUTLINE, (center_x - 20, center_y - 5, 40, 30), 2)

    def draw_queen(self, surface, color):
        """Draw a queen piece"""
        center_x, center_y = self.piece_size // 2, self.piece_size // 2

        # Crown with multiple points
        points = []
        for i in range(5):
            angle = i * 2 * math.pi / 5 - math.pi / 2
            x = center_x + 20 * math.cos(angle)
            y = center_y - 15 + 15 * math.sin(angle)
            points.append((x, y))

        pygame.draw.polygon(surface, color, points)
        pygame.draw.polygon(surface, PIECE_OUTLINE, points, 2)

        # Crown base
        pygame.draw.ellipse(surface, color, (center_x - 22, center_y - 8, 44, 16))
        pygame.draw.ellipse(surface, PIECE_OUTLINE, (center_x - 22, center_y - 8, 44, 16), 2)

        # Body
        pygame.draw.ellipse(surface, color, (center_x - 18, center_y - 3, 36, 28))
        pygame.draw.ellipse(surface, PIECE_OUTLINE, (center_x - 18, center_y - 3, 36, 28), 2)

    def draw_rook(self, surface, color):
        """Draw a rook piece"""
        center_x, center_y = self.piece_size // 2, self.piece_size // 2

        # Castle top
        top_rect = pygame.Rect(center_x - 20, center_y - 20, 40, 15)
        pygame.draw.rect(surface, color, top_rect)
        pygame.draw.rect(surface, PIECE_OUTLINE, top_rect, 2)

        # Crenellations
        for i in range(4):
            x = center_x - 15 + i * 10
            pygame.draw.rect(surface, color, (x, center_y - 25, 6, 8))
            pygame.draw.rect(surface, PIECE_OUTLINE, (x, center_y - 25, 6, 8), 1)

        # Body
        body_rect = pygame.Rect(center_x - 18, center_y - 5, 36, 30)
        pygame.draw.rect(surface, color, body_rect)
        pygame.draw.rect(surface, PIECE_OUTLINE, body_rect, 2)

    def draw_bishop(self, surface, color):
        """Draw a bishop piece"""
        center_x, center_y = self.piece_size // 2, self.piece_size // 2

        # Hat/mitre
        points = [
            (center_x, center_y - 25),
            (center_x - 15, center_y - 5),
            (center_x + 15, center_y - 5)
        ]
        pygame.draw.polygon(surface, color, points)
        pygame.draw.polygon(surface, PIECE_OUTLINE, points, 2)

        # Cross on top
        pygame.draw.circle(surface, PIECE_OUTLINE, (center_x, center_y - 20), 3)

        # Body
        pygame.draw.ellipse(surface, color, (center_x - 15, center_y - 5, 30, 30))
        pygame.draw.ellipse(surface, PIECE_OUTLINE, (center_x - 15, center_y - 5, 30, 30), 2)

    def draw_knight(self, surface, color):
        """Draw a knight piece"""
        center_x, center_y = self.piece_size // 2, self.piece_size // 2

        # Horse head outline
        points = [
            (center_x - 10, center_y + 20),
            (center_x - 18, center_y + 5),
            (center_x - 15, center_y - 10),
            (center_x - 5, center_y - 20),
            (center_x + 10, center_y - 15),
            (center_x + 15, center_y - 5),
            (center_x + 12, center_y + 10),
            (center_x + 8, center_y + 20)
        ]
        pygame.draw.polygon(surface, color, points)
        pygame.draw.polygon(surface, PIECE_OUTLINE, points, 2)

        # Eye
        pygame.draw.circle(surface, PIECE_OUTLINE, (center_x - 5, center_y - 5), 2)

        # Mane
        pygame.draw.arc(surface, PIECE_OUTLINE, (center_x - 12, center_y - 15, 15, 20), 0, math.pi, 2)

    def draw_pawn(self, surface, color):
        """Draw a pawn piece"""
        center_x, center_y = self.piece_size // 2, self.piece_size // 2

        # Head
        pygame.draw.circle(surface, color, (center_x, center_y - 10), 12)
        pygame.draw.circle(surface, PIECE_OUTLINE, (center_x, center_y - 10), 12, 2)

        # Body
        pygame.draw.ellipse(surface, color, (center_x - 12, center_y + 2, 24, 23))
        pygame.draw.ellipse(surface, PIECE_OUTLINE, (center_x - 12, center_y + 2, 24, 23), 2)

    def get_piece_surface(self, piece_type: int, is_white: bool) -> pygame.Surface:
        """Get rendered piece surface with custom graphics"""
        key = (piece_type, is_white)

        if key not in self.piece_cache:
            surface = pygame.Surface((self.piece_size, self.piece_size), pygame.SRCALPHA)
            color = WHITE_PIECE if is_white else BLACK_PIECE

            # Draw piece based on type
            if piece_type == chess.KING:
                self.draw_king(surface, color)
            elif piece_type == chess.QUEEN:
                self.draw_queen(surface, color)
            elif piece_type == chess.ROOK:
                self.draw_rook(surface, color)
            elif piece_type == chess.BISHOP:
                self.draw_bishop(surface, color)
            elif piece_type == chess.KNIGHT:
                self.draw_knight(surface, color)
            elif piece_type == chess.PAWN:
                self.draw_pawn(surface, color)

            self.piece_cache[key] = surface

        return self.piece_cache[key]

class PerfectChessBattle:
    """Perfect chess battle with custom drawn pieces"""

    def __init__(self):
        # Display setup
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("🏆 Project Arceus - Perfect Chess Battle")
        self.clock = pygame.time.Clock()

        # Game state
        self.board = chess.Board()
        self.last_move = None
        self.game_over = False
        self.thinking = False
        self.auto_play = True
        self.game_paused = False

        # Timing
        self.move_delay = 2.5
        self.last_move_time = time.time()
        self.game_start_time = time.time()

        # Statistics
        self.move_history = []
        self.move_times = []

        # Initialize graphics
        self.piece_renderer = PieceRenderer()

        # Initialize fonts
        try:
            self.title_font = pygame.font.Font(None, 42)
            self.header_font = pygame.font.Font(None, 28)
            self.info_font = pygame.font.Font(None, 22)
            self.small_font = pygame.font.Font(None, 18)
        except:
            self.title_font = pygame.font.SysFont('Arial', 42)
            self.header_font = pygame.font.SysFont('Arial', 28)
            self.info_font = pygame.font.SysFont('Arial', 22)
            self.small_font = pygame.font.SysFont('Arial', 18)

        # Initialize engines
        self.white_engine = self._create_advanced_engine("White")
        self.black_engine = self._create_advanced_engine("Black")

        print("\n🏆 PERFECT CHESS ENGINE BATTLE")
        print("=" * 50)
        print(f"🤖 White: {self.white_engine.name}")
        print(f"🤖 Black: {self.black_engine.name}")
        print("\n🎮 Controls: SPACE=Pause, R=Restart, ESC=Exit")
        print("🚀 Battle starting...")

    def _create_advanced_engine(self, color: str) -> AdvancedEngineWrapper:
        """Create the most advanced available engine"""

        if ADVANCED_ENGINES:
            try:
                if color == "White":
                    engine = CIBAMaster()
                    return AdvancedEngineWrapper(engine, f"⚡ Arceus CIBA² ({color})")
                else:
                    engine = ChessEngine()
                    return AdvancedEngineWrapper(engine, f"🎯 Arceus Classical ({color})")
            except Exception as e:
                print(f"⚠️  Advanced engine failed for {color}: {e}")

        # Fallback engine
        class SimpleEngine:
            def get_best_move(self, board, time_control=None):
                import random
                moves = list(board.legal_moves)
                return random.choice(moves) if moves else None

        engine = SimpleEngine()
        return AdvancedEngineWrapper(engine, f"🎲 Simple ({color})")

    def square_to_coords(self, square: int) -> Tuple[int, int]:
        """Convert chess square to screen coordinates"""
        file = square % 8
        rank = 7 - (square // 8)
        return file * SQUARE_SIZE, rank * SQUARE_SIZE

    def draw_board(self):
        """Draw the chess board with highlights"""
        for rank in range(8):
            for file in range(8):
                x, y = file * SQUARE_SIZE, rank * SQUARE_SIZE

                # Square color
                is_light = (rank + file) % 2 == 0
                color = LIGHT_SQUARE if is_light else DARK_SQUARE
                pygame.draw.rect(self.screen, color, (x, y, SQUARE_SIZE, SQUARE_SIZE))

                # Coordinates
                if rank == 7:  # Files
                    file_label = chr(ord('a') + file)
                    text = self.small_font.render(file_label, True, (100, 100, 100))
                    self.screen.blit(text, (x + 5, y + SQUARE_SIZE - 15))

                if file == 0:  # Ranks
                    rank_label = str(8 - rank)
                    text = self.small_font.render(rank_label, True, (100, 100, 100))
                    self.screen.blit(text, (x + 5, y + 5))

                # Last move highlight
                if self.last_move:
                    square_index = (7 - rank) * 8 + file
                    if square_index in [self.last_move.from_square, self.last_move.to_square]:
                        highlight = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE))
                        highlight.set_alpha(100)
                        highlight.fill((255, 255, 0))
                        self.screen.blit(highlight, (x, y))

        # Check highlight
        if self.board.is_check():
            king_square = self.board.king(self.board.turn)
            if king_square is not None:
                x, y = self.square_to_coords(king_square)
                check_overlay = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE))
                check_overlay.set_alpha(120)
                check_overlay.fill(CHECK_COLOR)
                self.screen.blit(check_overlay, (x, y))

    def draw_pieces(self):
        """Draw all pieces using custom graphics"""
        for square in chess.SQUARES:
            piece = self.board.piece_at(square)
            if piece:
                x, y = self.square_to_coords(square)
                piece_surface = self.piece_renderer.get_piece_surface(piece.piece_type, piece.color)
                piece_rect = piece_surface.get_rect(center=(x + SQUARE_SIZE//2, y + SQUARE_SIZE//2))
                self.screen.blit(piece_surface, piece_rect)

    def draw_info_panel(self):
        """Draw game information panel"""
        # Panel background
        panel_rect = pygame.Rect(BOARD_SIZE, 0, INFO_PANEL_WIDTH, WINDOW_HEIGHT)
        pygame.draw.rect(self.screen, PANEL_BG, panel_rect)
        pygame.draw.line(self.screen, ACCENT_COLOR, (BOARD_SIZE, 0), (BOARD_SIZE, WINDOW_HEIGHT), 3)

        y = 20
        x_margin = BOARD_SIZE + 15

        # Title
        title = self.title_font.render("🏆 ARCEUS BATTLE", True, ACCENT_COLOR)
        title_rect = title.get_rect(centerx=BOARD_SIZE + INFO_PANEL_WIDTH//2, y=y)
        self.screen.blit(title, title_rect)
        y += 50

        # Current turn
        current_player = "White ♔" if self.board.turn else "Black ♚"
        current_engine = self.white_engine if self.board.turn else self.black_engine

        turn_text = self.header_font.render(f"Turn: {current_player}", True, TEXT_COLOR)
        self.screen.blit(turn_text, (x_margin, y))
        y += 30

        engine_text = self.info_font.render(f"{current_engine.name[:30]}", True, (200, 200, 200))
        self.screen.blit(engine_text, (x_margin, y))
        y += 40

        # Game status
        if self.thinking:
            status = "🤔 Thinking..."
            color = (255, 255, 0)
        elif self.game_paused:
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

        # Game stats
        stats_header = self.header_font.render("📊 Statistics", True, ACCENT_COLOR)
        self.screen.blit(stats_header, (x_margin, y))
        y += 30

        stats = [
            f"Move: {self.board.fullmove_number}",
            f"Total moves: {len(self.move_history)}",
            f"Game time: {time.time() - self.game_start_time:.0f}s"
        ]

        if self.move_times:
            avg_time = sum(self.move_times) / len(self.move_times)
            stats.append(f"Avg time: {avg_time:.2f}s")

        for stat in stats:
            text = self.info_font.render(stat, True, TEXT_COLOR)
            self.screen.blit(text, (x_margin, y))
            y += 22

        y += 20

        # Engine performance
        if current_engine.thinking_time > 0:
            perf_header = self.header_font.render("⚡ Engine Stats", True, ACCENT_COLOR)
            self.screen.blit(perf_header, (x_margin, y))
            y += 30

            if current_engine.nodes_searched > 0:
                nps = int(current_engine.nodes_searched / max(current_engine.thinking_time, 0.001))
                perf_stats = [
                    f"Depth: {current_engine.search_depth}",
                    f"Nodes: {current_engine.nodes_searched:,}",
                    f"Speed: {nps:,} nps",
                    f"Time: {current_engine.thinking_time:.2f}s"
                ]

                for stat in perf_stats:
                    text = self.info_font.render(stat, True, (150, 255, 150))
                    self.screen.blit(text, (x_margin, y))
                    y += 20

        # Last move
        if self.last_move and self.move_history:
            y = WINDOW_HEIGHT - 150
            last_header = self.header_font.render("📝 Last Move", True, ACCENT_COLOR)
            self.screen.blit(last_header, (x_margin, y))
            y += 25

            try:
                temp_board = chess.Board()
                for move in self.move_history[:-1]:
                    temp_board.push(move)
                san_move = temp_board.san(self.last_move)
                move_text = self.header_font.render(san_move, True, SUCCESS_COLOR)
                self.screen.blit(move_text, (x_margin, y))
            except:
                move_text = self.info_font.render(f"{self.last_move.uci()}", True, SUCCESS_COLOR)
                self.screen.blit(move_text, (x_margin, y))

        # Controls
        y = WINDOW_HEIGHT - 80
        controls = ["SPACE-Pause", "R-Restart", "ESC-Exit"]
        for i, control in enumerate(controls):
            text = self.small_font.render(control, True, (150, 150, 150))
            self.screen.blit(text, (x_margin, y + i * 15))

    def make_engine_move(self):
        """Get move from current engine and execute it"""
        if self.thinking or self.game_over or self.game_paused:
            return

        current_engine = self.white_engine if self.board.turn else self.black_engine
        player_name = "White" if self.board.turn else "Black"

        def think():
            self.thinking = True
            try:
                move = current_engine.get_best_move(self.board, {'movetime': 2500})

                if move and move in self.board.legal_moves:
                    try:
                        san_move = self.board.san(move)
                    except:
                        san_move = move.uci()

                    self.board.push(move)
                    self.last_move = move
                    self.move_history.append(move)
                    self.move_times.append(current_engine.thinking_time)

                    print(f"✅ {player_name}: {san_move} "
                          f"({current_engine.thinking_time:.2f}s, "
                          f"{current_engine.nodes_searched:,} nodes)")

                    if self.board.is_checkmate():
                        winner = "Black" if self.board.turn else "White"
                        print(f"🏆 CHECKMATE! {winner} wins!")
                        self.game_over = True
                    elif self.board.is_stalemate():
                        print("🤝 STALEMATE!")
                        self.game_over = True

                else:
                    print(f"❌ {player_name} returned invalid move")

            except Exception as e:
                print(f"❌ Engine error: {e}")
            finally:
                self.thinking = False

        threading.Thread(target=think, daemon=True).start()

    def handle_events(self):
        """Handle user input events"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                elif event.key == pygame.K_SPACE:
                    self.game_paused = not self.game_paused
                    print(f"Game {'PAUSED' if self.game_paused else 'RESUMED'}")
                elif event.key == pygame.K_r:
                    self.reset_game()
        return True

    def reset_game(self):
        """Reset game to starting position"""
        self.board = chess.Board()
        self.last_move = None
        self.game_over = False
        self.thinking = False
        self.game_paused = False
        self.move_history = []
        self.move_times = []
        self.last_move_time = time.time()
        self.game_start_time = time.time()
        print("🔄 Game reset!")

    def run(self):
        """Main game loop"""
        print("🚀 Perfect Chess Battle started!")
        running = True

        while running:
            running = self.handle_events()

            # Auto-play logic
            if (self.auto_play and not self.thinking and not self.game_over
                and not self.game_paused and
                time.time() - self.last_move_time > self.move_delay):

                self.make_engine_move()
                self.last_move_time = time.time()

            # Draw everything
            self.screen.fill((20, 20, 20))
            self.draw_board()
            self.draw_pieces()
            self.draw_info_panel()

            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()
        print("👋 Perfect chess battle ended!")

def main():
    """Main function"""
    print("🏆 Project Arceus - Perfect Chess Battle")
    print("=" * 45)
    print("Custom drawn pieces - guaranteed to render!")

    try:
        import pygame
        import chess
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Install with: pip3 install pygame chess")
        return 1

    try:
        game = PerfectChessBattle()
        game.run()
        return 0
    except Exception as e:
        print(f"❌ Game failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
