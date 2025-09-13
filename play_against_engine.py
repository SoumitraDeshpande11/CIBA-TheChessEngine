#!/usr/bin/env python3
"""
Play Against Engine - Project Arceus Chess Engine
Interactive chess game interface to play against the engine.
"""

import asyncio
import sys
import time
from pathlib import Path
from typing import Optional

# Add project root to path
sys.path.append(str(Path(__file__).parent))

try:
    import chess
    import chess.svg
    import chess.engine
    from ciba_main import CIBAMaster
    from phase8.orchestrator.engine_orchestrator import Phase8Orchestrator, SearchRequest
    CHESS_AVAILABLE = True
except ImportError as e:
    print(f"❌ Required components not available: {e}")
    print("Please install: pip install chess")
    CHESS_AVAILABLE = False
    sys.exit(1)


class ChessGameInterface:
    """Interactive chess game interface."""

    def __init__(self):
        self.board = chess.Board()
        self.orchestrator = None
        self.game_history = []
        self.engine_thinking_time = 2.0  # seconds
        self.player_color = chess.WHITE  # Player plays white by default

    async def initialize_engine(self):
        """Initialize the chess engine."""
        print("🔧 Initializing Project Arceus Chess Engine...")
        try:
            self.orchestrator = Phase8Orchestrator()
            await self.orchestrator.initialize()
            print("✅ Engine initialized successfully!")
            return True
        except Exception as e:
            print(f"❌ Engine initialization failed: {e}")
            print("🔄 Falling back to CIBA engine...")
            try:
                self.ciba_engine = CIBAMaster()
                print("✅ CIBA engine ready!")
                return True
            except Exception as e2:
                print(f"❌ CIBA engine also failed: {e2}")
                return False

    def display_board(self):
        """Display the current board position."""
        print("\n" + "="*50)
        print("   a b c d e f g h")
        print("  " + "-"*17)

        for rank in range(8, 0, -1):
            row = f"{rank} |"
            for file in range(8):
                square = chess.square(file, rank - 1)
                piece = self.board.piece_at(square)
                if piece:
                    # Use Unicode chess symbols
                    piece_symbols = {
                        'P': '♙', 'p': '♟', 'R': '♖', 'r': '♜',
                        'N': '♘', 'n': '♞', 'B': '♗', 'b': '♝',
                        'Q': '♕', 'q': '♛', 'K': '♔', 'k': '♚'
                    }
                    symbol = piece_symbols.get(piece.symbol(), piece.symbol())
                    row += f"{symbol} "
                else:
                    row += ". "
            row += f"| {rank}"
            print(row)

        print("  " + "-"*17)
        print("   a b c d e f g h")
        print("="*50)

    def display_game_info(self):
        """Display current game information."""
        turn = "White" if self.board.turn == chess.WHITE else "Black"
        move_number = self.board.fullmove_number

        print(f"\n🎯 Move {move_number} - {turn} to move")

        if self.board.is_check():
            print("⚠️  CHECK!")

        # Show last move
        if self.game_history:
            last_move = self.game_history[-1]
            print(f"📝 Last move: {last_move['move']} ({last_move['player']})")

    def get_legal_moves_display(self):
        """Get formatted display of legal moves."""
        legal_moves = list(self.board.legal_moves)
        if not legal_moves:
            return "No legal moves available"

        moves_str = ", ".join([move.uci() for move in legal_moves[:20]])  # Show first 20
        if len(legal_moves) > 20:
            moves_str += f" ... ({len(legal_moves)} total moves)"

        return moves_str

    def parse_move(self, move_input: str) -> Optional[chess.Move]:
        """Parse user move input."""
        move_input = move_input.strip().lower()

        # Try different move formats
        try:
            # Try UCI format (e2e4)
            if len(move_input) >= 4:
                move = chess.Move.from_uci(move_input)
                if move in self.board.legal_moves:
                    return move
        except:
            pass

        try:
            # Try SAN format (e4, Nf3, etc.)
            move = self.board.parse_san(move_input)
            if move in self.board.legal_moves:
                return move
        except:
            pass

        return None

    async def get_engine_move(self):
        """Get move from the chess engine."""
        print("🤔 Engine is thinking...")
        start_time = time.time()

        try:
            if hasattr(self, 'orchestrator') and self.orchestrator:
                # Use Phase 8 orchestrator
                request = SearchRequest(
                    position=self.board.fen(),
                    time_limit=self.engine_thinking_time,
                    depth=12
                )
                result = await self.orchestrator.search(request)

                if result and result.best_move:
                    move = chess.Move.from_uci(result.best_move)
                    if move in self.board.legal_moves:
                        thinking_time = time.time() - start_time
                        print(f"💭 Engine thought for {thinking_time:.2f}s")
                        if hasattr(result, 'nps') and result.nps > 0:
                            print(f"⚡ Performance: {result.nps:,.0f} nodes/second")
                        if hasattr(result, 'depth'):
                            print(f"🔍 Search depth: {result.depth}")
                        return move

            # Fallback to CIBA engine
            if hasattr(self, 'ciba_engine'):
                time_control = {'movetime': int(self.engine_thinking_time * 1000)}
                best_move = self.ciba_engine.get_best_move(self.board, time_control)
                if best_move and best_move in self.board.legal_moves:
                    thinking_time = time.time() - start_time
                    print(f"💭 Engine thought for {thinking_time:.2f}s")
                    return best_move

        except Exception as e:
            print(f"❌ Engine error: {e}")

        # Ultimate fallback - random legal move
        import random
        legal_moves = list(self.board.legal_moves)
        if legal_moves:
            print("⚠️  Using random move (engine failed)")
            return random.choice(legal_moves)

        return None

    def evaluate_position(self):
        """Provide basic position evaluation."""
        # Simple material count evaluation
        piece_values = {
            chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
            chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0
        }

        white_material = 0
        black_material = 0

        for square in chess.SQUARES:
            piece = self.board.piece_at(square)
            if piece:
                value = piece_values[piece.piece_type]
                if piece.color == chess.WHITE:
                    white_material += value
                else:
                    black_material += value

        material_balance = white_material - black_material

        if abs(material_balance) < 0.5:
            return "≈ Equal position"
        elif material_balance > 0:
            return f"⚪ White is ahead by {material_balance} points"
        else:
            return f"⚫ Black is ahead by {abs(material_balance)} points"

    async def play_game(self):
        """Main game loop."""
        print("🎮 Welcome to Project Arceus Chess Engine!")
        print("=" * 60)

        # Initialize engine
        if not await self.initialize_engine():
            print("❌ Could not initialize any engine. Exiting.")
            return

        # Game setup
        print("\n🎯 Game Setup:")
        color_choice = input("Do you want to play as White or Black? (w/b) [w]: ").strip().lower()
        if color_choice.startswith('b'):
            self.player_color = chess.BLACK
            print("You are playing as Black ⚫")
        else:
            self.player_color = chess.WHITE
            print("You are playing as White ⚪")

        # Set engine thinking time
        time_input = input("Engine thinking time in seconds (1-10) [2]: ").strip()
        try:
            thinking_time = float(time_input)
            if 1 <= thinking_time <= 10:
                self.engine_thinking_time = thinking_time
        except:
            pass

        print(f"⏱️  Engine will think for {self.engine_thinking_time} seconds per move")
        print("\n🎮 Game starts! Type 'help' for commands, 'quit' to exit")

        # Main game loop
        game_running = True
        while game_running and not self.board.is_game_over():

            self.display_board()
            self.display_game_info()

            if self.board.turn == self.player_color:
                # Player's turn
                print(f"\n🎯 Your turn!")
                print(f"💡 Legal moves: {self.get_legal_moves_display()}")
                print(f"📊 Position: {self.evaluate_position()}")

                while True:
                    move_input = input("\nEnter your move (e.g., 'e2e4' or 'e4'): ").strip()

                    if move_input.lower() in ['quit', 'exit', 'q']:
                        game_running = False
                        break
                    elif move_input.lower() == 'help':
                        print("\n📖 Commands:")
                        print("  - Enter moves in UCI format (e2e4) or standard notation (e4)")
                        print("  - 'help' - Show this help")
                        print("  - 'quit' - Exit game")
                        print("  - 'eval' - Show position evaluation")
                        print("  - 'moves' - Show all legal moves")
                        continue
                    elif move_input.lower() == 'eval':
                        print(f"📊 {self.evaluate_position()}")
                        continue
                    elif move_input.lower() == 'moves':
                        legal_moves = [move.uci() for move in self.board.legal_moves]
                        print(f"📝 All legal moves: {', '.join(legal_moves)}")
                        continue

                    # Try to parse the move
                    move = self.parse_move(move_input)
                    if move:
                        # Make the move
                        self.board.push(move)
                        self.game_history.append({
                            'move': move.uci(),
                            'san': self.board.san(move),
                            'player': 'Human',
                            'fen': self.board.fen()
                        })
                        print(f"✅ You played: {move.uci()}")
                        break
                    else:
                        print("❌ Invalid move. Try again.")

            else:
                # Engine's turn
                print(f"\n🤖 Engine's turn...")

                engine_move = await self.get_engine_move()
                if engine_move:
                    self.board.push(engine_move)
                    self.game_history.append({
                        'move': engine_move.uci(),
                        'san': self.board.san(engine_move),
                        'player': 'Engine',
                        'fen': self.board.fen()
                    })
                    print(f"🤖 Engine played: {engine_move.uci()}")
                else:
                    print("❌ Engine could not find a move!")
                    game_running = False

        # Game over
        self.display_board()
        self.display_game_info()

        if self.board.is_game_over():
            print("\n🎊 Game Over!")

            result = self.board.result()
            if result == "1-0":
                print("⚪ White wins!")
            elif result == "0-1":
                print("⚫ Black wins!")
            else:
                print("🤝 Draw!")

            # Show game termination reason
            if self.board.is_checkmate():
                print("💀 Checkmate!")
            elif self.board.is_stalemate():
                print("🔒 Stalemate!")
            elif self.board.is_insufficient_material():
                print("📉 Insufficient material!")
            elif self.board.is_seventyfive_moves():
                print("📊 75-move rule!")
            elif self.board.is_fivefold_repetition():
                print("🔄 Fivefold repetition!")

        # Show game summary
        print(f"\n📝 Game Summary:")
        print(f"   Total moves: {len(self.game_history)}")
        print(f"   Game length: {len(self.game_history)} half-moves")

        # Save game
        save_game = input("\nSave game to PGN file? (y/n) [n]: ").strip().lower()
        if save_game.startswith('y'):
            self.save_game_pgn()

        print("\n🎮 Thanks for playing against Project Arceus!")

    def save_game_pgn(self):
        """Save the game in PGN format."""
        try:
            import datetime

            # Create PGN
            pgn_content = []
            pgn_content.append('[Event "Project Arceus Chess Game"]')
            pgn_content.append('[Site "Local Computer"]')
            pgn_content.append(f'[Date "{datetime.date.today().strftime("%Y.%m.%d")}"]')
            pgn_content.append('[Round "1"]')

            if self.player_color == chess.WHITE:
                pgn_content.append('[White "Human Player"]')
                pgn_content.append('[Black "Project Arceus Engine"]')
            else:
                pgn_content.append('[White "Project Arceus Engine"]')
                pgn_content.append('[Black "Human Player"]')

            pgn_content.append(f'[Result "{self.board.result()}"]')
            pgn_content.append('')

            # Add moves
            board_copy = chess.Board()
            move_text = []

            for i, move_data in enumerate(self.game_history):
                move = chess.Move.from_uci(move_data['move'])
                san = board_copy.san(move)

                if i % 2 == 0:  # White move
                    move_text.append(f"{i//2 + 1}. {san}")
                else:  # Black move
                    move_text.append(san)

                board_copy.push(move)

            pgn_content.append(' '.join(move_text))
            pgn_content.append(f" {self.board.result()}")

            # Save to file
            filename = f"arceus_game_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.pgn"
            with open(filename, 'w') as f:
                f.write('\n'.join(pgn_content))

            print(f"✅ Game saved to: {filename}")

        except Exception as e:
            print(f"❌ Could not save game: {e}")


async def main():
    """Main function."""
    if not CHESS_AVAILABLE:
        return

    game = ChessGameInterface()
    await game.play_game()


if __name__ == "__main__":
    asyncio.run(main())
