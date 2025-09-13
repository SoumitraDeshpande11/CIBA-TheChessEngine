#!/usr/bin/env python3
"""
🚀 PROJECT ARCEUS - QUICK TRAINING DATA GENERATOR
Fast, efficient training data generation for neural networks

This creates a small but high-quality dataset quickly for immediate training.
Optimized for speed and minimal dependencies.

Author: Project Arceus Team
Phase: 7.5 - Quick Neural Training Setup
"""

import chess
import random
import json
import os
import time
from typing import List, Dict, Tuple, Optional
from pathlib import Path

# Import our engine components
try:
    from ciba_main import CIBAMaster
    CIBA_AVAILABLE = True
except ImportError:
    CIBA_AVAILABLE = False
    print("Warning: CIBA engine not available, using basic evaluation")

class QuickTrainingGenerator:
    """Fast training data generator"""

    def __init__(self, max_positions: int = 1000, output_dir: str = "quick_training"):
        self.max_positions = max_positions
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

        # Initialize engine if available
        if CIBA_AVAILABLE:
            print("🚀 Initializing CIBA engine for analysis...")
            self.engine = CIBAMaster()
        else:
            self.engine = None

        self.positions = []

    def generate_quick_dataset(self):
        """Generate training dataset quickly"""
        print(f"🧠 Generating {self.max_positions} training positions...")
        start_time = time.time()

        # Mix of different position types
        target_per_type = self.max_positions // 4

        print("📚 Generating opening positions...")
        self._generate_opening_positions(target_per_type)

        print("⚔️ Generating middlegame positions...")
        self._generate_middlegame_positions(target_per_type)

        print("🏁 Generating endgame positions...")
        self._generate_endgame_positions(target_per_type)

        print("🎯 Generating tactical positions...")
        self._generate_tactical_positions(target_per_type)

        # Save the dataset
        self._save_dataset()

        elapsed = time.time() - start_time
        print(f"✅ Generated {len(self.positions)} positions in {elapsed:.1f}s")
        print(f"⚡ Speed: {len(self.positions)/elapsed:.1f} positions/second")

    def _generate_opening_positions(self, count: int):
        """Generate opening positions with known evaluations"""
        opening_fens = [
            # Starting position and common openings
            "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",  # Starting
            "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1",  # 1.e4
            "rnbqkbnr/pppppppp/8/8/3P4/8/PPP1PPPP/RNBQKBNR b KQkq d3 0 1",  # 1.d4
            "rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq e6 0 2",  # 1.e4 e5
            "rnbqkbnr/pp1ppppp/8/2p5/4P3/8/PPPP1PPP/RNBQKBNR w KQkq c6 0 2",  # Sicilian
            "rnbqkb1r/pppppppp/5n2/8/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 1 2",  # 1.e4 Nf6
            "rnbqkbnr/ppp1pppp/8/3p4/3P4/8/PPP1PPPP/RNBQKBNR w KQkq d6 0 2",  # 1.d4 d5
            "rnbqkb1r/pppppppp/5n2/8/3P4/8/PPP1PPPP/RNBQKBNR w KQkq - 1 2",  # 1.d4 Nf6
        ]

        for i, fen in enumerate(opening_fens):
            if len(self.positions) >= count:
                break

            eval_score = self._quick_evaluate(fen)
            self.positions.append({
                'fen': fen,
                'evaluation': eval_score,
                'phase': 'opening',
                'source': 'theoretical'
            })

        # Generate more opening positions by playing a few moves
        for _ in range(count - len(opening_fens)):
            if len(self.positions) >= count:
                break

            board = chess.Board()

            # Play 2-6 random opening moves
            for _ in range(random.randint(2, 6)):
                moves = list(board.legal_moves)
                if not moves:
                    break

                # Prefer central moves in opening
                good_moves = [m for m in moves if self._is_good_opening_move(board, m)]
                move = random.choice(good_moves if good_moves else moves)
                board.push(move)

            if not board.is_game_over():
                eval_score = self._quick_evaluate(board.fen())
                self.positions.append({
                    'fen': board.fen(),
                    'evaluation': eval_score,
                    'phase': 'opening',
                    'source': 'random_opening'
                })

    def _generate_middlegame_positions(self, count: int):
        """Generate middlegame positions"""
        for _ in range(count):
            board = chess.Board()

            # Play 12-25 moves to reach middlegame
            for _ in range(random.randint(12, 25)):
                moves = list(board.legal_moves)
                if not moves or board.is_game_over():
                    break

                # Weighted move selection (prefer captures and developments)
                weighted_moves = []
                for move in moves:
                    weight = 1
                    if board.is_capture(move):
                        weight = 3
                    if board.gives_check(move):
                        weight = 2
                    weighted_moves.extend([move] * weight)

                move = random.choice(weighted_moves)
                board.push(move)

            if not board.is_game_over() and len(board.piece_map()) >= 16:
                eval_score = self._quick_evaluate(board.fen())
                self.positions.append({
                    'fen': board.fen(),
                    'evaluation': eval_score,
                    'phase': 'middlegame',
                    'source': 'random_play'
                })

    def _generate_endgame_positions(self, count: int):
        """Generate endgame positions"""
        for _ in range(count):
            board = chess.Board()

            # Play 30-50 moves to reach endgame
            for _ in range(random.randint(30, 50)):
                moves = list(board.legal_moves)
                if not moves or board.is_game_over():
                    break

                move = random.choice(moves)
                board.push(move)

            if not board.is_game_over() and len(board.piece_map()) <= 12:
                eval_score = self._quick_evaluate(board.fen())
                self.positions.append({
                    'fen': board.fen(),
                    'evaluation': eval_score,
                    'phase': 'endgame',
                    'source': 'random_play'
                })

    def _generate_tactical_positions(self, count: int):
        """Generate positions with tactical elements"""
        tactical_fens = [
            # Known tactical positions
            "r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/3P1N2/PPP2PPP/RNBQK2R w KQkq - 0 1",  # Italian
            "rnbqkb1r/ppp2ppp/4pn2/3p4/2PP4/2N2N2/PP2PPPP/R1BQKB1R b KQkq c3 0 4",  # Queen's Gambit
            "r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/3P1N2/PPP2PPP/RNBQK2R w KQkq - 4 4",  # Italian Doubled
            "r2qkb1r/ppp2ppp/2npbn2/4p3/2B1P3/3P1N2/PPP2PPP/RNBQK2R w KQkq - 0 1",  # Complex
        ]

        for fen in tactical_fens:
            if len(self.positions) >= count:
                break

            eval_score = self._quick_evaluate(fen)
            self.positions.append({
                'fen': fen,
                'evaluation': eval_score,
                'phase': 'middlegame',
                'source': 'tactical'
            })

        # Generate more tactical positions
        while len([p for p in self.positions if p['source'] == 'tactical']) < count:
            board = chess.Board()

            # Play moves focusing on tactics
            for _ in range(random.randint(8, 20)):
                moves = list(board.legal_moves)
                if not moves or board.is_game_over():
                    break

                # Heavily prefer captures and checks
                tactical_moves = [m for m in moves if board.is_capture(m) or board.gives_check(m)]
                if tactical_moves and random.random() < 0.7:
                    move = random.choice(tactical_moves)
                else:
                    move = random.choice(moves)

                board.push(move)

            if not board.is_game_over():
                eval_score = self._quick_evaluate(board.fen())
                self.positions.append({
                    'fen': board.fen(),
                    'evaluation': eval_score,
                    'phase': 'middlegame',
                    'source': 'tactical'
                })

    def _quick_evaluate(self, fen: str) -> float:
        """Quick position evaluation"""
        try:
            board = chess.Board(fen)
        except:
            return 0.0

        if self.engine and CIBA_AVAILABLE:
            # Use engine evaluation (limited time)
            try:
                eval_score = self.engine.evaluate_position(board)
                return eval_score / 100.0  # Convert to pawn units
            except:
                pass

        # Fallback: simple material evaluation
        return self._material_evaluation(board)

    def _material_evaluation(self, board: chess.Board) -> float:
        """Simple material-based evaluation"""
        if board.is_checkmate():
            return -10.0 if board.turn else 10.0
        if board.is_stalemate():
            return 0.0

        piece_values = {
            chess.PAWN: 1,
            chess.KNIGHT: 3,
            chess.BISHOP: 3,
            chess.ROOK: 5,
            chess.QUEEN: 9,
            chess.KING: 0
        }

        eval_score = 0
        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if piece:
                value = piece_values[piece.piece_type]
                if piece.color == chess.WHITE:
                    eval_score += value
                else:
                    eval_score -= value

        # Add small random component for variety
        eval_score += random.uniform(-0.2, 0.2)

        return eval_score

    def _is_good_opening_move(self, board: chess.Board, move: chess.Move) -> bool:
        """Check if move follows opening principles"""
        # Central pawn moves
        if move.from_square in [chess.E2, chess.D2, chess.E7, chess.D7]:
            return True

        # Knight development
        piece = board.piece_at(move.from_square)
        if piece and piece.piece_type == chess.KNIGHT:
            if move.to_square in [chess.F3, chess.C3, chess.F6, chess.C6]:
                return True

        return False

    def _save_dataset(self):
        """Save the generated dataset"""
        # Save as JSON
        json_file = self.output_dir / 'training_positions.json'
        with open(json_file, 'w') as f:
            json.dump(self.positions, f, indent=2)

        print(f"💾 Saved {len(self.positions)} positions to {json_file}")

        # Save statistics
        stats = self._calculate_statistics()
        stats_file = self.output_dir / 'dataset_stats.json'
        with open(stats_file, 'w') as f:
            json.dump(stats, f, indent=2)

        print(f"📊 Saved statistics to {stats_file}")

        # Create training splits
        self._create_training_splits()

    def _calculate_statistics(self) -> Dict:
        """Calculate dataset statistics"""
        if not self.positions:
            return {}

        evaluations = [p['evaluation'] for p in self.positions]
        phases = [p['phase'] for p in self.positions]
        sources = [p['source'] for p in self.positions]

        stats = {
            'total_positions': len(self.positions),
            'evaluation_stats': {
                'mean': sum(evaluations) / len(evaluations),
                'min': min(evaluations),
                'max': max(evaluations)
            },
            'phase_distribution': {
                phase: phases.count(phase) for phase in set(phases)
            },
            'source_distribution': {
                source: sources.count(source) for source in set(sources)
            }
        }

        return stats

    def _create_training_splits(self):
        """Create train/validation/test splits"""
        random.shuffle(self.positions)

        total = len(self.positions)
        train_size = int(0.8 * total)
        val_size = int(0.1 * total)

        train_data = self.positions[:train_size]
        val_data = self.positions[train_size:train_size + val_size]
        test_data = self.positions[train_size + val_size:]

        # Save splits
        splits = {
            'train': train_data,
            'validation': val_data,
            'test': test_data
        }

        for split_name, data in splits.items():
            if data:
                split_file = self.output_dir / f'{split_name}_data.json'
                with open(split_file, 'w') as f:
                    json.dump(data, f, indent=2)
                print(f"💾 Saved {len(data)} {split_name} positions")

def main():
    """Main function"""
    import argparse

    parser = argparse.ArgumentParser(description='Quick training data generator')
    parser.add_argument('--positions', type=int, default=1000,
                       help='Number of positions to generate')
    parser.add_argument('--output', default='quick_training',
                       help='Output directory')

    args = parser.parse_args()

    print("🚀 PROJECT ARCEUS - QUICK TRAINING DATA GENERATOR")
    print("=" * 50)

    generator = QuickTrainingGenerator(args.positions, args.output)
    generator.generate_quick_dataset()

    print("\n✅ Quick training dataset generated successfully!")
    print(f"📁 Output directory: {args.output}")
    print("🎯 Ready for neural network training!")

if __name__ == "__main__":
    main()
