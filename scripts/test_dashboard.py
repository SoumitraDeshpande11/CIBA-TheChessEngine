#!/usr/bin/env python3

import json
import os
import sqlite3
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import dash
from dash import dcc, html
from dash.dependencies import Input, Output, State
import numpy as np
from datetime import datetime, timedelta
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import yaml
from notification_handler import NotificationHandler
from report_generator import ReportGenerator
from functools import lru_cache
import threading
import time

class TestDashboard:
    def __init__(self, db_path: str = 'test_history.db', config_path: str = 'config.yaml'):
        self.db_path = db_path
        self.config = self._load_config(config_path)
        self.notification_handler = NotificationHandler(config_path)
        self.report_generator = ReportGenerator(db_path, config_path)
        self.app = dash.Dash(__name__, external_stylesheets=['assets/dashboard.css'])
        self.cache_lock = threading.Lock()
        self.last_cache_update = 0
        self.setup_layout()
        self.setup_callbacks()
    
    def _load_config(self, config_path: str) -> dict:
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    
    @lru_cache(maxsize=32)
    def _get_cached_test_data(self, time_range: str, max_points: int) -> pd.DataFrame:
        """Cached version of test data retrieval"""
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
        LIMIT ?
        """
        
        data = pd.read_sql_query(
            query,
            conn,
            params=(start_time.isoformat(), max_points)
        )
        
        conn.close()
        return data
    
    def _get_test_data(self, time_range: str) -> pd.DataFrame:
        """Get test data with cache management"""
        current_time = time.time()
        cache_duration = self.config['dashboard'].get('cache_duration', 60)  # Default 60 seconds
        
        with self.cache_lock:
            if current_time - self.last_cache_update > cache_duration:
                # Clear cache if it's expired
                self._get_cached_test_data.cache_clear()
                self.last_cache_update = current_time
            
            return self._get_cached_test_data(
                time_range,
                self.config['dashboard']['max_data_points']
            )
    
    def _calculate_metrics(self, data: pd.DataFrame) -> dict:
        """Calculate metrics with caching"""
        if data.empty:
            return {
                'success_rate': 0,
                'coverage': 0,
                'avg_performance': 0,
                'memory_usage': 0
            }
        
        latest = data.iloc[0]
        
        # Calculate trend indicators
        if len(data) > 1:
            prev = data.iloc[1]
            coverage_trend = latest['coverage_percentage'] - prev['coverage_percentage']
            performance_trend = latest['avg_benchmark_time'] - prev['avg_benchmark_time']
            memory_trend = latest['memory_usage'] - prev['memory_usage']
        else:
            coverage_trend = performance_trend = memory_trend = 0
        
        return {
            'success_rate': (latest['passed_tests'] / latest['total_tests']) * 100,
            'coverage': latest['coverage_percentage'],
            'avg_performance': latest['avg_benchmark_time'],
            'memory_usage': latest['memory_usage'],
            'coverage_trend': coverage_trend,
            'performance_trend': performance_trend,
            'memory_trend': memory_trend
        }
    
    def _check_alerts(self, metrics: dict):
        # Check coverage drop
        if metrics['coverage'] < self.config['alerts']['coverage_drop']:
            self.notification_handler.add_alert({
                'type': 'warning',
                'message': f'Code coverage dropped to {metrics["coverage"]:.1f}%'
            })
        
        # Check performance degradation
        if metrics['avg_performance'] > self.config['alerts']['performance_degradation']:
            self.notification_handler.add_alert({
                'type': 'warning',
                'message': f'Performance degraded to {metrics["avg_performance"]:.2f}ms'
            })
        
        # Check memory usage
        if metrics['memory_usage'] > self.config['alerts']['memory_increase']:
            self.notification_handler.add_alert({
                'type': 'warning',
                'message': f'Memory usage increased to {metrics["memory_usage"]:.1f}MB'
            })
    
    def _create_metric_card(self, title: str, value: str, trend: float = None) -> html.Div:
        """Create metric card with trend indicator"""
        trend_class = 'trend-up' if trend > 0 else 'trend-down' if trend < 0 else ''
        trend_arrow = '↑' if trend > 0 else '↓' if trend < 0 else ''
        
        return html.Div([
            html.H3(title),
            html.Div([
                html.Span(value, className='metric-value'),
                html.Span(f" {trend_arrow}", className=f'trend-indicator {trend_class}') if trend is not None else None
            ], className='metric-value-container')
        ])
    
    def setup_layout(self):
        self.app.layout = html.Div([
            html.H1("NNUE Test Dashboard", className="dashboard-title"),
            
            # Summary Cards
            html.Div([
                html.Div(id='success-rate-card', className='metric-card'),
                html.Div(id='coverage-card', className='metric-card'),
                html.Div(id='performance-card', className='metric-card'),
                html.Div(id='memory-card', className='metric-card')
            ], className='metric-cards'),
            
            # Controls Section
            html.Div([
                # Time Range Selector
                html.Div([
                    html.Label("Time Range:"),
                    dcc.Dropdown(
                        id='time-range-selector',
                        options=[
                            {'label': 'Last 24 Hours', 'value': '24h'},
                            {'label': 'Last 7 Days', 'value': '7d'},
                            {'label': 'Last 30 Days', 'value': '30d'},
                            {'label': 'All Time', 'value': 'all'}
                        ],
                        value=self.config['dashboard']['default_time_range']
                    )
                ], className='time-range-selector'),
                
                # Report Generation Controls
                html.Div([
                    html.Label("Generate Report:"),
                    dcc.Dropdown(
                        id='report-format',
                        options=[
                            {'label': 'HTML', 'value': 'html'},
                            {'label': 'PDF', 'value': 'pdf'},
                            {'label': 'JSON', 'value': 'json'},
                            {'label': 'CSV', 'value': 'csv'}
                        ],
                        value='html'
                    ),
                    html.Button('Generate Report', id='generate-report-button', className='button'),
                    html.Div(id='report-status')
                ], className='report-controls')
            ], className='controls-section'),
            
            # Tabs
            dcc.Tabs([
                dcc.Tab(label='Test Results', children=[
                    dcc.Graph(id='test-results-plot'),
                    dcc.Graph(id='coverage-plot')
                ]),
                dcc.Tab(label='Performance', children=[
                    dcc.Graph(id='performance-plot'),
                    dcc.Graph(id='memory-plot')
                ]),
                dcc.Tab(label='Quality Metrics', children=[
                    dcc.Graph(id='quality-metrics-plot'),
                    html.Div(id='static-analysis-results')
                ])
            ]),
            
            # Alerts Section
            html.Div([
                html.H2("Recent Alerts"),
                html.Div(id='alerts-container')
            ], className='alerts-section'),
            
            # Recent Failures
            html.Div([
                html.H2("Recent Failures"),
                html.Div(id='failures-container')
            ], className='failures-section'),
            
            # Hidden divs for storing data
            dcc.Store(id='test-data'),
            dcc.Store(id='report-path'),
            
            # Interval for auto-refresh
            dcc.Interval(
                id='interval-component',
                interval=self.config['dashboard']['refresh_interval'] * 1000,
                n_intervals=0
            )
        ])
    
    def setup_callbacks(self):
        @self.app.callback(
            [Output('test-data', 'data'),
             Output('success-rate-card', 'children'),
             Output('coverage-card', 'children'),
             Output('performance-card', 'children'),
             Output('memory-card', 'children')],
            [Input('time-range-selector', 'value'),
             Input('interval-component', 'n_intervals')]
        )
        def update_metrics(time_range, n_intervals):
            data = self._get_test_data(time_range)
            metrics = self._calculate_metrics(data)
            
            # Check for alerts
            self._check_alerts(metrics)
            
            return (
                data.to_json(date_format='iso', orient='split'),
                self._create_metric_card('Success Rate', f"{metrics['success_rate']:.1f}%"),
                self._create_metric_card('Code Coverage', f"{metrics['coverage']:.1f}%", metrics['coverage_trend']),
                self._create_metric_card('Avg Performance', f"{metrics['avg_performance']:.2f}ms", -metrics['performance_trend']),
                self._create_metric_card('Memory Usage', f"{metrics['memory_usage']:.1f}MB", metrics['memory_trend'])
            )
        
        @self.app.callback(
            [Output('test-results-plot', 'figure'),
             Output('coverage-plot', 'figure'),
             Output('performance-plot', 'figure'),
             Output('memory-plot', 'figure'),
             Output('quality-metrics-plot', 'figure'),
             Output('static-analysis-results', 'children'),
             Output('alerts-container', 'children'),
             Output('failures-container', 'children')],
            [Input('test-data', 'data')]
        )
        def update_plots(json_data):
            if not json_data:
                return [go.Figure()] * 7 + [html.Div()]
            
            data = pd.read_json(json_data, orient='split')
            
            return [
                self._create_test_results_plot(data),
                self._create_coverage_plot(data),
                self._create_performance_plot(data),
                self._create_memory_plot(data),
                self._create_quality_metrics_plot(data),
                self._create_static_analysis_results(data),
                self._create_alerts_container(),
                self._create_failures_container()
            ]
        
        @self.app.callback(
            [Output('report-status', 'children'),
             Output('report-path', 'data')],
            [Input('generate-report-button', 'n_clicks')],
            [State('time-range-selector', 'value'),
             State('report-format', 'value')]
        )
        def generate_report(n_clicks, time_range, format):
            if n_clicks is None:
                return html.Div(), None
            
            try:
                report_path = self.report_generator.generate_report(time_range, format)
                return html.Div([
                    html.P("Report generated successfully!", className='success-message'),
                    html.A('Download Report', href=f'/download/{os.path.basename(report_path)}', className='download-link')
                ]), report_path
            except Exception as e:
                return html.Div(f"Error generating report: {str(e)}", className='error-message'), None
    
    def _create_test_results_plot(self, data: pd.DataFrame) -> go.Figure:
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=data['timestamp'],
            y=data['passed_tests'],
            name='Passed',
            line=dict(color='green')
        ))
        
        fig.add_trace(go.Scatter(
            x=data['timestamp'],
            y=data['failed_tests'],
            name='Failed',
            line=dict(color='red')
        ))
        
        fig.update_layout(
            title='Test Results Over Time',
            xaxis_title='Time',
            yaxis_title='Number of Tests',
            template='plotly_white',
            hovermode='x unified'
        )
        
        return fig
    
    def _create_coverage_plot(self, data: pd.DataFrame) -> go.Figure:
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=data['timestamp'],
            y=data['coverage_percentage'],
            name='Coverage',
            line=dict(color='blue')
        ))
        
        fig.update_layout(
            title='Code Coverage Over Time',
            xaxis_title='Time',
            yaxis_title='Coverage Percentage',
            template='plotly_white',
            hovermode='x unified'
        )
        
        return fig
    
    def _create_performance_plot(self, data: pd.DataFrame) -> go.Figure:
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=data['timestamp'],
            y=data['avg_benchmark_time'],
            name='Performance',
            line=dict(color='purple')
        ))
        
        fig.update_layout(
            title='Performance Over Time',
            xaxis_title='Time',
            yaxis_title='Average Time (ms)',
            template='plotly_white',
            hovermode='x unified'
        )
        
        return fig
    
    def _create_memory_plot(self, data: pd.DataFrame) -> go.Figure:
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=data['timestamp'],
            y=data['memory_usage'],
            name='Memory Usage',
            line=dict(color='orange')
        ))
        
        fig.update_layout(
            title='Memory Usage Over Time',
            xaxis_title='Time',
            yaxis_title='Memory Usage (MB)',
            template='plotly_white',
            hovermode='x unified'
        )
        
        return fig
    
    def _create_quality_metrics_plot(self, data: pd.DataFrame) -> go.Figure:
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=data['timestamp'],
            y=data['static_analysis_issues'],
            name='Static Analysis Issues',
            line=dict(color='red')
        ))
        
        fig.add_trace(go.Scatter(
            x=data['timestamp'],
            y=data['memory_leaks'],
            name='Memory Leaks',
            line=dict(color='orange')
        ))
        
        fig.add_trace(go.Scatter(
            x=data['timestamp'],
            y=data['compiler_warnings'],
            name='Compiler Warnings',
            line=dict(color='yellow')
        ))
        
        fig.update_layout(
            title='Quality Metrics Over Time',
            xaxis_title='Time',
            yaxis_title='Number of Issues',
            template='plotly_white',
            hovermode='x unified'
        )
        
        return fig
    
    def _create_static_analysis_results(self, data: pd.DataFrame) -> html.Div:
        if data.empty:
            return html.Div("No static analysis results available")
        
        latest = data.iloc[0]
        return html.Div([
            html.H3("Latest Static Analysis Results"),
            html.Div([
                html.P(f"Static Analysis Issues: {latest['static_analysis_issues']}"),
                html.P(f"Memory Leaks: {latest['memory_leaks']}"),
                html.P(f"Compiler Warnings: {latest['compiler_warnings']}")
            ])
        ])
    
    def _create_alerts_container(self) -> html.Div:
        alert_summary = self.notification_handler.get_alert_summary()
        
        return html.Div([
            html.Div([
                html.H4(f"Total Alerts: {alert_summary['total_alerts']}"),
                html.P(f"Errors: {alert_summary['error_count']}"),
                html.P(f"Warnings: {alert_summary['warning_count']}")
            ]),
            html.Div([
                html.H4("Latest Alert"),
                html.P(alert_summary['latest_alert']['message'] if alert_summary['latest_alert'] else "No alerts")
            ]) if alert_summary['latest_alert'] else html.Div()
        ])
    
    def _create_failures_container(self) -> html.Div:
        conn = sqlite3.connect(self.db_path)
        failures = pd.read_sql_query(
            "SELECT * FROM test_failures ORDER BY timestamp DESC LIMIT 5",
            conn
        )
        conn.close()
        
        if failures.empty:
            return html.Div("No recent failures")
        
        return html.Div([
            html.Div([
                html.H4(failure['test_name']),
                html.P(failure['failure_message']),
                html.Small(failure['timestamp'])
            ], className='failure-item') for _, failure in failures.iterrows()
        ])
    
    def run_server(self):
        self.app.run_server(
            debug=self.config['dashboard']['debug'],
            port=self.config['dashboard']['port']
        )

def main():
    import argparse
    parser = argparse.ArgumentParser(description='Test dashboard')
    parser.add_argument('--db', default='test_history.db', help='Path to test history database')
    parser.add_argument('--config', default='config.yaml', help='Path to config file')
    args = parser.parse_args()
    
    dashboard = TestDashboard(args.db, args.config)
    dashboard.run_server()

if __name__ == '__main__':
    main() 