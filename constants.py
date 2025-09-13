# Chess Engine Constants and Configuration

# Piece values in centipawns
PIECE_VALUES = {
    'pawn': 100,
    'knight': 320,
    'bishop': 330,
    'rook': 500,
    'queen': 900,
    'king': 20000
}

# Piece square tables for positional evaluation
# Values are from white's perspective (positive = good for white)

PAWN_TABLE = [
    0,  0,  0,  0,  0,  0,  0,  0,
    50, 50, 50, 50, 50, 50, 50, 50,
    10, 10, 20, 30, 30, 20, 10, 10,
    5,  5, 10, 25, 25, 10,  5,  5,
    0,  0,  0, 20, 20,  0,  0,  0,
    5, -5,-10,  0,  0,-10, -5,  5,
    5, 10, 10,-20,-20, 10, 10,  5,
    0,  0,  0,  0,  0,  0,  0,  0
]

KNIGHT_TABLE = [
    -50,-40,-30,-30,-30,-30,-40,-50,
    -40,-20,  0,  0,  0,  0,-20,-40,
    -30,  0, 10, 15, 15, 10,  0,-30,
    -30,  5, 15, 20, 20, 15,  5,-30,
    -30,  0, 15, 20, 20, 15,  0,-30,
    -30,  5, 10, 15, 15, 10,  5,-30,
    -40,-20,  0,  5,  5,  0,-20,-40,
    -50,-40,-30,-30,-30,-30,-40,-50
]

BISHOP_TABLE = [
    -20,-10,-10,-10,-10,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5, 10, 10,  5,  0,-10,
    -10,  5,  5, 10, 10,  5,  5,-10,
    -10,  0, 10, 10, 10, 10,  0,-10,
    -10, 10, 10, 10, 10, 10, 10,-10,
    -10,  5,  0,  0,  0,  0,  5,-10,
    -20,-10,-10,-10,-10,-10,-10,-20
]

ROOK_TABLE = [
    0,  0,  0,  0,  0,  0,  0,  0,
    5, 10, 10, 10, 10, 10, 10,  5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    0,  0,  0,  5,  5,  0,  0,  0
]

QUEEN_TABLE = [
    -20,-10,-10, -5, -5,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5,  5,  5,  5,  0,-10,
    -5,  0,  5,  5,  5,  5,  0, -5,
    0,  0,  5,  5,  5,  5,  0, -5,
    -10,  5,  5,  5,  5,  5,  0,-10,
    -10,  0,  5,  0,  0,  0,  0,-10,
    -20,-10,-10, -5, -5,-10,-10,-20
]

KING_TABLE_MIDDLEGAME = [
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -20,-30,-30,-40,-40,-30,-30,-20,
    -10,-20,-20,-20,-20,-20,-20,-10,
    20, 20,  0,  0,  0,  0, 20, 20,
    20, 30, 10,  0,  0, 10, 30, 20
]

KING_TABLE_ENDGAME = [
    -50,-40,-30,-20,-20,-30,-40,-50,
    -30,-20,-10,  0,  0,-10,-20,-30,
    -30,-10, 20, 30, 30, 20,-10,-30,
    -30,-10, 30, 40, 40, 30,-10,-30,
    -30,-10, 30, 40, 40, 30,-10,-30,
    -30,-10, 20, 30, 30, 20,-10,-30,
    -30,-30,  0,  0,  0,  0,-30,-30,
    -50,-30,-30,-30,-30,-30,-30,-50
]

# Search parameters
INFINITY = 32000
MATE_VALUE = 31000
MAX_DEPTH = 64
MAX_PLY = 100

# Time management
DEFAULT_MOVE_TIME = 1.0  # seconds
TIME_BUFFER = 0.1  # seconds to reserve

# Transposition table
TT_SIZE = 1024 * 1024  # 1M entries
TT_EXACT = 0
TT_ALPHA = 1
TT_BETA = 2

# Move ordering scores
SCORE_PV = 2000000
SCORE_CAPTURE = 1000000
SCORE_KILLER_1 = 900000
SCORE_KILLER_2 = 800000
SCORE_COUNTER = 700000
SCORE_HISTORY_MAX = 600000

# Search parameters
NULL_MOVE_R = 2  # Null move reduction
LMR_DEPTH = 3    # Late move reduction minimum depth
LMR_MOVES = 4    # Late move reduction minimum moves
FUTILITY_MARGIN = 200  # Futility pruning margin
RAZOR_MARGIN = 300     # Razoring margin

# Evaluation weights
MOBILITY_WEIGHT = 4
PAWN_STRUCTURE_WEIGHT = 10
KING_SAFETY_WEIGHT = 20
DEVELOPMENT_WEIGHT = 5

# Opening book
MAX_OPENING_PLY = 20

# UCI options
DEFAULT_HASH = 128  # MB
DEFAULT_THREADS = 1
DEFAULT_MULTIPV = 1

# File paths
PATHS = {
    'opening_book': 'data/opening_book.bin',
    'endgame_tables': 'data/syzygy/',
    'neural_network': 'models/ciba_net.pt',
    'training_data': 'data/training/',
    'logs': 'logs/',
    'games': 'games/'
}

# Training configuration
TRAINING_CONFIG = {
    'batch_size': 1024,
    'learning_rate': 0.001,
    'epochs': 100,
    'validation_split': 0.1,
    'early_stopping_patience': 10
}

# Search configuration
SEARCH_CONFIG = {
    'aspiration_window': 25,
    'minimum_search_depth': 4,
    'maximum_search_depth': MAX_DEPTH,
    'quiescence_depth': 16,
    'selective_depth': 32
}

# Evaluation configuration
EVAL_CONFIG = {
    'use_nnue': False,  # Will be enabled when NNUE is implemented
    'use_classical': True,
    'blend_ratio': 0.5,  # When both are used
    'endgame_material_threshold': 1300  # When to consider position as endgame
}

# Piece type mappings for compatibility
PIECE_TYPE_MAP = {
    'pawn': 1,
    'knight': 2,
    'bishop': 3,
    'rook': 4,
    'queen': 5,
    'king': 6
}

# Color mappings
WHITE = 0
BLACK = 1

# Square mappings (for 8x8 board)
def square_to_index(file, rank):
    """Convert file (0-7) and rank (0-7) to array index"""
    return rank * 8 + file

def index_to_square(index):
    """Convert array index to file and rank"""
    return index % 8, index // 8

# Utility functions for piece square tables
def flip_table(table):
    """Flip a piece square table for black pieces"""
    return [table[56 + i % 8 - 8 * (i // 8)] for i in range(64)]

# Get piece square table by piece type
PIECE_SQUARE_TABLES = {
    'pawn': PAWN_TABLE,
    'knight': KNIGHT_TABLE,
    'bishop': BISHOP_TABLE,
    'rook': ROOK_TABLE,
    'queen': QUEEN_TABLE,
    'king': KING_TABLE_MIDDLEGAME  # Will switch to endgame table when appropriate
}

# Debug flags
DEBUG_SEARCH = False
DEBUG_EVAL = False
DEBUG_MOVE_ORDERING = False
DEBUG_TIME_MANAGEMENT = False
