import ray
import chess
from typing import Dict, List, Optional, Tuple
import numpy as np
from ciba_interface import CIBAInterface
import queue
import threading
import time

@ray.remote
class SearchWorker:
    def __init__(self, config: Dict):
        self.engine = CIBAInterface(config)
        self.current_search = None
        
    def search_position(self, position: chess.Board, depth: int, alpha: float, beta: float) -> Dict:
        """Search a specific position"""
        result = self.engine.get_best_move(
            position,
            depth=depth,
            alpha=alpha,
            beta=beta
        )
        
        return {
            'move': result.move,
            'score': result.score,
            'depth': result.depth,
            'nodes': result.nodes,
            'pv': result.pv
        }
        
    def evaluate_batch(self, positions: List[chess.Board]) -> List[float]:
        """Evaluate a batch of positions"""
        return [self.engine.evaluate_position(pos) for pos in positions]

class DistributedEngine:
    def __init__(self, num_workers: int = 4, config: Dict = None):
        # Initialize Ray if not already started
        if not ray.is_initialized():
            ray.init()
            
        self.config = config or {
            'threads_per_worker': 1,
            'hash_per_worker': 128,
            'batch_size': 1000
        }
        
        # Create workers
        self.workers = [
            SearchWorker.remote(self._get_worker_config(i))
            for i in range(num_workers)
        ]
        
        # Search coordination
        self.search_queue = queue.Queue()
        self.result_queue = queue.Queue()
        self.stop_search = threading.Event()
        
    def search(self, position: chess.Board, depth: int) -> Tuple[chess.Move, float]:
        """Distributed search"""
        self.stop_search.clear()
        
        # Split search among workers
        futures = []
        window_size = 50  # Aspiration window
        
        # Initial search with full window
        alpha, beta = -float('inf'), float('inf')
        
        for worker in self.workers:
            futures.append(
                worker.search_position.remote(
                    position.copy(),
                    depth,
                    alpha,
                    beta
                )
            )
            
        # Gather results
        results = []
        while futures and not self.stop_search.is_set():
            done_id, futures = ray.wait(futures)
            result = ray.get(done_id[0])
            results.append(result)
            
            # Update aspiration window
            if result['score'] <= alpha or result['score'] >= beta:
                alpha = -float('inf')
                beta = float('inf')
            else:
                alpha = result['score'] - window_size
                beta = result['score'] + window_size
                
        # Combine results
        best_result = self._combine_search_results(results)
        return best_result['move'], best_result['score']
        
    def evaluate_positions(self, positions: List[chess.Board]) -> List[float]:
        """Distributed position evaluation"""
        # Split positions among workers
        batch_size = self.config['batch_size']
        position_batches = [
            positions[i:i + batch_size]
            for i in range(0, len(positions), batch_size)
        ]
        
        # Distribute evaluation
        futures = []
        for batch in position_batches:
            worker = self.workers[len(futures) % len(self.workers)]
            futures.append(worker.evaluate_batch.remote(batch))
            
        # Gather results
        results = []
        for future in futures:
            batch_results = ray.get(future)
            results.extend(batch_results)
            
        return results
        
    def stop(self):
        """Stop all searches"""
        self.stop_search.set()
        
    def _get_worker_config(self, worker_id: int) -> Dict:
        """Get configuration for a specific worker"""
        return {
            'threads': self.config['threads_per_worker'],
            'hash': self.config['hash_per_worker'],
            'worker_id': worker_id
        }
        
    def _combine_search_results(self, results: List[Dict]) -> Dict:
        """Combine results from multiple workers"""
        if not results:
            return None
            
        # Find best score
        best_score = -float('inf')
        best_result = None
        
        for result in results:
            if result['score'] > best_score:
                best_score = result['score']
                best_result = result
                
        # Combine node counts
        total_nodes = sum(r['nodes'] for r in results)
        best_result['nodes'] = total_nodes
        
        return best_result
        
    def __del__(self):
        """Cleanup Ray resources"""
        if ray.is_initialized():
            ray.shutdown() 