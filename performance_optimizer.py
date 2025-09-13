import psutil
import numpy as np
import torch
import chess
from typing import Dict, List, Optional
import threading
from concurrent.futures import ThreadPoolExecutor
import os
import mmap

class PerformanceOptimizer:
    def __init__(self, config: Dict = None):
        self.config = config or {
            'hash_size_mb': 1024,
            'num_threads': psutil.cpu_count(logical=False),
            'batch_size': 1024,
            'use_cuda': torch.cuda.is_available(),
            'prefetch_size': 1000,
            'node_buffer_size': 10000
        }
        
        # Initialize performance monitoring
        self.stats = {
            'nodes_per_second': 0,
            'hash_table_hits': 0,
            'batch_efficiency': 0.0,
            'cpu_usage': 0.0,
            'memory_usage': 0.0
        }
        
        # Memory-mapped node storage
        self.node_storage = self._init_node_storage()
        
        # Thread pool for parallel operations
        self.thread_pool = ThreadPoolExecutor(
            max_workers=self.config['num_threads']
        )
        
    def optimize_search(self, search_params: Dict) -> Dict:
        """Optimize search parameters based on hardware"""
        # Adjust thread count based on CPU
        optimal_threads = self._get_optimal_threads()
        search_params['threads'] = optimal_threads
        
        # Optimize hash table size
        optimal_hash = self._get_optimal_hash_size()
        search_params['hash_size_mb'] = optimal_hash
        
        # Set batch size for neural network
        if self.config['use_cuda']:
            search_params['batch_size'] = self._get_optimal_batch_size()
            
        return search_params
        
    def optimize_memory(self):
        """Optimize memory usage"""
        # Clear unused caches
        torch.cuda.empty_cache()
        
        # Compact hash table if needed
        if self._get_memory_usage() > 90:
            self._compact_hash_table()
            
    def monitor_performance(self, callback=None):
        """Monitor engine performance metrics"""
        def _monitor():
            while True:
                # Update statistics
                self.stats['nodes_per_second'] = self._calculate_nps()
                self.stats['hash_table_hits'] = self._get_hash_hits()
                self.stats['batch_efficiency'] = self._get_batch_efficiency()
                self.stats['cpu_usage'] = psutil.cpu_percent()
                self.stats['memory_usage'] = self._get_memory_usage()
                
                if callback:
                    callback(self.stats)
                    
                time.sleep(1)
                
        # Start monitoring in background thread
        threading.Thread(target=_monitor, daemon=True).start()
        
    def prefetch_hash_entries(self, position: chess.Board, depth: int):
        """Prefetch likely positions into hash table"""
        def _prefetch_worker(move):
            board = position.copy()
            board.push(move)
            
            # Generate and store likely replies
            for reply in board.legal_moves:
                board.push(reply)
                key = self._get_hash_key(board)
                self._prefetch_position(board, key, depth - 2)
                board.pop()
                
        # Prefetch in parallel
        moves = list(position.legal_moves)
        self.thread_pool.map(_prefetch_worker, moves)
        
    def optimize_batch_processing(self, positions: List[chess.Board]) -> List[float]:
        """Optimize neural network batch processing"""
        if not self.config['use_cuda']:
            return self._evaluate_cpu(positions)
            
        # Determine optimal batch size
        batch_size = self._get_optimal_batch_size()
        
        # Process in optimized batches
        results = []
        for i in range(0, len(positions), batch_size):
            batch = positions[i:i + batch_size]
            batch_results = self._evaluate_gpu_batch(batch)
            results.extend(batch_results)
            
        return results
        
    def _init_node_storage(self) -> mmap.mmap:
        """Initialize memory-mapped storage for search nodes"""
        storage_size = self.config['node_buffer_size'] * 64  # 64 bytes per node
        
        # Create memory-mapped file
        fd = os.open('node_storage.tmp', os.O_CREAT | os.O_TRUNC | os.O_RDWR)
        os.truncate(fd, storage_size)
        
        return mmap.mmap(fd, storage_size)
        
    def _get_optimal_threads(self) -> int:
        """Determine optimal number of search threads"""
        physical_cores = psutil.cpu_count(logical=False)
        
        # Leave some cores for system and neural network
        if physical_cores >= 8:
            return physical_cores - 2
        else:
            return max(1, physical_cores - 1)
            
    def _get_optimal_hash_size(self) -> int:
        """Determine optimal hash table size"""
        available_memory = psutil.virtual_memory().available
        
        # Use up to 75% of available memory
        return min(
            self.config['hash_size_mb'],
            int(available_memory * 0.75 / (1024 * 1024))
        )
        
    def _get_optimal_batch_size(self) -> int:
        """Determine optimal neural network batch size"""
        if not self.config['use_cuda']:
            return 1
            
        # Start with default batch size
        batch_size = self.config['batch_size']
        
        # Adjust based on GPU memory
        gpu_memory = torch.cuda.get_device_properties(0).total_memory
        if gpu_memory < 4 * 1024 * 1024 * 1024:  # Less than 4GB
            batch_size //= 2
            
        return batch_size
        
    def _compact_hash_table(self):
        """Compact hash table to reduce memory usage"""
        # Implementation depends on hash table structure
        pass
        
    def _get_memory_usage(self) -> float:
        """Get current memory usage percentage"""
        return psutil.virtual_memory().percent
        
    def _calculate_nps(self) -> int:
        """Calculate nodes per second"""
        # Implementation depends on search statistics
        pass 