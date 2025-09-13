#!/usr/bin/env python3
"""
Phase 8 Performance Optimizer - Project Arceus Chess Engine
Advanced performance optimization and monitoring for the polyglot architecture.
"""

import asyncio
import json
import logging
import statistics
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
from enum import Enum


class OptimizationLevel(Enum):
    """Performance optimization levels."""
    CONSERVATIVE = "conservative"
    BALANCED = "balanced"
    AGGRESSIVE = "aggressive"
    MAXIMUM = "maximum"


@dataclass
class PerformanceMetrics:
    """Performance metrics for analysis."""
    nps: float = 0.0
    search_time: float = 0.0
    nodes_searched: int = 0
    depth_reached: int = 0
    move_accuracy: float = 0.0
    memory_usage: float = 0.0
    cpu_usage: float = 0.0
    cache_hit_rate: float = 0.0
    position_complexity: float = 0.0
    timestamp: float = field(default_factory=time.time)


@dataclass
class OptimizationProfile:
    """Optimization profile for different game phases."""
    opening_depth: int = 12
    middlegame_depth: int = 16
    endgame_depth: int = 20
    time_factor: float = 1.0
    hash_size: int = 256
    threads: int = 1
    pruning_aggressiveness: float = 1.0
    evaluation_granularity: float = 1.0


