import chess.pgn
import chess
import json
import numpy as np
from typing import Dict, List, Optional, Tuple
from collections import defaultdict
import pandas as pd
from datetime import datetime
from database_manager import DatabaseManager
from analysis_engine import AdvancedAnalysis
from pathlib import Path

class OpponentAnalyzer:
    def __init__(self):
        self.opponent_data = {}
        self.opening_preferences = defaultdict(lambda: defaultdict(int))
        self.piece_placement_stats = defaultdict(lambda: defaultdict(list))
        self.tactical_patterns = defaultdict(lambda: defaultdict(int))
        self.time_management = defaultdict(list)
        
    def analyze_games(self, pgn_file: str, opponent_name: str):
        """Analyze games of a specific opponent"""
        games = self._load_games(pgn_file, opponent_name)
        
        # Initialize opponent profile
        if opponent_name not in self.opponent_data:
            self.opponent_data[opponent_name] = {
                'total_games': 0,
                'white_games': 0,
                'black_games': 0,
                'win_rate': 0.0,
                'average_game_length': 0,
                'preferred_openings': {},
                'piece_placement_heatmaps': {},
                'tactical_preferences': {},
                'time_usage_pattern': {},
                'endgame_technique': {},
                'recent_form': []
            }
            
        # Analyze each game
        for game in games:
            self._analyze_single_game(game, opponent_name)
            
        # Update statistics
        self._update_statistics(opponent_name)
        
    def get_preparation(self, opponent_name: str, color: chess.Color) -> Dict:
        """Get preparation recommendations against opponent"""
        if opponent_name not in self.opponent_data:
            return None
            
        prep = {
            'recommended_openings': self._get_opening_recommendations(opponent_name, color),
            'tactical_opportunities': self._get_tactical_recommendations(opponent_name),
            'time_management': self._get_time_recommendations(opponent_name),
            'critical_positions': self._get_critical_positions(opponent_name),
            'endgame_approach': self._get_endgame_recommendations(opponent_name)
        }
        
        return prep
        
    def _analyze_single_game(self, game: chess.pgn.Game, opponent_name: str):
        """Analyze a single game"""
        board = game.board()
        moves = list(game.mainline_moves())
        opponent_color = chess.BLACK if game.headers["White"] == opponent_name else chess.WHITE
        
        # Opening analysis
        opening_moves = moves[:20]
        self._analyze_opening(opening_moves, opponent_name, opponent_color)
        
        # Piece placement analysis
        for move in moves:
            board.push(move)
            if board.turn == opponent_color:
                self._analyze_piece_placement(board, opponent_name)
                
        # Tactical patterns
        self._analyze_tactics(moves, opponent_name, opponent_color)
        
        # Time management
        if 'TimeControl' in game.headers:
            self._analyze_time_usage(game, opponent_name)
            
    def _analyze_opening(self, moves: List[chess.Move], opponent: str, color: chess.Color):
        """Analyze opening preferences"""
        board = chess.Board()
        for i, move in enumerate(moves):
            if i < 10 and board.turn == color:
                eco_position = self._get_eco_position(board)
                self.opening_preferences[opponent][eco_position] += 1
            board.push(move)
            
    def _analyze_piece_placement(self, board: chess.Board, opponent: str):
        """Analyze typical piece placements"""
        for piece_type in chess.PIECE_TYPES:
            squares = board.pieces(piece_type, board.turn)
            for square in squares:
                self.piece_placement_stats[opponent][piece_type].append(square)
                
    def _analyze_tactics(self, moves: List[chess.Move], opponent: str, color: chess.Color):
        """Analyze tactical patterns"""
        board = chess.Board()
        for move in moves:
            if board.turn == color:
                # Check tactical themes
                if board.is_capture(move):
                    self.tactical_patterns[opponent]['captures'] += 1
                if board.gives_check(move):
                    self.tactical_patterns[opponent]['checks'] += 1
                if self._is_sacrifice(board, move):
                    self.tactical_patterns[opponent]['sacrifices'] += 1
            board.push(move)
            
    def _get_opening_recommendations(self, opponent: str, color: chess.Color) -> List[str]:
        """Get opening recommendations based on opponent's weaknesses"""
        opponent_openings = self.opening_preferences[opponent]
        
        # Find openings where opponent performs poorly
        weak_openings = []
        for eco, count in opponent_openings.items():
            win_rate = self.opponent_data[opponent]['opening_stats'][eco]['win_rate']
            if win_rate < 0.4:  # Less than 40% win rate
                weak_openings.append((eco, win_rate))
                
        # Sort by frequency and win rate
        weak_openings.sort(key=lambda x: (opponent_openings[x[0]], x[1]))
        
        return [eco for eco, _ in weak_openings[:5]]
        
    def _get_tactical_recommendations(self, opponent: str) -> Dict:
        """Get tactical recommendations"""
        patterns = self.tactical_patterns[opponent]
        total_moves = sum(patterns.values())
        
        return {
            'aggressive_play': patterns['checks'] / total_moves > 0.1,
            'positional_play': patterns['captures'] / total_moves < 0.05,
            'tactical_weaknesses': self._find_tactical_weaknesses(opponent)
        }
        
    def _get_time_recommendations(self, opponent: str) -> Dict:
        """Get time management recommendations"""
        time_patterns = self.time_management[opponent]
        
        return {
            'pressure_in_time_trouble': np.mean(time_patterns) < 30,
            'early_time_usage': np.percentile(time_patterns, 25),
            'critical_time_points': self._find_critical_time_points(opponent)
        }
        
    def save_analysis(self, filename: str):
        """Save analysis to file"""
        with open(filename, 'w') as f:
            json.dump(self.opponent_data, f, indent=4)
            
    def load_analysis(self, filename: str):
        """Load analysis from file"""
        with open(filename, 'r') as f:
            self.opponent_data = json.load(f) 

