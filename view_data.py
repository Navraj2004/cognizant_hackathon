#!/usr/bin/env python3
"""
View decrypted teacher and banking data from the database
"""

import sqlite3
import json
from security.encryption import EncryptionManager
from tabulate import tabulate

def view_teachers():
    """View all teachers with decrypted sensitive data"""
    conn = sqlite3.connect('data/bmsit_banking.db')
    cursor = conn.cursor()
    encryption_manager = EncryptionManager()
    
    print("\n" + "="*80)
    print("TEACHERS DATA (Decrypted)")
    print("="*80)
    
    cursor.execute("""
        SELECT teacher_id, first_name, last_name, email, 
               phone_encrypted, department, designation,
               pan_encrypted, aadhaar_encrypted
        FROM teachers
    """)
    
    teachers = []
    for row in cursor.fetchall():
        teacher = {
            'ID': row[0][:15],  # Truncate ID for display
            'Name': f"{row[1]} {row[2]}",
            'Email': row[3],
            'Phone': encryption_manager.decrypt(row[4]) if row[4] else 'N/A',
            'Department': row[5][:20],  # Truncate for display
            'Designation': row[6][:15],
            'PAN': encryption_manager.decrypt(row[7]) if row[7] else 'N/A',
            'Aadhaar': encryption_manager.decrypt(row[8])[-4:] if row[8] else 'N/A'  # Show last 4 digits only
        }
        teachers.append(teacher)
    
    if teachers:
        print(tabulate(teachers, headers='keys', tablefmt='grid'))
    else:
        print("No teachers found in database")
    
    conn.close()
    return teachers

def view_banking_details():
    """View all banking details with decrypted data"""
    conn = sqlite3.connect('data/bmsit_banking.db')
    cursor = conn.cursor()
    encryption_manager = EncryptionManager()
    
    print("\n" + "="*80)
    print("BANKING DETAILS (Decrypted)")
    print("="*80)
    
    cursor.execute("""
        SELECT b.teacher_id, t.first_name, t.last_name,
               b.bank_name_encrypted, b.account_number_encrypted,
               b.ifsc_code_encrypted, b.branch_encrypted,
               b.is_verified, b.iv
        FROM banking_details b
        JOIN teachers t ON b.teacher_id = t.teacher_id
    """)
    
    banking = []
    for row in cursor.fetchall():
        try:
            iv = row[8]
            bank_data = {
                'Teacher': f"{row[1]} {row[2]}"[:20],
                'Bank': encryption_manager.decrypt_with_iv(row[3], iv) if row[3] else 'N/A',
                'Account': encryption_manager.decrypt_with_iv(row[4], iv)[-4:] if row[4] else 'N/A',  # Show last 4 digits
                'IFSC': encryption_manager.decrypt_with_iv(row[5], iv) if row[5] else 'N/A',
                'Branch': encryption_manager.decrypt_with_iv(row[6], iv)[:20] if row[6] else 'N/A',
                'Verified': '✓' if row[7] else '✗'
            }
            banking.append(bank_data)
        except Exception as e:
            print(f"Error decrypting data for {row[1]} {row[2]}: {str(e)}")
    
    if banking:
        print(tabulate(banking, headers='keys', tablefmt='grid'))
    else:
        print("No banking details found in database")
    
    conn.close()
    return banking

def view_summary():
    """View database summary statistics"""
    conn = sqlite3.connect('data/bmsit_banking.db')
    cursor = conn.cursor()
    
    print("\n" + "="*80)
    print("DATABASE SUMMARY")
    print("="*80)
    
    stats = []
    
    # Count teachers
    cursor.execute("SELECT COUNT(*) FROM teachers")
    stats.append(('Total Teachers', cursor.fetchone()[0]))
    
    # Count banking details
    cursor.execute("SELECT COUNT(*) FROM banking_details")
    stats.append(('Banking Records', cursor.fetchone()[0]))
    
    # Count verified banking
    cursor.execute("SELECT COUNT(*) FROM banking_details WHERE is_verified = 1")
    stats.append(('Verified Banking', cursor.fetchone()[0]))
    
    # Count salary transactions
    cursor.execute("SELECT COUNT(*) FROM salary_transactions")
    stats.append(('Salary Transactions', cursor.fetchone()[0]))
    
    # Count departments
    cursor.execute("SELECT COUNT(DISTINCT department) FROM teachers")
    stats.append(('Departments', cursor.fetchone()[0]))
    
    print(tabulate(stats, headers=['Metric', 'Count'], tablefmt='grid'))
    
    conn.close()

if __name__ == "__main__":
    try:
        # First check if tabulate is installed
        from tabulate import tabulate
    except ImportError:
        print("Installing required package: tabulate")
        import subprocess
        subprocess.check_call(['pip', 'install', 'tabulate'])
        from tabulate import tabulate
    
    print("\nBMSIT Banking System - Data Viewer")
    print("=" * 50)
    
    # View summary first
    view_summary()
    
    # View teachers
    view_teachers()
    
    # View banking details  
    view_banking_details()
    
    print("\n" + "="*80)
    print("Note: Sensitive data is partially masked for security")
    print("="*80)