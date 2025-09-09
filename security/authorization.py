from functools import wraps
from flask import request, jsonify
from typing import Dict, Any, List, Optional
import json
import logging

logger = logging.getLogger(__name__)

class Permission:
    """Permission constants"""
    # Teacher permissions
    VIEW_PROFILE = "view_profile"
    EDIT_PROFILE = "edit_profile"
    VIEW_BANKING = "view_banking"
    EDIT_BANKING = "edit_banking"
    VIEW_SALARY = "view_salary"
    UPLOAD_DOCUMENTS = "upload_documents"
    
    # Admin permissions
    VIEW_ALL_TEACHERS = "view_all_teachers"
    EDIT_TEACHER_DATA = "edit_teacher_data"
    MANAGE_BANKING = "manage_banking"
    PROCESS_SALARY = "process_salary"
    VIEW_REPORTS = "view_reports"
    MANAGE_USERS = "manage_users"
    SYSTEM_CONFIG = "system_config"
    AUDIT_LOGS = "audit_logs"
    
    # Super admin permissions
    ALL_PERMISSIONS = "all_permissions"

class Role:
    """Role definitions with their permissions"""
    
    TEACHER = {
        "name": "TEACHER",
        "permissions": [
            Permission.VIEW_PROFILE,
            Permission.EDIT_PROFILE,
            Permission.VIEW_BANKING,
            Permission.EDIT_BANKING,
            Permission.VIEW_SALARY,
            Permission.UPLOAD_DOCUMENTS
        ]
    }
    
    HR_ADMIN = {
        "name": "HR_ADMIN",
        "permissions": [
            Permission.VIEW_ALL_TEACHERS,
            Permission.EDIT_TEACHER_DATA,
            Permission.VIEW_REPORTS,
            Permission.UPLOAD_DOCUMENTS
        ]
    }
    
    FINANCE_ADMIN = {
        "name": "FINANCE_ADMIN",
        "permissions": [
            Permission.VIEW_ALL_TEACHERS,
            Permission.MANAGE_BANKING,
            Permission.PROCESS_SALARY,
            Permission.VIEW_REPORTS,
            Permission.AUDIT_LOGS
        ]
    }
    
    SUPER_ADMIN = {
        "name": "SUPER_ADMIN",
        "permissions": [Permission.ALL_PERMISSIONS]
    }

