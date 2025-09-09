# BMSIT Teacher Salary Banking System

A secure, encrypted banking details management system for BMSIT (BMS Institute of Technology) faculty members. This system provides military-grade security for managing teacher banking information and salary disbursement processes.

## 🔐 Security Features

- **AES-256-CBC Encryption**: All sensitive data encrypted with bank-grade security
- **Individual Encryption Keys**: Each record has its own initialization vector
- **Complete Audit Trail**: 7-year retention of all system activities  
- **Role-Based Access Control**: Granular permissions for teachers and administrators
- **Session Management**: Secure JWT-based authentication with refresh tokens
- **Input Validation**: Comprehensive validation for all Indian banking standards

## 🏗️ System Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                     BMSIT Banking System                     │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────┐        ┌──────────────┐                  │
│  │Teacher Portal│        │ Admin Portal │                  │
│  │(HTML/CSS/JS) │        │(HTML/CSS/JS) │                  │
│  └──────┬───────┘        └──────┬───────┘                  │
│         │                        │                          │
│         └────────┬───────────────┘                         │
│                  ▼                                          │
│         ┌─────────────────┐                                │
│         │   Flask API     │                                │
│         │   (REST/JSON)   │                                │
│         └────────┬────────┘                                │
│                  │                                          │
│      ┌───────────┼───────────┐                            │
│      ▼           ▼           ▼                             │
│ ┌─────────┐ ┌─────────┐ ┌──────────┐                     │
│ │Auth     │ │Banking  │ │Teachers  │                     │
│ │Module   │ │Module   │ │Module    │                     │
│ └─────────┘ └─────────┘ └──────────┘                     │
│                  │                                          │
│         ┌────────▼────────┐                               │
│         │ Encryption Layer│                                │
│         │  (AES-256-CBC)  │                                │
│         └────────┬────────┘                               │
│                  │                                          │
│         ┌────────▼────────┐                               │
│         │   SQLite3 DB    │                                │
│         └─────────────────┘                               │
└──────────────────────────────────────────────────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- SQLite3 (included with Python)

### Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/bmsit/teacher-banking-system.git
   cd teacher-banking-system
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv venv
   
   # On Windows
   venv\Scripts\activate
   
   # On macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Setup environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

5. **Initialize database:**
   ```bash
   python -c "from database.db_manager import db_manager; db_manager.init_database()"
   ```

6. **Run the application:**
   ```bash
   python app.py
   ```

7. **Access the system:**
   - Open your browser to `http://localhost:5000`
   - Default admin credentials will be displayed on first run

## 🏦 Banking Compliance

The system is fully compliant with Indian banking regulations:

- **NEFT**: Network Electronic Funds Transfer (₹1 - ₹1 Crore)
- **RTGS**: Real Time Gross Settlement (₹2 Lakh and above)  
- **IMPS**: Immediate Payment Service (₹1 - ₹5 Lakh)
- **IFSC Validation**: All IFSC codes validated against RBI standards
- **Account Number Validation**: 9-18 digit account numbers supported
- **UPI Support**: Unified Payments Interface integration ready

## 📊 Database Schema

### Core Tables

- **teachers**: Encrypted teacher information and credentials
- **banking_details**: Fully encrypted banking information  
- **salary_structure**: Salary components and calculations
- **salary_transactions**: Payment tracking and status
- **audit_logs**: Complete system activity logs
- **admin_users**: Administrator accounts and permissions

### Encryption Strategy

- All sensitive fields encrypted with AES-256-CBC
- Individual initialization vectors for each record
- PBKDF2 key derivation with 100,000 iterations
- Encrypted audit trail for compliance

## 🔧 Configuration

### Environment Variables

Create a `.env` file with the following:

```env
# Flask Configuration
FLASK_ENV=development
DEBUG=True
SECRET_KEY=your-secret-key-here

# Database
DATABASE_PATH=bmsit_banking.db

# Encryption
ENCRYPTION_KEY=your-encryption-key-here

# Email Configuration (Optional)
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-password

# Security
SESSION_COOKIE_SECURE=False  # Set to True in production
```

### Production Deployment

For production deployment:

