import base64
from datetime import datetime
from typing import Optional, Dict, Any, List, Tuple
from database.db_manager import db_manager
from database.models import BankingDetails
from security.encryption import encryption_manager
from security.validators import validator
from utils.audit_logger import audit_logger
from utils.helpers import mask_sensitive_data, format_account_number, format_ifsc_code
import logging

logger = logging.getLogger(__name__)

class BankingService:
    def __init__(self):
        self.master_password = "BMSIT_SECURE_2024"  # In production, from environment
        # Use fixed salt derived from master password for consistent key generation
        self.fixed_salt = b"BMSIT_BANKING_SALT_2024_SECURE_FIXED"
    
    def add_banking_details(self, teacher_id: str, banking_data: Dict[str, Any], 
                           added_by: str) -> Tuple[bool, Optional[int], str]:
        """Add banking details for teacher"""
        try:
            # Validate input data
            is_valid, errors = validator.validate_banking_data(banking_data)
            if not is_valid:
                return False, None, "; ".join(errors)
            
            # Check if teacher exists
            teacher_query = "SELECT teacher_id FROM teachers WHERE teacher_id = ? AND is_active = 1"
            teacher_result = db_manager.execute_query(teacher_query, (teacher_id,))
            if not teacher_result:
                return False, None, "Teacher not found or inactive"
            
            # Check if primary account already exists
            if banking_data.get('is_primary', True):
                existing_primary = self.get_primary_banking_details(teacher_id)
                if existing_primary:
                    # Unset existing primary
                    self._unset_primary_account(teacher_id)
            
            # Generate encryption key and IV using fixed salt
            key, _ = encryption_manager.generate_key(self.master_password, self.fixed_salt)
            iv = encryption_manager.generate_iv()
            iv_b64 = base64.b64encode(iv).decode('utf-8')
            
            # Encrypt all banking data
            encrypted_data = {}
            fields_to_encrypt = [
                'bank_name', 'branch', 'account_number', 'ifsc_code',
                'account_type', 'account_holder_name', 'micr_code', 'upi_id'
            ]
            
            for field in fields_to_encrypt:
                value = banking_data.get(field)
                if value:
                    encrypted_value, _ = encryption_manager.encrypt_data(str(value), key, iv)
                    encrypted_data[f'{field}_encrypted'] = encrypted_value
            
            # Insert banking details
            insert_query = """
                INSERT INTO banking_details (
                    teacher_id, bank_name_encrypted, branch_encrypted,
                    account_number_encrypted, ifsc_code_encrypted, account_type_encrypted,
                    account_holder_name_encrypted, micr_code_encrypted, upi_id_encrypted,
                    iv, is_primary, is_verified, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            params = (
                teacher_id,
                encrypted_data.get('bank_name_encrypted'),
                encrypted_data.get('branch_encrypted'),
                encrypted_data.get('account_number_encrypted'),
                encrypted_data.get('ifsc_code_encrypted'),
                encrypted_data.get('account_type_encrypted'),
                encrypted_data.get('account_holder_name_encrypted'),
                encrypted_data.get('micr_code_encrypted'),
                encrypted_data.get('upi_id_encrypted'),
                iv_b64,
                banking_data.get('is_primary', True),
                False,  # Initially unverified
                datetime.now()
            )
            
            banking_id = db_manager.execute_insert(insert_query, params)
            
            if banking_id:
                # Log audit trail
                audit_data = {
                    'banking_id': banking_id,
                    'teacher_id': teacher_id,
                    'bank_name': banking_data.get('bank_name', ''),
                    'ifsc_code': banking_data.get('ifsc_code', ''),
                    'is_primary': banking_data.get('is_primary', True)
                }
                
                audit_logger.log_action(
                    user_id=added_by,
                    user_type='ADMIN' if added_by != teacher_id else 'TEACHER',
                    action='ADD_BANKING_DETAILS',
                    entity_type='BANKING',
                    entity_id=str(banking_id),
                    new_value=audit_data
                )
                
                logger.info(f"Banking details added successfully for teacher: {teacher_id}")
                return True, banking_id, "Banking details added successfully"
            else:
                return False, None, "Failed to save banking details"
                
        except Exception as e:
            logger.error(f"Add banking details failed: {str(e)}")
            return False, None, f"Failed to add banking details: {str(e)}"
    
    def get_banking_details(self, teacher_id: str, banking_id: Optional[int] = None, for_own_view: bool = False) -> List[Dict[str, Any]]:
        """Get banking details for teacher"""
        try:
            if banking_id:
                query = """
                    SELECT * FROM banking_details 
                    WHERE teacher_id = ? AND id = ?
                    ORDER BY is_primary DESC, created_at DESC
                """
                params = (teacher_id, banking_id)
            else:
                query = """
                    SELECT * FROM banking_details 
                    WHERE teacher_id = ?
                    ORDER BY is_primary DESC, created_at DESC
                """
                params = (teacher_id,)
            
            results = db_manager.execute_query(query, params)
            banking_details = []
            
            for row in results:
                banking_data = dict(row)
                # Don't mask data when teacher is viewing their own banking details
                mask_data = not for_own_view
                decrypted_data = self._decrypt_banking_data(banking_data, mask_sensitive=mask_data)
                if decrypted_data:
                    banking_details.append(decrypted_data)
            
            return banking_details
            
        except Exception as e:
            logger.error(f"Get banking details failed: {str(e)}")
            return []
    
    def get_primary_banking_details(self, teacher_id: str) -> Optional[Dict[str, Any]]:
        """Get primary banking details for teacher"""
        try:
            query = """
                SELECT * FROM banking_details 
                WHERE teacher_id = ? AND is_primary = 1
                LIMIT 1
            """
            
            results = db_manager.execute_query(query, (teacher_id,))
            if results:
                banking_data = dict(results[0])
                return self._decrypt_banking_data(banking_data)
            
            return None
            
        except Exception as e:
            logger.error(f"Get primary banking details failed: {str(e)}")
            return None
    
    def update_banking_details(self, banking_id: int, update_data: Dict[str, Any], 
                             updated_by: str) -> Tuple[bool, str]:
        """Update banking details"""
        try:
            # Get current banking details
            current_query = "SELECT * FROM banking_details WHERE id = ?"
            current_result = db_manager.execute_query(current_query, (banking_id,))
            if not current_result:
                return False, "Banking details not found"
            
            current_banking = dict(current_result[0])
            teacher_id = current_banking['teacher_id']
            
            # Validate update data
            is_valid, errors = validator.validate_banking_data(update_data)
            if not is_valid:
                return False, "; ".join(errors)
            
            # Get current decrypted data for audit
            old_data = self._decrypt_banking_data(current_banking, mask_sensitive=False)
            
            # Handle primary account change
            if update_data.get('is_primary') and not current_banking.get('is_primary'):
                self._unset_primary_account(teacher_id)
            
            # Encrypt updated data using fixed salt
            key, _ = encryption_manager.generate_key(self.master_password, self.fixed_salt)
            iv = base64.b64decode(current_banking['iv'])
            
            updates = []
            params = []
            new_data = {}
            
            fields_to_encrypt = [
                'bank_name', 'branch', 'account_number', 'ifsc_code',
                'account_type', 'account_holder_name', 'micr_code', 'upi_id'
            ]
            
            for field in fields_to_encrypt:
                if field in update_data and update_data[field] is not None:
                    encrypted_value, _ = encryption_manager.encrypt_data(
                        str(update_data[field]), key, iv
                    )
                    updates.append(f"{field}_encrypted = ?")
                    params.append(encrypted_value)
                    new_data[field] = update_data[field]
            
            # Handle non-encrypted fields
            if 'is_primary' in update_data:
                updates.append("is_primary = ?")
                params.append(update_data['is_primary'])
                new_data['is_primary'] = update_data['is_primary']
            
            if not updates:
                return False, "No valid fields to update"
            
            # Add update timestamp
            updates.append("updated_at = ?")
            params.append(datetime.now())
            params.append(banking_id)
            
            # Execute update
            update_query = f"UPDATE banking_details SET {', '.join(updates)} WHERE id = ?"
            affected_rows = db_manager.execute_update(update_query, tuple(params))
            
            if affected_rows > 0:
                # Log audit trail
                audit_logger.log_action(
                    user_id=updated_by,
                    user_type='ADMIN' if updated_by != teacher_id else 'TEACHER',
                    action='UPDATE_BANKING_DETAILS',
                    entity_type='BANKING',
                    entity_id=str(banking_id),
                    old_value={'banking_id': banking_id, **old_data},
                    new_value={'banking_id': banking_id, **new_data}
                )
                
                return True, "Banking details updated successfully"
            else:
                return False, "Update failed"
                
        except Exception as e:
            logger.error(f"Update banking details failed: {str(e)}")
            return False, f"Update failed: {str(e)}"
    
    def verify_banking_details(self, banking_id: int, verified_by: str, 
                              remarks: str = None) -> Tuple[bool, str]:
        """Verify banking details - Admin only"""
        try:
            # Get banking details
            query = "SELECT * FROM banking_details WHERE id = ?"
            result = db_manager.execute_query(query, (banking_id,))
            if not result:
                return False, "Banking details not found"
            
            banking_data = dict(result[0])
            
            # Update verification status
            update_query = """
                UPDATE banking_details 
                SET is_verified = 1, verified_by = ?, verified_at = ?
                WHERE id = ?
            """
            
            affected_rows = db_manager.execute_update(
                update_query, 
                (verified_by, datetime.now(), banking_id)
            )
            
            if affected_rows > 0:
                # Log audit trail
                audit_logger.log_action(
                    user_id=verified_by,
                    user_type='ADMIN',
                    action='VERIFY_BANKING_DETAILS',
                    entity_type='BANKING',
                    entity_id=str(banking_id),
                    new_value={
                        'banking_id': banking_id,
                        'teacher_id': banking_data['teacher_id'],
                        'verified': True,
                        'remarks': remarks
                    }
                )
                
                return True, "Banking details verified successfully"
            else:
                return False, "Verification failed"
                
        except Exception as e:
            logger.error(f"Verify banking details failed: {str(e)}")
            return False, f"Verification failed: {str(e)}"
    
    def delete_banking_details(self, banking_id: int, deleted_by: str) -> Tuple[bool, str]:
        """Delete banking details"""
        try:
            # Get banking details for audit
            query = "SELECT * FROM banking_details WHERE id = ?"
            result = db_manager.execute_query(query, (banking_id,))
            if not result:
                return False, "Banking details not found"
            
            banking_data = dict(result[0])
            teacher_id = banking_data['teacher_id']
            
            # Don't allow deletion of primary account if it's the only one
            if banking_data.get('is_primary'):
                count_query = "SELECT COUNT(*) as count FROM banking_details WHERE teacher_id = ?"
                count_result = db_manager.execute_query(count_query, (teacher_id,))
                if count_result and count_result[0]['count'] == 1:
                    return False, "Cannot delete the only banking account"
            
            # Delete banking details
            delete_query = "DELETE FROM banking_details WHERE id = ?"
            affected_rows = db_manager.execute_update(delete_query, (banking_id,))
            
            if affected_rows > 0:
                # If deleted account was primary, make another account primary
                if banking_data.get('is_primary'):
                    self._set_next_primary_account(teacher_id)
                
                # Get decrypted data for audit
                decrypted_data = self._decrypt_banking_data(banking_data, mask_sensitive=False)
                
                # Log audit trail
                audit_logger.log_action(
                    user_id=deleted_by,
                    user_type='ADMIN' if deleted_by != teacher_id else 'TEACHER',
                    action='DELETE_BANKING_DETAILS',
                    entity_type='BANKING',
                    entity_id=str(banking_id),
                    old_value={'banking_id': banking_id, **decrypted_data}
                )
                
                return True, "Banking details deleted successfully"
            else:
                return False, "Deletion failed"
                
        except Exception as e:
            logger.error(f"Delete banking details failed: {str(e)}")
            return False, f"Deletion failed: {str(e)}"
    
    def set_primary_account(self, banking_id: int, teacher_id: str) -> Tuple[bool, str]:
        """Set banking account as primary"""
        try:
            # Verify account belongs to teacher
            verify_query = "SELECT id FROM banking_details WHERE id = ? AND teacher_id = ?"
            verify_result = db_manager.execute_query(verify_query, (banking_id, teacher_id))
            if not verify_result:
                return False, "Banking account not found"
            
            # Unset current primary
            self._unset_primary_account(teacher_id)
            
            # Set new primary
            update_query = "UPDATE banking_details SET is_primary = 1 WHERE id = ?"
            affected_rows = db_manager.execute_update(update_query, (banking_id,))
            
            if affected_rows > 0:
                return True, "Primary account updated successfully"
            else:
                return False, "Failed to set primary account"
                
        except Exception as e:
            logger.error(f"Set primary account failed: {str(e)}")
            return False, f"Set primary failed: {str(e)}"
    
    def get_all_banking_details_for_admin(self, filters: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """Get all banking details for admin view"""
        try:
            conditions = []
            params = []
            
            # Join with teachers table to get teacher info
            base_query = """
                SELECT bd.*, t.first_name, t.last_name, t.email, t.employee_code, t.department
                FROM banking_details bd
                JOIN teachers t ON bd.teacher_id = t.teacher_id
            """
            
            if filters:
                if filters.get('teacher_id'):
                    conditions.append("bd.teacher_id = ?")
                    params.append(filters['teacher_id'])
                
                if filters.get('verified'):
                    conditions.append("bd.is_verified = ?")
                    params.append(1 if filters['verified'] else 0)
                
                if filters.get('department'):
                    conditions.append("t.department = ?")
                    params.append(filters['department'])
            
            if conditions:
                query = f"{base_query} WHERE {' AND '.join(conditions)}"
            else:
                query = base_query
            
            query += " ORDER BY bd.created_at DESC"
            
            results = db_manager.execute_query(query, tuple(params))
            banking_list = []
            
            for row in results:
                banking_data = dict(row)
                decrypted_data = self._decrypt_banking_data(banking_data, mask_sensitive=True)
                if decrypted_data:
                    # Add teacher info
                    decrypted_data.update({
                        'teacher_name': f"{banking_data['first_name']} {banking_data['last_name']}",
                        'teacher_email': banking_data['email'],
                        'employee_code': banking_data['employee_code'],
                        'department': banking_data['department']
                    })
                    banking_list.append(decrypted_data)
            
            return banking_list
            
        except Exception as e:
            logger.error(f"Get all banking details for admin failed: {str(e)}")
            return []
    
    def get_banking_statistics(self) -> Dict[str, Any]:
        """Get banking statistics"""
        try:
            stats = {}
            
            # Total banking accounts
            total_query = "SELECT COUNT(*) as total FROM banking_details"
            total_result = db_manager.execute_query(total_query)
            stats['total_accounts'] = total_result[0]['total'] if total_result else 0
            
            # Verified accounts
            verified_query = "SELECT COUNT(*) as verified FROM banking_details WHERE is_verified = 1"
            verified_result = db_manager.execute_query(verified_query)
            stats['verified_accounts'] = verified_result[0]['verified'] if verified_result else 0
            
            # Unverified accounts
            stats['unverified_accounts'] = stats['total_accounts'] - stats['verified_accounts']
            
            # Teachers without banking details
            no_banking_query = """
                SELECT COUNT(*) as count
                FROM teachers t
                LEFT JOIN banking_details bd ON t.teacher_id = bd.teacher_id
                WHERE t.is_active = 1 AND bd.id IS NULL
            """
            no_banking_result = db_manager.execute_query(no_banking_query)
            stats['teachers_without_banking'] = no_banking_result[0]['count'] if no_banking_result else 0
            
            return stats
            
        except Exception as e:
            logger.error(f"Get banking statistics failed: {str(e)}")
            return {}
    
    def _decrypt_banking_data(self, banking_data: Dict[str, Any], 
                             mask_sensitive: bool = True) -> Optional[Dict[str, Any]]:
        """Decrypt banking data"""
        try:
            decrypted = banking_data.copy()
            
            # Get decryption key using fixed salt
            key, _ = encryption_manager.generate_key(self.master_password, self.fixed_salt)
            iv = base64.b64decode(banking_data['iv'])
            
            # Fields to decrypt
            encrypted_fields = [
                'bank_name', 'branch', 'account_number', 'ifsc_code',
                'account_type', 'account_holder_name', 'micr_code', 'upi_id'
            ]
            
            for field in encrypted_fields:
                encrypted_field = f"{field}_encrypted"
                if banking_data.get(encrypted_field):
                    try:
                        decrypted_value = encryption_manager.decrypt_data(
                            banking_data[encrypted_field], key, iv
                        )
                        
                        # Mask sensitive data if required
                        if mask_sensitive and field in ['account_number', 'micr_code']:
                            decrypted[field] = mask_sensitive_data(decrypted_value)
                        else:
                            decrypted[field] = decrypted_value
                            
                    except Exception as e:
                        logger.warning(f"Failed to decrypt {field}: {str(e)}")
                        decrypted[field] = "****"
                
                # Remove encrypted field from response
                decrypted.pop(encrypted_field, None)
            
            # Format display values
            if decrypted.get('account_number') and not mask_sensitive:
                decrypted['account_number_formatted'] = format_account_number(decrypted['account_number'])
            
            if decrypted.get('ifsc_code'):
                decrypted['ifsc_code_formatted'] = format_ifsc_code(decrypted['ifsc_code'])
            
            # Remove IV from response
            decrypted.pop('iv', None)
            
            return decrypted
            
        except Exception as e:
            logger.error(f"Banking data decryption failed: {str(e)}")
            return None
    
    def _unset_primary_account(self, teacher_id: str) -> None:
        """Unset primary account for teacher"""
        try:
            update_query = "UPDATE banking_details SET is_primary = 0 WHERE teacher_id = ? AND is_primary = 1"
            db_manager.execute_update(update_query, (teacher_id,))
        except Exception as e:
            logger.error(f"Unset primary account failed: {str(e)}")
    
    def _set_next_primary_account(self, teacher_id: str) -> None:
        """Set next available account as primary"""
        try:
            # Get first available account
            query = """
                SELECT id FROM banking_details 
                WHERE teacher_id = ? 
                ORDER BY created_at ASC 
                LIMIT 1
            """
            result = db_manager.execute_query(query, (teacher_id,))
            
            if result:
                banking_id = result[0]['id']
                update_query = "UPDATE banking_details SET is_primary = 1 WHERE id = ?"
                db_manager.execute_update(update_query, (banking_id,))
                
        except Exception as e:
            logger.error(f"Set next primary account failed: {str(e)}")

# Global service instance
banking_service = BankingService()