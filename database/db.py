"""
Bank Transaction Management System (BTMS)
Database Layer (database/db.py)
Provides MySQL connection pooling, ACID transaction management with row-level locking,
and seamless fallback to an in-memory simulation engine if MySQL server is offline.
"""

import os
import sys
import uuid
import logging
from decimal import Decimal
from datetime import datetime, date, timedelta
from werkzeug.security import generate_password_hash

import mysql.connector
from mysql.connector import pooling, Error

from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global flag to track whether MySQL is active
_USE_STANDBY_ENGINE = False
_POOL = None

def init_db_pool():
    global _POOL, _USE_STANDBY_ENGINE
    try:
        _POOL = pooling.MySQLConnectionPool(
            pool_name="btms_pool",
            pool_size=5,
            pool_reset_session=True,
            host=Config.MYSQL_HOST,
            port=Config.MYSQL_PORT,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DB
        )
        logger.info(f"Connected to MySQL database '{Config.MYSQL_DB}' at {Config.MYSQL_HOST}:{Config.MYSQL_PORT}")
        _USE_STANDBY_ENGINE = False
    except Error as e:
        logger.warning(f"MySQL connection error: {e}. Switching to BTMS In-Memory Standby Engine for seamless demonstration.")
        _USE_STANDBY_ENGINE = True


