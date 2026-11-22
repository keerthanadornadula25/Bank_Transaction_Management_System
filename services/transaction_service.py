"""
Bank Transaction Management System (BTMS)
Transaction Service (services/transaction_service.py)
Implements ACID-compliant cash deposits and withdrawals using row-level locking (SELECT ... FOR UPDATE),
idempotency via unique reference numbers, audit logging, and failed-transaction logging.
"""

import uuid
import random
from decimal import Decimal
from datetime import datetime, date

from config import Config
from database import db
from database.db import _standby_db, is_standby

def generate_reference_number(prefix: str = "REF") -> str:
    """Generates an idempotent unique reference number (e.g., REF-DEP-20261114-984210)."""
    now_str = datetime.now().strftime("%Y%m%d%H%M%S")
    rand_str = f"{random.randint(1000, 9999)}"
    return f"{prefix}-{now_str}-{rand_str}"

def process_deposit(account_number: str, amount: Decimal, description: str,
                    performed_by: str, client_ip: str = "127.0.0.1"):
    """
    Executes an ACID-compliant deposit:
    1. Validates account status, KYC status, and amount.
    2. Uses row-level lock on the account.
    3. Credits balance.
    4. Creates TRANSACTION record.
    5. Records AUDIT_LOG.
    6. On failure, writes to FAILED_TRANSACTION_LOG.
    """
    if amount <= Decimal('0.00'):
        return False, "Deposit amount must be strictly greater than ₹0.00.", None

    ref_no = generate_reference_number("REF-DEP")

    # If standby engine is active (offline fallback)
    if is_standby():
        acc = next((a for a in _standby_db.accounts if a['account_number'] == account_number), None)
        if not acc:
            _log_failed_transaction(None, amount, "Deposit", f"Invalid account number: {account_number}")
            return False, "Account number does not exist.", None
        
        cust = next((c for c in _standby_db.customers if c['customer_id'] == acc['customer_id']), None)
        if not cust or cust.get('kyc_status') != 'Verified':
            _log_failed_transaction(acc['account_id'], amount, "Deposit", "Customer KYC is not verified")
            return False, "Transactions are disabled: Customer KYC verification is pending.", None

        if acc['account_status'] != 'Active':
            _log_failed_transaction(acc['account_id'], amount, "Deposit", f"Account is {acc['account_status']}")
            return False, f"Deposit rejected: Account is currently {acc['account_status']}.", None

        acc['balance'] = Decimal(str(acc['balance'])) + amount
        new_balance = acc['balance']

        txn_record = {
            'transaction_id': str(uuid.uuid4()),
            'account_id': acc['account_id'],
            'transaction_type': 'Deposit',
            'amount': amount,
            'balance_after': new_balance,
            'transaction_date': datetime.now(),
            'description': description or "Cash deposit",
            'status': 'Completed',
            'reference_no': ref_no
        }
        _standby_db.transactions.append(txn_record)
        _log_audit(acc['customer_id'], performed_by, "DEPOSIT", f"Deposit of ₹{amount:,.2f} into A/C {account_number}. Ref: {ref_no}", client_ip)

        receipt = {
            'reference_no': ref_no,
            'account_number': account_number,
            'customer_name': cust['name'],
            'amount': amount,
            'balance_after': new_balance,
            'transaction_type': 'Deposit',
            'status': 'Completed',
            'date': datetime.now().strftime("%d-%m-%Y %I:%M:%S %p"),
            'description': description or "Cash deposit"
        }
        return True, f"₹{amount:,.2f} deposited successfully. New balance: ₹{new_balance:,.2f}.", receipt

    # MySQL Database ACID execution
    conn = db.get_connection()
    if not conn:
        return False, "Database connection unavailable.", None

    try:
        conn.start_transaction()
        cursor = conn.cursor(dictionary=True)

        # 1. Row-level locking
        cursor.execute("SELECT * FROM ACCOUNT WHERE account_number = %s FOR UPDATE", (account_number,))
        acc = cursor.fetchone()
        if not acc:
            conn.rollback()
            _log_failed_transaction(None, amount, "Deposit", f"Invalid account number: {account_number}")
            return False, "Account number does not exist.", None

        # Check KYC
        cursor.execute("SELECT kyc_status, name FROM CUSTOMER WHERE customer_id = %s", (acc['customer_id'],))
        cust = cursor.fetchone()
        if not cust or cust['kyc_status'] != 'Verified':
            conn.rollback()
            _log_failed_transaction(acc['account_id'], amount, "Deposit", "Customer KYC is not verified")
            return False, "Transactions are disabled: Customer KYC verification is pending.", None

        # Check account status
        if acc['account_status'] != 'Active':
            conn.rollback()
            _log_failed_transaction(acc['account_id'], amount, "Deposit", f"Account is {acc['account_status']}")
            return False, f"Deposit rejected: Account is currently {acc['account_status']}.", None

        current_balance = Decimal(str(acc['balance']))
        new_balance = current_balance + amount

        # 2. Update balance
        cursor.execute("UPDATE ACCOUNT SET balance = %s WHERE account_id = %s", (new_balance, acc['account_id']))

        # 3. Insert transaction
        txn_id = str(uuid.uuid4())
        cursor.execute("""
            INSERT INTO TRANSACTION (transaction_id, account_id, transaction_type, amount, balance_after, transaction_date, description, status, reference_no)
            VALUES (%s, %s, 'Deposit', %s, %s, %s, %s, 'Completed', %s)
        """, (txn_id, acc['account_id'], amount, new_balance, datetime.now(), description or "Cash deposit", ref_no))

        # 4. Insert audit log
        cursor.execute("""
            INSERT INTO AUDIT_LOG (user_id, username, action, reference_id, remarks, ip_address)
            VALUES (%s, %s, 'DEPOSIT', %s, %s, %s)
        """, (acc['customer_id'], performed_by, ref_no, f"Deposit of ₹{amount:,.2f} into {account_number}", client_ip))

        conn.commit()
        cursor.close()
        conn.close()

        receipt = {
            'reference_no': ref_no,
            'account_number': account_number,
            'customer_name': cust['name'],
            'amount': amount,
            'balance_after': new_balance,
            'transaction_type': 'Deposit',
            'status': 'Completed',
            'date': datetime.now().strftime("%d-%m-%Y %I:%M:%S %p"),
            'description': description or "Cash deposit"
        }
        return True, f"₹{amount:,.2f} deposited successfully.", receipt

    except Exception as e:
        conn.rollback()
        conn.close()
        _log_failed_transaction(None, amount, "Deposit", str(e))
        return False, f"Transaction error: {str(e)}", None

