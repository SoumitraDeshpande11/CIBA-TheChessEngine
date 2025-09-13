import chess
import chess.pgn
from typing import Dict, List, Optional, Generator, Tuple
import sqlite3
import json
from pathlib import Path
import threading
from concurrent.futures import ThreadPoolExecutor
from tqdm import tqdm

class DatabaseManager:
    def __init__(self, db_path: str = "data/games.db"):
        self.db_path = db_path
        self.lock = threading.Lock()
        
        # Ensure database directory exists
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize database
        self._init_database()
        
    def _init_database(self):
        """Initialize database schema"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Games table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS games (
                    id INTEGER PRIMARY KEY,
                    white TEXT,
                    black TEXT,
                    result TEXT,
                    eco TEXT,
                    event TEXT,
                    date TEXT,
                    white_elo INTEGER,
                    black_elo INTEGER,
                    pgn TEXT,
                    moves TEXT,
                    positions TEXT
                )
            """)
            
            # Positions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS positions (
                    hash TEXT PRIMARY KEY,
                    fen TEXT,
                    eval REAL,
                    frequency INTEGER,
                    white_wins INTEGER,
                    draws INTEGER,
                    black_wins INTEGER,
                    avg_elo INTEGER
                )
            """)
            
            # Create indexes
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_eco ON games(eco)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_white ON games(white)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_black ON games(black)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_elo ON games(white_elo, black_elo)")
            
            conn.commit()
            
    def import_pgn(self, pgn_file: str, batch_size: int = 1000):
        """Import games from PGN file"""
        games = []
        positions = defaultdict(lambda: {
            'frequency': 0,
            'white_wins': 0,
            'draws': 0,
            'black_wins': 0,
            'total_elo': 0,
            'count_elo': 0
        })
        
        # Read games
        with open(pgn_file) as f:
            while True:
                game = chess.pgn.read_game(f)
                if game is None:
                    break
                    
                # Process game
                game_data = self._process_game(game)
                games.append(game_data)
                
                # Process positions
                self._process_positions(game, positions)
                
                # Insert batch
                if len(games) >= batch_size:
                    self._insert_batch(games, positions)
                    games = []
                    positions.clear()
                    
        # Insert remaining games
        if games:
            self._insert_batch(games, positions)
            
    def _process_game(self, game: chess.pgn.Game) -> Dict:
        """Extract relevant information from game"""
        return {
            'white': game.headers.get('White', 'Unknown'),
            'black': game.headers.get('Black', 'Unknown'),
            'result': game.headers.get('Result', '*'),
            'eco': game.headers.get('ECO', ''),
            'event': game.headers.get('Event', ''),
            'date': game.headers.get('Date', ''),
            'white_elo': int(game.headers.get('WhiteElo', '0')),
            'black_elo': int(game.headers.get('BlackElo', '0')),
            'pgn': str(game),
            'moves': [str(move) for move in game.mainline_moves()],
            'positions': []  # Will be filled with position hashes
        }
        
    def _process_positions(self, game: chess.pgn.Game, positions: Dict):
        """Process all positions in a game"""
        board = game.board()
        result = self._parse_result(game.headers.get('Result', '*'))
        avg_elo = (int(game.headers.get('WhiteElo', '0')) + 
                  int(game.headers.get('BlackElo', '0'))) // 2
        
        for move in game.mainline_moves():
            hash_key = chess.polyglot.zobrist_hash(board)
            fen = board.fen()
            
            pos_data = positions[hash_key]
            pos_data['frequency'] += 1
            pos_data['fen'] = fen
            
            if result == 1:
                pos_data['white_wins'] += 1
            elif result == 0:
                pos_data['black_wins'] += 1
            else:
                pos_data['draws'] += 1
                
            if avg_elo > 0:
                pos_data['total_elo'] += avg_elo
                pos_data['count_elo'] += 1
                
            board.push(move)
            
    def _insert_batch(self, games: List[Dict], positions: Dict):
        """Insert batch of games and positions"""
        with self.lock, sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Insert games
            cursor.executemany("""
                INSERT INTO games (
                    white, black, result, eco, event, date,
                    white_elo, black_elo, pgn, moves, positions
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, [(
                game['white'], game['black'], game['result'],
                game['eco'], game['event'], game['date'],
                game['white_elo'], game['black_elo'], game['pgn'],
                json.dumps(game['moves']), json.dumps(game['positions'])
            ) for game in games])
            
            # Update positions
            for hash_key, data in positions.items():
                avg_elo = (data['total_elo'] // data['count_elo'] 
                          if data['count_elo'] > 0 else 0)
                          
                cursor.execute("""
                    INSERT OR REPLACE INTO positions (
                        hash, fen, frequency, white_wins,
                        draws, black_wins, avg_elo
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    str(hash_key), data['fen'], data['frequency'],
                    data['white_wins'], data['draws'], data['black_wins'],
                    avg_elo
                ))
                
            conn.commit()
            
    def query_position(self, position: chess.Board) -> Dict:
        """Query database for position statistics"""
        hash_key = chess.polyglot.zobrist_hash(position)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM positions WHERE hash = ?
            """, (str(hash_key),))
            
            row = cursor.fetchone()
            if row:
                return {
                    'frequency': row[3],
                    'white_wins': row[4],
                    'draws': row[5],
                    'black_wins': row[6],
                    'avg_elo': row[7]
                }
            return None
            
    def find_similar_games(self, position: chess.Board, limit: int = 10) -> List[Dict]:
        """Find games with similar positions"""
        hash_key = chess.polyglot.zobrist_hash(position)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT g.* FROM games g
                WHERE g.positions LIKE ?
                ORDER BY (g.white_elo + g.black_elo) / 2 DESC
                LIMIT ?
            """, (f'%{str(hash_key)}%', limit))
            
            return [self._row_to_game(row) for row in cursor.fetchall()]
            
    @staticmethod
    def _parse_result(result: str) -> float:
        """Convert PGN result to numerical value"""
        if result == "1-0":
            return 1.0
        elif result == "0-1":
            return 0.0
        return 0.5 