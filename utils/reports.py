"""
BMSIT Teacher Salary Banking System - Reports Module
Handles report generation, analytics, and data export functionality
"""

import os
import csv
import json
from datetime import datetime, date, timedelta
from typing import Dict, Any, List, Optional
from database.db_manager import db_manager
from utils.helpers import format_currency, get_financial_year, safe_float
from utils.constants import DEPARTMENTS, DESIGNATIONS, ReportType, ExportFormat
import logging

logger = logging.getLogger(__name__)

class ReportsService:
    def __init__(self):
        self.reports_dir = "reports"
        self.ensure_reports_directory()
    
    def ensure_reports_directory(self):
        """Ensure reports directory exists"""
        os.makedirs(self.reports_dir, exist_ok=True)
    
    def generate_teacher_list_report(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """Generate comprehensive teacher list report"""
        try:
            conditions = ["t.is_active = 1"]
            params = []
            
            # Apply filters
            if filters:
                if filters.get('department'):
                    conditions.append("t.department = ?")
                    params.append(filters['department'])
                
                if filters.get('designation'):
                    conditions.append("t.designation = ?")
                    params.append(filters['designation'])
                
                if filters.get('date_from'):
                    conditions.append("t.date_of_joining >= ?")
                    params.append(filters['date_from'])
                
                if filters.get('date_to'):
                    conditions.append("t.date_of_joining <= ?")
                    params.append(filters['date_to'])
                
                # Handle inactive teachers filter
                if 'is_active' in filters:
                    conditions[0] = "t.is_active = ?"  # Replace the default is_active = 1
                    params.insert(0, 1 if filters['is_active'] else 0)
            
            where_clause = f" WHERE {' AND '.join(conditions)}"
            
            query = f"""
                SELECT t.teacher_id, t.employee_code, t.first_name, t.last_name,
                       t.email, t.department, t.designation, t.date_of_joining,
                       bd.is_verified as banking_verified,
                       COUNT(DISTINCT ss.id) as salary_structures,
                       COUNT(DISTINCT st.transaction_id) as salary_transactions,
                       SUM(CASE WHEN st.payment_status = 'SUCCESS' THEN st.net_amount ELSE 0 END) as total_salary_paid
                FROM teachers t
                LEFT JOIN banking_details bd ON t.teacher_id = bd.teacher_id AND bd.is_primary = 1
                LEFT JOIN salary_structure ss ON t.teacher_id = ss.teacher_id
                LEFT JOIN salary_transactions st ON t.teacher_id = st.teacher_id
                {where_clause}
                GROUP BY t.teacher_id, t.employee_code, t.first_name, t.last_name,
                         t.email, t.department, t.designation, t.date_of_joining, bd.is_verified
                ORDER BY t.department, t.last_name, t.first_name
            """
            
            results = db_manager.execute_query(query, tuple(params))
            
            teachers_data = []
            summary_stats = {
                'total_teachers': 0,
                'with_banking': 0,
                'without_banking': 0,
                'with_salary_structure': 0,
                'total_salary_paid': 0,
                'by_department': {},
                'by_designation': {}
            }
            
            for row in results:
                teacher = dict(row)
                teacher['full_name'] = f"{teacher['first_name']} {teacher['last_name']}"
                teacher['banking_status'] = 'Verified' if teacher['banking_verified'] else 'Not Verified'
                teacher['total_salary_paid_formatted'] = format_currency(teacher['total_salary_paid'] or 0)
                
                teachers_data.append(teacher)
                
                # Update summary stats
                summary_stats['total_teachers'] += 1
                if teacher['banking_verified']:
                    summary_stats['with_banking'] += 1
                else:
                    summary_stats['without_banking'] += 1
                
                if teacher['salary_structures'] > 0:
                    summary_stats['with_salary_structure'] += 1
                
                summary_stats['total_salary_paid'] += safe_float(teacher['total_salary_paid'])
                
                # Department stats
                dept = teacher['department']
                if dept not in summary_stats['by_department']:
                    summary_stats['by_department'][dept] = 0
                summary_stats['by_department'][dept] += 1
                
                # Designation stats
                desig = teacher['designation']
                if desig not in summary_stats['by_designation']:
                    summary_stats['by_designation'][desig] = 0
                summary_stats['by_designation'][desig] += 1
            
            # Format summary stats
            summary_stats['total_salary_paid_formatted'] = format_currency(summary_stats['total_salary_paid'])
            
            return {
                'success': True,
                'report_type': 'TEACHER_LIST',
                'generated_at': datetime.now().isoformat(),
                'filters': filters or {},
                'summary': summary_stats,
                'data': teachers_data
            }
            
        except Exception as e:
            logger.error(f"Generate teacher list report failed: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def generate_salary_summary_report(self, month: int = None, year: int = None) -> Dict[str, Any]:
        """Generate salary summary report"""
        try:
            conditions = []
            params = []
            
            if month:
                conditions.append("st.salary_month = ?")
                params.append(month)
            
            if year:
                conditions.append("st.salary_year = ?")
                params.append(year)
            else:
                year = datetime.now().year
                conditions.append("st.salary_year = ?")
                params.append(year)
            
            where_clause = f" WHERE {' AND '.join(conditions)}" if conditions else ""
            
            # Main salary data
            query = f"""
                SELECT st.transaction_id, st.teacher_id, st.salary_month, st.salary_year,
                       st.gross_amount, st.net_amount, st.payment_status, st.payment_date,
                       st.payment_mode, st.created_at, st.processed_at,
                       t.employee_code, t.first_name, t.last_name, t.department, t.designation,
                       ss.basic_salary, ss.hra, ss.da, ss.ta, ss.special_allowance,
                       ss.pf_contribution, ss.professional_tax, ss.tds
                FROM salary_transactions st
                JOIN teachers t ON st.teacher_id = t.teacher_id
                LEFT JOIN salary_structure ss ON t.teacher_id = ss.teacher_id 
                    AND ss.effective_from <= DATE(st.created_at)
                    AND (ss.effective_to IS NULL OR ss.effective_to >= DATE(st.created_at))
                {where_clause}
                ORDER BY st.salary_year DESC, st.salary_month DESC, t.department, t.last_name
            """
            
            results = db_manager.execute_query(query, tuple(params))
            
            salary_data = []
            summary_stats = {
                'total_transactions': 0,
                'successful_payments': 0,
                'pending_payments': 0,
                'failed_payments': 0,
                'total_gross_amount': 0,
                'total_net_amount': 0,
                'by_department': {},
                'by_status': {},
                'by_payment_mode': {}
            }
            
            for row in results:
                salary = dict(row)
                salary['teacher_name'] = f"{salary['first_name']} {salary['last_name']}"
                salary['gross_amount_formatted'] = format_currency(salary['gross_amount'])
                salary['net_amount_formatted'] = format_currency(salary['net_amount'])
                
                # Calculate breakdown percentages if salary structure exists
                if salary['basic_salary']:
                    total_gross = salary['gross_amount']
                    salary['basic_percentage'] = (salary['basic_salary'] / total_gross * 100) if total_gross > 0 else 0
                    salary['allowances_percentage'] = ((salary['hra'] + salary['da'] + salary['ta'] + salary['special_allowance']) / total_gross * 100) if total_gross > 0 else 0
                    salary['deductions_percentage'] = ((salary['pf_contribution'] + salary['professional_tax'] + salary['tds']) / total_gross * 100) if total_gross > 0 else 0
                
                salary_data.append(salary)
                
                # Update summary stats
                summary_stats['total_transactions'] += 1
                summary_stats['total_gross_amount'] += salary['gross_amount']
                summary_stats['total_net_amount'] += salary['net_amount']
                
                # Status stats
                status = salary['payment_status']
                if status == 'SUCCESS':
                    summary_stats['successful_payments'] += 1
                elif status in ['PENDING', 'PROCESSING']:
                    summary_stats['pending_payments'] += 1
                elif status == 'FAILED':
                    summary_stats['failed_payments'] += 1
                
                if status not in summary_stats['by_status']:
                    summary_stats['by_status'][status] = {'count': 0, 'amount': 0}
                summary_stats['by_status'][status]['count'] += 1
                summary_stats['by_status'][status]['amount'] += salary['net_amount']
                
                # Department stats
                dept = salary['department']
                if dept not in summary_stats['by_department']:
                    summary_stats['by_department'][dept] = {'count': 0, 'amount': 0}
                summary_stats['by_department'][dept]['count'] += 1
                summary_stats['by_department'][dept]['amount'] += salary['net_amount']
                
                # Payment mode stats
                mode = salary['payment_mode']
                if mode not in summary_stats['by_payment_mode']:
                    summary_stats['by_payment_mode'][mode] = {'count': 0, 'amount': 0}
                summary_stats['by_payment_mode'][mode]['count'] += 1
                summary_stats['by_payment_mode'][mode]['amount'] += salary['net_amount']
            
            # Format currency amounts in summary
            summary_stats['total_gross_amount_formatted'] = format_currency(summary_stats['total_gross_amount'])
            summary_stats['total_net_amount_formatted'] = format_currency(summary_stats['total_net_amount'])
            summary_stats['average_salary'] = summary_stats['total_net_amount'] / summary_stats['total_transactions'] if summary_stats['total_transactions'] > 0 else 0
            summary_stats['average_salary_formatted'] = format_currency(summary_stats['average_salary'])
            
            return {
                'success': True,
                'report_type': 'SALARY_SUMMARY',
                'generated_at': datetime.now().isoformat(),
                'period': {
                    'month': month,
                    'year': year,
                    'financial_year': get_financial_year(date(year, month or 4, 1))
                },
                'summary': summary_stats,
                'data': salary_data
            }
            
        except Exception as e:
            logger.error(f"Generate salary summary report failed: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def generate_banking_summary_report(self) -> Dict[str, Any]:
        """Generate banking details summary report"""
        try:
            query = """
                SELECT t.teacher_id, t.employee_code, t.first_name, t.last_name,
                       t.department, t.email, bd.id as banking_id,
                       bd.is_verified, bd.is_primary, bd.created_at as banking_created,
                       bd.verified_at, bd.verified_by,
                       COUNT(st.transaction_id) as total_transactions,
                       SUM(CASE WHEN st.payment_status = 'SUCCESS' THEN st.net_amount ELSE 0 END) as total_paid
                FROM teachers t
                LEFT JOIN banking_details bd ON t.teacher_id = bd.teacher_id
                LEFT JOIN salary_transactions st ON t.teacher_id = st.teacher_id
                WHERE t.is_active = 1
                GROUP BY t.teacher_id, t.employee_code, t.first_name, t.last_name,
                         t.department, t.email, bd.id, bd.is_verified, bd.is_primary,
                         bd.created_at, bd.verified_at, bd.verified_by
                ORDER BY t.department, t.last_name, t.first_name
            """
            
            results = db_manager.execute_query(query)
            
            banking_data = []
            summary_stats = {
                'total_teachers': 0,
                'teachers_with_banking': 0,
                'teachers_without_banking': 0,
                'verified_banking': 0,
                'unverified_banking': 0,
                'primary_accounts': 0,
                'total_amount_paid': 0,
                'by_department': {}
            }
            
            teacher_set = set()
            
            for row in results:
                banking = dict(row)
                banking['teacher_name'] = f"{banking['first_name']} {banking['last_name']}"
                banking['total_paid_formatted'] = format_currency(banking['total_paid'] or 0)
                
                # Banking status
                if banking['banking_id']:
                    banking['status'] = 'Verified' if banking['is_verified'] else 'Unverified'
                    banking['account_type'] = 'Primary' if banking['is_primary'] else 'Secondary'
                else:
                    banking['status'] = 'No Banking Details'
                    banking['account_type'] = 'N/A'
                
                banking_data.append(banking)
                
                # Update summary stats (avoid double counting teachers)
                teacher_id = banking['teacher_id']
                if teacher_id not in teacher_set:
                    teacher_set.add(teacher_id)
                    summary_stats['total_teachers'] += 1
                    
                    if banking['banking_id']:
                        summary_stats['teachers_with_banking'] += 1
                        if banking['is_verified']:
                            summary_stats['verified_banking'] += 1
                        else:
                            summary_stats['unverified_banking'] += 1
                        
                        if banking['is_primary']:
                            summary_stats['primary_accounts'] += 1
                    else:
                        summary_stats['teachers_without_banking'] += 1
                    
                    summary_stats['total_amount_paid'] += safe_float(banking['total_paid'])
                    
                    # Department stats
                    dept = banking['department']
                    if dept not in summary_stats['by_department']:
                        summary_stats['by_department'][dept] = {
                            'total': 0, 'with_banking': 0, 'verified': 0
                        }
                    summary_stats['by_department'][dept]['total'] += 1
                    if banking['banking_id']:
                        summary_stats['by_department'][dept]['with_banking'] += 1
                        if banking['is_verified']:
                            summary_stats['by_department'][dept]['verified'] += 1
            
            # Format summary stats
            summary_stats['total_amount_paid_formatted'] = format_currency(summary_stats['total_amount_paid'])
            summary_stats['banking_completion_rate'] = (summary_stats['teachers_with_banking'] / summary_stats['total_teachers'] * 100) if summary_stats['total_teachers'] > 0 else 0
            summary_stats['verification_rate'] = (summary_stats['verified_banking'] / summary_stats['teachers_with_banking'] * 100) if summary_stats['teachers_with_banking'] > 0 else 0
            
            return {
                'success': True,
                'report_type': 'BANKING_SUMMARY',
                'generated_at': datetime.now().isoformat(),
                'summary': summary_stats,
                'data': banking_data
            }
            
        except Exception as e:
            logger.error(f"Generate banking summary report failed: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def generate_audit_report(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """Generate audit log report"""
        try:
            conditions = []
            params = []
            
            if filters:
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
            
            query = f"""
                SELECT log_id, user_id, user_type, action, entity_type, entity_id,
                       ip_address, user_agent, timestamp
                FROM audit_logs
                {where_clause}
                ORDER BY timestamp DESC
                LIMIT 5000
            """
            
            results = db_manager.execute_query(query, tuple(params))
            
            audit_data = []
            summary_stats = {
                'total_entries': 0,
                'by_user_type': {},
                'by_action': {},
                'by_entity_type': {},
                'date_range': {'start': None, 'end': None}
            }
            
            for row in results:
                audit = dict(row)
                audit_data.append(audit)
                
                summary_stats['total_entries'] += 1
                
                # User type stats
                user_type = audit['user_type']
                if user_type not in summary_stats['by_user_type']:
                    summary_stats['by_user_type'][user_type] = 0
                summary_stats['by_user_type'][user_type] += 1
                
                # Action stats
                action = audit['action']
                if action not in summary_stats['by_action']:
                    summary_stats['by_action'][action] = 0
                summary_stats['by_action'][action] += 1
                
                # Entity type stats
                entity_type = audit['entity_type']
                if entity_type not in summary_stats['by_entity_type']:
                    summary_stats['by_entity_type'][entity_type] = 0
                summary_stats['by_entity_type'][entity_type] += 1
                
                # Date range
                if not summary_stats['date_range']['start'] or audit['timestamp'] < summary_stats['date_range']['start']:
                    summary_stats['date_range']['start'] = audit['timestamp']
                if not summary_stats['date_range']['end'] or audit['timestamp'] > summary_stats['date_range']['end']:
                    summary_stats['date_range']['end'] = audit['timestamp']
            
            return {
                'success': True,
                'report_type': 'AUDIT_LOG',
                'generated_at': datetime.now().isoformat(),
                'filters': filters or {},
                'summary': summary_stats,
                'data': audit_data
            }
            
        except Exception as e:
            logger.error(f"Generate audit report failed: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def export_report_to_csv(self, report_data: Dict[str, Any]) -> str:
        """Export report data to CSV file"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{report_data['report_type']}_{timestamp}.csv"
            filepath = os.path.join(self.reports_dir, filename)
            
            if 'data' not in report_data or not report_data['data']:
                raise ValueError("No data to export")
            
            # Get column headers from first row
            headers = list(report_data['data'][0].keys())
            
            with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=headers)
                writer.writeheader()
                
                for row in report_data['data']:
                    # Clean data for CSV export
                    cleaned_row = {}
                    for key, value in row.items():
                        if value is None:
                            cleaned_row[key] = ''
                        elif isinstance(value, (datetime, date)):
                            cleaned_row[key] = value.isoformat()
                        else:
                            cleaned_row[key] = str(value)
                    writer.writerow(cleaned_row)
            
            return filepath
            
        except Exception as e:
            logger.error(f"Export to CSV failed: {str(e)}")
            raise
    
    def export_report_to_json(self, report_data: Dict[str, Any]) -> str:
        """Export report data to JSON file"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{report_data['report_type']}_{timestamp}.json"
            filepath = os.path.join(self.reports_dir, filename)
            
            # Custom JSON encoder for datetime objects
            class DateTimeEncoder(json.JSONEncoder):
                def default(self, obj):
                    if isinstance(obj, (datetime, date)):
                        return obj.isoformat()
                    return super().default(obj)
            
            with open(filepath, 'w', encoding='utf-8') as jsonfile:
                json.dump(report_data, jsonfile, cls=DateTimeEncoder, indent=2, ensure_ascii=False)
            
            return filepath
            
        except Exception as e:
            logger.error(f"Export to JSON failed: {str(e)}")
            raise
    
    def get_analytics_dashboard(self) -> Dict[str, Any]:
        """Get comprehensive analytics for admin dashboard"""
        try:
            current_month = datetime.now().month
            current_year = datetime.now().year
            previous_month = current_month - 1 if current_month > 1 else 12
            previous_year = current_year if current_month > 1 else current_year - 1
            
            analytics = {}
            
            # Teacher analytics
            teacher_query = """
                SELECT COUNT(*) as total,
                       SUM(CASE WHEN is_active = 1 THEN 1 ELSE 0 END) as active,
                       COUNT(DISTINCT department) as departments,
                       COUNT(DISTINCT designation) as designations
                FROM teachers
            """
            teacher_result = db_manager.execute_query(teacher_query)
            if teacher_result:
                analytics['teachers'] = dict(teacher_result[0])
            
            # Banking analytics
            banking_query = """
                SELECT COUNT(DISTINCT t.teacher_id) as teachers_with_banking,
                       COUNT(bd.id) as total_accounts,
                       SUM(CASE WHEN bd.is_verified = 1 THEN 1 ELSE 0 END) as verified_accounts,
                       SUM(CASE WHEN bd.is_primary = 1 THEN 1 ELSE 0 END) as primary_accounts
                FROM teachers t
                LEFT JOIN banking_details bd ON t.teacher_id = bd.teacher_id
                WHERE t.is_active = 1
            """
            banking_result = db_manager.execute_query(banking_query)
            if banking_result:
                analytics['banking'] = dict(banking_result[0])
            
            # Current month salary analytics
            current_salary_query = """
                SELECT COUNT(*) as transactions,
                       SUM(gross_amount) as total_gross,
                       SUM(net_amount) as total_net,
                       AVG(net_amount) as avg_net,
                       SUM(CASE WHEN payment_status = 'SUCCESS' THEN 1 ELSE 0 END) as successful,
                       SUM(CASE WHEN payment_status = 'PENDING' THEN 1 ELSE 0 END) as pending,
                       SUM(CASE WHEN payment_status = 'FAILED' THEN 1 ELSE 0 END) as failed
                FROM salary_transactions
                WHERE salary_month = ? AND salary_year = ?
            """
            current_result = db_manager.execute_query(current_salary_query, (current_month, current_year))
            if current_result:
                analytics['current_month'] = dict(current_result[0])
                analytics['current_month']['month'] = current_month
                analytics['current_month']['year'] = current_year
            
            # Previous month for comparison
            previous_result = db_manager.execute_query(current_salary_query, (previous_month, previous_year))
            if previous_result:
                analytics['previous_month'] = dict(previous_result[0])
                analytics['previous_month']['month'] = previous_month
                analytics['previous_month']['year'] = previous_year
            
            # Year-to-date analytics
            ytd_query = """
                SELECT COUNT(*) as transactions,
                       SUM(net_amount) as total_amount,
                       COUNT(DISTINCT teacher_id) as unique_teachers
                FROM salary_transactions
                WHERE salary_year = ? AND payment_status = 'SUCCESS'
            """
            ytd_result = db_manager.execute_query(ytd_query, (current_year,))
            if ytd_result:
                analytics['year_to_date'] = dict(ytd_result[0])
                analytics['year_to_date']['year'] = current_year
            
            # Monthly trends (last 12 months)
            trend_query = """
                SELECT salary_year, salary_month,
                       COUNT(*) as transactions,
                       SUM(net_amount) as total_amount,
                       AVG(net_amount) as avg_amount
                FROM salary_transactions
                WHERE payment_status = 'SUCCESS'
                GROUP BY salary_year, salary_month
                ORDER BY salary_year DESC, salary_month DESC
                LIMIT 12
            """
            trend_result = db_manager.execute_query(trend_query)
            analytics['monthly_trends'] = [dict(row) for row in trend_result]
            
            # Top departments by salary
            dept_query = """
                SELECT t.department,
                       COUNT(st.transaction_id) as transactions,
                       SUM(st.net_amount) as total_salary,
                       AVG(st.net_amount) as avg_salary,
                       COUNT(DISTINCT t.teacher_id) as teacher_count
                FROM salary_transactions st
                JOIN teachers t ON st.teacher_id = t.teacher_id
                WHERE st.payment_status = 'SUCCESS' AND st.salary_year = ?
                GROUP BY t.department
                ORDER BY total_salary DESC
            """
            dept_result = db_manager.execute_query(dept_query, (current_year,))
            analytics['department_stats'] = [dict(row) for row in dept_result]
            
            # System health metrics
            health_query = """
                SELECT 
                    (SELECT COUNT(*) FROM audit_logs WHERE DATE(timestamp) = DATE('now')) as today_activities,
                    (SELECT COUNT(*) FROM salary_transactions WHERE DATE(created_at) = DATE('now')) as today_transactions,
                    (SELECT COUNT(*) FROM banking_details WHERE DATE(created_at) = DATE('now')) as today_banking_additions
            """
            health_result = db_manager.execute_query(health_query)
            if health_result:
                analytics['daily_activity'] = dict(health_result[0])
            
            return analytics
            
        except Exception as e:
            logger.error(f"Get analytics dashboard failed: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def generate_department_summary_report(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """Generate department-wise summary report"""
        try:
            query = """
                SELECT 
                    t.department,
                    COUNT(*) as total_teachers,
                    COUNT(CASE WHEN t.is_active = 1 THEN 1 END) as active_teachers,
                    COUNT(CASE WHEN bd.is_verified = 1 THEN 1 END) as verified_banking,
                    COUNT(DISTINCT ss.id) as salary_structures
                FROM teachers t
                LEFT JOIN banking_details bd ON t.teacher_id = bd.teacher_id
                LEFT JOIN salary_structure ss ON t.teacher_id = ss.teacher_id AND (ss.effective_to IS NULL OR ss.effective_to >= date('now'))
                GROUP BY t.department
                ORDER BY t.department
            """
            
            results = db_manager.execute_query(query)
            
            department_data = []
            total_teachers = 0
            total_active = 0
            total_verified = 0
            
            for row in results:
                dept_info = dict(row)
                department_data.append(dept_info)
                total_teachers += dept_info['total_teachers']
                total_active += dept_info['active_teachers']
                total_verified += dept_info['verified_banking']
            
            return {
                'success': True,
                'title': 'Department-wise Summary Report',
                'report_type': 'department_summary',
                'generated_at': datetime.now().isoformat(),
                'summary': {
                    'total_departments': len(department_data),
                    'total_teachers': total_teachers,
                    'active_teachers': total_active,
                    'verified_banking': total_verified
                },
                'data': department_data
            }
            
        except Exception as e:
            logger.error(f"Department summary report failed: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def generate_banking_status_report(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """Generate banking status report"""
        try:
            conditions = ["t.is_active = 1"]
            params = []
            
            # Handle verification filter
            if filters and 'verified' in filters:
                if filters['verified'] == False:
                    conditions.append("(bd.is_verified = 0 OR bd.is_verified IS NULL)")
                else:
                    conditions.append("bd.is_verified = 1")
                    
            where_clause = f" WHERE {' AND '.join(conditions)}"
            
            query = f"""
                SELECT 
                    t.teacher_id,
                    t.first_name || ' ' || t.last_name as teacher_name,
                    t.email,
                    t.department,
                    CASE WHEN bd.bank_name_encrypted IS NOT NULL THEN 'Banking Details Available' ELSE 'No Banking Details' END as bank_status,
                    bd.is_verified,
                    bd.is_primary,
                    bd.created_at as banking_created,
                    bd.verified_at
                FROM teachers t
                LEFT JOIN banking_details bd ON t.teacher_id = bd.teacher_id
                {where_clause}
                ORDER BY t.department, t.first_name, t.last_name
            """
            
            results = db_manager.execute_query(query)
            
            banking_data = []
            stats = {
                'total_teachers': 0,
                'with_banking': 0,
                'verified_banking': 0,
                'pending_verification': 0
            }
            
            for row in results:
                teacher_info = dict(row)
                banking_data.append(teacher_info)
                stats['total_teachers'] += 1
                
                if teacher_info['bank_status'] and teacher_info['bank_status'] != 'No Banking Details':
                    stats['with_banking'] += 1
                    if teacher_info['is_verified']:
                        stats['verified_banking'] += 1
                    else:
                        stats['pending_verification'] += 1
            
            return {
                'success': True,
                'title': 'Banking Status Report',
                'report_type': 'banking_status',
                'generated_at': datetime.now().isoformat(),
                'summary': stats,
                'data': banking_data
            }
            
        except Exception as e:
            logger.error(f"Banking status report failed: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def generate_monthly_salary_report(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """Generate monthly salary report"""
        try:
            month = filters.get('month', datetime.now().month) if filters else datetime.now().month
            year = filters.get('year', datetime.now().year) if filters else datetime.now().year
            
            conditions = ["t.is_active = 1"]
            params = [month, year]
            
            # Handle payment status filter
            if filters and filters.get('payment_status'):
                conditions.append("st.payment_status = ?")
                params.append(filters['payment_status'])
                
            where_clause = f" WHERE {' AND '.join(conditions)}"
            
            query = f"""
                SELECT 
                    t.teacher_id,
                    t.first_name || ' ' || t.last_name as teacher_name,
                    t.department,
                    st.gross_amount,
                    st.net_amount,
                    st.payment_status,
                    CASE WHEN st.transaction_ref_encrypted IS NOT NULL THEN 'Transaction Processed' ELSE 'No Transaction' END as transaction_status,
                    st.processed_at
                FROM teachers t
                LEFT JOIN salary_transactions st ON t.teacher_id = st.teacher_id 
                    AND st.salary_month = ? AND st.salary_year = ?
                {where_clause}
                ORDER BY t.department, t.first_name, t.last_name
            """
            
            results = db_manager.execute_query(query, tuple(params))
            
            salary_data = []
            stats = {
                'total_teachers': 0,
                'processed_salaries': 0,
                'successful_payments': 0,
                'failed_payments': 0,
                'total_amount': 0
            }
            
            for row in results:
                salary_info = dict(row)
                salary_data.append(salary_info)
                stats['total_teachers'] += 1
                
                if salary_info['payment_status']:
                    stats['processed_salaries'] += 1
                    
                    if salary_info['payment_status'] == 'SUCCESS':
                        stats['successful_payments'] += 1
                        stats['total_amount'] += float(salary_info['net_amount'] or 0)
                    elif salary_info['payment_status'] == 'FAILED':
                        stats['failed_payments'] += 1
            
            return {
                'success': True,
                'title': f'Monthly Salary Report - {month:02d}/{year}',
                'report_type': 'monthly_salary',
                'generated_at': datetime.now().isoformat(),
                'summary': stats,
                'data': salary_data
            }
            
        except Exception as e:
            logger.error(f"Monthly salary report failed: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def generate_yearly_summary_report(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """Generate yearly summary report"""
        try:
            year = filters.get('year', datetime.now().year) if filters else datetime.now().year
            
            query = """
                SELECT 
                    st.salary_month,
                    COUNT(*) as transactions,
                    COUNT(CASE WHEN st.payment_status = 'SUCCESS' THEN 1 END) as successful,
                    COUNT(CASE WHEN st.payment_status = 'FAILED' THEN 1 END) as failed,
                    SUM(CASE WHEN st.payment_status = 'SUCCESS' THEN st.net_amount ELSE 0 END) as total_amount
                FROM salary_transactions st
                WHERE st.salary_year = ?
                GROUP BY st.salary_month
                ORDER BY st.salary_month
            """
            
            results = db_manager.execute_query(query, (year,))
            
            monthly_data = []
            yearly_stats = {
                'total_transactions': 0,
                'successful_transactions': 0,
                'failed_transactions': 0,
                'total_amount_paid': 0
            }
            
            for row in results:
                month_info = dict(row)
                month_info['month_name'] = datetime(year, month_info['salary_month'], 1).strftime('%B')
                monthly_data.append(month_info)
                
                yearly_stats['total_transactions'] += month_info['transactions']
                yearly_stats['successful_transactions'] += month_info['successful']
                yearly_stats['failed_transactions'] += month_info['failed']
                yearly_stats['total_amount_paid'] += float(month_info['total_amount'] or 0)
            
            return {
                'success': True,
                'title': f'Yearly Summary Report - {year}',
                'report_type': 'yearly_summary',
                'generated_at': datetime.now().isoformat(),
                'summary': yearly_stats,
                'data': monthly_data
            }
            
        except Exception as e:
            logger.error(f"Yearly summary report failed: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def generate_custom_report(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Generate custom report based on configuration"""
        try:
            title = config.get('title', 'Custom Report')
            fields = config.get('fields', [])
            filters = config.get('filters', {})
            
            if not fields:
                return {'success': False, 'error': 'No fields specified'}
            
            # Build query based on selected fields
            table_mapping = {
                'teacher_name': 't.first_name || \' \' || t.last_name',
                'email': 't.email',
                'department': 't.department',
                'designation': 't.designation',
                'employee_code': 't.employee_code',
                'phone': 't.phone',
                'date_of_joining': 't.date_of_joining',
                'is_active': 't.is_active',
                'bank_name': 'bd.bank_name',
                'branch_name': 'bd.branch_name',
                'is_verified': 'bd.is_verified',
                'basic_salary': 'ss.basic_salary',
                'gross_salary': 'ss.gross_salary'
            }
            
            select_fields = []
            for field in fields:
                if field in table_mapping:
                    select_fields.append(f"{table_mapping[field]} as {field}")
            
            if not select_fields:
                return {'success': False, 'error': 'No valid fields specified'}
            
            query = f"""
                SELECT {', '.join(select_fields)}
                FROM teachers t
                LEFT JOIN banking_details bd ON t.teacher_id = bd.teacher_id
                LEFT JOIN salary_structure ss ON t.teacher_id = ss.teacher_id AND (ss.effective_to IS NULL OR ss.effective_to >= date('now'))
                WHERE t.is_active = 1
                ORDER BY t.first_name, t.last_name
            """
            
            results = db_manager.execute_query(query)
            custom_data = [dict(row) for row in results]
            
            return {
                'success': True,
                'title': title,
                'report_type': 'custom',
                'generated_at': datetime.now().isoformat(),
                'summary': {
                    'total_records': len(custom_data),
                    'fields_included': len(fields)
                },
                'data': custom_data
            }
            
        except Exception as e:
            logger.error(f"Custom report failed: {str(e)}")
            return {'success': False, 'error': str(e)}

# Global reports service instance
reports_service = ReportsService()