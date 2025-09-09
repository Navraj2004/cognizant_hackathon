#!/usr/bin/env python3
"""
Simple viewer for database tables (shows raw data including encrypted fields)
"""

import sqlite3
from tabulate import tabulate

def view_table(table_name):
    """View any table with basic formatting"""
    conn = sqlite3.connect('data/bmsit_banking.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    print(f"\n{'='*80}")
    print(f"TABLE: {table_name.upper()}")
    print('='*80)
    
    # Get all data
    cursor.execute(f"SELECT * FROM {table_name}")
    rows = cursor.fetchall()
    
    if rows:
        # Convert to list of dicts for tabulate
        data = []
        for row in rows:
            row_dict = {}
            for key in row.keys():
                value = row[key]
                # Truncate long values (like encrypted data)
                if isinstance(value, bytes):
                    row_dict[key] = f"<encrypted:{len(value)}bytes>"
                elif isinstance(value, str) and len(value) > 30:
                    row_dict[key] = value[:27] + "..."
                else:
                    row_dict[key] = value
            data.append(row_dict)
        
        print(tabulate(data, headers='keys', tablefmt='grid'))
        print(f"Total records: {len(rows)}")
    else:
        print(f"No records found in {table_name}")
    
    conn.close()

def main():
    print("\nBMSIT Banking System - Database Viewer")
    print("=" * 50)
    print("\nNote: Encrypted fields shown as <encrypted:XXbytes>")
    print("Use the web interface to view decrypted data\n")
    
    # View main tables
    tables = ['teachers', 'banking_details', 'salary_transactions', 'admin_users']
    
    for table in tables:
        try:
            view_table(table)
        except Exception as e:
            print(f"Error viewing {table}: {e}")

if __name__ == "__main__":
    main()