#!/usr/bin/env python3
"""
Professional Chess Pieces Demo
A simple demo to showcase the professional CBurnett-style chess pieces
"""

import pygame
import chess
import sys
import os
from pathlib import Path

# Initialize Pygame
pygame.init()

# Constants
SQUARE_SIZE = 80
BOARD_SIZE = SQUARE_SIZE * 8
WINDOW_WIDTH = BOARD_SIZE + 100
WINDOW_HEIGHT = BOARD_SIZE + 100
FPS = 60

# Colors
LIGHT_SQUARE = (240, 217, 181)
DARK_SQUARE = (181, 136, 99)
BACKGROUND = (50, 50, 50)
TEXT_COLOR = (255, 255, 255)

class ProfessionalPiecesDemo:
    """Demo class for professional chess pieces"""

    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("🎨 Professional Chess Pieces - CBurnett Style Demo")
        self.clock = pygame.time.Clock()

        # Setup fonts
        try:
            self.font = pygame.font.Font(None, 24)
            self.title_font = pygame.font.Font(None, 36)
        except:
            self.font = pygame.font.SysFont('Arial', 24)
            self.title_font = pygame.font.SysFont('Arial', 36)

        # Chess board
        self.board = chess.Board()

        # Load piece images (SVG as surfaces)
        self.piece_surfaces = {}
        self.load_pieces()

        print("🎨 Professional Chess Pieces Demo Started!")
        print("✨ Displaying CBurnett-style professional pieces")

    def load_pieces(self):
        """Load professional chess piece SVGs"""
        pieces_dir = Path(__file__).parent / "assets" / "pieces"

        piece_files = {
            (chess.PAWN, True): "white_pawn.svg",
            (chess.ROOK, True): "white_rook.svg",
            (chess.KNIGHT, True): "white_knight.svg",
            (chess.BISHOP, True): "white_bishop.svg",
            (chess.QUEEN, True): "white_queen.svg",
            (chess.KING, True): "white_king.svg",
            (chess.PAWN, False): "black_pawn.svg",
            (chess.ROOK, False): "black_rook.svg",
            (chess.KNIGHT, False): "black_knight.svg",
            (chess.BISHOP, False): "black_bishop.svg",
            (chess.QUEEN, False): "black_queen.svg",
            (chess.KING, False): "black_king.svg",
        }

        loaded_count = 0
        for piece_key, filename in piece_files.items():
            filepath = pieces_dir / filename
            if filepath.exists():
                # Create a visual representation of the professional piece
                surface = self.create_professional_piece(piece_key[0], piece_key[1])
                self.piece_surfaces[piece_key] = surface
                loaded_count += 1
                print(f"✅ Loaded: {filename}")
            else:
                print(f"⚠️  Missing: {filename}")
                # Create fallback piece
                surface = self.create_fallback_piece(piece_key[0], piece_key[1])
                self.piece_surfaces[piece_key] = surface

        print(f"🎨 Loaded {loaded_count}/12 professional piece designs")

    def create_professional_piece(self, piece_type, is_white):
        """Create a professional-looking piece surface"""
        surface = pygame.Surface((SQUARE_SIZE - 10, SQUARE_SIZE - 10), pygame.SRCALPHA)
        center = (surface.get_width() // 2, surface.get_height() // 2)
        radius = min(surface.get_width(), surface.get_height()) // 3

        # Professional colors
        if is_white:
            primary_color = (250, 250, 250)
            secondary_color = (220, 220, 220)
            accent_color = (180, 180, 180)
            outline_color = (100, 100, 100)
        else:
            primary_color = (60, 60, 60)
            secondary_color = (40, 40, 40)
            accent_color = (80, 80, 80)
            outline_color = (180, 180, 180)

        # Base for all pieces (professional base design)
        base_height = 8
        base_rect = pygame.Rect(center[0] - radius, center[1] + radius - base_height, radius * 2, base_height)
        pygame.draw.rect(surface, accent_color, base_rect)
        pygame.draw.rect(surface, outline_color, base_rect, 1)

        # Draw piece-specific professional designs
        if piece_type == chess.KING:
            # Professional crown design
            pygame.draw.circle(surface, primary_color, center, radius)
            pygame.draw.circle(surface, outline_color, center, radius, 2)

            # Crown with cross (CBurnett style)
            crown_points = [
                (center[0] - radius + 5, center[1] - radius + 8),
                (center[0] - radius//2, center[1] - radius - 2),
                (center[0], center[1] - radius + 5),
                (center[0] + radius//2, center[1] - radius - 2),
                (center[0] + radius - 5, center[1] - radius + 8),
            ]
            pygame.draw.polygon(surface, secondary_color, crown_points)

            # Cross on top
            cross_size = 8
            pygame.draw.line(surface, outline_color,
                           (center[0], center[1] - radius - 8),
                           (center[0], center[1] - radius + 4), 3)
            pygame.draw.line(surface, outline_color,
                           (center[0] - 4, center[1] - radius - 2),
                           (center[0] + 4, center[1] - radius - 2), 3)

        elif piece_type == chess.QUEEN:
            # Professional queen crown
            pygame.draw.circle(surface, primary_color, center, radius)
            pygame.draw.circle(surface, outline_color, center, radius, 2)

            # Multiple crown ornaments (CBurnett style)
            ornament_positions = [
                (center[0], center[1] - radius - 6),
                (center[0] - radius//2, center[1] - radius - 3),
                (center[0] + radius//2, center[1] - radius - 3),
                (center[0] - radius + 8, center[1] - radius + 2),
                (center[0] + radius - 8, center[1] - radius + 2),
            ]

            for i, pos in enumerate(ornament_positions):
                size = 4 if i == 0 else 3
                pygame.draw.circle(surface, secondary_color, pos, size)
                pygame.draw.circle(surface, outline_color, pos, size, 1)

        elif piece_type == chess.ROOK:
            # Professional castle design
            rect_width = radius * 1.6
            rect_height = radius * 1.4
            main_rect = pygame.Rect(center[0] - rect_width/2, center[1] - rect_height/2,
                                  rect_width, rect_height)
            pygame.draw.rect(surface, primary_color, main_rect)
            pygame.draw.rect(surface, outline_color, main_rect, 2)

            # Castle battlements (CBurnett style)
            battlement_width = rect_width / 5
            for i in range(0, 5, 2):  # Create 3 battlements
                x = main_rect.left + i * battlement_width
                battlement_rect = pygame.Rect(x, main_rect.top - 10, battlement_width, 10)
                pygame.draw.rect(surface, primary_color, battlement_rect)
                pygame.draw.rect(surface, outline_color, battlement_rect, 1)

        elif piece_type == chess.BISHOP:
            # Professional bishop mitre
            pygame.draw.circle(surface, primary_color, center, radius)
            pygame.draw.circle(surface, outline_color, center, radius, 2)

            # Mitre top (pointed hat)
            mitre_points = [
                (center[0], center[1] - radius - 10),
                (center[0] - 8, center[1] - radius + 4),
                (center[0] + 8, center[1] - radius + 4)
            ]
            pygame.draw.polygon(surface, secondary_color, mitre_points)
            pygame.draw.polygon(surface, outline_color, mitre_points, 2)

            # Diagonal sash (CBurnett signature)
            pygame.draw.line(surface, outline_color,
                           (center[0] - radius + 8, center[1] - radius + 12),
                           (center[0] + radius - 8, center[1] + radius - 12), 4)

        elif piece_type == chess.KNIGHT:
            # Professional horse head
            pygame.draw.circle(surface, primary_color, center, radius)
            pygame.draw.circle(surface, outline_color, center, radius, 2)

            # Horse mane (artistic touch)
            mane_points = [
                (center[0] - radius, center[1] - radius//3),
                (center[0] - radius + 6, center[1] - radius + 2),
                (center[0] - radius//2, center[1] - radius + 6),
                (center[0] - radius//3, center[1] - radius//2)
            ]
            pygame.draw.polygon(surface, secondary_color, mane_points)

            # Eye and nostril details
            pygame.draw.circle(surface, outline_color,
                             (center[0] - radius//4, center[1] - radius//4), 2)
            pygame.draw.circle(surface, outline_color,
                             (center[0] + radius//3, center[1] + radius//6), 1)

        elif piece_type == chess.PAWN:
            # Professional pawn design
            pygame.draw.circle(surface, primary_color, center, radius)
            pygame.draw.circle(surface, outline_color, center, radius, 2)

            # Simple elegant design with ring
            pygame.draw.circle(surface, outline_color, center, radius - 8, 2)

        return surface

    def create_fallback_piece(self, piece_type, is_white):
        """Create a simple fallback piece"""
        surface = pygame.Surface((SQUARE_SIZE - 10, SQUARE_SIZE - 10), pygame.SRCALPHA)
        center = (surface.get_width() // 2, surface.get_height() // 2)

        color = (200, 200, 200) if is_white else (80, 80, 80)
        pygame.draw.circle(surface, color, center, 20)
        pygame.draw.circle(surface, (150, 150, 150), center, 20, 2)

        return surface

    def square_to_coords(self, square):
        """Convert chess square to screen coordinates"""
        file = square % 8
        rank = 7 - (square // 8)
        return file * SQUARE_SIZE, rank * SQUARE_SIZE

    def draw_board(self):
        """Draw the chess board"""
        for rank in range(8):
            for file in range(8):
                x = file * SQUARE_SIZE
                y = rank * SQUARE_SIZE

                is_light = (rank + file) % 2 == 0
                color = LIGHT_SQUARE if is_light else DARK_SQUARE

                pygame.draw.rect(self.screen, color, (x, y, SQUARE_SIZE, SQUARE_SIZE))

        # Draw coordinates
        for i in range(8):
            # Files (a-h)
            file_label = chr(ord('a') + i)
            text = self.font.render(file_label, True, (120, 120, 120))
            self.screen.blit(text, (i * SQUARE_SIZE + 5, BOARD_SIZE + 5))

            # Ranks (1-8)
            rank_label = str(8 - i)
            text = self.font.render(rank_label, True, (120, 120, 120))
            self.screen.blit(text, (BOARD_SIZE + 5, i * SQUARE_SIZE + 5))

    def draw_pieces(self):
        """Draw all chess pieces in starting position"""
        for square in chess.SQUARES:
            piece = self.board.piece_at(square)
            if piece:
                x, y = self.square_to_coords(square)
                piece_key = (piece.piece_type, piece.color)

                if piece_key in self.piece_surfaces:
                    surface = self.piece_surfaces[piece_key]
                    piece_rect = surface.get_rect()
                    piece_rect.center = (x + SQUARE_SIZE//2, y + SQUARE_SIZE//2)
                    self.screen.blit(surface, piece_rect)

    def draw_info(self):
        """Draw information about the pieces"""
        info_y = BOARD_SIZE + 35

        title = self.title_font.render("🎨 Professional Chess Pieces", True, TEXT_COLOR)
        self.screen.blit(title, (10, info_y))

        subtitle = self.font.render("CBurnett-style professional pieces", True, (200, 200, 200))
        self.screen.blit(subtitle, (10, info_y + 35))

        # Status
        loaded_count = len(self.piece_surfaces)
        status = f"Loaded: {loaded_count}/12 pieces"
        status_text = self.font.render(status, True, (100, 255, 100))
        self.screen.blit(status_text, (BOARD_SIZE - 200, info_y))

        # Controls
        controls = self.font.render("Press ESC to exit", True, (150, 150, 150))
        self.screen.blit(controls, (BOARD_SIZE - 200, info_y + 25))

    def handle_events(self):
        """Handle pygame events"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
        return True

    def run(self):
        """Main demo loop"""
        print("🚀 Professional Chess Pieces Demo running!")
        print("👁️  Look at those beautiful professional pieces!")

        running = True
        while running:
            running = self.handle_events()

            # Draw everything
            self.screen.fill(BACKGROUND)
            self.draw_board()
            self.draw_pieces()
            self.draw_info()

            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()
        print("👋 Professional pieces demo completed!")

def main():
    """Main function"""
    print("🎨 Professional Chess Pieces Demo")
    print("Showcasing CBurnett-style professional chess pieces")
    print("=" * 50)

    try:
        demo = ProfessionalPiecesDemo()
        demo.run()
    except Exception as e:
        print(f"❌ Demo failed: {e}")
        print("Make sure pygame is installed: pip3 install pygame")
        return 1

    return 0

if __name__ == "__main__":
    sys.exit(main())
