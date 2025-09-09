import base64
from datetime import datetime, date
from typing import Optional, Dict, Any, List, Tuple
from decimal import Decimal
from database.db_manager import db_manager
from database.models import SalaryStructure, SalaryTransaction
from security.encryption import encryption_manager
from utils.audit_logger import audit_logger
from utils.helpers import format_currency, get_financial_year, generate_reference_number
from utils.constants import PaymentMode, PaymentStatus
import logging

logger = logging.getLogger(__name__)

class SalaryService:
    def __init__(self):
        self.master_password = "BMSIT_SECURE_2024"
        # Use fixed salt for consistent key generation
        self.fixed_salt = b"BMSIT_SALARY_SALT_2024_SECURE_FIXED"
    
    def create_salary_structure(self, salary_data: Dict[str, Any], created_by: str) -> Tuple[bool, Optional[int], str]:
        """Create salary structure for teacher"""
        try:
            # Validate required fields
            required_fields = ['teacher_id', 'basic_salary', 'net_salary', 'effective_from']
            for field in required_fields:
                if salary_data.get(field) is None:
                    return False, None, f"{field} is required"
            
            # Validate teacher exists
            teacher_query = "SELECT teacher_id FROM teachers WHERE teacher_id = ? AND is_active = 1"
            teacher_result = db_manager.execute_query(teacher_query, (salary_data['teacher_id'],))
            if not teacher_result:
                return False, None, "Teacher not found or inactive"
            
            # Calculate gross salary and validate
            basic_salary = Decimal(str(salary_data['basic_salary']))
            hra = Decimal(str(salary_data.get('hra', 0)))
            da = Decimal(str(salary_data.get('da', 0)))
            ta = Decimal(str(salary_data.get('ta', 0)))
            special_allowance = Decimal(str(salary_data.get('special_allowance', 0)))
            
            # Deductions
            pf_contribution = Decimal(str(salary_data.get('pf_contribution', 0)))
            professional_tax = Decimal(str(salary_data.get('professional_tax', 0)))
            tds = Decimal(str(salary_data.get('tds', 0)))
            
            # Calculate net salary
            gross_salary = basic_salary + hra + da + ta + special_allowance
            total_deductions = pf_contribution + professional_tax + tds
            calculated_net = gross_salary - total_deductions
            
            provided_net = Decimal(str(salary_data['net_salary']))
            if abs(calculated_net - provided_net) > Decimal('0.01'):
                return False, None, f"Net salary mismatch. Calculated: {calculated_net}, Provided: {provided_net}"
            
            # Parse dates
            if isinstance(salary_data['effective_from'], str):
                effective_from = datetime.strptime(salary_data['effective_from'], '%Y-%m-%d').date()
            else:
                effective_from = salary_data['effective_from']
            
            effective_to = None
            if salary_data.get('effective_to'):
                if isinstance(salary_data['effective_to'], str):
                    effective_to = datetime.strptime(salary_data['effective_to'], '%Y-%m-%d').date()
                else:
                    effective_to = salary_data['effective_to']
            
            # Check for overlapping salary structures
            overlap_query = """
                SELECT id FROM salary_structure 
                WHERE teacher_id = ? AND (
                    (effective_from <= ? AND (effective_to IS NULL OR effective_to >= ?)) OR
                    (effective_from <= ? AND (effective_to IS NULL OR effective_to >= ?))
                )
            """
            overlap_params = (
                salary_data['teacher_id'], effective_from, effective_from,
                effective_to or date(9999, 12, 31), effective_to or date(9999, 12, 31)
            )
            overlap_result = db_manager.execute_query(overlap_query, overlap_params)
            if overlap_result:
                return False, None, "Salary structure overlaps with existing structure"
            
            # Insert salary structure
            insert_query = """
                INSERT INTO salary_structure (
                    teacher_id, basic_salary, hra, da, ta, special_allowance,
                    pf_contribution, professional_tax, tds, net_salary,
                    effective_from, effective_to, created_by, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            params = (
                salary_data['teacher_id'],
                float(basic_salary),
                float(hra),
                float(da),
                float(ta),
                float(special_allowance),
                float(pf_contribution),
                float(professional_tax),
                float(tds),
                float(provided_net),
                effective_from,
                effective_to,
                created_by,
                datetime.now()
            )
            
            salary_id = db_manager.execute_insert(insert_query, params)
            
            if salary_id:
                # Log audit trail
                audit_logger.log_action(
                    user_id=created_by,
                    user_type='ADMIN',
                    action='CREATE_SALARY_STRUCTURE',
                    entity_type='SALARY',
                    entity_id=str(salary_id),
                    new_value={
                        'salary_id': salary_id,
                        'teacher_id': salary_data['teacher_id'],
                        'basic_salary': float(basic_salary),
                        'net_salary': float(provided_net),
                        'effective_from': effective_from.isoformat()
                    }
                )
                
                logger.info(f"Salary structure created successfully: {salary_id}")
                return True, salary_id, "Salary structure created successfully"
            else:
                return False, None, "Failed to create salary structure"
                
        except Exception as e:
            logger.error(f"Create salary structure failed: {str(e)}")
            return False, None, f"Failed to create salary structure: {str(e)}"
    
    def get_salary_structure(self, teacher_id: str, effective_date: date = None) -> Optional[Dict[str, Any]]:
        """Get current salary structure for teacher based on department/designation"""
        try:
            if effective_date is None:
                effective_date = date.today()
            
            # First get teacher's department and designation
            teacher_query = """
                SELECT department, designation 
                FROM teachers 
                WHERE teacher_id = ?
            """
            teacher_result = db_manager.execute_query(teacher_query, (teacher_id,))
            
            if not teacher_result:
                logger.warning(f"Teacher not found: {teacher_id}")
                return None
            
            teacher = teacher_result[0]
            
            # Now get the salary grade for this department/designation
            query = """
                SELECT * FROM salary_grades
                WHERE department = ? AND designation = ?
                AND effective_from <= ?
                AND (effective_to IS NULL OR effective_to >= ?)
                ORDER BY effective_from DESC
                LIMIT 1
            """
            
            results = db_manager.execute_query(query, (
                teacher['department'], 
                teacher['designation'], 
                effective_date, 
                effective_date
            ))
            
            if results:
                salary_data = dict(results[0])
                # Add calculated fields
                salary_data['gross_salary'] = (
                    salary_data['basic_salary'] + salary_data['hra'] + 
                    salary_data['da'] + salary_data['ta'] + salary_data['special_allowance']
                )
                salary_data['total_deductions'] = (
                    salary_data['pf_contribution'] + salary_data['professional_tax'] + salary_data['tds']
                )
                return salary_data
            
            return None
            
        except Exception as e:
            logger.error(f"Get salary structure failed: {str(e)}")
            return None
    
    def get_salary_history(self, teacher_id: str) -> List[Dict[str, Any]]:
        """Get salary structure history for teacher"""
        try:
            query = """
                SELECT sg.*, tsa.effective_from as assignment_effective_from, tsa.effective_to as assignment_effective_to
                FROM teacher_salary_assignments tsa
                JOIN salary_grades sg ON tsa.salary_grade_id = sg.id
                WHERE tsa.teacher_id = ?
                ORDER BY tsa.effective_from DESC
            """
            
            results = db_manager.execute_query(query, (teacher_id,))
            salary_history = []
            
            for row in results:
                salary_data = dict(row)
                # Add calculated fields
                salary_data['gross_salary'] = (
                    salary_data['basic_salary'] + salary_data['hra'] + 
                    salary_data['da'] + salary_data['ta'] + salary_data['special_allowance']
                )
                salary_data['total_deductions'] = (
                    salary_data['pf_contribution'] + salary_data['professional_tax'] + salary_data['tds']
                )
                salary_history.append(salary_data)
            
            return salary_history
            
        except Exception as e:
            logger.error(f"Get salary history failed: {str(e)}")
            return []
    
    def process_monthly_salary(self, teacher_id: str, month: int, year: int, 
                             processed_by: str, payment_mode: str = 'NEFT') -> Tuple[bool, Optional[str], str]:
        """Process monthly salary for teacher"""
        try:
            # Validate month and year
            if not (1 <= month <= 12):
                return False, None, "Invalid month"
            
            if not (2020 <= year <= datetime.now().year + 1):
                return False, None, "Invalid year"
            
            # Check if salary already processed for this month
            existing_query = """
                SELECT transaction_id FROM salary_transactions
                WHERE teacher_id = ? AND salary_month = ? AND salary_year = ?
                AND payment_status IN ('SUCCESS', 'PROCESSING')
            """
            existing_result = db_manager.execute_query(existing_query, (teacher_id, month, year))
            if existing_result:
                return False, None, "Salary already processed for this month"
            
            # Get current salary structure
            salary_structure = self.get_salary_structure(teacher_id, date(year, month, 1))
            if not salary_structure:
                return False, None, "No salary structure found for teacher"
            
            # Get teacher banking details
            from modules.banking.services import banking_service
            banking_details = banking_service.get_primary_banking_details(teacher_id)
            if not banking_details or not banking_details.get('is_verified'):
                return False, None, "No verified banking details found"
            
            # Generate transaction ID
            transaction_id = encryption_manager.generate_transaction_id(year, month)
            
            # Encrypt transaction reference (would be from bank API in real scenario)
            transaction_ref = f"BMSIT{transaction_id}_{datetime.now().strftime('%Y%m%d')}"
            key, _ = encryption_manager.generate_key(self.master_password, self.fixed_salt)
            iv = encryption_manager.generate_iv()
            encrypted_ref, _ = encryption_manager.encrypt_data(transaction_ref, key, iv)
            
            # Insert salary transaction
            insert_query = """
                INSERT INTO salary_transactions (
                    transaction_id, teacher_id, salary_month, salary_year,
                    gross_amount, net_amount, payment_mode, transaction_ref_encrypted,
                    payment_status, initiated_by, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            params = (
                transaction_id,
                teacher_id,
                month,
                year,
                salary_structure['gross_salary'],
                salary_structure['net_salary'],
                payment_mode,
                encrypted_ref,
                PaymentStatus.PROCESSING.value,
                processed_by,
                datetime.now()
            )
            
            db_manager.execute_insert(insert_query, params)
            
            # In a real system, this would integrate with banking APIs
            # For now, we'll simulate successful processing
            success = self._simulate_payment_processing(transaction_id)
            
            if success:
                # Update transaction status
                update_query = """
                    UPDATE salary_transactions 
                    SET payment_status = ?, processed_at = ?, payment_date = ?
                    WHERE transaction_id = ?
                """
                db_manager.execute_update(update_query, (
                    PaymentStatus.SUCCESS.value, 
                    datetime.now(), 
                    date.today(),
                    transaction_id
                ))
                
                status_message = "Salary processed and credited successfully"
            else:
                # Update transaction status
                update_query = """
                    UPDATE salary_transactions 
                    SET payment_status = ?, processed_at = ?
                    WHERE transaction_id = ?
                """
                db_manager.execute_update(update_query, (
                    PaymentStatus.FAILED.value,
                    datetime.now(),
                    transaction_id
                ))
                
                status_message = "Salary processing failed"
            
            # Log audit trail
            audit_logger.log_action(
                user_id=processed_by,
                user_type='ADMIN',
                action='PROCESS_SALARY',
                entity_type='SALARY',
                entity_id=transaction_id,
                new_value={
                    'transaction_id': transaction_id,
                    'teacher_id': teacher_id,
                    'month': month,
                    'year': year,
                    'amount': salary_structure['net_salary'],
                    'status': PaymentStatus.SUCCESS.value if success else PaymentStatus.FAILED.value
                }
            )
            
            logger.info(f"Salary processing completed: {transaction_id}")
            return success, transaction_id, status_message
            
        except Exception as e:
            logger.error(f"Process monthly salary failed: {str(e)}")
            return False, None, f"Salary processing failed: {str(e)}"
    
    def get_salary_transactions(self, teacher_id: str = None, month: int = None, 
                              year: int = None, status: str = None) -> List[Dict[str, Any]]:
        """Get salary transactions with optional filters"""
        try:
            conditions = []
            params = []
            
            if teacher_id:
                conditions.append("st.teacher_id = ?")
                params.append(teacher_id)
            
            if month:
                conditions.append("salary_month = ?")
                params.append(month)
            
            if year:
                conditions.append("salary_year = ?")
                params.append(year)
            
            if status:
                conditions.append("payment_status = ?")
                params.append(status)
            
            where_clause = f" WHERE {' AND '.join(conditions)}" if conditions else ""
            
            query = f"""
                SELECT st.*, t.first_name, t.last_name, t.employee_code, t.department
                FROM salary_transactions st
                JOIN teachers t ON st.teacher_id = t.teacher_id
                {where_clause}
                ORDER BY st.created_at DESC
            """
            
            results = db_manager.execute_query(query, tuple(params))
            transactions = []
            
            for row in results:
                transaction_data = dict(row)
                # Add teacher info
                transaction_data['teacher_name'] = f"{transaction_data['first_name']} {transaction_data['last_name']}"
                # Format amounts
                transaction_data['gross_amount_formatted'] = format_currency(transaction_data['gross_amount'])
                transaction_data['net_amount_formatted'] = format_currency(transaction_data['net_amount'])
                
                # Decrypt transaction reference if needed
                if transaction_data.get('transaction_ref_encrypted'):
                    try:
                        key, _ = encryption_manager.generate_key(self.master_password, self.fixed_salt)
                        iv = encryption_manager.generate_iv()  # In real scenario, IV would be stored
                        decrypted_ref = encryption_manager.decrypt_data(
                            transaction_data['transaction_ref_encrypted'], key, iv
                        )
                        transaction_data['transaction_ref'] = decrypted_ref
                    except:
                        transaction_data['transaction_ref'] = "****"
                
                # Remove binary fields that can't be JSON serialized
                transaction_data.pop('transaction_ref_encrypted', None)
                
                transactions.append(transaction_data)
            
            return transactions
            
        except Exception as e:
            logger.error(f"Get salary transactions failed: {str(e)}")
            return []
    
    def get_salary_summary(self, teacher_id: str, year: int = None) -> Dict[str, Any]:
        """Get salary summary for teacher"""
        try:
            if year is None:
                year = datetime.now().year
            
            query = """
                SELECT salary_month, salary_year, gross_amount, net_amount, 
                       payment_status, payment_date
                FROM salary_transactions
                WHERE teacher_id = ? AND salary_year = ?
                ORDER BY salary_month
            """
            
            results = db_manager.execute_query(query, (teacher_id, year))
            
            summary = {
                'teacher_id': teacher_id,
                'year': year,
                'months': [],
                'total_gross': 0,
                'total_net': 0,
                'paid_months': 0,
                'pending_months': 0
            }
            
            for row in results:
                month_data = dict(row)
                month_data['gross_amount_formatted'] = format_currency(month_data['gross_amount'])
                month_data['net_amount_formatted'] = format_currency(month_data['net_amount'])
                summary['months'].append(month_data)
                
                summary['total_gross'] += month_data['gross_amount']
                summary['total_net'] += month_data['net_amount']
                
                if month_data['payment_status'] == 'SUCCESS':
                    summary['paid_months'] += 1
                else:
                    summary['pending_months'] += 1
            
            # Format totals
            summary['total_gross_formatted'] = format_currency(summary['total_gross'])
            summary['total_net_formatted'] = format_currency(summary['total_net'])
            
            return summary
            
        except Exception as e:
            logger.error(f"Get salary summary failed: {str(e)}")
            return {}
    
    def bulk_process_salaries(self, teacher_ids: List[str], month: int, year: int,
                            processed_by: str, payment_mode: str = 'NEFT') -> Dict[str, Any]:
        """Process salaries for multiple teachers"""
        try:
            results = []
            successful = 0
            failed = 0
            
            for teacher_id in teacher_ids:
                try:
                    success, transaction_id, message = self.process_monthly_salary(
                        teacher_id, month, year, processed_by, payment_mode
                    )
                    
                    results.append({
                        'teacher_id': teacher_id,
                        'transaction_id': transaction_id,
                        'success': success,
                        'message': message
                    })
                    
                    if success:
                        successful += 1
                    else:
                        failed += 1
                        
                except Exception as e:
                    results.append({
                        'teacher_id': teacher_id,
                        'transaction_id': None,
                        'success': False,
                        'message': str(e)
                    })
                    failed += 1
            
            # Log bulk processing
            audit_logger.log_action(
                user_id=processed_by,
                user_type='ADMIN',
                action='BULK_PROCESS_SALARY',
                entity_type='SALARY',
                new_value={
                    'month': month,
                    'year': year,
                    'total_teachers': len(teacher_ids),
                    'successful': successful,
                    'failed': failed
                }
            )
            
            return {
                'results': results,
                'total_processed': len(teacher_ids),
                'successful': successful,
                'failed': failed
            }
            
        except Exception as e:
            logger.error(f"Bulk process salaries failed: {str(e)}")
            return {
                'results': [],
                'total_processed': 0,
                'successful': 0,
                'failed': len(teacher_ids),
                'error': str(e)
            }
    
    def get_salary_statistics(self, month: int = None, year: int = None) -> Dict[str, Any]:
        """Get salary processing statistics"""
        try:
            stats = {}
            
            # Base conditions for month/year filter
            conditions = []
            params = []
            
            if month:
                conditions.append("salary_month = ?")
                params.append(month)
            
            if year:
                conditions.append("salary_year = ?")
                params.append(year)
            
            where_clause = f" WHERE {' AND '.join(conditions)}" if conditions else ""
            
            # Total statistics
            total_query = f"""
                SELECT COUNT(*) as total_transactions,
                       SUM(CASE WHEN payment_status = 'SUCCESS' THEN 1 ELSE 0 END) as successful,
                       SUM(CASE WHEN payment_status = 'PENDING' THEN 1 ELSE 0 END) as pending,
                       SUM(CASE WHEN payment_status = 'PROCESSING' THEN 1 ELSE 0 END) as processing,
                       SUM(CASE WHEN payment_status = 'FAILED' THEN 1 ELSE 0 END) as failed,
                       SUM(CASE WHEN payment_status = 'SUCCESS' THEN gross_amount ELSE 0 END) as total_gross,
                       SUM(CASE WHEN payment_status = 'SUCCESS' THEN net_amount ELSE 0 END) as total_net,
                       AVG(CASE WHEN payment_status = 'SUCCESS' THEN net_amount ELSE NULL END) as avg_net
                FROM salary_transactions{where_clause}
            """
            
            total_result = db_manager.execute_query(total_query, tuple(params))
            if total_result:
                row = dict(total_result[0])
                stats.update(row)
                
                # Format currency amounts
                if stats.get('total_gross'):
                    stats['total_gross_formatted'] = format_currency(stats['total_gross'])
                if stats.get('total_net'):
                    stats['total_net_formatted'] = format_currency(stats['total_net'])
                if stats.get('avg_net'):
                    stats['avg_net_formatted'] = format_currency(stats['avg_net'])
            
            # Department-wise statistics
            dept_query = f"""
                SELECT t.department, 
                       COUNT(st.transaction_id) as transaction_count,
                       SUM(CASE WHEN st.payment_status = 'SUCCESS' THEN st.net_amount ELSE 0 END) as total_paid
                FROM salary_transactions st
                JOIN teachers t ON st.teacher_id = t.teacher_id
                {where_clause}
                GROUP BY t.department
                ORDER BY total_paid DESC
            """
            
            dept_result = db_manager.execute_query(dept_query, tuple(params))
            stats['department_wise'] = [dict(row) for row in dept_result]
            
            # Monthly trends (last 12 months)
            trend_query = """
                SELECT salary_year, salary_month,
                       COUNT(*) as transaction_count,
                       SUM(CASE WHEN payment_status = 'SUCCESS' THEN net_amount ELSE 0 END) as total_amount
                FROM salary_transactions
                GROUP BY salary_year, salary_month
                ORDER BY salary_year DESC, salary_month DESC
                LIMIT 12
            """
            
            trend_result = db_manager.execute_query(trend_query)
            stats['monthly_trends'] = [dict(row) for row in trend_result]
            
            return stats
            
        except Exception as e:
            logger.error(f"Get salary statistics failed: {str(e)}")
            return {}
    
    def get_all_salary_grades(self, filters: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """Get all salary grades with optional filters"""
        try:
            conditions = []
            params = []
            
            # Base query for salary grades
            base_query = """
                SELECT sg.*, 
                    COUNT(DISTINCT tsa.teacher_id) as assigned_teachers_count
                FROM salary_grades sg
                LEFT JOIN teacher_salary_assignments tsa ON sg.id = tsa.salary_grade_id 
                    AND tsa.is_active = 1
            """
            
            if filters:
                if filters.get('department'):
                    conditions.append("sg.department = ?")
                    params.append(filters['department'])
                
                if filters.get('designation'):
                    conditions.append("sg.designation = ?")
                    params.append(filters['designation'])
                
                if filters.get('active_only'):
                    conditions.append("sg.is_active = 1")
                    conditions.append("(sg.effective_to IS NULL OR sg.effective_to >= date('now'))")
            
            if conditions:
                query = f"{base_query} WHERE {' AND '.join(conditions)}"
            else:
                query = base_query
            
            query += " GROUP BY sg.id ORDER BY sg.department, sg.designation, sg.effective_from DESC"
            
            results = db_manager.execute_query(query, tuple(params))
            salary_grades = []
            
            for row in results:
                grade_data = dict(row)
                # Calculate gross salary
                grade_data['gross_salary'] = (
                    float(grade_data.get('basic_salary', 0)) +
                    float(grade_data.get('hra', 0)) +
                    float(grade_data.get('da', 0)) +
                    float(grade_data.get('ta', 0)) +
                    float(grade_data.get('special_allowance', 0))
                )
                
                # Check if currently active
                from datetime import date
                effective_to = grade_data.get('effective_to')
                is_date_active = (
                    not effective_to or 
                    date.fromisoformat(effective_to) >= date.today()
                ) if effective_to else True
                
                grade_data['is_active'] = grade_data.get('is_active', 1) and is_date_active
                
                salary_grades.append(grade_data)
            
            return salary_grades
            
        except Exception as e:
            logger.error(f"Get all salary grades failed: {str(e)}")
            return []
    
    def create_salary_grade(self, grade_data: Dict[str, Any], created_by: str) -> Tuple[bool, Optional[int], str]:
        """Create salary grade for department/designation combination"""
        try:
            # Validate required fields
            required_fields = ['department', 'designation', 'basic_salary', 'net_salary', 'effective_from']
            for field in required_fields:
                if grade_data.get(field) is None:
                    return False, None, f"{field} is required"
            
            # Check if grade already exists for this department/designation/effective_from
            existing_query = """
                SELECT id FROM salary_grades 
                WHERE department = ? AND designation = ? AND effective_from = ?
            """
            existing_result = db_manager.execute_query(existing_query, (
                grade_data['department'], 
                grade_data['designation'], 
                grade_data['effective_from']
            ))
            if existing_result:
                return False, None, "Salary grade already exists for this department/designation/effective date"
            
            # Grade name is optional - set to NULL if not provided
            grade_name = grade_data.get('grade_name') or None
            
            # Insert salary grade
            insert_query = """
                INSERT INTO salary_grades (
                    department, designation, grade_name, basic_salary, hra, da, ta, 
                    special_allowance, pf_contribution, professional_tax, tds, net_salary,
                    effective_from, effective_to, created_by
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            params = (
                grade_data['department'],
                grade_data['designation'], 
                grade_name,
                grade_data['basic_salary'],
                grade_data.get('hra', 0),
                grade_data.get('da', 0),
                grade_data.get('ta', 0),
                grade_data.get('special_allowance', 0),
                grade_data.get('pf_contribution', 0),
                grade_data.get('professional_tax', 0),
                grade_data.get('tds', 0),
                grade_data['net_salary'],
                grade_data['effective_from'],
                grade_data.get('effective_to'),
                created_by
            )
            
            grade_id = db_manager.execute_insert(insert_query, params)
            
            if grade_id:
                # Log audit trail
                audit_logger.log_action(
                    user_id=created_by,
                    user_type='ADMIN',
                    action='CREATE_SALARY_GRADE',
                    entity_type='SALARY',
                    entity_id=str(grade_id),
                    new_value=grade_data
                )
                
                logger.info(f"Salary grade created successfully: {grade_data['department']} - {grade_data['designation']}")
                return True, grade_id, "Salary grade created successfully"
            else:
                return False, None, "Failed to create salary grade"
                
        except Exception as e:
            logger.error(f"Create salary grade failed: {str(e)}")
            return False, None, f"Failed to create salary grade: {str(e)}"
    
    def update_salary_grade(self, grade_id: int, update_data: Dict[str, Any], 
                           updated_by: str) -> Tuple[bool, str]:
        """Update salary grade"""
        try:
            # Get current grade
            current_query = "SELECT * FROM salary_grades WHERE id = ?"
            current_result = db_manager.execute_query(current_query, (grade_id,))
            if not current_result:
                return False, "Salary grade not found"
            
            current_grade = dict(current_result[0])
            
            # Validate update data
            required_fields = ['basic_salary', 'net_salary']
            for field in required_fields:
                if field in update_data and update_data[field] is None:
                    return False, f"{field} is required"
            
            # Build update query
            updates = []
            params = []
            
            updatable_fields = [
                'department', 'designation', 'grade_name', 'basic_salary', 'hra', 'da', 'ta', 
                'special_allowance', 'pf_contribution', 'professional_tax', 'tds', 'net_salary',
                'effective_from', 'effective_to', 'is_active'
            ]
            
            for field in updatable_fields:
                if field in update_data:
                    updates.append(f"{field} = ?")
                    params.append(update_data[field])
            
            if not updates:
                return False, "No valid fields to update"
            
            updates.append("updated_at = ?")
            params.append(datetime.now())
            params.append(grade_id)
            
            # Execute update
            update_query = f"UPDATE salary_grades SET {', '.join(updates)} WHERE id = ?"
            affected_rows = db_manager.execute_update(update_query, tuple(params))
            
            if affected_rows > 0:
                # Log audit trail
                audit_logger.log_action(
                    user_id=updated_by,
                    user_type='ADMIN',
                    action='UPDATE_SALARY_GRADE',
                    entity_type='SALARY',
                    entity_id=str(grade_id),
                    old_value=current_grade,
                    new_value=update_data
                )
                
                return True, "Salary grade updated successfully"
            else:
                return False, "Update failed"
                
        except Exception as e:
            logger.error(f"Update salary grade failed: {str(e)}")
            return False, f"Update failed: {str(e)}"
    
    def delete_salary_grade(self, grade_id: int, deleted_by: str) -> Tuple[bool, str]:
        """Delete salary grade"""
        try:
            # Get grade data for audit
            grade_query = "SELECT * FROM salary_grades WHERE id = ?"
            grade_result = db_manager.execute_query(grade_query, (grade_id,))
            if not grade_result:
                return False, "Salary grade not found"
            
            grade_data = dict(grade_result[0])
            
            # Check if there are any teachers assigned to this grade
            assignments_query = """
                SELECT COUNT(*) as count FROM teacher_salary_assignments 
                WHERE salary_grade_id = ? AND is_active = 1
            """
            assignments_result = db_manager.execute_query(assignments_query, (grade_id,))
            
            if assignments_result and assignments_result[0]['count'] > 0:
                return False, "Cannot delete salary grade - teachers are assigned to it"
            
            # Check if there are any salary transactions using this grade
            transactions_query = """
                SELECT COUNT(*) as count FROM salary_transactions st
                JOIN teacher_salary_assignments tsa ON st.teacher_id = tsa.teacher_id
                WHERE tsa.salary_grade_id = ?
            """
            transactions_result = db_manager.execute_query(transactions_query, (grade_id,))
            
            if transactions_result and transactions_result[0]['count'] > 0:
                return False, "Cannot delete salary grade - it has associated transactions"
            
            # Delete salary grade
            delete_query = "DELETE FROM salary_grades WHERE id = ?"
            affected_rows = db_manager.execute_update(delete_query, (grade_id,))
            
            if affected_rows > 0:
                # Log audit trail
                audit_logger.log_action(
                    user_id=deleted_by,
                    user_type='ADMIN',
                    action='DELETE_SALARY_GRADE',
                    entity_type='SALARY',
                    entity_id=str(grade_id),
                    old_value=grade_data
                )
                
                return True, "Salary grade deleted successfully"
            else:
                return False, "Deletion failed"
                
        except Exception as e:
            logger.error(f"Delete salary grade failed: {str(e)}")
            return False, f"Deletion failed: {str(e)}"

    def update_salary_structure(self, structure_id: int, update_data: Dict[str, Any], 
                              updated_by: str) -> Tuple[bool, str]:
        """Update salary structure"""
        try:
            # Get current structure
            current_query = "SELECT * FROM salary_structure WHERE id = ?"
            current_result = db_manager.execute_query(current_query, (structure_id,))
            if not current_result:
                return False, "Salary structure not found"
            
            current_structure = dict(current_result[0])
            
            # Validate update data
            required_fields = ['basic_salary', 'net_salary']
            for field in required_fields:
                if field in update_data and update_data[field] is None:
                    return False, f"{field} is required"
            
            # Build update query
            updates = []
            params = []
            
            updatable_fields = [
                'basic_salary', 'hra', 'da', 'ta', 'special_allowance',
                'pf_contribution', 'professional_tax', 'tds', 'net_salary',
                'effective_from', 'effective_to'
            ]
            
            for field in updatable_fields:
                if field in update_data:
                    updates.append(f"{field} = ?")
                    params.append(update_data[field])
            
            if not updates:
                return False, "No valid fields to update"
            
            updates.append("updated_at = ?")
            params.append(datetime.now())
            params.append(structure_id)
            
            # Execute update
            update_query = f"UPDATE salary_structure SET {', '.join(updates)} WHERE id = ?"
            affected_rows = db_manager.execute_update(update_query, tuple(params))
            
            if affected_rows > 0:
                # Log audit trail
                audit_logger.log_action(
                    user_id=updated_by,
                    user_type='ADMIN',
                    action='UPDATE_SALARY_STRUCTURE',
                    entity_type='SALARY',
                    entity_id=str(structure_id),
                    old_value=current_structure,
                    new_value=update_data
                )
                
                return True, "Salary structure updated successfully"
            else:
                return False, "Update failed"
                
        except Exception as e:
            logger.error(f"Update salary structure failed: {str(e)}")
            return False, f"Update failed: {str(e)}"
    
    def delete_salary_structure(self, structure_id: int, deleted_by: str) -> Tuple[bool, str]:
        """Delete salary structure"""
        try:
            # Get structure data for audit
            structure_query = "SELECT * FROM salary_structure WHERE id = ?"
            structure_result = db_manager.execute_query(structure_query, (structure_id,))
            if not structure_result:
                return False, "Salary structure not found"
            
            structure_data = dict(structure_result[0])
            
            # Check if there are any salary transactions using this structure
            transactions_query = """
                SELECT COUNT(*) as count FROM salary_transactions 
                WHERE teacher_id = ? AND salary_month >= ? AND salary_year >= ?
            """
            
            from datetime import date
            effective_from = date.fromisoformat(structure_data['effective_from'])
            transactions_result = db_manager.execute_query(
                transactions_query, 
                (structure_data['teacher_id'], effective_from.month, effective_from.year)
            )
            
            if transactions_result and transactions_result[0]['count'] > 0:
                return False, "Cannot delete salary structure - it has associated transactions"
            
            # Delete salary structure
            delete_query = "DELETE FROM salary_structure WHERE id = ?"
            affected_rows = db_manager.execute_update(delete_query, (structure_id,))
            
            if affected_rows > 0:
                # Log audit trail
                audit_logger.log_action(
                    user_id=deleted_by,
                    user_type='ADMIN',
                    action='DELETE_SALARY_STRUCTURE',
                    entity_type='SALARY',
                    entity_id=str(structure_id),
                    old_value=structure_data
                )
                
                return True, "Salary structure deleted successfully"
            else:
                return False, "Deletion failed"
                
        except Exception as e:
            logger.error(f"Delete salary structure failed: {str(e)}")
            return False, f"Deletion failed: {str(e)}"

    def _simulate_payment_processing(self, transaction_id: str) -> bool:
        """Simulate payment processing (90% success rate)"""
        import random
        # Simulate processing delay and success rate
        return random.random() > 0.1  # 90% success rate

# Global service instance
salary_service = SalaryService()