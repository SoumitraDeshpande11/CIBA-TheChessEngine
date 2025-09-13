import chess
import random
import json
import os
from typing import Dict, List, Optional, Tuple
from constants import *

class OpeningBook:
    """
    Basic opening book system for CIBA² chess engine
    Stores and retrieves opening moves based on position
    """

    def __init__(self, book_file: str = None):
        self.book_file = book_file or PATHS.get('opening_book', 'data/opening_book.json')
        self.book_data: Dict[str, List[Dict]] = {}
        self.max_ply = MAX_OPENING_PLY

        # Built-in opening principles
        self.opening_principles = {
            'center_pawns': ['e2e4', 'd2d4', 'e7e5', 'd7d5'],
            'knight_development': ['g1f3', 'b1c3', 'g8f6', 'b8c6'],
            'bishop_development': ['f1c4', 'f1e2', 'c1f4', 'c1g5', 'f8c5', 'f8e7', 'c8f5', 'c8g4'],
            'castling_prep': ['e1g1', 'e8g8'],  # Short castling
        }

        # Basic opening repertoire
        self.basic_repertoire = self._create_basic_repertoire()

        # Move statistics tracking
        self.move_stats = {}  # Track success rates and games played
        self.learning_enabled = True
        self.min_games_for_stats = 5  # Minimum games before using statistics

        # Load book from file if it exists
        self.load_book()

    def _create_basic_repertoire(self) -> Dict[str, List[Dict]]:
        """Create a basic opening repertoire"""
        repertoire = {}

        # Starting position responses
        starting_fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
        repertoire[starting_fen] = [
            {'move': 'e2e4', 'weight': 30, 'name': 'King\'s Pawn', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'd2d4', 'weight': 25, 'name': 'Queen\'s Pawn', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'g1f3', 'weight': 20, 'name': 'Reti Opening', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'c2c4', 'weight': 15, 'name': 'English Opening', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'b1c3', 'weight': 10, 'name': 'Van Geet Opening', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0}
        ]

        # Response to 1.e4
        after_e4 = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1"
        repertoire[after_e4] = [
            {'move': 'e7e5', 'weight': 35, 'name': 'King\'s Pawn Game', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'c7c5', 'weight': 25, 'name': 'Sicilian Defense', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'e7e6', 'weight': 20, 'name': 'French Defense', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'c7c6', 'weight': 15, 'name': 'Caro-Kann Defense', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'd7d6', 'weight': 5, 'name': 'Pirc Defense', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0}
        ]

        # Response to 1.d4
        after_d4 = "rnbqkbnr/pppppppp/8/8/3P4/8/PPP1PPPP/RNBQKBNR b KQkq d3 0 1"
        repertoire[after_d4] = [
            {'move': 'd7d5', 'weight': 30, 'name': 'Queen\'s Gambit Declined', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'g8f6', 'weight': 25, 'name': 'Indian Defenses', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'c7c5', 'weight': 20, 'name': 'Benoni Defense', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'e7e6', 'weight': 15, 'name': 'French/Queen\'s Gambit', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'f7f5', 'weight': 10, 'name': 'Dutch Defense', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0}
        ]

        # King's Pawn Game continuation (1.e4 e5)
        kings_pawn = "rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq e6 0 2"
        repertoire[kings_pawn] = [
            {'move': 'g1f3', 'weight': 40, 'name': 'King\'s Knight', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'f2f4', 'weight': 15, 'name': 'King\'s Gambit', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'b1c3', 'weight': 15, 'name': 'Vienna Game', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'f1c4', 'weight': 15, 'name': 'Italian Game setup', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'd2d3', 'weight': 15, 'name': 'King\'s Indian Attack', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0}
        ]

        # Italian Game setup (1.e4 e5 2.Nf3)
        after_nf3 = "rnbqkbnr/pppp1ppp/8/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R b KQkq - 1 2"
        repertoire[after_nf3] = [
            {'move': 'b8c6', 'weight': 35, 'name': 'Italian/Spanish setup', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'g8f6', 'weight': 30, 'name': 'Petrov Defense', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'f7f5', 'weight': 10, 'name': 'Latvian Gambit', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'd7d6', 'weight': 15, 'name': 'Philidor Defense', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'f8e7', 'weight': 10, 'name': 'Hungarian Defense', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0}
        ]

        # Sicilian Defense continuation (1.e4 c5)
        sicilian = "rnbqkbnr/pp1ppppp/8/2p5/4P3/8/PPPP1PPP/RNBQKBNR w KQkq c6 0 2"
        repertoire[sicilian] = [
            {'move': 'g1f3', 'weight': 50, 'name': 'Open Sicilian', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'b1c3', 'weight': 20, 'name': 'Closed Sicilian', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'f2f4', 'weight': 15, 'name': 'Grand Prix Attack', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'c2c3', 'weight': 10, 'name': 'Alapin Variation', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0},
            {'move': 'd2d3', 'weight': 5, 'name': 'King\'s Indian Attack', 'games': 0, 'wins': 0, 'draws': 0, 'losses': 0}
        ]

        return repertoire

    def get_book_move(self, board: chess.Board) -> Optional[chess.Move]:
        """Get best book move for current position with learning-based selection"""
        fen = self._normalize_fen(board.fen())

        # Check if position is in book
        moves = self._get_moves_for_position(fen)
        if not moves:
            return None

        # Filter moves that are actually legal
        legal_moves = [m for m in moves if self._is_legal_move(board, m['move'])]
        if not legal_moves:
            return None

        # Select best move using statistics and weights
        selected_move = self._select_best_move(legal_moves)

        if selected_move:
            try:
                return chess.Move.from_uci(selected_move['move'])
            except:
                return None

        return None

    def _get_moves_for_position(self, fen: str) -> List[Dict]:
        """Get all possible moves for a position"""
        # Check loaded book first
        if fen in self.book_data:
            return self.book_data[fen]

        # Check basic repertoire
        if fen in self.basic_repertoire:
            return self.basic_repertoire[fen]

        return []

    def _select_best_move(self, moves: List[Dict]) -> Optional[Dict]:
        """Select best move using statistics and weights"""
        if not moves:
            return None

        # Calculate scores for each move
        scored_moves = []
        for move in moves:
            score = self._calculate_move_score(move)
            scored_moves.append((score, move))

        # Sort by score (descending)
        scored_moves.sort(key=lambda x: x[0], reverse=True)

        # Use weighted random selection from top moves
        top_moves = scored_moves[:min(3, len(scored_moves))]  # Top 3 moves

        if len(top_moves) == 1:
            return top_moves[0][1]

        # Weighted selection
        weights = [move[0] for move in top_moves]
        total_weight = sum(weights)

        if total_weight <= 0:
            return random.choice(top_moves)[1]

        # Normalize weights
        normalized_weights = [w / total_weight for w in weights]

        # Random selection based on weights
        r = random.random()
        cumulative = 0
        for i, weight in enumerate(normalized_weights):
            cumulative += weight
            if r <= cumulative:
                return top_moves[i][1]

        return top_moves[0][1]

    def _calculate_move_score(self, move: Dict) -> float:
        """Calculate score for a move based on statistics and weight"""
        base_weight = move.get('weight', 10)
        games_played = move.get('games', 0)
        wins = move.get('wins', 0)
        draws = move.get('draws', 0)
        losses = move.get('losses', 0)

        # If not enough games, use base weight
        if games_played < self.min_games_for_stats:
            return base_weight

        # Calculate success rate (wins + 0.5 * draws) / games
        success_rate = (wins + 0.5 * draws) / games_played

        # Combine base weight with success rate
        # Give more weight to success rate as games increase
        weight_factor = min(1.0, games_played / 20.0)  # Full weight after 20 games

        final_score = (1 - weight_factor) * base_weight + weight_factor * (success_rate * 100)

        return final_score

    def learn_from_game(self, game_moves: List[Tuple[chess.Board, chess.Move]], game_result: float):
        """Learn from a completed game (game_result: 1.0 = win, 0.5 = draw, 0.0 = loss)"""
        if not self.learning_enabled:
            return

        # Only learn from opening moves
        opening_moves = game_moves[:self.max_ply]

        for board, move in opening_moves:
            self._update_move_statistics(board, move, game_result)

        # Save updated book
        self.save_book()

    def _update_move_statistics(self, board: chess.Board, move: chess.Move, result: float):
        """Update statistics for a specific move"""
        fen = self._normalize_fen(board.fen())
        move_uci = move.uci()

        # Find the move in our book
        moves = self._get_moves_for_position(fen)

        # Update statistics
        move_found = False
        for move_data in moves:
            if move_data['move'] == move_uci:
                move_data['games'] = move_data.get('games', 0) + 1
                if result == 1.0:
                    move_data['wins'] = move_data.get('wins', 0) + 1
                elif result == 0.5:
                    move_data['draws'] = move_data.get('draws', 0) + 1
                else:
                    move_data['losses'] = move_data.get('losses', 0) + 1
                move_found = True
                break

        # If move not found, add it to the book
        if not move_found:
            new_move = {
                'move': move_uci,
                'weight': 5,  # Low initial weight
                'name': 'Learned Move',
                'games': 1,
                'wins': 1 if result == 1.0 else 0,
                'draws': 1 if result == 0.5 else 0,
                'losses': 1 if result == 0.0 else 0
            }

            # Add to appropriate book section
            if fen in self.book_data:
                self.book_data[fen].append(new_move)
            elif fen in self.basic_repertoire:
                self.basic_repertoire[fen].append(new_move)
            else:
                self.book_data[fen] = [new_move]

    def get_book_statistics(self) -> Dict:
        """Get statistics about the opening book"""
        total_positions = len(self.book_data) + len(self.basic_repertoire)
        total_moves = 0
        learned_moves = 0

        # Count moves in book_data
        for moves in self.book_data.values():
            total_moves += len(moves)
            learned_moves += sum(1 for move in moves if move.get('games', 0) > 0)

        # Count moves in basic_repertoire
        for moves in self.basic_repertoire.values():
            total_moves += len(moves)
            learned_moves += sum(1 for move in moves if move.get('games', 0) > 0)

        return {
            'total_positions': total_positions,
            'total_moves': total_moves,
            'learned_moves': learned_moves,
            'learning_enabled': self.learning_enabled
        }

    def _normalize_fen(self, fen: str) -> str:
        """Normalize FEN by removing move counters for better matching"""
        parts = fen.split(' ')
        return ' '.join(parts[:4])  # Keep position, turn, castling, en passant

    def _is_legal_move(self, board: chess.Board, move_uci: str) -> bool:
        """Check if a move is legal in the current position"""
        try:
            move = chess.Move.from_uci(move_uci)
            return move in board.legal_moves
        except:
            return False

    def load_book(self) -> bool:
        """Load opening book from file"""
        try:
            if os.path.exists(self.book_file):
                with open(self.book_file, 'r') as f:
                    loaded_data = json.load(f)
                    self.book_data = loaded_data.get('book_data', {})

                    # Merge with basic repertoire, ensuring all moves have statistics
                    for fen, moves in loaded_data.get('basic_repertoire', {}).items():
                        if fen in self.basic_repertoire:
                            # Update existing moves with learned statistics
                            for loaded_move in moves:
                                for existing_move in self.basic_repertoire[fen]:
                                    if existing_move['move'] == loaded_move['move']:
                                        existing_move.update(loaded_move)
                                        break
                        else:
                            self.basic_repertoire[fen] = moves

                    return True
        except Exception as e:
            print(f"Error loading opening book: {e}")

        return False

    def save_book(self) -> bool:
        """Save opening book to file"""
        try:
            os.makedirs(os.path.dirname(self.book_file), exist_ok=True)

            book_data = {
                'book_data': self.book_data,
                'basic_repertoire': self.basic_repertoire,
                'version': '2.0',
                'learning_enabled': self.learning_enabled
            }

            with open(self.book_file, 'w') as f:
                json.dump(book_data, f, indent=2)

            return True
        except Exception as e:
            print(f"Error saving opening book: {e}")
            return False

    def add_opening_line(self, moves: List[str], name: str, weight: int = 20):
        """Add a new opening line to the book"""
        board = chess.Board()

        for i, move_uci in enumerate(moves):
            if i >= self.max_ply:
                break

            try:
                move = chess.Move.from_uci(move_uci)
                if move not in board.legal_moves:
                    print(f"Illegal move in opening line: {move_uci}")
                    return False

                fen = self._normalize_fen(board.fen())

                # Add move to book
                if fen not in self.book_data:
                    self.book_data[fen] = []

                # Check if move already exists
                move_exists = False
                for existing_move in self.book_data[fen]:
                    if existing_move['move'] == move_uci:
                        move_exists = True
                        break

                if not move_exists:
                    self.book_data[fen].append({
                        'move': move_uci,
                        'weight': weight,
                        'name': name,
                        'games': 0,
                        'wins': 0,
                        'draws': 0,
                        'losses': 0
                    })

                board.push(move)

            except Exception as e:
                print(f"Error adding move {move_uci}: {e}")
                return False

        return True

    def get_opening_name(self, board: chess.Board) -> Optional[str]:
        """Get the name of the opening for current position"""
        fen = self._normalize_fen(board.fen())
        moves = self._get_moves_for_position(fen)

        if moves:
            # Return the name of the highest weighted move
            best_move = max(moves, key=lambda m: m.get('weight', 0))
            return best_move.get('name', 'Unknown Opening')

        return None

    def analyze_opening_performance(self) -> Dict:
        """Analyze performance of different openings"""
        opening_stats = {}

        # Analyze all positions
        all_positions = {**self.book_data, **self.basic_repertoire}

        for fen, moves in all_positions.items():
            for move in moves:
                opening_name = move.get('name', 'Unknown')
                games = move.get('games', 0)

                if games > 0:
                    wins = move.get('wins', 0)
                    draws = move.get('draws', 0)
                    losses = move.get('losses', 0)

                    if opening_name not in opening_stats:
                        opening_stats[opening_name] = {
                            'games': 0,
                            'wins': 0,
                            'draws': 0,
                            'losses': 0,
                            'success_rate': 0.0
                        }

                    stats = opening_stats[opening_name]
                    stats['games'] += games
                    stats['wins'] += wins
                    stats['draws'] += draws
                    stats['losses'] += losses

                    # Calculate success rate
                    if stats['games'] > 0:
                        stats['success_rate'] = (stats['wins'] + 0.5 * stats['draws']) / stats['games']

        # Sort by success rate
        sorted_openings = sorted(opening_stats.items(),
                               key=lambda x: x[1]['success_rate'],
                               reverse=True)

        return dict(sorted_openings)

    def clear_statistics(self):
        """Clear all learning statistics"""
        # Clear statistics from book_data
        for moves in self.book_data.values():
            for move in moves:
                move['games'] = 0
                move['wins'] = 0
                move['draws'] = 0
                move['losses'] = 0

        # Clear statistics from basic_repertoire
        for moves in self.basic_repertoire.values():
            for move in moves:
                move['games'] = 0
                move['wins'] = 0
                move['draws'] = 0
                move['losses'] = 0
        try:
            if os.path.exists(self.book_file):
                with open(self.book_file, 'r') as f:
                    file_data = json.load(f)
                    self.book_data.update(file_data)
                return True
        except Exception as e:
            print(f"Warning: Could not load opening book from {self.book_file}: {e}")

        # Use basic repertoire as fallback
        self.book_data = self.basic_repertoire.copy()
        return False

    def save_book(self) -> bool:
        """Save current opening book to file"""
        try:
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(self.book_file), exist_ok=True)

            with open(self.book_file, 'w') as f:
                json.dump(self.book_data, f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving opening book: {e}")
            return False

    def get_book_move(self, board: chess.Board) -> Optional[chess.Move]:
        """
        Get a book move for the current position

        Args:
            board: Current chess position

        Returns:
            Book move if found, None otherwise
        """
        # Check if we're still in opening
        if board.fullmove_number > self.max_ply // 2:
            return None

        # Get position FEN (without move counters for better matching)
        fen_parts = board.fen().split(' ')
        position_fen = ' '.join(fen_parts[:4])  # Position, turn, castling, en passant

        # Try exact FEN match first
        if position_fen in self.book_data:
            return self._select_book_move(board, self.book_data[position_fen])

        # Try full FEN match
        full_fen = board.fen()
        if full_fen in self.book_data:
            return self._select_book_move(board, self.book_data[full_fen])

        # Try principle-based move selection
        return self._get_principle_move(board)

    def _select_book_move(self, board: chess.Board, book_moves: List[Dict]) -> Optional[chess.Move]:
        """Select a move from book moves list"""
        legal_book_moves = []

        for book_move in book_moves:
            try:
                move = chess.Move.from_uci(book_move['move'])
                if move in board.legal_moves:
                    legal_book_moves.append(book_move)
            except ValueError:
                continue

        if not legal_book_moves:
            return None

        # Select move based on weights
        total_weight = sum(move['weight'] for move in legal_book_moves)
        if total_weight == 0:
            # Equal probability if no weights
            selected = random.choice(legal_book_moves)
        else:
            # Weighted selection
            rand_val = random.randint(1, total_weight)
            cumulative = 0
            selected = legal_book_moves[0]  # fallback

            for move in legal_book_moves:
                cumulative += move['weight']
                if rand_val <= cumulative:
                    selected = move
                    break

        try:
            return chess.Move.from_uci(selected['move'])
        except ValueError:
            return None

    def _get_principle_move(self, board: chess.Board) -> Optional[chess.Move]:
        """Get move based on opening principles"""
        legal_moves = list(board.legal_moves)
        if not legal_moves:
            return None

        # Score moves based on opening principles
        move_scores = {}

        for move in legal_moves:
            score = 0
            move_uci = move.uci()

            # Center pawn moves
            if move_uci in self.opening_principles['center_pawns']:
                score += 30

            # Knight development
            if move_uci in self.opening_principles['knight_development']:
                score += 25

            # Bishop development
            if move_uci in self.opening_principles['bishop_development']:
                score += 20

            # Castling
            if move_uci in self.opening_principles['castling_prep']:
                score += 15

            # Additional heuristics
            piece = board.piece_at(move.from_square)
            if piece:
                # Prefer developing pieces from back rank
                if piece.piece_type in [chess.KNIGHT, chess.BISHOP]:
                    if board.turn == chess.WHITE and chess.square_rank(move.from_square) == 0:
                        score += 15
                    elif board.turn == chess.BLACK and chess.square_rank(move.from_square) == 7:
                        score += 15

                # Avoid moving the same piece twice in opening
                if piece.piece_type in [chess.KNIGHT, chess.BISHOP]:
                    # This is simplified - would need game history for full implementation
                    pass

            move_scores[move] = score

        # Find moves with highest score
        if not move_scores:
            return random.choice(legal_moves)

        max_score = max(move_scores.values())
        best_moves = [move for move, score in move_scores.items() if score == max_score]

        if max_score > 0:
            return random.choice(best_moves)

        # No principled move found, return None to let engine search
        return None

    def add_position(self, board: chess.Board, move: chess.Move, weight: int = 10, name: str = ""):
        """Add a position and move to the opening book"""
        fen_parts = board.fen().split(' ')
        position_fen = ' '.join(fen_parts[:4])

        if position_fen not in self.book_data:
            self.book_data[position_fen] = []

        # Check if move already exists
        move_uci = move.uci()
        for book_move in self.book_data[position_fen]:
            if book_move['move'] == move_uci:
                # Update existing move
                book_move['weight'] = max(book_move['weight'], weight)
                if name and not book_move.get('name'):
                    book_move['name'] = name
                return

        # Add new move
        self.book_data[position_fen].append({
            'move': move_uci,
            'weight': weight,
            'name': name
        })

    def learn_from_game(self, game_moves: List[Tuple[chess.Board, chess.Move]], result: float):
        """
        Learn from a completed game

        Args:
            game_moves: List of (board, move) tuples
            result: Game result (1.0 = win, 0.5 = draw, 0.0 = loss)
        """
        # Only learn from first few moves (opening)
        opening_moves = game_moves[:self.max_ply]

        # Weight based on game result
        if result > 0.7:  # Good result
            weight_bonus = 5
        elif result > 0.3:  # Draw
            weight_bonus = 2
        else:  # Poor result
            weight_bonus = -1

        for board, move in opening_moves:
            if weight_bonus > 0:
                self.add_position(board, move, weight_bonus)
            # Could also decrease weights for losing games

    def get_book_statistics(self) -> Dict[str, int]:
        """Get statistics about the opening book"""
        total_positions = len(self.book_data)
        total_moves = sum(len(moves) for moves in self.book_data.values())

        return {
            'total_positions': total_positions,
            'total_moves': total_moves,
            'average_moves_per_position': total_moves / max(total_positions, 1)
        }

    def get_position_info(self, board: chess.Board) -> Optional[Dict]:
        """Get information about current position from book"""
        fen_parts = board.fen().split(' ')
        position_fen = ' '.join(fen_parts[:4])

        if position_fen in self.book_data:
            return {
                'position_fen': position_fen,
                'moves': self.book_data[position_fen],
                'total_weight': sum(move['weight'] for move in self.book_data[position_fen])
            }

        return None

    def export_pgn_repertoire(self, filename: str, max_depth: int = 10):
        """Export opening repertoire as PGN file (basic implementation)"""
        try:
            with open(filename, 'w') as f:
                f.write("[Event \"Opening Repertoire\"]\n")
                f.write("[Site \"CIBA Engine\"]\n")
                f.write("[Date \"2024.01.01\"]\n")
                f.write("[White \"CIBA\"]\n")
                f.write("[Black \"Repertoire\"]\n")
                f.write("[Result \"*\"]\n\n")

                # This would need more sophisticated implementation
                # to generate proper PGN from the book data
                f.write("1. e4 e5 2. Nf3 Nc6 3. Bc4 *\n")
                f.write("1. d4 d5 2. c4 e6 3. Nc3 *\n")

            return True
        except Exception as e:
            print(f"Error exporting repertoire: {e}")
            return False

# Example usage and testing
if __name__ == "__main__":
    # Test the opening book
    book = OpeningBook()
    board = chess.Board()

    print("Opening Book Test")
    print("=" * 40)

    # Test starting position
    move = book.get_book_move(board)
    print(f"Starting position book move: {move}")

    # Test a few moves into game
    moves = ["e2e4", "e7e5", "g1f3"]
    for move_str in moves:
        move = chess.Move.from_uci(move_str)
        board.push(move)
        book_move = book.get_book_move(board)
        print(f"After {move_str}: book suggests {book_move}")

    # Print statistics
    stats = book.get_book_statistics()
    print("\nBook Statistics:")
    for key, value in stats.items():
        print(f"  {key}: {value}")
