"""
Bank Transaction Management System (BTMS)
Fund Transfer Service (services/transfer_service.py)
Implements ACID-compliant atomic transfers between accounts, row-level locking in consistent order,
high-value transfer manager approval workflow, and simulated OTP verification.
"""

import uuid
import random
from decimal import Decimal
from datetime import datetime, date

from config import Config
from database import db
from database.db import _standby_db, is_standby

def generate_otp() -> str:
    """Generates a 6-digit simulated OTP for transfer authorization."""
    return f"{random.randint(100000, 999999)}"

def validate_transfer_eligibility(sender_acc_number: str, receiver_acc_number: str, amount: Decimal):
    """
    Pre-validates accounts, KYC, balances and limits before initiating transfer or requesting OTP.
    """
    if sender_acc_number == receiver_acc_number:
        return False, "Sender and receiver accounts cannot be the same.", None, None

    if amount <= Decimal('0.00'):
        return False, "Transfer amount must be greater than ₹0.00.", None, None

    if is_standby():
        s_acc = next((a for a in _standby_db.accounts if a['account_number'] == sender_acc_number), None)
        r_acc = next((a for a in _standby_db.accounts if a['account_number'] == receiver_acc_number), None)
        if not s_acc:
            return False, "Sender account not found.", None, None
        if not r_acc:
            return False, "Receiver account not found.", None, None

        s_cust = next((c for c in _standby_db.customers if c['customer_id'] == s_acc['customer_id']), None)
        r_cust = next((c for c in _standby_db.customers if c['customer_id'] == r_acc['customer_id']), None)

        if not s_cust or s_cust.get('kyc_status') != 'Verified':
            return False, "Transfer blocked: Sender KYC is Pending verification.", None, None

        if s_acc['account_status'] != 'Active':
            return False, f"Sender account is {s_acc['account_status']}.", None, None
        if r_acc['account_status'] != 'Active':
            return False, f"Receiver account is {r_acc['account_status']}.", None, None

        # Check daily limit first
        daily_limit = Config.SAVINGS_DAILY_TRANSFER_LIMIT if s_acc['account_type'] == 'Savings' else Config.CURRENT_DAILY_TRANSFER_LIMIT
        if amount > daily_limit:
            return False, f"Amount exceeds daily transfer limit of ₹{daily_limit:,.2f}.", None, None

        s_bal = Decimal(str(s_acc['balance']))
        if s_bal < amount:
            return False, f"Insufficient funds. Available: ₹{s_bal:,.2f}", None, None

        return True, "Validation successful.", {
            'sender_account': s_acc,
            'receiver_account': r_acc,
            'receiver_name': r_cust['name'] if r_cust else 'Unknown'
        }, amount > Config.HIGH_VALUE_THRESHOLD

    # Live MySQL validation
    s_acc = db.execute_query("""
        SELECT a.*, c.name as customer_name, c.kyc_status
        FROM ACCOUNT a
        JOIN CUSTOMER c ON a.customer_id = c.customer_id
        WHERE a.account_number = %s
    """, (sender_acc_number,), fetchone=True)

    r_acc = db.execute_query("""
        SELECT a.*, c.name as customer_name, c.kyc_status
        FROM ACCOUNT a
        JOIN CUSTOMER c ON a.customer_id = c.customer_id
        WHERE a.account_number = %s
    """, (receiver_acc_number,), fetchone=True)

    if not s_acc:
        return False, "Sender account does not exist.", None, None
    if not r_acc:
        return False, "Receiver account does not exist.", None, None

    if s_acc['kyc_status'] != 'Verified':
        return False, "Transfer blocked: Sender KYC is Pending verification.", None, None

    if s_acc['account_status'] != 'Active':
        return False, f"Sender account is {s_acc['account_status']}.", None, None
    if r_acc['account_status'] != 'Active':
        return False, f"Receiver account is {r_acc['account_status']}.", None, None

    daily_limit = Config.SAVINGS_DAILY_TRANSFER_LIMIT if s_acc['account_type'] == 'Savings' else Config.CURRENT_DAILY_TRANSFER_LIMIT
    if amount > daily_limit:
        return False, f"Amount exceeds daily transfer limit of ₹{daily_limit:,.2f}.", None, None

    s_bal = Decimal(str(s_acc['balance']))
    if s_bal < amount:
        return False, f"Insufficient funds. Available: ₹{s_bal:,.2f}", None, None

    is_high_value = (amount > Config.HIGH_VALUE_THRESHOLD)

    return True, "Eligible for transfer.", {
        'sender_account': s_acc,
        'receiver_account': r_acc,
        'receiver_name': r_acc['customer_name']
    }, is_high_value

