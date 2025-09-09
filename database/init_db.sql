-- BMSIT Teacher Salary Banking System Database Schema
-- Version: 1.0
-- Date: 2024

-- Teachers table (Core entity)
CREATE TABLE IF NOT EXISTS teachers (
    teacher_id TEXT PRIMARY KEY,
    employee_code TEXT UNIQUE NOT NULL,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    phone_encrypted BLOB NOT NULL,
    department TEXT NOT NULL,
    designation TEXT NOT NULL,
    date_of_joining DATE NOT NULL,
    pan_encrypted BLOB NOT NULL,
    aadhaar_encrypted BLOB NOT NULL,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    encryption_key_hash TEXT NOT NULL,
    is_active BOOLEAN DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Banking details table (Highly sensitive - fully encrypted)
CREATE TABLE IF NOT EXISTS banking_details (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    teacher_id TEXT NOT NULL,
    bank_name_encrypted BLOB NOT NULL,
    branch_encrypted BLOB NOT NULL,
    account_number_encrypted BLOB NOT NULL,
    ifsc_code_encrypted BLOB NOT NULL,
    account_type_encrypted BLOB NOT NULL,
    account_holder_name_encrypted BLOB NOT NULL,
    micr_code_encrypted BLOB,
    upi_id_encrypted BLOB,
    iv TEXT NOT NULL,
    is_primary BOOLEAN DEFAULT 1,
    is_verified BOOLEAN DEFAULT 0,
    verified_by TEXT,
    verified_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (teacher_id) REFERENCES teachers(teacher_id)
);

-- Salary structure table
CREATE TABLE IF NOT EXISTS salary_structure (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    teacher_id TEXT NOT NULL,
    basic_salary DECIMAL(10,2) NOT NULL,
    hra DECIMAL(10,2) DEFAULT 0,
    da DECIMAL(10,2) DEFAULT 0,
    ta DECIMAL(10,2) DEFAULT 0,
    special_allowance DECIMAL(10,2) DEFAULT 0,
    pf_contribution DECIMAL(10,2) DEFAULT 0,
    professional_tax DECIMAL(10,2) DEFAULT 0,
    tds DECIMAL(10,2) DEFAULT 0,
    net_salary DECIMAL(10,2) NOT NULL,
    effective_from DATE NOT NULL,
    effective_to DATE,
    created_by TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (teacher_id) REFERENCES teachers(teacher_id)
);

-- Salary transactions table
CREATE TABLE IF NOT EXISTS salary_transactions (
    transaction_id TEXT PRIMARY KEY,
    teacher_id TEXT NOT NULL,
    salary_month INTEGER NOT NULL,
    salary_year INTEGER NOT NULL,
    gross_amount DECIMAL(10,2) NOT NULL,
    net_amount DECIMAL(10,2) NOT NULL,
    payment_date DATE,
    payment_mode TEXT NOT NULL,
    transaction_ref_encrypted BLOB,
    payment_status TEXT NOT NULL,
    initiated_by TEXT NOT NULL,
    approved_by TEXT,
    remarks TEXT,
    retry_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processed_at TIMESTAMP,
    FOREIGN KEY (teacher_id) REFERENCES teachers(teacher_id)
);

-- Audit logs table
CREATE TABLE IF NOT EXISTS audit_logs (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    user_type TEXT NOT NULL,
    action TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT,
    old_value_encrypted BLOB,
    new_value_encrypted BLOB,
    ip_address TEXT,
    user_agent TEXT,
    session_id TEXT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Admin users table
CREATE TABLE IF NOT EXISTS admin_users (
    admin_id TEXT PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE NOT NULL,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    permissions TEXT,
    is_active BOOLEAN DEFAULT 1,
    last_login TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Document uploads table
CREATE TABLE IF NOT EXISTS documents (
    document_id INTEGER PRIMARY KEY AUTOINCREMENT,
    teacher_id TEXT NOT NULL,
    document_type TEXT NOT NULL,
    file_name_encrypted BLOB NOT NULL,
    file_path_encrypted BLOB NOT NULL,
    file_hash TEXT NOT NULL,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    verified_status TEXT DEFAULT 'PENDING',
    verified_by TEXT,
    FOREIGN KEY (teacher_id) REFERENCES teachers(teacher_id)
);

-- Notification queue table
CREATE TABLE IF NOT EXISTS notifications (
    notification_id INTEGER PRIMARY KEY AUTOINCREMENT,
    recipient_id TEXT NOT NULL,
    recipient_type TEXT NOT NULL,
    notification_type TEXT NOT NULL,
    subject TEXT,
    message TEXT NOT NULL,
    status TEXT DEFAULT 'PENDING',
    priority INTEGER DEFAULT 5,
    scheduled_at TIMESTAMP,
    sent_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_teacher_email ON teachers(email);
CREATE INDEX IF NOT EXISTS idx_teacher_active ON teachers(is_active);
CREATE INDEX IF NOT EXISTS idx_banking_teacher ON banking_details(teacher_id);
CREATE INDEX IF NOT EXISTS idx_salary_teacher ON salary_transactions(teacher_id);
CREATE INDEX IF NOT EXISTS idx_salary_month_year ON salary_transactions(salary_month, salary_year);
CREATE INDEX IF NOT EXISTS idx_audit_user ON audit_logs(user_id);
CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_logs(timestamp);