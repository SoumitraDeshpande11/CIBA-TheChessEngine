#!/usr/bin/env python3
"""
Advanced Chess Battle - Project Arceus Engine Showcase
Beautiful chess game with actual piece graphics showing your advanced engine playing
"""

import pygame
import chess
import chess.svg
import sys
import os
import time
import threading
from pathlib import Path
from typing import Optional, Tuple
import io

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Import your advanced engines
try:
    from ciba_main import CIBAMaster
    from chess_engine import ChessEngine
    from ai_engine_integration import ArceusAIEngine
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
WINDOW_HEIGHT = BOARD_SIZE + 100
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
WARNING_COLOR = (255, 200, 100)   # Orange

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
        time_limit = 2.0  # Default 2 seconds

        if time_control and 'movetime' in time_control:
            time_limit = time_control['movetime'] / 1000.0

        try:
            # Try different engine interfaces based on type
            if hasattr(self.engine, 'get_best_move'):
                # CIBA engine or AI engine interface
                move = self.engine.get_best_move(board, time_control or {'movetime': int(time_limit * 1000)})

            elif hasattr(self.engine, 'search'):
                # ChessEngine interface
                result = self.engine.search(board, depth=12, time_limit=time_limit)
                if isinstance(result, tuple):
                    move, score = result
                    self.evaluation = score / 100.0  # Convert centipawns
                else:
                    move = result

            elif hasattr(self.engine, 'find_best_move'):
                # Alternative interface
                move = self.engine.find_best_move(board, time_limit)

            else:
                # Fallback - get first legal move
                legal_moves = list(board.legal_moves)
                move = legal_moves[0] if legal_moves else None

            self.thinking_time = time.time() - start_time

            # Update stats if available
            if hasattr(self.engine, 'nodes_searched'):
                self.nodes_searched = self.engine.nodes_searched
            if hasattr(self.engine, 'search_depth'):
                self.search_depth = self.engine.search_depth
            if hasattr(self.engine, 'max_depth_reached'):
                self.search_depth = self.engine.max_depth_reached

            return move

        except Exception as e:
            print(f"Engine {self.name} error: {e}")
            # Emergency fallback
            legal_moves = list(board.legal_moves)
            return legal_moves[0] if legal_moves else None

