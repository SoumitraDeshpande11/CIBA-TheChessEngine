import jwt
import bcrypt
from datetime import datetime, timedelta
import sqlite3
from functools import wraps
from flask import request, jsonify, current_app
import logging
import os

class AuthManager:
    def __init__(self, db_path, secret_key=None):
        self.db_path = db_path
        self.secret_key = secret_key or os.urandom(24).hex()
        self.setup_logging()
        self.setup_database()
    
    def setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('auth_manager.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger('AuthManager')
    
    def setup_database(self):
        """Initialize the SQLite database with users table."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Create users table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    email TEXT UNIQUE,
                    role TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_login TIMESTAMP,
                    is_active BOOLEAN DEFAULT TRUE
                )
            ''')
            
            # Create sessions table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    token TEXT UNIQUE NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            ''')
            
            conn.commit()
            self.logger.info("Database setup completed successfully")
            
        except Exception as e:
            self.logger.error(f"Error setting up database: {str(e)}")
            raise
        finally:
            conn.close()
    
    def create_user(self, username, password, email=None, role='viewer'):
        """Create a new user with the given credentials."""
        try:
            # Hash the password
            password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO users (username, password_hash, email, role)
                VALUES (?, ?, ?, ?)
            ''', (username, password_hash.decode('utf-8'), email, role))
            
            conn.commit()
            self.logger.info(f"User created successfully: {username}")
            return True
            
        except sqlite3.IntegrityError:
            self.logger.warning(f"User already exists: {username}")
            return False
        except Exception as e:
            self.logger.error(f"Error creating user: {str(e)}")
            return False
        finally:
            conn.close()
    
    def authenticate(self, username, password):
        """Authenticate a user and return a JWT token."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, username, password_hash, role
                FROM users
                WHERE username = ? AND is_active = TRUE
            ''', (username,))
            
            user = cursor.fetchone()
            
            if user and bcrypt.checkpw(password.encode('utf-8'), user[2].encode('utf-8')):
                # Generate JWT token
                token = self.generate_token(user[0], user[1], user[3])
                
                # Update last login
                cursor.execute('''
                    UPDATE users
                    SET last_login = CURRENT_TIMESTAMP
                    WHERE id = ?
                ''', (user[0],))
                
                # Store session
                cursor.execute('''
                    INSERT INTO sessions (user_id, token, expires_at)
                    VALUES (?, ?, ?)
                ''', (user[0], token, datetime.now() + timedelta(days=1)))
                
                conn.commit()
                self.logger.info(f"User authenticated successfully: {username}")
                return token
            
            self.logger.warning(f"Authentication failed for user: {username}")
            return None
            
        except Exception as e:
            self.logger.error(f"Error during authentication: {str(e)}")
            return None
        finally:
            conn.close()
    
    def generate_token(self, user_id, username, role):
        """Generate a JWT token for the user."""
        payload = {
            'user_id': user_id,
            'username': username,
            'role': role,
            'exp': datetime.utcnow() + timedelta(days=1)
        }
        return jwt.encode(payload, self.secret_key, algorithm='HS256')
    
    def verify_token(self, token):
        """Verify a JWT token and return the user information."""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=['HS256'])
            
            # Check if token exists in sessions
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT user_id, expires_at
                FROM sessions
                WHERE token = ? AND expires_at > CURRENT_TIMESTAMP
            ''', (token,))
            
            session = cursor.fetchone()
            
            if session:
                return payload
            
            return None
            
        except jwt.ExpiredSignatureError:
            self.logger.warning("Token has expired")
            return None
        except jwt.InvalidTokenError:
            self.logger.warning("Invalid token")
            return None
        except Exception as e:
            self.logger.error(f"Error verifying token: {str(e)}")
            return None
        finally:
            conn.close()
    
    def get_user(self, user_id):
        """Get user information by ID."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, username, email, role, created_at, last_login
                FROM users
                WHERE id = ? AND is_active = TRUE
            ''', (user_id,))
            
            user = cursor.fetchone()
            
            if user:
                return {
                    'id': user[0],
                    'username': user[1],
                    'email': user[2],
                    'role': user[3],
                    'created_at': user[4],
                    'last_login': user[5]
                }
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error getting user: {str(e)}")
            return None
        finally:
            conn.close()
    
    def update_user(self, user_id, **kwargs):
        """Update user information."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Build update query
            update_fields = []
            values = []
            
            for key, value in kwargs.items():
                if key == 'password':
                    value = bcrypt.hashpw(value.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
                update_fields.append(f"{key} = ?")
                values.append(value)
            
            if update_fields:
                values.append(user_id)
                cursor.execute(f'''
                    UPDATE users
                    SET {', '.join(update_fields)}
                    WHERE id = ?
                ''', values)
                
                conn.commit()
                self.logger.info(f"User updated successfully: {user_id}")
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error updating user: {str(e)}")
            return False
        finally:
            conn.close()
    
    def delete_user(self, user_id):
        """Soft delete a user by setting is_active to False."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE users
                SET is_active = FALSE
                WHERE id = ?
            ''', (user_id,))
            
            conn.commit()
            self.logger.info(f"User deleted successfully: {user_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error deleting user: {str(e)}")
            return False
        finally:
            conn.close()
    
    def list_users(self, role=None):
        """List all active users, optionally filtered by role."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if role:
                cursor.execute('''
                    SELECT id, username, email, role, created_at, last_login
                    FROM users
                    WHERE is_active = TRUE AND role = ?
                    ORDER BY username
                ''', (role,))
            else:
                cursor.execute('''
                    SELECT id, username, email, role, created_at, last_login
                    FROM users
                    WHERE is_active = TRUE
                    ORDER BY username
                ''')
            
            users = cursor.fetchall()
            
            return [{
                'id': user[0],
                'username': user[1],
                'email': user[2],
                'role': user[3],
                'created_at': user[4],
                'last_login': user[5]
            } for user in users]
            
        except Exception as e:
            self.logger.error(f"Error listing users: {str(e)}")
            return []
        finally:
            conn.close()
    
    def cleanup_sessions(self):
        """Remove expired sessions."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                DELETE FROM sessions
                WHERE expires_at <= CURRENT_TIMESTAMP
            ''')
            
            conn.commit()
            self.logger.info("Expired sessions cleaned up successfully")
            
        except Exception as e:
            self.logger.error(f"Error cleaning up sessions: {str(e)}")
        finally:
            conn.close()

def login_required(f):
    """Decorator to require login for routes."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = request.headers.get('Authorization')
        
        if not token:
            return jsonify({'error': 'No token provided'}), 401
        
        try:
            token = token.split(' ')[1]  # Remove 'Bearer ' prefix
            auth_manager = current_app.config['auth_manager']
            user = auth_manager.verify_token(token)
            
            if not user:
                return jsonify({'error': 'Invalid or expired token'}), 401
            
            return f(*args, **kwargs)
            
        except Exception as e:
            return jsonify({'error': str(e)}), 401
    
    return decorated_function

def role_required(roles):
    """Decorator to require specific roles for routes."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            token = request.headers.get('Authorization')
            
            if not token:
                return jsonify({'error': 'No token provided'}), 401
            
            try:
                token = token.split(' ')[1]  # Remove 'Bearer ' prefix
                auth_manager = current_app.config['auth_manager']
                user = auth_manager.verify_token(token)
                
                if not user:
                    return jsonify({'error': 'Invalid or expired token'}), 401
                
                if user['role'] not in roles:
                    return jsonify({'error': 'Insufficient permissions'}), 403
                
                return f(*args, **kwargs)
                
            except Exception as e:
                return jsonify({'error': str(e)}), 401
        
        return decorated_function
    return decorator

if __name__ == '__main__':
    # Example usage
    auth_manager = AuthManager('auth.db')
    
    # Create admin user
    auth_manager.create_user(
        username='admin',
        password='admin123',
        email='admin@example.com',
        role='admin'
    )
    
    # Create viewer user
    auth_manager.create_user(
        username='viewer',
        password='viewer123',
        email='viewer@example.com',
        role='viewer'
    )
    
    # Test authentication
    token = auth_manager.authenticate('admin', 'admin123')
    if token:
        print("Authentication successful!")
        print(f"Token: {token}")
        
        # Verify token
        user = auth_manager.verify_token(token)
        if user:
            print(f"User verified: {user}")
    
    # List users
    users = auth_manager.list_users()
    print("\nUsers:")
    for user in users:
        print(f"- {user['username']} ({user['role']})") 