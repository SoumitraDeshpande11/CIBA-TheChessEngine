"""
Pygame Chess Engine Integration
Combines the existing chess engine with pygame GUI for visual gameplay
Allows the engine to play against itself or against human players
"""

import os
import sys
import pygame
from pygame.locals import *
import chess
import threading
import time
from typing import Optional, Dict, Any, List, Tuple
import json
from datetime import datetime

# Import your existing chess engine components
try:
    from chess_engine import ChessEngine
    from ai_engine_integration import ArceusAIEngine
    from ciba_main import CIBAMaster
except ImportError as e:
    print(f"Warning: Could not import advanced engines: {e}")
    print("Using basic chess engine only")

class PygameChessUI:
    """Visual chess interface using pygame with AI integration"""

    def __init__(self, engine_type="basic"):
        # Initialize pygame
        pygame.init()
        pygame.font.init()

        # Screen settings
        self.screen_width = 800
        self.screen_height = 900
        self.board_size = 640
        self.square_size = self.board_size // 8
        self.board_offset_x = (self.screen_width - self.board_size) // 2
        self.board_offset_y = 80

        # Create screen
        self.screen = pygame.display.set_mode([self.screen_width, self.screen_height])
        pygame.display.set_caption("Advanced Chess Engine - AI vs AI")

        # Colors
        self.WHITE = (255, 255, 255)
        self.BLACK = (0, 0, 0)
        self.LIGHT_BROWN = (240, 217, 181)
        self.DARK_BROWN = (181, 136, 99)
        self.HIGHLIGHT = (255, 255, 0, 128)
        self.MOVE_HIGHLIGHT = (0, 255, 0, 128)
        self.CHECK_HIGHLIGHT = (255, 0, 0, 128)

        # Fonts
        self.font_large = pygame.font.SysFont("Arial", 24, bold=True)
        self.font_medium = pygame.font.SysFont("Arial", 18)
        self.font_small = pygame.font.SysFont("Arial", 14)

        # Game state
        self.board = chess.Board()
        self.selected_square = None
        self.valid_moves = []
        self.move_history = []
        self.game_mode = "ai_vs_ai"  # Options: "ai_vs_ai", "human_vs_ai", "human_vs_human"
        self.thinking_time = 2.0
        self.auto_play = False
        self.game_over = False
        self.winner = None

        # Engine setup
        self.engine_type = engine_type
        self.engines = {}
        self.setup_engines()

        # Game clock
        self.clock = pygame.time.Clock()
        self.thinking_start_time = None
        self.current_engine_thinking = False

        # Move animation
        self.animating_move = False
        self.animation_start = None
        self.animation_duration = 0.3
        self.animation_from = None
        self.animation_to = None

        # Game statistics
        self.game_stats = {
            "moves_played": 0,
            "game_start_time": datetime.now(),
            "white_thinking_time": 0.0,
            "black_thinking_time": 0.0
        }

        # Load piece images if available
        self.piece_images = {}
        self.load_piece_images()

    def setup_engines(self):
        """Initialize chess engines"""
        try:
            if self.engine_type == "basic":
                self.engines["white"] = ChessEngine()
                self.engines["black"] = ChessEngine()
            elif self.engine_type == "advanced":
                try:
                    self.engines["white"] = ArceusAIEngine()
                    self.engines["black"] = ArceusAIEngine()
                except:
                    print("ArceusAIEngine not available, using basic engine")
                    self.engines["white"] = ChessEngine()
                    self.engines["black"] = ChessEngine()
            elif self.engine_type == "ciba":
                try:
                    self.engines["white"] = CIBAMaster()
                    self.engines["black"] = CIBAMaster()
                except:
                    print("CIBAMaster not available, using basic engine")
                    self.engines["white"] = ChessEngine()
                    self.engines["black"] = ChessEngine()
            else:
                self.engines["white"] = ChessEngine()
                self.engines["black"] = ChessEngine()

            print(f"Engines initialized: {type(self.engines['white']).__name__} vs {type(self.engines['black']).__name__}")
        except Exception as e:
            print(f"Error setting up engines: {e}")
            self.engines["white"] = None
            self.engines["black"] = None

    def load_piece_images(self):
        """Load piece images from pygame-chess resources"""
        try:
            # Try to load from pygame-chess directory
            pieces_path = os.path.join("pygame-chess", "res", "pieces.png")
            if os.path.exists(pieces_path):
                pieces_img = pygame.image.load(pieces_path)
                self.create_piece_sprites(pieces_img)
                return
        except Exception as e:
            print(f"Could not load piece images: {e}")

        # Create simple text-based pieces as fallback
        self.create_text_pieces()

    def create_piece_sprites(self, pieces_img):
        """Extract individual piece sprites from the pieces image"""
        piece_size = pieces_img.get_width() // 6  # Assuming 6x2 layout
        piece_names = ['king', 'queen', 'bishop', 'knight', 'rook', 'pawn']
        colors = ['white', 'black']

        for color_idx, color in enumerate(colors):
            for piece_idx, piece in enumerate(piece_names):
                rect = pygame.Rect(piece_idx * piece_size, color_idx * piece_size,
                                 piece_size, piece_size)
                sprite = pieces_img.subsurface(rect)
                sprite = pygame.transform.scale(sprite, (self.square_size - 4, self.square_size - 4))

                piece_key = f"{color}_{piece}"
                self.piece_images[piece_key] = sprite

    def create_text_pieces(self):
        """Create text-based piece representations"""
        piece_symbols = {
            'white_king': '♔', 'white_queen': '♕', 'white_rook': '♖',
            'white_bishop': '♗', 'white_knight': '♘', 'white_pawn': '♙',
            'black_king': '♚', 'black_queen': '♛', 'black_rook': '♜',
            'black_bishop': '♝', 'black_knight': '♞', 'black_pawn': '♟'
        }

        font = pygame.font.SysFont("Arial", self.square_size - 10)
        for piece, symbol in piece_symbols.items():
            text_surface = font.render(symbol, True, self.BLACK)
            self.piece_images[piece] = text_surface

    def square_to_coords(self, square):
        """Convert chess square to screen coordinates"""
        file = chess.square_file(square)
        rank = chess.square_rank(square)
        x = self.board_offset_x + file * self.square_size
        y = self.board_offset_y + (7 - rank) * self.square_size
        return x, y

    def coords_to_square(self, x, y):
        """Convert screen coordinates to chess square"""
        if (x < self.board_offset_x or x >= self.board_offset_x + self.board_size or
            y < self.board_offset_y or y >= self.board_offset_y + self.board_size):
            return None

        file = (x - self.board_offset_x) // self.square_size
        rank = 7 - (y - self.board_offset_y) // self.square_size
        return chess.square(file, rank)

    def draw_board(self):
        """Draw the chess board"""
        for rank in range(8):
            for file in range(8):
                color = self.LIGHT_BROWN if (rank + file) % 2 == 0 else self.DARK_BROWN
                rect = pygame.Rect(
                    self.board_offset_x + file * self.square_size,
                    self.board_offset_y + rank * self.square_size,
                    self.square_size,
                    self.square_size
                )
                pygame.draw.rect(self.screen, color, rect)

    def draw_highlights(self):
        """Draw square highlights for selected piece and valid moves"""
        # Highlight selected square
        if self.selected_square is not None:
            x, y = self.square_to_coords(self.selected_square)
            highlight_surf = pygame.Surface((self.square_size, self.square_size))
            highlight_surf.set_alpha(128)
            highlight_surf.fill((255, 255, 0))
            self.screen.blit(highlight_surf, (x, y))

        # Highlight valid moves
        for move in self.valid_moves:
            x, y = self.square_to_coords(move.to_square)
            highlight_surf = pygame.Surface((self.square_size, self.square_size))
            highlight_surf.set_alpha(100)
            highlight_surf.fill((0, 255, 0))
            self.screen.blit(highlight_surf, (x, y))

        # Highlight check
        if self.board.is_check():
            king_square = self.board.king(self.board.turn)
            if king_square is not None:
                x, y = self.square_to_coords(king_square)
                highlight_surf = pygame.Surface((self.square_size, self.square_size))
                highlight_surf.set_alpha(150)
                highlight_surf.fill((255, 0, 0))
                self.screen.blit(highlight_surf, (x, y))

    def draw_pieces(self):
        """Draw chess pieces on the board"""
        for square in chess.SQUARES:
            piece = self.board.piece_at(square)
            if piece is not None:
                x, y = self.square_to_coords(square)
                piece_name = piece.symbol().lower()
                color = "white" if piece.color else "black"

                # Map piece symbols to names
                piece_map = {'k': 'king', 'q': 'queen', 'r': 'rook',
                           'b': 'bishop', 'n': 'knight', 'p': 'pawn'}
                piece_type = piece_map.get(piece_name, 'pawn')
                piece_key = f"{color}_{piece_type}"

                if piece_key in self.piece_images:
                    # Center the piece in the square
                    piece_img = self.piece_images[piece_key]
                    img_rect = piece_img.get_rect()
                    img_rect.center = (x + self.square_size // 2, y + self.square_size // 2)
                    self.screen.blit(piece_img, img_rect)

    def draw_info_panel(self):
        """Draw game information panel"""
        info_y = 20

        # Game status
        if self.game_over:
            if self.winner:
                status_text = f"Game Over - {self.winner} wins!"
                color = (0, 150, 0)
            else:
                status_text = "Game Over - Draw!"
                color = (150, 150, 0)
        elif self.current_engine_thinking:
            current_player = "White" if self.board.turn else "Black"
            status_text = f"{current_player} is thinking..."
            color = (0, 0, 150)
        else:
            current_player = "White" if self.board.turn else "Black"
            status_text = f"{current_player} to move"
            color = self.BLACK

        status_surface = self.font_large.render(status_text, True, color)
        status_rect = status_surface.get_rect()
        status_rect.centerx = self.screen_width // 2
        status_rect.y = info_y
        self.screen.blit(status_surface, status_rect)

        # Move count and time
        info_y += 35
        move_text = f"Move: {self.game_stats['moves_played']//2 + 1}"
        move_surface = self.font_medium.render(move_text, True, self.BLACK)
        self.screen.blit(move_surface, (20, info_y))

        # Engine types
        engine_text = f"Engines: {type(self.engines['white']).__name__} vs {type(self.engines['black']).__name__}"
        engine_surface = self.font_small.render(engine_text, True, self.BLACK)
        self.screen.blit(engine_surface, (20, self.screen_height - 60))

        # Controls
        controls = [
            "SPACE - New Game",
            "A - Toggle Auto-play",
            "ESC - Exit"
        ]

        for i, control in enumerate(controls):
            control_surface = self.font_small.render(control, True, self.BLACK)
            self.screen.blit(control_surface, (20, self.screen_height - 40 + i * 15))

    def get_engine_move(self, engine, board):
        """Get move from engine (threaded to prevent UI blocking)"""
        try:
            if hasattr(engine, 'get_best_move'):
                if hasattr(engine, 'make_move'):  # ArceusAIEngine style
                    result = engine.get_best_move(board.copy(), time_limit=self.thinking_time)
                    if isinstance(result, dict) and 'move' in result:
                        return result['move']
                    return result
                else:  # Basic ChessEngine style
                    move, score = engine.search(board.copy(), depth=4, time_limit=self.thinking_time)
                    return move
            else:
                # Fallback to random legal move
                import random
                legal_moves = list(board.legal_moves)
                return random.choice(legal_moves) if legal_moves else None
        except Exception as e:
            print(f"Engine error: {e}")
            # Fallback to random legal move
            import random
            legal_moves = list(board.legal_moves)
            return random.choice(legal_moves) if legal_moves else None

    def make_engine_move(self):
        """Make a move using the current engine"""
        if self.game_over or self.current_engine_thinking:
            return

        current_color = "white" if self.board.turn else "black"
        engine = self.engines.get(current_color)

        if engine is None:
            print(f"No engine available for {current_color}")
            return

        self.current_engine_thinking = True
        self.thinking_start_time = time.time()

        def engine_thread():
            move = self.get_engine_move(engine, self.board)

            if move and move in self.board.legal_moves:
                # Record thinking time
                thinking_time = time.time() - self.thinking_start_time
                if self.board.turn:
                    self.game_stats["white_thinking_time"] += thinking_time
                else:
                    self.game_stats["black_thinking_time"] += thinking_time

                # Make the move
                self.move_history.append((self.board.copy(), move))
                self.board.push(move)
                self.game_stats["moves_played"] += 1

                # Check for game end
                if self.board.is_game_over():
                    self.game_over = True
                    if self.board.is_checkmate():
                        self.winner = "Black" if self.board.turn else "White"
                    else:
                        self.winner = None  # Draw

            self.current_engine_thinking = False

        threading.Thread(target=engine_thread, daemon=True).start()

    def handle_human_move(self, pos):
        """Handle human player move input"""
        if self.game_over:
            return

        square = self.coords_to_square(pos[0], pos[1])
        if square is None:
            return

        if self.selected_square is None:
            # Select piece
            piece = self.board.piece_at(square)
            if piece and piece.color == self.board.turn:
                self.selected_square = square
                self.valid_moves = [move for move in self.board.legal_moves
                                  if move.from_square == square]
        else:
            # Try to make move
            move = None
            for legal_move in self.board.legal_moves:
                if (legal_move.from_square == self.selected_square and
                    legal_move.to_square == square):
                    move = legal_move
                    break

            if move:
                self.move_history.append((self.board.copy(), move))
                self.board.push(move)
                self.game_stats["moves_played"] += 1

                if self.board.is_game_over():
                    self.game_over = True
                    if self.board.is_checkmate():
                        self.winner = "Black" if self.board.turn else "White"
                    else:
                        self.winner = None

            self.selected_square = None
            self.valid_moves = []

    def reset_game(self):
        """Reset the game to initial state"""
        self.board = chess.Board()
        self.selected_square = None
        self.valid_moves = []
        self.move_history = []
        self.game_over = False
        self.winner = None
        self.current_engine_thinking = False
        self.game_stats = {
            "moves_played": 0,
            "game_start_time": datetime.now(),
            "white_thinking_time": 0.0,
            "black_thinking_time": 0.0
        }

    def run(self):
        """Main game loop"""
        running = True

        while running:
            # Handle events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_SPACE:
                        self.reset_game()
                    elif event.key == pygame.K_a:
                        self.auto_play = not self.auto_play
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1 and self.game_mode != "ai_vs_ai":
                        self.handle_human_move(event.pos)

            # AI moves for AI vs AI mode
            if (self.game_mode == "ai_vs_ai" and not self.game_over and
                not self.current_engine_thinking and
                (self.auto_play or pygame.time.get_ticks() % 100 == 0)):
                self.make_engine_move()

            # Clear screen
            self.screen.fill(self.WHITE)

            # Draw game
            self.draw_board()
            self.draw_highlights()
            self.draw_pieces()
            self.draw_info_panel()

            # Update display
            pygame.display.flip()
            self.clock.tick(60)

            # Small delay for AI vs AI to make it watchable
            if self.game_mode == "ai_vs_ai" and not self.current_engine_thinking:
                time.sleep(0.5)

        # Save game log before exiting
        self.save_game_log()
        pygame.quit()

    def save_game_log(self):
        """Save the current game to a log file"""
        if not self.move_history:
            return

        game_log = {
            "timestamp": datetime.now().isoformat(),
            "engine_white": type(self.engines['white']).__name__,
            "engine_black": type(self.engines['black']).__name__,
            "moves": len(self.move_history),
            "winner": self.winner,
            "game_mode": self.game_mode,
            "final_fen": self.board.fen(),
            "statistics": self.game_stats
        }

        # Create logs directory if it doesn't exist
        os.makedirs("game_logs", exist_ok=True)

        # Save log
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"game_logs/chess_game_{timestamp}.json"

        try:
            with open(filename, 'w') as f:
                json.dump(game_log, f, indent=2, default=str)
            print(f"Game log saved to {filename}")
        except Exception as e:
            print(f"Could not save game log: {e}")


def main():
    """Main function to run the chess game"""
    print("Advanced Chess Engine - Pygame Integration")
    print("=" * 50)

    # Choose engine type
    print("Available engine types:")
    print("1. basic - Basic Chess Engine")
    print("2. advanced - Arceus AI Engine")
    print("3. ciba - CIBA Master Engine")

    try:
        choice = input("Choose engine type (1-3) or press Enter for basic: ").strip()
        engine_map = {"1": "basic", "2": "advanced", "3": "ciba", "": "basic"}
        engine_type = engine_map.get(choice, "basic")
    except:
        engine_type = "basic"

    print(f"Starting game with {engine_type} engines...")

    # Create and run the game
    game = PygameChessUI(engine_type=engine_type)
    game.auto_play = True  # Start with auto-play enabled

    try:
        game.run()
    except KeyboardInterrupt:
        print("\nGame interrupted by user")
    except Exception as e:
        print(f"Game error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
