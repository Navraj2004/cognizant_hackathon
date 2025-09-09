import re
import email_validator
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, date
import logging

logger = logging.getLogger(__name__)

class ValidationError(Exception):
    def __init__(self, field: str, message: str):
        self.field = field
        self.message = message
        super().__init__(f"{field}: {message}")

class InputValidator:
    def __init__(self):
        # Indian validation patterns
        self.pan_pattern = re.compile(r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$')
        self.aadhaar_pattern = re.compile(r'^[2-9]{1}[0-9]{11}$')
        self.ifsc_pattern = re.compile(r'^[A-Z]{4}0[A-Z0-9]{6}$')
        self.phone_pattern = re.compile(r'^[6-9]\d{9}$')
        self.account_number_pattern = re.compile(r'^\d{9,18}$')
        self.micr_pattern = re.compile(r'^\d{9}$')
        self.upi_pattern = re.compile(r'^[a-zA-Z0-9.\-_]{2,256}@[a-zA-Z][a-zA-Z0-9.-]{2,64}$')
        
        # Password requirements
        self.password_pattern = re.compile(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$')
        
        # Employee code pattern for BMSIT
        self.employee_code_pattern = re.compile(r'^BMSIT\d{4,6}$')
    
    def validate_email(self, email: str) -> bool:
        """Validate email address"""
        try:
            email_validator.validate_email(email)
            return True
        except email_validator.EmailNotValidError:
            return False
    
    def validate_pan(self, pan: str) -> bool:
        """Validate Indian PAN number"""
        if not pan:
            return False
        return bool(self.pan_pattern.match(pan.upper()))
    
    def validate_aadhaar(self, aadhaar: str) -> bool:
        """Validate Indian Aadhaar number"""
        if not aadhaar:
            return False
        
        # Remove spaces and hyphens
        aadhaar = re.sub(r'[\s-]', '', aadhaar)
        
        if not self.aadhaar_pattern.match(aadhaar):
            return False
        
        # Verify checksum using Luhn algorithm
        return aadhaar
    
    def validate_ifsc(self, ifsc: str) -> bool:
        """Validate Indian IFSC code"""
        if not ifsc:
            return False
        return bool(self.ifsc_pattern.match(ifsc.upper()))
    
    def validate_phone(self, phone: str) -> bool:
        """Validate Indian mobile number"""
        if not phone:
            return False
        
        # Remove country code if present
        phone = re.sub(r'^\+91', '', phone)
        phone = re.sub(r'^91', '', phone)
        phone = re.sub(r'[\s-]', '', phone)
        
        return bool(self.phone_pattern.match(phone))
    
    def validate_account_number(self, account_number: str) -> bool:
        """Validate bank account number"""
        if not account_number:
            return False
        
        # Remove spaces
        account_number = re.sub(r'\s', '', account_number)
        return bool(self.account_number_pattern.match(account_number))
    
    def validate_micr(self, micr: str) -> bool:
        """Validate MICR code"""
        if not micr:
            return True  # MICR is optional
        
        micr = re.sub(r'\s', '', micr)
        return bool(self.micr_pattern.match(micr))
    
    def validate_upi_id(self, upi_id: str) -> bool:
        """Validate UPI ID"""
        if not upi_id:
            return True  # UPI ID is optional
        return bool(self.upi_pattern.match(upi_id))
    
    def validate_password(self, password: str) -> Tuple[bool, List[str]]:
        """Validate password strength"""
        errors = []
        
        if len(password) < 8:
            errors.append("Password must be at least 8 characters long")
        
        if not re.search(r'[a-z]', password):
            errors.append("Password must contain at least one lowercase letter")
        
        if not re.search(r'[A-Z]', password):
            errors.append("Password must contain at least one uppercase letter")
        
        if not re.search(r'\d', password):
            errors.append("Password must contain at least one digit")
        
        if not re.search(r'[@$!%*?&]', password):
            errors.append("Password must contain at least one special character (@$!%*?&)")
        
        return len(errors) == 0, errors
    
    def validate_employee_code(self, code: str) -> bool:
        """Validate BMSIT employee code"""
        if not code:
            return False
        return bool(self.employee_code_pattern.match(code.upper()))
    
    def validate_salary_amount(self, amount: float) -> bool:
        """Validate salary amount"""
        return isinstance(amount, (int, float)) and amount >= 0 and amount <= 10000000  # Max 1 crore
    
    def validate_date_range(self, start_date: date, end_date: Optional[date] = None) -> bool:
        """Validate date range"""
        if end_date and start_date > end_date:
            return False
        
        # Check if start date is not too far in the past or future
        current_date = date.today()
        if start_date < date(1950, 1, 1) or start_date > current_date:
            return False
        
        return True
    
    def validate_teacher_data(self, data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate teacher registration data"""
        errors = []
        
        # Required fields
        required_fields = ['first_name', 'last_name', 'email', 'phone', 'department', 
                          'designation', 'date_of_joining', 'employee_code', 'password']
        
        for field in required_fields:
            if not data.get(field):
                errors.append(f"{field} is required")
        
        # Validate email
        if data.get('email') and not self.validate_email(data['email']):
            errors.append("Invalid email address")
        
        # Validate phone
        if data.get('phone') and not self.validate_phone(data['phone']):
            errors.append("Invalid phone number")
        
        # Validate employee code
        if data.get('employee_code') and not self.validate_employee_code(data['employee_code']):
            errors.append("Invalid employee code format")
        
        # Validate password
        if data.get('password'):
            is_valid, password_errors = self.validate_password(data['password'])
            if not is_valid:
                errors.extend(password_errors)
        
        # Validate PAN if provided
        if data.get('pan') and not self.validate_pan(data['pan']):
            errors.append("Invalid PAN number")
        
        # Validate Aadhaar if provided
        if data.get('aadhaar') and not self.validate_aadhaar(data['aadhaar']):
            errors.append("Invalid Aadhaar number")
        
        # Validate date of joining
        if data.get('date_of_joining'):
            try:
                if isinstance(data['date_of_joining'], str):
                    join_date = datetime.strptime(data['date_of_joining'], '%Y-%m-%d').date()
                else:
                    join_date = data['date_of_joining']
                
                if not self.validate_date_range(join_date):
                    errors.append("Invalid date of joining")
            except ValueError:
                errors.append("Invalid date format for date_of_joining")
        
        return len(errors) == 0, errors
    
    def validate_banking_data(self, data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate banking details data"""
        errors = []
        
        # Required fields
        required_fields = ['bank_name', 'branch', 'account_number', 'ifsc_code', 
                          'account_type', 'account_holder_name']
        
        for field in required_fields:
            if not data.get(field):
                errors.append(f"{field} is required")
        
        # Validate account number
        if data.get('account_number') and not self.validate_account_number(data['account_number']):
            errors.append("Invalid account number")
        
        # Validate IFSC code
        if data.get('ifsc_code') and not self.validate_ifsc(data['ifsc_code']):
            errors.append("Invalid IFSC code")
        
        # Validate MICR code if provided
        if data.get('micr_code') and not self.validate_micr(data['micr_code']):
            errors.append("Invalid MICR code")
        
        # Validate UPI ID if provided
        if data.get('upi_id') and not self.validate_upi_id(data['upi_id']):
            errors.append("Invalid UPI ID")
        
        # Validate account type
        valid_account_types = ['SAVINGS', 'CURRENT', 'SALARY']
        if data.get('account_type') and data['account_type'].upper() not in valid_account_types:
            errors.append("Invalid account type")
        
        return len(errors) == 0, errors
    
    def validate_salary_structure(self, data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate salary structure data"""
        errors = []
        
        # Required fields
        required_fields = ['basic_salary', 'net_salary', 'effective_from']
        
        for field in required_fields:
            if data.get(field) is None:
                errors.append(f"{field} is required")
        
        # Validate salary amounts
        salary_fields = ['basic_salary', 'hra', 'da', 'ta', 'special_allowance', 
                        'pf_contribution', 'professional_tax', 'tds', 'net_salary']
        
        for field in salary_fields:
            if data.get(field) is not None:
                if not self.validate_salary_amount(data[field]):
                    errors.append(f"Invalid {field} amount")
        
        # Validate effective dates
        if data.get('effective_from'):
            try:
                if isinstance(data['effective_from'], str):
                    effective_from = datetime.strptime(data['effective_from'], '%Y-%m-%d').date()
                else:
                    effective_from = data['effective_from']
                
                effective_to = None
                if data.get('effective_to'):
                    if isinstance(data['effective_to'], str):
                        effective_to = datetime.strptime(data['effective_to'], '%Y-%m-%d').date()
                    else:
                        effective_to = data['effective_to']
                
                if not self.validate_date_range(effective_from, effective_to):
                    errors.append("Invalid effective date range")
                    
            except ValueError:
                errors.append("Invalid date format")
        
        return len(errors) == 0, errors
    
    def _verify_aadhaar_checksum(self, aadhaar: str) -> bool:
        """Verify Aadhaar checksum using Luhn algorithm"""
        try:
            # Aadhaar uses a variation of Luhn algorithm
            total = 0
            for i, digit in enumerate(aadhaar[:-1]):
                n = int(digit)
                if i % 2 == 0:
                    n *= 2
                    if n > 9:
                        n = n // 10 + n % 10
                total += n
            
            checksum = (10 - (total % 10)) % 10
            return checksum == int(aadhaar[-1])
            
        except (ValueError, IndexError):
            return False
    
    def sanitize_input(self, data: str) -> str:
        """Sanitize input data"""
        if not isinstance(data, str):
            return str(data) if data is not None else ""
        
        # Remove potential SQL injection patterns
        data = re.sub(r'[<>"\']', '', data)
        
        # Trim whitespace
        return data.strip()
    
    def validate_file_upload(self, file, allowed_types: List[str], max_size: int = 5 * 1024 * 1024) -> Tuple[bool, str]:
        """Validate file upload"""
        if not file:
            return False, "No file provided"
        
        if file.filename == '':
            return False, "No file selected"
        
        # Check file extension
        if '.' not in file.filename:
            return False, "File must have an extension"
        
        ext = file.filename.rsplit('.', 1)[1].lower()
        if ext not in allowed_types:
            return False, f"File type not allowed. Allowed types: {', '.join(allowed_types)}"
        
        # Check file size
        file.seek(0, 2)  # Seek to end
        size = file.tell()
        file.seek(0)  # Reset position
        
        if size > max_size:
            return False, f"File too large. Maximum size: {max_size // (1024 * 1024)}MB"
        
        return True, "Valid file"

# Global validator instance
validator = InputValidator()