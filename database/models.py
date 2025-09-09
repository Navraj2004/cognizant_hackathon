from dataclasses import dataclass
from datetime import datetime, date
from typing import Optional, Dict, Any, List
import json

@dataclass
class Teacher:
    teacher_id: str
    employee_code: str
    first_name: str
    last_name: str
    email: str
    phone_encrypted: bytes
    department: str
    designation: str
    date_of_joining: date
    pan_encrypted: bytes
    aadhaar_encrypted: bytes
    password_hash: str
    salt: str
    encryption_key_hash: str
    is_active: bool = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

@dataclass
class BankingDetails:
    teacher_id: str
    bank_name_encrypted: bytes
    branch_encrypted: bytes
    account_number_encrypted: bytes
    ifsc_code_encrypted: bytes
    account_type_encrypted: bytes
    account_holder_name_encrypted: bytes
    iv: str
    id: Optional[int] = None
    micr_code_encrypted: Optional[bytes] = None
    upi_id_encrypted: Optional[bytes] = None
    is_primary: bool = True
    is_verified: bool = False
    verified_by: Optional[str] = None
    verified_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

@dataclass
class SalaryStructure:
    teacher_id: str
    basic_salary: float
    net_salary: float
    effective_from: date
    created_by: str
    id: Optional[int] = None
    hra: float = 0.0
    da: float = 0.0
    ta: float = 0.0
    special_allowance: float = 0.0
    pf_contribution: float = 0.0
    professional_tax: float = 0.0
    tds: float = 0.0
    effective_to: Optional[date] = None
    created_at: Optional[datetime] = None
    
    @property
    def gross_salary(self) -> float:
        return self.basic_salary + self.hra + self.da + self.ta + self.special_allowance
    
    @property
    def total_deductions(self) -> float:
        return self.pf_contribution + self.professional_tax + self.tds

@dataclass
class SalaryTransaction:
    transaction_id: str
    teacher_id: str
    salary_month: int
    salary_year: int
    gross_amount: float
    net_amount: float
    payment_mode: str
    payment_status: str
    initiated_by: str
    payment_date: Optional[date] = None
    transaction_ref_encrypted: Optional[bytes] = None
    approved_by: Optional[str] = None
    remarks: Optional[str] = None
    retry_count: int = 0
    created_at: Optional[datetime] = None
    processed_at: Optional[datetime] = None
    
    @property
    def is_pending(self) -> bool:
        return self.payment_status == 'PENDING'
    
    @property
    def is_success(self) -> bool:
        return self.payment_status == 'SUCCESS'
    
    @property
    def is_failed(self) -> bool:
        return self.payment_status == 'FAILED'

@dataclass
class AuditLog:
    user_id: str
    user_type: str
    action: str
    entity_type: str
    log_id: Optional[int] = None
    entity_id: Optional[str] = None
    old_value_encrypted: Optional[bytes] = None
    new_value_encrypted: Optional[bytes] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    session_id: Optional[str] = None
    timestamp: Optional[datetime] = None

@dataclass
class AdminUser:
    admin_id: str
    username: str
    email: str
    full_name: str
    role: str
    password_hash: str
    salt: str
    permissions: Optional[str] = None
    is_active: bool = True
    last_login: Optional[datetime] = None
    created_at: Optional[datetime] = None
    
    @property
    def permissions_dict(self) -> Dict[str, Any]:
        if self.permissions:
            return json.loads(self.permissions)
        return {}
    
    def has_permission(self, permission: str) -> bool:
        perms = self.permissions_dict
        return perms.get(permission, False) or self.role == 'SUPER_ADMIN'

@dataclass
class Document:
    teacher_id: str
    document_type: str
    file_name_encrypted: bytes
    file_path_encrypted: bytes
    file_hash: str
    document_id: Optional[int] = None
    uploaded_at: Optional[datetime] = None
    verified_status: str = 'PENDING'
    verified_by: Optional[str] = None
    
    @property
    def is_verified(self) -> bool:
        return self.verified_status == 'VERIFIED'

@dataclass
class Notification:
    recipient_id: str
    recipient_type: str
    notification_type: str
    message: str
    notification_id: Optional[int] = None
    subject: Optional[str] = None
    status: str = 'PENDING'
    priority: int = 5
    scheduled_at: Optional[datetime] = None
    sent_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    
    @property
    def is_sent(self) -> bool:
        return self.status == 'SENT'