#!/usr/bin/env python3

import pandas as pd
import sqlite3
import json
import yaml
from datetime import datetime, timedelta
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pdfkit
from jinja2 import Template
import os
from typing import Dict, Any, List
import logging

class ReportGenerator:
    def __init__(self, db_path: str = 'test_history.db', config_path: str = 'config.yaml'):
        self.db_path = db_path
        self.config = self._load_config(config_path)
        self.setup_logging()
    
    def setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('reports.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger('ReportGenerator')
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    
    def generate_report(self, time_range: str = '7d', format: str = 'html') -> str:
        """Generate a comprehensive test report in the specified format."""
        data = self._get_test_data(time_range)
        metrics = self._calculate_metrics(data)
        plots = self._generate_plots(data)
        
        if format == 'html':
            return self._generate_html_report(data, metrics, plots)
        elif format == 'pdf':
            return self._generate_pdf_report(data, metrics, plots)
        elif format == 'json':
            return self._generate_json_report(data, metrics)
        elif format == 'csv':
            return self._generate_csv_report(data)
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    def _get_test_data(self, time_range: str) -> pd.DataFrame:
        conn = sqlite3.connect(self.db_path)
        
        if time_range == '24h':
            start_time = datetime.now() - timedelta(hours=24)
        elif time_range == '7d':
            start_time = datetime.now() - timedelta(days=7)
        elif time_range == '30d':
            start_time = datetime.now() - timedelta(days=30)
        else:
            start_time = datetime.min
        
        query = """
        SELECT * FROM test_runs 
        WHERE timestamp >= ?
        ORDER BY timestamp DESC
        """
        
        data = pd.read_sql_query(query, conn, params=(start_time.isoformat(),))
        conn.close()
        return data
    
    def _calculate_metrics(self, data: pd.DataFrame) -> Dict[str, Any]:
        if data.empty:
            return {
                'success_rate': 0,
                'coverage': 0,
                'avg_performance': 0,
                'memory_usage': 0,
                'quality_score': 0
            }
        
        latest = data.iloc[0]
        
        # Calculate quality score based on various metrics
        quality_score = 100 - (
            latest['static_analysis_issues'] * 5 +
            latest['memory_leaks'] * 10 +
            latest['compiler_warnings'] * 2
        )
        quality_score = max(0, min(100, quality_score))
        
        return {
            'success_rate': (latest['passed_tests'] / latest['total_tests']) * 100,
            'coverage': latest['coverage_percentage'],
            'avg_performance': latest['avg_benchmark_time'],
            'memory_usage': latest['memory_usage'],
            'quality_score': quality_score,
            'total_tests': latest['total_tests'],
            'passed_tests': latest['passed_tests'],
            'failed_tests': latest['failed_tests'],
            'skipped_tests': latest['skipped_tests'],
            'static_analysis_issues': latest['static_analysis_issues'],
            'memory_leaks': latest['memory_leaks'],
            'compiler_warnings': latest['compiler_warnings']
        }
    
    def _generate_plots(self, data: pd.DataFrame) -> Dict[str, go.Figure]:
        plots = {}
        
        # Test Results Plot
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(
            go.Scatter(
                x=data['timestamp'],
                y=data['passed_tests'],
                name='Passed',
                line=dict(color='green')
            )
        )
        fig.add_trace(
            go.Scatter(
                x=data['timestamp'],
                y=data['failed_tests'],
                name='Failed',
                line=dict(color='red')
            )
        )
        fig.add_trace(
            go.Scatter(
                x=data['timestamp'],
                y=data['coverage_percentage'],
                name='Coverage',
                line=dict(color='blue', dash='dash'),
                yaxis='y2'
            ),
            secondary_y=True
        )
        fig.update_layout(
            title='Test Results and Coverage',
            xaxis_title='Time',
            yaxis_title='Number of Tests',
            yaxis2_title='Coverage %',
            template='plotly_white'
        )
        plots['test_results'] = fig
        
        # Performance Plot
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=data['timestamp'],
                y=data['avg_benchmark_time'],
                name='Performance',
                line=dict(color='purple')
            )
        )
        fig.update_layout(
            title='Performance Over Time',
            xaxis_title='Time',
            yaxis_title='Average Time (ms)',
            template='plotly_white'
        )
        plots['performance'] = fig
        
        # Quality Metrics Plot
        fig = go.Figure()
        for metric, color in [
            ('static_analysis_issues', 'red'),
            ('memory_leaks', 'orange'),
            ('compiler_warnings', 'yellow')
        ]:
            fig.add_trace(
                go.Scatter(
                    x=data['timestamp'],
                    y=data[metric],
                    name=metric.replace('_', ' ').title(),
                    line=dict(color=color)
                )
            )
        fig.update_layout(
            title='Quality Metrics Over Time',
            xaxis_title='Time',
            yaxis_title='Number of Issues',
            template='plotly_white'
        )
        plots['quality_metrics'] = fig
        
        return plots
    
    def _generate_html_report(self, data: pd.DataFrame, metrics: Dict[str, Any], plots: Dict[str, go.Figure]) -> str:
        template = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>NNUE Test Report</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                .metric-card { 
                    background: #f8f9fa;
                    border-radius: 8px;
                    padding: 15px;
                    margin: 10px;
                    display: inline-block;
                    width: 200px;
                }
                .metric-value {
                    font-size: 24px;
                    font-weight: bold;
                    color: #007bff;
                }
                .plot-container {
                    margin: 20px 0;
                }
                .summary-section {
                    margin: 20px 0;
                }
            </style>
        </head>
        <body>
            <h1>NNUE Test Report</h1>
            <p>Generated at: {{ timestamp }}</p>
            
            <div class="summary-section">
                <h2>Summary Metrics</h2>
                <div class="metric-card">
                    <h3>Success Rate</h3>
                    <div class="metric-value">{{ "%.1f"|format(metrics.success_rate) }}%</div>
                </div>
                <div class="metric-card">
                    <h3>Code Coverage</h3>
                    <div class="metric-value">{{ "%.1f"|format(metrics.coverage) }}%</div>
                </div>
                <div class="metric-card">
                    <h3>Performance</h3>
                    <div class="metric-value">{{ "%.2f"|format(metrics.avg_performance) }}ms</div>
                </div>
                <div class="metric-card">
                    <h3>Quality Score</h3>
                    <div class="metric-value">{{ "%.1f"|format(metrics.quality_score) }}</div>
                </div>
            </div>
            
            <div class="plot-container">
                <h2>Test Results and Coverage</h2>
                {{ plots.test_results.to_html(full_html=False) }}
            </div>
            
            <div class="plot-container">
                <h2>Performance Trends</h2>
                {{ plots.performance.to_html(full_html=False) }}
            </div>
            
            <div class="plot-container">
                <h2>Quality Metrics</h2>
                {{ plots.quality_metrics.to_html(full_html=False) }}
            </div>
            
            <div class="summary-section">
                <h2>Detailed Metrics</h2>
                <table border="1">
                    <tr>
                        <th>Metric</th>
                        <th>Value</th>
                    </tr>
                    <tr>
                        <td>Total Tests</td>
                        <td>{{ metrics.total_tests }}</td>
                    </tr>
                    <tr>
                        <td>Passed Tests</td>
                        <td>{{ metrics.passed_tests }}</td>
                    </tr>
                    <tr>
                        <td>Failed Tests</td>
                        <td>{{ metrics.failed_tests }}</td>
                    </tr>
                    <tr>
                        <td>Skipped Tests</td>
                        <td>{{ metrics.skipped_tests }}</td>
                    </tr>
                    <tr>
                        <td>Static Analysis Issues</td>
                        <td>{{ metrics.static_analysis_issues }}</td>
                    </tr>
                    <tr>
                        <td>Memory Leaks</td>
                        <td>{{ metrics.memory_leaks }}</td>
                    </tr>
                    <tr>
                        <td>Compiler Warnings</td>
                        <td>{{ metrics.compiler_warnings }}</td>
                    </tr>
                </table>
            </div>
        </body>
        </html>
        """
        
        return Template(template).render(
            timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            metrics=metrics,
            plots=plots
        )
    
    def _generate_pdf_report(self, data: pd.DataFrame, metrics: Dict[str, Any], plots: Dict[str, go.Figure]) -> str:
        html_content = self._generate_html_report(data, metrics, plots)
        pdf_path = f'reports/test_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
        
        # Ensure reports directory exists
        os.makedirs('reports', exist_ok=True)
        
        # Convert HTML to PDF
        pdfkit.from_string(html_content, pdf_path)
        return pdf_path
    
    def _generate_json_report(self, data: pd.DataFrame, metrics: Dict[str, Any]) -> str:
        report = {
            'timestamp': datetime.now().isoformat(),
            'metrics': metrics,
            'data': data.to_dict(orient='records')
        }
        
        json_path = f'reports/test_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        os.makedirs('reports', exist_ok=True)
        
        with open(json_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        return json_path
    
    def _generate_csv_report(self, data: pd.DataFrame) -> str:
        csv_path = f'reports/test_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
        os.makedirs('reports', exist_ok=True)
        
        data.to_csv(csv_path, index=False)
        return csv_path

def main():
    import argparse
    parser = argparse.ArgumentParser(description='Generate test reports')
    parser.add_argument('--db', default='test_history.db', help='Path to test history database')
    parser.add_argument('--config', default='config.yaml', help='Path to config file')
    parser.add_argument('--time-range', default='7d', choices=['24h', '7d', '30d', 'all'], help='Time range for report')
    parser.add_argument('--format', default='html', choices=['html', 'pdf', 'json', 'csv'], help='Report format')
    args = parser.parse_args()
    
    generator = ReportGenerator(args.db, args.config)
    report_path = generator.generate_report(args.time_range, args.format)
    print(f"Report generated: {report_path}")

if __name__ == '__main__':
    main() 