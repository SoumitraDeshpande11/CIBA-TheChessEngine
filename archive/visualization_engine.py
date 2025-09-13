import chess
import chess.svg
from typing import Dict, List, Optional, Tuple
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import cairosvg
from io import BytesIO
from PIL import Image
import networkx as nx
import json
from datetime import datetime

class VisualizationEngine:
    def __init__(self, config: Dict = None):
        self.config = config or {
            'board_size': 400,
            'arrow_opacity': 0.6,
            'heatmap_alpha': 0.4,
            'max_variations': 5,
            'tree_depth': 4
        }
        
        # Color schemes
        self.colors = {
            'positive': '#4CAF50',
            'negative': '#F44336',
            'neutral': '#9E9E9E',
            'highlight': '#FFC107'
        }
        
    def create_position_analysis(self, board: chess.Board, analysis: Dict, output_path: str):
        """Create comprehensive position analysis visualization"""
        fig = plt.figure(figsize=(15, 10))
        
        # 1. Board with arrows showing best moves
        ax1 = plt.subplot2grid((2, 3), (0, 0))
        self._draw_board_with_arrows(board, analysis['best_moves'], ax1)
        
        # 2. Evaluation bar
        ax2 = plt.subplot2grid((2, 3), (0, 1))
        self._draw_evaluation_bar(analysis['score'], ax2)
        
        # 3. Piece activity heatmap
        ax3 = plt.subplot2grid((2, 3), (0, 2))
        self._draw_piece_activity(analysis['features']['piece_activity'], ax3)
        
        # 4. Principal variation tree
        ax4 = plt.subplot2grid((2, 3), (1, 0), colspan=2)
        self._draw_variation_tree(analysis['pv'], ax4)
        
        # 5. Position features radar chart
        ax5 = plt.subplot2grid((2, 3), (1, 2))
        self._draw_feature_radar(analysis['features'], ax5)
        
        plt.tight_layout()
        plt.savefig(output_path)
        plt.close()
        
    def create_game_summary(self, game: chess.pgn.Game, analysis: List[Dict], output_path: str):
        """Create game summary visualization"""
        fig = plt.figure(figsize=(15, 12))
        
        # 1. Evaluation graph
        ax1 = plt.subplot2grid((3, 2), (0, 0), colspan=2)
        self._draw_evaluation_graph([a['score'] for a in analysis], ax1)
        
        # 2. Time usage
        ax2 = plt.subplot2grid((3, 2), (1, 0))
        self._draw_time_usage(game, ax2)
        
        # 3. Critical moments
        ax3 = plt.subplot2grid((3, 2), (1, 1))
        self._draw_critical_moments(analysis, ax3)
        
        # 4. Opening explorer
        ax4 = plt.subplot2grid((3, 2), (2, 0))
        self._draw_opening_explorer(game, ax4)
        
        # 5. Material balance
        ax5 = plt.subplot2grid((3, 2), (2, 1))
        self._draw_material_balance(analysis, ax5)
        
        plt.savefig(output_path)
        plt.close()
        
    def _draw_board_with_arrows(self, board: chess.Board, moves: List[Tuple[chess.Move, float]], ax):
        """Draw chess board with move arrows"""
        board_svg = chess.svg.board(
            board,
            size=self.config['board_size'],
            arrows=[(m.from_square, m.to_square) for m, _ in moves],
            colors={
                'arrow': self.colors['positive']
            }
        )
        
        # Convert SVG to PNG
        png_data = cairosvg.svg2png(bytestring=board_svg.encode('utf-8'))
        img = Image.open(BytesIO(png_data))
        
        ax.imshow(img)
        ax.axis('off')
        
    def _draw_evaluation_bar(self, score: float, ax):
        """Draw vertical evaluation bar"""
        score = np.clip(score / 100, -5, 5)  # Clip to ±5 pawns
        height = (score + 5) / 10  # Normalize to [0, 1]
        
        ax.bar([0], [height], color=self.colors['positive'])
        ax.bar([0], [1-height], bottom=[height], color=self.colors['negative'])
        
        ax.set_ylim(0, 1)
        ax.set_xlim(-0.5, 0.5)
        ax.axis('off')
        
    def _draw_piece_activity(self, activity: Dict[str, List[float]], ax):
        """Draw piece activity heatmap"""
        data = np.zeros((8, 8))
        for piece, squares in activity.items():
            for square, value in enumerate(squares):
                rank, file = square // 8, square % 8
                data[rank][file] = value
                
        sns.heatmap(data, ax=ax, cmap='RdYlGn', center=0)
        ax.set_title('Piece Activity')
        
    def _draw_variation_tree(self, variations: List[List[chess.Move]], ax):
        """Draw principal variation tree"""
        G = nx.DiGraph()
        
        def add_variation(moves, parent=None):
            for i, move in enumerate(moves):
                node = f"{move}_{i}"
                G.add_node(node, move=str(move))
                if parent:
                    G.add_edge(parent, node)
                parent = node
                
        for var in variations[:self.config['max_variations']]:
            add_variation(var[:self.config['tree_depth']])
            
        pos = nx.spring_layout(G)
        nx.draw(G, pos, ax=ax, with_labels=True, node_color='lightblue')
        
    def _draw_feature_radar(self, features: Dict[str, float], ax):
        """Draw radar chart of position features"""
        categories = list(features.keys())
        values = [features[k] for k in categories]
        
        angles = np.linspace(0, 2*np.pi, len(categories), endpoint=False)
        values = np.concatenate((values, [values[0]]))
        angles = np.concatenate((angles, [angles[0]]))
        
        ax.plot(angles, values)
        ax.fill(angles, values, alpha=0.25)
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(categories)
        
    def _draw_evaluation_graph(self, scores: List[float], ax):
        """Draw evaluation graph over the game"""
        moves = range(len(scores))
        ax.plot(moves, scores, color=self.colors['positive'])
        ax.axhline(y=0, color=self.colors['neutral'], linestyle='--')
        ax.set_title('Evaluation Over Time')
        ax.set_xlabel('Move Number')
        ax.set_ylabel('Evaluation (centipawns)')
        
    def save_visualization(self, data: Dict, output_dir: str):
        """Save all visualizations"""
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Save position analysis
        self.create_position_analysis(
            data['board'],
            data['analysis'],
            output_dir / 'position_analysis.png'
        )
        
        # Save game summary if available
        if 'game' in data:
            self.create_game_summary(
                data['game'],
                data['game_analysis'],
                output_dir / 'game_summary.png'
            )
            
        # Save metadata
        with open(output_dir / 'visualization_data.json', 'w') as f:
            json.dump({
                'config': self.config,
                'timestamp': datetime.now().isoformat(),
                'data_summary': {
                    'position': str(data['board'].fen()),
                    'analysis_depth': data['analysis'].get('depth', 0),
                    'features': list(data['analysis']['features'].keys())
                }
            }, f, indent=4) 