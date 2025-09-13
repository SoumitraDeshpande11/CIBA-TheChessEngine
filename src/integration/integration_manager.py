from typing import Optional, Dict, Any
import chess
from engine.ciba_engine import CIBAEngine

class IntegrationManager:
    def __init__(self):
        self.engine = CIBAEngine()
        self.config: Dict[str, Any] = {}
        
    def initialize(self, config: Dict[str, Any]) -> None:
        """Initialize the integration manager with configuration"""
        self.config = config
        # Additional initialization logic here
        
    def process_command(self, command: str) -> Optional[str]:
        """Process UCI commands"""
        cmd_parts = command.split()
        if not cmd_parts:
            return None
            
        cmd = cmd_parts[0].lower()
        
        if cmd == "uci":
            return self._handle_uci()
        elif cmd == "isready":
            return "readyok"
        elif cmd == "position":
            return self._handle_position(cmd_parts[1:])
        elif cmd == "go":
            return self._handle_go(cmd_parts[1:])
        elif cmd == "stop":
            return self._handle_stop()
        elif cmd == "quit":
            return "quit"
            
        return None
        
    def _handle_uci(self) -> str:
        """Handle UCI initialization"""
        response = [
            "id name CIBA Chess Engine",
            "id author CIBA Team",
            "option name Hash type spin default 128 min 1 max 1024",
            "option name Threads type spin default 1 min 1 max 128",
            "uciok"
        ]
        return "\n".join(response)
        
    def _handle_position(self, args: list) -> Optional[str]:
        """Handle position command"""
        if not args:
            return None
            
        if args[0] == "startpos":
            self.engine.set_position()
            move_index = 1
        elif args[0] == "fen":
            # Find the complete FEN string
            fen_parts = []
            move_index = 1
            while move_index < len(args) and args[move_index] != "moves":
                fen_parts.append(args[move_index])
                move_index += 1
            self.engine.set_position(" ".join(fen_parts))
        else:
            return None
            
        # Apply moves if any
        if move_index < len(args) and args[move_index] == "moves":
            for move in args[move_index + 1:]:
                self.engine.make_move(move)
                
        return None
        
    def _handle_go(self, args: list) -> Optional[str]:
        """Handle go command"""
        time_limit = 1000  # Default 1 second
        
        i = 0
        while i < len(args):
            if args[i] == "wtime" and i + 1 < len(args):
                if self.engine.board.turn == chess.WHITE:
                    time_limit = int(args[i + 1]) // 20  # Use 5% of remaining time
            elif args[i] == "btime" and i + 1 < len(args):
                if self.engine.board.turn == chess.BLACK:
                    time_limit = int(args[i + 1]) // 20
            elif args[i] == "movetime" and i + 1 < len(args):
                time_limit = int(args[i + 1])
            i += 2
            
        best_move = self.engine.get_best_move(time_limit)
        if best_move:
            return f"bestmove {best_move}"
        return "bestmove 0000"  # No legal moves
        
    def _handle_stop(self) -> Optional[str]:
        """Handle stop command"""
        # Implement stop logic here
        return None 