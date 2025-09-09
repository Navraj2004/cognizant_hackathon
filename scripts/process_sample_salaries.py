#!/usr/bin/env python3
"""
Quick script to process some sample salary transactions
"""

import os
import sys
from datetime import datetime

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules.salary.services import salary_service

# Teachers with verified banking
teachers = [
    'BMSIT_2025_0009',  # BMSIT0011
    'BMSIT_2025_0011',  # BMSIT0013
    'BMSIT_2025_0012',  # BMSIT0014
    'BMSIT_2025_0013',  # BMSIT0015
    'BMSIT_2025_0014',  # BMSIT0016
]

# Process salaries for last 3 months
months = [8, 7, 6]  # Aug, Jul, Jun 2025
year = 2025

print("🔵 Processing sample salary transactions...")

transaction_count = 0
for month in months:
    month_name = datetime(year, month, 1).strftime('%B %Y')
    print(f"\n📅 Processing {month_name}...")
    
    for teacher_id in teachers:
        try:
            success, transaction_id, message = salary_service.process_monthly_salary(
                teacher_id, month, year, "SYSTEM", "NEFT"
            )
            
            if success:
                transaction_count += 1
                print(f"  ✅ {teacher_id}: {transaction_id}")
            else:
                print(f"  ❌ {teacher_id}: {message}")
                
        except Exception as e:
            print(f"  ❌ {teacher_id}: Error - {str(e)}")

print(f"\n✅ Created {transaction_count} salary transactions")
print("🚀 Ready to test the system!")