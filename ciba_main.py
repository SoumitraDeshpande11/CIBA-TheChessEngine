import chess
import time
from typing import Optional, Dict, Any, List, Tuple
from chess_engine import ChessEngine
from move_ordering import MoveOrdering
from time_management import TimeManager
from opening_book import OpeningBook
from constants import *

class CIBAMaster:
    """
    Main chess engine class that integrates all components
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.name = "CIBA² v1.0"
        self.author = "CIBA Development Team"

        # Configuration
        self.config = config or {}
        self.hash_size = self.config.get('hash', DEFAULT_HASH)
        self.threads = self.config.get('threads', DEFAULT_THREADS)

        # Initialize core components
        self.engine = ChessEngine()
        self.move_ordering = MoveOrdering()
        self.time_manager = TimeManager()
        self.opening_book = OpeningBook()

        # Search statistics
        self.nodes_searched = 0
        self.search_depth = 0
        self.best_move = None
        self.best_score = 0

        # Game state
        self.board = chess.Board()
        self.game_history = []

        # Debug flags
        self.debug = self.config.get('debug', False)

    def get_best_move(self, board: chess.Board, time_control: Dict[str, Any] = None) -> chess.Move:
        """
        Get best move in current position

        Args:
            board: Current chess position
            time_control: Time control parameters

        Returns:
            Best move found
        """
        if not board:
            return None

        # Set up time control
        if time_control is None:
            time_control = {'movetime': DEFAULT_MOVE_TIME * 1000}  # Convert to milliseconds

        # Start time management with board for adaptive allocation
        allocated_time = self.time_manager.start_search(time_control, board)

        # Check opening book first
        book_move = self.opening_book.get_book_move(board)
        if book_move:
            if self.debug:
                print(f"Opening book move: {book_move}")
            return book_move

        # Determine search depth
        max_depth = self.config.get('depth', 10)
        if time_control.get('depth'):
            max_depth = time_control['depth']

        # Perform search with adaptive time management
        best_move, best_score = self.search(board, max_depth, allocated_time)

        # Update statistics
        self.best_move = best_move
        self.best_score = best_score

        if self.debug:
            elapsed_time = self.time_manager.get_elapsed_time()
            game_phase = getattr(self.time_manager, 'game_phase', 'unknown')
            print(f"Search completed: {best_move} ({best_score}) in {elapsed_time:.3f}s [{game_phase}]")
            print(f"Nodes: {self.nodes_searched}, NPS: {self.nodes_searched/max(elapsed_time, 0.001):.0f}")

        return best_move

    def search(self, board: chess.Board, max_depth: int, time_limit: float) -> tuple:
        """
        Main search function with iterative deepening

        Args:
            board: Position to search
            max_depth: Maximum search depth
            time_limit: Time limit for search

        Returns:
            (best_move, best_score) tuple
        """
        self.nodes_searched = 0
        best_move = None
        best_score = 0

        # Iterative deepening
        for depth in range(1, max_depth + 1):
            # Check time limit
            if self.time_manager.should_stop_search(depth, self.nodes_searched, best_move):
                break

            # Search at current depth
            try:
                move, score = self.engine.search(board, depth, time_limit)

                if move:
                    best_move = move
                    best_score = score
                    self.search_depth = depth

                # Update node count
                self.nodes_searched = self.engine.nodes_searched

                if self.debug:
                    elapsed = self.time_manager.get_elapsed_time()
                    nps = self.nodes_searched / max(elapsed, 0.001)
                    print(f"Depth {depth}: {move} ({score}) - {self.nodes_searched} nodes - {nps:.0f} NPS")

            except Exception as e:
                if self.debug:
                    print(f"Search error at depth {depth}: {e}")
                break

        return best_move, best_score

    def evaluate_position(self, board: chess.Board) -> float:
        """Evaluate a chess position"""
        return self.engine.evaluate_position(board)

    def make_move(self, board: chess.Board, move: chess.Move) -> bool:
        """
        Make a move on the board

        Args:
            board: Chess board
            move: Move to make

        Returns:
            True if move was legal and made
        """
        if move in board.legal_moves:
            board.push(move)
            self.game_history.append(move)
            return True
        return False

    def undo_move(self, board: chess.Board) -> bool:
        """
        Undo the last move

        Args:
            board: Chess board

        Returns:
            True if move was undone
        """
        if board.move_stack:
            move = board.pop()
            if self.game_history and self.game_history[-1] == move:
                self.game_history.pop()
            return True
        return False

    def new_game(self):
        """Start a new game"""
        self.board = chess.Board()
        self.game_history.clear()
        self.nodes_searched = 0
        self.search_depth = 0
        self.best_move = None
        self.best_score = 0

        # Clear engine caches
        self.engine.transposition_table.clear()
        self.move_ordering.clear_history()
        self.time_manager.reset_for_new_game()

        # Don't clear opening book - it should persist

    def set_position(self, fen: str = None, moves: list = None):
        """
        Set board position

        Args:
            fen: FEN string for position
            moves: List of moves to apply
        """
        if fen:
            self.board = chess.Board(fen)
        else:
            self.board = chess.Board()

        if moves:
            for move_str in moves:
                try:
                    move = chess.Move.from_uci(move_str)
                    if move in self.board.legal_moves:
                        self.board.push(move)
                        self.game_history.append(move)
                except:
                    if self.debug:
                        print(f"Invalid move: {move_str}")

    def get_engine_info(self) -> Dict[str, Any]:
        """Get engine information"""
        return {
            'name': self.name,
            'author': self.author,
            'version': '1.0',
            'nodes': self.nodes_searched,
            'depth': self.search_depth,
            'best_move': str(self.best_move) if self.best_move else None,
            'score': self.best_score,
            'time': self.time_manager.get_elapsed_time(),
            'nps': self.nodes_searched / max(self.time_manager.get_elapsed_time(), 0.001),
            'hash_size': self.hash_size,
            'threads': self.threads,
            'game_phase': getattr(self.time_manager, 'game_phase', 'unknown'),
            'time_allocated': getattr(self.time_manager, 'allocated_time', 0.0)
        }

    def get_analysis(self, board: chess.Board, depth: int = 10) -> Dict[str, Any]:
        """
        Get position analysis

        Args:
            board: Position to analyze
            depth: Search depth

        Returns:
            Analysis dictionary
        """
        # Quick evaluation
        static_eval = self.evaluate_position(board)

        # Search for best move with depth limit
        time_control = {'depth': depth, 'movetime': 5000}  # 5 second limit for analysis
        best_move = self.get_best_move(board, time_control)

        # Generate analysis
        analysis = {
            'static_eval': static_eval,
            'best_move': str(best_move) if best_move else None,
            'score': self.best_score,
            'depth': self.search_depth,
            'nodes': self.nodes_searched,
            'time': self.time_manager.get_elapsed_time(),
            'legal_moves': len(list(board.legal_moves)),
            'material_balance': static_eval,
            'book_move': str(self.opening_book.get_book_move(board)) if self.opening_book.get_book_move(board) else None,
            'game_phase': getattr(self.time_manager, 'game_phase', 'unknown'),
            'position_complexity': getattr(self.time_manager, 'position_complexity_cache', {}).get(board.fen(), 0.5)
        }

        return analysis

    def perft(self, board: chess.Board, depth: int) -> int:
        """
        Performance test (count leaf nodes)

        Args:
            board: Starting position
            depth: Search depth

        Returns:
            Number of leaf nodes
        """
        if depth == 0:
            return 1

        nodes = 0
        for move in board.legal_moves:
            board.push(move)
            nodes += self.perft(board, depth - 1)
            board.pop()

        return nodes

    def bench(self, positions: list = None, depth: int = 10) -> Dict[str, float]:
        """
        Benchmark engine performance

        Args:
            positions: List of FEN positions to test
            depth: Search depth

        Returns:
            Benchmark results
        """
        if positions is None:
            # Default benchmark positions
            positions = [
                "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",  # Starting position
                "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",  # Complex middlegame
                "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1",  # Endgame
            ]

        total_nodes = 0
        total_time = 0
        results = []

        for i, fen in enumerate(positions):
            board = chess.Board(fen)
            start_time = time.time()

            time_control = {'depth': depth}
            move = self.get_best_move(board, time_control)

            elapsed = time.time() - start_time
            nodes = self.nodes_searched
            nps = nodes / max(elapsed, 0.001)

            total_nodes += nodes
            total_time += elapsed

            results.append({
                'position': i + 1,
                'fen': fen,
                'best_move': str(move) if move else None,
                'nodes': nodes,
                'time': elapsed,
                'nps': nps
            })

        return {
            'positions': results,
            'total_nodes': total_nodes,
            'total_time': total_time,
            'average_nps': total_nodes / max(total_time, 0.001)
        }

    def load_model(self, path: str):
        """Load pretrained NNUE model (placeholder)"""
        print(f"Model loading not yet implemented: {path}")

    def _print_info(self, depth: int, score: float, best_move: chess.Move):
        """Print search information"""
        print(f"info depth {depth} score cp {int(score*100)} nodes {self.nodes_searched} "
              f"bestmove {best_move}")

    def learn_from_game(self, game_moves: List[Tuple[chess.Board, chess.Move]], game_result: float):
        """Learn from completed game"""
        # Update opening book
        self.opening_book.learn_from_game(game_moves, game_result)

        # Update move ordering history
        for board, move in game_moves:
            self.move_ordering.update_history(board, move, 1, game_result > 0.5)

        if self.debug:
            print(f"Learning from game result: {game_result}")

if __name__ == "__main__":
    # Example usage
    ciba = CIBAMaster()
    board = chess.Board()

    move_count = 0
    while not board.is_game_over() and move_count < 5:  # Play 5 moves
        time_control = {'movetime': 1000}  # 1 second per move
        move = ciba.get_best_move(board, time_control)
        if move:
            print(f"Move {move_count + 1}: {move}")
            board.push(move)
            move_count += 1
            print(board)
            print()
        else:
            break
