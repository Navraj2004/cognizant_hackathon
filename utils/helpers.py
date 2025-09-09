from flask import jsonify
from typing import Any, Dict, List, Optional
import math
from datetime import datetime, date
import json

def success_response(data: Any = None, status_code: int = 200) -> tuple:
    """Create standardized success response"""
    response = {
        'success': True,
        'data': data,
        'timestamp': datetime.now().isoformat()
    }
    return jsonify(response), status_code

def error_response(message: str, status_code: int = 400, details: Any = None) -> tuple:
    """Create standardized error response"""
    response = {
        'success': False,
        'error': {
            'message': message,
            'details': details
        },
        'timestamp': datetime.now().isoformat()
    }
    return jsonify(response), status_code

def paginate_results(items: List[Any], page: int = 1, per_page: int = 20) -> Dict[str, Any]:
    """Paginate list of items"""
    total_items = len(items)
    total_pages = math.ceil(total_items / per_page) if total_items > 0 else 1
    
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    
    page_items = items[start_idx:end_idx]
    
    return {
        'items': page_items,
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total_items': total_items,
            'total_pages': total_pages,
            'has_prev': page > 1,
            'has_next': page < total_pages,
            'prev_page': page - 1 if page > 1 else None,
            'next_page': page + 1 if page < total_pages else None
        }
    }

def format_currency(amount: float, currency: str = 'INR') -> str:
    """Format amount as currency"""
    if currency == 'INR':
        # Indian number format with commas
        if amount >= 10000000:  # 1 crore
            crores = amount / 10000000
            return f"₹{crores:.2f} Cr"
        elif amount >= 100000:  # 1 lakh
            lakhs = amount / 100000
            return f"₹{lakhs:.2f} L"
        else:
            return f"₹{amount:,.2f}"
    else:
        return f"{currency} {amount:,.2f}"

def mask_sensitive_data(data: str, mask_char: str = '*', visible_chars: int = 4) -> str:
    """Mask sensitive data showing only last few characters"""
    if not data or len(data) <= visible_chars:
        return mask_char * len(data) if data else ""
    
    masked_part = mask_char * (len(data) - visible_chars)
    visible_part = data[-visible_chars:]
    return masked_part + visible_part

def format_account_number(account_number: str) -> str:
    """Format bank account number for display"""
    if not account_number:
        return ""
    
    # Remove spaces and format with spaces every 4 digits
    clean_number = account_number.replace(' ', '')
    formatted = ' '.join([clean_number[i:i+4] for i in range(0, len(clean_number), 4)])
    return formatted

def format_ifsc_code(ifsc: str) -> str:
    """Format IFSC code for display"""
    if not ifsc or len(ifsc) != 11:
        return ifsc
    
    # Format as ABCD0123456
    return f"{ifsc[:4]} {ifsc[4]} {ifsc[5:]}"

def validate_indian_financial_year(year: int) -> bool:
    """Validate if year is a valid Indian financial year"""
    current_year = datetime.now().year
    return 2000 <= year <= current_year + 1

def get_financial_year(date_obj: date = None) -> str:
    """Get financial year for given date (April to March)"""
    if date_obj is None:
        date_obj = date.today()
    
    if date_obj.month >= 4:  # April to March
        start_year = date_obj.year
        end_year = date_obj.year + 1
    else:
        start_year = date_obj.year - 1
        end_year = date_obj.year
    
    return f"{start_year}-{str(end_year)[-2:]}"

def format_phone_number(phone: str) -> str:
    """Format phone number for display"""
    if not phone:
        return ""
    
    # Remove country code and format as +91 XXXXX XXXXX
    clean_phone = phone.replace('+91', '').replace(' ', '').replace('-', '')
    if len(clean_phone) == 10:
        return f"+91 {clean_phone[:5]} {clean_phone[5:]}"
    return phone

def safe_float(value: Any, default: float = 0.0) -> float:
    """Safely convert value to float"""
    try:
        return float(value) if value is not None else default
    except (ValueError, TypeError):
        return default

def safe_int(value: Any, default: int = 0) -> int:
    """Safely convert value to int"""
    try:
        return int(value) if value is not None else default
    except (ValueError, TypeError):
        return default

def generate_reference_number(prefix: str = "REF") -> str:
    """Generate unique reference number"""
    from security.encryption import encryption_manager
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    random_part = encryption_manager.generate_secure_id()[:8].upper()
    return f"{prefix}_{timestamp}_{random_part}"

def clean_string(value: str) -> str:
    """Clean and normalize string"""
    if not isinstance(value, str):
        return str(value) if value is not None else ""
    
    return value.strip().upper()

def parse_date(date_str: str, format_str: str = "%Y-%m-%d") -> Optional[date]:
    """Parse date string to date object"""
    try:
        return datetime.strptime(date_str, format_str).date()
    except (ValueError, TypeError):
        return None

def serialize_datetime(obj):
    """JSON serializer for datetime objects"""
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")

def deep_merge_dict(dict1: Dict, dict2: Dict) -> Dict:
    """Deep merge two dictionaries"""
    result = dict1.copy()
    for key, value in dict2.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge_dict(result[key], value)
        else:
            result[key] = value
    return result

def get_client_ip(request) -> str:
    """Get client IP address from request"""
    # Check for forwarded IP first (behind proxy)
    if request.headers.get('X-Forwarded-For'):
        return request.headers.get('X-Forwarded-For').split(',')[0].strip()
    elif request.headers.get('X-Real-IP'):
        return request.headers.get('X-Real-IP')
    else:
        return request.remote_addr or 'unknown'

def calculate_age(birth_date: date) -> int:
    """Calculate age from birth date"""
    today = date.today()
    return today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))

def is_valid_json(json_string: str) -> bool:
    """Check if string is valid JSON"""
    try:
        json.loads(json_string)
        return True
    except (ValueError, TypeError):
        return False

def truncate_string(text: str, length: int = 50, suffix: str = "...") -> str:
    """Truncate string to specified length"""
    if not text or len(text) <= length:
        return text or ""
    
    return text[:length - len(suffix)] + suffix

def get_month_name(month_num: int) -> str:
    """Get month name from month number"""
    months = [
        "", "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December"
    ]
    return months[month_num] if 1 <= month_num <= 12 else ""

def format_file_size(bytes_size: int) -> str:
    """Format file size in human readable format"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes_size < 1024.0:
            return f"{bytes_size:.1f} {unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.1f} TB"