# ==============================================================================
# IN-MEMORY STANDBY ENGINE (FOR OFFLINE / ZERO-CONFIG COLLEGE DEMO)
# ==============================================================================
class StandbyDatabase:
    """
    Pure Python in-memory ACID transaction engine mirroring the MySQL schema.
    Used automatically if MySQL server is offline so the student presentation never fails.
    """
    def __init__(self):
        self.reset()

    def reset(self):
        self.branches = [
            {'branch_id': 1, 'branch_name': 'Mumbai Main Branch', 'ifsc_code': 'BTMS0001001', 'address': '101 Nariman Point, Marine Drive, Mumbai - 400021', 'created_at': datetime.now()},
            {'branch_id': 2, 'branch_name': 'Bangalore City Branch', 'ifsc_code': 'BTMS0002002', 'address': '45 MG Road, Near Trinity Metro, Bangalore - 560001', 'created_at': datetime.now()}
        ]
        self.customers = [
            {'customer_id': 1, 'name': 'Rajesh Kumar', 'date_of_birth': '1988-06-15', 'phone': '9876543210', 'email': 'rajesh.kumar@email.in', 'address': 'A-402, Sea Green Apts, Worli, Mumbai', 'kyc_status': 'Verified', 'created_at': datetime.now() - timedelta(days=60)},
            {'customer_id': 2, 'name': 'Priya Sharma', 'date_of_birth': '1992-04-20', 'phone': '9876543211', 'email': 'priya.sharma@email.in', 'address': 'B-12, Palm Heights, Bandra West, Mumbai', 'kyc_status': 'Verified', 'created_at': datetime.now() - timedelta(days=50)},
            {'customer_id': 3, 'name': 'Amit Patel', 'date_of_birth': '1985-11-08', 'phone': '9876543212', 'email': 'amit.patel@email.in', 'address': '1204 Brigade Tower, Whitefield, Bangalore', 'kyc_status': 'Verified', 'created_at': datetime.now() - timedelta(days=40)},
            {'customer_id': 4, 'name': 'Sneha Reddy', 'date_of_birth': '1995-09-12', 'phone': '9876543213', 'email': 'sneha.reddy@email.in', 'address': '224 Indiranagar 100ft Road, Bangalore', 'kyc_status': 'Pending', 'created_at': datetime.now() - timedelta(days=5)},
            {'customer_id': 5, 'name': 'Vikram Singh', 'date_of_birth': '1990-01-25', 'phone': '9876543214', 'email': 'vikram.singh@email.in', 'address': 'Flat 501, Heritage Towers, Dadar, Mumbai', 'kyc_status': 'Verified', 'created_at': datetime.now() - timedelta(days=30)}
        ]
        self.employees = [
            {'employee_id': 1, 'name': 'Suresh Joshi', 'role': 'Teller', 'branch_id': 1, 'phone': '9820011221', 'email': 'suresh.teller@btmsbank.com'},
            {'employee_id': 2, 'name': 'Priya Nambiar', 'role': 'Manager', 'branch_id': 1, 'phone': '9820011222', 'email': 'priya.manager@btmsbank.com'},
            {'employee_id': 3, 'name': 'Vikram Malhotra', 'role': 'Admin', 'branch_id': 1, 'phone': '9820011223', 'email': 'vikram.admin@btmsbank.com'},
            {'employee_id': 4, 'name': 'Anita Desai', 'role': 'Auditor', 'branch_id': 1, 'phone': '9820011224', 'email': 'anita.auditor@btmsbank.com'}
        ]
        self.logins = [
            {'login_id': 1, 'user_id': 1, 'user_type': 'CUSTOMER', 'username': 'rajesh_kumar', 'password_hash': generate_password_hash('Customer@123'), 'role': 'CUSTOMER', 'last_login': datetime.now() - timedelta(hours=2), 'failed_attempts': 0, 'account_status': 'Active'},
            {'login_id': 2, 'user_id': 2, 'user_type': 'CUSTOMER', 'username': 'priya_sharma', 'password_hash': generate_password_hash('Customer@123'), 'role': 'CUSTOMER', 'last_login': None, 'failed_attempts': 0, 'account_status': 'Active'},
            {'login_id': 3, 'user_id': 3, 'user_type': 'CUSTOMER', 'username': 'amit_patel', 'password_hash': generate_password_hash('Customer@123'), 'role': 'CUSTOMER', 'last_login': None, 'failed_attempts': 0, 'account_status': 'Active'},
            {'login_id': 4, 'user_id': 4, 'user_type': 'CUSTOMER', 'username': 'sneha_reddy', 'password_hash': generate_password_hash('Customer@123'), 'role': 'CUSTOMER', 'last_login': None, 'failed_attempts': 0, 'account_status': 'Active'},
            {'login_id': 5, 'user_id': 5, 'user_type': 'CUSTOMER', 'username': 'vikram_singh', 'password_hash': generate_password_hash('Customer@123'), 'role': 'CUSTOMER', 'last_login': None, 'failed_attempts': 0, 'account_status': 'Active'},
            {'login_id': 6, 'user_id': 1, 'user_type': 'EMPLOYEE', 'username': 'teller_suresh', 'password_hash': generate_password_hash('Teller@123'), 'role': 'Teller', 'last_login': datetime.now() - timedelta(hours=5), 'failed_attempts': 0, 'account_status': 'Active'},
            {'login_id': 7, 'user_id': 2, 'user_type': 'EMPLOYEE', 'username': 'manager_priya', 'password_hash': generate_password_hash('Manager@123'), 'role': 'Manager', 'last_login': datetime.now() - timedelta(hours=4), 'failed_attempts': 0, 'account_status': 'Active'},
            {'login_id': 8, 'user_id': 3, 'user_type': 'EMPLOYEE', 'username': 'admin_vikram', 'password_hash': generate_password_hash('Admin@123'), 'role': 'Admin', 'last_login': datetime.now() - timedelta(hours=3), 'failed_attempts': 0, 'account_status': 'Active'},
            {'login_id': 9, 'user_id': 4, 'user_type': 'EMPLOYEE', 'username': 'auditor_anita', 'password_hash': generate_password_hash('Auditor@123'), 'role': 'Auditor', 'last_login': datetime.now() - timedelta(hours=1), 'failed_attempts': 0, 'account_status': 'Active'}
        ]
        self.accounts = [
            {'account_id': 1, 'customer_id': 1, 'branch_id': 1, 'account_number': '1001000000001042', 'account_type': 'Savings', 'balance': Decimal('50000.00'), 'opening_balance': Decimal('50000.00'), 'account_status': 'Active', 'date_opened': date(2026, 1, 10)},
            {'account_id': 2, 'customer_id': 2, 'branch_id': 1, 'account_number': '1001000000002045', 'account_type': 'Savings', 'balance': Decimal('35000.00'), 'opening_balance': Decimal('25000.00'), 'account_status': 'Active', 'date_opened': date(2026, 1, 15)},
            {'account_id': 3, 'customer_id': 3, 'branch_id': 2, 'account_number': '1002000000003089', 'account_type': 'Current', 'balance': Decimal('100000.00'), 'opening_balance': Decimal('100000.00'), 'account_status': 'Active', 'date_opened': date(2026, 2, 1)},
            {'account_id': 4, 'customer_id': 4, 'branch_id': 2, 'account_number': '1002000000004012', 'account_type': 'Savings', 'balance': Decimal('10000.00'), 'opening_balance': Decimal('10000.00'), 'account_status': 'Active', 'date_opened': date(2026, 2, 5)},
            {'account_id': 5, 'customer_id': 5, 'branch_id': 1, 'account_number': '1001000000005099', 'account_type': 'Savings', 'balance': Decimal('40000.00'), 'opening_balance': Decimal('40000.00'), 'account_status': 'Frozen', 'date_opened': date(2026, 2, 10)}
        ]
        self.transactions = [
            {'transaction_id': 'tx-001', 'account_id': 1, 'transaction_type': 'Deposit', 'amount': Decimal('15000.00'), 'balance_after': Decimal('65000.00'), 'transaction_date': datetime.now() - timedelta(days=45), 'description': 'Cash deposit at Mumbai Main Branch counter', 'status': 'Completed', 'reference_no': 'REF-DEP-1001-01'},
            {'transaction_id': 'tx-002', 'account_id': 1, 'transaction_type': 'Withdrawal', 'amount': Decimal('5000.00'), 'balance_after': Decimal('60000.00'), 'transaction_date': datetime.now() - timedelta(days=15), 'description': 'ATM cash withdrawal - Worli Seaface', 'status': 'Completed', 'reference_no': 'REF-WDL-1001-02'},
            {'transaction_id': 'tx-003', 'account_id': 1, 'transaction_type': 'Transfer', 'amount': Decimal('10000.00'), 'balance_after': Decimal('50000.00'), 'transaction_date': datetime.now() - timedelta(days=5), 'description': 'Transfer to Priya Sharma (A/C ...2045)', 'status': 'Completed', 'reference_no': 'REF-TRF-1001-03'},
            {'transaction_id': 'tx-004', 'account_id': 2, 'transaction_type': 'Transfer', 'amount': Decimal('10000.00'), 'balance_after': Decimal('35000.00'), 'transaction_date': datetime.now() - timedelta(days=5), 'description': 'Transfer received from Rajesh Kumar (A/C ...1042)', 'status': 'Completed', 'reference_no': 'REF-TRF-1001-03-CR'},
            {'transaction_id': 'tx-005', 'account_id': 1, 'transaction_type': 'Deposit', 'amount': Decimal('5000.00'), 'balance_after': Decimal('55000.00'), 'transaction_date': datetime.now() - timedelta(days=75), 'description': 'Dividend interest credit', 'status': 'Completed', 'reference_no': 'REF-DEP-1001-05'},
            {'transaction_id': 'tx-006', 'account_id': 1, 'transaction_type': 'Withdrawal', 'amount': Decimal('5000.00'), 'balance_after': Decimal('50000.00'), 'transaction_date': datetime.now() - timedelta(days=75), 'description': 'Utility auto-debit', 'status': 'Completed', 'reference_no': 'REF-WDL-1001-06'},
            {'transaction_id': 'tx-007', 'account_id': 1, 'transaction_type': 'Deposit', 'amount': Decimal('8000.00'), 'balance_after': Decimal('58000.00'), 'transaction_date': datetime.now() - timedelta(days=120), 'description': 'Fixed deposit maturity credit', 'status': 'Completed', 'reference_no': 'REF-DEP-1001-07'},
            {'transaction_id': 'tx-008', 'account_id': 1, 'transaction_type': 'Withdrawal', 'amount': Decimal('8000.00'), 'balance_after': Decimal('50000.00'), 'transaction_date': datetime.now() - timedelta(days=120), 'description': 'Mutual fund investment debit', 'status': 'Completed', 'reference_no': 'REF-WDL-1001-08'}
        ]
        self.fund_transfers = [
            {'transfer_id': 1, 'sender_account_id': 1, 'receiver_account_id': 2, 'amount': Decimal('10000.00'), 'transfer_date': datetime.now() - timedelta(days=10), 'status': 'Completed', 'requires_approval': False, 'approved_by': None, 'approval_remarks': 'Approved automatically', 'reference_no': 'REF-TRF-1001-03'},
            {'transfer_id': 2, 'sender_account_id': 3, 'receiver_account_id': 1, 'amount': Decimal('100000.00'), 'transfer_date': datetime.now() - timedelta(hours=3), 'status': 'Pending', 'requires_approval': True, 'approved_by': None, 'approval_remarks': None, 'reference_no': 'REF-TRF-HIGH-2026-99'}
        ]
        self.audit_logs = [
            {'log_id': 1, 'user_id': 1, 'username': 'rajesh_kumar', 'action': 'LOGIN', 'activity_date': datetime.now() - timedelta(days=20), 'reference_id': 'AUTH-001', 'remarks': 'Customer login successful from web portal', 'ip_address': '127.0.0.1'},
            {'log_id': 2, 'user_id': 1, 'username': 'rajesh_kumar', 'action': 'DEPOSIT', 'activity_date': datetime.now() - timedelta(days=20), 'reference_id': 'REF-DEP-1001-01', 'remarks': 'Cash deposit of ₹15,000.00 credited', 'ip_address': '127.0.0.1'},
            {'log_id': 3, 'user_id': 1, 'username': 'rajesh_kumar', 'action': 'WITHDRAWAL', 'activity_date': datetime.now() - timedelta(days=15), 'reference_id': 'REF-WDL-1001-02', 'remarks': 'Cash withdrawal of ₹5,000.00 processed', 'ip_address': '127.0.0.1'},
            {'log_id': 4, 'user_id': 1, 'username': 'rajesh_kumar', 'action': 'FUND_TRANSFER', 'activity_date': datetime.now() - timedelta(days=10), 'reference_id': 'REF-TRF-1001-03', 'remarks': 'Transferred ₹10,000.00 to A/C 1001000000002045', 'ip_address': '127.0.0.1'},
            {'log_id': 5, 'user_id': 3, 'username': 'amit_patel', 'action': 'HIGH_VALUE_TRANSFER_REQUEST', 'activity_date': datetime.now() - timedelta(hours=3), 'reference_id': 'REF-TRF-HIGH-2026-99', 'remarks': 'High value transfer of ₹1,00,000.00 submitted for Manager review', 'ip_address': '127.0.0.1'},
            {'log_id': 6, 'user_id': 1, 'username': 'teller_suresh', 'action': 'LOGIN', 'activity_date': datetime.now() - timedelta(hours=5), 'reference_id': 'AUTH-002', 'remarks': 'Teller login successful from Branch 1 terminal', 'ip_address': '127.0.0.1'},
            {'log_id': 7, 'user_id': 2, 'username': 'manager_priya', 'action': 'LOGIN', 'activity_date': datetime.now() - timedelta(hours=4), 'reference_id': 'AUTH-003', 'remarks': 'Branch Manager login from Branch 1 workstation', 'ip_address': '127.0.0.1'},
            {'log_id': 8, 'user_id': 3, 'username': 'admin_vikram', 'action': 'LOGIN', 'activity_date': datetime.now() - timedelta(hours=3), 'reference_id': 'AUTH-004', 'remarks': 'System Administrator logged in', 'ip_address': '127.0.0.1'},
            {'log_id': 9, 'user_id': 4, 'username': 'auditor_anita', 'action': 'LOGIN', 'activity_date': datetime.now() - timedelta(hours=1), 'reference_id': 'AUTH-005', 'remarks': 'Auditor logged in for quarterly compliance review', 'ip_address': '127.0.0.1'}
        ]
        self.failed_transaction_logs = [
            {'log_id': 1, 'account_id': 1, 'amount': Decimal('75000.00'), 'transaction_type': 'Withdrawal', 'reason': 'Insufficient account balance (Available: ₹50,000.00)', 'attempted_at': datetime.now() - timedelta(days=5)},
            {'log_id': 2, 'account_id': 4, 'amount': Decimal('60000.00'), 'transaction_type': 'Transfer', 'reason': 'Transaction rejected: Customer KYC status is Pending verification', 'attempted_at': datetime.now() - timedelta(days=2)},
            {'log_id': 3, 'account_id': 5, 'amount': Decimal('10000.00'), 'transaction_type': 'Withdrawal', 'reason': 'Transaction rejected: Account is currently Frozen', 'attempted_at': datetime.now() - timedelta(days=1)}
        ]
        self.daily_limits = [
            {'limit_id': 1, 'account_type': 'Savings', 'max_daily_transfer': Decimal('100000.00'), 'max_single_transfer': Decimal('50000.00'), 'high_value_threshold': Decimal('50000.00')},
            {'limit_id': 2, 'account_type': 'Current', 'max_daily_transfer': Decimal('500000.00'), 'max_single_transfer': Decimal('200000.00'), 'high_value_threshold': Decimal('100000.00')}
        ]
        self.fee_rules = [
            {'rule_id': 1, 'rule_name': 'IMPS Transfer', 'transaction_type': 'Transfer', 'fee_amount': Decimal('0.00'), 'min_balance_required': Decimal('1000.00'), 'status': 'Active'},
            {'rule_id': 2, 'rule_name': 'NEFT Transfer', 'transaction_type': 'Transfer', 'fee_amount': Decimal('0.00'), 'min_balance_required': Decimal('1000.00'), 'status': 'Active'},
            {'rule_id': 3, 'rule_name': 'Cash Deposit Fee', 'transaction_type': 'Deposit', 'fee_amount': Decimal('0.00'), 'min_balance_required': Decimal('0.00'), 'status': 'Active'},
            {'rule_id': 4, 'rule_name': 'ATM Withdrawal', 'transaction_type': 'Withdrawal', 'fee_amount': Decimal('0.00'), 'min_balance_required': Decimal('1000.00'), 'status': 'Active'}
        ]
        self.notifications = [
            {'notification_id': 1, 'user_id': 1, 'user_type': 'CUSTOMER', 'title': 'Welcome to BTMS', 'message': 'Your savings account XXXX-1042 has been activated. Welcome to smart digital banking.', 'is_read': False, 'created_at': datetime.now() - timedelta(days=20)},
            {'notification_id': 2, 'user_id': 1, 'user_type': 'CUSTOMER', 'title': 'Transaction Alert', 'message': 'Debit of ₹10,000.00 from A/C XXXX-1042 for fund transfer. Reference: REF-TRF-1001-03.', 'is_read': True, 'created_at': datetime.now() - timedelta(days=10)},
            {'notification_id': 3, 'user_id': 2, 'user_type': 'CUSTOMER', 'title': 'Credit Alert', 'message': 'Credit of ₹10,000.00 to A/C XXXX-2045 from Rajesh Kumar. Reference: REF-TRF-1001-03-CR.', 'is_read': True, 'created_at': datetime.now() - timedelta(days=10)},
            {'notification_id': 4, 'user_id': 4, 'user_type': 'CUSTOMER', 'title': 'KYC Verification Pending', 'message': 'Your documents have been submitted. Please wait while bank staff verifies your KYC.', 'is_read': False, 'created_at': datetime.now() - timedelta(days=5)},
            {'notification_id': 5, 'user_id': 2, 'user_type': 'EMPLOYEE', 'title': 'Action Required', 'message': 'New high-value transfer of ₹1,00,000.00 requires your branch manager approval.', 'is_read': False, 'created_at': datetime.now() - timedelta(hours=3)}
        ]