def execute_fund_transfer(sender_acc_number: str, receiver_acc_number: str,
                          amount: Decimal, description: str, initiated_by: str,
                          client_ip: str = "127.0.0.1"):
    """
    Executes fund transfer:
    - If amount > HIGH_VALUE_THRESHOLD: logs Pending request for Manager approval (balances untouched).
    - If standard transfer: executes atomic debit and credit with ordered row locking.
    """
    valid, msg, details, is_high_val = validate_transfer_eligibility(sender_acc_number, receiver_acc_number, amount)
    if not valid:
        return False, msg, None, False

    ref_no = f"REF-TRF-{datetime.now().strftime('%Y%m%d%H%M%S')}-{random.randint(1000, 9999)}"

    # If high value, hold for manager approval
    if is_high_val:
        return _hold_high_value_transfer(details['sender_account'], details['receiver_account'],
                                         amount, description, initiated_by, ref_no, client_ip)

    # Otherwise execute atomic transfer immediately
    if is_standby():
        s_acc = next(a for a in _standby_db.accounts if a['account_number'] == sender_acc_number)
        r_acc = next(a for a in _standby_db.accounts if a['account_number'] == receiver_acc_number)

        s_acc['balance'] = Decimal(str(s_acc['balance'])) - amount
        r_acc['balance'] = Decimal(str(r_acc['balance'])) + amount

        # Insert transactions
        _standby_db.transactions.append({
            'transaction_id': str(uuid.uuid4()),
            'account_id': s_acc['account_id'],
            'transaction_type': 'Transfer',
            'amount': amount,
            'balance_after': s_acc['balance'],
            'transaction_date': datetime.now(),
            'description': f"Transfer to {details['receiver_name']} (A/C ...{receiver_acc_number[-4:]}): {description}",
            'status': 'Completed',
            'reference_no': ref_no
        })
        _standby_db.transactions.append({
            'transaction_id': str(uuid.uuid4()),
            'account_id': r_acc['account_id'],
            'transaction_type': 'Transfer',
            'amount': amount,
            'balance_after': r_acc['balance'],
            'transaction_date': datetime.now(),
            'description': f"Transfer received from A/C ...{sender_acc_number[-4:]}: {description}",
            'status': 'Completed',
            'reference_no': f"{ref_no}-CR"
        })
        _standby_db.fund_transfers.append({
            'transfer_id': len(_standby_db.fund_transfers) + 1,
            'sender_account_id': s_acc['account_id'],
            'receiver_account_id': r_acc['account_id'],
            'amount': amount,
            'transfer_date': datetime.now(),
            'status': 'Completed',
            'requires_approval': False,
            'approved_by': None,
            'approval_remarks': 'Automated instant transfer',
            'reference_no': ref_no
        })
        _log_audit(s_acc['customer_id'], initiated_by, "FUND_TRANSFER", f"Transferred ₹{amount:,.2f} to {receiver_acc_number}. Ref: {ref_no}", client_ip)

        receipt = {
            'reference_no': ref_no,
            'sender_account': sender_acc_number,
            'receiver_account': receiver_acc_number,
            'receiver_name': details['receiver_name'],
            'amount': amount,
            'sender_balance_after': s_acc['balance'],
            'status': 'Completed',
            'date': datetime.now().strftime("%d-%m-%Y %I:%M:%S %p"),
            'description': description
        }
        return True, f"₹{amount:,.2f} successfully transferred to {details['receiver_name']}.", receipt, False

    # LIVE MYSQL TRANSACTION WITH STRICT ROW-LEVEL LOCKING ORDER
    conn = db.get_connection()
    if not conn:
        return False, "Database connection unavailable.", None, False

    try:
        conn.start_transaction()
        cursor = conn.cursor(dictionary=True)

        s_id = details['sender_account']['account_id']
        r_id = details['receiver_account']['account_id']

        # Deadlock prevention: lock rows ordered by account_id
        first_id, second_id = (s_id, r_id) if s_id < r_id else (r_id, s_id)
        cursor.execute("SELECT * FROM ACCOUNT WHERE account_id IN (%s, %s) ORDER BY account_id FOR UPDATE", (first_id, second_id))
        locked_accounts = {row['account_id']: row for row in cursor.fetchall()}

        s_curr = locked_accounts[s_id]
        r_curr = locked_accounts[r_id]

        s_bal = Decimal(str(s_curr['balance']))
        if s_bal < amount:
            conn.rollback()
            conn.close()
            return False, "Insufficient balance at execution time.", None, False

        new_s_bal = s_bal - amount
        new_r_bal = Decimal(str(r_curr['balance'])) + amount

        cursor.execute("UPDATE ACCOUNT SET balance = %s WHERE account_id = %s", (new_s_bal, s_id))
        cursor.execute("UPDATE ACCOUNT SET balance = %s WHERE account_id = %s", (new_r_bal, r_id))

        # Insert sender debit
        cursor.execute("""
            INSERT INTO TRANSACTION (transaction_id, account_id, transaction_type, amount, balance_after, transaction_date, description, status, reference_no)
            VALUES (%s, %s, 'Transfer', %s, %s, %s, %s, 'Completed', %s)
        """, (str(uuid.uuid4()), s_id, amount, new_s_bal, datetime.now(), f"Transfer to {details['receiver_name']}: {description}", ref_no))

        # Insert receiver credit
        cursor.execute("""
            INSERT INTO TRANSACTION (transaction_id, account_id, transaction_type, amount, balance_after, transaction_date, description, status, reference_no)
            VALUES (%s, %s, 'Transfer', %s, %s, %s, %s, 'Completed', %s)
        """, (str(uuid.uuid4()), r_id, amount, new_r_bal, datetime.now(), f"Transfer received from A/C ...{sender_acc_number[-4:]}: {description}", f"{ref_no}-CR"))

        # Insert transfer record
        cursor.execute("""
            INSERT INTO FUND_TRANSFER (sender_account_id, receiver_account_id, amount, transfer_date, status, requires_approval, reference_no)
            VALUES (%s, %s, %s, %s, 'Completed', FALSE, %s)
        """, (s_id, r_id, amount, datetime.now(), ref_no))

        # Insert audit log
        cursor.execute("""
            INSERT INTO AUDIT_LOG (user_id, username, action, reference_id, remarks, ip_address)
            VALUES (%s, %s, 'FUND_TRANSFER', %s, %s, %s)
        """, (details['sender_account']['customer_id'], initiated_by, ref_no, f"Transferred ₹{amount:,.2f} to {receiver_acc_number}", client_ip))

        conn.commit()
        cursor.close()
        conn.close()

        receipt = {
            'reference_no': ref_no,
            'sender_account': sender_acc_number,
            'receiver_account': receiver_acc_number,
            'receiver_name': details['receiver_name'],
            'amount': amount,
            'sender_balance_after': new_s_bal,
            'status': 'Completed',
            'date': datetime.now().strftime("%d-%m-%Y %I:%M:%S %p"),
            'description': description
        }
        return True, f"₹{amount:,.2f} transferred successfully to {details['receiver_name']}.", receipt, False

    except Exception as e:
        conn.rollback()
        conn.close()
        return False, f"Transfer processing failed: {str(e)}", None, False