class PerformanceOptimizer:
    """Advanced performance optimizer for Phase 8."""

    def __init__(self, optimization_level: OptimizationLevel = OptimizationLevel.BALANCED):
        self.optimization_level = optimization_level
        self.logger = logging.getLogger("performance_optimizer")

        # Performance tracking
        self.metrics_history: deque = deque(maxlen=1000)
        self.engine_performance: Dict[str, List[PerformanceMetrics]] = defaultdict(list)

        # Optimization profiles
        self.profiles = {
            OptimizationLevel.CONSERVATIVE: OptimizationProfile(
                opening_depth=10, middlegame_depth=12, endgame_depth=16,
                time_factor=1.5, hash_size=128, threads=1,
                pruning_aggressiveness=0.7, evaluation_granularity=0.8
            ),
            OptimizationLevel.BALANCED: OptimizationProfile(
                opening_depth=12, middlegame_depth=16, endgame_depth=20,
                time_factor=1.0, hash_size=256, threads=2,
                pruning_aggressiveness=1.0, evaluation_granularity=1.0
            ),
            OptimizationLevel.AGGRESSIVE: OptimizationProfile(
                opening_depth=14, middlegame_depth=18, endgame_depth=24,
                time_factor=0.8, hash_size=512, threads=4,
                pruning_aggressiveness=1.3, evaluation_granularity=1.2
            ),
            OptimizationLevel.MAXIMUM: OptimizationProfile(
                opening_depth=16, middlegame_depth=20, endgame_depth=28,
                time_factor=0.6, hash_size=1024, threads=8,
                pruning_aggressiveness=1.5, evaluation_granularity=1.4
            )
        }

        # Adaptive parameters
        self.adaptive_depth_enabled = True
        self.adaptive_time_enabled = True
        self.dynamic_pruning_enabled = True

        # Performance targets
        self.target_nps = 50_000_000  # 50M nodes/second
        self.target_response_time = 0.1  # 100ms
        self.target_memory_usage = 512  # 512MB

        # Monitoring
        self.monitoring_enabled = True
        self.auto_optimization_enabled = True

        # Statistics
        self.optimization_stats = {
            "total_optimizations": 0,
            "successful_optimizations": 0,
            "performance_improvements": 0,
            "average_improvement": 0.0
        }

    async def initialize(self) -> bool:
        """Initialize the performance optimizer."""
        try:
            self.logger.info("Initializing Performance Optimizer")

            # Initialize monitoring
            self.monitoring_enabled = True

            # Reset statistics
            self.optimization_stats = {
                "total_optimizations": 0,
                "successful_optimizations": 0,
                "last_optimization": None
            }

            return True
        except Exception as e:
            self.logger.error(f"Performance optimizer initialization failed: {e}")
            return False

    async def apply_optimization(self, level: OptimizationLevel) -> bool:
        """Apply optimization level to the engine."""
        try:
            self.logger.info(f"Applying optimization level: {level.value}")

            # Set optimization level
            self.optimization_level = level

            # Get profile for this level
            profile = self.profiles[level]

            # Apply profile settings (this would be implemented based on engine interface)
            self.logger.info(f"Applied optimization profile: depth={profile.opening_depth}, hash={profile.hash_size}")

            return True
        except Exception as e:
            self.logger.error(f"Failed to apply optimization: {e}")
            return False

    def record_search(self, result) -> None:
        """Record search results for performance analysis."""
        try:
            # Extract metrics from search result
            metrics = PerformanceMetrics(
                nps=result.nps,
                search_time=result.time,
                nodes_searched=result.nodes,
                depth_reached=result.depth,
                move_accuracy=result.confidence,
                position_complexity=self._calculate_position_complexity(result)
            )

            # Add to history
            self.metrics_history.append(metrics)

            # Track by engine type
            engine_type = result.engine_type.value
            self.engine_performance[engine_type].append(metrics)

            # Trigger optimization if needed
            if self.auto_optimization_enabled:
                self._check_optimization_trigger(metrics)

        except Exception as e:
            self.logger.error(f"Failed to record search metrics: {e}")

    def _calculate_position_complexity(self, result) -> float:
        """Calculate position complexity score."""
        # Simple heuristic - can be enhanced with position analysis
        base_complexity = 0.5

        # Adjust based on search depth vs nodes
        if result.nodes > 0 and result.depth > 0:
            branching_factor = (result.nodes ** (1.0 / result.depth))
            complexity_factor = min(branching_factor / 35.0, 2.0)  # Normalize around 35 avg branching
            base_complexity *= complexity_factor

        # Adjust based on search time
        if result.time > 1.0:
            base_complexity *= 1.2
        elif result.time < 0.1:
            base_complexity *= 0.8

        return min(base_complexity, 1.0)

    def _check_optimization_trigger(self, metrics: PerformanceMetrics) -> None:
        """Check if optimization should be triggered."""
        if len(self.metrics_history) < 10:
            return

        # Check recent performance trend
        recent_metrics = list(self.metrics_history)[-10:]
        avg_nps = statistics.mean(m.nps for m in recent_metrics)
        avg_time = statistics.mean(m.search_time for m in recent_metrics)

        # Trigger optimization if performance is below targets
        if avg_nps < self.target_nps * 0.8 or avg_time > self.target_response_time * 1.5:
            asyncio.create_task(self._perform_optimization())

    async def _perform_optimization(self) -> bool:
        """Perform automatic optimization."""
        try:
            self.logger.info("Starting automatic optimization")

            # Analyze current performance
            analysis = self.analyze_performance()

            # Generate optimization recommendations
            recommendations = self._generate_recommendations(analysis)

            # Apply optimizations
            success = await self._apply_optimizations(recommendations)

            # Update statistics
            self.optimization_stats["total_optimizations"] += 1
            if success:
                self.optimization_stats["successful_optimizations"] += 1

            return success

        except Exception as e:
            self.logger.error(f"Optimization failed: {e}")
            return False

    def analyze_performance(self) -> Dict[str, Any]:
        """Analyze current performance and identify bottlenecks."""
        if not self.metrics_history:
            return {"status": "no_data"}

        recent_metrics = list(self.metrics_history)[-50:]  # Last 50 searches

        analysis = {
            "timestamp": time.time(),
            "sample_size": len(recent_metrics),
            "performance_summary": {
                "avg_nps": statistics.mean(m.nps for m in recent_metrics),
                "avg_search_time": statistics.mean(m.search_time for m in recent_metrics),
                "avg_depth": statistics.mean(m.depth_reached for m in recent_metrics),
                "avg_nodes": statistics.mean(m.nodes_searched for m in recent_metrics),
                "avg_accuracy": statistics.mean(m.move_accuracy for m in recent_metrics),
                "avg_complexity": statistics.mean(m.position_complexity for m in recent_metrics)
            },
            "performance_trends": self._analyze_trends(recent_metrics),
            "bottlenecks": self._identify_bottlenecks(recent_metrics),
            "recommendations": []
        }

        # Compare to targets
        analysis["target_comparison"] = {
            "nps_ratio": analysis["performance_summary"]["avg_nps"] / self.target_nps,
            "time_ratio": analysis["performance_summary"]["avg_search_time"] / self.target_response_time,
            "meets_nps_target": analysis["performance_summary"]["avg_nps"] >= self.target_nps,
            "meets_time_target": analysis["performance_summary"]["avg_search_time"] <= self.target_response_time
        }

        return analysis

    def _analyze_trends(self, metrics: List[PerformanceMetrics]) -> Dict[str, Any]:
        """Analyze performance trends."""
        if len(metrics) < 5:
            return {"status": "insufficient_data"}

        # Calculate trends for key metrics
        timestamps = [m.timestamp for m in metrics]
        nps_values = [m.nps for m in metrics]
        time_values = [m.search_time for m in metrics]

        # Simple linear trend analysis
        nps_trend = self._calculate_trend(timestamps, nps_values)
        time_trend = self._calculate_trend(timestamps, time_values)

        return {
            "nps_trend": nps_trend,
            "time_trend": time_trend,
            "performance_stability": statistics.stdev(nps_values) / statistics.mean(nps_values),
            "time_stability": statistics.stdev(time_values) / statistics.mean(time_values)
        }

    def _calculate_trend(self, x_values: List[float], y_values: List[float]) -> float:
        """Calculate linear trend slope."""
        if len(x_values) != len(y_values) or len(x_values) < 2:
            return 0.0

        n = len(x_values)
        sum_x = sum(x_values)
        sum_y = sum(y_values)
        sum_xy = sum(x * y for x, y in zip(x_values, y_values))
        sum_x_squared = sum(x * x for x in x_values)

        # Calculate slope
        denominator = n * sum_x_squared - sum_x * sum_x
        if denominator == 0:
            return 0.0

        slope = (n * sum_xy - sum_x * sum_y) / denominator
        return slope

    def _identify_bottlenecks(self, metrics: List[PerformanceMetrics]) -> List[str]:
        """Identify performance bottlenecks."""
        bottlenecks = []

        avg_nps = statistics.mean(m.nps for m in metrics)
        avg_time = statistics.mean(m.search_time for m in metrics)
        avg_depth = statistics.mean(m.depth_reached for m in metrics)

        # Check NPS performance
        if avg_nps < self.target_nps * 0.5:
            bottlenecks.append("severe_nps_bottleneck")
        elif avg_nps < self.target_nps * 0.8:
            bottlenecks.append("moderate_nps_bottleneck")

        # Check response time
        if avg_time > self.target_response_time * 2:
            bottlenecks.append("severe_time_bottleneck")
        elif avg_time > self.target_response_time * 1.5:
            bottlenecks.append("moderate_time_bottleneck")

        # Check search depth efficiency
        if avg_depth < 8:
            bottlenecks.append("insufficient_depth")
        elif avg_depth > 25:
            bottlenecks.append("excessive_depth")

        # Check for high variability
        nps_cv = statistics.stdev(m.nps for m in metrics) / avg_nps
        if nps_cv > 0.3:
            bottlenecks.append("unstable_performance")

        return bottlenecks

    def _generate_recommendations(self, analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate optimization recommendations."""
        recommendations = []

        bottlenecks = analysis.get("bottlenecks", [])
        performance = analysis.get("performance_summary", {})

        # NPS optimization
        if "severe_nps_bottleneck" in bottlenecks:
            recommendations.append({
                "type": "increase_optimization_level",
                "priority": "high",
                "description": "Increase optimization level to improve NPS",
                "target": "nps"
            })

        # Time optimization
        if "moderate_time_bottleneck" in bottlenecks:
            recommendations.append({
                "type": "adaptive_depth",
                "priority": "medium",
                "description": "Enable adaptive depth control for faster responses",
                "target": "response_time"
            })

        # Depth optimization
        if "insufficient_depth" in bottlenecks:
            recommendations.append({
                "type": "increase_search_depth",
                "priority": "medium",
                "description": "Increase search depth for better accuracy",
                "target": "accuracy"
            })

        # Stability improvement
        if "unstable_performance" in bottlenecks:
            recommendations.append({
                "type": "stabilize_performance",
                "priority": "low",
                "description": "Implement performance stabilization measures",
                "target": "stability"
            })

        return recommendations

    async def _apply_optimizations(self, recommendations: List[Dict[str, Any]]) -> bool:
        """Apply optimization recommendations."""
        try:
            applied_count = 0

            for rec in recommendations:
                if rec["type"] == "increase_optimization_level":
                    if self.optimization_level != OptimizationLevel.MAXIMUM:
                        self._increase_optimization_level()
                        applied_count += 1

                elif rec["type"] == "adaptive_depth":
                    self.adaptive_depth_enabled = True
                    applied_count += 1

                elif rec["type"] == "increase_search_depth":
                    self._adjust_search_depths(1.1)
                    applied_count += 1

                elif rec["type"] == "stabilize_performance":
                    self._enable_performance_stabilization()
                    applied_count += 1

            self.logger.info(f"Applied {applied_count} optimizations")
            return applied_count > 0

        except Exception as e:
            self.logger.error(f"Failed to apply optimizations: {e}")
            return False

    def _increase_optimization_level(self) -> None:
        """Increase optimization level."""
        levels = [OptimizationLevel.CONSERVATIVE, OptimizationLevel.BALANCED,
                 OptimizationLevel.AGGRESSIVE, OptimizationLevel.MAXIMUM]

        current_index = levels.index(self.optimization_level)
        if current_index < len(levels) - 1:
            self.optimization_level = levels[current_index + 1]
            self.logger.info(f"Increased optimization level to {self.optimization_level.value}")

    def _adjust_search_depths(self, factor: float) -> None:
        """Adjust search depths by factor."""
        for profile in self.profiles.values():
            profile.opening_depth = int(profile.opening_depth * factor)
            profile.middlegame_depth = int(profile.middlegame_depth * factor)
            profile.endgame_depth = int(profile.endgame_depth * factor)

    def _enable_performance_stabilization(self) -> None:
        """Enable performance stabilization measures."""
        self.adaptive_time_enabled = True
        self.dynamic_pruning_enabled = True

    def get_optimization_recommendations(self, position_fen: str = None) -> List[Dict[str, Any]]:
        """Get optimization recommendations for current state."""
        analysis = self.analyze_performance()
        return self._generate_recommendations(analysis)

    def get_current_profile(self) -> OptimizationProfile:
        """Get current optimization profile."""
        return self.profiles[self.optimization_level]

    def set_optimization_level(self, level: OptimizationLevel) -> None:
        """Set optimization level."""
        self.optimization_level = level
        self.logger.info(f"Optimization level set to {level.value}")

    def get_performance_report(self) -> Dict[str, Any]:
        """Get comprehensive performance report."""
        analysis = self.analyze_performance()

        report = {
            "timestamp": time.time(),
            "optimization_level": self.optimization_level.value,
            "performance_analysis": analysis,
            "optimization_stats": self.optimization_stats,
            "engine_performance": self._get_engine_comparison(),
            "recommendations": self.get_optimization_recommendations(),
            "targets": {
                "nps": self.target_nps,
                "response_time": self.target_response_time,
                "memory_usage": self.target_memory_usage
            }
        }

        return report

    def _get_engine_comparison(self) -> Dict[str, Any]:
        """Compare performance across engines."""
        comparison = {}

        for engine_type, metrics_list in self.engine_performance.items():
            if not metrics_list:
                continue

            recent_metrics = metrics_list[-20:]  # Last 20 searches

            comparison[engine_type] = {
                "avg_nps": statistics.mean(m.nps for m in recent_metrics),
                "avg_time": statistics.mean(m.search_time for m in recent_metrics),
                "avg_depth": statistics.mean(m.depth_reached for m in recent_metrics),
                "avg_accuracy": statistics.mean(m.move_accuracy for m in recent_metrics),
                "search_count": len(recent_metrics),
                "stability": 1.0 - (statistics.stdev(m.nps for m in recent_metrics) /
                                  statistics.mean(m.nps for m in recent_metrics))
            }

        return comparison

    def benchmark_engines(self, positions: List[str], depth: int = 10) -> Dict[str, Any]:
        """Benchmark engine performance."""
        # This would be called by the orchestrator
        # Returns benchmark results for analysis
        return {
            "benchmark_positions": positions,
            "target_depth": depth,
            "performance_baseline": self.get_performance_report(),
            "recommendations": self.get_optimization_recommendations()
        }

    def export_performance_data(self, filepath: str) -> bool:
        """Export performance data for analysis."""
        try:
            data = {
                "timestamp": time.time(),
                "optimization_level": self.optimization_level.value,
                "metrics_history": [
                    {
                        "nps": m.nps,
                        "search_time": m.search_time,
                        "nodes_searched": m.nodes_searched,
                        "depth_reached": m.depth_reached,
                        "move_accuracy": m.move_accuracy,
                        "position_complexity": m.position_complexity,
                        "timestamp": m.timestamp
                    }
                    for m in self.metrics_history
                ],
                "engine_performance": {
                    engine_type: [
                        {
                            "nps": m.nps,
                            "search_time": m.search_time,
                            "nodes_searched": m.nodes_searched,
                            "depth_reached": m.depth_reached,
                            "move_accuracy": m.move_accuracy,
                            "timestamp": m.timestamp
                        }
                        for m in metrics_list
                    ]
                    for engine_type, metrics_list in self.engine_performance.items()
                },
                "optimization_stats": self.optimization_stats
            }

            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2)

            self.logger.info(f"Performance data exported to {filepath}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to export performance data: {e}")
            return False

    def reset_performance_data(self) -> None:
        """Reset all performance data."""
        self.metrics_history.clear()
        self.engine_performance.clear()
        self.optimization_stats = {
            "total_optimizations": 0,
            "successful_optimizations": 0,
            "performance_improvements": 0,
            "average_improvement": 0.0
        }
        self.logger.info("Performance data reset")
