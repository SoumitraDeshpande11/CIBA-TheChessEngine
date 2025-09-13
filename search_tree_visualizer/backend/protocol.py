"""
Search Tree Visualization Protocol

This module defines the data structures and protocol for streaming
search tree data from the chess engine to the visualization frontend.
"""

from typing import Dict, List, Optional, Union, Any
from dataclasses import dataclass, asdict
from enum import Enum
import json
import time
from datetime import datetime


class EventType(Enum):
    """Types of search tree events"""
    SEARCH_START = "search_start"
    SEARCH_END = "search_end"
    NODE_ENTER = "node_enter"
    NODE_EXIT = "node_exit"
    NODE_UPDATE = "node_update"
    CUTOFF = "cutoff"
    TRANSPOSITION_HIT = "transposition_hit"
    QUIESCENCE_ENTER = "quiescence_enter"
    EVALUATION = "evaluation"
    MOVE_ORDERING = "move_ordering"
    PRUNING_EVENT = "pruning_event"
    BEST_MOVE_UPDATE = "best_move_update"
    ASPIRATION_WINDOW = "aspiration_window"
    ITERATIVE_DEEPENING = "iterative_deepening"


class NodeState(Enum):
    """States a search node can be in"""
    EXPLORING = "exploring"
    EVALUATED = "evaluated"
    PRUNED = "pruned"
    CUTOFF = "cutoff"
    TRANSPOSITION = "transposition"
    QUIESCENCE = "quiescence"
    TERMINAL = "terminal"


class PruningType(Enum):
    """Types of pruning that can occur"""
    ALPHA_BETA = "alpha_beta"
    NULL_MOVE = "null_move"
    LATE_MOVE = "late_move"
    FUTILITY = "futility"
    RAZORING = "razoring"
    MULTI_CUT = "multi_cut"
    PROBCUT = "probcut"
    SINGULAR_EXTENSION = "singular_extension"


@dataclass
class Position:
    """Chess position data"""
    fen: str
    move_number: int
    side_to_move: str
    castling_rights: str
    en_passant: Optional[str]
    halfmove_clock: int


@dataclass
class Move:
    """Chess move data"""
    from_square: str
    to_square: str
    piece: str
    captured: Optional[str]
    promoted: Optional[str]
    uci: str
    san: str
    is_check: bool
    is_checkmate: bool
    is_capture: bool
    is_castling: bool
    is_en_passant: bool


@dataclass
class NodeData:
    """Core data for a search tree node"""
    node_id: str
    parent_id: Optional[str]
    depth: int
    ply: int
    position: Position
    move: Optional[Move]
    alpha: int
    beta: int
    score: Optional[int]
    state: NodeState
    evaluation: Optional[int]
    children: List[str]
    timestamp: float
    search_time_ms: float
    nodes_searched: int
    is_pv_node: bool
    tt_hit: bool
    extensions: int
    reductions: int


@dataclass
class SearchEvent:
    """Base class for all search events"""
    event_type: EventType
    timestamp: float
    search_id: str
    node_id: Optional[str] = None
    data: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        result = asdict(self)
        result['event_type'] = self.event_type.value
        if 'state' in result.get('data', {}):
            result['data']['state'] = result['data']['state'].value
        return result

    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict())


@dataclass
class SearchStartEvent(SearchEvent):
    """Event fired when search begins"""
    def __init__(self, search_id: str, initial_position: Position,
                 target_depth: int, time_limit: Optional[float] = None):
        super().__init__(
            event_type=EventType.SEARCH_START,
            timestamp=time.time(),
            search_id=search_id,
            data={
                'initial_position': asdict(initial_position),
                'target_depth': target_depth,
                'time_limit': time_limit
            }
        )


@dataclass
class SearchEndEvent(SearchEvent):
    """Event fired when search completes"""
    def __init__(self, search_id: str, best_move: Optional[Move],
                 final_score: int, depth_reached: int,
                 nodes_searched: int, time_elapsed: float):
        super().__init__(
            event_type=EventType.SEARCH_END,
            timestamp=time.time(),
            search_id=search_id,
            data={
                'best_move': asdict(best_move) if best_move else None,
                'final_score': final_score,
                'depth_reached': depth_reached,
                'nodes_searched': nodes_searched,
                'time_elapsed': time_elapsed
            }
        )


