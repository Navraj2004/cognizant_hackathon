from flask import Blueprint, request, jsonify
from security.authentication import login_required, admin_required, teacher_required
from security.authorization import require_permission, require_own_data_or_permission, Permission
from modules.salary.services import salary_service
from utils.helpers import success_response, error_response, paginate_results
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

salary_bp = Blueprint('salary', __name__, url_prefix='/api/salary')

@salary_bp.route('/structure', methods=['POST'])
@require_permission(Permission.PROCESS_SALARY)
def create_salary_structure():
    """Create salary structure for teacher - Finance Admin only"""
    try:
        data = request.get_json()
        if not data:
            return error_response("No data provided", 400)
        
        success, salary_id, message = salary_service.create_salary_structure(
            data, request.current_user['user_id']
        )
        
        if success:
            return success_response({
                'salary_id': salary_id,
                'message': message
            }, 201)
        else:
            return error_response(message, 400)
            
    except Exception as e:
        logger.error(f"Create salary structure error: {str(e)}")
        return error_response("Failed to create salary structure", 500)

@salary_bp.route('/structure/<teacher_id>', methods=['GET'])
@require_own_data_or_permission(Permission.VIEW_ALL_TEACHERS)
def get_salary_structure(teacher_id):
    """Get current salary structure for teacher"""
    try:
        effective_date = request.args.get('effective_date')
        if effective_date:
            effective_date = datetime.strptime(effective_date, '%Y-%m-%d').date()
        
        salary_structure = salary_service.get_salary_structure(teacher_id, effective_date)
        
        if salary_structure:
            return success_response(salary_structure)
        else:
            return error_response("No salary structure found", 404)
            
    except Exception as e:
        logger.error(f"Get salary structure error: {str(e)}")
        return error_response("Failed to fetch salary structure", 500)

@salary_bp.route('/structure/<teacher_id>/history', methods=['GET'])
@require_own_data_or_permission(Permission.VIEW_ALL_TEACHERS)
def get_salary_history(teacher_id):
    """Get salary structure history for teacher"""
    try:
        salary_history = salary_service.get_salary_history(teacher_id)
        
        return success_response({
            'salary_history': salary_history,
            'count': len(salary_history)
        })
        
    except Exception as e:
        logger.error(f"Get salary history error: {str(e)}")
        return error_response("Failed to fetch salary history", 500)

@salary_bp.route('/process', methods=['POST'])
@require_permission(Permission.PROCESS_SALARY)
def process_monthly_salary():
    """Process monthly salary for teacher - Finance Admin only"""
    try:
        data = request.get_json()
        if not data:
            return error_response("No data provided", 400)
        
        teacher_id = data.get('teacher_id')
        month = data.get('month')
        year = data.get('year')
        payment_mode = data.get('payment_mode', 'NEFT')
        
        if not all([teacher_id, month, year]):
            return error_response("teacher_id, month, and year are required", 400)
        
        success, transaction_id, message = salary_service.process_monthly_salary(
            teacher_id, month, year, request.current_user['user_id'], payment_mode
        )
        
        if success:
            return success_response({
                'transaction_id': transaction_id,
                'message': message
            }, 201)
        else:
            return error_response(message, 400)
            
    except Exception as e:
        logger.error(f"Process monthly salary error: {str(e)}")
        return error_response("Failed to process salary", 500)

@salary_bp.route('/process/bulk', methods=['POST'])
@require_permission(Permission.PROCESS_SALARY)
def bulk_process_salaries():
    """Process salaries for multiple teachers - Finance Admin only"""
    try:
        data = request.get_json()
        if not data:
            return error_response("No data provided", 400)
        
        teacher_ids = data.get('teacher_ids', [])
        month = data.get('month')
        year = data.get('year')
        payment_mode = data.get('payment_mode', 'NEFT')
        
        if not all([teacher_ids, month, year]):
            return error_response("teacher_ids, month, and year are required", 400)
        
        if not isinstance(teacher_ids, list) or len(teacher_ids) == 0:
            return error_response("teacher_ids must be a non-empty list", 400)
        
        result = salary_service.bulk_process_salaries(
            teacher_ids, month, year, request.current_user['user_id'], payment_mode
        )
        
        return success_response(result, 201)
        
    except Exception as e:
        logger.error(f"Bulk process salaries error: {str(e)}")
        return error_response("Failed to process bulk salaries", 500)

