#!/usr/bin/env python3
"""
BMSIT Teacher Salary Banking System
Main Flask Application

This is the main entry point for the BMSIT Teacher Salary Banking System.
It handles secure management of teacher banking details and salary disbursements.
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
import os
import logging
from datetime import datetime

# Import configuration
from config import get_config

# Import database
from database.db_manager import db_manager

# Import security modules
from security.authentication import auth_manager
from security.authorization import auth_manager as auth_auth_manager

# Import route blueprints
from modules.teachers.routes import teacher_bp
from modules.banking.routes import banking_bp
from modules.salary.routes import salary_bp
from modules.admin.routes import admin_bp

# Import utilities
from utils.helpers import success_response, error_response
from utils.audit_logger import audit_logger

def create_app(config_name='default'):
    """Application factory pattern"""
    
    app = Flask(__name__)
    
    # Load configuration
    config_class = get_config()
    app.config.from_object(config_class)
    
    # Initialize extensions
    CORS(app, origins=['http://localhost:3000', 'https://banking.bmsit.in'])
    
    # Setup logging
    setup_logging(app)
    
    # Initialize database
    try:
        db_manager.init_database()
        app.logger.info("Database initialized successfully")
    except Exception as e:
        app.logger.error(f"Database initialization failed: {str(e)}")
    
    # Register blueprints
    app.register_blueprint(teacher_bp)
    app.register_blueprint(banking_bp)
    app.register_blueprint(salary_bp)
    app.register_blueprint(admin_bp)
    
    # Register routes
    register_routes(app)
    
    # Register error handlers
    register_error_handlers(app)
    
    # Add security headers
    setup_security_headers(app)
    
    # Initialize configuration
    config_class.init_app(app)
    
    app.logger.info("BMSIT Banking System started successfully")
    return app

def setup_logging(app):
    """Setup application logging"""
    
    # Create logs directory if it doesn't exist
    os.makedirs('logs', exist_ok=True)
    
    # Configure logging
    log_level = getattr(logging, app.config.get('LOG_LEVEL', 'INFO'))
    
    # File handler
    file_handler = logging.FileHandler(f"logs/{app.config.get('LOG_FILE', 'bmsit_banking.log')}")
    file_handler.setLevel(log_level)
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    
    # Formatter
    formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)s in %(module)s: %(message)s'
    )
    
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    # Add handlers to app logger
    app.logger.addHandler(file_handler)
    app.logger.addHandler(console_handler)
    app.logger.setLevel(log_level)
    
    # Silence werkzeug logger in production
    if not app.debug:
        logging.getLogger('werkzeug').setLevel(logging.WARNING)

def register_routes(app):
    """Register application routes"""
    
    @app.before_request
    def verify_jwt_token():
        """Verify JWT token and set current_user"""
        from flask import request
        
        # Skip auth for public routes
        public_routes = [
            '/', '/login', '/health', '/docs', '/api/auth/login',
            '/api/auth/refresh', '/static', '/favicon.ico'
        ]
        
        # Check if current path is public
        if request.path in public_routes or request.path.startswith('/static'):
            return
        
        # Also skip for admin page routes (they handle auth via JS)
        if request.path.startswith('/admin/') or request.path.startswith('/teacher/'):
            return
        
        # For API routes, verify JWT token
        if request.path.startswith('/api/'):
            auth_header = request.headers.get('Authorization')
            if not auth_header:
                request.current_user = None
                return
            
            try:
                # Extract token
                parts = auth_header.split()
                if parts[0].lower() != 'bearer' or len(parts) != 2:
                    request.current_user = None
                    return
                
                token = parts[1]
                
                # Verify token
                from security.authentication import auth_manager
                is_valid, payload = auth_manager.verify_token(token)
                
                if is_valid:
                    request.current_user = {
                        'user_id': payload.get('user_id'),
                        'user_type': payload.get('user_type'),
                        'email': payload.get('email'),
                        'role': payload.get('role')
                    }
                else:
                    request.current_user = None
            except Exception as e:
                app.logger.error(f"JWT verification error: {str(e)}")
                request.current_user = None
    
    @app.route('/')
    def index():
        """Application index route"""
        from flask import render_template
        return render_template('index.html')
    
    @app.route('/login')
    def login_page():
        """Login page route"""
        from flask import render_template
        return render_template('auth/login.html')
    
    @app.route('/admin')
    def admin_redirect():
        """Redirect to admin dashboard"""
        from flask import redirect, url_for
        return redirect('/admin/dashboard')
    
    @app.route('/admin/dashboard')
    def admin_dashboard():
        """Admin dashboard page"""
        from flask import render_template, request, redirect, url_for
        
        # Check if user has valid token in localStorage (this will be handled by frontend JS)
        # For now, render the template and let frontend handle authentication
        return render_template('admin/dashboard.html')
    
    @app.route('/teacher/dashboard')
    def teacher_dashboard():
        """Teacher dashboard page"""
        from flask import render_template
        return render_template('teacher/dashboard.html')
    
    @app.route('/teacher/profile')
    def teacher_profile():
        """Teacher profile page"""
        from flask import render_template
        return render_template('teacher/profile.html')
    
    @app.route('/teacher/banking')
    def teacher_banking():
        """Teacher banking page"""
        from flask import render_template
        return render_template('teacher/banking.html')
    
    @app.route('/teacher/salary')
    def teacher_salary():
        """Teacher salary page"""
        from flask import render_template
        return render_template('teacher/salary.html')
    
    @app.route('/teacher/documents')
    def teacher_documents():
        """Teacher documents page"""
        from flask import render_template
        return render_template('teacher/documents.html')
    
    @app.route('/admin/teachers')
    def admin_teachers_list():
        """Admin teachers management page"""
        from flask import render_template
        return render_template('admin/teachers.html')
    
    @app.route('/admin/teachers/new')
    def admin_teachers_new():
        """Add new teacher page"""
        from flask import render_template
        return render_template('admin/teachers_new.html')
    
    @app.route('/admin/salary/process')
    def admin_salary_process():
        """Salary processing page"""
        from flask import render_template
        return render_template('admin/salary_process.html')
    
    @app.route('/admin/salary-structures')
    def admin_salary_structures():
        """Salary structures management page"""
        from flask import render_template
        return render_template('admin/salary_structures.html')
    
    @app.route('/admin/banking/pending')
    def admin_banking_pending():
        """Banking verification page"""
        from flask import render_template
        return render_template('admin/banking_pending.html')
    
    @app.route('/admin/reports')
    def admin_reports():
        """Reports page"""
        from flask import render_template
        return render_template('admin/reports.html')
    
    @app.route('/dashboard')
    def dashboard_redirect():
        """Redirect to appropriate dashboard based on user context"""
        from flask import redirect
        # For now, redirect to login - in a real app, this would check user session
        return redirect('/login')
    
    @app.route('/docs')
    def api_docs():
        """API Documentation"""
        return jsonify({
            'name': 'BMSIT Teacher Salary Banking System API',
            'version': '1.0.0',
            'description': 'Secure banking details management for BMSIT teachers',
            'status': 'active',
            'timestamp': datetime.now().isoformat(),
            'endpoints': {
                'authentication': '/api/auth',
                'teachers': '/api/teachers',
                'banking': '/api/banking',
                'salary': '/api/salary',
                'admin': '/api/admin',
                'health': '/health'
            }
        })
    
    @app.route('/socket.io/')
    def socket_io_fallback():
        """Handle socket.io requests (not implemented)"""
        return jsonify({'error': 'WebSocket not implemented'}), 404
    
    @app.route('/health')
    def health_check():
        """Health check endpoint"""
        try:
            # Test database connectivity
            db_manager.execute_query("SELECT 1")
            
            return success_response({
                'status': 'healthy',
                'database': 'connected',
                'timestamp': datetime.now().isoformat(),
                'version': '1.0.0'
            })
            
        except Exception as e:
            app.logger.error(f"Health check failed: {str(e)}")
            return error_response("Service unhealthy", 503, {
                'database': 'disconnected',
                'error': str(e)
            })
    
    @app.route('/api/auth/login', methods=['POST'])
    def login():
        """User login endpoint"""
        try:
            data = request.get_json()
            if not data:
                return error_response("No data provided", 400)
            
            login_type = data.get('type', 'teacher')  # 'teacher' or 'admin'
            
            if login_type == 'teacher':
                email = data.get('email')
                password = data.get('password')
                
                if not email or not password:
                    return error_response("Email and password are required", 400)
                
                # Authenticate teacher
                is_authenticated, user_info = auth_manager.authenticate_teacher(email, password)
                
                if is_authenticated:
                    # Generate tokens
                    access_token, refresh_token = auth_manager.generate_tokens(user_info)
                    
                    # Log successful login
                    audit_logger.log_action(
                        user_id=user_info['teacher_id'],
                        user_type='TEACHER',
                        action='LOGIN',
                        entity_type='AUTH',
                        entity_id=user_info['teacher_id']
                    )
                    
                    return success_response({
                        'user': user_info,
                        'access_token': access_token,
                        'refresh_token': refresh_token,
                        'expires_in': 24 * 60 * 60  # 24 hours in seconds
                    })
                else:
                    return error_response("Invalid email or password", 401)
            
            elif login_type == 'admin':
                username = data.get('username')
                password = data.get('password')
                
                if not username or not password:
                    return error_response("Username and password are required", 400)
                
                # Authenticate admin
                is_authenticated, user_info = auth_manager.authenticate_admin(username, password)
                
                if is_authenticated:
                    # Generate tokens
                    access_token, refresh_token = auth_manager.generate_tokens(user_info)
                    
                    # Log successful login
                    audit_logger.log_action(
                        user_id=user_info['admin_id'],
                        user_type='ADMIN',
                        action='LOGIN',
                        entity_type='AUTH',
                        entity_id=user_info['admin_id']
                    )
                    
                    return success_response({
                        'user': user_info,
                        'access_token': access_token,
                        'refresh_token': refresh_token,
                        'expires_in': 24 * 60 * 60
                    })
                else:
                    return error_response("Invalid username or password", 401)
            
            else:
                return error_response("Invalid login type", 400)
                
        except Exception as e:
            app.logger.error(f"Login error: {str(e)}")
            return error_response("Login failed", 500)
    
    @app.route('/api/auth/refresh', methods=['POST'])
    def refresh_token():
        """Refresh access token"""
        try:
            data = request.get_json()
            if not data:
                return error_response("No data provided", 400)
            
            refresh_token = data.get('refresh_token')
            if not refresh_token:
                return error_response("Refresh token is required", 400)
            
            # Generate new access token
            new_access_token = auth_manager.refresh_access_token(refresh_token)
            
            if new_access_token:
                return success_response({
                    'access_token': new_access_token,
                    'expires_in': 24 * 60 * 60
                })
            else:
                return error_response("Invalid or expired refresh token", 401)
                
        except Exception as e:
            app.logger.error(f"Token refresh error: {str(e)}")
            return error_response("Token refresh failed", 500)
    
    @app.route('/api/auth/validate', methods=['POST'])
    def validate_token():
        """Validate access token"""
        try:
            auth_header = request.headers.get('Authorization')
            if not auth_header or not auth_header.startswith('Bearer '):
                return error_response("Missing or invalid authorization header", 401)
            
            token = auth_header.split(' ')[1]
            is_valid, payload = auth_manager.verify_token(token)
            
            if is_valid:
                return success_response({
                    'valid': True,
                    'user': payload
                })
            else:
                return error_response("Invalid or expired token", 401)
                
        except Exception as e:
            app.logger.error(f"Token validation error: {str(e)}")
            return error_response("Token validation failed", 500)
    
    @app.route('/api/auth/logout', methods=['POST'])
    def logout():
        """User logout endpoint"""
        try:
            auth_header = request.headers.get('Authorization')
            if auth_header and auth_header.startswith('Bearer '):
                token = auth_header.split(' ')[1]
                is_valid, payload = auth_manager.verify_token(token)
                
                if is_valid:
                    # Log logout
                    audit_logger.log_action(
                        user_id=payload.get('user_id'),
                        user_type=payload.get('user_type'),
                        action='LOGOUT',
                        entity_type='AUTH',
                        entity_id=payload.get('user_id')
                    )
            
            return success_response({'message': 'Logged out successfully'})
            
        except Exception as e:
            app.logger.error(f"Logout error: {str(e)}")
            return success_response({'message': 'Logged out successfully'})  # Always succeed for logout

def setup_security_headers(app):
    """Setup security headers for all responses"""
    
    @app.after_request
    def set_security_headers(response):
        # X-Frame-Options: Prevent clickjacking
        response.headers['X-Frame-Options'] = 'DENY'
        
        # X-Content-Type-Options: Prevent MIME sniffing
        response.headers['X-Content-Type-Options'] = 'nosniff'
        
        # X-XSS-Protection: Enable XSS filtering
        response.headers['X-XSS-Protection'] = '1; mode=block'
        
        # Content Security Policy: Restrict resource loading
        response.headers['Content-Security-Policy'] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com; "
            "img-src 'self' data:; "
            "font-src 'self' https://cdnjs.cloudflare.com; "
            "connect-src 'self'"
        )
        
        # Referrer Policy: Control referrer information
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        # Permissions Policy: Control browser features
        response.headers['Permissions-Policy'] = 'geolocation=(), microphone=(), camera=()'
        
        return response

def register_error_handlers(app):
    """Register application error handlers"""
    
    @app.errorhandler(400)
    def bad_request(error):
        return error_response("Bad request", 400)
    
    @app.errorhandler(401)
    def unauthorized(error):
        return error_response("Authentication required", 401)
    
    @app.errorhandler(403)
    def forbidden(error):
        return error_response("Access forbidden", 403)
    
    @app.errorhandler(404)
    def not_found(error):
        return error_response("Resource not found", 404)
    
    @app.errorhandler(405)
    def method_not_allowed(error):
        return error_response("Method not allowed", 405)
    
    @app.errorhandler(429)
    def too_many_requests(error):
        return error_response("Too many requests", 429)
    
    @app.errorhandler(500)
    def internal_error(error):
        app.logger.error(f"Internal server error: {str(error)}")
        return error_response("Internal server error", 500)
    
    @app.errorhandler(Exception)
    def handle_exception(error):
        app.logger.error(f"Unhandled exception: {str(error)}")
        return error_response("An unexpected error occurred", 500)

# Create application instance
app = create_app()

if __name__ == '__main__':
    """Run the application"""
    
    # Development server configuration
    host = os.environ.get('HOST', '0.0.0.0')  # Listen on all interfaces
    port = int(os.environ.get('PORT', 3003))
    debug = os.environ.get('DEBUG', 'True').lower() == 'true'
    
    # Get network IP for display
    import subprocess
    try:
        network_ip = subprocess.check_output(
            ["ifconfig | grep 'inet ' | grep -v 127.0.0.1 | awk '{print $2}' | head -1"], 
            shell=True, text=True
        ).strip()
    except:
        network_ip = "Unable to detect"
    
    print(f"""
    ╔══════════════════════════════════════════════════════════════╗
    ║                BMSIT Teacher Salary Banking System            ║
    ║                     Starting Development Server              ║
    ╠══════════════════════════════════════════════════════════════╣
    ║  🏠 Host:       0.0.0.0 (All interfaces)                    ║
    ║  🔌 Port:       {port}                                       ║
    ║  🐛 Debug:      {debug}                                      ║
    ║  📊 Database:   SQLite3 (Encrypted)                         ║
    ║  🔐 Security:   AES-256-CBC Encryption                      ║
    ╠══════════════════════════════════════════════════════════════╣
    ║  📱 Local:      http://localhost:{port}                     ║
    ║  🌐 Network:    http://{network_ip}:{port}                   ║
    ║  📚 Docs:       http://localhost:{port}/docs                 ║
    ║  🏥 Health:     http://localhost:{port}/health               ║
    ╚══════════════════════════════════════════════════════════════╝
    
    🚀 Server starting...
    """)
    
    app.run(
        host=host,
        port=port,
        debug=debug,
        threaded=True
    )