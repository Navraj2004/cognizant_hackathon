# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

BMSIT Teacher Salary Banking System - A secure Flask-based web application for managing teacher banking details and salary disbursements with military-grade AES-256-CBC encryption for all sensitive data.

## System Architecture

```
Flask REST API → Encryption Layer (AES-256-CBC) → SQLite3 Database
├── Teacher Portal (HTML/CSS/JS)
└── Admin Portal (HTML/CSS/JS)
```

Core modules:
- **teachers**: Teacher management with encrypted PII
- **banking**: Fully encrypted banking details management
- **salary**: Salary processing and disbursement tracking
- **admin**: Admin dashboard and system management

## Development Commands

```bash
# Setup environment
python3 -m venv venv
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt

# Initialize database
python -c "from database.db_manager import db_manager; db_manager.init_database()"

# Create admin user and sample data
python scripts/init_admin.py
python scripts/populate_data.py

# Run development server
python app.py

# Access points (after server starts):
# - Admin Dashboard: http://localhost:3000/admin/dashboard
# - Teacher Portal: http://localhost:3000/teacher/dashboard  
# - Login Page: http://localhost:3000/login
# - API Docs: http://localhost:3000/docs
# - Health Check: http://localhost:3000/health

# Utility scripts
python scripts/process_sample_salaries.py  # Test salary processing
python scripts/analyze_routes.py          # Analyze API routes

# Testing validation functions
python test_teacher_validation.py
python test_banking_validation.py

# Debug salary processing
python debug_salary_processing.py
```

## Critical Security Implementation

### Encryption Module (`security/encryption.py`)
- Uses AES-256-CBC with individual IVs per record
- PBKDF2 key derivation with 100,000 iterations
- All sensitive fields encrypted: bank accounts, PAN, Aadhaar, phone numbers
- Encryption keys stored in environment variables

### Authentication (`security/authentication.py`)
- JWT-based authentication with refresh tokens
- Role-based access control (Teacher, HR Admin, Finance Admin, Super Admin)
- Session management with secure cookies

### Validators (`security/validators.py`)
- Indian banking standards validation (IFSC, PAN, Aadhaar)
- Account number validation (9-18 digits)
- UPI ID format validation

## Database Schema

Key tables with encryption strategy:
- `teachers`: Core info with encrypted PAN, Aadhaar, phone
- `banking_details`: Fully encrypted banking data with individual IVs
- `salary_structure`: Salary components and calculations
- `salary_transactions`: Payment tracking with audit trail
- `audit_logs`: Complete encrypted audit trail (7-year retention)
- `admin_users`: Admin accounts with role permissions

## API Endpoints Structure

```
/api/auth/*         - Authentication endpoints
/api/teachers/*     - Teacher management
/api/banking/*      - Banking details CRUD
/api/salary/*       - Salary processing
/api/admin/*        - Admin operations
```

## Module Organization

```
modules/
├── teachers/       - Teacher profile management
│   ├── routes.py   - API endpoints
│   └── services.py - Business logic
├── banking/        - Banking details management
│   ├── routes.py   - Encrypted CRUD operations
│   └── services.py - Verification workflows
├── salary/         - Salary processing
│   ├── routes.py   - Payment endpoints
│   └── services.py - Calculation logic
└── admin/          - Administration
    ├── routes.py   - Admin APIs
    └── services.py - Reports and analytics
```

## Environment Configuration

Required `.env` variables:
```
FLASK_ENV=development/production
SECRET_KEY=<strong-secret-key>
ENCRYPTION_KEY=<32-byte-key>
DATABASE_PATH=bmsit_banking.db

# Optional configuration
HOST=0.0.0.0
PORT=3000
DEBUG=True
LOG_LEVEL=INFO
LOG_FILE=bmsit_banking.log

# Email notifications (optional)
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=<email>
MAIL_PASSWORD=<password>
MAIL_DEFAULT_SENDER=noreply@bmsit.in
```

**Default Credentials** (created by `scripts/init_admin.py`):
- Admin: admin / admin123 (Note: use username, not email)
- Admin Email: admin@bmsit.in
- Test Teacher: test@test.com / password123

## Indian Banking Compliance

- **NEFT**: ₹1 - ₹1 Crore transactions
- **RTGS**: ₹2 Lakh+ transactions
- **IMPS**: ₹1 - ₹5 Lakh instant transfers
- **IFSC Validation**: RBI standard format
- **Account Numbers**: 9-18 digit validation
- **UPI Support**: Standard UPI ID format

## Performance Requirements

- Response time: <500ms for all operations
- Concurrent users: 500+ teacher accounts
- Encryption: Zero plain-text storage
- Audit coverage: 100% transaction logging

## Security Best Practices

1. **Never** store plain-text sensitive data
2. **Always** use `security/encryption.py` for PII
3. **Validate** all inputs using `security/validators.py`
4. **Log** all operations to `audit_logs` table
5. **Never** expose encryption keys or sensitive data in errors
6. **Use** prepared statements to prevent SQL injection
7. **Implement** rate limiting for login attempts

## Testing Strategy

When implementing tests:
- Unit tests for encryption/decryption
- Integration tests for API endpoints
- Validation tests for Indian banking formats
- Security tests for authentication/authorization
- Performance tests for encryption overhead

## Common Tasks

### Add new encrypted field
1. Update model in `database/models.py`
2. Add encryption in `security/encryption.py`
3. Update validation in `security/validators.py`
4. Add audit logging in `utils/audit_logger.py`

### Add new API endpoint
1. Create route in appropriate module's `routes.py`
2. Implement logic in `services.py`
3. Add authentication decorator
4. Include audit logging
5. Update API documentation

### Process salary batch
1. Use `scripts/process_sample_salaries.py` as reference
2. Validate all banking details first
3. Create transaction records
4. Update payment status
5. Generate audit trail

## Key Implementation Details

### Data Models (`database/models.py`)
Core dataclasses with encryption-first design:
- `Teacher`: Encrypted PAN, Aadhaar, phone numbers
- `BankingDetails`: Fully encrypted banking info with individual IVs
- `SalaryStructure`: Department/designation-based salary components
- `SalaryTransaction`: Payment tracking with audit trails

### Database Schema (`database/init_db.sql`)
SQLite3 with encrypted BLOB storage for sensitive data. Tables include audit trails, retention policies, and indexing for performance.

### Service Layer Pattern
Each module follows consistent service pattern:
- `routes.py`: Flask blueprints with JWT authentication
- `services.py`: Business logic with encryption/decryption
- Validation via `security/validators.py`
- Audit logging via `utils/audit_logger.py`

### Front-end Architecture
Server-rendered HTML templates with vanilla JavaScript:
- Base template in `templates/base.html`
- Admin portal: `templates/admin/`
- Teacher portal: `templates/teacher/`
- Responsive CSS in `static/css/main.css`

### Testing and Validation
Individual test files for validation functions:
- `test_teacher_validation.py` - Teacher data validation
- `test_banking_validation.py` - Banking details validation
- `debug_salary_processing.py` - Salary processing debugging