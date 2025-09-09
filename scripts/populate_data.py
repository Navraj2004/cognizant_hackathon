#!/usr/bin/env python3
"""
BMSIT Banking System - Data Population Script
Populates the system with realistic sample data for testing and demonstration
"""

import os
import sys
import random
from datetime import datetime, date, timedelta
from faker import Faker
import json

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database.db_manager import db_manager
from security.encryption import encryption_manager
from modules.teachers.services import teacher_service
from modules.banking.services import banking_service
from modules.salary.services import salary_service
from utils.audit_logger import audit_logger

# Initialize Faker for generating realistic data
fake = Faker('en_IN')  # Indian locale for realistic Indian names and data

# Configuration
SAMPLE_TEACHERS = 50
BANKING_SUCCESS_RATE = 0.8  # 80% of teachers will have banking details
SALARY_MONTHS = 6  # Generate salary data for last 6 months

class DataPopulator:
    """Handles population of sample data"""
    
    def __init__(self):
        self.departments = [
            'Computer Science and Engineering',
            'Electronics and Communication Engineering',
            'Mechanical Engineering',
            'Civil Engineering',
            'Information Science and Engineering',
            'Biotechnology',
            'Master of Computer Applications',
            'Master of Business Administration'
        ]
        
        self.designations = [
            'Professor',
            'Associate Professor', 
            'Assistant Professor',
            'Lecturer'
        ]
        
        self.dept_codes = {
            'Computer Science and Engineering': 'CSE',
            'Electronics and Communication Engineering': 'ECE',
            'Mechanical Engineering': 'ME',
            'Civil Engineering': 'CE',
            'Information Science and Engineering': 'ISE',
            'Biotechnology': 'BT',
            'Master of Computer Applications': 'MCA',
            'Master of Business Administration': 'MBA'
        }
        
        self.indian_banks = [
            'State Bank of India',
            'HDFC Bank',
            'ICICI Bank',
            'Axis Bank',
            'Bank of Baroda',
            'Canara Bank',
            'Punjab National Bank',
            'Bank of India',
            'Indian Bank',
            'Union Bank of India',
            'Kotak Mahindra Bank',
            'IndusInd Bank'
        ]
        
        self.created_teachers = []
        self.dept_counters = {dept: 1 for dept in self.departments}
        
    def generate_employee_code(self, department, year=None):
        """Generate employee code in BMSIT format - simple numeric format to match validation"""
        # Use simple numeric format that matches validation: BMSIT + 4-6 digits
        sequence = sum(self.dept_counters.values()) + 1  # Global sequence across departments
        self.dept_counters[department] += 99
        
        # Format: BMSIT + sequence(4 digits) = BMSIT1001
        return f"BMSIT{sequence:04d}"
    
    def generate_pan_number(self):
        """Generate realistic PAN number"""
        letters = ''.join(random.choices('ABCDEFGHIJKLMNOPQRSTUVWXYZ', k=5))
        digits = ''.join(random.choices('0123456789', k=4))
        last_letter = random.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ')
        return f"{letters}{digits}{last_letter}"
    
    def generate_aadhaar_number(self):
        """Generate realistic Aadhaar number with valid checksum"""
        # Generate first 11 digits starting with 2-9
        first_digit = str(random.randint(2, 9))
        remaining_digits = ''.join(random.choices('0123456789', k=10))
        partial_aadhaar = first_digit + remaining_digits
        
        # Calculate checksum using Aadhaar's Luhn variant
        total = 0
        for i, digit in enumerate(partial_aadhaar):
            n = int(digit)
            if i % 2 == 0:
                n *= 2
                if n > 9:
                    n = n // 10 + n % 10
            total += n
        
        checksum = (10 - (total % 10)) % 10
        return partial_aadhaar + str(checksum)
    
    def generate_ifsc_code(self, bank_name):
        """Generate realistic IFSC code based on bank - 4 letter bank code + 0 + 6 alphanumeric"""
        bank_codes = {
            'State Bank of India': 'SBIN',
            'HDFC Bank': 'HDFC',
            'ICICI Bank': 'ICIC',
            'Axis Bank': 'UTIB',
            'Bank of Baroda': 'BARB',
            'Canara Bank': 'CNRB',
            'Punjab National Bank': 'PUNB',
            'Bank of India': 'BKID',
            'Indian Bank': 'IDIB',
            'Union Bank of India': 'UBIN',
            'Kotak Mahindra Bank': 'KKBK',
            'IndusInd Bank': 'INDB'
        }
        
        code = bank_codes.get(bank_name, 'BANK')
        # IFSC format: 4 letters + 0 + 6 alphanumeric
        branch_code = ''.join(random.choices('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', k=6))
        return f"{code}0{branch_code}"
    
    def populate_teachers(self):
        """Create sample teachers"""
        print(f"\n🔵 Creating {SAMPLE_TEACHERS} sample teachers...")
        
        for i in range(SAMPLE_TEACHERS):
            # Generate realistic teacher data
            gender = random.choice(['male', 'female'])
            first_name = fake.first_name_male() if gender == 'male' else fake.first_name_female()
            last_name = fake.last_name()
            
            department = random.choice(self.departments)
            employee_code = self.generate_employee_code(department)
            
            # Create realistic email based on name
            email_name = f"{first_name.lower()}.{last_name.lower()}"
            email = f"{email_name}@bmsit.in"
            
            # Generate joining date (within last 10 years)
            start_date = datetime.now() - timedelta(days=10*365)
            end_date = datetime.now() - timedelta(days=30)  # At least 30 days old
            join_date = fake.date_between(start_date=start_date, end_date=end_date)
            
            teacher_data = {
                'first_name': first_name,
                'last_name': last_name,
                'email': email,
                'phone': f"{random.randint(6000000000, 9999999999)}",  # Indian mobile format starting with 6-9
                'department': department,
                'designation': random.choice(self.designations),
                'date_of_joining': join_date.strftime('%Y-%m-%d'),
                'employee_code': employee_code,
                'pan': self.generate_pan_number(),
                'aadhaar': self.generate_aadhaar_number(),
                'password': f"Teacher@1"
            }
            
            try:
                success, teacher_id, message = teacher_service.create_teacher(teacher_data, "SYSTEM")
                if success:
                    self.created_teachers.append({
                        'teacher_id': teacher_id,
                        'data': teacher_data
                    })
                    print(f"  ✅ Created: {employee_code} - {first_name} {last_name} ({department})")
                else:
                    print(f"  ❌ Failed to create {employee_code}: {message}")
            except Exception as e:
                print(f"  ❌ Error creating {employee_code}: {str(e)}")
        
        print(f"\n✅ Successfully created {len(self.created_teachers)} teachers")
        return True
    
    def populate_banking_details(self):
        """Add banking details for teachers"""
        print(f"\n🔵 Adding banking details for teachers...")
        
        banking_count = 0
        verified_count = 0
        
        for teacher in self.created_teachers:
            # Only add banking details for some teachers (realistic scenario)
            if random.random() < BANKING_SUCCESS_RATE:
                bank_name = random.choice(self.indian_banks)
                account_number = f"{random.randint(10000000, 99999999)}{random.randint(10000, 99999)}"
                
                banking_data = {
                    'bank_name': bank_name,
                    'branch': f"{fake.city()} Branch",
                    'account_number': account_number,
                    'ifsc_code': self.generate_ifsc_code(bank_name),
                    'account_type': random.choice(['Savings', 'Current']),
                    'account_holder_name': f"{teacher['data']['first_name']} {teacher['data']['last_name']}",
                    'micr_code': f"{random.randint(100000000, 999999999)}",
                    'upi_id': f"{teacher['data']['first_name'].lower()}.{teacher['data']['last_name'].lower()}@{random.choice(['paytm', 'googlepay', 'phonepe'])}"
                }
                
                try:
                    success, banking_id, message = banking_service.add_banking_details(
                        teacher['teacher_id'], 
                        banking_data, 
                        teacher['teacher_id']
                    )
                    
                    if success:
                        banking_count += 1
                        
                        # Verify some banking details (70% verification rate)
                        if random.random() < 0.7:
                            verify_success, verify_message = banking_service.verify_banking_details(
                                banking_id,
                                "SYSTEM"
                            )
                            if verify_success:
                                verified_count += 1
                        
                        print(f"  ✅ Added banking for {teacher['data']['employee_code']} - {bank_name}")
                    else:
                        print(f"  ❌ Failed banking for {teacher['data']['employee_code']}: {message}")
                        
                except Exception as e:
                    print(f"  ❌ Error adding banking for {teacher['data']['employee_code']}: {str(e)}")
        
        print(f"\n✅ Added banking details for {banking_count} teachers")
        print(f"✅ Verified banking details for {verified_count} teachers")
        return True
    
    def populate_salary_structures(self):
        """Create salary structures for teachers"""
        print(f"\n🔵 Creating salary structures...")
        
        salary_count = 0
        
        # Salary ranges based on designation
        salary_ranges = {
            'Professor': (80000, 150000),
            'Associate Professor': (60000, 100000),
            'Assistant Professor': (40000, 80000),
            'Lecturer': (25000, 50000)
        }
        
        for teacher in self.created_teachers:
            designation = teacher['data']['designation']
            min_sal, max_sal = salary_ranges[designation]
            
            basic_salary = random.randint(min_sal, max_sal)
            
            # Calculate other components as percentages of basic
            hra = basic_salary * 0.20  # 20% HRA
            da = basic_salary * 0.12   # 12% DA  
            ta = basic_salary * 0.05   # 5% TA
            special_allowance = basic_salary * 0.08  # 8% Special allowance
            
            # Deductions
            pf_contribution = basic_salary * 0.12  # 12% PF
            professional_tax = 200  # Fixed PT
            tds = max(0, (basic_salary + hra + da + ta + special_allowance - 250000) * 0.05)  # 5% TDS if applicable
            
            net_salary = (basic_salary + hra + da + ta + special_allowance) - (pf_contribution + professional_tax + tds)
            
            salary_data = {
                'teacher_id': teacher['teacher_id'],
                'basic_salary': basic_salary,
                'hra': hra,
                'da': da, 
                'ta': ta,
                'special_allowance': special_allowance,
                'pf_contribution': pf_contribution,
                'professional_tax': professional_tax,
                'tds': tds,
                'net_salary': net_salary,
                'effective_from': teacher['data']['date_of_joining']
            }
            
            try:
                success, salary_id, message = salary_service.create_salary_structure(
                    salary_data,
                    "SYSTEM"
                )
                
                if success:
                    salary_count += 1
                    print(f"  ✅ Salary structure for {teacher['data']['employee_code']} - ₹{net_salary:,.0f} net")
                else:
                    print(f"  ❌ Failed salary structure for {teacher['data']['employee_code']}: {message}")
                    
            except Exception as e:
                print(f"  ❌ Error creating salary structure for {teacher['data']['employee_code']}: {str(e)}")
        
        print(f"\n✅ Created salary structures for {salary_count} teachers")
        return True
    
    def populate_salary_transactions(self):
        """Create historical salary transactions"""
        print(f"\n🔵 Creating salary transaction history...")
        
        transaction_count = 0
        
        # Generate transactions for last few months
        current_date = datetime.now()
        
        for month_offset in range(SALARY_MONTHS):
            process_date = current_date - timedelta(days=30 * (month_offset + 1))
            salary_month = process_date.month
            salary_year = process_date.year
            
            print(f"\n  📅 Processing {process_date.strftime('%B %Y')}...")
            
            for teacher in self.created_teachers:
                # Check if teacher was employed during this month
                join_date = datetime.strptime(teacher['data']['date_of_joining'], '%Y-%m-%d')
                if join_date > process_date:
                    continue  # Teacher hadn't joined yet
                
                # Get teacher's salary structure
                try:
                    salary_structure = self.get_teacher_salary_structure(teacher['teacher_id'])
                    if not salary_structure:
                        continue
                    
                    # Create transaction
                    payment_status = random.choices(
                        ['SUCCESS', 'PENDING', 'FAILED'],
                        weights=[85, 10, 5]  # 85% success, 10% pending, 5% failed
                    )[0]
                    
                    payment_mode = random.choice(['NEFT', 'RTGS', 'IMPS'])
                    
                    transaction_data = {
                        'salary_month': salary_month,
                        'salary_year': salary_year,
                        'gross_amount': salary_structure['gross_salary'],
                        'net_amount': salary_structure['net_salary'],
                        'payment_mode': payment_mode,
                        'payment_status': payment_status,
                        'payment_date': process_date.strftime('%Y-%m-%d') if payment_status == 'SUCCESS' else None,
                        'transaction_ref': f"TXN{random.randint(100000000, 999999999)}" if payment_status == 'SUCCESS' else None,
                        'remarks': f"Salary for {process_date.strftime('%B %Y')}"
                    }
                    
                    success, transaction_id, message = salary_service.process_monthly_salary(
                        teacher['teacher_id'],
                        salary_month,
                        salary_year,
                        "SYSTEM",
                        payment_mode
                    )
                    
                    if success:
                        transaction_count += 1
                    
                except Exception as e:
                    print(f"    ❌ Error processing salary for {teacher['data']['employee_code']}: {str(e)}")
            
            print(f"    ✅ Processed salaries for {salary_month:02d}/{salary_year}")
        
        print(f"\n✅ Created {transaction_count} salary transactions")
        return True
    
    def get_teacher_salary_structure(self, teacher_id):
        """Get teacher's current salary structure"""
        try:
            query = """
                SELECT * FROM salary_structure 
                WHERE teacher_id = ? AND (effective_to IS NULL OR effective_to >= date('now'))
                ORDER BY effective_from DESC 
                LIMIT 1
            """
            result = db_manager.execute_query(query, (teacher_id,))
            
            if result:
                structure = dict(result[0])
                structure['gross_salary'] = (
                    structure['basic_salary'] + structure['hra'] + 
                    structure['da'] + structure['ta'] + structure['special_allowance']
                )
                return structure
            return None
            
        except Exception as e:
            print(f"Error getting salary structure for {teacher_id}: {str(e)}")
            return None
    
    def create_sample_audit_logs(self):
        """Create some sample audit log entries"""
        print(f"\n🔵 Creating sample audit logs...")
        
        log_count = 0
        actions = [
            'LOGIN', 'LOGOUT', 'CREATE_TEACHER', 'UPDATE_TEACHER', 
            'ADD_BANKING_DETAILS', 'VERIFY_BANKING_DETAILS', 'PROCESS_SALARY'
        ]
        
        # Create logs for various activities over the past month
        for _ in range(100):  # Create 100 sample log entries
            action = random.choice(actions)
            user_type = random.choice(['ADMIN', 'TEACHER'])
            entity_type = random.choice(['TEACHER', 'BANKING', 'SALARY', 'AUTH'])
            
            # Create log entry
            audit_logger.log_action(
                user_id="SYSTEM",
                user_type="SYSTEM", 
                action=action,
                entity_type=entity_type,
                entity_id=random.choice(self.created_teachers)['teacher_id'] if self.created_teachers else None,
                old_value=None,
                new_value={'action': 'sample_data_creation', 'timestamp': datetime.now().isoformat()}
            )
            log_count += 1
        
        print(f"✅ Created {log_count} sample audit log entries")
        return True
    
    def run_population(self):
        """Run the complete data population process"""
        print("=" * 80)
        print("🚀 BMSIT Banking System - Data Population Script")
        print("=" * 80)
        print(f"📊 Configuration:")
        print(f"   • Sample Teachers: {SAMPLE_TEACHERS}")
        print(f"   • Banking Success Rate: {BANKING_SUCCESS_RATE*100}%")
        print(f"   • Salary History Months: {SALARY_MONTHS}")
        print("=" * 80)
        
        try:
            # Initialize database
            print("\n🔵 Initializing database...")
            db_manager.init_database()
            print("✅ Database initialized")
            
            # Step 1: Create teachers
            if not self.populate_teachers():
                print("❌ Failed to populate teachers")
                return False
            
            # Step 2: Add banking details 
            if not self.populate_banking_details():
                print("❌ Failed to populate banking details")
                return False
            
            # Step 3: Create salary structures
            if not self.populate_salary_structures():
                print("❌ Failed to populate salary structures") 
                return False
            
            # Step 4: Create salary transactions
            if not self.populate_salary_transactions():
                print("❌ Failed to populate salary transactions")
                return False
            
            # Step 5: Create audit logs
            if not self.create_sample_audit_logs():
                print("❌ Failed to create audit logs")
                return False
            
            # Success summary
            print("\n" + "=" * 80)
            print("🎉 DATA POPULATION COMPLETED SUCCESSFULLY!")
            print("=" * 80)
            print(f"✅ Teachers Created: {len(self.created_teachers)}")
            print(f"✅ Departments Covered: {len(set(t['data']['department'] for t in self.created_teachers))}")
            print(f"✅ Banking Details Added: ~{int(len(self.created_teachers) * BANKING_SUCCESS_RATE)}")
            print(f"✅ Salary Transactions: Multiple months of history")
            print(f"✅ Audit Logs: Comprehensive activity tracking")
            print("\n🌐 You can now login and explore the fully populated system!")
            print("   Admin: admin / BMSIT@2024")
            print("   Demo Teacher: demo.teacher@bmsit.in / Teacher@123")
            print("=" * 80)
            
            return True
            
        except Exception as e:
            print(f"\n❌ Data population failed: {str(e)}")
            return False

def main():
    """Main execution function"""
    populator = DataPopulator()
    success = populator.run_population()
    
    if success:
        print("\n🚀 Ready to start the server: python3 app.py")
        sys.exit(0)
    else:
        print("\n💥 Data population failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()