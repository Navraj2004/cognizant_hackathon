from flask import Blueprint, request, jsonify
from security.authentication import login_required, admin_required, teacher_required
from security.authorization import require_permission, require_own_data_or_permission, Permission
from modules.teachers.services import teacher_service
from utils.helpers import success_response, error_response, paginate_results
import logging

logger = logging.getLogger(__name__)

teacher_bp = Blueprint('teachers', __name__, url_prefix='/api/teachers')

@teacher_bp.route('/register', methods=['POST'])
@admin_required(['HR_ADMIN', 'SUPER_ADMIN'])
def register_teacher():
    """Register new teacher - Admin only"""
    try:
        data = request.get_json()
        if not data:
            return error_response("No data provided", 400)
        
        # Create teacher
        success, teacher_id, message = teacher_service.create_teacher(
            data, request.current_user['user_id']
        )
        
        if success:
            return success_response({
                'teacher_id': teacher_id,
                'message': message
            }, 201)
        else:
            return error_response(message, 400)
            
    except Exception as e:
        logger.error(f"Teacher registration error: {str(e)}")
        return error_response("Registration failed", 500)

@teacher_bp.route('/', methods=['GET'])
@require_permission(Permission.VIEW_ALL_TEACHERS)
def get_all_teachers():
    """Get all teachers - Admin only"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        active_only = request.args.get('active_only', 'true').lower() == 'true'
        
        # Check if caller is admin to apply masking
        current_user = request.current_user
        is_admin = current_user.get('user_type') == 'ADMIN'
        
        teachers = teacher_service.get_all_teachers(active_only, mask_for_admin=is_admin)
        
        # Paginate results
        paginated = paginate_results(teachers, page, per_page)
        
        return success_response(paginated)
        
    except Exception as e:
        logger.error(f"Get all teachers error: {str(e)}")
        return error_response("Failed to fetch teachers", 500)

@teacher_bp.route('/search', methods=['GET'])
@require_permission(Permission.VIEW_ALL_TEACHERS)
def search_teachers():
    """Search teachers - Admin only"""
    try:
        search_term = request.args.get('q', '')
        department = request.args.get('department')
        designation = request.args.get('designation')
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        
        filters = {}
        if department:
            filters['department'] = department
        if designation:
            filters['designation'] = designation
        if date_from:
            filters['date_from'] = date_from
        if date_to:
            filters['date_to'] = date_to
        
        teachers = teacher_service.search_teachers(search_term, filters)
        
        return success_response({
            'teachers': teachers,
            'count': len(teachers)
        })
        
    except Exception as e:
        logger.error(f"Teacher search error: {str(e)}")
        return error_response("Search failed", 500)

@teacher_bp.route('/<teacher_id>', methods=['GET'])
@require_own_data_or_permission(Permission.VIEW_ALL_TEACHERS)
def get_teacher(teacher_id):
    """Get teacher by ID - Own data or admin permission required"""
    try:
        teacher = teacher_service.get_teacher_by_id(teacher_id)
        
        if not teacher:
            return error_response("Teacher not found", 404)
        
        return success_response(teacher)
        
    except Exception as e:
        logger.error(f"Get teacher error: {str(e)}")
        return error_response("Failed to fetch teacher", 500)

@teacher_bp.route('/<teacher_id>/profile', methods=['PUT'])
@require_own_data_or_permission(Permission.EDIT_TEACHER_DATA)
def update_teacher_profile(teacher_id):
    """Update teacher profile - Own data or admin permission required"""
    try:
        data = request.get_json()
        if not data:
            return error_response("No data provided", 400)
        
        # Update profile
        success, message = teacher_service.update_teacher_profile(
            teacher_id, data, request.current_user['user_id']
        )
        
        if success:
            return success_response({'message': message})
        else:
            return error_response(message, 400)
            
    except Exception as e:
        logger.error(f"Teacher profile update error: {str(e)}")
        return error_response("Profile update failed", 500)

@teacher_bp.route('/<teacher_id>/password', methods=['PUT'])
@teacher_required
def change_password(teacher_id):
    """Change teacher password - Teacher only (own data)"""
    try:
        # Ensure teacher can only change their own password
        if request.current_user['user_id'] != teacher_id:
            return error_response("Can only change your own password", 403)
        
        data = request.get_json()
        if not data:
            return error_response("No data provided", 400)
        
        old_password = data.get('old_password')
        new_password = data.get('new_password')
        
        if not old_password or not new_password:
            return error_response("Old and new passwords are required", 400)
        
        # Change password
        success, message = teacher_service.change_password(
            teacher_id, old_password, new_password
        )
        
        if success:
            return success_response({'message': message})
        else:
            return error_response(message, 400)
            
    except Exception as e:
        logger.error(f"Password change error: {str(e)}")
        return error_response("Password change failed", 500)

@teacher_bp.route('/<teacher_id>/deactivate', methods=['PUT'])
@admin_required(['HR_ADMIN', 'SUPER_ADMIN'])
def deactivate_teacher(teacher_id):
    """Deactivate teacher account - Admin only"""
    try:
        success, message = teacher_service.deactivate_teacher(
            teacher_id, request.current_user['user_id']
        )
        
        if success:
            return success_response({'message': message})
        else:
            return error_response(message, 400)
            
    except Exception as e:
        logger.error(f"Teacher deactivation error: {str(e)}")
        return error_response("Deactivation failed", 500)

@teacher_bp.route('/statistics', methods=['GET'])
@require_permission(Permission.VIEW_REPORTS)
def get_teacher_statistics():
    """Get teacher statistics - Admin only"""
    try:
        stats = teacher_service.get_teacher_statistics()
        return success_response(stats)
        
    except Exception as e:
        logger.error(f"Get teacher statistics error: {str(e)}")
        return error_response("Failed to fetch statistics", 500)

@teacher_bp.route('/profile', methods=['GET'])
@teacher_required
def get_my_profile():
    """Get current teacher's profile"""
    try:
        teacher_id = request.current_user['user_id']
        teacher = teacher_service.get_teacher_by_id(teacher_id, for_own_view=True)
        
        if not teacher:
            return error_response("Profile not found", 404)
        
        return success_response(teacher)
        
    except Exception as e:
        logger.error(f"Get my profile error: {str(e)}")
        return error_response("Failed to fetch profile", 500)

