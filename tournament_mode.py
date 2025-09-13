import chess
import chess.pgn
import time
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import json
import threading
from pathlib import Path
from ciba_interface import CIBAInterface

class TournamentManager:
    def __init__(self, config: Dict = None):
        self.config = config or {
            'time_control': {
                'initial_time': 300,  # 5 minutes
                'increment': 3,       # 3 seconds
                'moves_to_go': 40     # Moves until next time control
            },
            'engine_options': {
                'threads': 4,
                'hash': 1024,
                'use_book': True
            },
            'tournament_type': 'round_robin',
            'games_per_match': 2,  # Each engine plays both colors
            'adjudication': {
                'draw_moves': 50,     # Moves without progress
                'draw_score': 10,     # Centipawns
                'resign_score': 1000  # Centipawns
            }
        }
        
        # Initialize CIBA
        self.engine = CIBAInterface(self.config['engine_options'])
        
        # Tournament state
        self.current_match = None
        self.results = []
        self.tournament_log = []
        
    def run_tournament(self, opponents: List[str], output_dir: str):
        """Run a complete tournament"""
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        # Initialize tournament
        self.tournament_start = datetime.now()
        self.tournament_log.append(f"Tournament started at {self.tournament_start}")
        
        # Create pairings
        pairings = self._generate_pairings(opponents)
        
        # Play all matches
        for white, black in pairings:
            match_result = self._play_match(white, black)
            self.results.append(match_result)
            
            # Save results after each match
            self._save_tournament_state(output_dir)
            
        # Generate tournament report
        self._generate_report(output_dir)
        
    def _play_match(self, white_engine: str, black_engine: str) -> Dict:
        """Play a match between two engines"""
        match_results = {
            'white': white_engine,
            'black': black_engine,
            'games': [],
            'score': 0,  # From CIBA's perspective
            'time_usage': {'white': 0, 'black': 0}
        }
        
        for game_num in range(self.config['games_per_match']):
            # Setup game
            game = chess.pgn.Game()
            game.headers["Event"] = "CIBA Tournament"
            game.headers["White"] = white_engine
            game.headers["Black"] = black_engine
            game.headers["Round"] = str(len(self.results) + 1)
            game.headers["Date"] = datetime.now().strftime("%Y.%m.%d")
            
            # Initialize clocks
            time_left = {
                chess.WHITE: self.config['time_control']['initial_time'],
                chess.BLACK: self.config['time_control']['initial_time']
            }
            
            board = chess.Board()
            node = game
            
            # Play game
            while not board.is_game_over():
                start_time = time.time()
                
                # Get move from appropriate engine
                if board.turn == chess.WHITE:
                    if white_engine == "CIBA":
                        move = self.engine.get_best_move(
                            board,
                            time_left=time_left[chess.WHITE],
                            increment=self.config['time_control']['increment']
                        )
                    else:
                        move = self._get_opponent_move(white_engine, board)
                else:
                    if black_engine == "CIBA":
                        move = self.engine.get_best_move(
                            board,
                            time_left=time_left[chess.BLACK],
                            increment=self.config['time_control']['increment']
                        )
                    else:
                        move = self._get_opponent_move(black_engine, board)
                        
                # Update time control
                elapsed = time.time() - start_time
                time_left[board.turn] -= elapsed
                time_left[board.turn] += self.config['time_control']['increment']
                
                # Check for time forfeit
                if time_left[board.turn] <= 0:
                    game.headers["Result"] = "0-1" if board.turn == chess.WHITE else "1-0"
                    break
                    
                # Make move
                board.push(move)
                node = node.add_variation(move)
                
                # Check adjudication conditions
                if self._should_adjudicate(board):
                    game.headers["Result"] = self._get_adjudication_result(board)
                    break
                    
            # Store game result
            result = game.headers["Result"]
            match_results['games'].append({
                'pgn': str(game),
                'result': result,
                'time_usage': {
                    'white': self.config['time_control']['initial_time'] - time_left[chess.WHITE],
                    'black': self.config['time_control']['initial_time'] - time_left[chess.BLACK]
                }
            })
            
            # Update match score
            if white_engine == "CIBA":
                match_results['score'] += self._result_to_score(result)
            else:
                match_results['score'] += 1 - self._result_to_score(result)
                
        return match_results
        
    def _generate_pairings(self, opponents: List[str]) -> List[Tuple[str, str]]:
        """Generate tournament pairings"""
        pairings = []
        
        if self.config['tournament_type'] == 'round_robin':
            for opponent in opponents:
                # Each engine plays both colors against each opponent
                pairings.append(("CIBA", opponent))
                pairings.append((opponent, "CIBA"))
                
        return pairings
        
    def _should_adjudicate(self, board: chess.Board) -> bool:
        """Check if position should be adjudicated"""
        # Draw by insufficient material
        if board.is_insufficient_material():
            return True
            
        # Draw by repetition
        if board.is_repetition(3):
            return True
            
        # Draw by fifty-move rule
        if board.halfmove_clock >= self.config['adjudication']['draw_moves']:
            return True
            
        # Draw by evaluation
        eval_score = self.engine.evaluate_position(board)
        if abs(eval_score) <= self.config['adjudication']['draw_score']:
            return True
            
        # Resignation
        if abs(eval_score) >= self.config['adjudication']['resign_score']:
            return True
            
        return False
        
    def _save_tournament_state(self, output_dir: str):
        """Save current tournament state"""
        state = {
            'config': self.config,
            'results': self.results,
            'log': self.tournament_log,
            'timestamp': datetime.now().isoformat()
        }
        
        with open(f"{output_dir}/tournament_state.json", 'w') as f:
            json.dump(state, f, indent=4)
            
    def _generate_report(self, output_dir: str):
        """Generate tournament report"""
        report = {
            'tournament_info': {
                'start_time': self.tournament_start.isoformat(),
                'end_time': datetime.now().isoformat(),
                'config': self.config
            },
            'results': self._calculate_standings(),
            'performance': self._calculate_performance(),
            'games': self.results
        }
        
        with open(f"{output_dir}/tournament_report.json", 'w') as f:
            json.dump(report, f, indent=4)
            
        # Generate HTML report
        self._generate_html_report(report, output_dir) 