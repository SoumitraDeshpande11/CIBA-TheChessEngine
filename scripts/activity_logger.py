#!/usr/bin/env python3

import sqlite3
import datetime
import json
from typing import Dict, Any, List, Optional
import logging
from enum import Enum
import yaml

class ActivityType(Enum):
    LOGIN = 'login'
    LOGOUT = 'logout'
    USER_CREATE = 'user_create'
    USER_UPDATE = 'user_update'
    USER_DELETE = 'user_delete'
    REPORT_GENERATE = 'report_generate'
    ALERT_CREATE = 'alert_create'
    ALERT_UPDATE = 'alert_update'
    ALERT_DELETE = 'alert_delete'
    CONFIG_UPDATE = 'config_update'
    SYSTEM_EVENT = 'system_event'

class ActivityLogger:
    def __init__(self, db_path: str = 'test_history.db', config_path: str = 'config.yaml'):
        self.db_path = db_path
        self.config = self._load_config(config_path)
        self.setup_logging()
        self.setup_database()
    
    def setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('activity.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger('ActivityLogger')
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    
    def setup_database(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create activity_logs table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            user_id INTEGER,
            username TEXT,
            activity_type TEXT NOT NULL,
            details TEXT,
            ip_address TEXT,
            user_agent TEXT,
            status TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
        ''')
        
        # Create audit_trail table for sensitive operations
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS audit_trail (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            user_id INTEGER,
            username TEXT,
            action TEXT NOT NULL,
            resource_type TEXT NOT NULL,
            resource_id TEXT,
            old_value TEXT,
            new_value TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
        ''')
        
        conn.commit()
        conn.close()
    
    def log_activity(self, 
                    user_id: Optional[int],
                    username: Optional[str],
                    activity_type: ActivityType,
                    details: Optional[Dict[str, Any]] = None,
                    ip_address: Optional[str] = None,
                    user_agent: Optional[str] = None,
                    status: str = 'success') -> bool:
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
            INSERT INTO activity_logs (
                user_id, username, activity_type, details,
                ip_address, user_agent, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                user_id,
                username,
                activity_type.value,
                json.dumps(details) if details else None,
                ip_address,
                user_agent,
                status
            ))
            
            conn.commit()
            return True
        except Exception as e:
            self.logger.error(f"Error logging activity: {str(e)}")
            return False
        finally:
            conn.close()
    
    def log_audit(self,
                 user_id: Optional[int],
                 username: Optional[str],
                 action: str,
                 resource_type: str,
                 resource_id: Optional[str] = None,
                 old_value: Optional[Dict[str, Any]] = None,
                 new_value: Optional[Dict[str, Any]] = None) -> bool:
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
            INSERT INTO audit_trail (
                user_id, username, action, resource_type,
                resource_id, old_value, new_value
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                user_id,
                username,
                action,
                resource_type,
                resource_id,
                json.dumps(old_value) if old_value else None,
                json.dumps(new_value) if new_value else None
            ))
            
            conn.commit()
            return True
        except Exception as e:
            self.logger.error(f"Error logging audit: {str(e)}")
            return False
        finally:
            conn.close()
    
    def get_activity_logs(self,
                         user_id: Optional[int] = None,
                         activity_type: Optional[ActivityType] = None,
                         start_time: Optional[datetime.datetime] = None,
                         end_time: Optional[datetime.datetime] = None,
                         limit: int = 100) -> List[Dict[str, Any]]:
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            query = '''
            SELECT id, timestamp, user_id, username, activity_type,
                   details, ip_address, user_agent, status
            FROM activity_logs
            WHERE 1=1
            '''
            params = []
            
            if user_id:
                query += ' AND user_id = ?'
                params.append(user_id)
            
            if activity_type:
                query += ' AND activity_type = ?'
                params.append(activity_type.value)
            
            if start_time:
                query += ' AND timestamp >= ?'
                params.append(start_time.isoformat())
            
            if end_time:
                query += ' AND timestamp <= ?'
                params.append(end_time.isoformat())
            
            query += ' ORDER BY timestamp DESC LIMIT ?'
            params.append(limit)
            
            cursor.execute(query, params)
            logs = cursor.fetchall()
            
            return [{
                'id': log[0],
                'timestamp': log[1],
                'user_id': log[2],
                'username': log[3],
                'activity_type': log[4],
                'details': json.loads(log[5]) if log[5] else None,
                'ip_address': log[6],
                'user_agent': log[7],
                'status': log[8]
            } for log in logs]
        except Exception as e:
            self.logger.error(f"Error getting activity logs: {str(e)}")
            return []
        finally:
            conn.close()
    
    def get_audit_trail(self,
                       user_id: Optional[int] = None,
                       resource_type: Optional[str] = None,
                       resource_id: Optional[str] = None,
                       start_time: Optional[datetime.datetime] = None,
                       end_time: Optional[datetime.datetime] = None,
                       limit: int = 100) -> List[Dict[str, Any]]:
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            query = '''
            SELECT id, timestamp, user_id, username, action,
                   resource_type, resource_id, old_value, new_value
            FROM audit_trail
            WHERE 1=1
            '''
            params = []
            
            if user_id:
                query += ' AND user_id = ?'
                params.append(user_id)
            
            if resource_type:
                query += ' AND resource_type = ?'
                params.append(resource_type)
            
            if resource_id:
                query += ' AND resource_id = ?'
                params.append(resource_id)
            
            if start_time:
                query += ' AND timestamp >= ?'
                params.append(start_time.isoformat())
            
            if end_time:
                query += ' AND timestamp <= ?'
                params.append(end_time.isoformat())
            
            query += ' ORDER BY timestamp DESC LIMIT ?'
            params.append(limit)
            
            cursor.execute(query, params)
            audits = cursor.fetchall()
            
            return [{
                'id': audit[0],
                'timestamp': audit[1],
                'user_id': audit[2],
                'username': audit[3],
                'action': audit[4],
                'resource_type': audit[5],
                'resource_id': audit[6],
                'old_value': json.loads(audit[7]) if audit[7] else None,
                'new_value': json.loads(audit[8]) if audit[8] else None
            } for audit in audits]
        except Exception as e:
            self.logger.error(f"Error getting audit trail: {str(e)}")
            return []
        finally:
            conn.close()
    
    def cleanup_old_logs(self, days_to_keep: int = 90) -> bool:
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cutoff_date = datetime.datetime.now() - datetime.timedelta(days=days_to_keep)
            
            # Delete old activity logs
            cursor.execute('''
            DELETE FROM activity_logs
            WHERE timestamp < ?
            ''', (cutoff_date.isoformat(),))
            
            # Delete old audit trail entries
            cursor.execute('''
            DELETE FROM audit_trail
            WHERE timestamp < ?
            ''', (cutoff_date.isoformat(),))
            
            conn.commit()
            return True
        except Exception as e:
            self.logger.error(f"Error cleaning up old logs: {str(e)}")
            return False
        finally:
            conn.close()

def main():
    # Example usage
    logger = ActivityLogger()
    
    # Log a user login
    logger.log_activity(
        user_id=1,
        username='admin',
        activity_type=ActivityType.LOGIN,
        details={'ip': '127.0.0.1'},
        ip_address='127.0.0.1',
        user_agent='Mozilla/5.0'
    )
    
    # Log a user update
    logger.log_audit(
        user_id=1,
        username='admin',
        action='update',
        resource_type='user',
        resource_id='2',
        old_value={'role': 'viewer'},
        new_value={'role': 'analyst'}
    )
    
    # Get recent activity logs
    logs = logger.get_activity_logs(limit=10)
    print("\nRecent activity logs:")
    for log in logs:
        print(f"- {log['timestamp']}: {log['username']} {log['activity_type']}")
    
    # Get audit trail
    audits = logger.get_audit_trail(limit=10)
    print("\nRecent audit trail:")
    for audit in audits:
        print(f"- {audit['timestamp']}: {audit['username']} {audit['action']} {audit['resource_type']}")

if __name__ == '__main__':
    main() 