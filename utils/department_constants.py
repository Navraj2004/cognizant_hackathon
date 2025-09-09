#!/usr/bin/env python3
"""
Department and Designation Constants
Standardized values for use across the entire BMSIT system
"""

# Standard department names (full names)
DEPARTMENTS = [
    'Computer Science and Engineering',
    'Electronics and Communication Engineering', 
    'Mechanical Engineering',
    'Civil Engineering',
    'Information Science and Engineering',
    'Electrical and Electronics Engineering'
]

# Short department codes
DEPARTMENT_CODES = {
    'Computer Science and Engineering': 'CSE',
    'Electronics and Communication Engineering': 'ECE',
    'Mechanical Engineering': 'ME',
    'Civil Engineering': 'CE',
    'Information Science and Engineering': 'ISE',
    'Electrical and Electronics Engineering': 'EEE'
}

# Reverse mapping for lookups
CODE_TO_DEPARTMENT = {v: k for k, v in DEPARTMENT_CODES.items()}

# Standard designations (in hierarchy order)
DESIGNATIONS = [
    'Professor',
    'Associate Professor', 
    'Assistant Professor',
    'Lecturer'
]

# Designation hierarchy levels (for sorting/comparisons)
DESIGNATION_LEVELS = {
    'Professor': 1,
    'Associate Professor': 2,
    'Assistant Professor': 3,
    'Lecturer': 4
}

def get_department_options():
    """Get department options for HTML select"""
    return [(dept, dept) for dept in DEPARTMENTS]

def get_designation_options():
    """Get designation options for HTML select"""
    return [(desig, desig) for desig in DESIGNATIONS]

def get_department_short_name(full_name):
    """Get short code for department"""
    return DEPARTMENT_CODES.get(full_name, full_name)

def get_department_full_name(code):
    """Get full name from department code"""
    return CODE_TO_DEPARTMENT.get(code, code)

def validate_department(department):
    """Check if department is valid"""
    return department in DEPARTMENTS or department in DEPARTMENT_CODES.values()

def validate_designation(designation):
    """Check if designation is valid"""
    return designation in DESIGNATIONS