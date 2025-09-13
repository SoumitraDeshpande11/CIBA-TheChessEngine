import tkinter as tk
from tkinter import ttk, messagebox
import chess
import chess.svg
from PIL import Image, ImageTk
from cairosvg import svg2png
import io
from typing import Optional, Dict, List
from ciba_interface import CIBAInterface
import threading
import queue
import time

class CIBAGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("CIBA Chess Engine")
        
        # Initialize engine
        self.engine = CIBAInterface({
            'threads': 4,
            'hash': 128,
            'use_book': True
        })
        
        # Game state
        self.board = chess.Board()
        self.selected_square = None
        self.legal_moves = {}
        self.move_history = []
        self.thinking = False
        
        # Message queue for engine communication
        self.engine_queue = queue.Queue()
        
        self._setup_gui()
        self._setup_engine_thread()
        
    def _setup_gui(self):
        """Setup GUI components"""
        # Main layout
        self.main_frame = ttk.Frame(self.root)
        self.main_frame.pack(expand=True, fill='both', padx=10, pady=10)
        
        # Left panel (board and controls)
        self.left_panel = ttk.Frame(self.main_frame)
        self.left_panel.pack(side='left', padx=5)
        
        # Board canvas
        self.board_size = 600
        self.square_size = self.board_size // 8
        self.canvas = tk.Canvas(
            self.left_panel,
            width=self.board_size,
            height=self.board_size
        )
        self.canvas.pack()
        
        # Bind mouse events
        self.canvas.bind('<Button-1>', self._on_square_click)
        
        # Control buttons
        self.control_frame = ttk.Frame(self.left_panel)
        self.control_frame.pack(fill='x', pady=5)
        
        ttk.Button(
            self.control_frame,
            text="New Game",
            command=self._new_game
        ).pack(side='left', padx=2)
        
        ttk.Button(
            self.control_frame,
            text="Flip Board",
            command=self._flip_board
        ).pack(side='left', padx=2)
        
        ttk.Button(
            self.control_frame,
            text="Engine Move",
            command=self._get_engine_move
        ).pack(side='left', padx=2)
        
        # Right panel (info and settings)
        self.right_panel = ttk.Frame(self.main_frame)
        self.right_panel.pack(side='right', padx=5)
        
        # Engine info
        self.info_frame = ttk.LabelFrame(self.right_panel, text="Engine Info")
        self.info_frame.pack(fill='x', pady=5)
        
        self.eval_label = ttk.Label(self.info_frame, text="Evaluation: 0.0")
        self.eval_label.pack()
        
        self.depth_label = ttk.Label(self.info_frame, text="Depth: 0")
        self.depth_label.pack()
        
        self.nps_label = ttk.Label(self.info_frame, text="NPS: 0")
        self.nps_label.pack()
        
        # Move history
        self.history_frame = ttk.LabelFrame(self.right_panel, text="Move History")
        self.history_frame.pack(fill='both', expand=True, pady=5)
        
        self.history_text = tk.Text(self.history_frame, width=20, height=20)
        self.history_text.pack(fill='both', expand=True)
        
        # Settings
        self.settings_frame = ttk.LabelFrame(self.right_panel, text="Settings")
        self.settings_frame.pack(fill='x', pady=5)
        
        ttk.Label(self.settings_frame, text="Depth:").pack()
        self.depth_var = tk.StringVar(value="20")
        ttk.Entry(
            self.settings_frame,
            textvariable=self.depth_var
        ).pack(fill='x')
        
        ttk.Label(self.settings_frame, text="Time per move (ms):").pack()
        self.time_var = tk.StringVar(value="1000")
        ttk.Entry(
            self.settings_frame,
            textvariable=self.time_var
        ).pack(fill='x')
        
        # Draw initial position
        self._update_board()
        
    def _setup_engine_thread(self):
        """Setup background thread for engine"""
        def engine_worker():
            while True:
                if not self.engine_queue.empty():
                    task = self.engine_queue.get()
                    if task['type'] == 'move':
                        move = self.engine.get_best_move(
                            self.board,
                            depth=int(self.depth_var.get()),
                            time_ms=int(self.time_var.get())
                        )
                        if move:
                            self.root.after(0, self._make_move, move)
                            
                time.sleep(0.1)
                
        self.engine_thread = threading.Thread(
            target=engine_worker,
            daemon=True
        )
        self.engine_thread.start()
        
    def _update_board(self):
        """Update board display"""
        self.canvas.delete('all')
        
        # Draw squares
        for rank in range(8):
            for file in range(8):
                x1 = file * self.square_size
                y1 = (7 - rank) * self.square_size
                x2 = x1 + self.square_size
                y2 = y1 + self.square_size
                
                color = '#F0D9B5' if (rank + file) % 2 == 0 else '#B58863'
                
                # Highlight selected square
                if self.selected_square == rank * 8 + file:
                    color = '#646B40'
                    
                # Highlight legal moves
                if rank * 8 + file in self.legal_moves:
                    color = '#AAB44F'
                    
                self.canvas.create_rectangle(
                    x1, y1, x2, y2,
                    fill=color,
                    outline=''
                )
                
        # Draw pieces
        for square in chess.SQUARES:
            piece = self.board.piece_at(square)
            if piece:
                self._draw_piece(piece, square)
                
    def _draw_piece(self, piece: chess.Piece, square: int):
        """Draw a chess piece"""
        file = chess.square_file(square)
        rank = chess.square_rank(square)
        
        x = file * self.square_size
        y = (7 - rank) * self.square_size
        
        # Convert piece to SVG then to PNG
        svg = chess.svg.piece(piece)
        png_data = svg2png(bytestring=svg.encode('utf-8'))
        
        # Create PhotoImage
        image = Image.open(io.BytesIO(png_data))
        image = image.resize((self.square_size, self.square_size))
        photo = ImageTk.PhotoImage(image)
        
        # Store reference to prevent garbage collection
        self.canvas.images = getattr(self.canvas, 'images', {})
        self.canvas.images[square] = photo
        
        # Draw piece
        self.canvas.create_image(x, y, image=photo, anchor='nw')
        
    def _on_square_click(self, event):
        """Handle square clicks"""
        if self.thinking:
            return
            
        file = event.x // self.square_size
        rank = 7 - (event.y // self.square_size)
        square = rank * 8 + file
        
        if self.selected_square is None:
            # Select piece
            piece = self.board.piece_at(square)
            if piece and piece.color == self.board.turn:
                self.selected_square = square
                self.legal_moves = {
                    move.to_square: move
                    for move in self.board.legal_moves
                    if move.from_square == square
                }
        else:
            # Make move if legal
            if square in self.legal_moves:
                self._make_move(self.legal_moves[square])
                
            self.selected_square = None
            self.legal_moves = {}
            
        self._update_board()
        
    def _make_move(self, move: chess.Move):
        """Make a move on the board"""
        self.board.push(move)
        self.move_history.append(move)
        self._update_history()
        self._update_board()
        
        # Get engine response
        if not self.board.is_game_over():
            self.thinking = True
            self.engine_queue.put({'type': 'move'})
            
    def _update_history(self):
        """Update move history display"""
        self.history_text.delete('1.0', tk.END)
        for i, move in enumerate(self.move_history):
            if i % 2 == 0:
                self.history_text.insert(tk.END, f"{i//2 + 1}. {move} ")
            else:
                self.history_text.insert(tk.END, f"{move}\n")
                
    def run(self):
        """Start the GUI"""
        self.root.mainloop() 