@dataclass
class NodeEnterEvent(SearchEvent):
    """Event fired when entering a search node"""
    def __init__(self, search_id: str, node_data: NodeData):
        super().__init__(
            event_type=EventType.NODE_ENTER,
            timestamp=time.time(),
            search_id=search_id,
            node_id=node_data.node_id,
            data=asdict(node_data)
        )


@dataclass
class NodeExitEvent(SearchEvent):
    """Event fired when exiting a search node"""
    def __init__(self, search_id: str, node_id: str,
                 final_score: int, best_move: Optional[Move],
                 nodes_in_subtree: int):
        super().__init__(
            event_type=EventType.NODE_EXIT,
            timestamp=time.time(),
            search_id=search_id,
            node_id=node_id,
            data={
                'final_score': final_score,
                'best_move': asdict(best_move) if best_move else None,
                'nodes_in_subtree': nodes_in_subtree
            }
        )


@dataclass
class CutoffEvent(SearchEvent):
    """Event fired when a beta cutoff occurs"""
    def __init__(self, search_id: str, node_id: str,
                 cutoff_move: Move, cutoff_score: int,
                 move_index: int, pruning_type: PruningType):
        super().__init__(
            event_type=EventType.CUTOFF,
            timestamp=time.time(),
            search_id=search_id,
            node_id=node_id,
            data={
                'cutoff_move': asdict(cutoff_move),
                'cutoff_score': cutoff_score,
                'move_index': move_index,
                'pruning_type': pruning_type.value
            }
        )


@dataclass
class TranspositionHitEvent(SearchEvent):
    """Event fired when transposition table hit occurs"""
    def __init__(self, search_id: str, node_id: str,
                 stored_depth: int, stored_score: int,
                 tt_type: str, tt_move: Optional[Move]):
        super().__init__(
            event_type=EventType.TRANSPOSITION_HIT,
            timestamp=time.time(),
            search_id=search_id,
            node_id=node_id,
            data={
                'stored_depth': stored_depth,
                'stored_score': stored_score,
                'tt_type': tt_type,
                'tt_move': asdict(tt_move) if tt_move else None
            }
        )


@dataclass
class EvaluationEvent(SearchEvent):
    """Event fired when position is evaluated"""
    def __init__(self, search_id: str, node_id: str,
                 evaluation: int, eval_components: Dict[str, int]):
        super().__init__(
            event_type=EventType.EVALUATION,
            timestamp=time.time(),
            search_id=search_id,
            node_id=node_id,
            data={
                'evaluation': evaluation,
                'components': eval_components
            }
        )


@dataclass
class MoveOrderingEvent(SearchEvent):
    """Event fired when moves are ordered"""
    def __init__(self, search_id: str, node_id: str,
                 ordered_moves: List[Move], move_scores: List[int]):
        super().__init__(
            event_type=EventType.MOVE_ORDERING,
            timestamp=time.time(),
            search_id=search_id,
            node_id=node_id,
            data={
                'ordered_moves': [asdict(move) for move in ordered_moves],
                'move_scores': move_scores
            }
        )


@dataclass
class PruningEvent(SearchEvent):
    """Event fired when pruning occurs"""
    def __init__(self, search_id: str, node_id: str,
                 pruning_type: PruningType, pruned_moves: List[Move],
                 reason: str):
        super().__init__(
            event_type=EventType.PRUNING_EVENT,
            timestamp=time.time(),
            search_id=search_id,
            node_id=node_id,
            data={
                'pruning_type': pruning_type.value,
                'pruned_moves': [asdict(move) for move in pruned_moves],
                'reason': reason
            }
        )


@dataclass
class BestMoveUpdateEvent(SearchEvent):
    """Event fired when best move is updated"""
    def __init__(self, search_id: str, node_id: str,
                 new_best_move: Move, new_best_score: int,
                 previous_best: Optional[Move] = None):
        super().__init__(
            event_type=EventType.BEST_MOVE_UPDATE,
            timestamp=time.time(),
            search_id=search_id,
            node_id=node_id,
            data={
                'new_best_move': asdict(new_best_move),
                'new_best_score': new_best_score,
                'previous_best': asdict(previous_best) if previous_best else None
            }
        )


