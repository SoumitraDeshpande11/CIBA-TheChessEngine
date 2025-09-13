#!/usr/bin/env python3

import json
import os
import sqlite3
from datetime import datetime
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np

class TestHistory:
    def __init__(self, db_path='test_history.db'):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS test_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT,
                    commit_hash TEXT,
                    total_tests INTEGER,
                    passed_tests INTEGER,
                    failed_tests INTEGER,
                    skipped_tests INTEGER,
                    duration REAL,
                    coverage_percentage REAL,
                    avg_benchmark_time REAL,
                    memory_usage REAL,
                    static_analysis_issues INTEGER,
                    memory_leaks INTEGER,
                    compiler_warnings INTEGER
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS test_failures (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id INTEGER,
                    test_name TEXT,
                    failure_type TEXT,
                    failure_message TEXT,
                    stack_trace TEXT,
                    FOREIGN KEY (run_id) REFERENCES test_runs(id)
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS performance_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id INTEGER,
                    metric_name TEXT,
                    value REAL,
                    FOREIGN KEY (run_id) REFERENCES test_runs(id)
                )
            ''')
    
    def add_test_run(self, test_results, benchmark_results, coverage_results, commit_hash):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute('''
                INSERT INTO test_runs (
                    timestamp, commit_hash, total_tests, passed_tests,
                    failed_tests, skipped_tests, duration, coverage_percentage,
                    avg_benchmark_time, memory_usage, static_analysis_issues,
                    memory_leaks, compiler_warnings
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                datetime.now().isoformat(),
                commit_hash,
                test_results['total'],
                test_results['passed'],
                test_results['failed'],
                test_results['skipped'],
                test_results['duration'],
                coverage_results['percentage'],
                benchmark_results['average_time'],
                benchmark_results.get('memory_usage', 0),
                test_results.get('static_analysis_issues', 0),
                test_results.get('memory_leaks', 0),
                test_results.get('compiler_warnings', 0)
            ))
            
            run_id = cursor.lastrowid
            
            # Store test failures
            for failure in test_results['failures']:
                conn.execute('''
                    INSERT INTO test_failures (
                        run_id, test_name, failure_type, failure_message, stack_trace
                    ) VALUES (?, ?, ?, ?, ?)
                ''', (
                    run_id,
                    failure['name'],
                    failure['type'],
                    failure['message'],
                    failure.get('stack_trace', '')
                ))
            
            # Store detailed performance metrics
            for metric_name, value in benchmark_results.get('metrics', {}).items():
                conn.execute('''
                    INSERT INTO performance_metrics (run_id, metric_name, value)
                    VALUES (?, ?, ?)
                ''', (run_id, metric_name, value))
    
    def get_test_history(self, limit=100):
        with sqlite3.connect(self.db_path) as conn:
            df = pd.read_sql_query('''
                SELECT * FROM test_runs
                ORDER BY timestamp DESC
                LIMIT ?
            ''', conn, params=(limit,))
            return df
    
    def get_failure_history(self, test_name):
        with sqlite3.connect(self.db_path) as conn:
            df = pd.read_sql_query('''
                SELECT f.*, r.timestamp, r.commit_hash
                FROM test_failures f
                JOIN test_runs r ON f.run_id = r.id
                WHERE f.test_name = ?
                ORDER BY r.timestamp DESC
            ''', conn, params=(test_name,))
            return df
    
    def get_performance_metrics(self, run_id):
        with sqlite3.connect(self.db_path) as conn:
            df = pd.read_sql_query('''
                SELECT metric_name, value
                FROM performance_metrics
                WHERE run_id = ?
            ''', conn, params=(run_id,))
            return df
    
    def generate_trend_plots(self, output_dir):
        os.makedirs(output_dir, exist_ok=True)
        df = self.get_test_history()
        
        # Set style
        sns.set_style("whitegrid")
        plt.rcParams['figure.figsize'] = (12, 8)
        
        # Plot 1: Test Results Trend with Confidence Intervals
        plt.figure()
        for status, color in [('passed', 'green'), ('failed', 'red'), ('skipped', 'gray')]:
            data = df[f'{status}_tests']
            plt.plot(df['timestamp'], data, label=status.capitalize(), color=color)
            # Add confidence interval
            std = data.rolling(window=5).std()
            mean = data.rolling(window=5).mean()
            plt.fill_between(df['timestamp'], mean - std, mean + std, alpha=0.2, color=color)
        plt.title('Test Results Trend with Confidence Intervals')
        plt.xlabel('Time')
        plt.ylabel('Number of Tests')
        plt.legend()
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, 'test_trend.png'))
        plt.close()
        
        # Plot 2: Coverage and Quality Metrics
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 12))
        ax1.plot(df['timestamp'], df['coverage_percentage'], label='Coverage', color='blue')
        ax1.set_title('Code Coverage Trend')
        ax1.set_ylabel('Coverage Percentage')
        ax1.legend()
        
        ax2.plot(df['timestamp'], df['static_analysis_issues'], label='Static Analysis Issues', color='orange')
        ax2.plot(df['timestamp'], df['memory_leaks'], label='Memory Leaks', color='red')
        ax2.plot(df['timestamp'], df['compiler_warnings'], label='Compiler Warnings', color='purple')
        ax2.set_title('Code Quality Metrics')
        ax2.set_ylabel('Number of Issues')
        ax2.legend()
        
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, 'quality_metrics.png'))
        plt.close()
        
        # Plot 3: Performance and Memory Usage
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 12))
        ax1.plot(df['timestamp'], df['avg_benchmark_time'], label='Average Time', color='green')
        ax1.set_title('Performance Trend')
        ax1.set_ylabel('Time (ns)')
        ax1.legend()
        
        ax2.plot(df['timestamp'], df['memory_usage'], label='Memory Usage', color='blue')
        ax2.set_title('Memory Usage Trend')
        ax2.set_ylabel('Memory (MB)')
        ax2.legend()
        
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, 'performance_memory.png'))
        plt.close()
        
        # Generate HTML report with interactive features
        html_report = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>NNUE Test History</title>
            <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .container {{ max-width: 1200px; margin: 0 auto; }}
                .plots {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }}
                .plot {{ text-align: center; }}
                .metrics {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin: 20px 0; }}
                .metric-card {{ 
                    background: #f5f5f5;
                    padding: 15px;
                    border-radius: 5px;
                    text-align: center;
                }}
                .metric-value {{ font-size: 24px; font-weight: bold; }}
                .metric-label {{ color: #666; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>NNUE Test History</h1>
                
                <div class="metrics">
                    <div class="metric-card">
                        <div class="metric-value">{df['success_rate'].iloc[0]:.1f}%</div>
                        <div class="metric-label">Success Rate</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-value">{df['coverage_percentage'].iloc[0]:.1f}%</div>
                        <div class="metric-label">Code Coverage</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-value">{df['avg_benchmark_time'].iloc[0]:.1f}ns</div>
                        <div class="metric-label">Avg Performance</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-value">{df['memory_usage'].iloc[0]:.1f}MB</div>
                        <div class="metric-label">Memory Usage</div>
                    </div>
                </div>
                
                <div class="plots">
                    <div class="plot">
                        <h3>Test Results Trend</h3>
                        <img src="test_trend.png" alt="Test Results Trend">
                    </div>
                    <div class="plot">
                        <h3>Quality Metrics</h3>
                        <img src="quality_metrics.png" alt="Quality Metrics">
                    </div>
                    <div class="plot">
                        <h3>Performance & Memory</h3>
                        <img src="performance_memory.png" alt="Performance & Memory">
                    </div>
                </div>
            </div>
        </body>
        </html>
        """
        
        with open(os.path.join(output_dir, 'history_report.html'), 'w') as f:
            f.write(html_report)
        
        # Save statistics
        stats = self.get_statistics()
        with open(os.path.join(output_dir, 'statistics.json'), 'w') as f:
            json.dump(stats, f, indent=2)
    
    def get_statistics(self):
        df = self.get_test_history()
        if len(df) == 0:
            return {}
            
        # Calculate trends using linear regression
        def calculate_trend(series):
            x = np.arange(len(series))
            slope, _ = np.polyfit(x, series, 1)
            return slope * len(series)  # Total change over the period
        
        return {
            'total_runs': len(df),
            'success_rate': (df['failed_tests'] == 0).mean() * 100,
            'avg_coverage': df['coverage_percentage'].mean(),
            'avg_performance': df['avg_benchmark_time'].mean(),
            'trend_coverage': calculate_trend(df['coverage_percentage']),
            'trend_performance': calculate_trend(df['avg_benchmark_time']),
            'trend_memory': calculate_trend(df['memory_usage']),
            'quality_metrics': {
                'static_analysis_issues': df['static_analysis_issues'].mean(),
                'memory_leaks': df['memory_leaks'].mean(),
                'compiler_warnings': df['compiler_warnings'].mean()
            },
            'recent_failures': len(df[df['failed_tests'] > 0].iloc[:5])  # Failures in last 5 runs
        }

def main():
    import argparse
    parser = argparse.ArgumentParser(description='Track and analyze test history')
    parser.add_argument('--add-run', action='store_true', help='Add a new test run')
    parser.add_argument('--test-results', help='Path to test results JSON file')
    parser.add_argument('--benchmark-results', help='Path to benchmark results JSON file')
    parser.add_argument('--coverage-results', help='Path to coverage results JSON file')
    parser.add_argument('--commit-hash', help='Commit hash for the test run')
    parser.add_argument('--generate-plots', action='store_true', help='Generate trend plots')
    parser.add_argument('--output-dir', default='test-history', help='Output directory for plots')
    args = parser.parse_args()
    
    history = TestHistory()
    
    if args.add_run:
        if not all([args.test_results, args.benchmark_results, args.coverage_results, args.commit_hash]):
            parser.error("--add-run requires --test-results, --benchmark-results, --coverage-results, and --commit-hash")
        
        with open(args.test_results) as f:
            test_results = json.load(f)
        with open(args.benchmark_results) as f:
            benchmark_results = json.load(f)
        with open(args.coverage_results) as f:
            coverage_results = json.load(f)
        
        history.add_test_run(test_results, benchmark_results, coverage_results, args.commit_hash)
    
    if args.generate_plots:
        history.generate_trend_plots(args.output_dir)
        print(f"Generated trend plots in {args.output_dir}")
    
    stats = history.get_statistics()
    if stats:
        print("\nTest History Statistics:")
        print(f"Total Runs: {stats['total_runs']}")
        print(f"Success Rate: {stats['success_rate']:.1f}%")
        print(f"Average Coverage: {stats['avg_coverage']:.1f}%")
        print(f"Average Performance: {stats['avg_performance']:.1f}ns")
        print(f"Coverage Trend: {stats['trend_coverage']:+.1f}%")
        print(f"Performance Trend: {stats['trend_performance']:+.1f}ns")
        print(f"Memory Trend: {stats['trend_memory']:+.1f}MB")
        print("\nQuality Metrics:")
        for metric, value in stats['quality_metrics'].items():
            print(f"- {metric}: {value:.1f}")
        print(f"\nRecent Failures: {stats['recent_failures']}")

if __name__ == '__main__':
    main() 