@teacher_bp.route('/profile', methods=['PUT'])
@teacher_required
def update_my_profile():
    """Update current teacher's profile"""
    try:
        teacher_id = request.current_user['user_id']
        data = request.get_json()
        
        if not data:
            return error_response("No data provided", 400)
        
        # Update profile
        success, message = teacher_service.update_teacher_profile(
            teacher_id, data, teacher_id
        )
        
        if success:
            return success_response({'message': message})
        else:
            return error_response(message, 400)
            
    except Exception as e:
        logger.error(f"Update my profile error: {str(e)}")
        return error_response("Profile update failed", 500)

@teacher_bp.route('/departments', methods=['GET'])
@login_required
def get_departments():
    """Get list of departments"""
    try:
        # Get unique departments from teachers table
        query = "SELECT DISTINCT department FROM teachers WHERE is_active = 1 ORDER BY department"
        from database.db_manager import db_manager
        results = db_manager.execute_query(query)
        
        departments = [row['department'] for row in results]
        
        return success_response({'departments': departments})
        
    except Exception as e:
        logger.error(f"Get departments error: {str(e)}")
        return error_response("Failed to fetch departments", 500)

@teacher_bp.route('/designations', methods=['GET'])
@login_required
def get_designations():
    """Get list of designations"""
    try:
        # Get unique designations from teachers table
        query = "SELECT DISTINCT designation FROM teachers WHERE is_active = 1 ORDER BY designation"
        from database.db_manager import db_manager
        results = db_manager.execute_query(query)
        
        designations = [row['designation'] for row in results]
        
        return success_response({'designations': designations})
        
    except Exception as e:
        logger.error(f"Get designations error: {str(e)}")
        return error_response("Failed to fetch designations", 500)

# Error handlers
@teacher_bp.errorhandler(400)
def bad_request(error):
    return error_response("Bad request", 400)

@teacher_bp.errorhandler(401)
def unauthorized(error):
    return error_response("Authentication required", 401)

@teacher_bp.errorhandler(403)
def forbidden(error):
    return error_response("Access forbidden", 403)

@teacher_bp.errorhandler(404)
def not_found(error):
    return error_response("Resource not found", 404)

@teacher_bp.errorhandler(500)
def internal_error(error):
    return error_response("Internal server error", 500)