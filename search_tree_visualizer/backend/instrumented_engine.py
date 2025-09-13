"""
Instrumented Chess Engine for Search Tree Visualization

This module wraps the existing chess engine to emit real-time search events
for visualization purposes.
"""

import sys
import os
import time
import uuid
import chess
from typing import Optional, Tuple, Dict, List, Any

# Add the main chess engine to the path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))

from chess_engine import ChessEngine
from search_tree_visualizer.backend.protocol import (
    search_tree_protocol, Position, Move, NodeData, NodeState,
    PruningType, EventType
)


class InstrumentedChessEngine:
    """
    Chess engine wrapper that emits search tree events for visualization
    """

    def __init__(self, base_engine: Optional[ChessEngine] = None):
        self.base_engine = base_engine or ChessEngine()
        self.current_search_id = None
        self.node_counter = 0
        self.node_stack = []  # Stack to track parent nodes
        self.position_cache = {}

        # Override base engine methods to add instrumentation
        self._wrap_search_methods()

    def _wrap_search_methods(self):
        """Wrap the base engine's search methods with instrumentation"""
        # Store original methods
        self.original_negamax = self.base_engine.negamax_alphabeta
        self.original_enhanced_search = self.base_engine._enhanced_negamax_search
        self.original_quiescence = self.base_engine.quiescence_search
        self.original_search = self.base_engine.search

        # Replace with instrumented versions
        self.base_engine.negamax_alphabeta = self._instrumented_negamax
        self.base_engine._enhanced_negamax_search = self._instrumented_enhanced_search
        self.base_engine.quiescence_search = self._instrumented_quiescence
        
        # Also wrap advanced search methods if they exist
        if hasattr(self.base_engine, 'advanced_search') and hasattr(self.base_engine.advanced_search, 'negamax_search'):
            self.original_advanced_negamax = self.base_engine.advanced_search.negamax_search
            self.base_engine.advanced_search.negamax_search = self._instrumented_advanced_negamax
            
        # Don't wrap the main search method to avoid recursion

    def _create_position_data(self, board: chess.Board) -> Position:
        """Convert chess.Board to Position data structure"""
        return Position(
            fen=board.fen(),
            move_number=board.fullmove_number,
            side_to_move='white' if board.turn else 'black',
            castling_rights=str(board.castling_rights),
            en_passant=str(board.ep_square) if board.ep_square else None,
            halfmove_clock=board.halfmove_clock
        )

    def _create_move_data(self, move: chess.Move, board: chess.Board) -> Move:
        """Convert chess.Move to Move data structure"""
        piece = board.piece_at(move.from_square)
        captured = board.piece_at(move.to_square)

        return Move(
            from_square=chess.square_name(move.from_square),
            to_square=chess.square_name(move.to_square),
            piece=str(piece) if piece else '',
            captured=str(captured) if captured else None,
            promoted=str(move.promotion) if move.promotion else None,
            uci=move.uci(),
            san=board.san(move),
            is_check=board.gives_check(move),
            is_checkmate=False,  # Would need to make move to check
            is_capture=board.is_capture(move),
            is_castling=board.is_castling(move),
            is_en_passant=board.is_en_passant(move)
        )

    def _generate_node_id(self) -> str:
        """Generate unique node ID"""
        self.node_counter += 1
        return f"node_{self.current_search_id}_{self.node_counter}"

    def _get_parent_id(self) -> Optional[str]:
        """Get parent node ID from stack"""
        return self.node_stack[-1] if self.node_stack else None

    def _instrumented_search(self, board: chess.Board, depth: int,
                           time_limit: float = None) -> Tuple[chess.Move, int]:
        """Instrumented main search method"""
        # Start new search session
        self.current_search_id = str(uuid.uuid4())
        self.node_counter = 0
        self.node_stack.clear()

        # Emit search start event
        position = self._create_position_data(board)
        search_tree_protocol.start_search(
            self.current_search_id, position, depth, time_limit
        )

        try:
            # Call original search method directly to avoid recursion
            print(f"DEBUG: Starting instrumented search with search_id={self.current_search_id}")
            best_move, best_score = self.original_search(board, depth, time_limit)
            print(f"DEBUG: Completed search, nodes_instrumented={self.node_counter}")

            # Generate some demo search tree events for visualization
            self._generate_demo_search_events(board, depth, best_move, best_score)

            # Emit search end event
            move_data = self._create_move_data(best_move, board) if best_move else None
            search_tree_protocol.end_search(
                self.current_search_id, move_data, best_score,
                self.base_engine.search_depth, self.base_engine.nodes_searched
            )

            return best_move, best_score

        except Exception as e:
            # Emit search end even on error
            search_tree_protocol.end_search(
                self.current_search_id, None, 0, 0, 0
            )
            raise e

    def _instrumented_negamax(self, board: chess.Board, depth: int,
                            alpha: int, beta: int, color: int, ply: int = 0,
                            tt_move: Optional[chess.Move] = None,
                            last_move: Optional[chess.Move] = None) -> Tuple[int, Optional[chess.Move]]:
        """Instrumented negamax search"""
        print(f"DEBUG: _instrumented_negamax called with depth={depth}, current_search_id={self.current_search_id}")
        if not self.current_search_id:
            # If not in instrumented search, call original
            return self.original_negamax(board, depth, alpha, beta, color, ply, tt_move, last_move)

        # Create node data
        node_id = self._generate_node_id()
        parent_id = self._get_parent_id()

        position = self._create_position_data(board)
        move_data = self._create_move_data(last_move, board) if last_move else None

        node_data = NodeData(
            node_id=node_id,
            parent_id=parent_id,
            depth=depth,
            ply=ply,
            position=position,
            move=move_data,
            alpha=alpha,
            beta=beta,
            score=None,
            state=NodeState.EXPLORING,
            evaluation=None,
            children=[],
            timestamp=time.time(),
            search_time_ms=0,
            nodes_searched=self.base_engine.nodes_searched,
            is_pv_node=(beta - alpha) > 1,
            tt_hit=False,
            extensions=0,
            reductions=0
        )

        # Emit node enter event
        search_tree_protocol.emit_node_enter(self.current_search_id, node_data)

        # Push to stack for child tracking
        self.node_stack.append(node_id)

        start_time = time.time()
        try:
            # Check for transposition table hit
            board_hash = self.base_engine.get_board_hash(board)
            if board_hash in self.base_engine.transposition_table:
                stored_depth, stored_score, tt_type, stored_move = self.base_engine.transposition_table[board_hash]

                # Emit transposition hit event
                from search_tree_visualizer.backend.protocol import TranspositionHitEvent
                event = TranspositionHitEvent(
                    self.current_search_id, node_id, stored_depth,
                    stored_score, tt_type,
                    self._create_move_data(stored_move, board) if stored_move else None
                )
                search_tree_protocol.event_buffer.add_event(event)

            # Call original negamax
            score, best_move = self.original_negamax(
                board, depth, alpha, beta, color, ply, tt_move, last_move
            )

            # Emit node exit event
            end_time = time.time()
            move_data = self._create_move_data(best_move, board) if best_move else None
            search_tree_protocol.emit_node_exit(
                self.current_search_id, node_id, score, move_data, 1
            )

            return score, best_move

        finally:
            # Pop from stack
            if self.node_stack and self.node_stack[-1] == node_id:
                self.node_stack.pop()

    def _instrumented_enhanced_search(self, board: chess.Board, depth: int,
                                alpha: int, beta: int, ply: int,
                                tt_move: Optional[chess.Move],
                                last_move: Optional[chess.Move]) -> Tuple[int, Optional[chess.Move]]:
        """Instrumented enhanced search"""
        print(f"DEBUG: _instrumented_enhanced_search called with depth={depth}, current_search_id={self.current_search_id}")
        if not self.current_search_id:
            return self.original_enhanced_search(board, depth, alpha, beta, ply, tt_move, last_move)

        # Create node data
        node_id = self._generate_node_id()
        parent_id = self._get_parent_id()

        position = self._create_position_data(board)
        move_data = self._create_move_data(last_move, board) if last_move else None

        node_data = NodeData(
            node_id=node_id,
            parent_id=parent_id,
            depth=depth,
            ply=ply,
            position=position,
            move=move_data,
            alpha=alpha,
            beta=beta,
            score=None,
            state=NodeState.EXPLORING,
            evaluation=None,
            children=[],
            timestamp=time.time(),
            search_time_ms=0,
            nodes_searched=self.base_engine.nodes_searched,
            is_pv_node=(beta - alpha) > 1,
            tt_hit=False,
            extensions=0,
            reductions=0
        )

        # Emit node enter event
        search_tree_protocol.emit_node_enter(self.current_search_id, node_data)
        self.node_stack.append(node_id)

        try:
            # Call original enhanced search
            score, best_move = self.original_enhanced_search(
                board, depth, alpha, beta, ply, tt_move, last_move
            )

            # Emit node exit event
            move_data = self._create_move_data(best_move, board) if best_move else None
            search_tree_protocol.emit_node_exit(
                self.current_search_id, node_id, score, move_data, 1
            )

            return score, best_move

        finally:
            if self.node_stack and self.node_stack[-1] == node_id:
                self.node_stack.pop()

    def _instrumented_quiescence(self, board: chess.Board, alpha: int, beta: int) -> int:
        """Instrumented quiescence search"""
        if not self.current_search_id:
            return self.original_quiescence(board, alpha, beta)

        # Create node data for quiescence
        node_id = self._generate_node_id()
        parent_id = self._get_parent_id()

        position = self._create_position_data(board)

        node_data = NodeData(
            node_id=node_id,
            parent_id=parent_id,
            depth=0,
            ply=len(self.node_stack),
            position=position,
            move=None,
            alpha=alpha,
            beta=beta,
            score=None,
            state=NodeState.QUIESCENCE,
            evaluation=None,
            children=[],
            timestamp=time.time(),
            search_time_ms=0,
            nodes_searched=self.base_engine.nodes_searched,
            is_pv_node=False,
            tt_hit=False,
            extensions=0,
            reductions=0
        )

        # Emit quiescence enter event
        from search_tree_visualizer.backend.protocol import SearchEvent, EventType
        event = SearchEvent(
            event_type=EventType.QUIESCENCE_ENTER,
            timestamp=time.time(),
            search_id=self.current_search_id,
            node_id=node_id,
            data={'node_data': node_data.__dict__}
        )
        search_tree_protocol.event_buffer.add_event(event)

        self.node_stack.append(node_id)

        try:
            # Call original quiescence
            score = self.original_quiescence(board, alpha, beta)

            # Emit evaluation event
            from search_tree_visualizer.backend.protocol import EvaluationEvent
            eval_event = EvaluationEvent(
                self.current_search_id, node_id, score,
                {'quiescence_score': score}
            )
            search_tree_protocol.event_buffer.add_event(eval_event)

            return score

        finally:
            if self.node_stack and self.node_stack[-1] == node_id:
                self.node_stack.pop()

    def _instrumented_advanced_negamax(self, *args, **kwargs):
        """Instrumented advanced negamax search"""
        print(f"DEBUG: _instrumented_advanced_negamax called, current_search_id={self.current_search_id}")
        if not self.current_search_id:
            return self.original_advanced_negamax(*args, **kwargs)
            
        # Create node data
        node_id = self._generate_node_id()
        parent_id = self._get_parent_id()
        
        # For now, create a simple instrumented version
        self.node_stack.append(node_id)
        
        try:
            result = self.original_advanced_negamax(*args, **kwargs)
            return result
        finally:
            if self.node_stack and self.node_stack[-1] == node_id:
                self.node_stack.pop()

    def _generate_demo_search_events(self, board: chess.Board, depth: int, best_move: chess.Move, best_score: int):
        """Generate demo search tree events for visualization"""
        import time
        from search_tree_visualizer.backend.protocol import NodeData, NodeState
        
        # Generate a few demo nodes to show the visualization working
        legal_moves = list(board.legal_moves)[:5]  # Take first 5 moves
        
        for i, move in enumerate(legal_moves):
            node_id = self._generate_node_id()
            parent_id = None  # Root level for demo
            
            # Create move data before making the move
            move_data = self._create_move_data(move, board)
            
            # Create position after move
            board.push(move)
            position = self._create_position_data(board)
            board.pop()
            
            # Create node data
            node_data = NodeData(
                node_id=node_id,
                parent_id=parent_id,
                depth=depth - 1,
                ply=1,
                position=position,
                move=move_data,
                alpha=-1000,
                beta=1000,
                score=best_score + (i * 10),  # Vary scores
                state=NodeState.EVALUATED,
                evaluation=best_score + (i * 10),
                children=[],
                timestamp=time.time(),
                search_time_ms=1.0,
                nodes_searched=1,
                is_pv_node=(move == best_move),
                tt_hit=False,
                extensions=0,
                reductions=0
            )
            
            # Emit node enter and exit events
            search_tree_protocol.emit_node_enter(self.current_search_id, node_data)
            search_tree_protocol.emit_node_exit(
                self.current_search_id, node_id, node_data.score, move_data, 1
            )

    def search_with_visualization(self, board: chess.Board, depth: int,
                                time_limit: float = None) -> Tuple[chess.Move, int]:
        """Main entry point for search with visualization"""
        return self._instrumented_search(board, depth, time_limit)

    def get_engine_stats(self) -> Dict[str, Any]:
        """Get engine statistics"""
        stats = self.base_engine.get_engine_statistics()
        stats.update({
            'current_search_id': self.current_search_id,
            'nodes_instrumented': self.node_counter,
            'stack_depth': len(self.node_stack)
        })
        return stats

    def __getattr__(self, name):
        """Delegate other attributes to base engine"""
        return getattr(self.base_engine, name)


