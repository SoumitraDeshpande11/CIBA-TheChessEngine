#!/usr/bin/env python3

import sqlite3
import bcrypt
import jwt
import datetime
from typing import Dict, Any, List, Optional
import logging
from functools import wraps
from flask import request, jsonify
import yaml

class UserManager:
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
                logging.FileHandler('user_manager.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger('UserManager')
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    
    def setup_database(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create users table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            role TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login TIMESTAMP,
            is_active BOOLEAN DEFAULT TRUE
        )
        ''')
        
        # Create roles table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS roles (
            name TEXT PRIMARY KEY,
            permissions TEXT NOT NULL,
            description TEXT
        )
        ''')
        
        # Insert default roles if they don't exist
        default_roles = [
            ('admin', 'all', 'Full access to all features'),
            ('manager', 'read:all,write:reports,manage:alerts', 'Can view all data and manage reports/alerts'),
            ('viewer', 'read:all', 'Can only view data'),
            ('analyst', 'read:all,write:reports', 'Can view data and generate reports')
        ]
        
        cursor.executemany(
            'INSERT OR IGNORE INTO roles (name, permissions, description) VALUES (?, ?, ?)',
            default_roles
        )
        
        # Create admin user if it doesn't exist
        admin_password = self.config.get('admin_password', 'admin123')
        password_hash = bcrypt.hashpw(admin_password.encode(), bcrypt.gensalt())
        
        cursor.execute('''
        INSERT OR IGNORE INTO users (username, password_hash, email, role)
        VALUES (?, ?, ?, ?)
        ''', ('admin', password_hash.decode(), 'admin@example.com', 'admin'))
        
        conn.commit()
        conn.close()
    
    def create_user(self, username: str, password: str, email: str, role: str) -> bool:
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Check if role exists
            cursor.execute('SELECT name FROM roles WHERE name = ?', (role,))
            if not cursor.fetchone():
                raise ValueError(f"Role '{role}' does not exist")
            
            # Hash password
            password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
            
            # Insert user
            cursor.execute('''
            INSERT INTO users (username, password_hash, email, role)
            VALUES (?, ?, ?, ?)
            ''', (username, password_hash.decode(), email, role))
            
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            self.logger.error(f"User '{username}' or email '{email}' already exists")
            return False
        except Exception as e:
            self.logger.error(f"Error creating user: {str(e)}")
            return False
        finally:
            conn.close()
    
    def authenticate_user(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get user
            cursor.execute('''
            SELECT id, username, password_hash, email, role, is_active
            FROM users WHERE username = ?
            ''', (username,))
            
            user = cursor.fetchone()
            if not user:
                return None
            
            # Check if user is active
            if not user[5]:
                return None
            
            # Verify password
            if not bcrypt.checkpw(password.encode(), user[2].encode()):
                return None
            
            # Update last login
            cursor.execute('''
            UPDATE users SET last_login = CURRENT_TIMESTAMP
            WHERE id = ?
            ''', (user[0],))
            
            conn.commit()
            
            # Get role permissions
            cursor.execute('SELECT permissions FROM roles WHERE name = ?', (user[4],))
            permissions = cursor.fetchone()[0]
            
            return {
                'id': user[0],
                'username': user[1],
                'email': user[3],
                'role': user[4],
                'permissions': permissions
            }
        except Exception as e:
            self.logger.error(f"Error authenticating user: {str(e)}")
            return None
        finally:
            conn.close()
    
    def generate_token(self, user_data: Dict[str, Any]) -> str:
        token_data = {
            'user_id': user_data['id'],
            'username': user_data['username'],
            'role': user_data['role'],
            'permissions': user_data['permissions'],
            'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24)
        }
        return jwt.encode(token_data, self.config['api']['secret_key'], algorithm='HS256')
    
    def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        try:
            data = jwt.decode(token, self.config['api']['secret_key'], algorithms=['HS256'])
            return data
        except jwt.ExpiredSignatureError:
            self.logger.warning("Token has expired")
            return None
        except jwt.InvalidTokenError:
            self.logger.warning("Invalid token")
            return None
    
    def has_permission(self, user_data: Dict[str, Any], required_permission: str) -> bool:
        if not user_data or 'permissions' not in user_data:
            return False
        
        permissions = user_data['permissions']
        if permissions == 'all':
            return True
        
        return required_permission in permissions.split(',')
    
    def get_user(self, user_id: int) -> Optional[Dict[str, Any]]:
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
            SELECT id, username, email, role, created_at, last_login, is_active
            FROM users WHERE id = ?
            ''', (user_id,))
            
            user = cursor.fetchone()
            if not user:
                return None
            
            return {
                'id': user[0],
                'username': user[1],
                'email': user[2],
                'role': user[3],
                'created_at': user[4],
                'last_login': user[5],
                'is_active': user[6]
            }
        except Exception as e:
            self.logger.error(f"Error getting user: {str(e)}")
            return None
        finally:
            conn.close()
    
    def update_user(self, user_id: int, data: Dict[str, Any]) -> bool:
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Build update query
            update_fields = []
            params = []
            
            if 'email' in data:
                update_fields.append('email = ?')
                params.append(data['email'])
            
            if 'role' in data:
                # Verify role exists
                cursor.execute('SELECT name FROM roles WHERE name = ?', (data['role'],))
                if not cursor.fetchone():
                    raise ValueError(f"Role '{data['role']}' does not exist")
                update_fields.append('role = ?')
                params.append(data['role'])
            
            if 'is_active' in data:
                update_fields.append('is_active = ?')
                params.append(data['is_active'])
            
            if not update_fields:
                return False
            
            # Add user_id to params
            params.append(user_id)
            
            # Execute update
            query = f'''
            UPDATE users SET {', '.join(update_fields)}
            WHERE id = ?
            '''
            cursor.execute(query, params)
            
            conn.commit()
            return True
        except Exception as e:
            self.logger.error(f"Error updating user: {str(e)}")
            return False
        finally:
            conn.close()
    
    def delete_user(self, user_id: int) -> bool:
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('DELETE FROM users WHERE id = ?', (user_id,))
            conn.commit()
            
            return cursor.rowcount > 0
        except Exception as e:
            self.logger.error(f"Error deleting user: {str(e)}")
            return False
        finally:
            conn.close()
    
    def list_users(self, role: Optional[str] = None) -> List[Dict[str, Any]]:
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if role:
                cursor.execute('''
                SELECT id, username, email, role, created_at, last_login, is_active
                FROM users WHERE role = ?
                ''', (role,))
            else:
                cursor.execute('''
                SELECT id, username, email, role, created_at, last_login, is_active
                FROM users
                ''')
            
            users = cursor.fetchall()
            return [{
                'id': user[0],
                'username': user[1],
                'email': user[2],
                'role': user[3],
                'created_at': user[4],
                'last_login': user[5],
                'is_active': user[6]
            } for user in users]
        except Exception as e:
            self.logger.error(f"Error listing users: {str(e)}")
            return []
        finally:
            conn.close()

def permission_required(permission: str):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            token = request.headers.get('Authorization')
            if not token:
                return jsonify({'message': 'Token is missing'}), 401
            
            try:
                token = token.split(' ')[1]  # Remove 'Bearer ' prefix
                user_manager = UserManager()
                user_data = user_manager.verify_token(token)
                
                if not user_data:
                    return jsonify({'message': 'Invalid token'}), 401
                
                if not user_manager.has_permission(user_data, permission):
                    return jsonify({'message': 'Permission denied'}), 403
                
                return f(user_data, *args, **kwargs)
            except Exception as e:
                return jsonify({'message': str(e)}), 401
        
        return decorated
    return decorator

def main():
    # Example usage
    user_manager = UserManager()
    
    # Create a test user
    user_manager.create_user(
        username='test_user',
        password='test123',
        email='test@example.com',
        role='viewer'
    )
    
    # Authenticate user
    user_data = user_manager.authenticate_user('test_user', 'test123')
    if user_data:
        token = user_manager.generate_token(user_data)
        print(f"Generated token: {token}")
    
    # List all users
    users = user_manager.list_users()
    print("\nAll users:")
    for user in users:
        print(f"- {user['username']} ({user['role']})")

if __name__ == '__main__':
    main() 