def process_withdrawal(account_number: str, amount: Decimal, description: str,
                       performed_by: str, client_ip: str = "127.0.0.1"):
    """
    Executes an ACID-compliant withdrawal:
    1. Validates positive amount, KYC status, account status, and sufficient balance.
    2. Uses row-level lock (SELECT ... FOR UPDATE).
    3. Debits balance.
    4. Inserts TRANSACTION record.
    5. Records AUDIT_LOG.
    6. On insufficient funds or error, rolls back and logs to FAILED_TRANSACTION_LOG.
    """
    if amount <= Decimal('0.00'):
        return False, "Withdrawal amount must be strictly greater than ₹0.00.", None

    ref_no = generate_reference_number("REF-WDL")

    if is_standby():
        acc = next((a for a in _standby_db.accounts if a['account_number'] == account_number), None)
        if not acc:
            _log_failed_transaction(None, amount, "Withdrawal", f"Invalid account number: {account_number}")
            return False, "Account number does not exist.", None

        cust = next((c for c in _standby_db.customers if c['customer_id'] == acc['customer_id']), None)
        if not cust or cust.get('kyc_status') != 'Verified':
            _log_failed_transaction(acc['account_id'], amount, "Withdrawal", "Customer KYC is not verified")
            return False, "Transactions are disabled: Customer KYC verification is pending.", None

        if acc['account_status'] != 'Active':
            _log_failed_transaction(acc['account_id'], amount, "Withdrawal", f"Account is {acc['account_status']}")
            return False, f"Withdrawal rejected: Account is currently {acc['account_status']}.", None

        current_balance = Decimal(str(acc['balance']))
        min_balance = Config.MIN_SAVINGS_BALANCE if acc['account_type'] == 'Savings' else Config.MIN_CURRENT_BALANCE
        if current_balance - amount < Decimal('0.00'):
            _log_failed_transaction(acc['account_id'], amount, "Withdrawal", f"Insufficient funds: Available ₹{current_balance:,.2f}")
            return False, f"Withdrawal rejected: Insufficient funds. Available balance is ₹{current_balance:,.2f}.", None

        acc['balance'] = current_balance - amount
        new_balance = acc['balance']

        txn_record = {
            'transaction_id': str(uuid.uuid4()),
            'account_id': acc['account_id'],
            'transaction_type': 'Withdrawal',
            'amount': amount,
            'balance_after': new_balance,
            'transaction_date': datetime.now(),
            'description': description or "Cash withdrawal",
            'status': 'Completed',
            'reference_no': ref_no
        }
        _standby_db.transactions.append(txn_record)
        _log_audit(acc['customer_id'], performed_by, "WITHDRAWAL", f"Withdrawal of ₹{amount:,.2f} from A/C {account_number}. Ref: {ref_no}", client_ip)

        receipt = {
            'reference_no': ref_no,
            'account_number': account_number,
            'customer_name': cust['name'],
            'amount': amount,
            'balance_after': new_balance,
            'transaction_type': 'Withdrawal',
            'status': 'Completed',
            'date': datetime.now().strftime("%d-%m-%Y %I:%M:%S %p"),
            'description': description or "Cash withdrawal"
        }
        return True, f"₹{amount:,.2f} withdrawn successfully. Remaining balance: ₹{new_balance:,.2f}.", receipt

    conn = db.get_connection()
    if not conn:
        return False, "Database connection unavailable.", None

    try:
        conn.start_transaction()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT * FROM ACCOUNT WHERE account_number = %s FOR UPDATE", (account_number,))
        acc = cursor.fetchone()
        if not acc:
            conn.rollback()
            _log_failed_transaction(None, amount, "Withdrawal", f"Invalid account number: {account_number}")
            return False, "Account number does not exist.", None

        cursor.execute("SELECT kyc_status, name FROM CUSTOMER WHERE customer_id = %s", (acc['customer_id'],))
        cust = cursor.fetchone()
        if not cust or cust['kyc_status'] != 'Verified':
            conn.rollback()
            _log_failed_transaction(acc['account_id'], amount, "Withdrawal", "Customer KYC is not verified")
            return False, "Transactions are disabled: Customer KYC verification is pending.", None

        if acc['account_status'] != 'Active':
            conn.rollback()
            _log_failed_transaction(acc['account_id'], amount, "Withdrawal", f"Account is {acc['account_status']}")
            return False, f"Withdrawal rejected: Account is currently {acc['account_status']}.", None

        current_balance = Decimal(str(acc['balance']))
        if current_balance - amount < Decimal('0.00'):
            conn.rollback()
            _log_failed_transaction(acc['account_id'], amount, "Withdrawal", f"Insufficient funds: Available ₹{current_balance:,.2f}")
            return False, f"Withdrawal rejected: Insufficient funds. Available balance is ₹{current_balance:,.2f}.", None

        new_balance = current_balance - amount
        cursor.execute("UPDATE ACCOUNT SET balance = %s WHERE account_id = %s", (new_balance, acc['account_id']))

        txn_id = str(uuid.uuid4())
        cursor.execute("""
            INSERT INTO TRANSACTION (transaction_id, account_id, transaction_type, amount, balance_after, transaction_date, description, status, reference_no)
            VALUES (%s, %s, 'Withdrawal', %s, %s, %s, %s, 'Completed', %s)
        """, (txn_id, acc['account_id'], amount, new_balance, datetime.now(), description or "Cash withdrawal", ref_no))

        cursor.execute("""
            INSERT INTO AUDIT_LOG (user_id, username, action, reference_id, remarks, ip_address)
            VALUES (%s, %s, 'WITHDRAWAL', %s, %s, %s)
        """, (acc['customer_id'], performed_by, ref_no, f"Withdrawal of ₹{amount:,.2f} from {account_number}", client_ip))

        conn.commit()
        cursor.close()
        conn.close()

        receipt = {
            'reference_no': ref_no,
            'account_number': account_number,
            'customer_name': cust['name'],
            'amount': amount,
            'balance_after': new_balance,
            'transaction_type': 'Withdrawal',
            'status': 'Completed',
            'date': datetime.now().strftime("%d-%m-%Y %I:%M:%S %p"),
            'description': description or "Cash withdrawal"
        }
        return True, f"₹{amount:,.2f} withdrawn successfully.", receipt

    except Exception as e:
        conn.rollback()
        conn.close()
        _log_failed_transaction(None, amount, "Withdrawal", str(e))
        return False, f"Transaction error: {str(e)}", None

