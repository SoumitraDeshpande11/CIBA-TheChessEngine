#!/usr/bin/env python3
"""
Phase 8 Engine Orchestrator - Project Arceus Chess Engine
Multi-language orchestrator for integrating Python, Rust, and C++ components.
"""

import asyncio
import ctypes
import json
import os
import sys
import time
import threading
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple, Union
from dataclasses import dataclass, asdict
from enum import Enum

# Add project root to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))

try:
    import chess
    from ciba_main import CIBAMaster
    from time_management import TimeManager
except ImportError as e:
    print(f"Warning: Could not import chess components: {e}")
    chess = None


class EngineType(Enum):
    """Available engine types in the polyglot architecture."""
    PYTHON = "python"
    RUST = "rust"
    CPP_SIMD = "cpp_simd"
    HYBRID = "hybrid"


class EngineState(Enum):
    """Engine operational states."""
    INITIALIZED = "initialized"
    READY = "ready"
    SEARCHING = "searching"
    STOPPED = "stopped"
    ERROR = "error"


@dataclass
class EngineConfig:
    """Configuration for engine components."""
    type: EngineType
    enabled: bool = True
    priority: int = 1
    max_depth: int = 20
    max_time: float = 30.0
    threads: int = 1
    hash_size: int = 256
    debug: bool = False


@dataclass
class SearchRequest:
    """Search request parameters."""
    position: str  # FEN string
    depth: Optional[int] = None
    time_limit: Optional[float] = None
    nodes_limit: Optional[int] = None
    infinite: bool = False
    ponder: bool = False
    moves: Optional[List[str]] = None


@dataclass
class SearchResult:
    """Search result from engine."""
    best_move: Optional[str]
    score: float
    depth: int
    nodes: int
    time: float
    nps: float
    pv: List[str]
    engine_type: EngineType
    confidence: float = 1.0


class EngineInterface:
    """Base interface for all engine types."""

    def __init__(self, config: EngineConfig):
        self.config = config
        self.state = EngineState.INITIALIZED
        self.last_result = None
        self.logger = logging.getLogger(f"engine_{config.type.value}")

    async def initialize(self) -> bool:
        """Initialize the engine."""
        raise NotImplementedError

    async def search(self, request: SearchRequest) -> SearchResult:
        """Perform search."""
        raise NotImplementedError

    async def stop(self):
        """Stop current search."""
        raise NotImplementedError

    async def cleanup(self):
        """Clean up resources."""
        raise NotImplementedError


