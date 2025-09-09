# BMSIT Teacher Salary Banking System - Project Structure

## Directory Structure

```
navtest/
├── 📁 modules/                    # Application modules (business logic)
│   ├── admin/                     # Admin management functionality
│   ├── auth/                      # Authentication & authorization
│   ├── banking/                   # Banking details management
│   ├── salary/                    # Salary processing & structures
│   └── teacher/                   # Teacher profile management
│
├── 📁 database/                   # Database related files
│   ├── db_manager.py             # Database connection & operations
│   ├── models.py                 # Database model definitions
│   ├── init_db.sql               # Database schema initialization
│   └── __init__.py
│
├── 📁 security/                   # Security & encryption
│   ├── authentication.py         # JWT authentication
│   ├── authorization.py          # Role-based access control
│   ├── encryption.py            # AES-256-CBC encryption
│   ├── validators.py             # Input validation
│   └── __init__.py
│
├── 📁 utils/                      # Utility functions
│   ├── helpers.py                # Common helper functions
│   ├── audit_logger.py           # Audit trail logging
│   ├── constants.py              # Application constants
│   ├── reports.py                # Report generation
│   └── __init__.py
│
├── 📁 templates/                  # HTML templates
│   ├── admin/                    # Admin dashboard templates
│   ├── teacher/                  # Teacher portal templates
│   ├── auth/                     # Authentication templates
│   ├── base.html                 # Base template
│   └── index.html                # Landing page
│
├── 📁 static/                     # Static assets
│   ├── css/                      # Stylesheets
│   ├── js/                       # JavaScript files
│   ├── images/                   # Image assets
│   └── fonts/                    # Font files
│
├── 📁 data/                       # Data storage
│   └── bmsit_banking.db          # SQLite database
│
├── 📁 logs/                       # Application logs
│   └── bmsit_banking.log         # Main application log
│
├── 📁 scripts/                    # Utility scripts
│   ├── analyze_routes.py         # Route analysis tool
│   ├── init_admin.py             # Admin user initialization
│   ├── populate_data.py          # Sample data population
│   └── process_sample_salaries.py # Salary processing test
│
├── 📁 docs/                       # Documentation
│   ├── README.md                 # Project documentation
│   ├── CLAUDE.md                 # Claude Code instructions
│   ├── API_AUDIT_REPORT.md       # API audit results
│   ├── FRONTEND_FIXES_SUMMARY.md # Frontend fix summary
│   ├── SYSTEM_STATUS_REPORT.md   # System status
│   └── SYSTEM_TESTING_REPORT.md  # Testing results
│
├── 📁 tests/                      # Test files
│   └── test_dashboard.html       # Dashboard testing
│
├── 📁 backups/                    # Database backups
│   └── [backup files]
│
├── 📁 reports/                    # Generated reports
│   └── [report files]
│
├── app.py                        # Main Flask application
├── config.py                     # Application configuration
├── requirements.txt              # Python dependencies
├── .env.example                  # Environment variables template
├── .gitignore                    # Git ignore rules
└── PROJECT_STRUCTURE.md          # This file
```

## Key Components

### 🏗️ Core Application
- **app.py** - Main Flask application entry point
- **config.py** - Configuration management
- **requirements.txt** - Python package dependencies

### 🔐 Security Layer
- **AES-256-CBC encryption** for sensitive data
- **JWT authentication** with role-based access
- **Input validation** for all user inputs
- **Audit logging** for all operations

### 💾 Database Layer
- **SQLite3** with encrypted sensitive fields
- **Connection pooling** and transaction management
- **Model definitions** and migrations
- **Backup system** for data protection

### 🌐 Web Interface
- **Admin Portal** - Complete system management
- **Teacher Portal** - Self-service functionality
- **Responsive Design** - Bootstrap-based UI
- **Real-time Updates** - Dynamic content loading

### 📊 Business Logic
- **Department/Designation** based salary structures
- **Banking details** management with verification
- **Salary processing** with NEFT/RTGS/IMPS support
- **Report generation** in multiple formats

## Getting Started

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Initialize Database**
   ```bash
   python scripts/init_admin.py
   ```

3. **Run Application**
   ```bash
   python app.py
   ```

4. **Access System**
   - Admin: http://localhost:3000/admin/dashboard
   - Teacher: http://localhost:3000/teacher/dashboard

## Development Workflow

1. **Database Changes** - Update `database/init_db.sql`
2. **Business Logic** - Modify relevant `modules/`
3. **Security Updates** - Update `security/` components
4. **UI Changes** - Modify `templates/` and `static/`
5. **Documentation** - Update relevant files in `docs/`

## Backup & Recovery

- **Database backups** stored in `backups/`
- **Application logs** in `logs/`
- **Automated backup** via database manager

This structure ensures maintainability, security, and scalability of the BMSIT Banking System.