class AuthorizationManager:
    def __init__(self):
        self.roles = {
            "TEACHER": Role.TEACHER,
            "HR_ADMIN": Role.HR_ADMIN,
            "FINANCE_ADMIN": Role.FINANCE_ADMIN,
            "SUPER_ADMIN": Role.SUPER_ADMIN
        }
    
    def has_permission(self, user: Dict[str, Any], permission: str) -> bool:
        """Check if user has specific permission"""
        try:
            user_type = user.get('user_type')
            
            # Teachers have their default permissions
            if user_type == 'TEACHER':
                teacher_permissions = Role.TEACHER['permissions']
                return permission in teacher_permissions
            
            # Admins check role-based permissions
            if user_type == 'ADMIN':
                role = user.get('role')
                
                # Super admin has all permissions
                if role == 'SUPER_ADMIN':
                    return True
                
                # Check role permissions
                role_config = self.roles.get(role, {})
                role_permissions = role_config.get('permissions', [])
                
                if permission in role_permissions:
                    return True
                
                # Check custom permissions from database
                custom_permissions = self._get_custom_permissions(user)
                return permission in custom_permissions
            
            return False
            
        except Exception as e:
            logger.error(f"Permission check error: {str(e)}")
            return False
    
    def has_any_permission(self, user: Dict[str, Any], permissions: List[str]) -> bool:
        """Check if user has any of the specified permissions"""
        return any(self.has_permission(user, perm) for perm in permissions)
    
    def has_all_permissions(self, user: Dict[str, Any], permissions: List[str]) -> bool:
        """Check if user has all specified permissions"""
        return all(self.has_permission(user, perm) for perm in permissions)
    
    def _get_custom_permissions(self, user: Dict[str, Any]) -> List[str]:
        """Get custom permissions from user data"""
        try:
            permissions_json = user.get('permissions', '{}')
            if isinstance(permissions_json, str):
                custom_perms = json.loads(permissions_json)
            else:
                custom_perms = permissions_json or {}
            
            # Return list of permissions that are set to True
            return [perm for perm, enabled in custom_perms.items() if enabled]
            
        except Exception as e:
            logger.error(f"Error parsing custom permissions: {str(e)}")
            return []
    
    def can_access_teacher_data(self, user: Dict[str, Any], teacher_id: str) -> bool:
        """Check if user can access specific teacher's data"""
        user_type = user.get('user_type')
        
        # Teachers can only access their own data
        if user_type == 'TEACHER':
            return user.get('user_id') == teacher_id
        
        # Admins can access based on permissions
        if user_type == 'ADMIN':
            return self.has_permission(user, Permission.VIEW_ALL_TEACHERS)
        
        return False
    
    def can_modify_teacher_data(self, user: Dict[str, Any], teacher_id: str) -> bool:
        """Check if user can modify specific teacher's data"""
        user_type = user.get('user_type')
        
        # Teachers can only modify their own data (limited fields)
        if user_type == 'TEACHER':
            return user.get('user_id') == teacher_id
        
        # Admins can modify based on permissions
        if user_type == 'ADMIN':
            return self.has_permission(user, Permission.EDIT_TEACHER_DATA)
        
        return False
    
    def can_process_salary(self, user: Dict[str, Any]) -> bool:
        """Check if user can process salary transactions"""
        return self.has_permission(user, Permission.PROCESS_SALARY)
    
    def can_manage_banking(self, user: Dict[str, Any]) -> bool:
        """Check if user can manage banking details"""
        return self.has_permission(user, Permission.MANAGE_BANKING)
    
    def get_user_permissions(self, user: Dict[str, Any]) -> List[str]:
        """Get all permissions for a user"""
        user_type = user.get('user_type')
        
        if user_type == 'TEACHER':
            return Role.TEACHER['permissions']
        
        if user_type == 'ADMIN':
            role = user.get('role')
            
            if role == 'SUPER_ADMIN':
                # Return all available permissions
                all_perms = []
                for role_config in self.roles.values():
                    all_perms.extend(role_config['permissions'])
                return list(set(all_perms))
            
            # Get role permissions + custom permissions
            role_config = self.roles.get(role, {})
            role_permissions = role_config.get('permissions', [])
            custom_permissions = self._get_custom_permissions(user)
            
            return list(set(role_permissions + custom_permissions))
        
        return []

def require_permission(permission: str):
    """Decorator to require specific permission"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not hasattr(request, 'current_user') or not request.current_user:
                return jsonify({'error': 'Authentication required'}), 401
            
            auth_manager = AuthorizationManager()
            if not auth_manager.has_permission(request.current_user, permission):
                return jsonify({'error': 'Insufficient permissions'}), 403
            
            return f(*args, **kwargs)
        
        return decorated_function
    return decorator

def require_any_permission(permissions: List[str]):
    """Decorator to require any of the specified permissions"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not hasattr(request, 'current_user') or not request.current_user:
                return jsonify({'error': 'Authentication required'}), 401
            
            auth_manager = AuthorizationManager()
            if not auth_manager.has_any_permission(request.current_user, permissions):
                return jsonify({'error': 'Insufficient permissions'}), 403
            
            return f(*args, **kwargs)
        
        return decorated_function
    return decorator

def require_own_data_or_permission(permission: str):
    """Decorator to allow access to own data or require specific permission"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not hasattr(request, 'current_user') or not request.current_user:
                return jsonify({'error': 'Authentication required'}), 401
            
            # Get teacher_id from URL parameters or request data
            teacher_id = kwargs.get('teacher_id')
            if not teacher_id and request.is_json and request.json:
                teacher_id = request.json.get('teacher_id')
            
            auth_manager = AuthorizationManager()
            user = request.current_user
            
            # Check if accessing own data or has required permission
            if (user.get('user_type') == 'TEACHER' and user.get('user_id') == teacher_id) or \
               auth_manager.has_permission(user, permission):
                return f(*args, **kwargs)
            
            return jsonify({'error': 'Insufficient permissions'}), 403
        
        return decorated_function
    return decorator

# Global authorization manager instance
auth_manager = AuthorizationManager()