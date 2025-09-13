import chess
import torch
from chess_nnue import NNUE
from feature_converter import FeatureConverter

class ChessEngine:
    def __init__(self, model_path: str):
        self.model = NNUE()
        self.model.load_state_dict(torch.load(model_path))
        self.model.eval()
        self.converter = FeatureConverter()
        
    def get_best_move(self, board: chess.Board) -> chess.Move:
        """Get the best move in the current position"""
        legal_moves = list(board.legal_moves)
        best_eval = float('-inf')
        best_move = None
        
        for move in legal_moves:
            board.push(move)
            
            # Convert position to features
            white_pieces, white_locations = self.get_piece_data(board, chess.WHITE)
            black_pieces, black_locations = self.get_piece_data(board, chess.BLACK)
            
            features = self.converter.position_to_features(
                white_pieces, white_locations, black_pieces, black_locations
            )
            
            # Get evaluation
            with torch.no_grad():
                eval = self.model(features.unsqueeze(0)).item()
                
            if board.turn == chess.BLACK:
                eval = -eval
                
            if eval > best_eval:
                best_eval = eval
                best_move = move
                
            board.pop()
            
        return best_move
        
    def play_game(self, opponent_engine=None):
        """Play a full game against another engine or human"""
        board = chess.Board()
        
        while not board.is_game_over():
            if board.turn == chess.WHITE:
                move = self.get_best_move(board)
            else:
                if opponent_engine:
                    move = opponent_engine.get_best_move(board)
                else:
                    # Get human move
                    move = self.get_human_move(board)
                    
            board.push(move)
            print(board)
            print("\n")
            
        return board.result() 