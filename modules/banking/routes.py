from flask import Blueprint, request, jsonify
from security.authentication import login_required, admin_required, teacher_required
from security.authorization import require_permission, require_own_data_or_permission, Permission
from modules.banking.services import banking_service
from utils.helpers import success_response, error_response, paginate_results
import logging

logger = logging.getLogger(__name__)

banking_bp = Blueprint('banking', __name__, url_prefix='/api/banking')

@banking_bp.route('/add', methods=['POST'])
@login_required
def add_banking_details():
    """Add banking details for teacher"""
    try:
        data = request.get_json()
        if not data:
            return error_response("No data provided", 400)
        
        # Teachers can only add their own banking details
        teacher_id = data.get('teacher_id')
        current_user = request.current_user
        
        if current_user.get('user_type') == 'TEACHER':
            if teacher_id != current_user.get('user_id'):
                return error_response("Can only add your own banking details", 403)
        elif current_user.get('user_type') != 'ADMIN':
            return error_response("Insufficient permissions", 403)
        
        success, banking_id, message = banking_service.add_banking_details(
            teacher_id, data, current_user['user_id']
        )
        
        if success:
            return success_response({
                'banking_id': banking_id,
                'message': message
            }, 201)
        else:
            return error_response(message, 400)
            
    except Exception as e:
        logger.error(f"Add banking details error: {str(e)}")
        return error_response("Failed to add banking details", 500)

@banking_bp.route('/<teacher_id>', methods=['GET'])
@require_own_data_or_permission(Permission.MANAGE_BANKING)
def get_banking_details(teacher_id):
    """Get banking details for teacher"""
    try:
        banking_id = request.args.get('banking_id', type=int)
        
        # Check if teacher is viewing their own data
        current_user = request.current_user
        is_own_view = current_user.get('user_id') == teacher_id and current_user.get('user_type') == 'TEACHER'
        
        banking_details = banking_service.get_banking_details(teacher_id, banking_id, for_own_view=is_own_view)
        
        return success_response({
            'banking_details': banking_details,
            'count': len(banking_details)
        })
        
    except Exception as e:
        logger.error(f"Get banking details error: {str(e)}")
        return error_response("Failed to fetch banking details", 500)

@banking_bp.route('/<int:banking_id>', methods=['PUT'])
@login_required
def update_banking_details(banking_id):
    """Update banking details"""
    try:
        data = request.get_json()
        if not data:
            return error_response("No data provided", 400)
        
        # Get banking details to check ownership
        current_query = "SELECT teacher_id FROM banking_details WHERE id = ?"
        from database.db_manager import db_manager
        result = db_manager.execute_query(current_query, (banking_id,))
        
        if not result:
            return error_response("Banking details not found", 404)
        
        teacher_id = result[0]['teacher_id']
        current_user = request.current_user
        
        # Check permissions
        if current_user.get('user_type') == 'TEACHER':
            if teacher_id != current_user.get('user_id'):
                return error_response("Can only update your own banking details", 403)
        elif current_user.get('user_type') != 'ADMIN':
            return error_response("Insufficient permissions", 403)
        
        success, message = banking_service.update_banking_details(
            banking_id, data, current_user['user_id']
        )
        
        if success:
            return success_response({'message': message})
        else:
            return error_response(message, 400)
            
    except Exception as e:
        logger.error(f"Update banking details error: {str(e)}")
        return error_response("Update failed", 500)

@banking_bp.route('/<int:banking_id>/verify', methods=['PUT'])
@require_permission(Permission.MANAGE_BANKING)
def verify_banking_details(banking_id):
    """Verify banking details - Admin only"""
    try:
        data = request.get_json() or {}
        remarks = data.get('remarks', '')
        
        success, message = banking_service.verify_banking_details(
            banking_id, request.current_user['user_id'], remarks
        )
        
        if success:
            return success_response({'message': message})
        else:
            return error_response(message, 400)
            
    except Exception as e:
        logger.error(f"Verify banking details error: {str(e)}")
        return error_response("Verification failed", 500)