class TournamentPreparation:
    def __init__(self, config: Dict = None):
        self.config = config or {
            'min_games': 20,          # Minimum games to analyze
            'recent_games': 50,       # Number of recent games to consider
            'opening_depth': 15,      # Moves to analyze for opening prep
            'analysis_depth': 24,     # Depth for position analysis
            'critical_threshold': 0.5  # Threshold for critical positions
        }
        
        self.db_manager = DatabaseManager()
        self.analyzer = AdvancedAnalysis()
        
    def prepare_for_opponent(self, opponent_name: str, color: chess.Color) -> Dict:
        """Generate comprehensive opponent preparation"""
        # Get opponent's games
        opponent_games = self._get_opponent_games(opponent_name)
        
        # Analyze playing style
        style_analysis = self._analyze_playing_style(opponent_games)
        
        # Opening preparation
        opening_prep = self._prepare_openings(opponent_games, color)
        
        # Tactical patterns
        tactical_analysis = self._analyze_tactical_patterns(opponent_games)
        
        # Endgame tendencies
        endgame_analysis = self._analyze_endgame_patterns(opponent_games)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            style_analysis,
            opening_prep,
            tactical_analysis,
            endgame_analysis,
            color
        )
        
        return {
            'opponent': opponent_name,
            'color': 'white' if color else 'black',
            'style_analysis': style_analysis,
            'opening_preparation': opening_prep,
            'tactical_analysis': tactical_analysis,
            'endgame_analysis': endgame_analysis,
            'recommendations': recommendations
        }
        
    def _analyze_playing_style(self, games: List[chess.pgn.Game]) -> Dict:
        """Analyze opponent's playing style"""
        style_stats = {
            'aggression_score': 0.0,
            'positional_score': 0.0,
            'tactical_score': 0.0,
            'time_management': {
                'early_game': [],
                'middle_game': [],
                'endgame': []
            },
            'piece_preferences': defaultdict(int),
            'pawn_structure_choices': defaultdict(int)
        }
        
        for game in games:
            board = game.board()
            moves = list(game.mainline_moves())
            
            # Analyze each position
            for i, move in enumerate(moves):
                # Phase detection
                phase = self._get_game_phase(board)
                
                # Update statistics
                if board.is_capture(move):
                    style_stats['tactical_score'] += 1
                if board.gives_check(move):
                    style_stats['aggression_score'] += 1
                    
                # Piece movement patterns
                piece = board.piece_at(move.from_square)
                if piece:
                    style_stats['piece_preferences'][piece.piece_type] += 1
                    
                # Time management
                if 'clk' in game.headers:
                    time_used = self._parse_time(game.headers['clk'])
                    style_stats['time_management'][phase].append(time_used)
                    
                board.push(move)
                
        return self._normalize_style_stats(style_stats)
        
    def _prepare_openings(self, games: List[chess.pgn.Game], color: chess.Color) -> Dict:
        """Prepare opening recommendations"""
        opening_stats = defaultdict(lambda: {
            'frequency': 0,
            'win_rate': 0.0,
            'lines': defaultdict(int),
            'critical_positions': []
        })
        
        for game in games:
            eco = game.headers.get('ECO', '')
            opening = game.headers.get('Opening', '')
            
            # Track opening choices
            if color == chess.WHITE:
                if game.headers['White'] == opponent_name:
                    self._analyze_opening(game, opening_stats[eco])
            else:
                if game.headers['Black'] == opponent_name:
                    self._analyze_opening(game, opening_stats[eco])
                    
        # Generate recommendations
        recommendations = self._generate_opening_recommendations(
            opening_stats,
            color
        )
        
        return {
            'statistics': dict(opening_stats),
            'recommendations': recommendations
        }
        
    def _analyze_tactical_patterns(self, games: List[chess.pgn.Game]) -> Dict:
        """Analyze tactical patterns and weaknesses"""
        patterns = {
            'sacrifices': [],
            'combinations': [],
            'mistakes': [],
            'time_trouble': [],
            'piece_coordination': defaultdict(list)
        }
        
        for game in games:
            board = game.board()
            moves = list(game.mainline_moves())
            
            for i, move in enumerate(moves):
                # Analyze position before move
                analysis = self.analyzer.analyze_position(board)
                
                # Check for tactical themes
                if self._is_sacrifice(board, move):
                    patterns['sacrifices'].append({
                        'fen': board.fen(),
                        'move': str(move),
                        'evaluation': analysis.score
                    })
                    
                # Check for mistakes
                if analysis.score > 100 and i > 10:  # Skip opening
                    patterns['mistakes'].append({
                        'fen': board.fen(),
                        'move': str(move),
                        'evaluation': analysis.score
                    })
                    
                board.push(move)
                
        return patterns
        
    def _generate_recommendations(self, style_analysis: Dict,
                                opening_prep: Dict,
                                tactical_analysis: Dict,
                                endgame_analysis: Dict,
                                color: chess.Color) -> List[str]:
        """Generate strategic recommendations"""
        recommendations = []
        
        # Style-based recommendations
        if style_analysis['aggression_score'] > 0.7:
            recommendations.append(
                "Opponent plays aggressively. Prepare solid positions with "
                "counterattacking chances."
            )
            
        if style_analysis['positional_score'] > 0.7:
            recommendations.append(
                "Opponent prefers positional play. Look for tactical complications "
                "and dynamic positions."
            )
            
        # Opening recommendations
        best_openings = opening_prep['recommendations'][:3]
        recommendations.append(
            f"Recommended openings: {', '.join(best_openings)}"
        )
        
        # Tactical recommendations
        if tactical_analysis['mistakes']:
            common_mistakes = self._analyze_mistake_patterns(
                tactical_analysis['mistakes']
            )
            recommendations.append(
                f"Common tactical weaknesses: {', '.join(common_mistakes)}"
            )
            
        # Time management
        time_stats = style_analysis['time_management']
        if np.mean(time_stats['endgame']) < 30:
            recommendations.append(
                "Opponent tends to get in time trouble in endgames. "
                "Maintain complex positions until time pressure."
            )
            
        return recommendations
        
    def save_preparation(self, prep_data: Dict, output_dir: str):
        """Save preparation analysis"""
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Save main analysis
        with open(output_dir / 'preparation.json', 'w') as f:
            json.dump(prep_data, f, indent=4)
            
        # Save visualizations
        self._save_preparation_visuals(prep_data, output_dir)