def _hold_high_value_transfer(s_acc, r_acc, amount, description, initiated_by, ref_no, client_ip):
    """Holds a high-value transfer in 'Pending' status awaiting Branch Manager approval."""
    if is_standby():
        _standby_db.fund_transfers.append({
            'transfer_id': len(_standby_db.fund_transfers) + 1,
            'sender_account_id': s_acc['account_id'],
            'receiver_account_id': r_acc['account_id'],
            'amount': amount,
            'transfer_date': datetime.now(),
            'status': 'Pending',
            'requires_approval': True,
            'approved_by': None,
            'approval_remarks': f"High-value transfer (> ₹{Config.HIGH_VALUE_THRESHOLD:,.2f}) pending Branch Manager approval.",
            'reference_no': ref_no
        })
        _log_audit(s_acc['customer_id'], initiated_by, "HIGH_VALUE_TRANSFER_REQUEST", f"Transfer of ₹{amount:,.2f} submitted for manager review. Ref: {ref_no}", client_ip)
    else:
        db.execute_query("""
            INSERT INTO FUND_TRANSFER (sender_account_id, receiver_account_id, amount, transfer_date, status, requires_approval, reference_no, approval_remarks)
            VALUES (%s, %s, %s, %s, 'Pending', TRUE, %s, %s)
        """, (s_acc['account_id'], r_acc['account_id'], amount, datetime.now(), ref_no, f"High-value transfer (> ₹{Config.HIGH_VALUE_THRESHOLD:,.2f}) pending Branch Manager approval."), commit=True)
        _log_audit(s_acc['customer_id'], initiated_by, "HIGH_VALUE_TRANSFER_REQUEST", f"Transfer of ₹{amount:,.2f} submitted for manager review. Ref: {ref_no}", client_ip)

    receipt = {
        'reference_no': ref_no,
        'sender_account': s_acc['account_number'],
        'receiver_account': r_acc['account_number'],
        'receiver_name': r_acc.get('customer_name', 'Customer'),
        'amount': amount,
        'status': 'Pending Manager Approval',
        'date': datetime.now().strftime("%d-%m-%Y %I:%M:%S %p"),
        'description': description
    }
    msg = f"High-value transfer of ₹{amount:,.2f} recorded! It is currently Pending approval by the Branch Manager."
    return True, msg, receipt, True

