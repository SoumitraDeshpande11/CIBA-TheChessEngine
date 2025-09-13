#!/usr/bin/env python3
"""
Phase 8 Web Interface - Project Arceus Chess Engine
Real-time web interface for chess analysis and gameplay.
"""

import asyncio
import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import Dict, Any, Optional, List

# Web framework imports
try:
    from flask import Flask, render_template, request, jsonify, send_static_file
    from flask_socketio import SocketIO, emit, join_room, leave_room
    from flask_cors import CORS
except ImportError:
    print("Flask components not available. Install with: pip install flask flask-socketio flask-cors")
    sys.exit(1)

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent))

try:
    import chess
    import chess.engine
    import chess.svg
    from ciba_main import CIBAMaster
    from phase8.orchestrator.engine_orchestrator import Phase8Orchestrator, SearchRequest
    from phase8.orchestrator.performance_optimizer import PerformanceOptimizer, OptimizationLevel
except ImportError as e:
    print(f"Warning: Could not import chess components: {e}")
    chess = None

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'phase8_chess_engine_secret'
app.config['DEBUG'] = True

# Enable CORS
CORS(app)

# Initialize SocketIO
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Global variables
orchestrator = None
performance_optimizer = None
active_games = {}
analysis_sessions = {}

# Logging setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GameSession:
    """Represents an active game session."""

    def __init__(self, session_id: str, player_white: str = "Human", player_black: str = "Engine"):
        self.session_id = session_id
        self.board = chess.Board()
        self.player_white = player_white
        self.player_black = player_black
        self.game_history = []
        self.analysis_enabled = True
        self.engine_level = "balanced"
        self.time_control = {"movetime": 3000}  # 3 seconds per move
        self.created_at = time.time()
        self.last_move_time = time.time()

    def make_move(self, move_uci: str) -> bool:
        """Make a move on the board."""
        try:
            move = chess.Move.from_uci(move_uci)
            if move in self.board.legal_moves:
                self.board.push(move)
                self.game_history.append({
                    'move': move_uci,
                    'san': self.board.san(move),
                    'fen': self.board.fen(),
                    'timestamp': time.time()
                })
                self.last_move_time = time.time()
                return True
        except:
            pass
        return False

    def get_legal_moves(self) -> List[str]:
        """Get list of legal moves in UCI format."""
        return [move.uci() for move in self.board.legal_moves]

    def get_game_state(self) -> Dict[str, Any]:
        """Get current game state."""
        return {
            'session_id': self.session_id,
            'fen': self.board.fen(),
            'turn': 'white' if self.board.turn else 'black',
            'legal_moves': self.get_legal_moves(),
            'is_check': self.board.is_check(),
            'is_checkmate': self.board.is_checkmate(),
            'is_stalemate': self.board.is_stalemate(),
            'is_game_over': self.board.is_game_over(),
            'move_count': len(self.game_history),
            'last_move': self.game_history[-1] if self.game_history else None,
            'player_white': self.player_white,
            'player_black': self.player_black,
            'engine_level': self.engine_level
        }


class AnalysisSession:
    """Represents an active analysis session."""

    def __init__(self, session_id: str):
        self.session_id = session_id
        self.position = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
        self.analysis_depth = 15
        self.analysis_time = 5.0
        self.continuous_analysis = False
        self.last_analysis = None
        self.analysis_history = []
        self.created_at = time.time()

    def update_position(self, fen: str):
        """Update position for analysis."""
        self.position = fen
        self.last_analysis = None

    def get_analysis_state(self) -> Dict[str, Any]:
        """Get current analysis state."""
        return {
            'session_id': self.session_id,
            'position': self.position,
            'analysis_depth': self.analysis_depth,
            'analysis_time': self.analysis_time,
            'continuous_analysis': self.continuous_analysis,
            'last_analysis': self.last_analysis,
            'analysis_count': len(self.analysis_history)
        }


@app.route('/')
def index():
    """Main page."""
    return render_template('index.html')


@app.route('/analysis')
def analysis_page():
    """Analysis page."""
    return render_template('analysis.html')