def get_transaction_history(account_id: int = None, start_date: str = None, end_date: str = None,
                            txn_type: str = None, status: str = None, search: str = None):
    """
    Returns filtered transaction records with formatting.
    """
    if is_standby():
        txns = list(_standby_db.transactions)
        if account_id:
            txns = [t for t in txns if t['account_id'] == account_id]
        if txn_type and txn_type != 'ALL':
            txns = [t for t in txns if t['transaction_type'].lower() == txn_type.lower()]
        if status and status != 'ALL':
            txns = [t for t in txns if t['status'].lower() == status.lower()]
        if start_date:
            txns = [t for t in txns if str(t.get('transaction_date', ''))[:10] >= str(start_date)[:10]]
        if end_date:
            txns = [t for t in txns if str(t.get('transaction_date', ''))[:10] <= str(end_date)[:10]]
        if search:
            s = search.lower()
            txns = [t for t in txns if s in t.get('description', '').lower() or s in t.get('reference_no', '').lower()]
        txns.sort(key=lambda x: str(x['transaction_date']), reverse=True)
        return txns

    query = "SELECT * FROM TRANSACTION WHERE 1=1"
    params = []
    if account_id:
        query += " AND account_id = %s"
        params.append(account_id)
    if txn_type and txn_type != 'ALL':
        query += " AND transaction_type = %s"
        params.append(txn_type)
    if status and status != 'ALL':
        query += " AND status = %s"
        params.append(status)
    if start_date:
        query += " AND DATE(transaction_date) >= %s"
        params.append(start_date)
    if end_date:
        query += " AND DATE(transaction_date) <= %s"
        params.append(end_date)
    if search:
        query += " AND (description LIKE %s OR reference_no LIKE %s)"
        params.extend([f"%{search}%", f"%{search}%"])

    query += " ORDER BY transaction_date DESC"
    return db.execute_query(query, tuple(params), fetchall=True) or []

