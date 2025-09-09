from datetime import datetime
from typing import Dict, Any, Optional
from database.db_manager import db_manager
from security.encryption import encryption_manager
from utils.helpers import get_client_ip
from flask import request, has_request_context
import json
import logging

logger = logging.getLogger(__name__)

class AuditLogger:
    def __init__(self):
        self.master_password = "BMSIT_SECURE_2024"  # In production, from environment
    
    def log_action(self, user_id: str, user_type: str, action: str, 
                   entity_type: str, entity_id: Optional[str] = None,
                   old_value: Optional[Dict[str, Any]] = None,
                   new_value: Optional[Dict[str, Any]] = None,
                   ip_address: Optional[str] = None,
                   user_agent: Optional[str] = None,
                   session_id: Optional[str] = None) -> bool:
        """Log audit action to database"""
        try:
            # Get request context data if available
            if has_request_context() and request:
                if ip_address is None:
                    ip_address = get_client_ip(request)
                if user_agent is None:
                    user_agent = request.headers.get('User-Agent', '')[:500]  # Limit length
                if session_id is None:
                    session_id = request.headers.get('X-Session-ID', '')
            
            # Encrypt sensitive data
            old_value_encrypted = None
            new_value_encrypted = None
            
            if old_value:
                old_json = json.dumps(old_value, default=str)
                old_encrypted, _ = encryption_manager.encrypt_data(
                    old_json, 
                    encryption_manager.generate_key(self.master_password)[0]
                )
                old_value_encrypted = old_encrypted
            
            if new_value:
                new_json = json.dumps(new_value, default=str)
                new_encrypted, _ = encryption_manager.encrypt_data(
                    new_json,
                    encryption_manager.generate_key(self.master_password)[0]
                )
                new_value_encrypted = new_encrypted
            
            # Insert audit log
            insert_query = """
                INSERT INTO audit_logs (
                    user_id, user_type, action, entity_type, entity_id,
                    old_value_encrypted, new_value_encrypted, ip_address,
                    user_agent, session_id, timestamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            params = (
                user_id, user_type, action, entity_type, entity_id,
                old_value_encrypted, new_value_encrypted, ip_address,
                user_agent, session_id, datetime.now()
            )
            
            db_manager.execute_insert(insert_query, params)
            
            # Also log to application log
            logger.info(f"Audit: {user_type}:{user_id} performed {action} on {entity_type}:{entity_id}")
            
            return True
            
        except Exception as e:
            logger.error(f"Audit logging failed: {str(e)}")
            return False
    
    def get_audit_logs(self, filters: Dict[str, Any] = None, 
                       limit: int = 100) -> list:
        """Get audit logs with optional filters"""
        try:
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
                
                if filters.get('entity_id'):
                    conditions.append("entity_id = ?")
                    params.append(filters['entity_id'])
                
                if filters.get('date_from'):
                    conditions.append("date(timestamp) >= ?")
                    params.append(filters['date_from'])
                
                if filters.get('date_to'):
                    conditions.append("date(timestamp) <= ?")
                    params.append(filters['date_to'])
            
            where_clause = f" WHERE {' AND '.join(conditions)}" if conditions else ""
            
            query = f"""
                SELECT log_id, user_id, user_type, action, entity_type, entity_id,
                       ip_address, user_agent, session_id, timestamp
                FROM audit_logs
                {where_clause}
                ORDER BY timestamp DESC
                LIMIT {limit}
            """
            
            results = db_manager.execute_query(query, tuple(params))
            return [dict(row) for row in results]
            
        except Exception as e:
            logger.error(f"Get audit logs failed: {str(e)}")
            return []
    
    def get_audit_log_details(self, log_id: int) -> Optional[Dict[str, Any]]:
        """Get detailed audit log including decrypted values"""
        try:
            query = "SELECT * FROM audit_logs WHERE log_id = ?"
            results = db_manager.execute_query(query, (log_id,))
            
            if not results:
                return None
            
            log_data = dict(results[0])
            
            # Decrypt values if present
            try:
                if log_data.get('old_value_encrypted'):
                    key, _ = encryption_manager.generate_key(self.master_password)
                    iv = encryption_manager.generate_iv()
                    old_json = encryption_manager.decrypt_data(
                        log_data['old_value_encrypted'], key, iv
                    )
                    log_data['old_value'] = json.loads(old_json)
                
                if log_data.get('new_value_encrypted'):
                    key, _ = encryption_manager.generate_key(self.master_password)
                    iv = encryption_manager.generate_iv()
                    new_json = encryption_manager.decrypt_data(
                        log_data['new_value_encrypted'], key, iv
                    )
                    log_data['new_value'] = json.loads(new_json)
            except Exception as e:
                logger.warning(f"Failed to decrypt audit log values: {str(e)}")
                log_data['old_value'] = "**encrypted**"
                log_data['new_value'] = "**encrypted**"
            
            # Remove encrypted fields from response
            log_data.pop('old_value_encrypted', None)
            log_data.pop('new_value_encrypted', None)
            
            return log_data
            
        except Exception as e:
            logger.error(f"Get audit log details failed: {str(e)}")
            return None
    
    def get_entity_history(self, entity_type: str, entity_id: str, 
                          limit: int = 50) -> list:
        """Get audit history for specific entity"""
        try:
            query = """
                SELECT log_id, user_id, user_type, action, timestamp
                FROM audit_logs
                WHERE entity_type = ? AND entity_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
            """
            
            results = db_manager.execute_query(query, (entity_type, entity_id, limit))
            return [dict(row) for row in results]
            
        except Exception as e:
            logger.error(f"Get entity history failed: {str(e)}")
            return []
    
    def get_user_activity(self, user_id: str, limit: int = 50) -> list:
        """Get user activity history"""
        try:
            query = """
                SELECT log_id, action, entity_type, entity_id, timestamp
                FROM audit_logs
                WHERE user_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
            """
            
            results = db_manager.execute_query(query, (user_id, limit))
            return [dict(row) for row in results]
            
        except Exception as e:
            logger.error(f"Get user activity failed: {str(e)}")
            return []
    
    def get_audit_statistics(self, date_from: str = None, 
                           date_to: str = None) -> Dict[str, Any]:
        """Get audit statistics"""
        try:
            stats = {}
            
            # Base condition for date filtering
            date_condition = ""
            params = []
            
            if date_from:
                date_condition += "WHERE date(timestamp) >= ?"
                params.append(date_from)
            
            if date_to:
                if date_condition:
                    date_condition += " AND date(timestamp) <= ?"
                else:
                    date_condition += "WHERE date(timestamp) <= ?"
                params.append(date_to)
            
            # Total actions
            total_query = f"SELECT COUNT(*) as total FROM audit_logs {date_condition}"
            total_result = db_manager.execute_query(total_query, tuple(params))
            stats['total_actions'] = total_result[0]['total'] if total_result else 0
            
            # Actions by type
            action_query = f"""
                SELECT action, COUNT(*) as count 
                FROM audit_logs {date_condition}
                GROUP BY action 
                ORDER BY count DESC
            """
            action_results = db_manager.execute_query(action_query, tuple(params))
            stats['by_action'] = [dict(row) for row in action_results]
            
            # Actions by user type
            user_type_query = f"""
                SELECT user_type, COUNT(*) as count 
                FROM audit_logs {date_condition}
                GROUP BY user_type 
                ORDER BY count DESC
            """
            user_type_results = db_manager.execute_query(user_type_query, tuple(params))
            stats['by_user_type'] = [dict(row) for row in user_type_results]
            
            # Actions by entity type
            entity_query = f"""
                SELECT entity_type, COUNT(*) as count 
                FROM audit_logs {date_condition}
                GROUP BY entity_type 
                ORDER BY count DESC
            """
            entity_results = db_manager.execute_query(entity_query, tuple(params))
            stats['by_entity_type'] = [dict(row) for row in entity_results]
            
            return stats
            
        except Exception as e:
            logger.error(f"Get audit statistics failed: {str(e)}")
            return {}
    
    def cleanup_old_logs(self, days_to_keep: int = 365) -> int:
        """Clean up old audit logs (keep only specified days)"""
        try:
            cutoff_date = datetime.now().date().replace(year=datetime.now().year - (days_to_keep // 365))
            
            delete_query = "DELETE FROM audit_logs WHERE date(timestamp) < ?"
            affected_rows = db_manager.execute_update(delete_query, (cutoff_date,))
            
            logger.info(f"Cleaned up {affected_rows} old audit log entries")
            return affected_rows
            
        except Exception as e:
            logger.error(f"Audit log cleanup failed: {str(e)}")
            return 0

# Global audit logger instance
audit_logger = AuditLogger()