"""
Phase 8 Package - Project Arceus Chess Engine
Multi-language polyglot chess engine architecture.
"""

__version__ = "8.0.0"
__author__ = "Project Arceus Team"
__description__ = "Advanced polyglot chess engine with Python, Rust, and C++ integration"

# Core components
from .orchestrator.engine_orchestrator import Phase8Orchestrator, EngineType, EngineState
from .orchestrator.performance_optimizer import PerformanceOptimizer, OptimizationLevel

# Package metadata
__all__ = [
    'Phase8Orchestrator',
    'EngineType',
    'EngineState',
    'PerformanceOptimizer',
    'OptimizationLevel'
]
