import chess
import chess.pgn
from typing import Dict, List, Optional, Tuple
import numpy as np
from ciba_interface import CIBAInterface
from neural_eval import NeuralEvaluator
import threading
from dataclasses import dataclass
from collections import defaultdict

@dataclass
class AnalysisResult:
    score: float
    depth: int
    pv: List[chess.Move]
    best_moves: List[Tuple[chess.Move, float]]
    features: Dict[str, float]
    threats: List[Dict]
    tactical_motifs: List[str]
    positional_themes: List[str]
    improvement_suggestions: List[str]

class AdvancedAnalysis:
    def __init__(self, config: Dict = None):
        self.config = config or {
            'main_depth': 24,
            'tactical_depth': 16,
            'num_variations': 3,
            'min_threat_depth': 4,
            'use_neural': True
        }
        
        # Initialize engines
        self.main_engine = CIBAInterface({
            'threads': 4,
            'hash': 512
        })
        
        self.tactical_engine = CIBAInterface({
            'threads': 2,
            'hash': 256
        })
        
        if self.config['use_neural']:
            self.neural_eval = NeuralEvaluator()
            
        # Pattern recognition
        self.tactical_patterns = self._load_tactical_patterns()
        self.positional_patterns = self._load_positional_patterns()
        
    def analyze_position(self, position: chess.Board) -> AnalysisResult:
        """Perform comprehensive position analysis"""
        # Main search
        score, pv = self.main_engine.search(
            position,
            depth=self.config['main_depth']
        )
        
        # Alternative moves
        best_moves = self._find_alternative_moves(position)
        
        # Tactical analysis
        threats = self._analyze_threats(position)
        tactical_motifs = self._find_tactical_motifs(position)
        
        # Positional analysis
        features = self._extract_features(position)
        positional_themes = self._analyze_positional_themes(position, features)
        
        # Improvement suggestions
        suggestions = self._generate_suggestions(
            position,
            score,
            features,
            tactical_motifs,
            positional_themes
        )
        
        return AnalysisResult(
            score=score,
            depth=self.config['main_depth'],
            pv=pv,
            best_moves=best_moves,
            features=features,
            threats=threats,
            tactical_motifs=tactical_motifs,
            positional_themes=positional_themes,
            improvement_suggestions=suggestions
        )
        
    def _find_alternative_moves(self, position: chess.Board) -> List[Tuple[chess.Move, float]]:
        """Find and evaluate alternative moves"""
        moves = []
        
        # Search each legal move
        for move in position.legal_moves:
            position.push(move)
            score = -self.main_engine.evaluate_position(position)
            position.pop()
            moves.append((move, score))
            
        # Sort by score and return top N
        moves.sort(key=lambda x: x[1], reverse=True)
        return moves[:self.config['num_variations']]
        
    def _analyze_threats(self, position: chess.Board) -> List[Dict]:
        """Analyze tactical threats in position"""
        threats = []
        
        # Look for direct threats
        position.turn = not position.turn  # Switch side to move
        for move in position.legal_moves:
            position.push(move)
            score = self.tactical_engine.evaluate_position(position)
            
            # If move leads to significant advantage
            if score > 200:  # 2 pawns up
                threat = {
                    'move': move,
                    'score': score,
                    'type': self._classify_threat(position, move),
                    'defense': self._find_defense(position)
                }
                threats.append(threat)
            position.pop()
            
        position.turn = not position.turn  # Restore side to move
        return threats
        
    def _find_tactical_motifs(self, position: chess.Board) -> List[str]:
        """Identify tactical motifs in position"""
        motifs = []
        
        # Check for pins
        pins = self._find_pins(position)
        if pins:
            motifs.extend(f"Pin: {pin}" for pin in pins)
            
        # Check for forks
        forks = self._find_forks(position)
        if forks:
            motifs.extend(f"Fork: {fork}" for fork in forks)
            
        # Check for discovered attacks
        discoveries = self._find_discovered_attacks(position)
        if discoveries:
            motifs.extend(f"Discovery: {disc}" for disc in discoveries)
            
        return motifs
        
    def _extract_features(self, position: chess.Board) -> Dict[str, float]:
        """Extract positional features"""
        features = {}
        
        # Material
        features['material_balance'] = self._evaluate_material(position)
        
        # Piece activity
        features['piece_activity'] = self._evaluate_piece_activity(position)
        
        # Pawn structure
        pawn_features = self._analyze_pawn_structure(position)
        features.update(pawn_features)
        
        # King safety
        features['king_safety_white'] = self._evaluate_king_safety(position, chess.WHITE)
        features['king_safety_black'] = self._evaluate_king_safety(position, chess.BLACK)
        
        # Space and control
        features['space_advantage'] = self._evaluate_space(position)
        features['center_control'] = self._evaluate_center_control(position)
        
        return features
        
    def _analyze_positional_themes(self, position: chess.Board, features: Dict) -> List[str]:
        """Identify positional themes"""
        themes = []
        
        # Analyze pawn structure themes
        if features['isolated_pawns'] > 1:
            themes.append("Isolated Pawns Weakness")
        if features['passed_pawns'] > 0:
            themes.append("Passed Pawn Advantage")
            
        # Analyze piece placement
        if features['piece_activity'] > 0.5:
            themes.append("Active Pieces")
        elif features['piece_activity'] < -0.5:
            themes.append("Passive Pieces")
            
        # Analyze king safety
        if abs(features['king_safety_white'] - features['king_safety_black']) > 2:
            themes.append("King Safety Imbalance")
            
        # Analyze center control
        if abs(features['center_control']) > 0.5:
            themes.append("Center Domination")
            
        return themes
        
    def _generate_suggestions(self, position: chess.Board, score: float,
                            features: Dict, tactical_motifs: List[str],
                            positional_themes: List[str]) -> List[str]:
        """Generate improvement suggestions"""
        suggestions = []
        
        # Tactical suggestions
        if tactical_motifs:
            suggestions.append(f"Exploit tactical motifs: {', '.join(tactical_motifs)}")
            
        # Positional suggestions
        for theme in positional_themes:
            if theme == "Isolated Pawns Weakness":
                suggestions.append("Consider attacking isolated pawns")
            elif theme == "Passed Pawn Advantage":
                suggestions.append("Advance passed pawns with piece support")
                
        # Material-based suggestions
        if abs(features['material_balance']) > 1:
            if features['material_balance'] > 0:
                suggestions.append("Convert material advantage by simplifying")
            else:
                suggestions.append("Seek tactical complications to compensate material")
                
        return suggestions 