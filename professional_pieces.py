#!/usr/bin/env python3
"""
Professional Chess Pieces Loader
A utility module for loading and rendering professional CBurnett-style chess pieces
"""

import pygame
import sys
import os
from pathlib import Path
from typing import Dict, Tuple, Optional
import chess

# Colors for fallback pieces
PIECE_COLORS = {
    'white': {
        'primary': (240, 240, 240),
        'secondary': (200, 200, 200),
        'outline': (100, 100, 100)
    },
    'black': {
        'primary': (60, 60, 60),
        'secondary': (40, 40, 40),
        'outline': (150, 150, 150)
    }
}

class ProfessionalPieceLoader:
    """Loads and manages professional chess piece assets"""

    def __init__(self, piece_size: int = 60):
        self.piece_size = piece_size
        self.piece_surfaces: Dict[Tuple[int, bool], pygame.Surface] = {}
        self.pieces_loaded = False

        # File mapping
        self.piece_files = {
            chess.PAWN: {'white': 'white_pawn.svg', 'black': 'black_pawn.svg'},
            chess.ROOK: {'white': 'white_rook.svg', 'black': 'black_rook.svg'},
            chess.KNIGHT: {'white': 'white_knight.svg', 'black': 'black_knight.svg'},
            chess.BISHOP: {'white': 'white_bishop.svg', 'black': 'black_bishop.svg'},
            chess.QUEEN: {'white': 'white_queen.svg', 'black': 'black_queen.svg'},
            chess.KING: {'white': 'white_king.svg', 'black': 'black_king.svg'}
        }

        # Unicode fallback symbols
        self.unicode_fallback = {
            (chess.PAWN, True): '♙', (chess.PAWN, False): '♟',
            (chess.ROOK, True): '♖', (chess.ROOK, False): '♜',
            (chess.KNIGHT, True): '♘', (chess.KNIGHT, False): '♞',
            (chess.BISHOP, True): '♗', (chess.BISHOP, False): '♝',
            (chess.QUEEN, True): '♕', (chess.QUEEN, False): '♛',
            (chess.KING, True): '♔', (chess.KING, False): '♚'
        }

        # Load pieces
        self.load_pieces()

    def get_pieces_directory(self) -> Path:
        """Get the pieces directory path"""
        # Try different possible locations
        possible_paths = [
            Path(__file__).parent / "assets" / "pieces",
            Path(__file__).parent.parent / "assets" / "pieces",
            Path("assets") / "pieces",
            Path("ChessEngine-main") / "assets" / "pieces"
        ]

        for path in possible_paths:
            if path.exists():
                return path

        # Create the directory if it doesn't exist
        default_path = Path(__file__).parent / "assets" / "pieces"
        default_path.mkdir(parents=True, exist_ok=True)
        return default_path

    def load_pieces(self):
        """Load all professional chess pieces"""
        pieces_dir = self.get_pieces_directory()

        print(f"🎨 Loading professional chess pieces from: {pieces_dir}")

        success_count = 0
        total_count = 0

        for piece_type in [chess.PAWN, chess.ROOK, chess.KNIGHT, chess.BISHOP, chess.QUEEN, chess.KING]:
            for color_name in ['white', 'black']:
                total_count += 1
                is_white = color_name == 'white'
                filename = self.piece_files[piece_type][color_name]
                filepath = pieces_dir / filename

                try:
                    if filepath.exists():
                        # Try to load SVG
                        surface = self.load_svg_piece(str(filepath))
                        if surface:
                            self.piece_surfaces[(piece_type, is_white)] = surface
                            success_count += 1
                        else:
                            # Fallback to generated piece
                            surface = self.create_fallback_piece(piece_type, is_white)
                            self.piece_surfaces[(piece_type, is_white)] = surface
                    else:
                        print(f"⚠️  File not found: {filename}")
                        # Create fallback piece
                        surface = self.create_fallback_piece(piece_type, is_white)
                        self.piece_surfaces[(piece_type, is_white)] = surface

                except Exception as e:
                    print(f"❌ Error loading {filename}: {e}")
                    # Create error fallback
                    surface = self.create_error_piece()
                    self.piece_surfaces[(piece_type, is_white)] = surface

        self.pieces_loaded = True
        print(f"✅ Loaded {success_count}/{total_count} professional pieces")

        if success_count < total_count:
            print("🎨 Using artistic fallback pieces for missing files")

    def load_svg_piece(self, svg_path: str) -> Optional[pygame.Surface]:
        """Load SVG piece using available libraries"""
        try:
            # Method 1: Try pygame-svg
            try:
                import pygame_svg
                surface = pygame_svg.load(svg_path)
                return pygame.transform.scale(surface, (self.piece_size, self.piece_size))
            except ImportError:
                pass

            # Method 2: Try cairosvg + PIL
            try:
                import cairosvg
                from PIL import Image
                import io

                # Convert SVG to PNG bytes
                png_data = cairosvg.svg2png(url=svg_path, output_width=self.piece_size, output_height=self.piece_size)

                # Load with PIL and convert to pygame surface
                pil_image = Image.open(io.BytesIO(png_data))
                if pil_image.mode != 'RGBA':
                    pil_image = pil_image.convert('RGBA')

                # Convert PIL to pygame surface
                pygame_image = pygame.image.fromstring(pil_image.tobytes(), pil_image.size, 'RGBA')
                return pygame_image

            except ImportError:
                pass

            # Method 3: Try with rsvg (Linux/Unix)
            try:
                import cairo
                import rsvg

                svg = rsvg.Handle(file=svg_path)
                width, height = svg.get_dimension_data()[:2]

                surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, self.piece_size, self.piece_size)
                ctx = cairo.Context(surface)

                # Scale to fit
                scale_x = self.piece_size / width
                scale_y = self.piece_size / height
                scale = min(scale_x, scale_y)

                ctx.scale(scale, scale)
                ctx.translate((self.piece_size/scale - width) / 2, (self.piece_size/scale - height) / 2)
                svg.render_cairo(ctx)

                # Convert to pygame surface
                buf = surface.get_data()
                img = pygame.image.frombuffer(buf, (self.piece_size, self.piece_size), 'ARGB')
                return img

            except ImportError:
                pass

        except Exception as e:
            print(f"SVG loading error for {svg_path}: {e}")

        return None

    def create_fallback_piece(self, piece_type: int, is_white: bool) -> pygame.Surface:
        """Create an artistic fallback piece when SVG is not available"""
        surface = pygame.Surface((self.piece_size, self.piece_size), pygame.SRCALPHA)
        center = (self.piece_size // 2, self.piece_size // 2)
        radius = self.piece_size // 3

        color_scheme = PIECE_COLORS['white' if is_white else 'black']
        primary = color_scheme['primary']
        secondary = color_scheme['secondary']
        outline = color_scheme['outline']

        # Base shape for all pieces
        base_rect = pygame.Rect(center[0] - radius, center[1] + radius - 8, radius * 2, 8)
        pygame.draw.rect(surface, secondary, base_rect)
        pygame.draw.rect(surface, outline, base_rect, 1)

        if piece_type == chess.KING:
            # Crown with cross
            pygame.draw.circle(surface, primary, center, radius)
            pygame.draw.circle(surface, outline, center, radius, 2)

            # Crown points
            points = []
            for i in range(5):
                angle = (i - 2) * 0.4
                x = center[0] + int((radius - 8) * angle)
                y = center[1] - radius + 5
                points.append((x, y))
                pygame.draw.circle(surface, primary, (x, y), 3)

            # Cross on top
            cross_size = 6
            pygame.draw.line(surface, outline,
                           (center[0], center[1] - radius - 5),
                           (center[0], center[1] - radius + 5), 2)
            pygame.draw.line(surface, outline,
                           (center[0] - 3, center[1] - radius),
                           (center[0] + 3, center[1] - radius), 2)

        elif piece_type == chess.QUEEN:
            # Crown with multiple ornaments
            pygame.draw.circle(surface, primary, center, radius)
            pygame.draw.circle(surface, outline, center, radius, 2)

            # Crown ornaments
            for i in range(8):
                angle = i * 45
                import math
                x = center[0] + int((radius - 6) * math.cos(math.radians(angle)))
                y = center[1] + int((radius - 6) * math.sin(math.radians(angle)))
                size = 4 if i % 2 == 0 else 3
                pygame.draw.circle(surface, secondary, (x, y), size)
                pygame.draw.circle(surface, outline, (x, y), size, 1)

        elif piece_type == chess.ROOK:
            # Castle battlements
            rect_width = radius * 1.5
            rect_height = radius * 1.5
            rect = pygame.Rect(center[0] - rect_width/2, center[1] - rect_height/2, rect_width, rect_height)
            pygame.draw.rect(surface, primary, rect)
            pygame.draw.rect(surface, outline, rect, 2)

            # Battlements on top
            battlement_width = rect_width / 4
            for i in range(0, 4, 2):
                x = rect.left + i * battlement_width
                battlement_rect = pygame.Rect(x, rect.top - 8, battlement_width, 8)
                pygame.draw.rect(surface, primary, battlement_rect)
                pygame.draw.rect(surface, outline, battlement_rect, 1)

        elif piece_type == chess.BISHOP:
            # Mitre shape
            pygame.draw.circle(surface, primary, center, radius)
            pygame.draw.circle(surface, outline, center, radius, 2)

            # Mitre top (pointed cap)
            top_points = [
                (center[0], center[1] - radius - 8),
                (center[0] - 8, center[1] - radius + 4),
                (center[0] + 8, center[1] - radius + 4)
            ]
            pygame.draw.polygon(surface, secondary, top_points)
            pygame.draw.polygon(surface, outline, top_points, 2)

            # Diagonal sash
            pygame.draw.line(surface, outline,
                           (center[0] - radius + 8, center[1] - radius + 8),
                           (center[0] + radius - 8, center[1] + radius - 8), 3)

        elif piece_type == chess.KNIGHT:
            # Horse head silhouette
            # Main head circle
            pygame.draw.circle(surface, primary, center, radius)
            pygame.draw.circle(surface, outline, center, radius, 2)

            # Mane
            mane_points = [
                (center[0] - radius, center[1] - radius//2),
                (center[0] - radius + 8, center[1] - radius),
                (center[0] - radius//2, center[1] - radius + 4),
                (center[0] - radius//3, center[1] - radius//2)
            ]
            pygame.draw.polygon(surface, secondary, mane_points)

            # Eye
            eye_pos = (center[0] - radius//3, center[1] - radius//3)
            pygame.draw.circle(surface, outline, eye_pos, 2)

            # Nostril
            nostril_pos = (center[0] + radius//4, center[1])
            pygame.draw.circle(surface, outline, nostril_pos, 1)

        elif piece_type == chess.PAWN:
            # Simple head and neck
            pygame.draw.circle(surface, primary, center, radius)
            pygame.draw.circle(surface, outline, center, radius, 2)

            # Small decorative ring
            pygame.draw.circle(surface, secondary, center, radius - 6, 2)

        return surface

    def create_error_piece(self) -> pygame.Surface:
        """Create an error indicator piece"""
        surface = pygame.Surface((self.piece_size, self.piece_size), pygame.SRCALPHA)

        # Red error background
        pygame.draw.rect(surface, (150, 50, 50), surface.get_rect())

        # X mark
        pygame.draw.line(surface, (255, 100, 100), (5, 5),
                        (self.piece_size - 5, self.piece_size - 5), 3)
        pygame.draw.line(surface, (255, 100, 100), (5, self.piece_size - 5),
                        (self.piece_size - 5, 5), 3)

        return surface

    def get_piece_surface(self, piece_type: int, is_white: bool) -> Optional[pygame.Surface]:
        """Get the surface for a specific piece"""
        return self.piece_surfaces.get((piece_type, is_white))

    def render_piece_on_surface(self, surface: pygame.Surface, piece_type: int, is_white: bool,
                               pos: Tuple[int, int], font: Optional[pygame.font.Font] = None):
        """Render a piece on a given surface at the specified position"""
        piece_surface = self.get_piece_surface(piece_type, is_white)

        if piece_surface:
            # Use professional piece surface
            piece_rect = piece_surface.get_rect()
            piece_rect.center = pos
            surface.blit(piece_surface, piece_rect)
        else:
            # Fallback to Unicode if we have a font
            if font:
                symbol = self.unicode_fallback.get((piece_type, is_white), '?')
                color = (255, 255, 255) if is_white else (50, 50, 50)

                # Render with shadow for depth
                shadow = font.render(symbol, True, (128, 128, 128))
                shadow_rect = shadow.get_rect(center=(pos[0] + 2, pos[1] + 2))
                surface.blit(shadow, shadow_rect)

                text = font.render(symbol, True, color)
                text_rect = text.get_rect(center=pos)
                surface.blit(text, text_rect)
            else:
                # Ultimate fallback - colored circle
                color = (255, 255, 255) if is_white else (100, 100, 100)
                pygame.draw.circle(surface, color, pos, self.piece_size // 4)
                pygame.draw.circle(surface, (150, 150, 150), pos, self.piece_size // 4, 2)

    def get_loading_status(self) -> Dict[str, any]:
        """Get loading status information"""
        total_pieces = len(self.piece_surfaces)
        svg_loaded = sum(1 for key in self.piece_surfaces.keys()
                        if self.piece_surfaces[key].get_size() == (self.piece_size, self.piece_size))

        return {
            'loaded': self.pieces_loaded,
            'total_pieces': total_pieces,
            'expected_pieces': 12,
            'success_rate': total_pieces / 12 if total_pieces > 0 else 0,
            'pieces_directory': str(self.get_pieces_directory())
        }

# Global instance for easy access
_piece_loader_instance = None

def get_piece_loader(piece_size: int = 60) -> ProfessionalPieceLoader:
    """Get the global piece loader instance"""
    global _piece_loader_instance
    if _piece_loader_instance is None or _piece_loader_instance.piece_size != piece_size:
        _piece_loader_instance = ProfessionalPieceLoader(piece_size)
    return _piece_loader_instance

def render_piece(surface: pygame.Surface, piece_type: int, is_white: bool,
                pos: Tuple[int, int], piece_size: int = 60,
                font: Optional[pygame.font.Font] = None):
    """Convenience function to render a piece"""
    loader = get_piece_loader(piece_size)
    loader.render_piece_on_surface(surface, piece_type, is_white, pos, font)

if __name__ == "__main__":
    # Test the piece loader
    pygame.init()

    print("🎨 Testing Professional Piece Loader")
    print("=" * 40)

    loader = ProfessionalPieceLoader(80)
    status = loader.get_loading_status()

    print(f"Pieces loaded: {status['loaded']}")
    print(f"Total pieces: {status['total_pieces']}/{status['expected_pieces']}")
    print(f"Success rate: {status['success_rate']:.1%}")
    print(f"Pieces directory: {status['pieces_directory']}")

    # Create a test window
    screen = pygame.display.set_mode((400, 200))
    pygame.display.set_caption("Professional Pieces Test")
    clock = pygame.time.Clock()

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        screen.fill((60, 60, 60))

        # Test render a few pieces
        test_pieces = [
            (chess.KING, True, (50, 50)),
            (chess.QUEEN, False, (150, 50)),
            (chess.ROOK, True, (250, 50)),
            (chess.BISHOP, False, (350, 50)),
            (chess.KNIGHT, True, (50, 150)),
            (chess.PAWN, False, (150, 150))
        ]

        for piece_type, is_white, pos in test_pieces:
            render_piece(screen, piece_type, is_white, pos, 80)

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    print("✅ Test completed!")