@salary_bp.route('/transactions', methods=['GET'])
@login_required
def get_salary_transactions():
    """Get salary transactions with optional filters"""
    try:
        # Get filter parameters
        teacher_id = request.args.get('teacher_id')
        month = request.args.get('month', type=int)
        year = request.args.get('year', type=int)
        status = request.args.get('status')
        
        # Check permissions - teachers can only see their own transactions
        current_user = request.current_user
        if current_user.get('user_type') == 'TEACHER':
            if teacher_id and teacher_id != current_user.get('user_id'):
                return error_response("Can only view your own salary transactions", 403)
            teacher_id = current_user.get('user_id')
        elif current_user.get('user_type') != 'ADMIN':
            return error_response("Insufficient permissions", 403)
        
        # Get transactions
        transactions = salary_service.get_salary_transactions(teacher_id, month, year, status)
        
        # Paginate results
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        paginated = paginate_results(transactions, page, per_page)
        
        return success_response(paginated)
        
    except Exception as e:
        logger.error(f"Get salary transactions error: {str(e)}")
        return error_response("Failed to fetch salary transactions", 500)

@salary_bp.route('/summary/<teacher_id>', methods=['GET'])
@require_own_data_or_permission(Permission.VIEW_ALL_TEACHERS)
def get_salary_summary(teacher_id):
    """Get salary summary for teacher"""
    try:
        year = request.args.get('year', datetime.now().year, type=int)
        
        summary = salary_service.get_salary_summary(teacher_id, year)
        
        if summary:
            return success_response(summary)
        else:
            return error_response("No salary data found", 404)
            
    except Exception as e:
        logger.error(f"Get salary summary error: {str(e)}")
        return error_response("Failed to fetch salary summary", 500)

@salary_bp.route('/my-summary', methods=['GET'])
@teacher_required
def get_my_salary_summary():
    """Get current teacher's salary summary"""
    try:
        teacher_id = request.current_user['user_id']
        year = request.args.get('year', datetime.now().year, type=int)
        
        summary = salary_service.get_salary_summary(teacher_id, year)
        
        if summary:
            return success_response(summary)
        else:
            return error_response("No salary data found", 404)
            
    except Exception as e:
        logger.error(f"Get my salary summary error: {str(e)}")
        return error_response("Failed to fetch salary summary", 500)

@salary_bp.route('/my-transactions', methods=['GET'])
@teacher_required
def get_my_salary_transactions():
    """Get current teacher's salary transactions"""
    try:
        teacher_id = request.current_user['user_id']
        month = request.args.get('month', type=int)
        year = request.args.get('year', type=int)
        status = request.args.get('status')
        
        transactions = salary_service.get_salary_transactions(teacher_id, month, year, status)
        
        # Paginate results
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        paginated = paginate_results(transactions, page, per_page)
        
        return success_response(paginated)
        
    except Exception as e:
        logger.error(f"Get my salary transactions error: {str(e)}")
        return error_response("Failed to fetch salary transactions", 500)

@salary_bp.route('/my-structure', methods=['GET'])
@teacher_required
def get_my_salary_structure():
    """Get current teacher's salary structure"""
    try:
        teacher_id = request.current_user['user_id']
        effective_date = request.args.get('effective_date')
        if effective_date:
            effective_date = datetime.strptime(effective_date, '%Y-%m-%d').date()
        
        salary_structure = salary_service.get_salary_structure(teacher_id, effective_date)
        
        if salary_structure:
            return success_response(salary_structure)
        else:
            return error_response("No salary structure found", 404)
            
    except Exception as e:
        logger.error(f"Get my salary structure error: {str(e)}")
        return error_response("Failed to fetch salary structure", 500)

@salary_bp.route('/statistics', methods=['GET'])
@require_permission(Permission.VIEW_REPORTS)
def get_salary_statistics():
    """Get salary statistics - Admin only"""
    try:
        month = request.args.get('month', type=int)
        year = request.args.get('year', type=int)
        
        stats = salary_service.get_salary_statistics(month, year)
        
        return success_response(stats)
        
    except Exception as e:
        logger.error(f"Get salary statistics error: {str(e)}")
        return error_response("Failed to fetch salary statistics", 500)

@salary_bp.route('/pending', methods=['GET'])
@require_permission(Permission.PROCESS_SALARY)
def get_pending_salaries():
    """Get pending salary transactions - Finance Admin only"""
    try:
        month = request.args.get('month', type=int)
        year = request.args.get('year', type=int)
        
        pending_transactions = salary_service.get_salary_transactions(
            status='PENDING', month=month, year=year
        )
        processing_transactions = salary_service.get_salary_transactions(
            status='PROCESSING', month=month, year=year
        )
        
        return success_response({
            'pending': pending_transactions,
            'processing': processing_transactions,
            'total_pending': len(pending_transactions) + len(processing_transactions)
        })
        
    except Exception as e:
        logger.error(f"Get pending salaries error: {str(e)}")
        return error_response("Failed to fetch pending salaries", 500)

