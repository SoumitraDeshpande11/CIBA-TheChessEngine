"""
FastAPI Backend Server for Chess Search Tree Visualization

This server provides WebSocket endpoints for real-time search tree streaming
and REST APIs for engine control and data access.
"""

import asyncio
import json
import logging
import math
import time
from typing import Dict, List, Optional, Set, Any
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
import chess

from instrumented_engine import InstrumentedChessEngine, SearchTreeCapture
from protocol import search_tree_protocol, SearchEvent


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def sanitize_for_json(obj: Any) -> Any:
    """Sanitize data to be JSON-compliant by handling inf, -inf, and NaN values"""
    if isinstance(obj, dict):
        return {k: sanitize_for_json(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [sanitize_for_json(item) for item in obj]
    elif isinstance(obj, float):
        if math.isinf(obj):
            return 999999 if obj > 0 else -999999
        elif math.isnan(obj):
            return 0
        return obj
    else:
        return obj


class ConnectionManager:
    """Manages WebSocket connections and broadcasting"""

    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.connection_info: Dict[WebSocket, Dict] = {}

    async def connect(self, websocket: WebSocket, client_info: Dict = None):
        """Accept a new WebSocket connection"""
        await websocket.accept()
        self.active_connections.append(websocket)
        self.connection_info[websocket] = client_info or {}
        logger.info(f"Client connected. Total connections: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection"""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        if websocket in self.connection_info:
            del self.connection_info[websocket]
        logger.info(f"Client disconnected. Total connections: {len(self.active_connections)}")

    async def send_personal_message(self, message: str, websocket: WebSocket):
        """Send message to a specific connection"""
        try:
            await websocket.send_text(message)
        except Exception as e:
            logger.error(f"Error sending personal message: {e}")
            self.disconnect(websocket)

    async def broadcast(self, message: str):
        """Broadcast message to all connected clients"""
        if not self.active_connections:
            return

        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                logger.error(f"Error broadcasting to client: {e}")
                disconnected.append(connection)

        # Clean up disconnected clients
        for connection in disconnected:
            self.disconnect(connection)

    def broadcast_events_sync(self, events: List[SearchEvent]):
        """Synchronous wrapper for broadcasting search events"""
        import asyncio
        try:
            # Get the current event loop or create a new one
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # If loop is running, schedule the coroutine
                asyncio.create_task(self.broadcast_events_async(events))
            else:
                # If no loop is running, run it
                loop.run_until_complete(self.broadcast_events_async(events))
        except RuntimeError:
            # No event loop, create a new one
            asyncio.run(self.broadcast_events_async(events))

    async def broadcast_events_async(self, events: List[SearchEvent]):
        """Broadcast search events to all clients"""
        if not events or not self.active_connections:
            return

        # Convert events to JSON
        event_data = []
        for event in events:
            try:
                event_dict = event.to_dict() if hasattr(event, 'to_dict') else event.__dict__
                event_data.append(sanitize_for_json(event_dict))
            except Exception as e:
                logger.error(f"Error converting event to dict: {e}")
                continue

        if event_data:
            message_data = sanitize_for_json({
                'type': 'search_events',
                'events': event_data,
                'timestamp': time.time()
            })
            message = json.dumps(message_data)
            await self.broadcast(message)


# Global instances
manager = ConnectionManager()
engine = InstrumentedChessEngine()
search_capture = SearchTreeCapture()


# Pydantic models for API
class SearchRequest(BaseModel):
    fen: str
    depth: int = 6
    time_limit: Optional[float] = None


class MoveRequest(BaseModel):
    fen: str
    move: str


class EngineConfig(BaseModel):
    use_advanced_search: bool = True
    use_advanced_pruning: bool = True
    use_iid: bool = True


# Lifespan management
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan events"""
    logger.info("Starting Chess Engine Visualization Server...")

    # Subscribe to search events for broadcasting
    search_tree_protocol.subscribe_to_events(manager.broadcast_events_sync)

    yield

    logger.info("Shutting down Chess Engine Visualization Server...")


# Create FastAPI app
app = FastAPI(
    title="Chess Search Tree Visualizer",
    description="Real-time visualization of chess engine search trees",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time search tree updates"""
    client_info = {
        'connect_time': time.time(),
        'client_ip': websocket.client.host if websocket.client else 'unknown'
    }

    await manager.connect(websocket, client_info)

    try:
        while True:
            # Wait for client messages
            data = await websocket.receive_text()

            try:
                message = json.loads(data)
                message_type = message.get('type')

                if message_type == 'ping':
                    await manager.send_personal_message(
                        json.dumps({'type': 'pong', 'timestamp': time.time()}),
                        websocket
                    )

                elif message_type == 'subscribe':
                    # Client subscribes to specific search events
                    search_id = message.get('search_id')
                    await manager.send_personal_message(
                        json.dumps({
                            'type': 'subscription_confirmed',
                            'search_id': search_id
                        }),
                        websocket
                    )

                elif message_type == 'get_status':
                    # Send current engine status
                    stats = engine.get_engine_stats()
                    response_data = sanitize_for_json({
                        'type': 'engine_status',
                        'stats': stats
                    })
                    await manager.send_personal_message(
                        json.dumps(response_data),
                        websocket
                    )

            except json.JSONDecodeError:
                await manager.send_personal_message(
                    json.dumps({'type': 'error', 'message': 'Invalid JSON'}),
                    websocket
                )

    except WebSocketDisconnect:
        manager.disconnect(websocket)


@app.get("/")
async def root():
    """Serve the main visualization page"""
    return FileResponse("../frontend/index.html")


@app.post("/api/search")
async def start_search(request: SearchRequest):
    """Start a new search with visualization"""
    try:
        # Parse FEN and create board
        board = chess.Board(request.fen)

        # Start search with visualization
        search_start_time = time.time()
        best_move, best_score = engine.search_with_visualization(
            board, request.depth, request.time_limit
        )
        search_time = time.time() - search_start_time

        # Get engine stats
        stats = engine.get_engine_stats()

        response_data = {
            'success': True,
            'best_move': best_move.uci() if best_move else None,
            'best_move_san': board.san(best_move) if best_move else None,
            'score': best_score,
            'search_time': search_time,
            'search_id': engine.current_search_id,
            'stats': stats
        }

        # Sanitize the response to handle inf/nan values
        return sanitize_for_json(response_data)

    except Exception as e:
        logger.error(f"Search error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/make_move")
async def make_move(request: MoveRequest):
    """Make a move and return the new position"""
    try:
        board = chess.Board(request.fen)
        move = chess.Move.from_uci(request.move)

        if move not in board.legal_moves:
            raise HTTPException(status_code=400, detail="Illegal move")

        board.push(move)

        return {
            'success': True,
            'new_fen': board.fen(),
            'move_san': board.san(move),
            'is_check': board.is_check(),
            'is_checkmate': board.is_checkmate(),
            'is_stalemate': board.is_stalemate(),
            'legal_moves': [move.uci() for move in board.legal_moves]
        }

    except Exception as e:
        logger.error(f"Move error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/legal_moves/{fen}")
async def get_legal_moves(fen: str):
    """Get legal moves for a position"""
    try:
        # URL decode FEN
        import urllib.parse
        fen = urllib.parse.unquote(fen)

        board = chess.Board(fen)
        legal_moves = []

        for move in board.legal_moves:
            legal_moves.append({
                'uci': move.uci(),
                'san': board.san(move),
                'from': chess.square_name(move.from_square),
                'to': chess.square_name(move.to_square)
            })

        return {
            'legal_moves': legal_moves,
            'position_info': {
                'turn': 'white' if board.turn else 'black',
                'is_check': board.is_check(),
                'is_checkmate': board.is_checkmate(),
                'is_stalemate': board.is_stalemate()
            }
        }

    except Exception as e:
        logger.error(f"Legal moves error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/engine/config")
async def get_engine_config():
    """Get current engine configuration"""
    response_data = {
        'use_advanced_search': engine.base_engine.use_advanced_search,
        'use_advanced_pruning': engine.base_engine.use_advanced_pruning,
        'use_iid': engine.base_engine.use_iid,
        'stats': engine.get_engine_stats()
    }
    return sanitize_for_json(response_data)


@app.post("/api/engine/config")
async def set_engine_config(config: EngineConfig):
    """Update engine configuration"""
    try:
        engine.base_engine.use_advanced_search = config.use_advanced_search
        engine.base_engine.use_advanced_pruning = config.use_advanced_pruning
        engine.base_engine.use_iid = config.use_iid

        return {
            'success': True,
            'config': {
                'use_advanced_search': config.use_advanced_search,
                'use_advanced_pruning': config.use_advanced_pruning,
                'use_iid': config.use_iid
            }
        }
    except Exception as e:
        logger.error(f"Config error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/search/{search_id}/tree")
async def get_search_tree(search_id: str):
    """Get complete search tree data for a search"""
    try:
        tree_data = search_capture.get_search_tree(search_id)
        response_data = {
            'success': True,
            'tree': tree_data
        }
        return sanitize_for_json(response_data)
    except Exception as e:
        logger.error(f"Tree data error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/stats")
async def get_server_stats():
    """Get server statistics"""
    response_data = {
        'connected_clients': len(manager.active_connections),
        'engine_stats': engine.get_engine_stats(),
        'captured_events': len(search_capture.captured_events),
        'active_searches': len(search_tree_protocol.active_searches)
    }
    return sanitize_for_json(response_data)


@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        'status': 'healthy',
        'timestamp': time.time(),
        'engine_ready': engine is not None
    }


# Mount static files for frontend
app.mount("/static", StaticFiles(directory="../frontend/static"), name="static")


# Error handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return HTMLResponse(
        content="<h1>404 - Page Not Found</h1><p>The requested resource was not found.</p>",
        status_code=404
    )


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    return HTMLResponse(
        content="<h1>500 - Internal Server Error</h1><p>An internal error occurred.</p>",
        status_code=500
    )


def main():
    """Run the server"""
    print("Starting Chess Search Tree Visualization Server...")
    print("Open http://localhost:8000 in your browser")

    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )


if __name__ == "__main__":
    main()