class PythonEngine(EngineInterface):
    """Python engine implementation."""

    def __init__(self, config: EngineConfig):
        super().__init__(config)
        self.ciba_engine = None
        self.search_thread = None
        self.stop_flag = threading.Event()

    async def initialize(self) -> bool:
        """Initialize Python engine."""
        try:
            if chess is None:
                self.logger.error("Chess library not available")
                return False

            engine_config = {
                'hash': self.config.hash_size,
                'threads': self.config.threads,
                'debug': self.config.debug
            }

            self.ciba_engine = CIBAMaster(engine_config)
            self.state = EngineState.READY
            self.logger.info("Python engine initialized successfully")
            return True

        except Exception as e:
            self.logger.error(f"Failed to initialize Python engine: {e}")
            self.state = EngineState.ERROR
            return False

    async def search(self, request: SearchRequest) -> SearchResult:
        """Perform search with Python engine."""
        if self.state != EngineState.READY:
            raise RuntimeError(f"Engine not ready: {self.state}")

        self.state = EngineState.SEARCHING
        self.stop_flag.clear()

        try:
            # Set up board position
            board = chess.Board(request.position)

            # Configure time control
            time_control = {}
            if request.time_limit:
                time_control['movetime'] = int(request.time_limit * 1000)
            if request.depth:
                time_control['depth'] = request.depth
            if request.nodes_limit:
                time_control['nodes'] = request.nodes_limit

            # Perform search
            start_time = time.time()
            best_move = await self._search_async(board, time_control)
            search_time = time.time() - start_time

            # Get engine info
            info = self.ciba_engine.get_engine_info()

            result = SearchResult(
                best_move=str(best_move) if best_move else None,
                score=info.get('score', 0),
                depth=info.get('depth', 0),
                nodes=info.get('nodes', 0),
                time=search_time,
                nps=info.get('nps', 0),
                pv=[str(best_move)] if best_move else [],
                engine_type=EngineType.PYTHON,
                confidence=0.85  # Base confidence for Python engine
            )

            self.last_result = result
            return result

        except Exception as e:
            self.logger.error(f"Search failed: {e}")
            raise
        finally:
            self.state = EngineState.READY

    async def _search_async(self, board, time_control):
        """Async wrapper for search."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            self.ciba_engine.get_best_move,
            board,
            time_control
        )

    async def stop(self):
        """Stop current search."""
        self.stop_flag.set()
        if self.search_thread and self.search_thread.is_alive():
            self.search_thread.join(timeout=1.0)

    async def cleanup(self):
        """Clean up resources."""
        await self.stop()
        if self.ciba_engine:
            self.ciba_engine.new_game()


class RustEngine(EngineInterface):
    """Rust engine implementation (placeholder for when Rust is available)."""

    def __init__(self, config: EngineConfig):
        super().__init__(config)
        self.lib = None
        self.engine_ptr = None

    async def initialize(self) -> bool:
        """Initialize Rust engine."""
        try:
            # Look for Rust library
            rust_path = Path(__file__).parent.parent / "core" / "rust-engine"
            lib_patterns = [
                "target/release/libarceus_engine.so",
                "target/release/libarceus_engine.dylib",
                "target/release/arceus_engine.dll"
            ]

            lib_path = None
            for pattern in lib_patterns:
                potential_path = rust_path / pattern
                if potential_path.exists():
                    lib_path = potential_path
                    break

            if not lib_path:
                self.logger.warning("Rust library not found, engine disabled")
                return False

            # Load library
            self.lib = ctypes.CDLL(str(lib_path))

            # Define function signatures
            self.lib.engine_create.restype = ctypes.c_void_p
            self.lib.engine_destroy.argtypes = [ctypes.c_void_p]
            self.lib.engine_search.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
            self.lib.engine_search.restype = ctypes.c_char_p

            # Create engine instance
            self.engine_ptr = self.lib.engine_create()
            if not self.engine_ptr:
                self.logger.error("Failed to create Rust engine instance")
                return False

            self.state = EngineState.READY
            self.logger.info("Rust engine initialized successfully")
            return True

        except Exception as e:
            self.logger.error(f"Failed to initialize Rust engine: {e}")
            self.state = EngineState.ERROR
            return False

    async def search(self, request: SearchRequest) -> SearchResult:
        """Perform search with Rust engine."""
        if self.state != EngineState.READY or not self.lib:
            raise RuntimeError(f"Engine not ready: {self.state}")

        self.state = EngineState.SEARCHING

        try:
            # Prepare search parameters
            depth = request.depth or self.config.max_depth

            # Call Rust search function
            start_time = time.time()
            result_json = self.lib.engine_search(
                self.engine_ptr,
                request.position.encode('utf-8'),
                depth
            )
            search_time = time.time() - start_time

            # Parse result
            if result_json:
                result_data = json.loads(result_json.decode('utf-8'))
                result = SearchResult(
                    best_move=result_data.get('best_move'),
                    score=result_data.get('score', 0),
                    depth=result_data.get('depth', 0),
                    nodes=result_data.get('nodes', 0),
                    time=search_time,
                    nps=result_data.get('nps', 0),
                    pv=result_data.get('pv', []),
                    engine_type=EngineType.RUST,
                    confidence=0.95  # Higher confidence for Rust engine
                )
            else:
                result = SearchResult(
                    best_move=None,
                    score=0,
                    depth=0,
                    nodes=0,
                    time=search_time,
                    nps=0,
                    pv=[],
                    engine_type=EngineType.RUST,
                    confidence=0.0
                )

            self.last_result = result
            return result

        except Exception as e:
            self.logger.error(f"Rust search failed: {e}")
            raise
        finally:
            self.state = EngineState.READY

    async def stop(self):
        """Stop current search."""
        # TODO: Implement Rust engine stop
        pass

    async def cleanup(self):
        """Clean up resources."""
        if self.lib and self.engine_ptr:
            self.lib.engine_destroy(self.engine_ptr)
            self.engine_ptr = None


class Phase8Orchestrator:
    """Main orchestrator for Phase 8 multi-language architecture."""

    def __init__(self, config_path: Optional[str] = None):
        self.config = self._load_config(config_path)
        self.engines: Dict[EngineType, EngineInterface] = {}
        self.performance_optimizer = None
        self.logger = logging.getLogger("orchestrator")
        self.active_searches: Dict[str, asyncio.Task] = {}

        # Performance metrics
        self.total_searches = 0
        self.total_nodes = 0
        self.total_time = 0.0
        self.engine_stats = {engine_type: {"searches": 0, "nodes": 0, "time": 0.0}
                           for engine_type in EngineType}

        # Initialize logging
        self._setup_logging()

    def _load_config(self, config_path: Optional[str]) -> Dict[str, Any]:
        """Load configuration from file or use defaults."""
        default_config = {
            "engines": {
                "python": {
                    "enabled": True,
                    "priority": 1,
                    "max_depth": 20,
                    "max_time": 30.0,
                    "threads": 1,
                    "hash_size": 256,
                    "debug": False
                },
                "rust": {
                    "enabled": True,
                    "priority": 2,
                    "max_depth": 25,
                    "max_time": 10.0,
                    "threads": 2,
                    "hash_size": 512,
                    "debug": False
                },
                "cpp_simd": {
                    "enabled": False,
                    "priority": 3,
                    "max_depth": 30,
                    "max_time": 5.0,
                    "threads": 4,
                    "hash_size": 1024,
                    "debug": False
                }
            },
            "orchestrator": {
                "parallel_search": True,
                "consensus_threshold": 0.7,
                "timeout_multiplier": 1.5,
                "performance_monitoring": True
            }
        }

        if config_path and os.path.exists(config_path):
            try:
                with open(config_path, 'r') as f:
                    user_config = json.load(f)
                    # Merge with defaults
                    default_config.update(user_config)
            except Exception as e:
                self.logger.warning(f"Failed to load config from {config_path}: {e}")

        return default_config

    def _setup_logging(self):
        """Set up logging configuration."""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )

    async def initialize(self) -> bool:
        """Initialize all available engines."""
        self.logger.info("Initializing Phase 8 Orchestrator")

        try:
            # Initialize performance optimizer
            try:
                from .performance_optimizer import PerformanceOptimizer
                self.performance_optimizer = PerformanceOptimizer()
            except ImportError:
                self.performance_optimizer = None

            # Initialize engines based on configuration
            for engine_name, engine_config in self.config["engines"].items():
                if not engine_config.get("enabled", False):
                    continue

                engine_type = EngineType(engine_name)
                config = EngineConfig(
                    type=engine_type,
                    enabled=engine_config["enabled"],
                    priority=engine_config["priority"],
                    max_depth=engine_config["max_depth"],
                    max_time=engine_config["max_time"],
                    threads=engine_config["threads"],
                    hash_size=engine_config["hash_size"],
                    debug=engine_config["debug"]
                )

                # Create engine instance
                if engine_type == EngineType.PYTHON:
                    engine = PythonEngine(config)
                elif engine_type == EngineType.RUST:
                    engine = RustEngine(config)
                elif engine_type == EngineType.CPP_SIMD:
                    # Placeholder for C++ SIMD engine
                    self.logger.info("C++ SIMD engine not yet implemented")
                    continue
                else:
                    self.logger.warning(f"Unknown engine type: {engine_type}")
                    continue

                # Initialize engine
                if await engine.initialize():
                    self.engines[engine_type] = engine
                    self.logger.info(f"Successfully initialized {engine_type.value} engine")
                else:
                    self.logger.error(f"Failed to initialize {engine_type.value} engine")

            if not self.engines:
                self.logger.error("No engines available")
                return False

            self.logger.info(f"Orchestrator initialized with {len(self.engines)} engines")
            return True

        except Exception as e:
            self.logger.error(f"Failed to initialize orchestrator: {e}")
            return False

    async def search(self, request: SearchRequest) -> SearchResult:
        """Perform search using the best available engine."""
        if not self.engines:
            raise RuntimeError("No engines available")

        # Select engine based on priority and availability
        engine = self._select_engine(request)
        if not engine:
            raise RuntimeError("No suitable engine available")

        # Perform search
        try:
            result = await engine.search(request)

            # Update statistics
            self._update_stats(result)

            # Performance optimization
            if self.performance_optimizer and hasattr(self.performance_optimizer, 'record_search'):
                self.performance_optimizer.record_search(result)

            return result

        except Exception as e:
            self.logger.error(f"Search failed: {e}")
            raise

    async def parallel_search(self, request: SearchRequest) -> SearchResult:
        """Perform parallel search using multiple engines."""
        if not self.config["orchestrator"]["parallel_search"]:
            return await self.search(request)

        if len(self.engines) < 2:
            return await self.search(request)

        # Start searches on all available engines
        tasks = []
        for engine_type, engine in self.engines.items():
            if engine.state == EngineState.READY:
                task = asyncio.create_task(engine.search(request))
                tasks.append((engine_type, task))

        if not tasks:
            raise RuntimeError("No engines ready for search")

        # Wait for results
        results = []
        for engine_type, task in tasks:
            try:
                result = await task
                results.append(result)
            except Exception as e:
                self.logger.error(f"Search failed on {engine_type}: {e}")

        if not results:
            raise RuntimeError("All parallel searches failed")

        # Select best result using consensus
        best_result = self._select_best_result(results)

        # Update statistics
        self._update_stats(best_result)

        return best_result

    def _select_engine(self, request: SearchRequest) -> Optional[EngineInterface]:
        """Select the best engine for the request."""
        available_engines = [
            (engine.config.priority, engine)
            for engine in self.engines.values()
            if engine.state == EngineState.READY
        ]

        if not available_engines:
            return None

        # Sort by priority (higher priority first)
        available_engines.sort(key=lambda x: x[0], reverse=True)

        # Return highest priority engine
        return available_engines[0][1]

    def _select_best_result(self, results: List[SearchResult]) -> SearchResult:
        """Select the best result from parallel searches."""
        if not results:
            raise ValueError("No results to select from")

        if len(results) == 1:
            return results[0]

        # Weight results by confidence and engine priority
        weighted_results = []
        for result in results:
            engine_priority = self.config["engines"][result.engine_type.value]["priority"]
            weight = result.confidence * engine_priority
            weighted_results.append((weight, result))

        # Sort by weight and return best
        weighted_results.sort(key=lambda x: x[0], reverse=True)
        return weighted_results[0][1]

    def _update_stats(self, result: SearchResult):
        """Update performance statistics."""
        self.total_searches += 1
        self.total_nodes += result.nodes
        self.total_time += result.time

        engine_stats = self.engine_stats[result.engine_type]
        engine_stats["searches"] += 1
        engine_stats["nodes"] += result.nodes
        engine_stats["time"] += result.time

    async def stop_all_searches(self):
        """Stop all active searches."""
        for engine in self.engines.values():
            await engine.stop()

        # Cancel active tasks
        for task in self.active_searches.values():
            task.cancel()
        self.active_searches.clear()

    async def cleanup(self):
        """Clean up all resources."""
        await self.stop_all_searches()

        for engine in self.engines.values():
            await engine.cleanup()

        self.engines.clear()
        self.logger.info("Orchestrator cleanup completed")

    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance statistics."""
        avg_nps = self.total_nodes / max(self.total_time, 0.001)

        stats = {
            "total_searches": self.total_searches,
            "total_nodes": self.total_nodes,
            "total_time": self.total_time,
            "average_nps": avg_nps,
            "engines": {}
        }

        for engine_type, engine_stats in self.engine_stats.items():
            if engine_stats["searches"] > 0:
                stats["engines"][engine_type.value] = {
                    "searches": engine_stats["searches"],
                    "nodes": engine_stats["nodes"],
                    "time": engine_stats["time"],
                    "nps": engine_stats["nodes"] / max(engine_stats["time"], 0.001)
                }

        return stats

    def get_engine_status(self) -> Dict[str, Any]:
        """Get current status of all engines."""
        status = {}
        for engine_type, engine in self.engines.items():
            status[engine_type.value] = {
                "state": engine.state.value,
                "config": asdict(engine.config),
                "last_result": asdict(engine.last_result) if engine.last_result else None
            }
        return status

    async def benchmark(self, positions: Optional[List[str]] = None, depth: int = 10) -> Dict[str, Any]:
        """Run benchmark on all engines."""
        if positions is None:
            positions = [
                "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
                "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
                "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1"
            ]

        results = {}

        for engine_type, engine in self.engines.items():
            if engine.state != EngineState.READY:
                continue

            engine_results = []
            total_nodes = 0
            total_time = 0

            for i, position in enumerate(positions):
                request = SearchRequest(position=position, depth=depth)

                try:
                    result = await engine.search(request)
                    engine_results.append({
                        "position": i + 1,
                        "fen": position,
                        "best_move": result.best_move,
                        "score": result.score,
                        "nodes": result.nodes,
                        "time": result.time,
                        "nps": result.nps
                    })

                    total_nodes += result.nodes
                    total_time += result.time

                except Exception as e:
                    self.logger.error(f"Benchmark failed for {engine_type}: {e}")

            results[engine_type.value] = {
                "positions": engine_results,
                "total_nodes": total_nodes,
                "total_time": total_time,
                "average_nps": total_nodes / max(total_time, 0.001)
            }

        return results


async def main():
    """Demo of the orchestrator."""
    orchestrator = Phase8Orchestrator()

    try:
        # Initialize orchestrator
        if not await orchestrator.initialize():
            print("Failed to initialize orchestrator")
            return

        # Test search
        request = SearchRequest(
            position="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
            depth=10
        )

        print("Performing search...")
        result = await orchestrator.search(request)

        print(f"Best move: {result.best_move}")
        print(f"Score: {result.score}")
        print(f"Depth: {result.depth}")
        print(f"Nodes: {result.nodes}")
        print(f"Time: {result.time:.3f}s")
        print(f"NPS: {result.nps:.0f}")
        print(f"Engine: {result.engine_type.value}")

        # Performance stats
        print("\nPerformance Statistics:")
        stats = orchestrator.get_performance_stats()
        print(json.dumps(stats, indent=2))

    except Exception as e:
        print(f"Error: {e}")

    finally:
        await orchestrator.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
