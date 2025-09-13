import chess
import chess.pgn
from typing import Optional, Dict, List, Tuple
from ciba_engine import CIBAEngine
from ciba_parallel import ParallelSearchManager
from ciba_database import DatabaseManager
from ciba_uci import UCIEngine

class CIBAInterface:
    def __init__(self, config: Optional[Dict] = None):
        """Initialize CIBA interface with optional configuration"""
        self.engine = CIBAEngine()
        self.parallel_manager = ParallelSearchManager(self.engine)
        self.database_manager = DatabaseManager()
        self.uci_handler = UCIEngine()
        
        # Default configuration
        self.config = {
            'threads': 4,
            'hash_size': 128,  # MB
            'use_nnue': True,
            'book_enabled': True,
            'tablebase_path': None,
            'log_file': None
        }
        
        if config:
            self.config.update(config)
            
        self._initialize_components()
        
    def _initialize_components(self):
        """Initialize engine components with current configuration"""
        # Set up engine parameters
        self.engine.set_option("Threads", self.config['threads'])
        self.engine.set_option("Hash", self.config['hash_size'])
        self.engine.set_option("Use NNUE", self.config['use_nnue'])
        
        # Initialize databases if paths provided
        if self.config['tablebase_path']:
            self.database_manager.init_tablebases(self.config['tablebase_path'])
            
    def get_best_move(self, fen: str, time_limit: int = 1000) -> str:
        """Get best move for given position with time limit in milliseconds"""
        board = chess.Board(fen)
        move = self.engine.get_best_move(board, time_limit)
        return move.uci() if move else None
        
    def analyze_position(self, fen: str, depth: int = 20) -> List[Dict]:
        """Analyze position to given depth, return list of candidate moves"""
        board = chess.Board(fen)
        return self.engine.analyze_position(board, depth)
        
    def get_position_evaluation(self, fen: str) -> float:
        """Get static evaluation of position"""
        board = chess.Board(fen)
        return self.engine.evaluate_position(board)
        
    def play_game(self, opponent_fen: Optional[str] = None) -> List[str]:
        """Play a complete game, optionally starting from given position"""
        board = chess.Board(opponent_fen) if opponent_fen else chess.Board()
        moves = []
        
        while not board.is_game_over():
            move = self.get_best_move(board.fen())
            if not move:
                break
            board.push(chess.Move.from_uci(move))
            moves.append(move)
            
        return moves
        
    def train_from_pgn(self, pgn_file: str):
        """Train engine from PGN game collection"""
        with open(pgn_file) as f:
            while True:
                game = chess.pgn.read_game(f)
                if game is None:
                    break
                self.engine.learn_from_game(game)
                
    def get_engine_stats(self) -> Dict:
        """Get current engine statistics"""
        return {
            'nodes_searched': self.engine.nodes_searched,
            'tb_hits': self.engine.tablebase_hits,
            'hash_full': self.engine.hash_full(),
            'nps': self.engine.get_nps()
        }
        
    def reset_engine(self):
        """Reset engine to initial state"""
        self.engine.clear_hash()
        self.engine.reset_counters()
        self._initialize_components()
        
    def __del__(self):
        """Cleanup on deletion"""
        if hasattr(self, 'engine'):
            self.engine.quit()