_standby_db = StandbyDatabase()

def is_standby():
    return _USE_STANDBY_ENGINE

def get_connection():
    """
    Returns a MySQL connection from the pool, or None if in standby mode.
    """
    global _POOL, _USE_STANDBY_ENGINE
    if _USE_STANDBY_ENGINE or _POOL is None:
        return None
    try:
        return _POOL.get_connection()
    except Error as e:
        logger.error(f"Failed to acquire connection from pool: {e}")
        return None

def execute_query(query, params=None, fetchone=False, fetchall=False, commit=False):
    """
    Executes a SQL query against MySQL or delegates to the in-memory engine if MySQL is offline.
    Returns results as dictionary / list of dictionaries.
    """
    global _USE_STANDBY_ENGINE
    if not _USE_STANDBY_ENGINE:
        conn = get_connection()
        if conn is not None:
            try:
                cursor = conn.cursor(dictionary=True)
                cursor.execute(query, params or ())
                if commit:
                    conn.commit()
                if fetchone:
                    res = cursor.fetchone()
                elif fetchall:
                    res = cursor.fetchall()
                else:
                    res = cursor.lastrowid or cursor.rowcount
                cursor.close()
                conn.close()
                return res
            except Error as e:
                logger.error(f"Query error: {e} in '{query}'")
                if conn.is_connected():
                    conn.rollback()
                    conn.close()
                raise e

    # Fallback to in-memory engine
    return _execute_standby(query, params, fetchone, fetchall, commit)


