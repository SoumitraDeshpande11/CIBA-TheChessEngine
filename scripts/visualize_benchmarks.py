#!/usr/bin/env python3

import json
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import os
from datetime import datetime

def load_benchmark_data(json_file):
    with open(json_file, 'r') as f:
        data = json.load(f)
    return data

def create_performance_plots(data, output_dir):
    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    
    # Convert to DataFrame
    df = pd.DataFrame(data['benchmarks'])
    
    # Set style
    sns.set_style("whitegrid")
    plt.rcParams['figure.figsize'] = (12, 8)
    
    # Plot 1: Evaluation Time Distribution
    plt.figure()
    sns.histplot(data=df, x='real_time', bins=30)
    plt.title('Evaluation Time Distribution')
    plt.xlabel('Time (ns)')
    plt.ylabel('Count')
    plt.savefig(os.path.join(output_dir, 'evaluation_time_dist.png'))
    plt.close()
    
    # Plot 2: Performance by Position Type
    plt.figure()
    sns.boxplot(data=df, x='name', y='real_time')
    plt.title('Performance by Position Type')
    plt.xlabel('Position Type')
    plt.ylabel('Time (ns)')
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, 'performance_by_position.png'))
    plt.close()
    
    # Plot 3: Memory Usage Over Time
    if 'memory_usage' in df.columns:
        plt.figure()
        plt.plot(df['memory_usage'])
        plt.title('Memory Usage Over Time')
        plt.xlabel('Test Case')
        plt.ylabel('Memory (MB)')
        plt.savefig(os.path.join(output_dir, 'memory_usage.png'))
        plt.close()
    
    # Plot 4: Performance Trends
    plt.figure()
    sns.lineplot(data=df, x=df.index, y='real_time')
    plt.title('Performance Trends')
    plt.xlabel('Test Case')
    plt.ylabel('Time (ns)')
    plt.savefig(os.path.join(output_dir, 'performance_trends.png'))
    plt.close()
    
    # Generate summary statistics
    summary = {
        'total_tests': len(df),
        'average_time': df['real_time'].mean(),
        'min_time': df['real_time'].min(),
        'max_time': df['real_time'].max(),
        'std_time': df['real_time'].std(),
        'timestamp': datetime.now().isoformat()
    }
    
    # Save summary
    with open(os.path.join(output_dir, 'summary.json'), 'w') as f:
        json.dump(summary, f, indent=2)
    
    # Generate HTML report
    html_report = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>NNUE Benchmark Results</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            .container {{ max-width: 1200px; margin: 0 auto; }}
            .summary {{ background: #f5f5f5; padding: 20px; border-radius: 5px; }}
            .plots {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }}
            .plot {{ text-align: center; }}
            img {{ max-width: 100%; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>NNUE Benchmark Results</h1>
            <div class="summary">
                <h2>Summary</h2>
                <p>Total Tests: {summary['total_tests']}</p>
                <p>Average Time: {summary['average_time']:.2f} ns</p>
                <p>Min Time: {summary['min_time']:.2f} ns</p>
                <p>Max Time: {summary['max_time']:.2f} ns</p>
                <p>Standard Deviation: {summary['std_time']:.2f} ns</p>
                <p>Generated: {summary['timestamp']}</p>
            </div>
            <div class="plots">
                <div class="plot">
                    <h3>Evaluation Time Distribution</h3>
                    <img src="evaluation_time_dist.png" alt="Evaluation Time Distribution">
                </div>
                <div class="plot">
                    <h3>Performance by Position Type</h3>
                    <img src="performance_by_position.png" alt="Performance by Position Type">
                </div>
                <div class="plot">
                    <h3>Memory Usage Over Time</h3>
                    <img src="memory_usage.png" alt="Memory Usage">
                </div>
                <div class="plot">
                    <h3>Performance Trends</h3>
                    <img src="performance_trends.png" alt="Performance Trends">
                </div>
            </div>
        </div>
    </body>
    </html>
    """
    
    with open(os.path.join(output_dir, 'report.html'), 'w') as f:
        f.write(html_report)

def main():
    import argparse
    parser = argparse.ArgumentParser(description='Visualize NNUE benchmark results')
    parser.add_argument('json_file', help='Path to benchmark results JSON file')
    parser.add_argument('--output-dir', default='benchmark-plots', help='Output directory for plots')
    args = parser.parse_args()
    
    data = load_benchmark_data(args.json_file)
    create_performance_plots(data, args.output_dir)

if __name__ == '__main__':
    main() 