import chess
import chess.polyglot
import chess.syzygy
from typing import Optional, Tuple
from constants import PATHS

class DatabaseManager:
    def __init__(self):
        self.opening_book = None
        self.tablebase = None
        self.book_moves_played = 0
        self.max_book_moves = 20
        
    def init_databases(self):
        """Initialize opening book and tablebases"""
        try:
            self.opening_book = chess.polyglot.open_reader(PATHS['opening_book'])
            print("Opening book loaded successfully")
        except Exception as e:
            print(f"Error loading opening book: {e}")
            
        try:
            self.tablebase = chess.syzygy.open_tablebase(PATHS['tablebase'])
            print("Syzygy tablebases loaded successfully")
        except Exception as e:
            print(f"Error loading tablebases: {e}")
            
    def get_book_move(self, board: chess.Board) -> Optional[chess.Move]:
        """Get move from opening book"""
        if (self.opening_book and 
            self.book_moves_played < self.max_book_moves and 
            board.fullmove_number <= 20):
            try:
                entry = self.opening_book.weighted_choice(board)
                self.book_moves_played += 1
                return entry.move
            except IndexError:
                return None
        return None
        
    def get_tablebase_move(self, board: chess.Board) -> Tuple[Optional[chess.Move], Optional[int]]:
        """Get move from endgame tablebase"""
        if self.tablebase and chess.popcount(board.occupied) <= 7:
            try:
                # Get best move and WDL score
                wdl = self.tablebase.probe_wdl(board)
                dtz = self.tablebase.probe_dtz(board)
                
                # Find move that preserves best score
                best_move = None
                best_dtz = float('inf')
                
                for move in board.legal_moves:
                    board.push(move)
                    try:
                        score = -self.tablebase.probe_dtz(board)
                        if score < best_dtz:
                            best_dtz = score
                            best_move = move
                    except:
                        pass
                    board.pop()
                    
                return best_move, wdl
            except:
                return None, None
        return None, None 