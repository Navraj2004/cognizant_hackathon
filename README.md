# BMSIT Teacher Salary Banking System

A secure web-based application for managing teacher banking details and salary disbursements at BMS Institute of Technology.

## 🏗️ Project Structure

```
navtest/
├── 📁 modules/          # Business logic modules
├── 📁 database/         # Database layer
├── 📁 security/         # Security & encryption
├── 📁 utils/           # Utility functions
├── 📁 templates/       # HTML templates  
├── 📁 static/          # CSS, JS, images
├── 📁 data/            # Database storage
├── 📁 logs/            # Application logs
├── 📁 scripts/         # Utility scripts
├── 📁 docs/            # Documentation
├── 📁 tests/           # Test files
├── app.py              # Main application
└── config.py           # Configuration
```

## ✨ Features

### 🔐 Security
- **AES-256-CBC encryption** for sensitive banking data
- **JWT authentication** with role-based access control
- **Audit logging** for all system operations
- **Input validation** with Indian banking standards

### 👥 User Roles
- **Admin Portal** - Complete system management
- **Teacher Portal** - Self-service banking & salary info

### 💼 Banking Management
- **Encrypted storage** of banking details
- **Verification workflow** for admin approval
- **Support for NEFT/RTGS/IMPS** payment modes
- **IFSC, PAN, Aadhaar validation**

### 💰 Salary System
- **Department/designation based** salary grades
- **Automated salary processing**
- **Bulk payment operations**
- **Transaction tracking**

### 📊 Reporting
- **PDF/Excel export** capabilities
- **Banking status reports**
- **Monthly salary summaries**
- **System analytics**

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- SQLite3
- Modern web browser

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd navtest
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Initialize database and admin user**
   ```bash
   python scripts/init_admin.py
   ```

4. **Run the application**
   ```bash
   python app.py
   ```

5. **Access the system**
   - **Admin Dashboard**: http://localhost:3000/admin/dashboard
   - **Teacher Portal**: http://localhost:3000/teacher/dashboard
   - **Login Page**: http://localhost:3000/login

## 🎯 Default Credentials

**Admin Login:**
- **Email**: admin@bmsit.in
- **Password**: admin123

**Test Teacher:**
- **Email**: test@test.com  
- **Password**: password123

## 🛠️ Development

### Database Management
- **Schema**: `database/init_db.sql`
- **Models**: `database/models.py`
- **Manager**: `database/db_manager.py`

### Adding New Features
1. **Business logic** → `modules/`
2. **Database changes** → `database/`
3. **Templates** → `templates/`
4. **Static assets** → `static/`
5. **Documentation** → `docs/`

### Security Guidelines
- All sensitive data must be encrypted
- Use audit logging for operations
- Validate all inputs
- Follow role-based access patterns

## 📋 Scripts

### Utility Scripts (in `scripts/`)
- **`init_admin.py`** - Initialize admin user
- **`populate_data.py`** - Add sample data
- **`analyze_routes.py`** - Route analysis
- **`process_sample_salaries.py`** - Test salary processing

### Usage Examples
```bash
# Add sample data
python scripts/populate_data.py

# Analyze application routes  
python scripts/analyze_routes.py

# Process test salaries
python scripts/process_sample_salaries.py
```

## 📁 Key Directories

| Directory | Purpose |
|-----------|---------|
| `modules/` | Business logic (admin, banking, salary, teacher) |
| `database/` | Database layer and models |
| `security/` | Authentication, encryption, validation |
| `templates/` | HTML templates for web interface |
| `static/` | CSS, JavaScript, images |
| `data/` | SQLite database storage |
| `logs/` | Application logs |
| `docs/` | Documentation and reports |

## 🔒 Security Features

- **Encryption**: AES-256-CBC for all sensitive banking data
- **Authentication**: JWT tokens with expiration
- **Authorization**: Role-based access control (RBAC)
- **Validation**: Indian banking format validation
- **Audit Trail**: Complete logging of all operations
- **Session Management**: Secure session handling

## 📊 Salary Management

### Salary Grades
Create department/designation based salary structures:
- Computer Science Professor: ₹80,000 basic
- Associate Professor: ₹65,000 basic  
- Assistant Professor: ₹50,000 basic
- Lecturer: ₹35,000 basic

### Components
- Basic Salary, HRA, DA, TA
- Special Allowances
- PF Contribution, Professional Tax, TDS
- Net Salary Calculation

## 🏦 Banking Features

### Supported Banks
- All Indian banks with valid IFSC codes
- UPI ID support
- MICR code validation

### Payment Modes
- **NEFT** - National Electronic Funds Transfer
- **RTGS** - Real Time Gross Settlement
- **IMPS** - Immediate Payment Service

## 📈 Reports

Generate various reports:
- Banking Status Report
- Monthly Salary Summary
- Teacher Directory
- System Analytics
- Audit Reports

## 🔧 Configuration

### Environment Variables
Copy `.env.example` to `.env` and configure:
```bash
# Database
DATABASE_URL=data/bmsit_banking.db

# Security
SECRET_KEY=your-secret-key
JWT_SECRET_KEY=your-jwt-secret

# Logging
LOG_LEVEL=INFO
LOG_FILE=bmsit_banking.log
```

## 🐛 Troubleshooting

### Common Issues

1. **Database not found**
   ```bash
   python scripts/init_admin.py
   ```

2. **Permission errors**
   ```bash
   chmod +x scripts/*.py
   ```

3. **Port already in use**
   - Change port in `config.py`
   - Kill existing process: `lsof -ti:3000 | xargs kill`

## 📚 Documentation

Detailed documentation available in `docs/`:
- **CLAUDE.md** - Development guidelines
- **API_AUDIT_REPORT.md** - API security audit
- **SYSTEM_STATUS_REPORT.md** - System status
- **PROJECT_STRUCTURE.md** - Detailed structure

## 🤝 Contributing

1. Follow the project structure
2. Use proper security practices
3. Add tests for new features
4. Update documentation
5. Follow coding standards

## 📧 Support

For support and questions:
- Check documentation in `docs/`
- Review logs in `logs/`
- Raise issues with detailed information

---

**BMSIT Teacher Salary Banking System** - Secure, Scalable, Professional