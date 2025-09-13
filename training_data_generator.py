#!/usr/bin/env python3
"""
🧠 PROJECT ARCEUS - TRAINING DATA GENERATOR
Generate high-quality training data for neural networks

This module creates training positions and evaluations for:
- NNUE (Efficiently Updatable Neural Networks)
- Leela-style ResNet networks
- Position evaluation networks
- Tactical pattern recognition

Data Sources:
- Master games (PGN files)
- Self-play games
- Tactical puzzles
- Endgame positions
- Engine analysis

Author: Project Arceus Team
Phase: 7.5 - Neural Training Data Generation
"""

import chess
import chess.pgn
import chess.engine
import numpy as np
import random
import json
import os
import time
import multiprocessing
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from dataclasses import dataclass, asdict
from typing import List, Dict, Tuple, Optional, Generator, Any
from pathlib import Path
import sqlite3
# Progress tracking without external dependencies
import logging

# Import our engine components
from ciba_main import CIBAMaster
from chess_engine import ChessEngine
from houdini_tactics import HoudiniTactics

@dataclass
class TrainingPosition:
    """Single training position with evaluation"""
    fen: str
    evaluation: float
    game_result: float  # 1.0 = white win, 0.5 = draw, 0.0 = black win
    move_number: int
    source: str  # 'master_game', 'self_play', 'tactical', 'endgame'
    best_move: Optional[str] = None
    depth: int = 0
    nodes: int = 0
    time_ms: int = 0
    tactical_motifs: List[str] = None
    phase: str = 'middlegame'  # 'opening', 'middlegame', 'endgame'

    def __post_init__(self):
        if self.tactical_motifs is None:
            self.tactical_motifs = []

