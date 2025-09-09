"""
BMSIT Teacher Salary Banking System - Constants
Contains all system constants, enums, and configuration values
"""

from enum import Enum

# User Types
class UserType(Enum):
    TEACHER = "TEACHER"
    ADMIN = "ADMIN"
    SYSTEM = "SYSTEM"

# Admin Roles
class AdminRole(Enum):
    HR_ADMIN = "HR_ADMIN"
    FINANCE_ADMIN = "FINANCE_ADMIN"
    SUPER_ADMIN = "SUPER_ADMIN"

# Account Types
class AccountType(Enum):
    SAVINGS = "SAVINGS"
    CURRENT = "CURRENT"
    SALARY = "SALARY"

# Payment Modes
class PaymentMode(Enum):
    NEFT = "NEFT"
    RTGS = "RTGS"
    IMPS = "IMPS"

# Payment Status
class PaymentStatus(Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"

# Document Types
class DocumentType(Enum):
    PAN_CARD = "PAN_CARD"
    AADHAAR = "AADHAAR"
    BANK_STATEMENT = "BANK_STATEMENT"
    CANCELLED_CHEQUE = "CANCELLED_CHEQUE"
    SALARY_SLIP = "SALARY_SLIP"
    JOINING_LETTER = "JOINING_LETTER"

# Verification Status
class VerificationStatus(Enum):
    PENDING = "PENDING"
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"

# Notification Types
class NotificationType(Enum):
    EMAIL = "EMAIL"
    SMS = "SMS"
    IN_APP = "IN_APP"
    PUSH = "PUSH"

# Audit Actions
class AuditAction(Enum):
    LOGIN = "LOGIN"
    LOGOUT = "LOGOUT"
    CREATE_TEACHER = "CREATE_TEACHER"
    UPDATE_TEACHER = "UPDATE_TEACHER"
    DEACTIVATE_TEACHER = "DEACTIVATE_TEACHER"
    ADD_BANKING_DETAILS = "ADD_BANKING_DETAILS"
    UPDATE_BANKING_DETAILS = "UPDATE_BANKING_DETAILS"
    DELETE_BANKING_DETAILS = "DELETE_BANKING_DETAILS"
    VERIFY_BANKING_DETAILS = "VERIFY_BANKING_DETAILS"
    CREATE_SALARY_STRUCTURE = "CREATE_SALARY_STRUCTURE"
    UPDATE_SALARY_STRUCTURE = "UPDATE_SALARY_STRUCTURE"
    PROCESS_SALARY = "PROCESS_SALARY"
    APPROVE_SALARY = "APPROVE_SALARY"
    REJECT_SALARY = "REJECT_SALARY"
    UPLOAD_DOCUMENT = "UPLOAD_DOCUMENT"
    VERIFY_DOCUMENT = "VERIFY_DOCUMENT"
    CHANGE_PASSWORD = "CHANGE_PASSWORD"
    RESET_PASSWORD = "RESET_PASSWORD"

# Entity Types for Audit
class EntityType(Enum):
    TEACHER = "TEACHER"
    BANKING = "BANKING"
    SALARY = "SALARY"
    DOCUMENT = "DOCUMENT"
    AUTH = "AUTH"
    SYSTEM = "SYSTEM"

# Departments at BMSIT
DEPARTMENTS = [
    "Computer Science and Engineering",
    "Information Science and Engineering",
    "Electronics and Communication Engineering",
    "Electrical and Electronics Engineering",
    "Mechanical Engineering",
    "Civil Engineering",
    "Biotechnology",
    "Master of Computer Applications",
    "Master of Business Administration",
    "Mathematics",
    "Physics",
    "Chemistry",
    "English",
    "Administration",
    "Accounts",
    "Library",
    "Physical Education"
]

# Designations at BMSIT
DESIGNATIONS = [
    "Professor",
    "Associate Professor",
    "Assistant Professor",
    "Principal",
    "Vice Principal",
    "Head of Department",
    "Dean",
    "Director",
    "Registrar",
    "Controller of Examinations",
    "Librarian",
    "Physical Director",
    "Administrative Officer",
    "Accounts Officer",
    "Lab Assistant",
    "Technical Assistant",
    "Office Assistant",
    "Peon",
    "Security Guard",
    "Gardener"
]

# Indian Banking Constants
IFSC_PATTERN = r"^[A-Z]{4}0[A-Z0-9]{6}$"
PAN_PATTERN = r"^[A-Z]{5}[0-9]{4}[A-Z]{1}$"
AADHAAR_PATTERN = r"^[2-9]{1}[0-9]{11}$"
MOBILE_PATTERN = r"^[6-9]\d{9}$"
ACCOUNT_NUMBER_PATTERN = r"^\d{9,18}$"
MICR_PATTERN = r"^\d{9}$"
UPI_PATTERN = r"^[a-zA-Z0-9.\-_]{2,256}@[a-zA-Z][a-zA-Z0-9.-]{2,64}$"

# Salary Components
SALARY_COMPONENTS = {
    "EARNINGS": [
        "basic_salary",
        "hra",
        "da",
        "ta",
        "special_allowance",
        "medical_allowance",
        "conveyance_allowance",
        "bonus",
        "overtime"
    ],
    "DEDUCTIONS": [
        "pf_contribution",
        "professional_tax",
        "tds",
        "esi",
        "loan_deduction",
        "advance_deduction",
        "other_deductions"
    ]
}

# File Upload Limits
MAX_FILE_SIZE = 16 * 1024 * 1024  # 16MB
ALLOWED_IMAGE_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif'}
ALLOWED_DOCUMENT_EXTENSIONS = {'pdf', 'doc', 'docx', 'jpg', 'jpeg', 'png'}

# Security Constants
MIN_PASSWORD_LENGTH = 8
MAX_LOGIN_ATTEMPTS = 5
SESSION_TIMEOUT_HOURS = 24
TOKEN_EXPIRY_HOURS = 24
REFRESH_TOKEN_EXPIRY_DAYS = 7
ACCOUNT_LOCKOUT_MINUTES = 30

# Encryption Constants
AES_KEY_LENGTH = 32  # 256 bits
AES_IV_LENGTH = 16   # 128 bits
PBKDF2_ITERATIONS = 100000
SALT_LENGTH = 32

# Database Limits
MAX_STRING_LENGTH = 255
MAX_TEXT_LENGTH = 65535
MAX_DECIMAL_PRECISION = 10
MAX_DECIMAL_SCALE = 2

# Institution Details
INSTITUTION_DETAILS = {
    "name": "BMS Institute of Technology",
    "code": "BMSIT",
    "address": "Bull Temple Road, Basavanagudi, Bangalore - 560019",
    "state": "Karnataka",
    "country": "India",
    "phone": "+91-80-26605002",
    "email": "info@bmsit.in",
    "website": "https://www.bmsit.in",
    "established": 1946,
    "affiliation": "Visvesvaraya Technological University",
    "naac_grade": "A+"
}

# Banking Limits
MIN_SALARY_AMOUNT = 1000.0
MAX_SALARY_AMOUNT = 10000000.0  # 1 Crore
NEFT_MIN_AMOUNT = 1.0
NEFT_MAX_AMOUNT = 10000000.0
RTGS_MIN_AMOUNT = 200000.0
RTGS_MAX_AMOUNT = None  # No upper limit
IMPS_MIN_AMOUNT = 1.0
IMPS_MAX_AMOUNT = 500000.0

# Notification Messages
NOTIFICATION_MESSAGES = {
    "BANKING_ADDED": "Your banking details have been added successfully and are under verification.",
    "BANKING_VERIFIED": "Your banking details have been verified and approved.",
    "BANKING_REJECTED": "Your banking details have been rejected. Please contact HR for more information.",
    "SALARY_PROCESSED": "Your salary for {month} {year} has been processed and credited to your account.",
    "SALARY_FAILED": "Salary processing for {month} {year} failed. Please contact Finance department.",
    "PASSWORD_CHANGED": "Your password has been changed successfully.",
    "PROFILE_UPDATED": "Your profile has been updated successfully.",
    "DOCUMENT_UPLOADED": "Your document has been uploaded successfully and is under verification.",
    "DOCUMENT_VERIFIED": "Your document has been verified and approved.",
    "ACCOUNT_LOCKED": "Your account has been locked due to multiple failed login attempts.",
    "SESSION_EXPIRY": "Your session will expire in 5 minutes. Please save your work."
}

# Error Messages
ERROR_MESSAGES = {
    "INVALID_CREDENTIALS": "Invalid email/username or password.",
    "ACCOUNT_LOCKED": "Account is locked due to multiple failed login attempts. Please try again after 30 minutes.",
    "ACCOUNT_INACTIVE": "Your account is inactive. Please contact administrator.",
    "INSUFFICIENT_PERMISSIONS": "You don't have sufficient permissions to perform this action.",
    "RESOURCE_NOT_FOUND": "The requested resource was not found.",
    "INVALID_INPUT": "Invalid input data provided.",
    "DUPLICATE_ENTRY": "A record with this information already exists.",
    "DATABASE_ERROR": "Database operation failed. Please try again.",
    "ENCRYPTION_ERROR": "Data encryption/decryption failed.",
    "FILE_TOO_LARGE": "File size exceeds the maximum allowed limit of 16MB.",
    "INVALID_FILE_TYPE": "Invalid file type. Please upload a valid document.",
    "NETWORK_ERROR": "Network error occurred. Please check your connection and try again."
}

# Success Messages
SUCCESS_MESSAGES = {
    "LOGIN_SUCCESS": "Login successful. Welcome back!",
    "LOGOUT_SUCCESS": "Logged out successfully.",
    "PROFILE_UPDATED": "Profile updated successfully.",
    "PASSWORD_CHANGED": "Password changed successfully.",
    "BANKING_ADDED": "Banking details added successfully.",
    "BANKING_UPDATED": "Banking details updated successfully.",
    "BANKING_VERIFIED": "Banking details verified successfully.",
    "DOCUMENT_UPLOADED": "Document uploaded successfully.",
    "SALARY_PROCESSED": "Salary processed successfully.",
    "DATA_SAVED": "Data saved successfully.",
    "DATA_DELETED": "Data deleted successfully."
}

# Report Types
class ReportType(Enum):
    TEACHER_LIST = "TEACHER_LIST"
    BANKING_SUMMARY = "BANKING_SUMMARY"
    SALARY_SUMMARY = "SALARY_SUMMARY"
    AUDIT_LOG = "AUDIT_LOG"
    DEPARTMENT_WISE = "DEPARTMENT_WISE"
    MONTHLY_SALARY = "MONTHLY_SALARY"
    YEARLY_SUMMARY = "YEARLY_SUMMARY"

# Export Formats
class ExportFormat(Enum):
    PDF = "PDF"
    EXCEL = "EXCEL"
    CSV = "CSV"
    JSON = "JSON"

# System Settings
SYSTEM_SETTINGS = {
    "AUTO_BACKUP_ENABLED": True,
    "AUTO_BACKUP_TIME": "02:00",  # 2 AM
    "BACKUP_RETENTION_DAYS": 30,
    "EMAIL_NOTIFICATIONS_ENABLED": True,
    "SMS_NOTIFICATIONS_ENABLED": False,
    "AUDIT_LOG_RETENTION_YEARS": 7,
    "SESSION_TIMEOUT_WARNING_MINUTES": 5,
    "FAILED_LOGIN_LOCKOUT_ATTEMPTS": 5,
    "PASSWORD_EXPIRY_DAYS": 90,
    "FORCE_PASSWORD_CHANGE": False,
    "TWO_FACTOR_AUTH_ENABLED": False,
    "IP_RESTRICTION_ENABLED": False,
    "MAINTENANCE_MODE": False
}

# API Rate Limits
RATE_LIMITS = {
    "LOGIN": "5 per minute",
    "API_GENERAL": "100 per minute",
    "FILE_UPLOAD": "10 per minute",
    "PASSWORD_RESET": "3 per hour",
    "SEARCH": "50 per minute"
}

# Cache Settings
CACHE_SETTINGS = {
    "DEFAULT_TIMEOUT": 300,  # 5 minutes
    "USER_SESSION_TIMEOUT": 86400,  # 24 hours
    "STATIC_FILE_TIMEOUT": 2592000,  # 30 days
    "API_RESPONSE_TIMEOUT": 60  # 1 minute
}

# Months in Indian Financial Year
FINANCIAL_YEAR_MONTHS = [
    "April", "May", "June", "July", "August", "September",
    "October", "November", "December", "January", "February", "March"
]

# Indian Holidays (configurable)
NATIONAL_HOLIDAYS = [
    "Republic Day",
    "Independence Day",
    "Gandhi Jayanti",
    "Diwali",
    "Eid ul-Fitr",
    "Eid ul-Adha",
    "Christmas",
    "Good Friday",
    "Holi",
    "Dussehra"
]

# Working Days Configuration
WORKING_DAYS = {
    "MONDAY": True,
    "TUESDAY": True,
    "WEDNESDAY": True,
    "THURSDAY": True,
    "FRIDAY": True,
    "SATURDAY": True,
    "SUNDAY": False
}

# Time Zones
DEFAULT_TIMEZONE = "Asia/Kolkata"

# Logging Levels
LOG_LEVELS = {
    "DEBUG": 10,
    "INFO": 20,
    "WARNING": 30,
    "ERROR": 40,
    "CRITICAL": 50
}