1. Set `FLASK_ENV=production`
2. Use strong, unique encryption keys
3. Enable SSL/HTTPS
4. Configure proper database backups
5. Set up log rotation
6. Enable rate limiting

## 👥 User Roles & Permissions

### Teacher Role
- View and edit own profile
- Manage own banking details
- View salary information
- Upload required documents
- Change password

### HR Admin Role  
- View all teacher profiles
- Manage teacher accounts
- Upload teacher documents
- Generate reports

### Finance Admin Role
- Verify banking details
- Process salary payments
- Generate financial reports
- View audit logs
- Manage salary structures

### Super Admin Role
- Full system access
- User management
- System configuration
- Complete audit trail access

## 🛡️ Security Best Practices

### Data Protection
- All PII encrypted at rest
- Secure key management
- Regular security audits
- OWASP compliance

### Access Control
- Multi-factor authentication ready
- Session timeout management
- IP restriction support
- Failed login attempt protection

### Audit & Compliance
- Complete audit trail
- 7-year data retention
- GDPR compliance ready
- Regular backup verification

## 📈 System Features

### For Teachers
- Secure profile management
- Banking details encryption
- Salary statement access
- Document upload portal
- Real-time notifications

### For Administrators  
- Teacher account management
- Banking verification workflow
- Salary processing automation
- Comprehensive reporting
- System monitoring dashboard

## 🔍 API Endpoints

### Authentication
- `POST /api/auth/login` - User login
- `POST /api/auth/logout` - User logout  
- `POST /api/auth/refresh` - Token refresh

### Teachers
- `GET /api/teachers/` - List all teachers (Admin)
- `GET /api/teachers/{id}` - Get teacher details
- `PUT /api/teachers/{id}/profile` - Update profile
- `PUT /api/teachers/{id}/password` - Change password

### Banking
- `POST /api/banking/add` - Add banking details
- `GET /api/banking/{teacher_id}` - Get banking details
- `PUT /api/banking/{id}` - Update banking details
- `PUT /api/banking/{id}/verify` - Verify details (Admin)

## 📋 Development

### Project Structure

```
bmsit_banking_system/
├── app.py                      # Main Flask application
├── config.py                   # Configuration settings  
├── requirements.txt            # Dependencies
├── .env.example               # Environment template
├── database/
│   ├── db_manager.py          # Database operations
│   ├── models.py              # Data models
│   └── init_db.sql            # Database schema
├── security/
│   ├── encryption.py          # AES encryption
│   ├── authentication.py      # JWT auth
│   ├── authorization.py       # RBAC
│   └── validators.py          # Input validation
├── modules/
│   ├── teachers/              # Teacher management
│   ├── banking/               # Banking operations
│   └── admin/                 # Admin functions
├── utils/
│   ├── helpers.py             # Utility functions
│   ├── audit_logger.py        # Audit logging
│   └── constants.py           # System constants
├── templates/                 # HTML templates
└── static/                    # CSS/JS assets
```

### Running Tests

```bash
# Install test dependencies
pip install pytest pytest-cov

# Run tests
pytest tests/

# Run with coverage
pytest --cov=. tests/
```

### Code Quality

```bash
# Install development tools
pip install black flake8 mypy

# Format code
black .

# Lint code  
flake8 .

# Type checking
mypy .
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📞 Support

For support and questions:

- **Email**: it-support@bmsit.in
- **Phone**: +91-80-26605002
- **Address**: BMS Institute of Technology, Bull Temple Road, Basavanagudi, Bangalore - 560019

## 🔄 Version History

- **v1.0.0** - Initial release with core functionality
- **v1.1.0** - Added audit logging and enhanced security
- **v1.2.0** - Banking compliance and NEFT/RTGS support
- **v2.0.0** - Complete system rewrite with encryption

## ⚠️ Important Notes

1. **Security**: Never commit `.env` files or encryption keys to version control
2. **Backups**: Implement regular automated backups in production
3. **Compliance**: Ensure compliance with local banking and data protection regulations
4. **Updates**: Regularly update dependencies for security patches
5. **Monitoring**: Implement proper logging and monitoring in production environments

---

**Built with ❤️ for BMSIT Faculty by the IT Department**