class TrainingDataGenerator:
    """Generate training data for neural networks"""

    def __init__(self, config: Dict = None):
        # Merge provided config with defaults
        self.config = self._default_config()
        if config:
            self.config.update(config)

        # Initialize engine for analysis
        self.engine = CIBAMaster()
        self.tactics = HoudiniTactics()

        # Setup database
        self.db_path = self.config['output_dir'] / 'training_data.db'
        self._setup_database()

        # Setup logging
        self._setup_logging()

        # Statistics
        self.stats = {
            'positions_generated': 0,
            'master_games_processed': 0,
            'self_play_games': 0,
            'tactical_positions': 0,
            'endgame_positions': 0,
            'total_time': 0.0
        }

    def _default_config(self) -> Dict:
        """Default configuration for data generation"""
        return {
            'output_dir': Path('training_data'),
            'max_positions': 1000000,  # 1M positions
            'positions_per_game': 10,  # Extract N positions per game
            'min_game_length': 20,     # Minimum moves in game
            'max_game_length': 200,    # Maximum moves in game
            'evaluation_depth': 8,     # Search depth for evaluations
            'evaluation_time': 1.0,    # Max time per evaluation
            'workers': multiprocessing.cpu_count(),
            'batch_size': 1000,
            'game_sources': {
                'master_games': 0.6,   # 60% from master games
                'self_play': 0.2,      # 20% from self-play
                'tactical': 0.1,       # 10% tactical positions
                'endgame': 0.1         # 10% endgame positions
            },
            'evaluation_ranges': {
                'opening': (-2.0, 2.0),      # Opening eval range
                'middlegame': (-5.0, 5.0),   # Middlegame eval range
                'endgame': (-10.0, 10.0)     # Endgame eval range
            },
            'quality_filters': {
                'min_depth': 6,
                'max_eval': 10.0,
                'filter_blunders': True,
                'filter_book_moves': True
            }
        }

    def _setup_database(self):
        """Setup SQLite database for training data"""
        self.config['output_dir'].mkdir(parents=True, exist_ok=True)

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS training_positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fen TEXT NOT NULL,
                evaluation REAL NOT NULL,
                game_result REAL NOT NULL,
                move_number INTEGER,
                source TEXT,
                best_move TEXT,
                depth INTEGER,
                nodes INTEGER,
                time_ms INTEGER,
                tactical_motifs TEXT,
                phase TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_fen ON training_positions(fen);
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_source ON training_positions(source);
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_evaluation ON training_positions(evaluation);
        ''')

        conn.commit()
        conn.close()

    def _setup_logging(self):
        """Setup logging for data generation"""
        log_file = self.config['output_dir'] / 'training_generation.log'

        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )

        self.logger = logging.getLogger(__name__)

    def generate_training_data(self, pgn_files: List[str] = None):
        """Main entry point for training data generation"""
        self.logger.info("🧠 Starting training data generation...")
        start_time = time.time()

        target_positions = self.config['max_positions']
        source_config = self.config['game_sources']

        # Calculate target positions per source
        targets = {
            source: int(target_positions * ratio)
            for source, ratio in source_config.items()
        }

        self.logger.info(f"Target positions: {targets}")

        # Generate data from different sources
        if targets['master_games'] > 0 and pgn_files:
            self.logger.info("📚 Generating data from master games...")
            self._generate_from_master_games(pgn_files, targets['master_games'])

        if targets['self_play'] > 0:
            self.logger.info("🎮 Generating data from self-play...")
            self._generate_from_self_play(targets['self_play'])

        if targets['tactical'] > 0:
            self.logger.info("⚔️ Generating tactical positions...")
            self._generate_tactical_positions(targets['tactical'])

        if targets['endgame'] > 0:
            self.logger.info("🏁 Generating endgame positions...")
            self._generate_endgame_positions(targets['endgame'])

        # Export training data
        self._export_training_data()

        elapsed = time.time() - start_time
        self.stats['total_time'] = elapsed

        self.logger.info(f"✅ Training data generation completed in {elapsed:.1f}s")
        self._print_statistics()

    def _generate_from_master_games(self, pgn_files: List[str], target_positions: int):
        """Generate training data from master games"""
        positions_generated = 0
        games_processed = 0

        for pgn_file in pgn_files:
            if positions_generated >= target_positions:
                break

            self.logger.info(f"Processing PGN file: {pgn_file}")

            try:
                with open(pgn_file, 'r') as f:
                    while positions_generated < target_positions:
                        game = chess.pgn.read_game(f)
                        if game is None:
                            break

                        # Process game
                        game_positions = self._extract_positions_from_game(game)

                        if game_positions:
                            self._save_positions(game_positions)
                            positions_generated += len(game_positions)
                            games_processed += 1

                            if games_processed % 100 == 0:
                                self.logger.info(f"Processed {games_processed} games, {positions_generated} positions")

            except Exception as e:
                self.logger.error(f"Error processing {pgn_file}: {e}")

        self.stats['master_games_processed'] = games_processed
        self.logger.info(f"Generated {positions_generated} positions from {games_processed} master games")

    def _extract_positions_from_game(self, game) -> List[TrainingPosition]:
        """Extract training positions from a single game"""
        positions = []

        # Get game result
        result_str = game.headers.get('Result', '*')
        if result_str == '1-0':
            game_result = 1.0
        elif result_str == '0-1':
            game_result = 0.0
        elif result_str == '1/2-1/2':
            game_result = 0.5
        else:
            return positions  # Skip unfinished games

        # Get game length
        board = game.board()
        moves = list(game.mainline_moves())

        if len(moves) < self.config['min_game_length'] or len(moves) > self.config['max_game_length']:
            return positions

        # Extract positions at regular intervals
        positions_per_game = self.config['positions_per_game']
        interval = max(1, len(moves) // positions_per_game)

        for i, move in enumerate(moves):
            if i % interval == 0 and len(positions) < positions_per_game:
                # Analyze position before move
                position = self._analyze_position(
                    board, game_result, i + 1, 'master_game'
                )

                if position and self._is_valid_position(position):
                    positions.append(position)

            board.push(move)

        return positions

    def _generate_from_self_play(self, target_positions: int):
        """Generate training data from self-play games"""
        positions_generated = 0
        games_played = 0

        while positions_generated < target_positions:
            # Play self-play game
            game_positions = self._play_self_play_game()

            if game_positions:
                self._save_positions(game_positions)
                positions_generated += len(game_positions)
                games_played += 1

                if games_played % 10 == 0:
                    self.logger.info(f"Self-play: {games_played} games, {positions_generated} positions")

        self.stats['self_play_games'] = games_played
        self.logger.info(f"Generated {positions_generated} positions from {games_played} self-play games")

    def _play_self_play_game(self) -> List[TrainingPosition]:
        """Play a single self-play game and extract positions"""
        positions = []
        board = chess.Board()
        move_count = 0

        # Play game
        while not board.is_game_over() and move_count < 100:
            # Get engine move
            time_control = {'movetime': 500}  # 0.5 seconds per move
            move = self.engine.get_best_move(board, time_control)

            if not move or move not in board.legal_moves:
                break

            # Analyze position before move
            if move_count % 3 == 0:  # Extract every 3rd position
                position = self._analyze_position(
                    board, 0.5, move_count + 1, 'self_play'  # Default to draw
                )

                if position and self._is_valid_position(position):
                    positions.append(position)

            board.push(move)
            move_count += 1

        # Determine actual game result
        if board.is_checkmate():
            game_result = 0.0 if board.turn else 1.0
        else:
            game_result = 0.5  # Draw

        # Update game results
        for position in positions:
            position.game_result = game_result

        return positions

    def _generate_tactical_positions(self, target_positions: int):
        """Generate tactical training positions"""
        positions_generated = 0

        # Generate random tactical positions
        while positions_generated < target_positions:
            position = self._create_tactical_position()

            if position and self._is_valid_position(position):
                self._save_positions([position])
                positions_generated += 1

                if positions_generated % 100 == 0:
                    self.logger.info(f"Tactical positions: {positions_generated}")

        self.stats['tactical_positions'] = positions_generated
        self.logger.info(f"Generated {positions_generated} tactical positions")

    def _create_tactical_position(self) -> Optional[TrainingPosition]:
        """Create a tactical position with known motifs"""
        # Start with a random middlegame position
        board = self._generate_random_position('middlegame')

        if not board:
            return None

        # Analyze for tactical motifs
        motifs = self.tactics.analyze_tactical_motifs(board)

        if not motifs:
            return None

        # Analyze position
        position = self._analyze_position(
            board, 0.5, random.randint(10, 40), 'tactical'
        )

        if position:
            position.tactical_motifs = [motif.name for motif in motifs]

        return position

    def _generate_endgame_positions(self, target_positions: int):
        """Generate endgame training positions"""
        positions_generated = 0

        while positions_generated < target_positions:
            position = self._create_endgame_position()

            if position and self._is_valid_position(position):
                self._save_positions([position])
                positions_generated += 1

                if positions_generated % 100 == 0:
                    self.logger.info(f"Endgame positions: {positions_generated}")

        self.stats['endgame_positions'] = positions_generated
        self.logger.info(f"Generated {positions_generated} endgame positions")

    def _create_endgame_position(self) -> Optional[TrainingPosition]:
        """Create an endgame position"""
        board = self._generate_random_position('endgame')

        if not board:
            return None

        return self._analyze_position(
            board, 0.5, random.randint(40, 80), 'endgame'
        )

    def _analyze_position(self, board: chess.Board, game_result: float,
                         move_number: int, source: str) -> Optional[TrainingPosition]:
        """Analyze a position and create training data"""
        try:
            # Get engine evaluation
            start_time = time.time()

            time_control = {
                'depth': self.config['evaluation_depth'],
                'movetime': int(self.config['evaluation_time'] * 1000)
            }

            best_move = self.engine.get_best_move(board, time_control)
            engine_info = self.engine.get_engine_info()

            elapsed_ms = int((time.time() - start_time) * 1000)

            # Get evaluation
            evaluation = engine_info.get('score', 0) / 100.0  # Convert centipawns to pawns

            # Determine game phase
            phase = self._determine_game_phase(board)

            # Create position
            position = TrainingPosition(
                fen=board.fen(),
                evaluation=evaluation,
                game_result=game_result,
                move_number=move_number,
                source=source,
                best_move=str(best_move) if best_move else None,
                depth=engine_info.get('depth', 0),
                nodes=engine_info.get('nodes', 0),
                time_ms=elapsed_ms,
                phase=phase
            )

            return position

        except Exception as e:
            self.logger.error(f"Error analyzing position: {e}")
            return None

    def _determine_game_phase(self, board: chess.Board) -> str:
        """Determine game phase (opening, middlegame, endgame)"""
        piece_count = len(board.piece_map())

        if piece_count >= 28:
            return 'opening'
        elif piece_count <= 12:
            return 'endgame'
        else:
            return 'middlegame'

    def _is_valid_position(self, position: TrainingPosition) -> bool:
        """Check if position meets quality criteria"""
        config = self.config['quality_filters']

        # Check depth
        if position.depth < config['min_depth']:
            return False

        # Check evaluation range
        if abs(position.evaluation) > config['max_eval']:
            return False

        # Check for valid FEN
        try:
            chess.Board(position.fen)
        except:
            return False

        return True

    def _generate_random_position(self, phase: str) -> Optional[chess.Board]:
        """Generate a random position for given phase"""
        board = chess.Board()

        if phase == 'opening':
            # Play 5-10 random moves
            moves = random.randint(5, 10)
        elif phase == 'middlegame':
            # Play 15-30 random moves
            moves = random.randint(15, 30)
        else:  # endgame
            # Play 40-60 random moves
            moves = random.randint(40, 60)

        try:
            for _ in range(moves):
                legal_moves = list(board.legal_moves)
                if not legal_moves or board.is_game_over():
                    break

                # Weighted random move selection (prefer captures and checks)
                weighted_moves = []
                for move in legal_moves:
                    weight = 1
                    if board.is_capture(move):
                        weight = 3
                    if board.gives_check(move):
                        weight = 2
                    weighted_moves.extend([move] * weight)

                move = random.choice(weighted_moves)
                board.push(move)

            return board if not board.is_game_over() else None

        except:
            return None

    def _save_positions(self, positions: List[TrainingPosition]):
        """Save positions to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        for position in positions:
            cursor.execute('''
                INSERT INTO training_positions
                (fen, evaluation, game_result, move_number, source, best_move,
                 depth, nodes, time_ms, tactical_motifs, phase)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                position.fen,
                position.evaluation,
                position.game_result,
                position.move_number,
                position.source,
                position.best_move,
                position.depth,
                position.nodes,
                position.time_ms,
                json.dumps(position.tactical_motifs),
                position.phase
            ))

        conn.commit()
        conn.close()

        self.stats['positions_generated'] += len(positions)

    def _export_training_data(self):
        """Export training data in various formats"""
        self.logger.info("📤 Exporting training data...")

        # Export as JSON
        self._export_json()

        # Export as NPZ (NumPy format)
        self._export_numpy()

        # Export statistics
        self._export_statistics()

    def _export_json(self):
        """Export training data as JSON"""
        output_file = self.config['output_dir'] / 'training_data.json'

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM training_positions ORDER BY id')
        rows = cursor.fetchall()

        # Get column names
        columns = [description[0] for description in cursor.description]

        # Convert to list of dictionaries
        data = []
        for row in rows:
            position_dict = dict(zip(columns, row))
            # Parse tactical_motifs JSON
            position_dict['tactical_motifs'] = json.loads(position_dict['tactical_motifs'] or '[]')
            data.append(position_dict)

        conn.close()

        with open(output_file, 'w') as f:
            json.dump(data, f, indent=2)

        self.logger.info(f"Exported {len(data)} positions to {output_file}")

    def _export_numpy(self):
        """Export training data as NumPy arrays"""
        output_file = self.config['output_dir'] / 'training_data.npz'

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('SELECT fen, evaluation, game_result FROM training_positions')
        rows = cursor.fetchall()

        # Convert to NumPy arrays
        fens = []
        evaluations = []
        results = []

        for fen, evaluation, result in rows:
            fens.append(fen)
            evaluations.append(evaluation)
            results.append(result)

        conn.close()

        np.savez_compressed(
            output_file,
            fens=np.array(fens),
            evaluations=np.array(evaluations),
            results=np.array(results)
        )

        self.logger.info(f"Exported NumPy data to {output_file}")

    def _export_statistics(self):
        """Export generation statistics"""
        stats_file = self.config['output_dir'] / 'generation_stats.json'

        # Add database statistics
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('SELECT COUNT(*) FROM training_positions')
        total_positions = cursor.fetchone()[0]

        cursor.execute('SELECT source, COUNT(*) FROM training_positions GROUP BY source')
        source_counts = dict(cursor.fetchall())

        cursor.execute('SELECT phase, COUNT(*) FROM training_positions GROUP BY phase')
        phase_counts = dict(cursor.fetchall())

        cursor.execute('SELECT AVG(evaluation), MIN(evaluation), MAX(evaluation) FROM training_positions')
        eval_stats = cursor.fetchone()

        conn.close()

        stats = {
            **self.stats,
            'total_positions': total_positions,
            'source_distribution': source_counts,
            'phase_distribution': phase_counts,
            'evaluation_stats': {
                'mean': eval_stats[0],
                'min': eval_stats[1],
                'max': eval_stats[2]
            }
        }

        with open(stats_file, 'w') as f:
            json.dump(stats, f, indent=2)

        self.logger.info(f"Exported statistics to {stats_file}")

    def _print_statistics(self):
        """Print generation statistics"""
        print("\n" + "="*60)
        print("🧠 TRAINING DATA GENERATION STATISTICS")
        print("="*60)
        print(f"Total positions generated: {self.stats['positions_generated']:,}")
        print(f"Master games processed: {self.stats['master_games_processed']:,}")
        print(f"Self-play games: {self.stats['self_play_games']:,}")
        print(f"Tactical positions: {self.stats['tactical_positions']:,}")
        print(f"Endgame positions: {self.stats['endgame_positions']:,}")
        print(f"Total time: {self.stats['total_time']:.1f} seconds")
        print(f"Positions per second: {self.stats['positions_generated'] / max(self.stats['total_time'], 1):.1f}")
        print("="*60)

def main():
    """Main function for standalone execution"""
    import argparse

    parser = argparse.ArgumentParser(description='Generate training data for neural networks')
    parser.add_argument('--pgn-files', nargs='*', help='PGN files to process')
    parser.add_argument('--max-positions', type=int, default=100000, help='Maximum positions to generate')
    parser.add_argument('--output-dir', default='training_data', help='Output directory')
    parser.add_argument('--workers', type=int, default=multiprocessing.cpu_count(), help='Number of workers')

    args = parser.parse_args()

    # Create partial config that will be merged with defaults
    config = {
        'output_dir': Path(args.output_dir),
        'max_positions': args.max_positions,
        'workers': args.workers
    }

    generator = TrainingDataGenerator(config)
    generator.generate_training_data(args.pgn_files or [])

if __name__ == "__main__":
    main()