@salary_bp.route('/failed', methods=['GET'])
@require_permission(Permission.PROCESS_SALARY)
def get_failed_salaries():
    """Get failed salary transactions - Finance Admin only"""
    try:
        month = request.args.get('month', type=int)
        year = request.args.get('year', type=int)
        
        failed_transactions = salary_service.get_salary_transactions(
            status='FAILED', month=month, year=year
        )
        
        return success_response({
            'failed_transactions': failed_transactions,
            'count': len(failed_transactions)
        })
        
    except Exception as e:
        logger.error(f"Get failed salaries error: {str(e)}")
        return error_response("Failed to fetch failed salaries", 500)

@salary_bp.route('/retry/<transaction_id>', methods=['POST'])
@require_permission(Permission.PROCESS_SALARY)
def retry_salary_transaction(transaction_id):
    """Retry failed salary transaction - Finance Admin only"""
    try:
        # Get transaction details
        from database.db_manager import db_manager
        
        query = "SELECT * FROM salary_transactions WHERE transaction_id = ?"
        result = db_manager.execute_query(query, (transaction_id,))
        
        if not result:
            return error_response("Transaction not found", 404)
        
        transaction = dict(result[0])
        
        if transaction['payment_status'] != 'FAILED':
            return error_response("Only failed transactions can be retried", 400)
        
        # Update retry count and status
        update_query = """
            UPDATE salary_transactions 
            SET payment_status = 'PROCESSING', retry_count = retry_count + 1,
                processed_at = ?
            WHERE transaction_id = ?
        """
        db_manager.execute_update(update_query, (datetime.now(), transaction_id))
        
        # Simulate retry processing
        success = salary_service._simulate_payment_processing(transaction_id)
        
        # Update final status
        final_status = 'SUCCESS' if success else 'FAILED'
        final_query = """
            UPDATE salary_transactions 
            SET payment_status = ?, processed_at = ?, payment_date = ?
            WHERE transaction_id = ?
        """
        payment_date = datetime.now().date() if success else None
        db_manager.execute_update(final_query, (final_status, datetime.now(), payment_date, transaction_id))
        
        # Log retry attempt
        from utils.audit_logger import audit_logger
        audit_logger.log_action(
            user_id=request.current_user['user_id'],
            user_type='ADMIN',
            action='RETRY_SALARY_TRANSACTION',
            entity_type='SALARY',
            entity_id=transaction_id,
            new_value={
                'transaction_id': transaction_id,
                'retry_successful': success,
                'new_status': final_status
            }
        )
        
        message = "Salary transaction retried successfully" if success else "Salary transaction retry failed"
        return success_response({
            'message': message,
            'success': success,
            'new_status': final_status
        })
        
    except Exception as e:
        logger.error(f"Retry salary transaction error: {str(e)}")
        return error_response("Failed to retry salary transaction", 500)

@salary_bp.route('/dashboard', methods=['GET'])
@require_permission(Permission.PROCESS_SALARY)
def get_salary_dashboard():
    """Get salary dashboard data - Finance Admin only"""
    try:
        current_month = datetime.now().month
        current_year = datetime.now().year
        
        # Get current month statistics
        current_stats = salary_service.get_salary_statistics(current_month, current_year)
        
        # Get overall statistics
        overall_stats = salary_service.get_salary_statistics()
        
        # Get pending and failed transactions
        pending_transactions = salary_service.get_salary_transactions(status='PENDING')
        failed_transactions = salary_service.get_salary_transactions(status='FAILED')
        
        dashboard_data = {
            'current_month': {
                'month': current_month,
                'year': current_year,
                'statistics': current_stats
            },
            'overall_statistics': overall_stats,
            'pending_count': len(pending_transactions),
            'failed_count': len(failed_transactions),
            'recent_transactions': salary_service.get_salary_transactions()[:10]  # Last 10 transactions
        }
        
        return success_response(dashboard_data)
        
    except Exception as e:
        logger.error(f"Get salary dashboard error: {str(e)}")
        return error_response("Failed to fetch salary dashboard", 500)

# Error handlers
@salary_bp.errorhandler(400)
def bad_request(error):
    return error_response("Bad request", 400)

@salary_bp.errorhandler(401)
def unauthorized(error):
    return error_response("Authentication required", 401)

@salary_bp.errorhandler(403)
def forbidden(error):
    return error_response("Access forbidden", 403)

@salary_bp.errorhandler(404)
def not_found(error):
    return error_response("Resource not found", 404)

@salary_bp.errorhandler(500)
def internal_error(error):
    return error_response("Internal server error", 500)