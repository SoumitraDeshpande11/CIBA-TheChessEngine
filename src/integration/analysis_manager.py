import chess
import chess.pgn
import chess.engine
import json
import time
from typing import Dict, List, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass
from integration_manager import IntegrationManager

@dataclass
class AnalysisConfig:
    """Analysis configuration"""
    depth: int = 20              # Maximum analysis depth
    multi_pv: int = 3           # Number of variations to analyze
    min_time: float = 1.0       # Minimum time per position in seconds
    max_time: float = 30.0      # Maximum time per position in seconds
    nodes_limit: int = 1000000  # Maximum nodes per position
    
    # Annotation thresholds
    blunder_threshold: float = -3.0    # Centipawns
    mistake_threshold: float = -1.5
    inaccuracy_threshold: float = -0.8
    
    # Output options
    save_analysis: bool = True
    annotate_pgn: bool = True

@dataclass
class AnalysisResult:
    """Analysis result for a position"""
    fen: str
    depth: int
    score: float
    principal_variation: List[str]
    nodes: int
    time: float
    multipv: List[Dict]  # Alternative lines
    is_mate: bool = False
    mate_in: Optional[int] = None

class AnalysisManager:
    """Manages detailed chess analysis"""
    
    def __init__(self, config: AnalysisConfig):
        self.config = config
        self.manager = IntegrationManager()
        self.manager.initialize_components()
    
    def analyze_position(self, board: chess.Board) -> AnalysisResult:
        """Analyze a single position"""
        # Get analysis from engine
        analysis = self.manager.analyze_position(
            board,
            multi_pv=self.config.multi_pv
        )
        
        # Extract main line and alternatives
        main_line = analysis[0]
        alternatives = analysis[1:] if len(analysis) > 1 else []
        
        # Convert to result format
        result = AnalysisResult(
            fen=board.fen(),
            depth=main_line['depth'],
            score=main_line['score'],
            principal_variation=main_line['pv'],
            nodes=main_line.get('nodes', 0),
            time=main_line.get('time', 0),
            multipv=[{
                'score': line['score'],
                'pv': line['pv'],
                'depth': line['depth']
            } for line in alternatives]
        )
        
        # Check for mate
        if isinstance(main_line['score'], chess.engine.Mate):
            result.is_mate = True
            result.mate_in = main_line['score'].moves
        
        return result
    
    def analyze_game(self, pgn_file: str) -> List[Dict]:
        """Analyze entire game from PGN"""
        game_analysis = []
        
        # Load game
        with open(pgn_file) as f:
            game = chess.pgn.read_game(f)
        
        if not game:
            return []
        
        # Initialize board
        board = game.board()
        node = game
        
        # Analyze each position
        while node.variations:
            move = node.variations[0].move
            position_before = board.fen()
            
            # Analyze position
            analysis_before = self.analyze_position(board)
            
            # Make move
            board.push(move)
            analysis_after = self.analyze_position(board)
            
            # Calculate evaluation change
            eval_change = analysis_after.score - analysis_before.score
            
            # Determine move assessment
            assessment = self._assess_move(eval_change)
            
            # Record analysis
            position_analysis = {
                'fen': position_before,
                'move': move.uci(),
                'eval_before': analysis_before.score,
                'eval_after': analysis_after.score,
                'eval_change': eval_change,
                'assessment': assessment,
                'best_line': analysis_before.principal_variation,
                'alternatives': analysis_before.multipv,
                'depth': analysis_before.depth,
                'nodes': analysis_before.nodes,
                'time': analysis_before.time
            }
            
            game_analysis.append(position_analysis)
            node = node.variations[0]
        
        # Save analysis if configured
        if self.config.save_analysis:
            self._save_analysis(game_analysis, pgn_file)
        
        # Create annotated PGN if configured
        if self.config.annotate_pgn:
            self._create_annotated_pgn(game, game_analysis)
        
        return game_analysis
    
    def _assess_move(self, eval_change: float) -> str:
        """Assess move quality based on evaluation change"""
        if eval_change <= self.config.blunder_threshold:
            return "blunder"
        elif eval_change <= self.config.mistake_threshold:
            return "mistake"
        elif eval_change <= self.config.inaccuracy_threshold:
            return "inaccuracy"
        elif eval_change >= 0.5:
            return "good"
        else:
            return "neutral"
    
    def _save_analysis(self, analysis: List[Dict], pgn_file: str):
        """Save analysis results to JSON"""
        output_file = Path(pgn_file).with_suffix('.analysis.json')
        with open(output_file, 'w') as f:
            json.dump(analysis, f, indent=2)
    
    def _create_annotated_pgn(self, game: chess.pgn.Game, 
                             analysis: List[Dict]):
        """Create annotated PGN with analysis"""
        # Copy original game
        annotated_game = game.copy()
        node = annotated_game
        
        # Add analysis headers
        annotated_game.headers["Annotator"] = "CIBA Engine"
        annotated_game.headers["AnalysisDepth"] = str(self.config.depth)
        
        # Add annotations for each move
        for pos_analysis in analysis:
            if not node.variations:
                break
                
            move_node = node.variations[0]
            assessment = pos_analysis['assessment']
            eval_change = pos_analysis['eval_change']
            
            # Add NAG (Numeric Annotation Glyph)
            if assessment == "blunder":
                move_node.nags.add(chess.pgn.NAG_BLUNDER)
            elif assessment == "mistake":
                move_node.nags.add(chess.pgn.NAG_MISTAKE)
            elif assessment == "inaccuracy":
                move_node.nags.add(chess.pgn.NAG_DUBIOUS_MOVE)
            elif assessment == "good":
                move_node.nags.add(chess.pgn.NAG_GOOD_MOVE)
            
            # Add comment with analysis
            comment = f"{assessment.title()}, eval: {pos_analysis['eval_after']:.2f}"
            if len(pos_analysis['alternatives']) > 0:
                best_line = pos_analysis['alternatives'][0]
                comment += f"\nBest was {best_line['pv'][0]}"
            
            move_node.comment = comment
            
            # Add alternative lines
            for variation in pos_analysis['alternatives'][:2]:  # Top 2 alternatives
                var_node = node.add_variation(
                    chess.Move.from_uci(variation['pv'][0])
                )
                var_node.comment = f"Eval: {variation['score']:.2f}"
            
            node = move_node
        
        # Save annotated PGN
        output_file = Path(game.headers["Site"]).with_suffix('.annotated.pgn')
        with open(output_file, 'w') as f:
            print(annotated_game, file=f)
    
    def cleanup(self):
        """Cleanup resources"""
        self.manager.cleanup()

def main():
    # Example analysis
    config = AnalysisConfig(
        depth=20,
        multi_pv=3,
        min_time=1.0,
        max_time=30.0
    )
    
    manager = AnalysisManager(config)
    
    # Analyze a position
    board = chess.Board()
    result = manager.analyze_position(board)
    
    print("\nPosition Analysis:")
    print(f"Depth: {result.depth}")
    print(f"Score: {result.score}")
    print("Best line:", " ".join(result.principal_variation))
    
    if result.multipv:
        print("\nAlternative lines:")
        for i, line in enumerate(result.multipv, 1):
            print(f"{i}.", " ".join(line['pv']))
    
    manager.cleanup()

if __name__ == '__main__':
    main() 