@dataclass
class IterativeDeepeningEvent(SearchEvent):
    """Event fired for iterative deepening updates"""
    def __init__(self, search_id: str, depth: int,
                 best_move: Optional[Move], score: int,
                 nodes_searched: int, time_elapsed: float,
                 nps: int):
        super().__init__(
            event_type=EventType.ITERATIVE_DEEPENING,
            timestamp=time.time(),
            search_id=search_id,
            data={
                'depth': depth,
                'best_move': asdict(best_move) if best_move else None,
                'score': score,
                'nodes_searched': nodes_searched,
                'time_elapsed': time_elapsed,
                'nps': nps
            }
        )


class EventBuffer:
    """Buffer for managing search events with throttling"""

    def __init__(self, max_size: int = 10000,
                 flush_interval: float = 0.1):
        self.buffer: List[SearchEvent] = []
        self.max_size = max_size
        self.flush_interval = flush_interval
        self.last_flush = time.time()
        self.subscribers: List[callable] = []

    def add_event(self, event: SearchEvent):
        """Add an event to the buffer"""
        self.buffer.append(event)

        # Auto-flush if buffer is full or interval exceeded
        now = time.time()
        if (len(self.buffer) >= self.max_size or
            now - self.last_flush >= self.flush_interval):
            self.flush()

    def flush(self):
        """Flush buffer to all subscribers"""
        if not self.buffer:
            return

        events = self.buffer.copy()
        self.buffer.clear()
        self.last_flush = time.time()

        # Send to all subscribers
        for subscriber in self.subscribers:
            try:
                subscriber(events)
            except Exception as e:
                print(f"Error sending events to subscriber: {e}")

    def subscribe(self, callback: callable):
        """Subscribe to buffer flush events"""
        self.subscribers.append(callback)

    def unsubscribe(self, callback: callable):
        """Unsubscribe from buffer flush events"""
        if callback in self.subscribers:
            self.subscribers.remove(callback)


class SearchTreeProtocol:
    """Main protocol handler for search tree visualization"""

    def __init__(self):
        self.event_buffer = EventBuffer()
        self.active_searches: Dict[str, Dict] = {}
        self.node_cache: Dict[str, NodeData] = {}

    def start_search(self, search_id: str, position: Position,
                    target_depth: int, time_limit: Optional[float] = None):
        """Initialize a new search session"""
        self.active_searches[search_id] = {
            'start_time': time.time(),
            'target_depth': target_depth,
            'nodes_created': 0,
            'max_depth_reached': 0
        }

        event = SearchStartEvent(search_id, position, target_depth, time_limit)
        self.event_buffer.add_event(event)

    def end_search(self, search_id: str, best_move: Optional[Move],
                  final_score: int, depth_reached: int,
                  nodes_searched: int):
        """Finalize a search session"""
        if search_id in self.active_searches:
            search_data = self.active_searches[search_id]
            time_elapsed = time.time() - search_data['start_time']

            event = SearchEndEvent(
                search_id, best_move, final_score,
                depth_reached, nodes_searched, time_elapsed
            )
            self.event_buffer.add_event(event)

            # Clean up
            del self.active_searches[search_id]

    def emit_node_enter(self, search_id: str, node_data: NodeData):
        """Emit node enter event"""
        self.node_cache[node_data.node_id] = node_data
        event = NodeEnterEvent(search_id, node_data)
        self.event_buffer.add_event(event)

    def emit_node_exit(self, search_id: str, node_id: str,
                      final_score: int, best_move: Optional[Move],
                      nodes_in_subtree: int):
        """Emit node exit event"""
        event = NodeExitEvent(
            search_id, node_id, final_score,
            best_move, nodes_in_subtree
        )
        self.event_buffer.add_event(event)

    def emit_cutoff(self, search_id: str, node_id: str,
                   cutoff_move: Move, cutoff_score: int,
                   move_index: int, pruning_type: PruningType):
        """Emit cutoff event"""
        event = CutoffEvent(
            search_id, node_id, cutoff_move,
            cutoff_score, move_index, pruning_type
        )
        self.event_buffer.add_event(event)

    def subscribe_to_events(self, callback: callable):
        """Subscribe to event stream"""
        self.event_buffer.subscribe(callback)

    def get_search_stats(self, search_id: str) -> Dict:
        """Get statistics for an active search"""
        if search_id in self.active_searches:
            return self.active_searches[search_id].copy()
        return {}


# Global protocol instance
search_tree_protocol = SearchTreeProtocol()