@banking_bp.route('/<int:banking_id>', methods=['DELETE'])
@login_required
def delete_banking_details(banking_id):
    """Delete banking details"""
    try:
        # Get banking details to check ownership
        current_query = "SELECT teacher_id FROM banking_details WHERE id = ?"
        from database.db_manager import db_manager
        result = db_manager.execute_query(current_query, (banking_id,))
        
        if not result:
            return error_response("Banking details not found", 404)
        
        teacher_id = result[0]['teacher_id']
        current_user = request.current_user
        
        # Check permissions
        if current_user.get('user_type') == 'TEACHER':
            if teacher_id != current_user.get('user_id'):
                return error_response("Can only delete your own banking details", 403)
        elif current_user.get('user_type') != 'ADMIN':
            return error_response("Insufficient permissions", 403)
        
        success, message = banking_service.delete_banking_details(
            banking_id, current_user['user_id']
        )
        
        if success:
            return success_response({'message': message})
        else:
            return error_response(message, 400)
            
    except Exception as e:
        logger.error(f"Delete banking details error: {str(e)}")
        return error_response("Deletion failed", 500)

@banking_bp.route('/<int:banking_id>/set-primary', methods=['PUT'])
@teacher_required
def set_primary_account(banking_id):
    """Set banking account as primary - Teacher only"""
    try:
        teacher_id = request.current_user['user_id']
        
        success, message = banking_service.set_primary_account(banking_id, teacher_id)
        
        if success:
            return success_response({'message': message})
        else:
            return error_response(message, 400)
            
    except Exception as e:
        logger.error(f"Set primary account error: {str(e)}")
        return error_response("Set primary failed", 500)

@banking_bp.route('/all', methods=['GET'])
@require_permission(Permission.MANAGE_BANKING)
def get_all_banking_details():
    """Get all banking details - Admin only"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        verified = request.args.get('verified')
        department = request.args.get('department')
        
        filters = {}
        if verified is not None:
            filters['verified'] = verified.lower() == 'true'
        if department:
            filters['department'] = department
        
        banking_details = banking_service.get_all_banking_details_for_admin(filters)
        
        # Paginate results
        paginated = paginate_results(banking_details, page, per_page)
        
        return success_response(paginated)
        
    except Exception as e:
        logger.error(f"Get all banking details error: {str(e)}")
        return error_response("Failed to fetch banking details", 500)

@banking_bp.route('/statistics', methods=['GET'])
@require_permission(Permission.VIEW_REPORTS)
def get_banking_statistics():
    """Get banking statistics - Admin only"""
    try:
        stats = banking_service.get_banking_statistics()
        return success_response(stats)
        
    except Exception as e:
        logger.error(f"Get banking statistics error: {str(e)}")
        return error_response("Failed to fetch statistics", 500)

@banking_bp.route('/my-details', methods=['GET'])
@teacher_required
def get_my_banking_details():
    """Get current teacher's banking details"""
    try:
        teacher_id = request.current_user['user_id']
        banking_details = banking_service.get_banking_details(teacher_id)
        
        return success_response({
            'banking_details': banking_details,
            'count': len(banking_details)
        })
        
    except Exception as e:
        logger.error(f"Get my banking details error: {str(e)}")
        return error_response("Failed to fetch banking details", 500)

@banking_bp.route('/my-primary', methods=['GET'])
@teacher_required
def get_my_primary_banking():
    """Get current teacher's primary banking details"""
    try:
        teacher_id = request.current_user['user_id']
        primary_banking = banking_service.get_primary_banking_details(teacher_id)
        
        if primary_banking:
            return success_response(primary_banking)
        else:
            return error_response("No primary banking details found", 404)
        
    except Exception as e:
        logger.error(f"Get my primary banking error: {str(e)}")
        return error_response("Failed to fetch primary banking details", 500)

# Error handlers
@banking_bp.errorhandler(400)
def bad_request(error):
    return error_response("Bad request", 400)

@banking_bp.errorhandler(401)
def unauthorized(error):
    return error_response("Authentication required", 401)

@banking_bp.errorhandler(403)
def forbidden(error):
    return error_response("Access forbidden", 403)

@banking_bp.errorhandler(404)
def not_found(error):
    return error_response("Resource not found", 404)

@banking_bp.errorhandler(500)
def internal_error(error):
    return error_response("Internal server error", 500)