class PieceRenderer:
    """Renders chess pieces with beautiful graphics"""

    def __init__(self):
        self.piece_cache = {}
        self.piece_size = SQUARE_SIZE - 10  # Leave some margin

        # Unicode symbols for fallback
        self.piece_symbols = {
            (chess.PAWN, True): '♙', (chess.PAWN, False): '♟',
            (chess.ROOK, True): '♖', (chess.ROOK, False): '♜',
            (chess.KNIGHT, True): '♘', (chess.KNIGHT, False): '♞',
            (chess.BISHOP, True): '♗', (chess.BISHOP, False): '♝',
            (chess.QUEEN, True): '♕', (chess.QUEEN, False): '♛',
            (chess.KING, True): '♔', (chess.KING, False): '♚'
        }

        # Initialize font for pieces
        try:
            self.piece_font = pygame.font.Font(None, int(SQUARE_SIZE * 0.8))
        except:
            self.piece_font = pygame.font.SysFont('Arial', int(SQUARE_SIZE * 0.8))

    def get_piece_surface(self, piece_type: int, is_white: bool) -> pygame.Surface:
        """Get rendered piece surface"""
        key = (piece_type, is_white)

        if key not in self.piece_cache:
            # Create piece surface
            surface = pygame.Surface((self.piece_size, self.piece_size), pygame.SRCALPHA)

            # Get symbol
            symbol = self.piece_symbols.get(key, '?')

            # Color
            color = (255, 255, 255) if is_white else (50, 50, 50)
            outline_color = (100, 100, 100) if is_white else (200, 200, 200)

            # Render with outline for better visibility
            for dx in [-1, 0, 1]:
                for dy in [-1, 0, 1]:
                    if dx != 0 or dy != 0:
                        outline = self.piece_font.render(symbol, True, outline_color)
                        outline_rect = outline.get_rect(center=(self.piece_size//2 + dx, self.piece_size//2 + dy))
                        surface.blit(outline, outline_rect)

            # Main piece
            piece_text = self.piece_font.render(symbol, True, color)
            piece_rect = piece_text.get_rect(center=(self.piece_size//2, self.piece_size//2))
            surface.blit(piece_text, piece_rect)

            self.piece_cache[key] = surface

        return self.piece_cache[key]

class AdvancedChessBattle:
    """Advanced chess battle showcasing your best engines"""

    def __init__(self):
        # Display setup
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("🏆 Project Arceus - Advanced Engine Battle")
        self.clock = pygame.time.Clock()

        # Game state
        self.board = chess.Board()
        self.last_move = None
        self.game_over = False
        self.thinking = False
        self.auto_play = True
        self.game_paused = False

        # Timing
        self.move_delay = 3.0  # Slower for better viewing
        self.last_move_time = time.time()
        self.game_start_time = time.time()

        # Statistics
        self.move_history = []
        self.move_times = []
        self.engine_stats = {'white': {}, 'black': {}}

        # Initialize graphics
        self.piece_renderer = PieceRenderer()

        # Initialize fonts
        try:
            self.title_font = pygame.font.Font(None, 42)
            self.header_font = pygame.font.Font(None, 32)
            self.info_font = pygame.font.Font(None, 24)
            self.small_font = pygame.font.Font(None, 18)
            self.large_font = pygame.font.Font(None, 36)
        except:
            self.title_font = pygame.font.SysFont('Arial', 42)
            self.header_font = pygame.font.SysFont('Arial', 32)
            self.info_font = pygame.font.SysFont('Arial', 24)
            self.small_font = pygame.font.SysFont('Arial', 18)
            self.large_font = pygame.font.SysFont('Arial', 36)

        # Initialize engines with your most advanced models
        self.white_engine = self._create_advanced_engine("White")
        self.black_engine = self._create_advanced_engine("Black")

        print("\n🏆 ADVANCED CHESS ENGINE BATTLE")
        print("=" * 50)
        print(f"🤖 White: {self.white_engine.name}")
        print(f"🤖 Black: {self.black_engine.name}")
        print("\n🎮 Controls:")
        print("  SPACE - Pause/Resume")
        print("  R - Restart game")
        print("  F - Faster/Slower")
        print("  ESC - Exit")
        print("\n🚀 Battle starting...")

    def _create_advanced_engine(self, color: str) -> AdvancedEngineWrapper:
        """Create the most advanced available engine"""

        if ADVANCED_ENGINES:
            try:
                # Try the most advanced AI integration first
                if color == "White":
                    engine = ArceusAIEngine()
                    return AdvancedEngineWrapper(engine, "🔬 Arceus AI Neural (White)")
                else:
                    engine = CIBAMaster()
                    return AdvancedEngineWrapper(engine, "⚡ Arceus CIBA² Tactical (Black)")

            except Exception as e:
                print(f"⚠️  Advanced AI failed for {color}: {e}")

            try:
                # Fallback to CIBA
                engine = CIBAMaster()
                return AdvancedEngineWrapper(engine, f"⚡ Arceus CIBA² ({color})")

            except Exception as e:
                print(f"⚠️  CIBA failed for {color}: {e}")

            try:
                # Fallback to classical engine
                engine = ChessEngine()
                return AdvancedEngineWrapper(engine, f"🎯 Arceus Classical ({color})")

            except Exception as e:
                print(f"⚠️  Classical engine failed for {color}: {e}")

        # Ultimate fallback
        class SimpleEngine:
            def get_best_move(self, board, time_control=None):
                import random
                moves = list(board.legal_moves)
                return random.choice(moves) if moves else None

        engine = SimpleEngine()
        return AdvancedEngineWrapper(engine, f"🎲 Simple Fallback ({color})")

    def square_to_coords(self, square: int) -> Tuple[int, int]:
        """Convert chess square to screen coordinates"""
        file = square % 8
        rank = 7 - (square // 8)  # Flip for display
        return file * SQUARE_SIZE, rank * SQUARE_SIZE

    def draw_board(self):
        """Draw the chess board with highlights"""
        for rank in range(8):
            for file in range(8):
                x, y = file * SQUARE_SIZE, rank * SQUARE_SIZE

                # Determine square color
                is_light = (rank + file) % 2 == 0
                color = LIGHT_SQUARE if is_light else DARK_SQUARE

                # Draw square
                pygame.draw.rect(self.screen, color, (x, y, SQUARE_SIZE, SQUARE_SIZE))

                # Add coordinate labels
                if rank == 7:  # Bottom rank
                    file_label = chr(ord('a') + file)
                    text = self.small_font.render(file_label, True, (100, 100, 100))
                    self.screen.blit(text, (x + 5, y + SQUARE_SIZE - 15))

                if file == 0:  # Left file
                    rank_label = str(8 - rank)
                    text = self.small_font.render(rank_label, True, (100, 100, 100))
                    self.screen.blit(text, (x + 5, y + 5))

                # Highlight last move
                if self.last_move:
                    square_index = (7 - rank) * 8 + file
                    if square_index in [self.last_move.from_square, self.last_move.to_square]:
                        highlight = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE))
                        highlight.set_alpha(100)
                        highlight.fill((255, 255, 0))
                        self.screen.blit(highlight, (x, y))

                        # Add arrow for move direction
                        if square_index == self.last_move.to_square:
                            from_x, from_y = self.square_to_coords(self.last_move.from_square)
                            center_from = (from_x + SQUARE_SIZE//2, from_y + SQUARE_SIZE//2)
                            center_to = (x + SQUARE_SIZE//2, y + SQUARE_SIZE//2)

                            pygame.draw.line(self.screen, (255, 150, 0), center_from, center_to, 5)
                            pygame.draw.circle(self.screen, (255, 150, 0), center_to, 8)

        # Highlight check
        if self.board.is_check():
            king_square = self.board.king(self.board.turn)
            if king_square is not None:
                x, y = self.square_to_coords(king_square)
                check_overlay = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE))
                check_overlay.set_alpha(120)
                check_overlay.fill(CHECK_COLOR)
                self.screen.blit(check_overlay, (x, y))

    def draw_pieces(self):
        """Draw all pieces on the board"""
        for square in chess.SQUARES:
            piece = self.board.piece_at(square)
            if piece:
                x, y = self.square_to_coords(square)
                piece_surface = self.piece_renderer.get_piece_surface(piece.piece_type, piece.color)

                # Center the piece in the square
                piece_rect = piece_surface.get_rect(center=(x + SQUARE_SIZE//2, y + SQUARE_SIZE//2))
                self.screen.blit(piece_surface, piece_rect)

    def draw_info_panel(self):
        """Draw comprehensive game information panel"""
        # Panel background
        panel_rect = pygame.Rect(BOARD_SIZE, 0, INFO_PANEL_WIDTH, WINDOW_HEIGHT)
        pygame.draw.rect(self.screen, PANEL_BG, panel_rect)
        pygame.draw.line(self.screen, ACCENT_COLOR, (BOARD_SIZE, 0), (BOARD_SIZE, WINDOW_HEIGHT), 4)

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
        y += 35

        engine_text = self.info_font.render(f"Engine: {current_engine.name[:30]}", True, (200, 200, 200))
        self.screen.blit(engine_text, (x_margin, y))
        y += 40

        # Game status
        if self.thinking:
            status = "🤔 Thinking..."
            color = WARNING_COLOR
        elif self.game_paused:
            status = "⏸️ Paused"
            color = TEXT_COLOR
        elif self.game_over:
            if self.board.is_checkmate():
                winner = "Black" if self.board.turn else "White"
                status = f"🏆 {winner} Wins!"
                color = SUCCESS_COLOR
            elif self.board.is_stalemate():
                status = "🤝 Stalemate!"
                color = (255, 255, 100)
            else:
                status = "🏁 Game Over"
                color = TEXT_COLOR
        else:
            status = "🎮 Playing..."
            color = SUCCESS_COLOR

        status_text = self.info_font.render(status, True, color)
        self.screen.blit(status_text, (x_margin, y))
        y += 50

        # Game statistics
        stats_header = self.header_font.render("📊 Game Stats", True, ACCENT_COLOR)
        self.screen.blit(stats_header, (x_margin, y))
        y += 35

        stats_info = [
            f"Move: {self.board.fullmove_number}",
            f"Halfmoves: {self.board.halfmove_clock}",
            f"Total moves: {len(self.move_history)}",
        ]

        if self.move_times:
            avg_time = sum(self.move_times) / len(self.move_times)
            stats_info.extend([
                f"Avg time: {avg_time:.2f}s",
                f"Game time: {time.time() - self.game_start_time:.0f}s"
            ])

        for stat in stats_info:
            text = self.info_font.render(stat, True, TEXT_COLOR)
            self.screen.blit(text, (x_margin, y))
            y += 25

        y += 20

        # Engine performance
        perf_header = self.header_font.render("⚡ Engine Performance", True, ACCENT_COLOR)
        self.screen.blit(perf_header, (x_margin, y))
        y += 35

        # Current engine stats
        if hasattr(current_engine, 'nodes_searched') and current_engine.nodes_searched > 0:
            nps = int(current_engine.nodes_searched / max(current_engine.thinking_time, 0.001))
            perf_info = [
                f"Depth: {current_engine.search_depth}",
                f"Nodes: {current_engine.nodes_searched:,}",
                f"NPS: {nps:,}",
                f"Eval: {current_engine.evaluation:+.2f}",
                f"Time: {current_engine.thinking_time:.3f}s"
            ]

            for info in perf_info:
                text = self.info_font.render(info, True, (200, 255, 200))
                self.screen.blit(text, (x_margin, y))
                y += 22

        # Last move
        if self.last_move and self.move_history:
            y += 20
            last_header = self.header_font.render("📝 Last Move", True, ACCENT_COLOR)
            self.screen.blit(last_header, (x_margin, y))
            y += 30

            try:
                # Get move in algebraic notation
                temp_board = chess.Board()
                for move in self.move_history[:-1]:
                    temp_board.push(move)
                san_move = temp_board.san(self.last_move)

                move_text = self.large_font.render(san_move, True, SUCCESS_COLOR)
                self.screen.blit(move_text, (x_margin, y))

                if len(self.move_times) > 0:
                    time_text = self.info_font.render(f"({self.move_times[-1]:.2f}s)", True, (200, 200, 200))
                    self.screen.blit(time_text, (x_margin, y + 35))

            except:
                move_text = self.info_font.render(f"{self.last_move.uci()}", True, SUCCESS_COLOR)
                self.screen.blit(move_text, (x_margin, y))

        # Controls
        y = WINDOW_HEIGHT - 120
        controls_header = self.info_font.render("🎮 Controls", True, ACCENT_COLOR)
        self.screen.blit(controls_header, (x_margin, y))
        y += 25

        controls = [
            "SPACE - Pause/Resume",
            "R - Restart game",
            "F - Toggle speed",
            "ESC - Exit"
        ]

        for control in controls:
            text = self.small_font.render(control, True, (150, 150, 150))
            self.screen.blit(text, (x_margin, y))
            y += 18

    def make_engine_move(self):
        """Get move from current engine and execute it"""
        if self.thinking or self.game_over or self.game_paused:
            return

        current_engine = self.white_engine if self.board.turn else self.black_engine
        player_name = "White" if self.board.turn else "Black"

        def think():
            self.thinking = True

            try:
                print(f"\n{player_name} ({current_engine.name}) thinking...")

                # Get move from engine
                move = current_engine.get_best_move(self.board, {'movetime': 3000})

                if move and move in self.board.legal_moves:
                    # Convert to SAN before making the move
                    try:
                        san_move = self.board.san(move)
                    except:
                        san_move = move.uci()

                    # Make the move
                    self.board.push(move)
                    self.last_move = move
                    self.move_history.append(move)
                    self.move_times.append(current_engine.thinking_time)

                    # Print move info
                    print(f"✅ {player_name}: {san_move} "
                          f"(depth: {current_engine.search_depth}, "
                          f"time: {current_engine.thinking_time:.2f}s, "
                          f"nodes: {current_engine.nodes_searched:,})")

                    # Check game status
                    if self.board.is_checkmate():
                        winner = "Black" if self.board.turn else "White"
                        print(f"🏆 CHECKMATE! {winner} wins!")
                        self.game_over = True
                    elif self.board.is_stalemate():
                        print("🤝 STALEMATE! Draw!")
                        self.game_over = True
                    elif self.board.is_check():
                        checked_player = "White" if self.board.turn else "Black"
                        print(f"⚔️ {checked_player} is in check!")

                else:
                    print(f"❌ {player_name} returned invalid move: {move}")

            except Exception as e:
                print(f"❌ Engine error for {player_name}: {e}")

            finally:
                self.thinking = False

        # Start thinking in background thread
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

                elif event.key == pygame.K_f:
                    self.move_delay = 1.0 if self.move_delay > 1.5 else 3.0
                    print(f"Move delay: {self.move_delay:.1f}s")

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

        print("\n🔄 Game reset! New battle starting...")

    def run(self):
        """Main game loop"""
        print("\n🚀 Advanced Chess Battle started!")
        print("Watch the engines battle with their full power!")

        running = True

        while running:
            # Handle events
            running = self.handle_events()

            # Auto-play logic
            if (self.auto_play and not self.thinking and not self.game_over
                and not self.game_paused and
                time.time() - self.last_move_time > self.move_delay):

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
        print("\n👋 Advanced chess battle ended!")

        # Print final game summary
        if self.move_history:
            print(f"\n📊 Final Statistics:")
            print(f"   Total moves: {len(self.move_history)}")
            print(f"   Game duration: {time.time() - self.game_start_time:.1f}s")
            if self.move_times:
                print(f"   Average move time: {sum(self.move_times) / len(self.move_times):.2f}s")

def main():
    """Main function"""
    print("🏆 Project Arceus - Advanced Chess Engine Battle")
    print("=" * 55)
    print("Showcasing your most advanced chess engines in battle!")

    try:
        # Check pygame
        import pygame
    except ImportError:
        print("❌ Pygame required! Install with: pip3 install pygame")
        return 1

    try:
        # Check python-chess
        import chess
    except ImportError:
        print("❌ python-chess required! Install with: pip3 install chess")
        return 1

    try:
        game = AdvancedChessBattle()
        game.run()
        return 0

    except Exception as e:
        print(f"❌ Battle failed to start: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
