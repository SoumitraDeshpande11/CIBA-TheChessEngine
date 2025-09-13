import chess
import chess.pgn
import chess.polyglot
from typing import Dict, List, Tuple, Optional
import numpy as np
from collections import defaultdict
import json
from pathlib import Path
import threading
from concurrent.futures import ThreadPoolExecutor
from ciba_interface import CIBAInterface

class OpeningBookGenerator:
    def __init__(self, config: Dict = None):
        self.config = config or {
            'min_games': 10,          # Minimum games for position inclusion
            'min_score': 0.45,        # Minimum win rate for inclusion
            'max_depth': 30,          # Maximum move depth
            'eval_depth': 20,         # Depth for position evaluation
            'num_threads': 4,         # Number of analysis threads
            'learning_rate': 0.1,     # Rate of weight updates
            'memory_size': 1000000    # Maximum positions to store
        }
        
        # Initialize engine for analysis
        self.engine = CIBAInterface({
            'threads': 1,  # Single thread per worker
            'hash': 128
        })
        
        # Book storage
        self.positions = defaultdict(lambda: {
            'moves': defaultdict(lambda: {
                'weight': 1.0,
                'wins': 0,
                'draws': 0,
                'losses': 0,
                'eval': 0.0
            }),
            'total_games': 0
        })
        
        # Thread safety
        self.lock = threading.Lock()
        
    def generate_book(self, 
                     pgn_files: List[str], 
                     output_file: str,
                     analyze: bool = True):
        """Generate opening book from PGN files"""
        # Process games
        with ThreadPoolExecutor(max_workers=self.config['num_threads']) as executor:
            for pgn_file in pgn_files:
                games = self._load_games(pgn_file)
                futures = []
                
                for game in games:
                    futures.append(
                        executor.submit(self._process_game, game, analyze)
                    )
                    
                # Wait for batch completion
                for future in futures:
                    future.result()
                    
        # Prune and optimize book
        self._optimize_book()
        
        # Save book
        self._save_book(output_file)
        
    def _process_game(self, game: chess.pgn.Game, analyze: bool):
        """Process a single game"""
        board = game.board()
        result = self._parse_result(game.headers["Result"])
        
        moves = list(game.mainline_moves())
        for i, move in enumerate(moves):
            if i >= self.config['max_depth']:
                break
                
            # Get position key
            key = chess.polyglot.zobrist_hash(board)
            
            with self.lock:
                # Update statistics
                self.positions[key]['total_games'] += 1
                move_stats = self.positions[key]['moves'][move]
                
                if result == 1.0:
                    move_stats['wins'] += 1
                elif result == 0.0:
                    move_stats['losses'] += 1
                else:
                    move_stats['draws'] += 1
                    
                # Analyze position if requested
                if analyze and move_stats['eval'] == 0.0:
                    eval_score = self.engine.evaluate_position(board)
                    move_stats['eval'] = eval_score
                    
            board.push(move)
            
    def _optimize_book(self):
        """Optimize and prune book positions"""
        keys_to_remove = []
        
        for key, data in self.positions.items():
            # Remove positions with too few games
            if data['total_games'] < self.config['min_games']:
                keys_to_remove.append(key)
                continue
                
            moves_to_remove = []
            for move, stats in data['moves'].items():
                total_games = stats['wins'] + stats['draws'] + stats['losses']
                if total_games == 0:
                    moves_to_remove.append(move)
                    continue
                    
                # Calculate win rate
                win_rate = (stats['wins'] + 0.5 * stats['draws']) / total_games
                
                # Remove moves with poor performance
                if win_rate < self.config['min_score']:
                    moves_to_remove.append(move)
                    continue
                    
                # Update move weights
                stats['weight'] = self._calculate_move_weight(stats)
                
            # Remove bad moves
            for move in moves_to_remove:
                del data['moves'][move]
                
            # Remove positions with no legal moves
            if not data['moves']:
                keys_to_remove.append(key)
                
        # Remove bad positions
        for key in keys_to_remove:
            del self.positions[key]
            
        # Limit book size
        if len(self.positions) > self.config['memory_size']:
            self._prune_to_size(self.config['memory_size'])
            
    def _calculate_move_weight(self, stats: Dict) -> float:
        """Calculate move weight based on performance"""
        total_games = stats['wins'] + stats['draws'] + stats['losses']
        win_rate = (stats['wins'] + 0.5 * stats['draws']) / total_games
        
        # Combine win rate and evaluation
        weight = win_rate
        if stats['eval'] != 0:
            eval_factor = 1.0 + np.tanh(stats['eval'] / 100.0)
            weight *= eval_factor
            
        return weight
        
    def _prune_to_size(self, target_size: int):
        """Prune book to target size"""
        # Calculate position scores
        position_scores = []
        for key, data in self.positions.items():
            score = 0
            for stats in data['moves'].values():
                score += stats['weight'] * (stats['wins'] + stats['draws'] + stats['losses'])
            position_scores.append((key, score))
            
        # Sort by score and keep best positions
        position_scores.sort(key=lambda x: x[1], reverse=True)
        keys_to_keep = {key for key, _ in position_scores[:target_size]}
        
        # Remove excess positions
        self.positions = {
            key: data for key, data in self.positions.items()
            if key in keys_to_keep
        }
        
    def _save_book(self, output_file: str):
        """Save book to file"""
        book_data = {
            'config': self.config,
            'positions': {
                str(key): {
                    'moves': {
                        str(move): stats
                        for move, stats in data['moves'].items()
                    },
                    'total_games': data['total_games']
                }
                for key, data in self.positions.items()
            }
        }
        
        with open(output_file, 'w') as f:
            json.dump(book_data, f, indent=4) 