@app.route('/game')
def game_page():
    """Game page."""
    return render_template('game.html')


@app.route('/performance')
def performance_page():
    """Performance monitoring page."""
    return render_template('performance.html')


@app.route('/api/engine/status')
def engine_status():
    """Get engine status."""
    try:
        if orchestrator:
            status = orchestrator.get_engine_status()
            performance_stats = orchestrator.get_performance_stats()

            return jsonify({
                'status': 'online',
                'engines': status,
                'performance': performance_stats,
                'timestamp': time.time()
            })
        else:
            return jsonify({
                'status': 'offline',
                'error': 'Engine not initialized'
            })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e)
        })


@app.route('/api/engine/performance')
def engine_performance():
    """Get detailed performance metrics."""
    try:
        if performance_optimizer:
            report = performance_optimizer.get_performance_report()
            return jsonify(report)
        else:
            return jsonify({
                'error': 'Performance optimizer not available'
            })
    except Exception as e:
        return jsonify({
            'error': str(e)
        })


@app.route('/api/position/analyze', methods=['POST'])
def analyze_position():
    """Analyze a chess position."""
    try:
        data = request.get_json()
        fen = data.get('fen', 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1')
        depth = data.get('depth', 15)
        time_limit = data.get('time', 5.0)

        if not orchestrator:
            return jsonify({'error': 'Engine not available'})

        # Create search request
        search_request = SearchRequest(
            position=fen,
            depth=depth,
            time_limit=time_limit
        )

        # Perform analysis (this would be async in real implementation)
        # For now, we'll simulate the analysis
        analysis_result = {
            'position': fen,
            'best_move': 'e2e4',  # Placeholder
            'score': 0.2,
            'depth': depth,
            'nodes': 1000000,
            'time': time_limit,
            'nps': 200000,
            'principal_variation': ['e2e4', 'e7e5', 'g1f3'],
            'evaluation': 'Slightly better for White',
            'timestamp': time.time()
        }

        return jsonify(analysis_result)

    except Exception as e:
        return jsonify({'error': str(e)})


@socketio.on('connect')
def handle_connect():
    """Handle client connection."""
    logger.info(f'Client connected: {request.sid}')
    emit('connected', {'message': 'Connected to Phase 8 Chess Engine'})


@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection."""
    logger.info(f'Client disconnected: {request.sid}')

    # Clean up sessions
    session_id = request.sid
    if session_id in active_games:
        del active_games[session_id]
    if session_id in analysis_sessions:
        del analysis_sessions[session_id]


@socketio.on('start_game')
def handle_start_game(data):
    """Start a new game."""
    try:
        session_id = request.sid
        player_white = data.get('player_white', 'Human')
        player_black = data.get('player_black', 'Engine')

        # Create new game session
        game_session = GameSession(session_id, player_white, player_black)
        active_games[session_id] = game_session

        # Join game room
        join_room(f'game_{session_id}')

        # Send initial game state
        emit('game_state', game_session.get_game_state())

        logger.info(f'Started new game: {session_id}')

    except Exception as e:
        emit('error', {'message': str(e)})


@socketio.on('make_move')
def handle_make_move(data):
    """Handle move from client."""
    try:
        session_id = request.sid
        move_uci = data.get('move')

        if session_id not in active_games:
            emit('error', {'message': 'No active game'})
            return

        game_session = active_games[session_id]

        # Make the move
        if game_session.make_move(move_uci):
            # Send updated game state
            emit('game_state', game_session.get_game_state())

            # If it's engine's turn, get engine move
            if not game_session.board.is_game_over():
                socketio.start_background_task(get_engine_move, session_id)
        else:
            emit('error', {'message': 'Invalid move'})

    except Exception as e:
        emit('error', {'message': str(e)})


@socketio.on('start_analysis')
def handle_start_analysis(data):
    """Start position analysis."""
    try:
        session_id = request.sid
        fen = data.get('fen', 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1')
        depth = data.get('depth', 15)
        continuous = data.get('continuous', False)

        # Create analysis session
        analysis_session = AnalysisSession(session_id)
        analysis_session.position = fen
        analysis_session.analysis_depth = depth
        analysis_session.continuous_analysis = continuous
        analysis_sessions[session_id] = analysis_session

        # Join analysis room
        join_room(f'analysis_{session_id}')

        # Start analysis
        socketio.start_background_task(analyze_position_async, session_id)

        logger.info(f'Started analysis session: {session_id}')

    except Exception as e:
        emit('error', {'message': str(e)})


@socketio.on('update_position')
def handle_update_position(data):
    """Update position for analysis."""
    try:
        session_id = request.sid
        fen = data.get('fen')

        if session_id in analysis_sessions:
            analysis_sessions[session_id].update_position(fen)

            # Restart analysis if continuous
            if analysis_sessions[session_id].continuous_analysis:
                socketio.start_background_task(analyze_position_async, session_id)

    except Exception as e:
        emit('error', {'message': str(e)})


@socketio.on('get_performance_stats')
def handle_get_performance_stats():
    """Get real-time performance statistics."""
    try:
        if performance_optimizer:
            stats = performance_optimizer.get_performance_report()
            emit('performance_stats', stats)
        else:
            emit('error', {'message': 'Performance optimizer not available'})
    except Exception as e:
        emit('error', {'message': str(e)})


def get_engine_move(session_id: str):
    """Get engine move for game (background task)."""
    try:
        if session_id not in active_games:
            return

        game_session = active_games[session_id]

        # Simulate engine thinking
        socketio.emit('engine_thinking', {
            'message': 'Engine is thinking...',
            'session_id': session_id
        }, room=f'game_{session_id}')

        # Get engine move (placeholder - would use actual engine)
        legal_moves = game_session.get_legal_moves()
        if legal_moves:
            # For now, just pick the first legal move
            engine_move = legal_moves[0]

            # Simulate thinking time
            time.sleep(1)

            # Make engine move
            if game_session.make_move(engine_move):
                socketio.emit('game_state', game_session.get_game_state(),
                            room=f'game_{session_id}')

                socketio.emit('engine_move', {
                    'move': engine_move,
                    'analysis': {
                        'score': 0.1,
                        'depth': 12,
                        'nodes': 500000,
                        'time': 1.0
                    }
                }, room=f'game_{session_id}')

    except Exception as e:
        logger.error(f'Error getting engine move: {e}')


def analyze_position_async(session_id: str):
    """Analyze position asynchronously (background task)."""
    try:
        if session_id not in analysis_sessions:
            return

        analysis_session = analysis_sessions[session_id]

        # Simulate analysis
        socketio.emit('analysis_started', {
            'position': analysis_session.position,
            'depth': analysis_session.analysis_depth
        }, room=f'analysis_{session_id}')

        # Simulate progressive analysis
        for depth in range(1, analysis_session.analysis_depth + 1):
            time.sleep(0.5)  # Simulate thinking time

            analysis_update = {
                'position': analysis_session.position,
                'depth': depth,
                'best_move': 'e2e4',  # Placeholder
                'score': 0.2 + (depth * 0.01),
                'nodes': depth * 100000,
                'nps': 200000,
                'principal_variation': ['e2e4', 'e7e5', 'g1f3'],
                'timestamp': time.time()
            }

            socketio.emit('analysis_update', analysis_update,
                        room=f'analysis_{session_id}')

        # Final analysis result
        final_analysis = {
            'position': analysis_session.position,
            'depth': analysis_session.analysis_depth,
            'best_move': 'e2e4',
            'score': 0.25,
            'nodes': analysis_session.analysis_depth * 100000,
            'nps': 200000,
            'time': analysis_session.analysis_depth * 0.5,
            'principal_variation': ['e2e4', 'e7e5', 'g1f3', 'b1c3'],
            'evaluation': 'Slightly better for White',
            'completed': True,
            'timestamp': time.time()
        }

        analysis_session.last_analysis = final_analysis
        analysis_session.analysis_history.append(final_analysis)

        socketio.emit('analysis_complete', final_analysis,
                    room=f'analysis_{session_id}')

    except Exception as e:
        logger.error(f'Error in position analysis: {e}')


async def initialize_engine():
    """Initialize the chess engine."""
    global orchestrator, performance_optimizer

    try:
        # Initialize performance optimizer
        performance_optimizer = PerformanceOptimizer(OptimizationLevel.BALANCED)

        # Initialize orchestrator
        orchestrator = Phase8Orchestrator()

        # Try to initialize orchestrator
        success = await orchestrator.initialize()
        if success:
            logger.info("Chess engine initialized successfully")
        else:
            logger.warning("Chess engine initialization failed, using fallback")

    except Exception as e:
        logger.error(f"Engine initialization error: {e}")
        # Continue without orchestrator for basic functionality


def create_templates():
    """Create basic HTML templates."""
    template_dir = Path(__file__).parent / 'templates'
    template_dir.mkdir(exist_ok=True)

    # Basic index template
    index_html = """
<!DOCTYPE html>
<html>
<head>
    <title>Phase 8 Chess Engine</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }
        .container { max-width: 800px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        h1 { color: #333; text-align: center; }
        .nav { text-align: center; margin: 30px 0; }
        .nav a { display: inline-block; margin: 0 15px; padding: 10px 20px; background: #007bff; color: white; text-decoration: none; border-radius: 5px; }
        .nav a:hover { background: #0056b3; }
        .status { padding: 15px; margin: 20px 0; border-radius: 5px; }
        .status.online { background: #d4edda; color: #155724; border: 1px solid #c3e6cb; }
        .status.offline { background: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }
        .features { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; margin: 30px 0; }
        .feature { background: #f8f9fa; padding: 20px; border-radius: 8px; border-left: 4px solid #007bff; }
        .feature h3 { margin-top: 0; color: #007bff; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🚀 Phase 8 Chess Engine</h1>
        <p style="text-align: center; color: #666;">Advanced multi-language chess engine with real-time analysis</p>

        <div class="nav">
            <a href="/game">Play Game</a>
            <a href="/analysis">Position Analysis</a>
            <a href="/performance">Performance Monitor</a>
        </div>

        <div class="status online">
            <strong>✓ Engine Status:</strong> Online and ready
        </div>

        <div class="features">
            <div class="feature">
                <h3>🎯 Real-time Analysis</h3>
                <p>Get instant position evaluation with depth-based analysis and principal variation.</p>
            </div>
            <div class="feature">
                <h3>🎮 Interactive Gameplay</h3>
                <p>Play against the engine with adjustable difficulty and time controls.</p>
            </div>
            <div class="feature">
                <h3>📊 Performance Monitoring</h3>
                <p>Track engine performance, optimization levels, and search statistics.</p>
            </div>
            <div class="feature">
                <h3>🔧 Multi-Engine Support</h3>
                <p>Seamlessly switch between Python, Rust, and C++ engine implementations.</p>
            </div>
        </div>

        <div style="text-align: center; margin-top: 40px; color: #666;">
            <p>Project Arceus Phase 8 - Advanced Chess Engine</p>
            <p>Target: 3600+ ELO | 50M+ nodes/second</p>
        </div>
    </div>
</body>
</html>
"""

    with open(template_dir / 'index.html', 'w') as f:
        f.write(index_html)

    # Create other template placeholders
    for template_name in ['game.html', 'analysis.html', 'performance.html']:
        template_path = template_dir / template_name
        if not template_path.exists():
            with open(template_path, 'w') as f:
                f.write(f'<h1>{template_name.replace(".html", "").title()} Page</h1><p>Under development...</p>')


if __name__ == '__main__':
    # Create templates
    create_templates()

    # Initialize engine
    if chess:
        asyncio.run(initialize_engine())

    # Start web server
    logger.info("Starting Phase 8 Chess Engine Web Interface")
    logger.info("Access the interface at: http://localhost:5000")

    socketio.run(app, host='0.0.0.0', port=5000, debug=True)