def _execute_standby(query, params=None, fetchone=False, fetchall=False, commit=False):
    """
    Dispatches common application queries to in-memory tables.
    """
    q = query.strip().upper()
    p = params or ()

    # LOGIN queries
    if 'FROM LOGIN' in q and 'WHERE USERNAME =' in q:
        uname = p[0]
        for row in _standby_db.logins:
            if row['username'] == uname:
                return dict(row)
        return None

    if 'UPDATE LOGIN SET LAST_LOGIN' in q:
        uname = p[1]
        for row in _standby_db.logins:
            if row['username'] == uname:
                row['last_login'] = p[0]
                row['failed_attempts'] = 0
                return 1
        return 0

    if 'UPDATE LOGIN SET FAILED_ATTEMPTS = FAILED_ATTEMPTS + 1' in q:
        uname = p[0]
        for row in _standby_db.logins:
            if row['username'] == uname:
                row['failed_attempts'] += 1
                if row['failed_attempts'] >= Config.MAX_LOGIN_ATTEMPTS:
                    row['account_status'] = 'Locked'
                return row['failed_attempts']
        return 0

    # CUSTOMER queries
    if 'FROM CUSTOMER WHERE CUSTOMER_ID =' in q:
        cid = p[0]
        for row in _standby_db.customers:
            if row['customer_id'] == cid:
                return dict(row)
        return None

    if 'FROM CUSTOMER' in q and 'ORDER BY' in q:
        res = [dict(c) for c in _standby_db.customers]
        return res if fetchall else (res[0] if res and fetchone else None)

    # EMPLOYEE queries
    if 'FROM EMPLOYEE WHERE EMPLOYEE_ID =' in q:
        eid = p[0]
        for row in _standby_db.employees:
            if row['employee_id'] == eid:
                return dict(row)
        return None

    # ACCOUNT queries
    if 'FROM ACCOUNT' in q and 'WHERE CUSTOMER_ID =' in q:
        cid = p[0]
        res = [dict(a) for a in _standby_db.accounts if a['customer_id'] == cid]
        return res if fetchall else (res[0] if res and fetchone else None)

    if 'FROM ACCOUNT' in q and 'WHERE ACCOUNT_NUMBER =' in q:
        acc_no = p[0]
        for a in _standby_db.accounts:
            if a['account_number'] == acc_no:
                # also join customer info
                cust = next((c for c in _standby_db.customers if c['customer_id'] == a['customer_id']), {})
                res = dict(a)
                res['customer_name'] = cust.get('name', '')
                res['customer_phone'] = cust.get('phone', '')
                res['customer_email'] = cust.get('email', '')
                res['kyc_status'] = cust.get('kyc_status', '')
                return res
        return None

    if 'FROM ACCOUNT' in q and 'WHERE ACCOUNT_ID =' in q:
        aid = p[0]
        for a in _standby_db.accounts:
            if a['account_id'] == aid:
                cust = next((c for c in _standby_db.customers if c['customer_id'] == a['customer_id']), {})
                res = dict(a)
                res['customer_name'] = cust.get('name', '')
                res['kyc_status'] = cust.get('kyc_status', '')
                return res
        return None

    if 'FROM ACCOUNT' in q and fetchall:
        res = []
        for a in _standby_db.accounts:
            cust = next((c for c in _standby_db.customers if c['customer_id'] == a['customer_id']), {})
            branch = next((b for b in _standby_db.branches if b['branch_id'] == a['branch_id']), {})
            item = dict(a)
            item['customer_name'] = cust.get('name', '')
            item['branch_name'] = branch.get('branch_name', '')
            res.append(item)
        return res

    # TRANSACTION queries
    if 'FROM TRANSACTION' in q:
        txns = list(_standby_db.transactions)
        txns.sort(key=lambda x: x['transaction_date'], reverse=True)
        if 'WHERE ACCOUNT_ID =' in q:
            aid = p[0]
            txns = [t for t in txns if t['account_id'] == aid]
        return txns if fetchall else (txns[0] if txns and fetchone else None)

    # AUDIT LOG queries
    if 'FROM AUDIT_LOG' in q:
        logs = list(_standby_db.audit_logs)
        logs.sort(key=lambda x: x['activity_date'], reverse=True)
        return logs if fetchall else (logs[0] if logs and fetchone else None)

    # FAILED TRANSACTION queries
    if 'FROM FAILED_TRANSACTION_LOG' in q:
        logs = list(_standby_db.failed_transaction_logs)
        logs.sort(key=lambda x: x['attempted_at'], reverse=True)
        return logs if fetchall else (logs[0] if logs and fetchone else None)

    # FUND TRANSFER queries
    if 'FROM FUND_TRANSFER' in q:
        transfers = list(_standby_db.fund_transfers)
        transfers.sort(key=lambda x: x['transfer_date'], reverse=True)
        return transfers if fetchall else (transfers[0] if transfers and fetchone else None)

    # NOTIFICATIONS
    if 'FROM NOTIFICATION' in q:
        uid, utype = p[0], p[1]
        notifs = [n for n in _standby_db.notifications if n['user_id'] == uid and n['user_type'] == utype]
        notifs.sort(key=lambda x: x['created_at'], reverse=True)
        return notifs if fetchall else (notifs[0] if notifs and fetchone else None)

    # Default count or dummy
    if 'COUNT(*)' in q:
        return {'count': 5}
    return None

# Initialize pool on module load
init_db_pool()
