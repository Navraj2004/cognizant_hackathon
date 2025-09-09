from datetime import datetime, date
from typing import Optional, Dict, Any, List, Tuple
from database.db_manager import db_manager
from database.models import AdminUser
from security.encryption import encryption_manager
from security.validators import validator
from utils.audit_logger import audit_logger
from utils.helpers import generate_reference_number, get_financial_year
import json
import logging

logger = logging.getLogger(__name__)

class AdminService:
    def __init__(self):
        self.master_password = "BMSIT_SECURE_2024"
    
    def create_admin_user(self, admin_data: Dict[str, Any], created_by: str) -> Tuple[bool, Optional[str], str]:
        """Create new admin user"""
        try:
            # Validate input data
            required_fields = ['username', 'email', 'full_name', 'role', 'password']
            for field in required_fields:
                if not admin_data.get(field):
                    return False, None, f"{field} is required"
            
            # Validate email
            if not validator.validate_email(admin_data['email']):
                return False, None, "Invalid email address"
            
            # Validate password
            is_valid, errors = validator.validate_password(admin_data['password'])
            if not is_valid:
                return False, None, "; ".join(errors)
            
            # Check if admin already exists
            existing_query = "SELECT admin_id FROM admin_users WHERE username = ? OR email = ?"
            existing_result = db_manager.execute_query(existing_query, 
                (admin_data['username'], admin_data['email']))
            if existing_result:
                return False, None, "Admin with this username or email already exists"
            
            # Generate admin ID
            admin_id = encryption_manager.generate_secure_id("ADMIN_")
            
            # Hash password
            password_hash, salt = encryption_manager.hash_password(admin_data['password'])
            
            # Prepare permissions
            permissions = admin_data.get('permissions', {})
            permissions_json = json.dumps(permissions) if permissions else None
            
            # Insert admin user
            insert_query = """
                INSERT INTO admin_users (
                    admin_id, username, email, full_name, role, password_hash, 
                    salt, permissions, is_active, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            params = (
                admin_id,
                admin_data['username'].lower().strip(),
                admin_data['email'].lower().strip(),
                admin_data['full_name'].strip(),
                admin_data['role'],
                password_hash,
                salt,
                permissions_json,
                True,
                datetime.now()
            )
            
            db_manager.execute_insert(insert_query, params)
            
            # Log audit trail
            audit_logger.log_action(
                user_id=created_by,
                user_type='ADMIN',
                action='CREATE_ADMIN_USER',
                entity_type='ADMIN',
                entity_id=admin_id,
                new_value={
                    'admin_id': admin_id,
                    'username': admin_data['username'],
                    'email': admin_data['email'],
                    'role': admin_data['role']
                }
            )
            
            logger.info(f"Admin user created successfully: {admin_id}")
            return True, admin_id, "Admin user created successfully"
            
        except Exception as e:
            logger.error(f"Admin user creation failed: {str(e)}")
            return False, None, f"Admin creation failed: {str(e)}"
    
    def get_admin_user(self, admin_id: str) -> Optional[Dict[str, Any]]:
        """Get admin user by ID"""
        try:
            query = "SELECT * FROM admin_users WHERE admin_id = ?"
            results = db_manager.execute_query(query, (admin_id,))
            
            if results:
                admin_data = dict(results[0])
                # Parse permissions
                if admin_data.get('permissions'):
                    admin_data['permissions'] = json.loads(admin_data['permissions'])
                # Remove sensitive data
                admin_data.pop('password_hash', None)
                admin_data.pop('salt', None)
                return admin_data
            
            return None
            
        except Exception as e:
            logger.error(f"Get admin user failed: {str(e)}")
            return None
    
    def get_all_admin_users(self, active_only: bool = True) -> List[Dict[str, Any]]:
        """Get all admin users"""
        try:
            if active_only:
                query = "SELECT * FROM admin_users WHERE is_active = 1 ORDER BY full_name"
            else:
                query = "SELECT * FROM admin_users ORDER BY full_name"
            
            results = db_manager.execute_query(query)
            admin_users = []
            
            for row in results:
                admin_data = dict(row)
                # Parse permissions
                if admin_data.get('permissions'):
                    admin_data['permissions'] = json.loads(admin_data['permissions'])
                # Remove sensitive data
                admin_data.pop('password_hash', None)
                admin_data.pop('salt', None)
                admin_users.append(admin_data)
            
            return admin_users
            
        except Exception as e:
            logger.error(f"Get all admin users failed: {str(e)}")
            return []
    
    def update_admin_user(self, admin_id: str, update_data: Dict[str, Any], 
                         updated_by: str) -> Tuple[bool, str]:
        """Update admin user"""
        try:
            # Get current admin data
            current_admin = self.get_admin_user(admin_id)
            if not current_admin:
                return False, "Admin user not found"
            
            updates = []
            params = []
            old_values = {}
            new_values = {}
            
            # Fields that can be updated
            allowed_fields = ['email', 'full_name', 'role', 'permissions', 'is_active']
            
            for field, value in update_data.items():
                if field in allowed_fields and value is not None:
                    old_values[field] = current_admin.get(field)
                    new_values[field] = value
                    
                    if field == 'permissions':
                        updates.append("permissions = ?")
                        params.append(json.dumps(value) if value else None)
                    else:
                        updates.append(f"{field} = ?")
                        params.append(value)
            
            if not updates:
                return False, "No valid fields to update"
            
            # Add updated timestamp
            updates.append("updated_at = ?")
            params.append(datetime.now())
            params.append(admin_id)
            
            # Execute update
            update_query = f"UPDATE admin_users SET {', '.join(updates)} WHERE admin_id = ?"
            affected_rows = db_manager.execute_update(update_query, tuple(params))
            
            if affected_rows > 0:
                # Log audit trail
                audit_logger.log_action(
                    user_id=updated_by,
                    user_type='ADMIN',
                    action='UPDATE_ADMIN_USER',
                    entity_type='ADMIN',
                    entity_id=admin_id,
                    old_value=old_values,
                    new_value=new_values
                )
                
                return True, "Admin user updated successfully"
            else:
                return False, "Update failed"
                
        except Exception as e:
            logger.error(f"Admin user update failed: {str(e)}")
            return False, f"Update failed: {str(e)}"
    
    def get_dashboard_statistics(self) -> Dict[str, Any]:
        """Get admin dashboard statistics"""
        try:
            stats = {}
            
            # Teacher statistics
            teacher_query = "SELECT COUNT(*) as total, SUM(CASE WHEN is_active = 1 THEN 1 ELSE 0 END) as active FROM teachers"
            teacher_result = db_manager.execute_query(teacher_query)
            if teacher_result:
                total = teacher_result[0]['total'] or 0
                active = teacher_result[0]['active'] or 0
                stats['teachers'] = {
                    'total': total,
                    'active': active,
                    'inactive': total - active
                }
            else:
                # Default stats when no data exists
                stats['teachers'] = {
                    'total': 0,
                    'active': 0,
                    'inactive': 0
                }
            
            # Banking statistics
            banking_query = """
                SELECT COUNT(*) as total, 
                       SUM(CASE WHEN is_verified = 1 THEN 1 ELSE 0 END) as verified,
                       SUM(CASE WHEN is_primary = 1 THEN 1 ELSE 0 END) as primary_accounts
                FROM banking_details
            """
            banking_result = db_manager.execute_query(banking_query)
            if banking_result:
                total = banking_result[0]['total'] or 0
                verified = banking_result[0]['verified'] or 0
                primary_accounts = banking_result[0]['primary_accounts'] or 0
                stats['banking'] = {
                    'total': total,
                    'verified': verified,
                    'unverified': total - verified,
                    'primary_accounts': primary_accounts
                }
            else:
                stats['banking'] = {
                    'total': 0,
                    'verified': 0,
                    'unverified': 0,
                    'primary_accounts': 0
                }
            
            # Salary statistics
            current_month = datetime.now().month
            current_year = datetime.now().year
            
            salary_query = """
                SELECT COUNT(*) as total_transactions,
                       SUM(CASE WHEN payment_status = 'SUCCESS' THEN 1 ELSE 0 END) as successful,
                       SUM(CASE WHEN payment_status = 'PENDING' THEN 1 ELSE 0 END) as pending,
                       SUM(CASE WHEN salary_month = ? AND salary_year = ? THEN net_amount ELSE 0 END) as current_month_total
                FROM salary_transactions
            """
            salary_result = db_manager.execute_query(salary_query, (current_month, current_year))
            if salary_result:
                total_transactions = salary_result[0]['total_transactions'] or 0
                successful = salary_result[0]['successful'] or 0
                pending = salary_result[0]['pending'] or 0
                current_month_total = salary_result[0]['current_month_total'] or 0
                stats['salary'] = {
                    'total_transactions': total_transactions,
                    'successful': successful,
                    'pending': pending,
                    'current_month_total': current_month_total
                }
            
            # Recent activities
            recent_audit_query = """
                SELECT action, entity_type, timestamp, user_type
                FROM audit_logs
                ORDER BY timestamp DESC
                LIMIT 10
            """
            recent_activities = db_manager.execute_query(recent_audit_query)
            stats['recent_activities'] = [dict(row) for row in recent_activities]
            
            # Department-wise teacher count
            dept_query = """
                SELECT department, COUNT(*) as count
                FROM teachers
                WHERE is_active = 1
                GROUP BY department
                ORDER BY count DESC
            """
            dept_result = db_manager.execute_query(dept_query)
            stats['department_wise'] = [dict(row) for row in dept_result]
            
            return stats
            
        except Exception as e:
            logger.error(f"Get dashboard statistics failed: {str(e)}")
            return {}
    
    def get_system_health(self) -> Dict[str, Any]:
        """Get system health status"""
        try:
            health = {
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'components': {}
            }
            
            # Database connectivity
            try:
                db_manager.execute_query("SELECT 1")
                health['components']['database'] = {'status': 'healthy', 'response_time': '< 1ms'}
            except Exception as e:
                health['components']['database'] = {'status': 'unhealthy', 'error': str(e)}
                health['status'] = 'degraded'
            
            # Encryption service
            try:
                test_data = "test"
                key, _ = encryption_manager.generate_key("test")
                encrypted, iv = encryption_manager.encrypt_data(test_data, key)
                decrypted = encryption_manager.decrypt_data(encrypted, key, iv)
                if decrypted == test_data:
                    health['components']['encryption'] = {'status': 'healthy'}
                else:
                    health['components']['encryption'] = {'status': 'unhealthy', 'error': 'Encryption test failed'}
                    health['status'] = 'degraded'
            except Exception as e:
                health['components']['encryption'] = {'status': 'unhealthy', 'error': str(e)}
                health['status'] = 'degraded'
            
            # Storage check
            import os
            try:
                db_size = os.path.getsize('bmsit_banking.db') if os.path.exists('bmsit_banking.db') else 0
                logs_size = sum(os.path.getsize(f'logs/{f}') for f in os.listdir('logs') if os.path.isfile(f'logs/{f}')) if os.path.exists('logs') else 0
                
                health['components']['storage'] = {
                    'status': 'healthy',
                    'database_size': f"{db_size / 1024 / 1024:.2f} MB",
                    'logs_size': f"{logs_size / 1024 / 1024:.2f} MB"
                }
            except Exception as e:
                health['components']['storage'] = {'status': 'unknown', 'error': str(e)}
            
            return health
            
        except Exception as e:
            logger.error(f"System health check failed: {str(e)}")
            return {
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def backup_database(self, backup_path: str = None) -> Tuple[bool, str]:
        """Create database backup"""
        try:
            if not backup_path:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_path = f"backups/bmsit_banking_backup_{timestamp}.db"
            
            # Create backups directory if it doesn't exist
            import os
            os.makedirs(os.path.dirname(backup_path), exist_ok=True)
            
            # Create backup
            success = db_manager.backup_database(backup_path)
            
            if success:
                # Log backup activity
                audit_logger.log_action(
                    user_id="SYSTEM",
                    user_type="SYSTEM",
                    action="DATABASE_BACKUP",
                    entity_type="SYSTEM",
                    new_value={'backup_path': backup_path}
                )
                
                return True, f"Database backed up to {backup_path}"
            else:
                return False, "Backup failed"
                
        except Exception as e:
            logger.error(f"Database backup failed: {str(e)}")
            return False, f"Backup failed: {str(e)}"
    
    def get_audit_logs(self, filters: Dict[str, Any] = None, 
                      page: int = 1, per_page: int = 50) -> Dict[str, Any]:
        """Get paginated audit logs"""
        try:
            # Calculate offset
            offset = (page - 1) * per_page
            
            # Build query
            conditions = []
            params = []
            
            if filters:
                if filters.get('user_id'):
                    conditions.append("user_id = ?")
                    params.append(filters['user_id'])
                
                if filters.get('user_type'):
                    conditions.append("user_type = ?")
                    params.append(filters['user_type'])
                
                if filters.get('action'):
                    conditions.append("action = ?")
                    params.append(filters['action'])
                
                if filters.get('entity_type'):
                    conditions.append("entity_type = ?")
                    params.append(filters['entity_type'])
                
                if filters.get('date_from'):
                    conditions.append("DATE(timestamp) >= ?")
                    params.append(filters['date_from'])
                
                if filters.get('date_to'):
                    conditions.append("DATE(timestamp) <= ?")
                    params.append(filters['date_to'])
            
            where_clause = f" WHERE {' AND '.join(conditions)}" if conditions else ""
            
            # Count total records
            count_query = f"SELECT COUNT(*) as total FROM audit_logs{where_clause}"
            count_result = db_manager.execute_query(count_query, tuple(params))
            total_records = count_result[0]['total'] if count_result else 0
            
            # Get paginated records
            data_query = f"""
                SELECT log_id, user_id, user_type, action, entity_type, entity_id,
                       ip_address, user_agent, timestamp
                FROM audit_logs{where_clause}
                ORDER BY timestamp DESC
                LIMIT {per_page} OFFSET {offset}
            """
            data_results = db_manager.execute_query(data_query, tuple(params))
            
            # Calculate pagination info
            total_pages = (total_records + per_page - 1) // per_page
            
            return {
                'logs': [dict(row) for row in data_results],
                'pagination': {
                    'page': page,
                    'per_page': per_page,
                    'total_records': total_records,
                    'total_pages': total_pages,
                    'has_prev': page > 1,
                    'has_next': page < total_pages
                }
            }
            
        except Exception as e:
            logger.error(f"Get audit logs failed: {str(e)}")
            return {'logs': [], 'pagination': {}}

# Global service instance
admin_service = AdminService()