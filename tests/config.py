import os
import psutil
from typing import Dict

# System resource limits
RESOURCE_LIMITS = {
    'max_cpu_percent': 80.0,  # Maximum CPU usage percentage
    'max_memory_gb': 4.0,     # Maximum memory usage in GB
    'max_test_time': 300,     # Maximum time for single test in seconds
}

# Test suite configurations
TEST_CONFIG = {
    'parallel_tests': True,   # Run tests in parallel
    'num_processes': max(1, os.cpu_count() - 1),  # Leave one CPU core free
    'verbosity': 2,
    'fail_fast': False,
}

# Performance benchmark thresholds
PERFORMANCE_THRESHOLDS = {
    'min_nps': 100_000,      # Minimum nodes per second
    'max_move_time': 5.0,    # Maximum time per move in seconds
    'min_hash_efficiency': 0.4,  # Minimum hash table efficiency
}

def get_system_resources() -> Dict:
    """Get current system resource usage"""
    process = psutil.Process()
    return {
        'cpu_percent': process.cpu_percent(),
        'memory_gb': process.memory_info().rss / (1024 * 1024 * 1024),
        'num_threads': process.num_threads(),
    }

def check_resource_limits() -> bool:
    """Check if current resource usage is within limits"""
    resources = get_system_resources()
    return (resources['cpu_percent'] < RESOURCE_LIMITS['max_cpu_percent'] and
            resources['memory_gb'] < RESOURCE_LIMITS['max_memory_gb']) 