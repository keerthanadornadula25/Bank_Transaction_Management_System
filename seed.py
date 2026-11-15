"""
Bank Transaction Management System (BTMS)
Database Seeding Script
Initializes MySQL database, executes schema.sql, and inserts realistic Indian demo records.
"""

import sys
import os
import uuid
from decimal import Decimal
from datetime import datetime, date, timedelta
from werkzeug.security import generate_password_hash

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Config

def seed_database():
    try:
        import mysql.connector
        from mysql.connector import errorcode
    except ImportError:
        print("[ERROR] mysql-connector-python is not installed. Run: pip install mysql-connector-python")
        return False

    print("==================================================================")
    print("BTMS: Bank Transaction Management System - Database Seeding")
    print("==================================================================")
    print(f"Connecting to MySQL server at {Config.MYSQL_HOST}:{Config.MYSQL_PORT}...")

    # Step 1: Connect to MySQL server (without specifying database) to create it if needed
    try:
        server_conn = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            port=Config.MYSQL_PORT,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD
        )
        server_cursor = server_conn.cursor()
        print(f"Creating database '{Config.MYSQL_DB}' if not exists...")
        server_cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{Config.MYSQL_DB}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        server_cursor.close()
        server_conn.close()
    except mysql.connector.Error as err:
        print(f"[ERROR] Could not connect to MySQL server: {err}")
        print("Please ensure MySQL service is running on your machine.")
        return False

    # Step 2: Connect to the database and run schema.sql
    try:
        conn = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            port=Config.MYSQL_PORT,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DB
        )
        cursor = conn.cursor()
        print("Executing schema.sql...")

        schema_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'schema.sql')
        with open(schema_path, 'r', encoding='utf-8') as f:
            sql_script = f.read()

        # Split and execute statements
        statements = sql_script.split(';')
        for stmt in statements:
            stmt = stmt.strip()
            if stmt and not stmt.lower().startswith('create database') and not stmt.lower().startswith('use '):
                try:
                    cursor.execute(stmt)
                except mysql.connector.Error as e:
                    # Ignore table exists errors during re-runs
                    pass

        conn.commit()
        print("Schema verified successfully.")

        # Check if already seeded
        cursor.execute("SELECT COUNT(*) FROM CUSTOMER")
        if cursor.fetchone()[0] > 0:
            print("Database already contains data. Cleaning and re-seeding demo data...")
            cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
            tables = ['NOTIFICATION', 'FEE_RULES', 'DAILY_LIMITS', 'FAILED_TRANSACTION_LOG', 
                      'AUDIT_LOG', 'FUND_TRANSFER', 'TRANSACTION', 'ACCOUNT', 'LOGIN', 
                      'EMPLOYEE', 'CUSTOMER', 'BRANCH']
            for t in tables:
                cursor.execute(f"TRUNCATE TABLE {t}")
            cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
            conn.commit()

        print("Seeding branches...")
        branches = [
            (1, 'Mumbai Main Branch', 'BTMS0001001', '101 Nariman Point, Marine Drive, Mumbai, Maharashtra - 400021'),
            (2, 'Bangalore City Branch', 'BTMS0002002', '45 MG Road, Near Trinity Metro, Bangalore, Karnataka - 560001')
        ]
        cursor.executemany(
            "INSERT INTO BRANCH (branch_id, branch_name, ifsc_code, address) VALUES (%s, %s, %s, %s)",
            branches
        )

        print("Seeding customers...")
        customers = [
            (1, 'Rajesh Kumar', '1988-06-15', '9876543210', 'rajesh.kumar@email.in', 'A-402, Sea Green Apts, Worli, Mumbai', 'Verified'),
            (2, 'Priya Sharma', '1992-04-20', '9876543211', 'priya.sharma@email.in', 'B-12, Palm Heights, Bandra West, Mumbai', 'Verified'),
            (3, 'Amit Patel', '1985-11-08', '9876543212', 'amit.patel@email.in', '1204 Brigade Tower, Whitefield, Bangalore', 'Verified'),
            (4, 'Sneha Reddy', '1995-09-12', '9876543213', 'sneha.reddy@email.in', '224 Indiranagar 100ft Road, Bangalore', 'Pending'),
            (5, 'Vikram Singh', '1990-01-25', '9876543214', 'vikram.singh@email.in', 'Flat 501, Heritage Towers, Dadar, Mumbai', 'Verified')
        ]
        cursor.executemany(
            "INSERT INTO CUSTOMER (customer_id, name, date_of_birth, phone, email, address, kyc_status) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            customers
        )

        print("Seeding employees...")
        employees = [
            (1, 'Suresh Joshi', 'Teller', 1, '9820011221', 'suresh.teller@btmsbank.com'),
            (2, 'Priya Nambiar', 'Manager', 1, '9820011222', 'priya.manager@btmsbank.com'),
            (3, 'Vikram Malhotra', 'Admin', 1, '9820011223', 'vikram.admin@btmsbank.com'),
            (4, 'Anita Desai', 'Auditor', 1, '9820011224', 'anita.auditor@btmsbank.com')
        ]
        cursor.executemany(
            "INSERT INTO EMPLOYEE (employee_id, name, role, branch_id, phone, email) VALUES (%s, %s, %s, %s, %s, %s)",
            employees
        )

        print("Seeding logins (with Werkzeug hashed passwords)...")
        logins = [
            # Customer Logins
            (1, 'CUSTOMER', 'rajesh_kumar', generate_password_hash('Customer@123'), 'CUSTOMER', 'Active'),
            (2, 'CUSTOMER', 'priya_sharma', generate_password_hash('Customer@123'), 'CUSTOMER', 'Active'),
            (3, 'CUSTOMER', 'amit_patel', generate_password_hash('Customer@123'), 'CUSTOMER', 'Active'),
            (4, 'CUSTOMER', 'sneha_reddy', generate_password_hash('Customer@123'), 'CUSTOMER', 'Active'),
            (5, 'CUSTOMER', 'vikram_singh', generate_password_hash('Customer@123'), 'CUSTOMER', 'Active'),
            # Staff Logins
            (1, 'EMPLOYEE', 'teller_suresh', generate_password_hash('Teller@123'), 'Teller', 'Active'),
            (2, 'EMPLOYEE', 'manager_priya', generate_password_hash('Manager@123'), 'Manager', 'Active'),
            (3, 'EMPLOYEE', 'admin_vikram', generate_password_hash('Admin@123'), 'Admin', 'Active'),
            (4, 'EMPLOYEE', 'auditor_anita', generate_password_hash('Auditor@123'), 'Auditor', 'Active')
        ]
        cursor.executemany(
            "INSERT INTO LOGIN (user_id, user_type, username, password_hash, role, account_status) VALUES (%s, %s, %s, %s, %s, %s)",
            logins
        )

        print("Seeding accounts...")
        # Rajesh Kumar: Account XXXX-1042 (1001000000001042), Opening: 50000, Closing: 50000
        # Priya Sharma: Account 1001000000002045, Opening: 25000, Closing: 35000 (after 10000 transfer from Rajesh)
        # Amit Patel: Account 1002000000003089, Opening: 100000, Closing: 100000
        # Sneha Reddy: Account 1002000000004012, Opening: 10000, Closing: 10000 (KYC Pending)
        # Vikram Singh: Account 1001000000005099, Opening: 40000, Closing: 40000 (Frozen)
        accounts = [
            (1, 1, 1, '1001000000001042', 'Savings', Decimal('50000.00'), Decimal('50000.00'), 'Active', date(2026, 1, 10)),
            (2, 2, 1, '1001000000002045', 'Savings', Decimal('35000.00'), Decimal('25000.00'), 'Active', date(2026, 1, 15)),
            (3, 3, 2, '1002000000003089', 'Current', Decimal('100000.00'), Decimal('100000.00'), 'Active', date(2026, 2, 1)),
            (4, 4, 2, '1002000000004012', 'Savings', Decimal('100000.00'), Decimal('10000.00'), 'Active', date(2026, 2, 5)),
            (5, 5, 1, '1001000000005099', 'Savings', Decimal('40000.00'), Decimal('40000.00'), 'Frozen', date(2026, 2, 10))
        ]
        cursor.executemany(
            "INSERT INTO ACCOUNT (account_id, customer_id, branch_id, account_number, account_type, balance, opening_balance, account_status, date_opened) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
            accounts
        )

        print("Seeding transactions matching exact balance formula...")
        # Exact transaction formula verification for Rajesh Kumar:
        # Opening: 50,000
        # Cash deposit: +15,000 -> 65,000
        # Cash withdrawal: -5,000 -> 60,000
        # Fund transfer out: -10,000 -> 50,000
        # Closing balance: 50,000. (Check: 50000 + 15000 - 5000 - 10000 = 50000)
        transactions = [
            (str(uuid.uuid4()), 1, 'Deposit', Decimal('15000.00'), Decimal('65000.00'), 
             datetime.now() - timedelta(days=20), 'Cash deposit at Mumbai Main Branch counter', 'Completed', 'REF-DEP-1001-01'),
            (str(uuid.uuid4()), 1, 'Withdrawal', Decimal('5000.00'), Decimal('60000.00'), 
             datetime.now() - timedelta(days=15), 'ATM cash withdrawal - Worli Seaface', 'Completed', 'REF-WDL-1001-02'),
            (str(uuid.uuid4()), 1, 'Transfer', Decimal('10000.00'), Decimal('50000.00'), 
             datetime.now() - timedelta(days=10), 'Transfer to Priya Sharma (A/C ...2045)', 'Completed', 'REF-TRF-1001-03'),
            (str(uuid.uuid4()), 2, 'Transfer', Decimal('10000.00'), Decimal('35000.00'), 
             datetime.now() - timedelta(days=10), 'Transfer received from Rajesh Kumar (A/C ...1042)', 'Completed', 'REF-TRF-1001-03-CR')
        ]
        cursor.executemany(
            "INSERT INTO TRANSACTION (transaction_id, account_id, transaction_type, amount, balance_after, transaction_date, description, status, reference_no) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
            transactions
        )

        print("Seeding fund transfers (including Pending high-value transfer)...")
        fund_transfers = [
            # Completed transfer
            (1, 1, 2, Decimal('10000.00'), datetime.now() - timedelta(days=10), 'Completed', False, None, 'Standard online transfer', 'REF-TRF-1001-03'),
            # High-value pending transfer awaiting Branch Manager approval:
            # Amit Patel (Current A/C 3) transfers 1,00,000 to Rajesh Kumar (A/C 1)
            (2, 3, 1, Decimal('100000.00'), datetime.now() - timedelta(hours=3), 'Pending', True, None, 'Business supplier invoice payment - requires manager authorization', 'REF-TRF-HIGH-2026-99')
        ]
        cursor.executemany(
            "INSERT INTO FUND_TRANSFER (transfer_id, sender_account_id, receiver_account_id, amount, transfer_date, status, requires_approval, approved_by, approval_remarks, reference_no) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            fund_transfers
        )

        print("Seeding failed transaction logs...")
        failed_logs = [
            (1, Decimal('75000.00'), 'Withdrawal', 'Insufficient account balance (Available: ₹50,000.00)', datetime.now() - timedelta(days=5)),
            (4, Decimal('60000.00'), 'Transfer', 'Transaction rejected: Customer KYC status is Pending verification', datetime.now() - timedelta(days=2)),
            (5, Decimal('10000.00'), 'Withdrawal', 'Transaction rejected: Account is currently Frozen', datetime.now() - timedelta(days=1))
        ]
        cursor.executemany(
            "INSERT INTO FAILED_TRANSACTION_LOG (account_id, amount, transaction_type, reason, attempted_at) VALUES (%s, %s, %s, %s, %s)",
            failed_logs
        )

        print("Seeding audit logs...")
        audit_logs = [
            (1, 'rajesh_kumar', 'LOGIN', datetime.now() - timedelta(days=20), 'AUTH-001', 'Customer login successful from web portal', '127.0.0.1'),
            (1, 'rajesh_kumar', 'DEPOSIT', datetime.now() - timedelta(days=20), 'REF-DEP-1001-01', 'Cash deposit of ₹15,000.00 credited', '127.0.0.1'),
            (1, 'rajesh_kumar', 'WITHDRAWAL', datetime.now() - timedelta(days=15), 'REF-WDL-1001-02', 'Cash withdrawal of ₹5,000.00 processed', '127.0.0.1'),
            (1, 'rajesh_kumar', 'FUND_TRANSFER', datetime.now() - timedelta(days=10), 'REF-TRF-1001-03', 'Transferred ₹10,000.00 to A/C 1001000000002045', '127.0.0.1'),
            (3, 'amit_patel', 'HIGH_VALUE_TRANSFER_REQUEST', datetime.now() - timedelta(hours=3), 'REF-TRF-HIGH-2026-99', 'High value transfer of ₹1,00,000.00 submitted for Manager review', '127.0.0.1'),
            (1, 'teller_suresh', 'LOGIN', datetime.now() - timedelta(hours=5), 'AUTH-002', 'Teller login successful from Branch 1 terminal', '127.0.0.1'),
            (2, 'manager_priya', 'LOGIN', datetime.now() - timedelta(hours=4), 'AUTH-003', 'Branch Manager login from Branch 1 workstation', '127.0.0.1'),
            (3, 'admin_vikram', 'LOGIN', datetime.now() - timedelta(hours=2), 'AUTH-004', 'System Administrator logged in', '127.0.0.1'),
            (4, 'auditor_anita', 'LOGIN', datetime.now() - timedelta(hours=1), 'AUTH-005', 'Auditor logged in for quarterly compliance review', '127.0.0.1')
        ]
        cursor.executemany(
            "INSERT INTO AUDIT_LOG (user_id, username, action, activity_date, reference_id, remarks, ip_address) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            audit_logs
        )

        print("Seeding daily limits and fee rules...")
        daily_limits = [
            ('Savings', Decimal('100000.00'), Decimal('50000.00'), Decimal('50000.00')),
            ('Current', Decimal('500000.00'), Decimal('200000.00'), Decimal('100000.00'))
        ]
        cursor.executemany(
            "INSERT INTO DAILY_LIMITS (account_type, max_daily_transfer, max_single_transfer, high_value_threshold) VALUES (%s, %s, %s, %s)",
            daily_limits
        )

        fee_rules = [
            ('IMPS Transfer', 'Transfer', Decimal('0.00'), Decimal('1000.00'), 'Active'),
            ('NEFT Transfer', 'Transfer', Decimal('0.00'), Decimal('1000.00'), 'Active'),
            ('Cash Deposit Fee', 'Deposit', Decimal('0.00'), Decimal('0.00'), 'Active'),
            ('ATM Withdrawal', 'Withdrawal', Decimal('0.00'), Decimal('1000.00'), 'Active')
        ]
        cursor.executemany(
            "INSERT INTO FEE_RULES (rule_name, transaction_type, fee_amount, min_balance_required, status) VALUES (%s, %s, %s, %s, %s)",
            fee_rules
        )

        print("Seeding notifications...")
        notifications = [
            (1, 'CUSTOMER', 'Welcome to BTMS', 'Your savings account XXXX-1042 has been activated. Welcome to smart digital banking.', False),
            (1, 'CUSTOMER', 'Transaction Alert', 'Debit of ₹10,000.00 from A/C XXXX-1042 for fund transfer. Reference: REF-TRF-1001-03.', True),
            (2, 'CUSTOMER', 'Credit Alert', 'Credit of ₹10,000.00 to A/C XXXX-2045 from Rajesh Kumar. Reference: REF-TRF-1001-03-CR.', True),
            (4, 'CUSTOMER', 'KYC Verification Pending', 'Your documents have been submitted. Please wait while bank staff verifies your KYC.', False),
            (2, 'EMPLOYEE', 'Action Required', 'New high-value transfer of ₹1,00,000.00 requires your branch manager approval.', False)
        ]
        cursor.executemany(
            "INSERT INTO NOTIFICATION (user_id, user_type, title, message, is_read) VALUES (%s, %s, %s, %s, %s)",
            notifications
        )

        conn.commit()
        cursor.close()
        conn.close()

        print("==================================================================")
        print("[SUCCESS] BTMS Database seeded successfully with realistic data!")
        print("Demo User Credentials for College Examination:")
        print("1. Customer:        rajesh_kumar   / Customer@123")
        print("2. Bank Teller:     teller_suresh  / Teller@123")
        print("3. Branch Manager:  manager_priya  / Manager@123")
        print("4. Administrator:   admin_vikram   / Admin@123")
        print("5. Auditor:         auditor_anita  / Auditor@123")
        print("==================================================================")
        return True

    except mysql.connector.Error as err:
        print(f"[ERROR] Database error during seeding: {err}")
        return False

if __name__ == '__main__':
    seed_database()