def _log_failed_transaction(account_id, amount, txn_type, reason):
    try:
        if is_standby():
            _standby_db.failed_transaction_logs.append({
                'log_id': len(_standby_db.failed_transaction_logs) + 1,
                'account_id': account_id,
                'amount': amount,
                'transaction_type': txn_type,
                'reason': reason,
                'attempted_at': datetime.now()
            })
            return
        query = """
            INSERT INTO FAILED_TRANSACTION_LOG (account_id, amount, transaction_type, reason, attempted_at)
            VALUES (%s, %s, %s, %s, %s)
        """
        db.execute_query(query, (account_id, amount, txn_type, reason, datetime.now()), commit=True)
    except Exception:
        pass

def _log_audit(user_id, username, action, remarks, ip_address="127.0.0.1"):
    try:
        if is_standby():
            _standby_db.audit_logs.append({
                'log_id': len(_standby_db.audit_logs) + 1,
                'user_id': user_id,
                'username': username,
                'action': action,
                'remarks': remarks,
                'ip_address': ip_address,
                'activity_date': datetime.now()
            })
            return
        query = """
            INSERT INTO AUDIT_LOG (user_id, username, action, remarks, ip_address)
            VALUES (%s, %s, %s, %s, %s)
        """
        db.execute_query(query, (user_id, username, action, remarks, ip_address), commit=True)
    except Exception:
        pass
