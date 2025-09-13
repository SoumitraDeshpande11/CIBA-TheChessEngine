"""
Phase 8 Web Interface Package - Project Arceus Chess Engine
Real-time web interface for chess engine interaction and analysis.
"""

from .app import create_app, socketio

__version__ = "8.0.0"
__author__ = "Project Arceus Team"
__description__ = "Real-time web interface for Phase 8 chess engine"

__all__ = [
    'create_app',
    'socketio'
]
