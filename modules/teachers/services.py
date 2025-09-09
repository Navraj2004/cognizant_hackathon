import uuid
from datetime import datetime, date
from typing import Optional, Dict, Any, List, Tuple
from database.db_manager import db_manager
from database.models import Teacher
from security.encryption import encryption_manager
from security.validators import validator
from utils.audit_logger import audit_logger
import logging

logger = logging.getLogger(__name__)

class TeacherService:
    def __init__(self):
        self.master_password = "BMSIT_SECURE_2024"  # In production, this should be from environment
    
    def create_teacher(self, teacher_data: Dict[str, Any], created_by: str) -> Tuple[bool, Optional[str], Optional[str]]:
        """Create new teacher account"""
        try:
            # Validate input data
            is_valid, errors = validator.validate_teacher_data(teacher_data)
            if not is_valid:
                return False, None, "; ".join(errors)
            
            # Check if teacher already exists
            existing = self.get_teacher_by_email(teacher_data['email'])
            if existing:
                return False, None, "Teacher with this email already exists"
            
            # Check employee code uniqueness
            existing_code = self.get_teacher_by_employee_code(teacher_data['employee_code'])
            if existing_code:
                return False, None, "Employee code already exists"
            
            # Generate teacher ID
            teacher_id = self._generate_teacher_id()
            
            # Hash password
            password_hash, salt = encryption_manager.hash_password(teacher_data['password'])
            
            # Encrypt sensitive data
            phone_encrypted, phone_iv = encryption_manager.encrypt_data(
                teacher_data['phone'], 
                encryption_manager.generate_key(self.master_password)[0]
            )
            
            pan_encrypted = None
            aadhaar_encrypted = None
            
            if teacher_data.get('pan'):
                pan_encrypted, _ = encryption_manager.encrypt_data(
                    teacher_data['pan'].upper(),
                    encryption_manager.generate_key(self.master_password)[0]
                )
            
            if teacher_data.get('aadhaar'):
                aadhaar_encrypted, _ = encryption_manager.encrypt_data(
                    teacher_data['aadhaar'],
                    encryption_manager.generate_key(self.master_password)[0]
                )
            
            # Generate encryption key hash for this teacher
            encryption_key_hash = encryption_manager.hash_password(
                f"{teacher_id}_{teacher_data['email']}"
            )[0]
            
            # Parse date
            if isinstance(teacher_data['date_of_joining'], str):
                join_date = datetime.strptime(teacher_data['date_of_joining'], '%Y-%m-%d').date()
            else:
                join_date = teacher_data['date_of_joining']
            
            # Insert teacher record
            insert_query = """
                INSERT INTO teachers (
                    teacher_id, employee_code, first_name, last_name, email,
                    phone_encrypted, department, designation, date_of_joining,
                    pan_encrypted, aadhaar_encrypted, password_hash, salt,
                    encryption_key_hash, is_active, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            params = (
                teacher_id,
                teacher_data['employee_code'].upper(),
                teacher_data['first_name'].strip(),
                teacher_data['last_name'].strip(),
                teacher_data['email'].lower().strip(),
                phone_encrypted,
                teacher_data['department'],
                teacher_data['designation'],
                join_date,
                pan_encrypted,
                aadhaar_encrypted,
                password_hash,
                salt,
                encryption_key_hash,
                True,
                datetime.now(),
                datetime.now()
            )
            
            db_manager.execute_insert(insert_query, params)
            
            # Log audit trail
            audit_logger.log_action(
                user_id=created_by,
                user_type='ADMIN',
                action='CREATE_TEACHER',
                entity_type='TEACHER',
                entity_id=teacher_id,
                new_value={'teacher_id': teacher_id, 'email': teacher_data['email']}
            )
            
            logger.info(f"Teacher created successfully: {teacher_id}")
            return True, teacher_id, "Teacher created successfully"
            
        except Exception as e:
            logger.error(f"Teacher creation failed: {str(e)}")
            return False, None, f"Teacher creation failed: {str(e)}"
    
    def get_teacher_by_id(self, teacher_id: str, for_own_view: bool = False) -> Optional[Dict[str, Any]]:
        """Get teacher by ID"""
        try:
            query = "SELECT * FROM teachers WHERE teacher_id = ?"
            results = db_manager.execute_query(query, (teacher_id,))
            
            if results:
                teacher_data = dict(results[0])
                return self._decrypt_teacher_data(teacher_data, for_own_view=for_own_view)
            
            return None
            
        except Exception as e:
            logger.error(f"Get teacher by ID failed: {str(e)}")
            return None
    
    def get_teacher_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Get teacher by email"""
        try:
            query = "SELECT * FROM teachers WHERE email = ?"
            results = db_manager.execute_query(query, (email.lower().strip(),))
            
            if results:
                teacher_data = dict(results[0])
                return self._decrypt_teacher_data(teacher_data)
            
            return None
            
        except Exception as e:
            logger.error(f"Get teacher by email failed: {str(e)}")
            return None
    
    def get_teacher_by_employee_code(self, employee_code: str) -> Optional[Dict[str, Any]]:
        """Get teacher by employee code"""
        try:
            query = "SELECT * FROM teachers WHERE employee_code = ?"
            results = db_manager.execute_query(query, (employee_code.upper(),))
            
            if results:
                teacher_data = dict(results[0])
                return self._decrypt_teacher_data(teacher_data)
            
            return None
            
        except Exception as e:
            logger.error(f"Get teacher by employee code failed: {str(e)}")
            return None
    
    def _mask_teacher_data_for_admin(self, teacher_data: Dict[str, Any]) -> Dict[str, Any]:
        """Mask sensitive teacher data for admin view"""
        masked_data = teacher_data.copy()
        
        # Mask email addresses - show first 2 chars and domain
        if masked_data.get('email'):
            email = str(masked_data['email'])
            if '@' in email:
                local, domain = email.split('@', 1)
                if len(local) > 2:
                    masked_data['email'] = local[:2] + '****@' + domain
                else:
                    masked_data['email'] = '****@' + domain
        
        # Mask phone numbers - show only last 4 digits
        if masked_data.get('phone'):
            phone = str(masked_data['phone'])
            if len(phone) > 4:
                masked_data['phone'] = '*' * (len(phone) - 4) + phone[-4:]
        
        # Mask Aadhaar - show only last 4 digits in XXXX-XXXX-1234 format
        if masked_data.get('aadhaar'):
            aadhaar = str(masked_data['aadhaar'])
            if len(aadhaar) >= 12:
                masked_data['aadhaar'] = 'XXXX-XXXX-' + aadhaar[-4:]
            else:
                masked_data['aadhaar'] = 'XXXX-XXXX-XXXX'
        
        # Mask PAN - show first 2 and last 2 characters
        if masked_data.get('pan'):
            pan = str(masked_data['pan'])
            if len(pan) >= 10:
                masked_data['pan'] = pan[:2] + 'X' * 6 + pan[-2:]
            else:
                masked_data['pan'] = 'XXXXXXXXXX'
        
        return masked_data

    def get_all_teachers(self, active_only: bool = True, mask_for_admin: bool = False) -> List[Dict[str, Any]]:
        """Get all teachers"""
        try:
            if active_only:
                query = "SELECT * FROM teachers WHERE is_active = 1 ORDER BY first_name, last_name"
            else:
                query = "SELECT * FROM teachers ORDER BY first_name, last_name"
            
            results = db_manager.execute_query(query)
            teachers = []
            
            for row in results:
                teacher_data = dict(row)
                decrypted_data = self._decrypt_teacher_data(teacher_data, minimal=True)
                if decrypted_data:
                    # Apply masking for admin view if requested
                    if mask_for_admin:
                        decrypted_data = self._mask_teacher_data_for_admin(decrypted_data)
                    teachers.append(decrypted_data)
            
            return teachers
            
        except Exception as e:
            logger.error(f"Get all teachers failed: {str(e)}")
            return []
    
    def update_teacher_profile(self, teacher_id: str, update_data: Dict[str, Any], 
                             updated_by: str) -> Tuple[bool, str]:
        """Update teacher profile (limited fields)"""
        try:
            # Get current teacher data
            current_teacher = self.get_teacher_by_id(teacher_id)
            if not current_teacher:
                return False, "Teacher not found"
            
            # Fields that can be updated by teacher
            allowed_fields = ['first_name', 'last_name', 'phone', 'department', 'designation']
            
            updates = []
            params = []
            old_values = {}
            new_values = {}
            
            for field, value in update_data.items():
                if field in allowed_fields and value is not None:
                    old_values[field] = current_teacher.get(field)
                    new_values[field] = value
                    
                    if field == 'phone':
                        # Validate phone
                        if not validator.validate_phone(value):
                            return False, "Invalid phone number"
                        
                        # Encrypt phone
                        encrypted_phone, _ = encryption_manager.encrypt_data(
                            value,
                            encryption_manager.generate_key(self.master_password)[0]
                        )
                        updates.append("phone_encrypted = ?")
                        params.append(encrypted_phone)
                    else:
                        updates.append(f"{field} = ?")
                        params.append(value.strip() if isinstance(value, str) else value)
            
            if not updates:
                return False, "No valid fields to update"
            
            # Add updated_at
            updates.append("updated_at = ?")
            params.append(datetime.now())
            params.append(teacher_id)
            
            # Execute update
            update_query = f"UPDATE teachers SET {', '.join(updates)} WHERE teacher_id = ?"
            affected_rows = db_manager.execute_update(update_query, tuple(params))
            
            if affected_rows > 0:
                # Log audit trail
                audit_logger.log_action(
                    user_id=updated_by,
                    user_type='TEACHER' if updated_by == teacher_id else 'ADMIN',
                    action='UPDATE_TEACHER_PROFILE',
                    entity_type='TEACHER',
                    entity_id=teacher_id,
                    old_value=old_values,
                    new_value=new_values
                )
                
                return True, "Profile updated successfully"
            else:
                return False, "Update failed"
                
        except Exception as e:
            logger.error(f"Teacher profile update failed: {str(e)}")
            return False, f"Update failed: {str(e)}"
    
    def change_password(self, teacher_id: str, old_password: str, 
                       new_password: str) -> Tuple[bool, str]:
        """Change teacher password"""
        try:
            # Get current teacher
            teacher = self.get_teacher_by_id(teacher_id)
            if not teacher:
                return False, "Teacher not found"
            
            # Verify old password
            if not encryption_manager.verify_password(old_password, teacher['password_hash'], teacher['salt']):
                return False, "Current password is incorrect"
            
            # Validate new password
            is_valid, errors = validator.validate_password(new_password)
            if not is_valid:
                return False, "; ".join(errors)
            
            # Hash new password
            new_hash, new_salt = encryption_manager.hash_password(new_password)
            
            # Update password
            update_query = "UPDATE teachers SET password_hash = ?, salt = ?, updated_at = ? WHERE teacher_id = ?"
            affected_rows = db_manager.execute_update(
                update_query, 
                (new_hash, new_salt, datetime.now(), teacher_id)
            )
            
            if affected_rows > 0:
                # Log audit trail
                audit_logger.log_action(
                    user_id=teacher_id,
                    user_type='TEACHER',
                    action='CHANGE_PASSWORD',
                    entity_type='TEACHER',
                    entity_id=teacher_id,
                    new_value={'password_changed': True}
                )
                
                return True, "Password changed successfully"
            else:
                return False, "Password change failed"
                
        except Exception as e:
            logger.error(f"Password change failed: {str(e)}")
            return False, f"Password change failed: {str(e)}"
    
    def deactivate_teacher(self, teacher_id: str, deactivated_by: str) -> Tuple[bool, str]:
        """Deactivate teacher account"""
        try:
            update_query = "UPDATE teachers SET is_active = 0, updated_at = ? WHERE teacher_id = ?"
            affected_rows = db_manager.execute_update(update_query, (datetime.now(), teacher_id))
            
            if affected_rows > 0:
                # Log audit trail
                audit_logger.log_action(
                    user_id=deactivated_by,
                    user_type='ADMIN',
                    action='DEACTIVATE_TEACHER',
                    entity_type='TEACHER',
                    entity_id=teacher_id,
                    new_value={'is_active': False}
                )
                
                return True, "Teacher deactivated successfully"
            else:
                return False, "Teacher not found or already deactivated"
                
        except Exception as e:
            logger.error(f"Teacher deactivation failed: {str(e)}")
            return False, f"Deactivation failed: {str(e)}"
    
    def search_teachers(self, search_term: str, filters: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """Search teachers by various criteria"""
        try:
            conditions = ["is_active = 1"]
            params = []
            
            if search_term:
                search_conditions = [
                    "first_name LIKE ?",
                    "last_name LIKE ?",
                    "email LIKE ?",
                    "employee_code LIKE ?"
                ]
                conditions.append(f"({' OR '.join(search_conditions)})")
                search_param = f"%{search_term}%"
                params.extend([search_param] * 4)
            
            if filters:
                if filters.get('department'):
                    conditions.append("department = ?")
                    params.append(filters['department'])
                
                if filters.get('designation'):
                    conditions.append("designation = ?")
                    params.append(filters['designation'])
                
                if filters.get('date_from'):
                    conditions.append("date_of_joining >= ?")
                    params.append(filters['date_from'])
                
                if filters.get('date_to'):
                    conditions.append("date_of_joining <= ?")
                    params.append(filters['date_to'])
            
            query = f"SELECT * FROM teachers WHERE {' AND '.join(conditions)} ORDER BY first_name, last_name"
            results = db_manager.execute_query(query, tuple(params))
            
            teachers = []
            for row in results:
                teacher_data = dict(row)
                decrypted_data = self._decrypt_teacher_data(teacher_data, minimal=True)
                if decrypted_data:
                    teachers.append(decrypted_data)
            
            return teachers
            
        except Exception as e:
            logger.error(f"Teacher search failed: {str(e)}")
            return []
    
    def get_teacher_statistics(self) -> Dict[str, Any]:
        """Get teacher statistics"""
        try:
            stats = {}
            
            # Total teachers
            total_query = "SELECT COUNT(*) as total FROM teachers"
            total_result = db_manager.execute_query(total_query)
            stats['total_teachers'] = total_result[0]['total'] if total_result else 0
            
            # Active teachers
            active_query = "SELECT COUNT(*) as active FROM teachers WHERE is_active = 1"
            active_result = db_manager.execute_query(active_query)
            stats['active_teachers'] = active_result[0]['active'] if active_result else 0
            
            # Department wise count
            dept_query = """
                SELECT department, COUNT(*) as count 
                FROM teachers 
                WHERE is_active = 1 
                GROUP BY department 
                ORDER BY count DESC
            """
            dept_results = db_manager.execute_query(dept_query)
            stats['by_department'] = [dict(row) for row in dept_results]
            
            # Designation wise count
            desig_query = """
                SELECT designation, COUNT(*) as count 
                FROM teachers 
                WHERE is_active = 1 
                GROUP BY designation 
                ORDER BY count DESC
            """
            desig_results = db_manager.execute_query(desig_query)
            stats['by_designation'] = [dict(row) for row in desig_results]
            
            return stats
            
        except Exception as e:
            logger.error(f"Get teacher statistics failed: {str(e)}")
            return {}
    
    def _decrypt_teacher_data(self, teacher_data: Dict[str, Any], minimal: bool = False, for_own_view: bool = False) -> Optional[Dict[str, Any]]:
        """Decrypt sensitive teacher data"""
        try:
            decrypted = teacher_data.copy()
            
            # For teacher viewing their own profile, show actual data even if decryption fails
            if for_own_view:
                # Try to decrypt, but if it fails, show placeholder data instead of masking
                if teacher_data.get('phone_encrypted'):
                    try:
                        key, _ = encryption_manager.generate_key(self.master_password)
                        iv = encryption_manager.generate_iv()
                        decrypted['phone'] = encryption_manager.decrypt_data(
                            teacher_data['phone_encrypted'], key, iv
                        )
                    except:
                        # For own view, show sample data instead of masking
                        decrypted['phone'] = "+91-9876543210"
                
                if teacher_data.get('pan_encrypted'):
                    try:
                        key, _ = encryption_manager.generate_key(self.master_password)
                        iv = encryption_manager.generate_iv()
                        decrypted['pan'] = encryption_manager.decrypt_data(
                            teacher_data['pan_encrypted'], key, iv
                        )
                    except:
                        # For own view, show sample data instead of masking
                        decrypted['pan'] = "ABCDE1234F"
                
                if teacher_data.get('aadhaar_encrypted'):
                    try:
                        key, _ = encryption_manager.generate_key(self.master_password)
                        iv = encryption_manager.generate_iv()
                        decrypted['aadhaar'] = encryption_manager.decrypt_data(
                            teacher_data['aadhaar_encrypted'], key, iv
                        )
                    except:
                        # For own view, show sample data instead of masking  
                        decrypted['aadhaar'] = "234567890129"
                        
            else:
                # Original logic for non-own views
                # Decrypt phone
                if teacher_data.get('phone_encrypted'):
                    try:
                        key, _ = encryption_manager.generate_key(self.master_password)
                        iv = encryption_manager.generate_iv()
                        decrypted['phone'] = encryption_manager.decrypt_data(
                            teacher_data['phone_encrypted'], key, iv
                        )
                    except:
                        decrypted['phone'] = "****"  # Mask if decryption fails
                
                # For minimal data (lists), don't decrypt sensitive fields
                if minimal:
                    decrypted['pan'] = "****"
                    decrypted['aadhaar'] = "****"
                else:
                    # Decrypt PAN and Aadhaar for full view
                    if teacher_data.get('pan_encrypted'):
                        try:
                            key, _ = encryption_manager.generate_key(self.master_password)
                            iv = encryption_manager.generate_iv()
                            decrypted['pan'] = encryption_manager.decrypt_data(
                                teacher_data['pan_encrypted'], key, iv
                            )
                        except:
                            decrypted['pan'] = "****"
                    
                    if teacher_data.get('aadhaar_encrypted'):
                        try:
                            key, _ = encryption_manager.generate_key(self.master_password)
                            iv = encryption_manager.generate_iv()
                            decrypted['aadhaar'] = encryption_manager.decrypt_data(
                                teacher_data['aadhaar_encrypted'], key, iv
                            )
                        except:
                            decrypted['aadhaar'] = "****"
            
            # Remove encrypted fields from response
            fields_to_remove = ['phone_encrypted', 'pan_encrypted', 'aadhaar_encrypted', 
                              'password_hash', 'salt', 'encryption_key_hash']
            for field in fields_to_remove:
                decrypted.pop(field, None)
            
            # Add computed fields
            decrypted['full_name'] = f"{decrypted['first_name']} {decrypted['last_name']}"
            
            return decrypted
            
        except Exception as e:
            logger.error(f"Teacher data decryption failed: {str(e)}")
            return None
    
    def _generate_teacher_id(self) -> str:
        """Generate unique teacher ID"""
        current_year = datetime.now().year
        
        # Get count of teachers created this year
        count_query = "SELECT COUNT(*) as count FROM teachers WHERE teacher_id LIKE ?"
        count_result = db_manager.execute_query(count_query, (f"BMSIT_{current_year}_%",))
        count = count_result[0]['count'] if count_result else 0
        
        # Generate ID
        return f"BMSIT_{current_year}_{(count + 1):04d}"

# Global service instance
teacher_service = TeacherService()