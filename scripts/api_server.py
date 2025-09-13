#!/usr/bin/env python3

from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_swagger_ui import get_swaggerui_blueprint
import jwt
import datetime
import yaml
import sqlite3
import pandas as pd
from typing import Dict, Any, List
import logging
from functools import wraps
import os
import numpy as np
from scipy import stats
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import json
from user_manager import UserManager, permission_required
from activity_logger import ActivityLogger, ActivityType
from log_exporter import LogExporter

class DashboardAPI:
    def __init__(self, db_path: str = 'test_history.db', config_path: str = 'config.yaml'):
        self.app = Flask(__name__)
        CORS(self.app)
        self.db_path = db_path
        self.config = self._load_config(config_path)
        self.user_manager = UserManager(db_path, config_path)
        self.activity_logger = ActivityLogger(db_path, config_path)
        self.log_exporter = LogExporter(db_path, config_path)
        self.setup_logging()
        self.setup_rate_limiter()
        self.setup_swagger()
        self.setup_routes()
    
    def setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('api.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger('DashboardAPI')
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    
    def setup_rate_limiter(self):
        self.limiter = Limiter(
            self.app,
            key_func=get_remote_address,
            default_limits=["200 per day", "50 per hour"]
        )
    
    def setup_swagger(self):
        SWAGGER_URL = '/api/docs'
        API_URL = '/static/swagger.json'
        
        swaggerui_blueprint = get_swaggerui_blueprint(
            SWAGGER_URL,
            API_URL,
            config={
                'app_name': "Test Dashboard API"
            }
        )
        
        self.app.register_blueprint(swaggerui_blueprint, url_prefix=SWAGGER_URL)
        
        # Create swagger.json
        swagger_config = {
            "swagger": "2.0",
            "info": {
                "title": "Test Dashboard API",
                "description": "API for accessing test metrics, alerts, and analytics",
                "version": "1.0.0"
            },
            "basePath": "/api",
            "schemes": ["http", "https"],
            "consumes": ["application/json"],
            "produces": ["application/json"],
            "paths": {
                "/auth/login": {
                    "post": {
                        "summary": "Authenticate user",
                        "parameters": [{
                            "name": "body",
                            "in": "body",
                            "required": True,
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "username": {"type": "string"},
                                    "password": {"type": "string"}
                                }
                            }
                        }],
                        "responses": {
                            "200": {
                                "description": "Authentication successful",
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "token": {"type": "string"}
                                    }
                                }
                            },
                            "401": {"description": "Authentication failed"}
                        }
                    }
                },
                "/metrics/summary": {
                    "get": {
                        "summary": "Get latest metrics",
                        "security": [{"Bearer": []}],
                        "responses": {
                            "200": {
                                "description": "Latest metrics",
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "success_rate": {"type": "number"},
                                        "coverage": {"type": "number"},
                                        "performance": {"type": "number"},
                                        "memory_usage": {"type": "number"},
                                        "timestamp": {"type": "string"}
                                    }
                                }
                            }
                        }
                    }
                },
                "/metrics/history": {
                    "get": {
                        "summary": "Get historical metrics",
                        "security": [{"Bearer": []}],
                        "parameters": [{
                            "name": "range",
                            "in": "query",
                            "type": "string",
                            "enum": ["24h", "7d", "30d", "all"],
                            "default": "7d"
                        }],
                        "responses": {
                            "200": {
                                "description": "Historical metrics",
                                "schema": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "timestamp": {"type": "string"},
                                            "success_rate": {"type": "number"},
                                            "coverage": {"type": "number"},
                                            "performance": {"type": "number"},
                                            "memory_usage": {"type": "number"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                },
                "/analytics/trends": {
                    "get": {
                        "summary": "Get metric trends",
                        "security": [{"Bearer": []}],
                        "responses": {
                            "200": {
                                "description": "Metric trends",
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "coverage_percentage": {"type": "number"},
                                        "avg_benchmark_time": {"type": "number"},
                                        "memory_usage": {"type": "number"}
                                    }
                                }
                            }
                        }
                    }
                },
                "/analytics/anomalies": {
                    "get": {
                        "summary": "Get metric anomalies",
                        "security": [{"Bearer": []}],
                        "responses": {
                            "200": {
                                "description": "Detected anomalies",
                                "schema": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "metric": {"type": "string"},
                                            "value": {"type": "number"},
                                            "timestamp": {"type": "string"},
                                            "z_score": {"type": "number"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                },
                "/activity/export": {
                    "post": {
                        "summary": "Export activity logs",
                        "security": [{"Bearer": []}],
                        "parameters": [{
                            "name": "body",
                            "in": "body",
                            "required": True,
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "format": {
                                        "type": "string",
                                        "enum": ["csv", "json", "yaml", "excel"],
                                        "default": "csv"
                                    },
                                    "user_id": {"type": "integer"},
                                    "activity_type": {"type": "string"},
                                    "start_time": {"type": "string", "format": "date-time"},
                                    "end_time": {"type": "string", "format": "date-time"}
                                }
                            }
                        }],
                        "responses": {
                            "200": {
                                "description": "Exported activity logs file",
                                "schema": {
                                    "type": "file"
                                }
                            },
                            "400": {"description": "Invalid request parameters"},
                            "401": {"description": "Unauthorized"},
                            "500": {"description": "Server error"}
                        }
                    }
                },
                "/activity/audit/export": {
                    "post": {
                        "summary": "Export audit trail",
                        "security": [{"Bearer": []}],
                        "parameters": [{
                            "name": "body",
                            "in": "body",
                            "required": True,
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "format": {
                                        "type": "string",
                                        "enum": ["csv", "json", "yaml", "excel"],
                                        "default": "csv"
                                    },
                                    "user_id": {"type": "integer"},
                                    "resource_type": {"type": "string"},
                                    "resource_id": {"type": "string"},
                                    "start_time": {"type": "string", "format": "date-time"},
                                    "end_time": {"type": "string", "format": "date-time"}
                                }
                            }
                        }],
                        "responses": {
                            "200": {
                                "description": "Exported audit trail file",
                                "schema": {
                                    "type": "file"
                                }
                            },
                            "400": {"description": "Invalid request parameters"},
                            "401": {"description": "Unauthorized"},
                            "500": {"description": "Server error"}
                        }
                    }
                },
                "/activity/summary": {
                    "post": {
                        "summary": "Generate activity summary report",
                        "security": [{"Bearer": []}],
                        "parameters": [{
                            "name": "body",
                            "in": "body",
                            "required": True,
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "start_time": {"type": "string", "format": "date-time"},
                                    "end_time": {"type": "string", "format": "date-time"}
                                }
                            }
                        }],
                        "responses": {
                            "200": {
                                "description": "Generated summary report file",
                                "schema": {
                                    "type": "file"
                                }
                            },
                            "400": {"description": "Invalid request parameters"},
                            "401": {"description": "Unauthorized"},
                            "500": {"description": "Server error"}
                        }
                    }
                }
            },
            "securityDefinitions": {
                "Bearer": {
                    "type": "apiKey",
                    "name": "Authorization",
                    "in": "header",
                    "description": "JWT Authorization header using the Bearer scheme. Example: \"Bearer {token}\""
                }
            }
        }
        
        # Ensure static directory exists
        os.makedirs('static', exist_ok=True)
        
        # Write swagger.json
        with open('static/swagger.json', 'w') as f:
            json.dump(swagger_config, f, indent=2)
    
    def token_required(self, f):
        @wraps(f)
        def decorated(*args, **kwargs):
            token = request.headers.get('Authorization')
            if not token:
                return jsonify({'message': 'Token is missing'}), 401
            try:
                token = token.split(' ')[1]  # Remove 'Bearer ' prefix
                data = jwt.decode(token, self.config['api']['secret_key'], algorithms=['HS256'])
                current_user = data['user']
            except:
                return jsonify({'message': 'Token is invalid'}), 401
            return f(current_user, *args, **kwargs)
        return decorated
    
    def setup_routes(self):
        # Authentication endpoints
        @self.app.route('/api/auth/login', methods=['POST'])
        def login():
            auth = request.get_json()
            if not auth or not auth.get('username') or not auth.get('password'):
                return jsonify({'message': 'Could not verify'}), 401
            
            user_data = self.user_manager.authenticate_user(auth['username'], auth['password'])
            if not user_data:
                self.activity_logger.log_activity(
                    username=auth['username'],
                    activity_type=ActivityType.LOGIN,
                    details={'status': 'failed'},
                    ip_address=request.remote_addr,
                    user_agent=request.user_agent.string,
                    status='failed'
                )
                return jsonify({'message': 'Invalid credentials'}), 401
            
            token = self.user_manager.generate_token(user_data)
            
            self.activity_logger.log_activity(
                user_id=user_data['id'],
                username=user_data['username'],
                activity_type=ActivityType.LOGIN,
                details={'ip': request.remote_addr},
                ip_address=request.remote_addr,
                user_agent=request.user_agent.string
            )
            
            return jsonify({
                'token': token,
                'user': {
                    'username': user_data['username'],
                    'role': user_data['role'],
                    'permissions': user_data['permissions']
                }
            })
        
        # User management endpoints
        @self.app.route('/api/users', methods=['GET'])
        @permission_required('manage:users')
        def get_users(current_user):
            role = request.args.get('role')
            users = self.user_manager.list_users(role)
            
            self.activity_logger.log_activity(
                user_id=current_user['user_id'],
                username=current_user['username'],
                activity_type=ActivityType.USER_CREATE,
                details={'role_filter': role},
                ip_address=request.remote_addr,
                user_agent=request.user_agent.string
            )
            
            return jsonify(users)
        
        @self.app.route('/api/users', methods=['POST'])
        @permission_required('manage:users')
        def create_user(current_user):
            data = request.get_json()
            if not all(k in data for k in ['username', 'password', 'email', 'role']):
                return jsonify({'message': 'Missing required fields'}), 400
            
            success = self.user_manager.create_user(
                data['username'],
                data['password'],
                data['email'],
                data['role']
            )
            
            if success:
                self.activity_logger.log_audit(
                    user_id=current_user['user_id'],
                    username=current_user['username'],
                    action='create',
                    resource_type='user',
                    resource_id=data['username'],
                    new_value={'email': data['email'], 'role': data['role']}
                )
                return jsonify({'message': 'User created successfully'}), 201
            
            return jsonify({'message': 'Failed to create user'}), 400
        
        @self.app.route('/api/users/<int:user_id>', methods=['GET'])
        @permission_required('manage:users')
        def get_user(current_user, user_id):
            user = self.user_manager.get_user(user_id)
            if user:
                self.activity_logger.log_activity(
                    user_id=current_user['user_id'],
                    username=current_user['username'],
                    activity_type=ActivityType.USER_CREATE,
                    details={'target_user_id': user_id},
                    ip_address=request.remote_addr,
                    user_agent=request.user_agent.string
                )
                return jsonify(user)
            return jsonify({'message': 'User not found'}), 404
        
        @self.app.route('/api/users/<int:user_id>', methods=['PUT'])
        @permission_required('manage:users')
        def update_user(current_user, user_id):
            data = request.get_json()
            
            # Get current user data for audit trail
            current_data = self.user_manager.get_user(user_id)
            if not current_data:
                return jsonify({'message': 'User not found'}), 404
            
            success = self.user_manager.update_user(user_id, data)
            
            if success:
                self.activity_logger.log_audit(
                    user_id=current_user['user_id'],
                    username=current_user['username'],
                    action='update',
                    resource_type='user',
                    resource_id=str(user_id),
                    old_value=current_data,
                    new_value=data
                )
                return jsonify({'message': 'User updated successfully'})
            
            return jsonify({'message': 'Failed to update user'}), 400
        
        @self.app.route('/api/users/<int:user_id>', methods=['DELETE'])
        @permission_required('manage:users')
        def delete_user(current_user, user_id):
            # Get user data for audit trail
            user_data = self.user_manager.get_user(user_id)
            if not user_data:
                return jsonify({'message': 'User not found'}), 404
            
            success = self.user_manager.delete_user(user_id)
            
            if success:
                self.activity_logger.log_audit(
                    user_id=current_user['user_id'],
                    username=current_user['username'],
                    action='delete',
                    resource_type='user',
                    resource_id=str(user_id),
                    old_value=user_data
                )
                return jsonify({'message': 'User deleted successfully'})
            
            return jsonify({'message': 'Failed to delete user'}), 400
        
        # Activity logs endpoints
        @self.app.route('/api/activity/logs', methods=['GET'])
        @permission_required('view:logs')
        def get_activity_logs(current_user):
            user_id = request.args.get('user_id', type=int)
            activity_type = request.args.get('activity_type')
            start_time = request.args.get('start_time')
            end_time = request.args.get('end_time')
            limit = request.args.get('limit', 100, type=int)
            
            if activity_type:
                try:
                    activity_type = ActivityType(activity_type)
                except ValueError:
                    return jsonify({'message': 'Invalid activity type'}), 400
            
            if start_time:
                start_time = datetime.datetime.fromisoformat(start_time)
            if end_time:
                end_time = datetime.datetime.fromisoformat(end_time)
            
            logs = self.activity_logger.get_activity_logs(
                user_id=user_id,
                activity_type=activity_type,
                start_time=start_time,
                end_time=end_time,
                limit=limit
            )
            
            return jsonify(logs)
        
        @self.app.route('/api/activity/audit', methods=['GET'])
        @permission_required('view:audit')
        def get_audit_trail(current_user):
            user_id = request.args.get('user_id', type=int)
            resource_type = request.args.get('resource_type')
            resource_id = request.args.get('resource_id')
            start_time = request.args.get('start_time')
            end_time = request.args.get('end_time')
            limit = request.args.get('limit', 100, type=int)
            
            if start_time:
                start_time = datetime.datetime.fromisoformat(start_time)
            if end_time:
                end_time = datetime.datetime.fromisoformat(end_time)
            
            audits = self.activity_logger.get_audit_trail(
                user_id=user_id,
                resource_type=resource_type,
                resource_id=resource_id,
                start_time=start_time,
                end_time=end_time,
                limit=limit
            )
            
            return jsonify(audits)
        
        # Metrics endpoints
        @self.app.route('/api/metrics/summary', methods=['GET'])
        @permission_required('read:metrics')
        def get_metrics_summary(current_user):
            try:
                data = self._get_latest_metrics()
                
                self.activity_logger.log_activity(
                    user_id=current_user['user_id'],
                    username=current_user['username'],
                    activity_type=ActivityType.SYSTEM_EVENT,
                    details={'action': 'view_metrics_summary'},
                    ip_address=request.remote_addr,
                    user_agent=request.user_agent.string
                )
                
                return jsonify(data)
            except Exception as e:
                self.logger.error(f"Error getting metrics summary: {str(e)}")
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/metrics/history', methods=['GET'])
        @permission_required('read:metrics')
        def get_metrics_history(current_user):
            time_range = request.args.get('range', '7d')
            try:
                data = self._get_metrics_history(time_range)
                
                self.activity_logger.log_activity(
                    user_id=current_user['user_id'],
                    username=current_user['username'],
                    activity_type=ActivityType.SYSTEM_EVENT,
                    details={'action': 'view_metrics_history', 'time_range': time_range},
                    ip_address=request.remote_addr,
                    user_agent=request.user_agent.string
                )
                
                return jsonify(data)
            except Exception as e:
                self.logger.error(f"Error getting metrics history: {str(e)}")
                return jsonify({'error': str(e)}), 500
        
        # Alerts endpoints
        @self.app.route('/api/alerts', methods=['GET'])
        @permission_required('read:alerts')
        def get_alerts(current_user):
            try:
                alerts = self._get_recent_alerts()
                return jsonify(alerts)
            except Exception as e:
                self.logger.error(f"Error getting alerts: {str(e)}")
                return jsonify({'error': str(e)}), 500
        
        # Reports endpoints
        @self.app.route('/api/reports/generate', methods=['POST'])
        @permission_required('write:reports')
        def generate_report(current_user):
            try:
                data = request.get_json()
                format = data.get('format', 'html')
                time_range = data.get('range', '7d')
                
                report_path = self._generate_report(format, time_range)
                
                self.activity_logger.log_activity(
                    user_id=current_user['user_id'],
                    username=current_user['username'],
                    activity_type=ActivityType.REPORT_GENERATE,
                    details={'format': format, 'time_range': time_range},
                    ip_address=request.remote_addr,
                    user_agent=request.user_agent.string
                )
                
                return send_file(report_path, as_attachment=True)
            except Exception as e:
                self.logger.error(f"Error generating report: {str(e)}")
                return jsonify({'error': str(e)}), 500
        
        # Analytics endpoints
        @self.app.route('/api/analytics/trends', methods=['GET'])
        @permission_required('read:analytics')
        def get_trends(current_user):
            try:
                trends = self._calculate_trends()
                return jsonify(trends)
            except Exception as e:
                self.logger.error(f"Error calculating trends: {str(e)}")
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/analytics/anomalies', methods=['GET'])
        @permission_required('read:analytics')
        def get_anomalies(current_user):
            try:
                anomalies = self._detect_anomalies()
                return jsonify(anomalies)
            except Exception as e:
                self.logger.error(f"Error detecting anomalies: {str(e)}")
                return jsonify({'error': str(e)}), 500
    
    def _get_latest_metrics(self) -> Dict[str, Any]:
        conn = sqlite3.connect(self.db_path)
        query = "SELECT * FROM test_runs ORDER BY timestamp DESC LIMIT 1"
        data = pd.read_sql_query(query, conn)
        conn.close()
        
        if data.empty:
            return {}
        
        latest = data.iloc[0]
        return {
            'success_rate': (latest['passed_tests'] / latest['total_tests']) * 100,
            'coverage': latest['coverage_percentage'],
            'performance': latest['avg_benchmark_time'],
            'memory_usage': latest['memory_usage'],
            'timestamp': latest['timestamp']
        }
    
    def _get_metrics_history(self, time_range: str) -> List[Dict[str, Any]]:
        conn = sqlite3.connect(self.db_path)
        
        if time_range == '24h':
            start_time = datetime.datetime.now() - datetime.timedelta(hours=24)
        elif time_range == '7d':
            start_time = datetime.datetime.now() - datetime.timedelta(days=7)
        elif time_range == '30d':
            start_time = datetime.datetime.now() - datetime.timedelta(days=30)
        else:
            start_time = datetime.datetime.min
        
        query = """
        SELECT * FROM test_runs 
        WHERE timestamp >= ?
        ORDER BY timestamp DESC
        """
        
        data = pd.read_sql_query(query, conn, params=(start_time.isoformat(),))
        conn.close()
        
        return data.to_dict(orient='records')
    
    def _get_recent_alerts(self) -> List[Dict[str, Any]]:
        conn = sqlite3.connect(self.db_path)
        query = "SELECT * FROM alerts ORDER BY timestamp DESC LIMIT 10"
        alerts = pd.read_sql_query(query, conn)
        conn.close()
        
        return alerts.to_dict(orient='records')
    
    def _generate_report(self, format: str, time_range: str) -> str:
        # Implement report generation logic here
        # This should use the ReportGenerator class
        pass
    
    def _calculate_trends(self) -> Dict[str, Any]:
        conn = sqlite3.connect(self.db_path)
        query = "SELECT * FROM test_runs ORDER BY timestamp DESC LIMIT 100"
        data = pd.read_sql_query(query, conn)
        conn.close()
        
        if data.empty:
            return {}
        
        trends = {}
        for metric in ['coverage_percentage', 'avg_benchmark_time', 'memory_usage']:
            x = np.arange(len(data))
            y = data[metric].values
            
            # Linear regression
            slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
            
            # Calculate confidence interval
            y_pred = slope * x + intercept
            confidence = 0.95
            n = len(x)
            mean_x = np.mean(x)
            std_x = np.std(x)
            std_err = np.sqrt(np.sum((y - y_pred) ** 2) / (n - 2))
            margin = stats.t.ppf((1 + confidence) / 2, n - 2) * std_err * np.sqrt(1/n + (x - mean_x)**2 / (n * std_x**2))
            
            trends[metric] = {
                'slope': slope,
                'intercept': intercept,
                'r_squared': r_value**2,
                'p_value': p_value,
                'confidence_interval': {
                    'lower': y_pred - margin,
                    'upper': y_pred + margin
                }
            }
        
        return trends
    
    def _detect_anomalies(self) -> List[Dict[str, Any]]:
        conn = sqlite3.connect(self.db_path)
        query = "SELECT * FROM test_runs ORDER BY timestamp DESC LIMIT 100"
        data = pd.read_sql_query(query, conn)
        conn.close()
        
        if data.empty:
            return []
        
        anomalies = []
        
        # Prepare data for anomaly detection
        metrics = ['coverage_percentage', 'avg_benchmark_time', 'memory_usage']
        X = data[metrics].values
        
        # Standardize the data
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        
        # Use Isolation Forest for anomaly detection
        iso_forest = IsolationForest(contamination=0.1, random_state=42)
        anomaly_scores = iso_forest.fit_predict(X_scaled)
        
        # Get anomaly indices
        anomaly_indices = np.where(anomaly_scores == -1)[0]
        
        for idx in anomaly_indices:
            for metric in metrics:
                value = data[metric].iloc[idx]
                mean = data[metric].mean()
                std = data[metric].std()
                z_score = abs((value - mean) / std)
                
                if z_score > 2:  # Additional z-score threshold
                    anomalies.append({
                        'metric': metric,
                        'value': value,
                        'timestamp': data['timestamp'].iloc[idx],
                        'z_score': z_score,
                        'anomaly_score': abs(iso_forest.score_samples(X_scaled[idx:idx+1])[0])
                    })
        
        return anomalies
    
    def run_server(self):
        self.app.run(
            host=self.config['api']['host'],
            port=self.config['api']['port'],
            debug=self.config['api']['debug']
        )

def main():
    import argparse
    parser = argparse.ArgumentParser(description='Dashboard API Server')
    parser.add_argument('--db', default='test_history.db', help='Path to test history database')
    parser.add_argument('--config', default='config.yaml', help='Path to config file')
    args = parser.parse_args()
    
    api = DashboardAPI(args.db, args.config)
    api.run_server()

if __name__ == '__main__':
    main() 