def review_high_value_transfer(transfer_id: int, decision: str, manager_id: int, manager_username: str, remarks: str, client_ip: str = "127.0.0.1"):
    """
    Branch Manager approves or rejects a pending high-value transfer.
    If approved: executes atomic debit and credit.
    If rejected: leaves balances untouched and records rejection reason.
    """
    if decision not in ('APPROVE', 'REJECT'):
        return False, "Invalid review decision."

    if is_standby():
        t = next((tr for tr in _standby_db.fund_transfers if tr['transfer_id'] == transfer_id), None)
        if not t or t['status'] != 'Pending':
            return False, "Pending transfer request not found."

        s_acc = next(a for a in _standby_db.accounts if a['account_id'] == t['sender_account_id'])
        r_acc = next(a for a in _standby_db.accounts if a['account_id'] == t['receiver_account_id'])
        amt = t['amount']

        if decision == 'APPROVE':
            if s_acc['balance'] < amt:
                return False, "Approval failed: Sender has insufficient balance now."
            s_acc['balance'] -= amt
            r_acc['balance'] += amt
            t['status'] = 'Completed'
            t['approved_by'] = manager_id
            t['approval_remarks'] = remarks or "Approved by Branch Manager"

            _standby_db.transactions.append({
                'transaction_id': str(uuid.uuid4()),
                'account_id': s_acc['account_id'],
                'transaction_type': 'Transfer',
                'amount': amt,
                'balance_after': s_acc['balance'],
                'transaction_date': datetime.now(),
                'description': f"Approved high-value transfer to A/C ...{r_acc['account_number'][-4:]}",
                'status': 'Completed',
                'reference_no': t['reference_no']
            })
            _standby_db.transactions.append({
                'transaction_id': str(uuid.uuid4()),
                'account_id': r_acc['account_id'],
                'transaction_type': 'Transfer',
                'amount': amt,
                'balance_after': r_acc['balance'],
                'transaction_date': datetime.now(),
                'description': f"Approved high-value transfer received from A/C ...{s_acc['account_number'][-4:]}",
                'status': 'Completed',
                'reference_no': f"{t['reference_no']}-CR"
            })
            _log_audit(manager_id, manager_username, "MANAGER_APPROVE_TRANSFER", f"Approved transfer ID {transfer_id} (₹{amt:,.2f}). Remarks: {remarks}", client_ip)
            return True, f"Transfer #{transfer_id} approved and executed successfully."
        else:
            t['status'] = 'Rejected'
            t['approved_by'] = manager_id
            t['approval_remarks'] = remarks or "Rejected by Branch Manager"
            _log_audit(manager_id, manager_username, "MANAGER_REJECT_TRANSFER", f"Rejected transfer ID {transfer_id} (₹{amt:,.2f}). Remarks: {remarks}", client_ip)
            return True, f"Transfer #{transfer_id} was rejected. Balances remained untouched."

    # Live MySQL Manager Review
    t = db.execute_query("SELECT * FROM FUND_TRANSFER WHERE transfer_id = %s AND status = 'Pending'", (transfer_id,), fetchone=True)
    if not t:
        return False, "Pending transfer request not found."

    if decision == 'REJECT':
        db.execute_query("""
            UPDATE FUND_TRANSFER
            SET status = 'Rejected', approved_by = %s, approval_remarks = %s
            WHERE transfer_id = %s
        """, (manager_id, remarks or "Rejected by Branch Manager", transfer_id), commit=True)
        _log_audit(manager_id, manager_username, "MANAGER_REJECT_TRANSFER", f"Rejected transfer ID {transfer_id}. Remarks: {remarks}", client_ip)
        return True, f"Transfer #{transfer_id} rejected. Balances remain unchanged."

    # Execute Approval Atomically
    conn = db.get_connection()
    if not conn:
        return False, "Database connection error."

    try:
        conn.start_transaction()
        cursor = conn.cursor(dictionary=True)

        s_id = t['sender_account_id']
        r_id = t['receiver_account_id']
        amt = Decimal(str(t['amount']))

        first_id, second_id = (s_id, r_id) if s_id < r_id else (r_id, s_id)
        cursor.execute("SELECT * FROM ACCOUNT WHERE account_id IN (%s, %s) ORDER BY account_id FOR UPDATE", (first_id, second_id))
        locked = {row['account_id']: row for row in cursor.fetchall()}

        s_acc = locked[s_id]
        r_acc = locked[r_id]

        if Decimal(str(s_acc['balance'])) < amt:
            conn.rollback()
            conn.close()
            return False, "Cannot approve: Sender has insufficient balance."

        new_s_bal = Decimal(str(s_acc['balance'])) - amt
        new_r_bal = Decimal(str(r_acc['balance'])) + amt

        cursor.execute("UPDATE ACCOUNT SET balance = %s WHERE account_id = %s", (new_s_bal, s_id))
        cursor.execute("UPDATE ACCOUNT SET balance = %s WHERE account_id = %s", (new_r_bal, r_id))

        cursor.execute("""
            UPDATE FUND_TRANSFER
            SET status = 'Completed', approved_by = %s, approval_remarks = %s
            WHERE transfer_id = %s
        """, (manager_id, remarks or "Approved by Branch Manager", transfer_id))

        cursor.execute("""
            INSERT INTO TRANSACTION (transaction_id, account_id, transaction_type, amount, balance_after, transaction_date, description, status, reference_no)
            VALUES (%s, %s, 'Transfer', %s, %s, %s, %s, 'Completed', %s)
        """, (str(uuid.uuid4()), s_id, amt, new_s_bal, datetime.now(), f"Approved transfer: {t['reference_no']}", t['reference_no']))

        cursor.execute("""
            INSERT INTO TRANSACTION (transaction_id, account_id, transaction_type, amount, balance_after, transaction_date, description, status, reference_no)
            VALUES (%s, %s, 'Transfer', %s, %s, %s, %s, 'Completed', %s)
        """, (str(uuid.uuid4()), r_id, amt, new_r_bal, datetime.now(), f"Approved transfer received: {t['reference_no']}", f"{t['reference_no']}-CR"))

        cursor.execute("""
            INSERT INTO AUDIT_LOG (user_id, username, action, reference_id, remarks, ip_address)
            VALUES (%s, %s, 'MANAGER_APPROVE_TRANSFER', %s, %s, %s)
        """, (manager_id, manager_username, t['reference_no'], f"Approved transfer ID {transfer_id} (₹{amt:,.2f})", client_ip))

        conn.commit()
        cursor.close()
        conn.close()
        return True, f"Transfer #{transfer_id} approved and executed successfully."
    except Exception as e:
        conn.rollback()
        conn.close()
        return False, f"Approval execution failed: {str(e)}"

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
