from typing import Dict, List
import chess
from datetime import datetime
from ciba_main import CIBAMaster
from analysis_manager import AnalysisManager

class GUIInterface:
    def __init__(self):
        self.engine = CIBAMaster()
        self.analysis_manager = AnalysisManager()
        self.position_cache = {}
        self.current_analysis = None
        self.analyzing = False
        
    def analyze_position(self, fen: str, depth: int = 20) -> Dict:
        """Analyze position and return detailed analysis"""
        try:
            # Check cache first
            cache_key = f"{fen}_{depth}"
            if cache_key in self.position_cache:
                return self.position_cache[cache_key]
            
            board = chess.Board(fen)
            self.analyzing = True
            
            analysis = self.analysis_manager.analyze_position(
                board,
                depth=depth,
                multipv=3  # Multiple principal variations
            )
            
            # Format the analysis result
            result = {
                'best_move': str(analysis.best_move) if analysis.best_move else None,
                'score': self._format_score(analysis.score),
                'pv_lines': [
                    {
                        'moves': [str(m) for m in line],
                        'score': self._format_score(scores[i])
                    }
                    for i, (line, scores) in enumerate(zip(analysis.pv_lines, analysis.pv_scores))
                ],
                'threats': analysis.threats,
                'positional_assessment': analysis.positional_themes,
                'tactical_motifs': analysis.tactical_motifs,
                'depth': analysis.depth,
                'nodes': analysis.nodes,
                'time': analysis.time_ms,
                'nps': analysis.nodes / (analysis.time_ms / 1000) if analysis.time_ms > 0 else 0
            }
            
            # Cache the result
            self.position_cache[cache_key] = result
            self.current_analysis = result
            self.analyzing = False
            
            return result
            
        except Exception as e:
            self.analyzing = False
            raise Exception(f"Analysis failed: {str(e)}")
    
    def stop_analysis(self):
        """Stop ongoing analysis"""
        if self.analyzing:
            self.analysis_manager.stop_analysis()
            self.analyzing = False
    
    def get_current_analysis(self) -> Dict:
        """Get the most recent analysis result"""
        return self.current_analysis
    
    def clear_cache(self):
        """Clear the position cache"""
        self.position_cache.clear()
    
    def _format_score(self, score) -> Dict:
        """Format evaluation score"""
        if hasattr(score, 'mate'):
            return {
                'type': 'mate',
                'moves': score.mate(),
                'value': None
            }
        else:
            return {
                'type': 'cp',
                'moves': None,
                'value': float(score) / 100
            }
    
    def get_engine_stats(self) -> Dict:
        """Get current engine statistics"""
        return {
            'nodes_searched': self.engine.nodes_searched,
            'hash_full': self.engine.hash_full(),
            'nps': self.engine.get_nps(),
            'time': datetime.now().strftime('%H:%M:%S')
        }
    
    def set_option(self, name: str, value: any):
        """Set engine option"""
        self.engine.set_option(name, value)
    
    def get_available_options(self) -> List[Dict]:
        """Get list of available engine options"""
        return [
            {
                'name': 'Hash',
                'type': 'spin',
                'default': 64,
                'min': 1,
                'max': 32768
            },
            {
                'name': 'Threads',
                'type': 'spin',
                'default': 1,
                'min': 1,
                'max': 512
            },
            {
                'name': 'MultiPV',
                'type': 'spin',
                'default': 1,
                'min': 1,
                'max': 500
            },
            {
                'name': 'UseNNUE',
                'type': 'check',
                'default': True
            }
        ] 