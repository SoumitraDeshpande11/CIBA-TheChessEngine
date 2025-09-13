#!/usr/bin/env python3

import dash
from dash import html, dcc, dash_table
import dash_bootstrap_components as dbc
from dash.dependencies import Input, Output, State
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime, timedelta
import os
from activity_logger import ActivityLogger, ActivityType
from log_exporter import LogExporter
from auth_manager import AuthManager
import jwt
from functools import wraps
from flask import request, jsonify, current_app, session
import threading
import time
import json

class LogViewer:
    def __init__(self, db_path, config_path, auth_db_path='auth.db'):
        self.db_path = db_path
        self.config_path = config_path
        self.activity_logger = ActivityLogger(db_path, config_path)
        self.log_exporter = LogExporter(db_path, config_path)
        self.auth_manager = AuthManager(auth_db_path)
        self.session_timeout = 30 * 60  # 30 minutes in seconds
        self.active_sessions = {}
        
        # Initialize Dash app
        self.app = dash.Dash(
            __name__,
            external_stylesheets=[
                dbc.themes.BOOTSTRAP,
                '/assets/log_viewer.css'
            ]
        )
        
        # Setup the dashboard
        self.setup_dashboard()
        
        # Start session cleanup thread
        self.start_session_cleanup()
    
    def start_session_cleanup(self):
        """Start a background thread to clean up expired sessions."""
        def cleanup_thread():
            while True:
                current_time = time.time()
                expired_sessions = [
                    session_id for session_id, session_data in self.active_sessions.items()
                    if current_time - session_data['last_activity'] > self.session_timeout
                ]
                
                for session_id in expired_sessions:
                    del self.active_sessions[session_id]
                
                time.sleep(60)  # Check every minute
        
        thread = threading.Thread(target=cleanup_thread, daemon=True)
        thread.start()
    
    def update_session_activity(self, session_id):
        """Update the last activity timestamp for a session."""
        if session_id in self.active_sessions:
            self.active_sessions[session_id]['last_activity'] = time.time()
    
    def create_session(self, user_data):
        """Create a new session for a user."""
        session_id = os.urandom(16).hex()
        self.active_sessions[session_id] = {
            'user_data': user_data,
            'last_activity': time.time()
        }
        return session_id
    
    def get_session_user(self, session_id):
        """Get user data from a session."""
        if session_id in self.active_sessions:
            self.update_session_activity(session_id)
            return self.active_sessions[session_id]['user_data']
        return None
    
    def setup_dashboard(self):
        # Create the layout
        self.app.layout = html.Div([
            # Login Form
            html.Div([
                html.H2("Login", className="login-header"),
                html.Div([
                    html.Label("Username"),
                    dcc.Input(
                        id='username-input',
                        type='text',
                        placeholder='Enter username',
                        className="login-input"
                    ),
                    html.Label("Password"),
                    dcc.Input(
                        id='password-input',
                        type='password',
                        placeholder='Enter password',
                        className="login-input"
                    ),
                    html.Button(
                        "Login",
                        id='login-button',
                        className="login-button"
                    ),
                    html.Div(id='login-error', className="error-message", style={'display': 'none'})
                ], className="login-form")
            ], id='login-container', className="login-container"),
            
            # Session Timeout Warning
            html.Div([
                html.P("Your session will expire soon. Click 'Continue' to stay logged in."),
                html.Button("Continue", id='continue-session-btn', className="button"),
                html.Button("Logout", id='timeout-logout-btn', className="logout-button")
            ], id='session-warning', className="session-warning", style={'display': 'none'}),
            
            # Main Dashboard (initially hidden)
            html.Div([
                # Dashboard Header
                html.Div([
                    html.H1("Log Viewer Dashboard", className="header"),
                    html.Div([
                        html.Span(id='user-info', className="user-info"),
                        html.Div([
                            html.Button(
                                "Notifications",
                                id='notifications-btn',
                                className="button",
                                style={'marginRight': '10px'}
                            ),
                            html.Button(
                                "Settings",
                                id='settings-btn',
                                className="button",
                                style={'marginRight': '10px'}
                            ),
                            html.Button(
                                "Logout",
                                id='logout-button',
                                className="logout-button"
                            )
                        ], className="user-controls-buttons")
                    ], className="user-controls")
                ], className="dashboard-header"),
                
                # Notifications Modal
                dbc.Modal([
                    dbc.ModalHeader("Notifications"),
                    dbc.ModalBody([
                        html.Div([
                            html.Div(id='notifications-list', className="notifications-list"),
                            html.Div([
                                html.Button(
                                    "Mark All as Read",
                                    id='mark-all-read-btn',
                                    className="button"
                                ),
                                html.Button(
                                    "Clear All",
                                    id='clear-notifications-btn',
                                    className="button",
                                    style={'backgroundColor': '#dc3545', 'marginLeft': '10px'}
                                )
                            ], className="notifications-actions")
                        ])
                    ]),
                    dbc.ModalFooter([
                        html.Button(
                            "Close",
                            id='close-notifications',
                            className="button",
                            style={'backgroundColor': '#6c757d'}
                        )
                    ])
                ], id='notifications-modal', is_open=False),
                
                # Settings Modal
                dbc.Modal([
                    dbc.ModalHeader("User Settings"),
                    dbc.ModalBody([
                        html.Div([
                            html.H4("Display Settings"),
                            html.Div([
                                html.Label("Theme"),
                                dcc.Dropdown(
                                    id='theme-selector',
                                    options=[
                                        {'label': 'Light', 'value': 'light'},
                                        {'label': 'Dark', 'value': 'dark'},
                                        {'label': 'System', 'value': 'system'}
                                    ],
                                    value='light',
                                    className="settings-dropdown"
                                )
                            ], className="settings-item"),
                            
                            html.Div([
                                html.Label("Table Rows per Page"),
                                dcc.Dropdown(
                                    id='table-rows-selector',
                                    options=[
                                        {'label': '10', 'value': 10},
                                        {'label': '25', 'value': 25},
                                        {'label': '50', 'value': 50},
                                        {'label': '100', 'value': 100}
                                    ],
                                    value=10,
                                    className="settings-dropdown"
                                )
                            ], className="settings-item"),
                            
                            html.Div([
                                html.Label("Date Format"),
                                dcc.Dropdown(
                                    id='date-format-selector',
                                    options=[
                                        {'label': 'MM/DD/YYYY', 'value': '%m/%d/%Y'},
                                        {'label': 'DD/MM/YYYY', 'value': '%d/%m/%Y'},
                                        {'label': 'YYYY-MM-DD', 'value': '%Y-%m-%d'}
                                    ],
                                    value='%Y-%m-%d',
                                    className="settings-dropdown"
                                )
                            ], className="settings-item"),
                            
                            html.H4("Notification Settings"),
                            html.Div([
                                html.Label("Email Notifications"),
                                dcc.Checklist(
                                    id='email-notifications',
                                    options=[
                                        {'label': 'Session Timeout Warning', 'value': 'session_timeout'},
                                        {'label': 'Password Reset', 'value': 'password_reset'},
                                        {'label': 'User Activity Alerts', 'value': 'activity_alerts'}
                                    ],
                                    value=['session_timeout'],
                                    className="settings-checklist"
                                )
                            ], className="settings-item"),
                            
                            html.Div([
                                html.Label("In-App Notifications"),
                                dcc.Checklist(
                                    id='inapp-notifications',
                                    options=[
                                        {'label': 'Session Timeout Warning', 'value': 'session_timeout'},
                                        {'label': 'Password Reset', 'value': 'password_reset'},
                                        {'label': 'User Activity Alerts', 'value': 'activity_alerts'}
                                    ],
                                    value=['session_timeout', 'password_reset', 'activity_alerts'],
                                    className="settings-checklist"
                                )
                            ], className="settings-item"),
                            
                            html.H4("Email Settings"),
                            html.Div([
                                html.Label("Email Address"),
                                dcc.Input(
                                    id='email-address',
                                    type='email',
                                    placeholder='Enter email address',
                                    className="settings-input"
                                )
                            ], className="settings-item")
                        ])
                    ]),
                    dbc.ModalFooter([
                        html.Button(
                            "Cancel",
                            id='cancel-settings',
                            className="button",
                            style={'backgroundColor': '#6c757d'}
                        ),
                        html.Button(
                            "Save Settings",
                            id='save-settings',
                            className="button"
                        )
                    ])
                ], id='settings-modal', is_open=False),
                
                # Role-based content
                html.Div([
                    # Dashboard Overview
                    html.Div([
                        html.H2("Dashboard Overview"),
                        html.Div([
                            html.Div([
                                html.Div([
                                    html.H3(id='total-users', className="stat-value"),
                                    html.P("Total Users", className="stat-label")
                                ], className="stat-card"),
                                html.Div([
                                    html.H3(id='active-sessions-count', className="stat-value"),
                                    html.P("Active Sessions", className="stat-label")
                                ], className="stat-card"),
                                html.Div([
                                    html.H3(id='total-activities', className="stat-value"),
                                    html.P("Total Activities", className="stat-label")
                                ], className="stat-card"),
                                html.Div([
                                    html.H3(id='alerts-count', className="stat-value"),
                                    html.P("Active Alerts", className="stat-label")
                                ], className="stat-card")
                            ], className="stats-row"),
                            
                            html.Div([
                                html.Div([
                                    html.H4("Recent Activities"),
                                    dash_table.DataTable(
                                        id='recent-activities-table',
                                        columns=[
                                            {'name': 'Timestamp', 'id': 'timestamp'},
                                            {'name': 'User', 'id': 'user_id'},
                                            {'name': 'Activity Type', 'id': 'activity_type'},
                                            {'name': 'Details', 'id': 'details'}
                                        ],
                                        style_table={'overflowX': 'auto'},
                                        style_cell={
                                            'textAlign': 'left',
                                            'padding': '10px',
                                            'whiteSpace': 'normal',
                                            'height': 'auto'
                                        },
                                        style_header={
                                            'backgroundColor': '#f8f9fa',
                                            'fontWeight': 'bold'
                                        },
                                        page_size=5
                                    )
                                ], className="dashboard-card"),
                                
                                html.Div([
                                    html.H4("System Health"),
                                    dcc.Graph(id='system-health-graph')
                                ], className="dashboard-card")
                            ], className="dashboard-row"),
                            
                            html.Div([
                                html.Div([
                                    html.H4("User Activity Trends"),
                                    dcc.Graph(id='user-activity-trends')
                                ], className="dashboard-card"),
                                
                                html.Div([
                                    html.H4("Activity Distribution"),
                                    dcc.Graph(id='activity-distribution')
                                ], className="dashboard-card")
                            ], className="dashboard-row"),
                            
                            # Advanced Analytics Section
                            html.Div([
                                html.H3("Advanced Analytics"),
                                html.Div([
                                    html.Div([
                                        html.H4("Date Range Selection"),
                                        dcc.DatePickerRange(
                                            id='analytics-date-range',
                                            start_date=datetime.now() - timedelta(days=30),
                                            end_date=datetime.now(),
                                            className="date-picker"
                                        )
                                    ], className="dashboard-card"),
                                    
                                    html.Div([
                                        html.H4("Comparative Analysis"),
                                        html.Div([
                                            html.Label("Select Users to Compare"),
                                            dcc.Dropdown(
                                                id='compare-users-selector',
                                                options=[],  # Will be populated dynamically
                                                multi=True,
                                                className="user-dropdown"
                                            ),
                                            html.Button(
                                                "Compare Users",
                                                id='compare-users-btn',
                                                className="button"
                                            )
                                        ], className="comparison-controls")
                                    ], className="dashboard-card")
                                ], className="dashboard-row"),
                                
                                html.Div([
                                    html.Div([
                                        html.H4("Peak Activity Hours"),
                                        dcc.Graph(id='peak-hours-graph')
                                    ], className="dashboard-card"),
                                    
                                    html.Div([
                                        html.H4("User Engagement Score"),
                                        dcc.Graph(id='engagement-score-graph')
                                    ], className="dashboard-card")
                                ], className="dashboard-row"),
                                
                                html.Div([
                                    html.Div([
                                        html.H4("Session Duration Analysis"),
                                        dcc.Graph(id='session-duration-graph')
                                    ], className="dashboard-card"),
                                    
                                    html.Div([
                                        html.H4("Activity Patterns"),
                                        dcc.Graph(id='activity-patterns-graph')
                                    ], className="dashboard-card")
                                ], className="dashboard-row"),
                                
                                # Comparative Analysis Results
                                html.Div([
                                    html.H4("Comparative Analysis Results"),
                                    html.Div([
                                        html.Div([
                                            html.H5("Statistical Significance"),
                                            html.Div([
                                                dash_table.DataTable(
                                                    id='significance-table',
                                                    columns=[
                                                        {'name': 'Metric', 'id': 'metric'},
                                                        {'name': 'P-Value', 'id': 'p_value'},
                                                        {'name': 'Significance', 'id': 'significance'},
                                                        {'name': 'Effect Size', 'id': 'effect_size'}
                                                    ],
                                                    style_table={'overflowX': 'auto'},
                                                    style_cell={
                                                        'textAlign': 'left',
                                                        'padding': '10px',
                                                        'whiteSpace': 'normal',
                                                        'height': 'auto'
                                                    },
                                                    style_header={
                                                        'backgroundColor': '#f8f9fa',
                                                        'fontWeight': 'bold'
                                                    }
                                                )
                                            ], className="significance-table-container")
                                        ], className="dashboard-card"),
                                        
                                        html.Div([
                                            html.H5("Trend Analysis"),
                                            html.Div([
                                                dash_table.DataTable(
                                                    id='trend-analysis-table',
                                                    columns=[
                                                        {'name': 'Metric', 'id': 'metric'},
                                                        {'name': 'Trend', 'id': 'trend'},
                                                        {'name': 'Change Rate', 'id': 'change_rate'},
                                                        {'name': 'Forecast', 'id': 'forecast'}
                                                    ],
                                                    style_table={'overflowX': 'auto'},
                                                    style_cell={
                                                        'textAlign': 'left',
                                                        'padding': '10px',
                                                        'whiteSpace': 'normal',
                                                        'height': 'auto'
                                                    },
                                                    style_header={
                                                        'backgroundColor': '#f8f9fa',
                                                        'fontWeight': 'bold'
                                                    }
                                                )
                                            ], className="trend-analysis-container")
                                        ], className="dashboard-card")
                                    ], className="dashboard-row"),
                                    
                                    html.Div([
                                        html.Div([
                                            html.H5("Activity Comparison"),
                                            dcc.Graph(id='activity-comparison-graph')
                                        ], className="dashboard-card"),
                                        
                                        html.Div([
                                            html.H5("Engagement Comparison"),
                                            dcc.Graph(id='engagement-comparison-graph')
                                        ], className="dashboard-card")
                                    ], className="dashboard-row"),
                                    
                                    html.Div([
                                        html.Div([
                                            html.H5("Session Duration Comparison"),
                                            dcc.Graph(id='session-comparison-graph')
                                        ], className="dashboard-card"),
                                        
                                        html.Div([
                                            html.H5("Activity Type Distribution"),
                                            dcc.Graph(id='type-comparison-graph')
                                        ], className="dashboard-card")
                                    ], className="dashboard-row"),
                                    
                                    # Trend Visualization
                                    html.Div([
                                        html.Div([
                                            html.H5("Trend Visualization"),
                                            dcc.Graph(id='trend-visualization-graph')
                                        ], className="dashboard-card-full")
                                    ], className="dashboard-row")
                                ], id='comparison-results', className="comparison-section", style={'display': 'none'})
                            ], className="analytics-section"),
                            
                            # Detailed User Reports
                            html.Div([
                                html.H3("User Activity Reports"),
                                html.Div([
                                    html.Div([
                                        html.Label("Select User"),
                                        dcc.Dropdown(
                                            id='user-report-selector',
                                            options=[],  # Will be populated dynamically
                                            className="user-dropdown"
                                        ),
                                        html.Div([
                                            html.Button(
                                                "Generate Report",
                                                id='generate-user-report',
                                                className="button"
                                            ),
                                            html.Button(
                                                "Export Report",
                                                id='export-user-report',
                                                className="button"
                                            )
                                        ], className="report-actions")
                                    ], className="report-controls"),
                                    
                                    html.Div([
                                        html.Div([
                                            html.H4("User Activity Timeline"),
                                            dcc.Graph(id='user-timeline-graph')
                                        ], className="dashboard-card"),
                                        
                                        html.Div([
                                            html.H4("Activity Breakdown"),
                                            dcc.Graph(id='user-activity-breakdown')
                                        ], className="dashboard-card")
                                    ], className="dashboard-row"),
                                    
                                    html.Div([
                                        html.Div([
                                            html.H4("Session Analysis"),
                                            dcc.Graph(id='user-session-analysis')
                                        ], className="dashboard-card"),
                                        
                                        html.Div([
                                            html.H4("Performance Metrics"),
                                            dash_table.DataTable(
                                                id='user-performance-table',
                                                columns=[
                                                    {'name': 'Metric', 'id': 'metric'},
                                                    {'name': 'Value', 'id': 'value'},
                                                    {'name': 'Trend', 'id': 'trend'}
                                                ],
                                                style_table={'overflowX': 'auto'},
                                                style_cell={
                                                    'textAlign': 'left',
                                                    'padding': '10px',
                                                    'whiteSpace': 'normal',
                                                    'height': 'auto'
                                                },
                                                style_header={
                                                    'backgroundColor': '#f8f9fa',
                                                    'fontWeight': 'bold'
                                                }
                                            )
                                        ], className="dashboard-card")
                                    ], className="dashboard-row")
                                ], className="user-reports-content")
                            ], className="user-reports-section")
                        ], className="dashboard-content")
                    ], className="dashboard-overview"),
                    
                    # Admin-only section
                    html.Div([
                        html.H2("User Management"),
                        html.Div([
                            html.Button(
                                "Create User",
                                id='create-user-btn',
                                className="button"
                            ),
                            html.Button(
                                "Manage Users",
                                id='manage-users-btn',
                                className="button"
                            ),
                            html.Button(
                                "Active Sessions",
                                id='active-sessions-btn',
                                className="button"
                            ),
                            html.Button(
                                "User Activity Report",
                                id='user-activity-report-btn',
                                className="button"
                            )
                        ], className="admin-controls")
                    ], id='admin-section', className="admin-section", style={'display': 'none'}),
                    
                    # Active Sessions Modal
                    dbc.Modal([
                        dbc.ModalHeader("Active Sessions"),
                        dbc.ModalBody([
                            html.Div([
                                dash_table.DataTable(
                                    id='sessions-table',
                                    columns=[
                                        {'name': 'Username', 'id': 'username'},
                                        {'name': 'Role', 'id': 'role'},
                                        {'name': 'Last Activity', 'id': 'last_activity'},
                                        {'name': 'IP Address', 'id': 'ip_address'},
                                        {'name': 'Actions', 'id': 'actions'}
                                    ],
                                    style_table={'overflowX': 'auto'},
                                    style_cell={
                                        'textAlign': 'left',
                                        'padding': '10px',
                                        'whiteSpace': 'normal',
                                        'height': 'auto'
                                    },
                                    style_header={
                                        'backgroundColor': '#f8f9fa',
                                        'fontWeight': 'bold'
                                    },
                                    page_size=10
                                )
                            ])
                        ]),
                        dbc.ModalFooter([
                            html.Button(
                                "Close",
                                id='close-sessions',
                                className="button",
                                style={'backgroundColor': '#6c757d'}
                            ),
                            html.Button(
                                "Refresh",
                                id='refresh-sessions',
                                className="button"
                            )
                        ])
                    ], id='sessions-modal', is_open=False),
                    
                    # User Activity Report Modal
                    dbc.Modal([
                        dbc.ModalHeader("User Activity Report"),
                        dbc.ModalBody([
                            html.Div([
                                html.Div([
                                    html.Label("Date Range"),
                                    dcc.DatePickerRange(
                                        id='report-date-range',
                                        start_date=datetime.now() - timedelta(days=30),
                                        end_date=datetime.now(),
                                        className="date-picker"
                                    )
                                ], className="filter-item"),
                                
                                html.Div([
                                    html.Label("User"),
                                    dcc.Dropdown(
                                        id='report-user-filter',
                                        options=[],  # Will be populated dynamically
                                        multi=True,
                                        className="user-dropdown"
                                    )
                                ], className="filter-item"),
                                
                                html.Div([
                                    html.Label("Activity Type"),
                                    dcc.Dropdown(
                                        id='report-activity-type',
                                        options=[
                                            {'label': activity_type.name, 'value': activity_type.value}
                                            for activity_type in ActivityType
                                        ],
                                        multi=True,
                                        className="activity-dropdown"
                                    )
                                ], className="filter-item"),
                                
                                html.Button(
                                    "Generate Report",
                                    id='generate-report-btn',
                                    className="button"
                                ),
                                
                                html.Div([
                                    dcc.Graph(id='activity-timeline-graph'),
                                    dcc.Graph(id='activity-type-pie'),
                                    dcc.Graph(id='user-activity-bar')
                                ], className="stats-grid"),
                                
                                html.Div([
                                    dash_table.DataTable(
                                        id='activity-report-table',
                                        columns=[
                                            {'name': 'Timestamp', 'id': 'timestamp'},
                                            {'name': 'User', 'id': 'user_id'},
                                            {'name': 'Activity Type', 'id': 'activity_type'},
                                            {'name': 'Details', 'id': 'details'},
                                            {'name': 'IP Address', 'id': 'ip_address'}
                                        ],
                                        style_table={'overflowX': 'auto'},
                                        style_cell={
                                            'textAlign': 'left',
                                            'padding': '10px',
                                            'whiteSpace': 'normal',
                                            'height': 'auto'
                                        },
                                        style_header={
                                            'backgroundColor': '#f8f9fa',
                                            'fontWeight': 'bold'
                                        },
                                        page_size=10,
                                        sort_action='native',
                                        filter_action='native'
                                    )
                                ])
                            ])
                        ]),
                        dbc.ModalFooter([
                            html.Button(
                                "Close",
                                id='close-activity-report',
                                className="button",
                                style={'backgroundColor': '#6c757d'}
                            ),
                            html.Button(
                                "Export Report",
                                id='export-activity-report',
                                className="button"
                            )
                        ])
                    ], id='activity-report-modal', is_open=False),
                    
                    # Create User Modal
                    dbc.Modal([
                        dbc.ModalHeader("Create New User"),
                        dbc.ModalBody([
                            html.Div([
                                html.Label("Username"),
                                dcc.Input(
                                    id='new-username',
                                    type='text',
                                    placeholder='Enter username',
                                    className="login-input"
                                ),
                                html.Label("Password"),
                                dcc.Input(
                                    id='new-password',
                                    type='password',
                                    placeholder='Enter password',
                                    className="login-input"
                                ),
                                html.Label("Role"),
                                dcc.Dropdown(
                                    id='new-role',
                                    options=[
                                        {'label': 'Admin', 'value': 'admin'},
                                        {'label': 'Viewer', 'value': 'viewer'}
                                    ],
                                    value='viewer',
                                    className="export-dropdown"
                                )
                            ])
                        ]),
                        dbc.ModalFooter([
                            html.Button(
                                "Cancel",
                                id='cancel-create-user',
                                className="button",
                                style={'backgroundColor': '#6c757d'}
                            ),
                            html.Button(
                                "Create",
                                id='confirm-create-user',
                                className="button"
                            )
                        ])
                    ], id='create-user-modal', is_open=False),
                    
                    # Manage Users Modal
                    dbc.Modal([
                        dbc.ModalHeader("Manage Users"),
                        dbc.ModalBody([
                            html.Div([
                                dash_table.DataTable(
                                    id='users-table',
                                    columns=[
                                        {'name': 'Username', 'id': 'username'},
                                        {'name': 'Role', 'id': 'role'},
                                        {'name': 'Actions', 'id': 'actions'}
                                    ],
                                    style_table={'overflowX': 'auto'},
                                    style_cell={
                                        'textAlign': 'left',
                                        'padding': '10px',
                                        'whiteSpace': 'normal',
                                        'height': 'auto'
                                    },
                                    style_header={
                                        'backgroundColor': '#f8f9fa',
                                        'fontWeight': 'bold'
                                    },
                                    page_size=10
                                )
                            ])
                        ]),
                        dbc.ModalFooter([
                            html.Button(
                                "Close",
                                id='close-manage-users',
                                className="button",
                                style={'backgroundColor': '#6c757d'}
                            )
                        ])
                    ], id='manage-users-modal', is_open=False),
                    
                    # Edit User Modal
                    dbc.Modal([
                        dbc.ModalHeader("Edit User"),
                        dbc.ModalBody([
                            html.Div([
                                html.Label("Username"),
                                dcc.Input(
                                    id='edit-username',
                                    type='text',
                                    className="login-input",
                                    disabled=True
                                ),
                                html.Label("New Password"),
                                dcc.Input(
                                    id='edit-password',
                                    type='password',
                                    placeholder='Leave blank to keep current password',
                                    className="login-input"
                                ),
                                html.Label("Role"),
                                dcc.Dropdown(
                                    id='edit-role',
                                    options=[
                                        {'label': 'Admin', 'value': 'admin'},
                                        {'label': 'Viewer', 'value': 'viewer'}
                                    ],
                                    className="export-dropdown"
                                ),
                                html.Div([
                                    html.H4("User Activity", style={'marginTop': '20px'}),
                                    dash_table.DataTable(
                                        id='user-activity-table',
                                        columns=[
                                            {'name': 'Timestamp', 'id': 'timestamp'},
                                            {'name': 'Activity Type', 'id': 'activity_type'},
                                            {'name': 'Details', 'id': 'details'},
                                            {'name': 'IP Address', 'id': 'ip_address'}
                                        ],
                                        style_table={'overflowX': 'auto'},
                                        style_cell={
                                            'textAlign': 'left',
                                            'padding': '10px',
                                            'whiteSpace': 'normal',
                                            'height': 'auto'
                                        },
                                        style_header={
                                            'backgroundColor': '#f8f9fa',
                                            'fontWeight': 'bold'
                                        },
                                        page_size=5
                                    )
                                ])
                            ])
                        ]),
                        dbc.ModalFooter([
                            html.Button(
                                "Cancel",
                                id='cancel-edit-user',
                                className="button",
                                style={'backgroundColor': '#6c757d'}
                            ),
                            html.Button(
                                "Save",
                                id='confirm-edit-user',
                                className="button"
                            ),
                            html.Button(
                                "Delete User",
                                id='delete-user',
                                className="button",
                                style={'backgroundColor': '#dc3545'}
                            )
                        ])
                    ], id='edit-user-modal', is_open=False),
                    
                    # Password Reset Modal
                    dbc.Modal([
                        dbc.ModalHeader("Reset Password"),
                        dbc.ModalBody([
                            html.Div([
                                html.Label("Username"),
                                dcc.Input(
                                    id='reset-username',
                                    type='text',
                                    className="login-input",
                                    disabled=True
                                ),
                                html.Label("New Password"),
                                dcc.Input(
                                    id='reset-password',
                                    type='password',
                                    placeholder='Enter new password',
                                    className="login-input"
                                ),
                                html.Label("Confirm Password"),
                                dcc.Input(
                                    id='reset-confirm-password',
                                    type='password',
                                    placeholder='Confirm new password',
                                    className="login-input"
                                )
                            ])
                        ]),
                        dbc.ModalFooter([
                            html.Button(
                                "Cancel",
                                id='cancel-reset-password',
                                className="button",
                                style={'backgroundColor': '#6c757d'}
                            ),
                            html.Button(
                                "Reset Password",
                                id='confirm-reset-password',
                                className="button"
                            )
                        ])
                    ], id='reset-password-modal', is_open=False),
                    
                    # Filters
                    html.Div([
                        html.Div([
                            html.Label("Time Range"),
                            dcc.DatePickerRange(
                                id='date-range',
                                start_date=datetime.now() - timedelta(days=7),
                                end_date=datetime.now(),
                                className="date-picker"
                            )
                        ], className="filter-item"),
                        
                        html.Div([
                            html.Label("Activity Type"),
                            dcc.Dropdown(
                                id='activity-type',
                                options=[
                                    {'label': activity_type.name, 'value': activity_type.value}
                                    for activity_type in ActivityType
                                ],
                                multi=True,
                                className="activity-dropdown"
                            )
                        ], className="filter-item"),
                        
                        html.Div([
                            html.Label("User"),
                            dcc.Dropdown(
                                id='user-filter',
                                options=[],  # Will be populated dynamically
                                multi=True,
                                className="user-dropdown"
                            )
                        ], className="filter-item"),
                        
                        html.Div([
                            html.Label("IP Address"),
                            dcc.Input(
                                id='ip-filter',
                                type='text',
                                placeholder='Filter by IP address',
                                className="ip-input"
                            )
                        ], className="filter-item"),
                        
                        html.Div([
                            html.Label("Search"),
                            dcc.Input(
                                id='search-filter',
                                type='text',
                                placeholder='Search in details',
                                className="search-input"
                            )
                        ], className="filter-item")
                    ], className="filters-container"),
                    
                    # Activity Logs Table
                    html.Div([
                        html.H2("Activity Logs"),
                        dash_table.DataTable(
                            id='activity-table',
                            columns=[
                                {'name': 'Timestamp', 'id': 'timestamp'},
                                {'name': 'User', 'id': 'user_id'},
                                {'name': 'Activity Type', 'id': 'activity_type'},
                                {'name': 'Details', 'id': 'details'},
                                {'name': 'IP Address', 'id': 'ip_address'},
                                {'name': 'User Agent', 'id': 'user_agent'}
                            ],
                            style_table={'overflowX': 'auto'},
                            style_cell={
                                'textAlign': 'left',
                                'padding': '10px',
                                'whiteSpace': 'normal',
                                'height': 'auto'
                            },
                            style_header={
                                'backgroundColor': '#f8f9fa',
                                'fontWeight': 'bold'
                            },
                            page_size=10,
                            sort_action='native',
                            filter_action='native'
                        )
                    ], className="table-container"),
                    
                    # Audit Trail Table (admin only)
                    html.Div([
                        html.H2("Audit Trail"),
                        dash_table.DataTable(
                            id='audit-table',
                            columns=[
                                {'name': 'Timestamp', 'id': 'timestamp'},
                                {'name': 'User', 'id': 'user_id'},
                                {'name': 'Resource Type', 'id': 'resource_type'},
                                {'name': 'Resource ID', 'id': 'resource_id'},
                                {'name': 'Action', 'id': 'action'},
                                {'name': 'Changes', 'id': 'changes'}
                            ],
                            style_table={'overflowX': 'auto'},
                            style_cell={
                                'textAlign': 'left',
                                'padding': '10px',
                                'whiteSpace': 'normal',
                                'height': 'auto'
                            },
                            style_header={
                                'backgroundColor': '#f8f9fa',
                                'fontWeight': 'bold'
                            },
                            page_size=10,
                            sort_action='native',
                            filter_action='native'
                        )
                    ], id='audit-section', className="table-container", style={'display': 'none'}),
                    
                    # Activity Statistics
                    html.Div([
                        html.H2("Activity Statistics"),
                        html.Div([
                            html.Div([
                                dcc.Graph(id='activity-stats-bar')
                            ], className="stats-graph"),
                            html.Div([
                                dcc.Graph(id='activity-stats-pie')
                            ], className="stats-graph"),
                            html.Div([
                                dcc.Graph(id='activity-timeline')
                            ], className="stats-graph-full")
                        ], className="stats-grid")
                    ], className="stats-container"),
                    
                    # Export Options
                    html.Div([
                        html.H2("Export Data"),
                        html.Div([
                            html.Div([
                                html.Label("Export Format"),
                                dcc.Dropdown(
                                    id='export-format',
                                    options=[
                                        {'label': 'CSV', 'value': 'csv'},
                                        {'label': 'JSON', 'value': 'json'},
                                        {'label': 'YAML', 'value': 'yaml'},
                                        {'label': 'Excel', 'value': 'excel'}
                                    ],
                                    value='csv',
                                    className="export-dropdown"
                                )
                            ], className="filter-item"),
                            
                            html.Button(
                                "Export Activity Logs",
                                id='export-logs-btn',
                                className="button"
                            ),
                            
                            html.Button(
                                "Export Audit Trail",
                                id='export-audit-btn',
                                className="button"
                            ),
                            
                            html.Button(
                                "Generate Summary Report",
                                id='export-summary-btn',
                                className="button"
                            )
                        ], className="export-options")
                    ], className="export-container"),
                    
                    # Download Components
                    dcc.Download(id='download-logs'),
                    dcc.Download(id='download-audit'),
                    dcc.Download(id='download-summary'),
                    
                    # Status Messages
                    html.Div(id='status-message', className="success-message", style={'display': 'none'})
                ], id='dashboard-content')
            ], id='dashboard-container', style={'display': 'none'}),
            
            # Hidden div for session ID
            dcc.Store(id='session-id', storage_type='session'),
            
            # Hidden div for user role
            dcc.Store(id='user-role', storage_type='session')
        ])
        
        # Setup callbacks
        self.setup_callbacks()
    
    def setup_callbacks(self):
        @self.app.callback(
            [Output('login-container', 'style'),
             Output('dashboard-container', 'style'),
             Output('login-error', 'children'),
             Output('login-error', 'style'),
             Output('session-id', 'data'),
             Output('user-role', 'data'),
             Output('user-info', 'children'),
             Output('admin-section', 'style'),
             Output('audit-section', 'style')],
            [Input('login-button', 'n_clicks')],
            [State('username-input', 'value'),
             State('password-input', 'value')]
        )
        def handle_login(n_clicks, username, password):
            if n_clicks is None:
                return {'display': 'block'}, {'display': 'none'}, "", {'display': 'none'}, None, None, "", {'display': 'none'}, {'display': 'none'}
            
            if not username or not password:
                return {'display': 'block'}, {'display': 'none'}, "Please enter both username and password", {'display': 'block'}, None, None, "", {'display': 'none'}, {'display': 'none'}
            
            token = self.auth_manager.authenticate(username, password)
            if token:
                user_data = self.auth_manager.verify_token(token)
                session_id = self.create_session(user_data)
                
                # Show/hide sections based on role
                show_admin = user_data['role'] == 'admin'
                
                return (
                    {'display': 'none'},
                    {'display': 'block'},
                    "",
                    {'display': 'none'},
                    session_id,
                    user_data['role'],
                    f"Logged in as {username} ({user_data['role']})",
                    {'display': 'block' if show_admin else 'none'},
                    {'display': 'block' if show_admin else 'none'}
                )
            else:
                return {'display': 'block'}, {'display': 'none'}, "Invalid username or password", {'display': 'block'}, None, None, "", {'display': 'none'}, {'display': 'none'}
        
        @self.app.callback(
            [Output('login-container', 'style', allow_duplicate=True),
             Output('dashboard-container', 'style', allow_duplicate=True),
             Output('session-id', 'data', allow_duplicate=True),
             Output('user-role', 'data', allow_duplicate=True)],
            [Input('logout-button', 'n_clicks'),
             Input('timeout-logout-btn', 'n_clicks')]
        )
        def handle_logout(logout_clicks, timeout_logout_clicks):
            if logout_clicks is None and timeout_logout_clicks is None:
                raise dash.exceptions.PreventUpdate
            
            return {'display': 'block'}, {'display': 'none'}, None, None
        
        @self.app.callback(
            [Output('session-warning', 'style')],
            [Input('session-id', 'data')],
            [State('session-id', 'data')]
        )
        def check_session_timeout(session_id):
            if not session_id:
                return {'display': 'none'}
            
            user_data = self.get_session_user(session_id)
            if not user_data:
                return {'display': 'block'}
            
            return {'display': 'none'}
        
        @self.app.callback(
            [Output('session-id', 'data', allow_duplicate=True)],
            [Input('continue-session-btn', 'n_clicks')],
            [State('session-id', 'data')]
        )
        def continue_session(n_clicks, session_id):
            if n_clicks is None:
                raise dash.exceptions.PreventUpdate
            
            if session_id:
                self.update_session_activity(session_id)
            
            return [session_id]
        
        @self.app.callback(
            [Output('activity-table', 'data'),
             Output('audit-table', 'data'),
             Output('activity-stats-bar', 'figure'),
             Output('activity-stats-pie', 'figure'),
             Output('activity-timeline', 'figure'),
             Output('user-filter', 'options')],
            [Input('date-range', 'start_date'),
             Input('date-range', 'end_date'),
             Input('activity-type', 'value'),
             Input('user-filter', 'value'),
             Input('ip-filter', 'value'),
             Input('search-filter', 'value')]
        )
        def update_tables(start_date, end_date, activity_types, user_ids, ip_filter, search_filter):
            # Convert dates to datetime objects
            start_date = datetime.fromisoformat(start_date) if start_date else None
            end_date = datetime.fromisoformat(end_date) if end_date else None
            
            # Get activity logs
            logs = self.activity_logger.get_activity_logs(
                user_id=user_ids,
                activity_type=activity_types,
                start_time=start_date,
                end_time=end_date,
                ip_address=ip_filter,
                search_term=search_filter
            )
            
            # Get audit trail
            audit = self.activity_logger.get_audit_trail(
                user_id=user_ids,
                start_time=start_date,
                end_time=end_date
            )
            
            # Create activity statistics
            df = pd.DataFrame(logs)
            if not df.empty:
                # Bar chart
                activity_counts = df['activity_type'].value_counts()
                bar_fig = px.bar(
                    x=activity_counts.index,
                    y=activity_counts.values,
                    title="Activity Distribution",
                    labels={'x': 'Activity Type', 'y': 'Count'}
                )
                
                # Pie chart
                pie_fig = px.pie(
                    values=activity_counts.values,
                    names=activity_counts.index,
                    title="Activity Type Distribution"
                )
                
                # Timeline
                df['timestamp'] = pd.to_datetime(df['timestamp'])
                timeline_data = df.groupby(df['timestamp'].dt.date).size().reset_index()
                timeline_data.columns = ['date', 'count']
                timeline_fig = px.line(
                    timeline_data,
                    x='date',
                    y='count',
                    title="Activity Timeline",
                    labels={'date': 'Date', 'count': 'Number of Activities'}
                )
            else:
                bar_fig = px.bar(title="No Activity Data Available")
                pie_fig = px.pie(title="No Activity Data Available")
                timeline_fig = px.line(title="No Activity Data Available")
            
            # Get unique users for filter
            users = self.activity_logger.get_unique_users()
            user_options = [{'label': f"User {user}", 'value': user} for user in users]
            
            return logs, audit, bar_fig, pie_fig, timeline_fig, user_options
        
        @self.app.callback(
            [Output('download-logs', 'data'),
             Output('status-message', 'children'),
             Output('status-message', 'style')],
            [Input('export-logs-btn', 'n_clicks')],
            [State('export-format', 'value'),
             State('date-range', 'start_date'),
             State('date-range', 'end_date'),
             State('activity-type', 'value'),
             State('user-filter', 'value'),
             State('ip-filter', 'value'),
             State('search-filter', 'value')]
        )
        def export_logs(n_clicks, format, start_date, end_date, activity_types, user_ids, ip_filter, search_filter):
            if n_clicks is None:
                return None, "", {'display': 'none'}
            
            try:
                # Convert dates
                start_date = datetime.fromisoformat(start_date) if start_date else None
                end_date = datetime.fromisoformat(end_date) if end_date else None
                
                # Export logs
                file_path = self.log_exporter.export_activity_logs(
                    format=format,
                    user_id=user_ids,
                    activity_type=activity_types,
                    start_time=start_date,
                    end_time=end_date,
                    ip_address=ip_filter,
                    search_term=search_filter
                )
                
                return dcc.send_file(file_path), "Logs exported successfully!", {'display': 'block'}
            except Exception as e:
                return None, f"Error exporting logs: {str(e)}", {'display': 'block', 'className': 'error-message'}
        
        @self.app.callback(
            [Output('download-audit', 'data'),
             Output('status-message', 'children', allow_duplicate=True),
             Output('status-message', 'style', allow_duplicate=True)],
            [Input('export-audit-btn', 'n_clicks')],
            [State('export-format', 'value'),
             State('date-range', 'start_date'),
             State('date-range', 'end_date'),
             State('user-filter', 'value')]
        )
        def export_audit(n_clicks, format, start_date, end_date, user_ids):
            if n_clicks is None:
                return None, "", {'display': 'none'}
            
            try:
                # Convert dates
                start_date = datetime.fromisoformat(start_date) if start_date else None
                end_date = datetime.fromisoformat(end_date) if end_date else None
                
                # Export audit trail
                file_path = self.log_exporter.export_audit_trail(
                    format=format,
                    user_id=user_ids,
                    start_time=start_date,
                    end_time=end_date
                )
                
                return dcc.send_file(file_path), "Audit trail exported successfully!", {'display': 'block'}
            except Exception as e:
                return None, f"Error exporting audit trail: {str(e)}", {'display': 'block', 'className': 'error-message'}
        
        @self.app.callback(
            [Output('download-summary', 'data'),
             Output('status-message', 'children', allow_duplicate=True),
             Output('status-message', 'style', allow_duplicate=True)],
            [Input('export-summary-btn', 'n_clicks')],
            [State('date-range', 'start_date'),
             State('date-range', 'end_date')]
        )
        def export_summary(n_clicks, start_date, end_date):
            if n_clicks is None:
                return None, "", {'display': 'none'}
            
            try:
                # Convert dates
                start_date = datetime.fromisoformat(start_date) if start_date else None
                end_date = datetime.fromisoformat(end_date) if end_date else None
                
                # Generate summary report
                file_path = self.log_exporter.generate_summary_report(
                    start_time=start_date,
                    end_time=end_date
                )
                
                return dcc.send_file(file_path), "Summary report generated successfully!", {'display': 'block'}
            except Exception as e:
                return None, f"Error generating summary report: {str(e)}", {'display': 'block', 'className': 'error-message'}
        
        # User Management Callbacks
        @self.app.callback(
            [Output('create-user-modal', 'is_open'),
             Output('new-username', 'value'),
             Output('new-password', 'value'),
             Output('new-role', 'value'),
             Output('status-message', 'children', allow_duplicate=True),
             Output('status-message', 'style', allow_duplicate=True)],
            [Input('create-user-btn', 'n_clicks'),
             Input('cancel-create-user', 'n_clicks'),
             Input('confirm-create-user', 'n_clicks')],
            [State('create-user-modal', 'is_open'),
             State('new-username', 'value'),
             State('new-password', 'value'),
             State('new-role', 'value')]
        )
        def handle_create_user(create_clicks, cancel_clicks, confirm_clicks, is_open, username, password, role):
            ctx = dash.callback_context
            if not ctx.triggered:
                return is_open, "", "", "viewer", "", {'display': 'none'}
            
            button_id = ctx.triggered[0]['prop_id'].split('.')[0]
            
            if button_id == 'create-user-btn':
                return True, "", "", "viewer", "", {'display': 'none'}
            elif button_id == 'cancel-create-user':
                return False, "", "", "viewer", "", {'display': 'none'}
            elif button_id == 'confirm-create-user':
                if not username or not password:
                    return True, username, password, role, "Please fill in all fields", {'display': 'block', 'className': 'error-message'}
                
                try:
                    self.auth_manager.create_user(username, password, role)
                    return False, "", "", "viewer", "User created successfully!", {'display': 'block'}
                except Exception as e:
                    return True, username, password, role, f"Error creating user: {str(e)}", {'display': 'block', 'className': 'error-message'}
            
            return is_open, username, password, role, "", {'display': 'none'}
        
        @self.app.callback(
            [Output('manage-users-modal', 'is_open'),
             Output('users-table', 'data')],
            [Input('manage-users-btn', 'n_clicks'),
             Input('close-manage-users', 'n_clicks')],
            [State('manage-users-modal', 'is_open')]
        )
        def handle_manage_users(open_clicks, close_clicks, is_open):
            ctx = dash.callback_context
            if not ctx.triggered:
                return is_open, []
            
            button_id = ctx.triggered[0]['prop_id'].split('.')[0]
            
            if button_id == 'manage-users-btn':
                users = self.auth_manager.get_all_users()
                users_data = [
                    {
                        'username': user['username'],
                        'role': user['role'],
                        'actions': html.Div([
                            html.Button(
                                "Edit",
                                id={'type': 'edit-user', 'index': user['username']},
                                className="button"
                            ),
                            html.Button(
                                "Reset Password",
                                id={'type': 'reset-password', 'index': user['username']},
                                className="button",
                                style={'marginLeft': '10px', 'backgroundColor': '#ffc107'}
                            )
                        ])
                    }
                    for user in users
                ]
                return True, users_data
            elif button_id == 'close-manage-users':
                return False, []
            
            return is_open, []
        
        @self.app.callback(
            [Output('edit-user-modal', 'is_open'),
             Output('edit-username', 'value'),
             Output('edit-password', 'value'),
             Output('edit-role', 'value'),
             Output('user-activity-table', 'data'),
             Output('status-message', 'children', allow_duplicate=True),
             Output('status-message', 'style', allow_duplicate=True)],
            [Input({'type': 'edit-user', 'index': dash.ALL}, 'n_clicks'),
             Input('cancel-edit-user', 'n_clicks'),
             Input('confirm-edit-user', 'n_clicks'),
             Input('delete-user', 'n_clicks')],
            [State('edit-user-modal', 'is_open'),
             State('edit-username', 'value'),
             State('edit-password', 'value'),
             State('edit-role', 'value')]
        )
        def handle_edit_user(edit_clicks, cancel_clicks, save_clicks, delete_clicks, is_open, username, password, role):
            ctx = dash.callback_context
            if not ctx.triggered:
                return is_open, username, password, role, [], "", {'display': 'none'}
            
            button_id = ctx.triggered[0]['prop_id'].split('.')[0]
            
            if button_id == 'cancel-edit-user':
                return False, "", "", "", [], "", {'display': 'none'}
            elif button_id == 'confirm-edit-user':
                try:
                    if password:
                        self.auth_manager.update_user(username, password=password)
                    if role:
                        self.auth_manager.update_user(username, role=role)
                    return False, "", "", "", [], "User updated successfully!", {'display': 'block'}
                except Exception as e:
                    return True, username, password, role, [], f"Error updating user: {str(e)}", {'display': 'block', 'className': 'error-message'}
            elif button_id == 'delete-user':
                try:
                    self.auth_manager.delete_user(username)
                    return False, "", "", "", [], "User deleted successfully!", {'display': 'block'}
                except Exception as e:
                    return True, username, password, role, [], f"Error deleting user: {str(e)}", {'display': 'block', 'className': 'error-message'}
            else:
                # Handle edit button clicks
                button_data = json.loads(button_id)
                if button_data['type'] == 'edit-user':
                    user = self.auth_manager.get_user(button_data['index'])
                    # Get user activity
                    activity = self.activity_logger.get_user_activity(user['username'])
                    return True, user['username'], "", user['role'], activity, "", {'display': 'none'}
            
            return is_open, username, password, role, [], "", {'display': 'none'}
        
        @self.app.callback(
            [Output('reset-password-modal', 'is_open'),
             Output('reset-username', 'value'),
             Output('reset-password', 'value'),
             Output('reset-confirm-password', 'value'),
             Output('status-message', 'children', allow_duplicate=True),
             Output('status-message', 'style', allow_duplicate=True)],
            [Input({'type': 'reset-password', 'index': dash.ALL}, 'n_clicks'),
             Input('cancel-reset-password', 'n_clicks'),
             Input('confirm-reset-password', 'n_clicks')],
            [State('reset-password-modal', 'is_open'),
             State('reset-username', 'value'),
             State('reset-password', 'value'),
             State('reset-confirm-password', 'value')]
        )
        def handle_reset_password(reset_clicks, cancel_clicks, confirm_clicks, is_open, username, password, confirm_password):
            ctx = dash.callback_context
            if not ctx.triggered:
                return is_open, username, password, confirm_password, "", {'display': 'none'}
            
            button_id = ctx.triggered[0]['prop_id'].split('.')[0]
            
            if button_id == 'cancel-reset-password':
                return False, "", "", "", "", {'display': 'none'}
            elif button_id == 'confirm-reset-password':
                if not password or not confirm_password:
                    return True, username, password, confirm_password, "Please fill in all fields", {'display': 'block', 'className': 'error-message'}
                
                if password != confirm_password:
                    return True, username, password, confirm_password, "Passwords do not match", {'display': 'block', 'className': 'error-message'}
                
                try:
                    self.auth_manager.update_user(username, password=password)
                    # Log password reset activity
                    self.activity_logger.log_activity(
                        user_id=username,
                        activity_type=ActivityType.PASSWORD_RESET,
                        details="Password reset by admin",
                        ip_address=request.remote_addr
                    )
                    return False, "", "", "", "Password reset successfully!", {'display': 'block'}
                except Exception as e:
                    return True, username, password, confirm_password, f"Error resetting password: {str(e)}", {'display': 'block', 'className': 'error-message'}
            else:
                # Handle reset password button clicks
                button_data = json.loads(button_id)
                if button_data['type'] == 'reset-password':
                    return True, button_data['index'], "", "", "", {'display': 'none'}
            
            return is_open, username, password, confirm_password, "", {'display': 'none'}
        
        @self.app.callback(
            [Output('sessions-modal', 'is_open'),
             Output('sessions-table', 'data')],
            [Input('active-sessions-btn', 'n_clicks'),
             Input('close-sessions', 'n_clicks'),
             Input('refresh-sessions', 'n_clicks')],
            [State('sessions-modal', 'is_open')]
        )
        def handle_sessions(open_clicks, close_clicks, refresh_clicks, is_open):
            ctx = dash.callback_context
            if not ctx.triggered:
                return is_open, []
            
            button_id = ctx.triggered[0]['prop_id'].split('.')[0]
            
            if button_id in ['active-sessions-btn', 'refresh-sessions']:
                sessions_data = []
                current_time = time.time()
                
                for session_id, session_data in self.active_sessions.items():
                    user_data = session_data['user_data']
                    last_activity = session_data['last_activity']
                    time_diff = current_time - last_activity
                    
                    sessions_data.append({
                        'username': user_data['username'],
                        'role': user_data['role'],
                        'last_activity': datetime.fromtimestamp(last_activity).strftime('%Y-%m-%d %H:%M:%S'),
                        'ip_address': session_data.get('ip_address', 'N/A'),
                        'actions': html.Button(
                            "Terminate",
                            id={'type': 'terminate-session', 'index': session_id},
                            className="button",
                            style={'backgroundColor': '#dc3545'}
                        )
                    })
                
                return True, sessions_data
            elif button_id == 'close-sessions':
                return False, []
            
            return is_open, []
        
        @self.app.callback(
            [Output('sessions-table', 'data', allow_duplicate=True)],
            [Input({'type': 'terminate-session', 'index': dash.ALL}, 'n_clicks')],
            [State('sessions-table', 'data')]
        )
        def handle_terminate_session(terminate_clicks, sessions_data):
            ctx = dash.callback_context
            if not ctx.triggered:
                raise dash.exceptions.PreventUpdate
            
            button_id = ctx.triggered[0]['prop_id'].split('.')[0]
            button_data = json.loads(button_id)
            
            if button_data['type'] == 'terminate-session':
                session_id = button_data['index']
                if session_id in self.active_sessions:
                    del self.active_sessions[session_id]
            
            # Refresh sessions data
            current_time = time.time()
            updated_sessions = []
            
            for session_id, session_data in self.active_sessions.items():
                user_data = session_data['user_data']
                last_activity = session_data['last_activity']
                
                updated_sessions.append({
                    'username': user_data['username'],
                    'role': user_data['role'],
                    'last_activity': datetime.fromtimestamp(last_activity).strftime('%Y-%m-%d %H:%M:%S'),
                    'ip_address': session_data.get('ip_address', 'N/A'),
                    'actions': html.Button(
                        "Terminate",
                        id={'type': 'terminate-session', 'index': session_id},
                        className="button",
                        style={'backgroundColor': '#dc3545'}
                    )
                })
            
            return [updated_sessions]
        
        @self.app.callback(
            [Output('activity-report-modal', 'is_open'),
             Output('report-user-filter', 'options'),
             Output('activity-timeline-graph', 'figure'),
             Output('activity-type-pie', 'figure'),
             Output('user-activity-bar', 'figure'),
             Output('activity-report-table', 'data')],
            [Input('user-activity-report-btn', 'n_clicks'),
             Input('close-activity-report', 'n_clicks'),
             Input('generate-report-btn', 'n_clicks')],
            [State('activity-report-modal', 'is_open'),
             State('report-date-range', 'start_date'),
             State('report-date-range', 'end_date'),
             State('report-user-filter', 'value'),
             State('report-activity-type', 'value')]
        )
        def handle_activity_report(open_clicks, close_clicks, generate_clicks, is_open, start_date, end_date, users, activity_types):
            ctx = dash.callback_context
            if not ctx.triggered:
                return is_open, [], {}, {}, {}, []
            
            button_id = ctx.triggered[0]['prop_id'].split('.')[0]
            
            if button_id == 'user-activity-report-btn':
                # Get unique users for filter
                users = self.activity_logger.get_unique_users()
                user_options = [{'label': f"User {user}", 'value': user} for user in users]
                return True, user_options, {}, {}, {}, []
            elif button_id == 'close-activity-report':
                return False, [], {}, {}, {}, []
            elif button_id == 'generate-report-btn':
                # Convert dates
                start_date = datetime.fromisoformat(start_date) if start_date else None
                end_date = datetime.fromisoformat(end_date) if end_date else None
                
                # Get activity data
                activities = self.activity_logger.get_activity_logs(
                    user_id=users,
                    activity_type=activity_types,
                    start_time=start_date,
                    end_time=end_date
                )
                
                if not activities:
                    return is_open, [], {}, {}, {}, []
                
                # Create DataFrames for analysis
                df = pd.DataFrame(activities)
                df['timestamp'] = pd.to_datetime(df['timestamp'])
                
                # Timeline graph
                timeline_data = df.groupby(df['timestamp'].dt.date).size().reset_index()
                timeline_data.columns = ['date', 'count']
                timeline_fig = px.line(
                    timeline_data,
                    x='date',
                    y='count',
                    title="Activity Timeline",
                    labels={'date': 'Date', 'count': 'Number of Activities'}
                )
                
                # Activity type pie chart
                activity_counts = df['activity_type'].value_counts()
                pie_fig = px.pie(
                    values=activity_counts.values,
                    names=activity_counts.index,
                    title="Activity Type Distribution"
                )
                
                # User activity bar chart
                user_counts = df['user_id'].value_counts()
                bar_fig = px.bar(
                    x=user_counts.index,
                    y=user_counts.values,
                    title="User Activity Distribution",
                    labels={'x': 'User', 'y': 'Number of Activities'}
                )
                
                return is_open, [], timeline_fig, pie_fig, bar_fig, activities
            
            return is_open, [], {}, {}, {}, []
        
        @self.app.callback(
            [Output('download-activity-report', 'data')],
            [Input('export-activity-report', 'n_clicks')],
            [State('report-date-range', 'start_date'),
             State('report-date-range', 'end_date'),
             State('report-user-filter', 'value'),
             State('report-activity-type', 'value')]
        )
        def export_activity_report(n_clicks, start_date, end_date, users, activity_types):
            if n_clicks is None:
                raise dash.exceptions.PreventUpdate
            
            # Convert dates
            start_date = datetime.fromisoformat(start_date) if start_date else None
            end_date = datetime.fromisoformat(end_date) if end_date else None
            
            # Export report
            file_path = self.log_exporter.generate_activity_report(
                user_id=users,
                activity_type=activity_types,
                start_time=start_date,
                end_time=end_date
            )
            
            return [dcc.send_file(file_path)]
        
        @self.app.callback(
            [Output('notifications-modal', 'is_open'),
             Output('notifications-list', 'children')],
            [Input('notifications-btn', 'n_clicks'),
             Input('close-notifications', 'n_clicks'),
             Input('mark-all-read-btn', 'n_clicks'),
             Input('clear-notifications-btn', 'n_clicks')],
            [State('notifications-modal', 'is_open'),
             State('session-id', 'data')]
        )
        def handle_notifications(open_clicks, close_clicks, mark_read_clicks, clear_clicks, is_open, session_id):
            ctx = dash.callback_context
            if not ctx.triggered:
                return is_open, []
            
            button_id = ctx.triggered[0]['prop_id'].split('.')[0]
            
            if button_id == 'notifications-btn':
                user_data = self.get_session_user(session_id)
                if user_data:
                    notifications = self.activity_logger.get_user_notifications(user_data['username'])
                    notifications_list = [
                        html.Div([
                            html.Div([
                                html.Strong(notification['title']),
                                html.P(notification['message']),
                                html.Small(notification['timestamp'])
                            ], className=f"notification-item {'unread' if not notification['read'] else ''}")
                        ])
                        for notification in notifications
                    ]
                    return True, notifications_list
            elif button_id == 'close-notifications':
                return False, []
            elif button_id == 'mark-all-read-btn':
                user_data = self.get_session_user(session_id)
                if user_data:
                    self.activity_logger.mark_all_notifications_read(user_data['username'])
                    notifications = self.activity_logger.get_user_notifications(user_data['username'])
                    notifications_list = [
                        html.Div([
                            html.Div([
                                html.Strong(notification['title']),
                                html.P(notification['message']),
                                html.Small(notification['timestamp'])
                            ], className="notification-item")
                        ])
                        for notification in notifications
                    ]
                    return True, notifications_list
            elif button_id == 'clear-notifications-btn':
                user_data = self.get_session_user(session_id)
                if user_data:
                    self.activity_logger.clear_all_notifications(user_data['username'])
                    return True, []
            
            return is_open, []
        
        @self.app.callback(
            [Output('settings-modal', 'is_open'),
             Output('theme-selector', 'value'),
             Output('table-rows-selector', 'value'),
             Output('date-format-selector', 'value'),
             Output('email-notifications', 'value'),
             Output('inapp-notifications', 'value'),
             Output('email-address', 'value'),
             Output('status-message', 'children', allow_duplicate=True),
             Output('status-message', 'style', allow_duplicate=True)],
            [Input('settings-btn', 'n_clicks'),
             Input('cancel-settings', 'n_clicks'),
             Input('save-settings', 'n_clicks')],
            [State('settings-modal', 'is_open'),
             State('theme-selector', 'value'),
             State('table-rows-selector', 'value'),
             State('date-format-selector', 'value'),
             State('email-notifications', 'value'),
             State('inapp-notifications', 'value'),
             State('email-address', 'value'),
             State('session-id', 'data')]
        )
        def handle_settings(open_clicks, cancel_clicks, save_clicks, is_open, theme, table_rows, date_format, email_notifs, inapp_notifs, email, session_id):
            ctx = dash.callback_context
            if not ctx.triggered:
                return is_open, theme, table_rows, date_format, email_notifs, inapp_notifs, email, "", {'display': 'none'}
            
            button_id = ctx.triggered[0]['prop_id'].split('.')[0]
            
            if button_id == 'settings-btn':
                user_data = self.get_session_user(session_id)
                if user_data:
                    settings = self.activity_logger.get_user_settings(user_data['username'])
                    return True, settings.get('theme', 'light'), settings.get('table_rows', 10), settings.get('date_format', '%Y-%m-%d'), settings.get('email_notifications', ['session_timeout']), settings.get('inapp_notifications', ['session_timeout', 'password_reset', 'activity_alerts']), settings.get('email', ''), "", {'display': 'none'}
            elif button_id == 'cancel-settings':
                return False, theme, table_rows, date_format, email_notifs, inapp_notifs, email, "", {'display': 'none'}
            elif button_id == 'save-settings':
                user_data = self.get_session_user(session_id)
                if user_data:
                    try:
                        settings = {
                            'theme': theme,
                            'table_rows': table_rows,
                            'date_format': date_format,
                            'email_notifications': email_notifs,
                            'inapp_notifications': inapp_notifs,
                            'email': email
                        }
                        self.activity_logger.update_user_settings(user_data['username'], settings)
                        return False, theme, table_rows, date_format, email_notifs, inapp_notifs, email, "Settings saved successfully!", {'display': 'block'}
                    except Exception as e:
                        return True, theme, table_rows, date_format, email_notifs, inapp_notifs, email, f"Error saving settings: {str(e)}", {'display': 'block', 'className': 'error-message'}
            
            return is_open, theme, table_rows, date_format, email_notifs, inapp_notifs, email, "", {'display': 'none'}
        
        @self.app.callback(
            [Output('total-users', 'children'),
             Output('active-sessions-count', 'children'),
             Output('total-activities', 'children'),
             Output('alerts-count', 'children'),
             Output('recent-activities-table', 'data'),
             Output('system-health-graph', 'figure'),
             Output('user-activity-trends', 'figure'),
             Output('activity-distribution', 'figure')],
            [Input('dashboard-container', 'style')],
            [State('session-id', 'data')]
        )
        def update_dashboard(style, session_id):
            if style.get('display') != 'block':
                raise dash.exceptions.PreventUpdate
            
            # Get dashboard data
            total_users = len(self.auth_manager.get_all_users())
            active_sessions = len(self.active_sessions)
            total_activities = self.activity_logger.get_total_activities()
            alerts_count = self.activity_logger.get_active_alerts_count()
            
            # Get recent activities
            recent_activities = self.activity_logger.get_recent_activities(limit=5)
            
            # System health data
            system_health = self.activity_logger.get_system_health()
            health_fig = go.Figure()
            health_fig.add_trace(go.Indicator(
                mode="gauge+number",
                value=system_health['health_score'],
                title={'text': "System Health"},
                gauge={
                    'axis': {'range': [0, 100]},
                    'bar': {'color': "darkblue"},
                    'steps': [
                        {'range': [0, 50], 'color': "red"},
                        {'range': [50, 80], 'color': "yellow"},
                        {'range': [80, 100], 'color': "green"}
                    ]
                }
            ))
            health_fig.update_layout(height=300)
            
            # User activity trends
            activity_trends = self.activity_logger.get_activity_trends()
            trends_fig = px.line(
                activity_trends,
                x='timestamp',
                y='count',
                title="User Activity Trends",
                labels={'timestamp': 'Time', 'count': 'Activities'}
            )
            trends_fig.update_layout(height=300)
            
            # Activity distribution
            activity_dist = self.activity_logger.get_activity_distribution()
            dist_fig = px.pie(
                activity_dist,
                values='count',
                names='activity_type',
                title="Activity Distribution"
            )
            dist_fig.update_layout(height=300)
            
            return (
                total_users,
                active_sessions,
                total_activities,
                alerts_count,
                recent_activities,
                health_fig,
                trends_fig,
                dist_fig
            )
        
        @self.app.callback(
            [Output('peak-hours-graph', 'figure'),
             Output('engagement-score-graph', 'figure'),
             Output('session-duration-graph', 'figure'),
             Output('activity-patterns-graph', 'figure')],
            [Input('analytics-date-range', 'start_date'),
             Input('analytics-date-range', 'end_date')]
        )
        def update_advanced_analytics(start_date, end_date):
            # Convert dates
            start_date = datetime.fromisoformat(start_date) if start_date else None
            end_date = datetime.fromisoformat(end_date) if end_date else None
            
            # Get analytics data with date range
            peak_hours = self.activity_logger.get_peak_activity_hours(start_time=start_date, end_time=end_date)
            engagement_scores = self.activity_logger.get_user_engagement_scores(start_time=start_date, end_time=end_date)
            session_durations = self.activity_logger.get_session_duration_analysis(start_time=start_date, end_time=end_date)
            activity_patterns = self.activity_logger.get_activity_patterns(start_time=start_date, end_time=end_date)
            
            # Peak Hours Graph
            peak_hours_fig = px.bar(
                peak_hours,
                x='hour',
                y='activity_count',
                title="Peak Activity Hours",
                labels={'hour': 'Hour of Day', 'activity_count': 'Number of Activities'}
            )
            peak_hours_fig.update_layout(height=300)
            
            # Engagement Score Graph
            engagement_fig = px.scatter(
                engagement_scores,
                x='timestamp',
                y='score',
                color='user_id',
                title="User Engagement Scores",
                labels={'timestamp': 'Time', 'score': 'Engagement Score'}
            )
            engagement_fig.update_layout(height=300)
            
            # Session Duration Graph
            session_fig = px.histogram(
                session_durations,
                x='duration',
                title="Session Duration Distribution",
                labels={'duration': 'Duration (minutes)', 'count': 'Number of Sessions'}
            )
            session_fig.update_layout(height=300)
            
            # Activity Patterns Graph
            patterns_fig = px.heatmap(
                activity_patterns,
                x='hour',
                y='day',
                z='activity_count',
                title="Activity Patterns by Day and Hour",
                labels={'hour': 'Hour', 'day': 'Day', 'activity_count': 'Activity Count'}
            )
            patterns_fig.update_layout(height=300)
            
            return peak_hours_fig, engagement_fig, session_fig, patterns_fig
        
        @self.app.callback(
            [Output('user-report-selector', 'options'),
             Output('user-timeline-graph', 'figure'),
             Output('user-activity-breakdown', 'figure'),
             Output('user-session-analysis', 'figure'),
             Output('user-performance-table', 'data')],
            [Input('generate-user-report', 'n_clicks')],
            [State('user-report-selector', 'value')]
        )
        def generate_user_report(n_clicks, selected_user):
            if n_clicks is None:
                raise dash.exceptions.PreventUpdate
            
            # Get users for selector
            users = self.auth_manager.get_all_users()
            user_options = [{'label': user['username'], 'value': user['username']} for user in users]
            
            if not selected_user:
                return user_options, {}, {}, {}, []
            
            # Get user activity data
            user_activity = self.activity_logger.get_detailed_user_activity(selected_user)
            user_metrics = self.activity_logger.get_user_performance_metrics(selected_user)
            
            # User Timeline Graph
            timeline_fig = px.line(
                user_activity['timeline'],
                x='timestamp',
                y='activity_count',
                title=f"Activity Timeline for {selected_user}",
                labels={'timestamp': 'Time', 'activity_count': 'Activities'}
            )
            timeline_fig.update_layout(height=300)
            
            # Activity Breakdown Graph
            breakdown_fig = px.pie(
                user_activity['breakdown'],
                values='count',
                names='activity_type',
                title=f"Activity Breakdown for {selected_user}"
            )
            breakdown_fig.update_layout(height=300)
            
            # Session Analysis Graph
            session_fig = px.box(
                user_activity['sessions'],
                x='day',
                y='duration',
                title=f"Session Duration Analysis for {selected_user}",
                labels={'day': 'Day', 'duration': 'Duration (minutes)'}
            )
            session_fig.update_layout(height=300)
            
            # Performance Metrics Table
            metrics_data = [
                {
                    'metric': metric,
                    'value': value,
                    'trend': trend
                }
                for metric, (value, trend) in user_metrics.items()
            ]
            
            return user_options, timeline_fig, breakdown_fig, session_fig, metrics_data
        
        @self.app.callback(
            [Output('download-user-report', 'data')],
            [Input('export-user-report', 'n_clicks')],
            [State('user-report-selector', 'value')]
        )
        def export_user_report(n_clicks, selected_user):
            if n_clicks is None or not selected_user:
                raise dash.exceptions.PreventUpdate
            
            # Generate and export user report
            file_path = self.log_exporter.generate_user_report(selected_user)
            return [dcc.send_file(file_path)]
        
        @self.app.callback(
            [Output('compare-users-selector', 'options')],
            [Input('analytics-date-range', 'start_date'),
             Input('analytics-date-range', 'end_date')]
        )
        def update_compare_users_selector(start_date, end_date):
            # Get users for comparison
            users = self.auth_manager.get_all_users()
            user_options = [{'label': user['username'], 'value': user['username']} for user in users]
            return [user_options]
        
        @self.app.callback(
            [Output('comparison-results', 'style'),
             Output('activity-comparison-graph', 'figure'),
             Output('engagement-comparison-graph', 'figure'),
             Output('session-comparison-graph', 'figure'),
             Output('type-comparison-graph', 'figure'),
             Output('significance-table', 'data'),
             Output('trend-analysis-table', 'data'),
             Output('trend-visualization-graph', 'figure')],
            [Input('compare-users-btn', 'n_clicks')],
            [State('compare-users-selector', 'value'),
             State('analytics-date-range', 'start_date'),
             State('analytics-date-range', 'end_date')]
        )
        def generate_comparison(n_clicks, selected_users, start_date, end_date):
            if n_clicks is None or not selected_users:
                return {'display': 'none'}, {}, {}, {}, {}, [], [], {}
            
            # Convert dates
            start_date = datetime.fromisoformat(start_date) if start_date else None
            end_date = datetime.fromisoformat(end_date) if end_date else None
            
            # Get comparison data
            comparison_data = self.activity_logger.get_user_comparison(
                users=selected_users,
                start_time=start_date,
                end_time=end_date
            )
            
            # Activity Comparison Graph
            activity_fig = px.line(
                comparison_data['activity_timeline'],
                x='timestamp',
                y='activity_count',
                color='user_id',
                title="Activity Comparison Over Time",
                labels={'timestamp': 'Time', 'activity_count': 'Number of Activities', 'user_id': 'User'}
            )
            activity_fig.update_layout(height=300)
            
            # Engagement Comparison Graph
            engagement_fig = px.bar(
                comparison_data['engagement_scores'],
                x='user_id',
                y='score',
                title="Engagement Score Comparison",
                labels={'user_id': 'User', 'score': 'Engagement Score'}
            )
            engagement_fig.update_layout(height=300)
            
            # Session Duration Comparison Graph
            session_fig = px.box(
                comparison_data['session_durations'],
                x='user_id',
                y='duration',
                title="Session Duration Comparison",
                labels={'user_id': 'User', 'duration': 'Duration (minutes)'}
            )
            session_fig.update_layout(height=300)
            
            # Activity Type Distribution Comparison
            type_fig = px.bar(
                comparison_data['activity_types'],
                x='activity_type',
                y='count',
                color='user_id',
                title="Activity Type Distribution Comparison",
                labels={'activity_type': 'Activity Type', 'count': 'Count', 'user_id': 'User'},
                barmode='group'
            )
            type_fig.update_layout(height=300)
            
            # Statistical Significance Analysis
            significance_data = self.activity_logger.calculate_statistical_significance(
                comparison_data,
                metrics=['activity_count', 'engagement_score', 'session_duration']
            )
            
            # Trend Analysis
            trend_data = self.activity_logger.analyze_trends(
                comparison_data,
                metrics=['activity_count', 'engagement_score', 'session_duration']
            )
            
            # Trend Visualization
            trend_fig = px.line(
                comparison_data['trend_data'],
                x='timestamp',
                y='value',
                color='metric',
                line_dash='user_id',
                title="Trend Analysis Visualization",
                labels={'timestamp': 'Time', 'value': 'Value', 'metric': 'Metric', 'user_id': 'User'}
            )
            trend_fig.update_layout(height=400)
            
            return {
                'display': 'block'
            }, activity_fig, engagement_fig, session_fig, type_fig, significance_data, trend_data, trend_fig
    
    def run_server(self, debug=True, port=8050):
        # Create assets directory if it doesn't exist
        os.makedirs('assets', exist_ok=True)
        
        # Run the server
        self.app.run_server(debug=debug, port=port)

if __name__ == '__main__':
    # Example usage
    viewer = LogViewer('logs.db', 'config.yaml')
    viewer.run_server() 