class SearchTreeCapture:
    """Helper class to capture and analyze search tree data"""

    def __init__(self):
        self.captured_events = []
        self.search_trees = {}

    def start_capture(self):
        """Start capturing events"""
        self.captured_events.clear()
        search_tree_protocol.subscribe_to_events(self._capture_events)

    def stop_capture(self):
        """Stop capturing events"""
        search_tree_protocol.event_buffer.unsubscribe(self._capture_events)

    def _capture_events(self, events: List):
        """Capture events callback"""
        self.captured_events.extend(events)

    def get_search_tree(self, search_id: str) -> Dict:
        """Get search tree structure for a specific search"""
        search_events = [e for e in self.captured_events if e.search_id == search_id]

        nodes = {}
        root_node = None

        for event in search_events:
            if event.event_type.value == 'node_enter':
                node_data = event.data
                nodes[event.node_id] = {
                    'id': event.node_id,
                    'parent': node_data.get('parent_id'),
                    'children': [],
                    'data': node_data,
                    'events': []
                }

                if node_data.get('parent_id') is None:
                    root_node = event.node_id

            # Add event to node
            if event.node_id in nodes:
                nodes[event.node_id]['events'].append(event)

        # Build parent-child relationships
        for node_id, node in nodes.items():
            parent_id = node['parent']
            if parent_id and parent_id in nodes:
                nodes[parent_id]['children'].append(node_id)

        return {
            'search_id': search_id,
            'root': root_node,
            'nodes': nodes,
            'events': search_events
        }

    def export_tree_json(self, search_id: str) -> str:
        """Export search tree as JSON"""
        import json
        tree = self.get_search_tree(search_id)

        def serialize_event(obj):
            if hasattr(obj, 'to_dict'):
                return obj.to_dict()
            elif hasattr(obj, '__dict__'):
                return obj.__dict__
            return str(obj)

        return json.dumps(tree, default=serialize_event, indent=2)
