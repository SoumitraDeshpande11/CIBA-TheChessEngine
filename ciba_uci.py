import chess
import threading
import sys
import time
from typing import Optional, Dict, Any
from ciba_main import CIBAMaster
from constants import *

class UCIEngine:
    """
    Universal Chess Interface (UCI) protocol implementation for CIBA² engine
    Handles communication between engine and chess GUIs/interfaces
    """

    def __init__(self):
        self.engine = CIBAMaster()
        self.board = chess.Board()

        # Search control
        self.search_thread: Optional[threading.Thread] = None
        self.stop_search = threading.Event()
        self.searching = False

        # UCI options
        self.options = {
            'Hash': {'type': 'spin', 'default': 128, 'min': 1, 'max': 1024},
            'Threads': {'type': 'spin', 'default': 1, 'min': 1, 'max': 16},
            'MultiPV': {'type': 'spin', 'default': 1, 'min': 1, 'max': 10},
            'Ponder': {'type': 'check', 'default': False},
            'UCI_Chess960': {'type': 'check', 'default': False},
            'Debug': {'type': 'check', 'default': False}
        }

        # Current option values
        self.option_values = {name: opt['default'] for name, opt in self.options.items()}

        # Debug mode
        self.debug = False

    def uci_loop(self):
        """Main UCI protocol loop"""
        while True:
            try:
                command = input().strip()
                if not command:
                    continue

                self.handle_command(command)

            except EOFError:
                break
            except Exception as e:
                if self.debug:
                    self.send_info(f"Error: {e}")

    def handle_command(self, command: str):
        """Handle incoming UCI commands"""
        parts = command.split()
        if not parts:
            return

        cmd = parts[0].lower()

        if cmd == 'uci':
            self.handle_uci()
        elif cmd == 'debug':
            self.handle_debug(parts[1:])
        elif cmd == 'isready':
            self.handle_isready()
        elif cmd == 'setoption':
            self.handle_setoption(parts[1:])
        elif cmd == 'register':
            self.handle_register(parts[1:])
        elif cmd == 'ucinewgame':
            self.handle_ucinewgame()
        elif cmd == 'position':
            self.handle_position(parts[1:])
        elif cmd == 'go':
            self.handle_go(parts[1:])
        elif cmd == 'stop':
            self.handle_stop()
        elif cmd == 'ponderhit':
            self.handle_ponderhit()
        elif cmd == 'quit':
            self.handle_quit()
        else:
            if self.debug:
                self.send_info(f"Unknown command: {command}")

    def handle_uci(self):
        """Handle 'uci' command - engine identification"""
        self.send(f"id name {self.engine.name}")
        self.send(f"id author {self.engine.author}")

        # Send options
        for name, option in self.options.items():
            if option['type'] == 'spin':
                self.send(f"option name {name} type spin default {option['default']} min {option['min']} max {option['max']}")
            elif option['type'] == 'check':
                self.send(f"option name {name} type check default {'true' if option['default'] else 'false'}")
            elif option['type'] == 'string':
                self.send(f"option name {name} type string default {option.get('default', '')}")

        self.send("uciok")

    def handle_debug(self, args):
        """Handle 'debug' command"""
        if args and args[0].lower() == 'on':
            self.debug = True
        elif args and args[0].lower() == 'off':
            self.debug = False

    def handle_isready(self):
        """Handle 'isready' command"""
        # Wait for any ongoing search to complete
        if self.search_thread and self.search_thread.is_alive():
            self.search_thread.join(timeout=0.1)
        self.send("readyok")

    def handle_setoption(self, args):
        """Handle 'setoption' command"""
        if len(args) < 4 or args[0].lower() != 'name':
            return

        # Find 'value' keyword
        try:
            value_index = [i for i, x in enumerate(args) if x.lower() == 'value'][0]
            name = ' '.join(args[1:value_index])
            value = ' '.join(args[value_index+1:])
        except (IndexError, ValueError):
            return

        if name in self.options:
            option = self.options[name]

            if option['type'] == 'spin':
                try:
                    val = int(value)
                    if option['min'] <= val <= option['max']:
                        self.option_values[name] = val
                        self.apply_option(name, val)
                except ValueError:
                    pass
            elif option['type'] == 'check':
                val = value.lower() == 'true'
                self.option_values[name] = val
                self.apply_option(name, val)
            elif option['type'] == 'string':
                self.option_values[name] = value
                self.apply_option(name, value)

    def apply_option(self, name: str, value):
        """Apply option changes to engine"""
        if name == 'Hash':
            self.engine.hash_size = value
        elif name == 'Threads':
            self.engine.threads = value
        elif name == 'Debug':
            self.debug = value
            self.engine.debug = value

    def handle_register(self, args):
        """Handle 'register' command (registration not required)"""
        pass  # Registration not implemented

    def handle_ucinewgame(self):
        """Handle 'ucinewgame' command"""
        self.engine.new_game()
        self.board = chess.Board()

    def handle_position(self, args):
        """Handle 'position' command"""
        if not args:
            return

        if args[0] == 'startpos':
            self.board = chess.Board()
            moves_start = 1
        elif args[0] == 'fen':
            # Find where moves start
            moves_start = None
            for i, arg in enumerate(args[1:], 1):
                if arg == 'moves':
                    fen_parts = args[1:i]
                    self.board = chess.Board(' '.join(fen_parts))
                    moves_start = i + 1
                    break

            if moves_start is None:
                # No moves, just FEN
                fen_parts = args[1:]
                self.board = chess.Board(' '.join(fen_parts))
                return
        else:
            return

        # Apply moves
        if moves_start < len(args) and args[moves_start] == 'moves':
            for move_str in args[moves_start + 1:]:
                try:
                    move = chess.Move.from_uci(move_str)
                    if move in self.board.legal_moves:
                        self.board.push(move)
                    else:
                        if self.debug:
                            self.send_info(f"Illegal move: {move_str}")
                        break
                except ValueError:
                    if self.debug:
                        self.send_info(f"Invalid move format: {move_str}")
                    break

    def handle_go(self, args):
        """Handle 'go' command - start search"""
        if self.searching:
            self.handle_stop()

        # Parse search parameters
        search_params = self.parse_go_command(args)

        # Start search in separate thread
        self.stop_search.clear()
        self.search_thread = threading.Thread(
            target=self.search_worker,
            args=(self.board.copy(), search_params)
        )
        self.search_thread.daemon = True
        self.search_thread.start()

    def parse_go_command(self, args) -> Dict[str, Any]:
        """Parse 'go' command parameters"""
        params = {}
        i = 0

        while i < len(args):
            arg = args[i].lower()

            if arg in ['wtime', 'btime', 'winc', 'binc', 'movetime', 'nodes', 'mate', 'depth', 'movestogo']:
                if i + 1 < len(args):
                    try:
                        params[arg] = int(args[i + 1])
                        i += 2
                    except ValueError:
                        i += 1
                else:
                    i += 1
            elif arg in ['infinite', 'ponder']:
                params[arg] = True
                i += 1
            elif arg == 'searchmoves':
                # Collect search moves
                moves = []
                i += 1
                while i < len(args) and not args[i].startswith('-'):
                    try:
                        move = chess.Move.from_uci(args[i])
                        moves.append(move)
                        i += 1
                    except ValueError:
                        break
                params['searchmoves'] = moves
            else:
                i += 1

        return params

    def search_worker(self, board: chess.Board, params: Dict[str, Any]):
        """Worker thread for search"""
        self.searching = True

        try:
            # Create time control for engine
            time_control = {}

            if 'movetime' in params:
                time_control['movetime'] = params['movetime']
            else:
                if board.turn == chess.WHITE:
                    if 'wtime' in params:
                        time_control['wtime'] = params['wtime']
                    if 'winc' in params:
                        time_control['winc'] = params['winc']
                else:
                    if 'btime' in params:
                        time_control['btime'] = params['btime']
                    if 'binc' in params:
                        time_control['binc'] = params['binc']

                if 'movestogo' in params:
                    time_control['movestogo'] = params['movestogo']

            if 'depth' in params:
                time_control['depth'] = params['depth']
            if 'nodes' in params:
                time_control['nodes'] = params['nodes']
            if 'infinite' in params:
                time_control['infinite'] = True

            time_control['side'] = board.turn

            # Search for best move
            start_time = time.time()

            # Set up search monitoring
            original_debug = self.engine.debug
            if not self.debug:
                self.engine.debug = False

            # Get best move
            best_move = self.engine.get_best_move(board, time_control)

            # Restore debug setting
            self.engine.debug = original_debug

            if not self.stop_search.is_set() and best_move:
                # Send search info
                search_time = time.time() - start_time
                info = self.engine.get_engine_info()

                self.send_info(
                    f"depth {info['depth']} "
                    f"nodes {info['nodes']} "
                    f"time {int(search_time * 1000)} "
                    f"nps {int(info['nps'])} "
                    f"score cp {info['score']} "
                    f"pv {best_move}"
                )

                # Send best move
                self.send(f"bestmove {best_move}")
            elif not self.stop_search.is_set():
                # No move found - this shouldn't happen
                legal_moves = list(board.legal_moves)
                if legal_moves:
                    self.send(f"bestmove {legal_moves[0]}")
                else:
                    self.send("bestmove (none)")

        except Exception as e:
            if self.debug:
                self.send_info(f"Search error: {e}")

            # Send a legal move as fallback
            legal_moves = list(board.legal_moves)
            if legal_moves:
                self.send(f"bestmove {legal_moves[0]}")
            else:
                self.send("bestmove (none)")

        finally:
            self.searching = False

    def handle_stop(self):
        """Handle 'stop' command"""
        self.stop_search.set()
        if self.search_thread and self.search_thread.is_alive():
            self.search_thread.join(timeout=1.0)
        self.searching = False

    def handle_ponderhit(self):
        """Handle 'ponderhit' command"""
        # Pondering not implemented yet
        pass

    def handle_quit(self):
        """Handle 'quit' command"""
        self.handle_stop()
        sys.exit(0)

    def send(self, message: str):
        """Send message to UCI interface"""
        print(message)
        sys.stdout.flush()

    def send_info(self, message: str):
        """Send info message to UCI interface"""
        self.send(f"info string {message}")


def main():
    """Main entry point for UCI engine"""
    engine = UCIEngine()
    engine.uci_loop()


if __name__ == "__main__":
    main()
