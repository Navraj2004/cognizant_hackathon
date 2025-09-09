#!/usr/bin/env python3
"""
BMSIT Banking System - Admin Initialization Script
Creates the first super admin user for system access
"""

import os
import sys
from datetime import datetime

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database.db_manager import db_manager
from security.encryption import encryption_manager
from utils.audit_logger import audit_logger

def create_super_admin():
    """Create the first super admin user"""
    
    print("\n" + "="*60)
    print("🔐 BMSIT Banking System - Admin Initialization")
    print("="*60)
    
    try:
        # Check if any admin users already exist
        existing_query = "SELECT COUNT(*) as count FROM admin_users"
        result = db_manager.execute_query(existing_query)
        
        if result and result[0]['count'] > 0:
            print("❌ Admin users already exist in the system!")
            print("\nExisting admin users:")
            
            list_query = "SELECT admin_id, username, full_name, role, is_active FROM admin_users"
            admins = db_manager.execute_query(list_query)
            
            for admin in admins:
                status = "Active" if admin['is_active'] else "Inactive"
                print(f"   • {admin['username']} ({admin['full_name']}) - {admin['role']} - {status}")
            
            print("\nUse existing credentials or delete admin users from database to create new ones.")
            return False
        
        print("🚀 Creating the first Super Admin user...\n")
        
        # Default admin credentials
        admin_data = {
            'username': 'admin',
            'email': 'admin@bmsit.in',
            'full_name': 'System Administrator',
            'role': 'SUPER_ADMIN',
            'password': 'BMSIT@2024'  # Strong default password
        }
        
        # Generate admin ID
        admin_id = encryption_manager.generate_secure_id("ADMIN_")
        
        # Hash password
        password_hash, salt = encryption_manager.hash_password(admin_data['password'])
        
        # Super admin permissions (has all permissions)
        permissions = {
            "all_permissions": True
        }
        import json
        permissions_json = json.dumps(permissions)
        
        # Insert admin user
        insert_query = """
            INSERT INTO admin_users (
                admin_id, username, email, full_name, role, password_hash, 
                salt, permissions, is_active, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        params = (
            admin_id,
            admin_data['username'],
            admin_data['email'],
            admin_data['full_name'],
            admin_data['role'],
            password_hash,
            salt,
            permissions_json,
            True,  # is_active
            datetime.now()
        )
        
        db_manager.execute_insert(insert_query, params)
        
        # Log the creation
        audit_logger.log_action(
            user_id="SYSTEM",
            user_type="SYSTEM",
            action="CREATE_SUPER_ADMIN",
            entity_type="ADMIN",
            entity_id=admin_id,
            new_value={
                'admin_id': admin_id,
                'username': admin_data['username'],
                'role': admin_data['role']
            }
        )
        
        print("✅ Super Admin user created successfully!")
        print("\n" + "="*60)
        print("🔑 LOGIN CREDENTIALS")
        print("="*60)
        print(f"Username: {admin_data['username']}")
        print(f"Password: {admin_data['password']}")
        print(f"Role:     {admin_data['role']}")
        print(f"Email:    {admin_data['email']}")
        print("="*60)
        
        print(f"\n🌐 Access the system at: http://localhost:3000/login")
        print("   Select 'Admin' login type and use the credentials above")
        
        print(f"\n📊 Admin Dashboard: http://localhost:3000/admin/dashboard")
        
        print("\n⚠️  IMPORTANT SECURITY NOTES:")
        print("   • Change the default password after first login")
        print("   • This password grants full system access")
        print("   • Keep these credentials secure")
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating admin user: {str(e)}")
        return False

def create_demo_teacher():
    """Create a demo teacher for testing"""
    
    print("\n" + "-"*60)
    print("👨‍🏫 Creating Demo Teacher Account")
    print("-"*60)
    
    try:
        # Check if demo teacher already exists
        existing_query = "SELECT COUNT(*) as count FROM teachers WHERE email = 'demo.teacher@bmsit.in'"
        result = db_manager.execute_query(existing_query)
        
        if result and result[0]['count'] > 0:
            print("Demo teacher already exists!")
            return
        
        # Demo teacher data
        teacher_data = {
            'first_name': 'Demo',
            'last_name': 'Teacher',
            'email': 'demo.teacher@bmsit.in',
            'phone': '9876543210',
            'department': 'Computer Science and Engineering',
            'designation': 'Assistant Professor',
            'date_of_joining': '2024-01-01',
            'employee_code': 'BMSIT2024999',
            'password': 'Teacher@123',
            'pan': 'ABCDE1234F',
            'aadhaar': '123456789012'
        }
        
        # Import teacher service
        from modules.teachers.services import teacher_service
        
        success, teacher_id, message = teacher_service.create_teacher(teacher_data, "SYSTEM")
        
        if success:
            print(f"✅ Demo teacher created: {teacher_id}")
            print(f"   Email: {teacher_data['email']}")
            print(f"   Password: {teacher_data['password']}")
        else:
            print(f"❌ Failed to create demo teacher: {message}")
            
    except Exception as e:
        print(f"❌ Error creating demo teacher: {str(e)}")

if __name__ == "__main__":
    print("Initializing BMSIT Banking System...")
    
    # Initialize database
    db_manager.init_database()
    
    # Create super admin
    admin_created = create_super_admin()
    
    # Create demo teacher
    if admin_created:
        create_demo_teacher()
    
    print("\n🎉 System initialization complete!")
    print("You can now start the Flask application and login.")
    print("\nTo start the server: python3 app.py")