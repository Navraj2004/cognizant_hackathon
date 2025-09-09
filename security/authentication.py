import jwt
import datetime
from functools import wraps
from flask import request, jsonify, current_app, session
from typing import Optional, Dict, Any, Tuple
from database.db_manager import db_manager
from security.encryption import encryption_manager
import logging

logger = logging.getLogger(__name__)

class AuthenticationManager:
    def __init__(self):
        self.token_expiry_hours = 24
        self.refresh_token_expiry_days = 7
    
    def authenticate_teacher(self, email: str, password: str) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """Authenticate teacher with email and password"""
        try:
            # Get teacher from database
            query = "SELECT * FROM teachers WHERE email = ? AND is_active = 1"
            results = db_manager.execute_query(query, (email,))
            
            if not results:
                logger.warning(f"Authentication failed: teacher not found for email {email}")
                return False, None
            
            teacher = dict(results[0])
            
            # Verify password
            if encryption_manager.verify_password(password, teacher['password_hash'], teacher['salt']):
                # Create user info (without sensitive data)
                user_info = {
                    'teacher_id': teacher['teacher_id'],
                    'email': teacher['email'],
                    'full_name': f"{teacher['first_name']} {teacher['last_name']}",
                    'department': teacher['department'],
                    'designation': teacher['designation'],
                    'user_type': 'TEACHER'
                }
                logger.info(f"Teacher authentication successful: {email}")
                return True, user_info
            else:
                logger.warning(f"Authentication failed: invalid password for email {email}")
                return False, None
                
        except Exception as e:
            logger.error(f"Teacher authentication error: {str(e)}")
            return False, None
    
    def authenticate_admin(self, username: str, password: str) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """Authenticate admin with username and password"""
        try:
            # Get admin from database
            query = "SELECT * FROM admin_users WHERE username = ? AND is_active = 1"
            results = db_manager.execute_query(query, (username,))
            
            if not results:
                logger.warning(f"Admin authentication failed: user not found for username {username}")
                return False, None
            
            admin = dict(results[0])
            
            # Verify password
            if encryption_manager.verify_password(password, admin['password_hash'], admin['salt']):
                # Update last login
                update_query = "UPDATE admin_users SET last_login = ? WHERE admin_id = ?"
                db_manager.execute_update(update_query, (datetime.datetime.now(), admin['admin_id']))
                
                # Create user info
                user_info = {
                    'admin_id': admin['admin_id'],
                    'username': admin['username'],
                    'email': admin['email'],
                    'full_name': admin['full_name'],
                    'role': admin['role'],
                    'permissions': admin.get('permissions'),
                    'user_type': 'ADMIN'
                }
                logger.info(f"Admin authentication successful: {username}")
                return True, user_info
            else:
                logger.warning(f"Admin authentication failed: invalid password for username {username}")
                return False, None
                
        except Exception as e:
            logger.error(f"Admin authentication error: {str(e)}")
            return False, None
    
    def generate_tokens(self, user_info: Dict[str, Any]) -> Tuple[str, str]:
        """Generate access and refresh tokens"""
        try:
            # Access token payload
            access_payload = {
                'user_id': user_info.get('teacher_id') or user_info.get('admin_id'),
                'user_type': user_info['user_type'],
                'email': user_info.get('email'),
                'role': user_info.get('role'),
                'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=self.token_expiry_hours),
                'iat': datetime.datetime.utcnow(),
                'type': 'access'
            }
            
            # Refresh token payload
            refresh_payload = {
                'user_id': user_info.get('teacher_id') or user_info.get('admin_id'),
                'user_type': user_info['user_type'],
                'exp': datetime.datetime.utcnow() + datetime.timedelta(days=self.refresh_token_expiry_days),
                'iat': datetime.datetime.utcnow(),
                'type': 'refresh'
            }
            
            # Generate tokens
            access_token = jwt.encode(access_payload, current_app.config['SECRET_KEY'], algorithm='HS256')
            refresh_token = jwt.encode(refresh_payload, current_app.config['SECRET_KEY'], algorithm='HS256')
            
            return access_token, refresh_token
            
        except Exception as e:
            logger.error(f"Token generation error: {str(e)}")
            raise
    
    def verify_token(self, token: str) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """Verify and decode JWT token"""
        try:
            payload = jwt.decode(token, current_app.config['SECRET_KEY'], algorithms=['HS256'])
            return True, payload
        except jwt.ExpiredSignatureError:
            logger.warning("Token expired")
            return False, None
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid token: {str(e)}")
            return False, None
    
    def refresh_access_token(self, refresh_token: str) -> Optional[str]:
        """Generate new access token from refresh token"""
        try:
            is_valid, payload = self.verify_token(refresh_token)
            if not is_valid or payload.get('type') != 'refresh':
                return None
            
            # Generate new access token
            access_payload = {
                'user_id': payload['user_id'],
                'user_type': payload['user_type'],
                'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=self.token_expiry_hours),
                'iat': datetime.datetime.utcnow(),
                'type': 'access'
            }
            
            return jwt.encode(access_payload, current_app.config['SECRET_KEY'], algorithm='HS256')
            
        except Exception as e:
            logger.error(f"Token refresh error: {str(e)}")
            return None
    
    def get_current_user(self) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """Get current authenticated user from request"""
        try:
            # Get token from Authorization header
            auth_header = request.headers.get('Authorization')
            if not auth_header or not auth_header.startswith('Bearer '):
                return False, None
            
            token = auth_header.split(' ')[1]
            is_valid, payload = self.verify_token(token)
            
            if not is_valid or payload.get('type') != 'access':
                return False, None
            
            return True, payload
            
        except Exception as e:
            logger.error(f"Get current user error: {str(e)}")
            return False, None

# Authentication decorators
def login_required(f):
    """Decorator to require authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_manager = AuthenticationManager()
        is_authenticated, user = auth_manager.get_current_user()
        
        if not is_authenticated:
            return jsonify({'error': 'Authentication required'}), 401
        
        # Add user to request context
        request.current_user = user
        return f(*args, **kwargs)
    
    return decorated_function

def admin_required(roles: list = None):
    """Decorator to require admin authentication with optional role check"""
    def decorator(f):
        @wraps(f)
        @login_required
        def decorated_function(*args, **kwargs):
            user = request.current_user
            
            if user.get('user_type') != 'ADMIN':
                return jsonify({'error': 'Admin access required'}), 403
            
            if roles and user.get('role') not in roles:
                return jsonify({'error': 'Insufficient permissions'}), 403
            
            return f(*args, **kwargs)
        
        return decorated_function
    return decorator

def teacher_required(f):
    """Decorator to require teacher authentication"""
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        user = request.current_user
        
        if user.get('user_type') != 'TEACHER':
            return jsonify({'error': 'Teacher access required'}), 403
        
        return f(*args, **kwargs)
    
    return decorated_function

# Global authentication manager instance
auth_manager = AuthenticationManager()