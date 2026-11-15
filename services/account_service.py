"""
Bank Transaction Management System (BTMS)
Account Service (services/account_service.py)
Handles customer registration, KYC verification, bank account creation (Savings/Current),
balance calculations, status modifications (Active/Frozen/Closed), and formula checks.
"""

import random
from decimal import Decimal
from datetime import datetime, date
from werkzeug.security import generate_password_hash

from config import Config
from database import db

def mask_account_number(acc_num: str) -> str:
    """Masks a 16-digit account number (e.g., '1001000000001042' -> 'XXXX-1042')."""
    if not acc_num:
        return "XXXX-0000"
    s = str(acc_num)
    if len(s) >= 4:
        return f"XXXX-{s[-4:]}"
    return s

def generate_16_digit_account_number(branch_id: int = 1) -> str:
    """Generates a unique 16-digit bank account number starting with branch prefix."""
    prefix = f"100{branch_id:01d}"  # 4 digits, e.g., 1001 or 1002
    random_part = "".join([str(random.randint(0, 9)) for _ in range(12)])
    return f"{prefix}{random_part}"

def register_customer(name: str, dob: str, phone: str, email: str, address: str,
                      username: str, password: str, client_ip: str = "127.0.0.1"):
    """
    Registers a new customer:
    - Inserts record into CUSTOMER with KYC status 'Pending'
    - Inserts login record into LOGIN with hashed password
    - Generates welcome notification
    - Logs audit event
    """
    # Validation checks
    existing_login = db.execute_query("SELECT login_id FROM LOGIN WHERE username = %s", (username,), fetchone=True)
    if existing_login:
        return False, "Username already exists. Please choose a different username."

    existing_cust = db.execute_query("SELECT customer_id FROM CUSTOMER WHERE email = %s OR phone = %s", (email, phone), fetchone=True)
    if existing_cust:
        return False, "A customer with this email or phone number is already registered."

    # Insert customer
    cust_query = """
        INSERT INTO CUSTOMER (name, date_of_birth, phone, email, address, kyc_status)
        VALUES (%s, %s, %s, %s, %s, 'Pending')
    """
    cust_id = db.execute_query(cust_query, (name, dob, phone, email, address), commit=True)
    if not cust_id:
        # In fallback standby mode or auto-id
        cust_id = random.randint(100, 999)

    # Insert login
    pw_hash = generate_password_hash(password)
    login_query = """
        INSERT INTO LOGIN (user_id, user_type, username, password_hash, role, account_status)
        VALUES (%s, 'CUSTOMER', %s, %s, 'CUSTOMER', 'Active')
    """
    db.execute_query(login_query, (cust_id, username, pw_hash), commit=True)

    # Auto-create initial savings account for demo convenience
    acc_number = generate_16_digit_account_number(1)
    acc_query = """
        INSERT INTO ACCOUNT (customer_id, branch_id, account_number, account_type, balance, opening_balance, account_status, date_opened)
        VALUES (%s, 1, %s, 'Savings', 0.00, 0.00, 'Active', %s)
    """
    db.execute_query(acc_query, (cust_id, acc_number, date.today()), commit=True)

    # Create welcome notification
    notif_query = """
        INSERT INTO NOTIFICATION (user_id, user_type, title, message)
        VALUES (%s, 'CUSTOMER', 'Registration Submitted', 'Your account registration was successful. Your KYC is currently Pending verification by bank staff.')
    """
    db.execute_query(notif_query, (cust_id,), commit=True)

    # Audit log
    audit_query = """
        INSERT INTO AUDIT_LOG (user_id, username, action, remarks, ip_address)
        VALUES (%s, %s, 'CUSTOMER_REGISTER', %s, %s)
    """
    db.execute_query(audit_query, (cust_id, username, f"New customer registered: {name} (KYC: Pending)", client_ip), commit=True)

    return True, "Registration successful! Your KYC status is Pending. Bank staff will verify your details soon."

def verify_customer_kyc(customer_id: int, staff_username: str, client_ip: str = "127.0.0.1"):
    """Allows authorized staff (Teller/Manager/Admin) to verify a customer's KYC."""
    cust = db.execute_query("SELECT * FROM CUSTOMER WHERE customer_id = %s", (customer_id,), fetchone=True)
    if not cust:
        return False, "Customer not found."

    update_query = "UPDATE CUSTOMER SET kyc_status = 'Verified' WHERE customer_id = %s"
    db.execute_query(update_query, (customer_id,), commit=True)

    # Audit log
    db.execute_query("""
        INSERT INTO AUDIT_LOG (username, action, remarks, ip_address)
        VALUES (%s, 'KYC_VERIFICATION', %s, %s)
    """, (staff_username, f"KYC verified for customer ID {customer_id} ({cust['name']})", client_ip), commit=True)

    # Notification to customer
    db.execute_query("""
        INSERT INTO NOTIFICATION (user_id, user_type, title, message)
        VALUES (%s, 'CUSTOMER', 'KYC Verified', 'Congratulations! Your KYC documents have been verified by bank staff. You can now perform deposits, withdrawals and fund transfers.')
    """, (customer_id,), commit=True)

    return True, f"KYC for {cust['name']} successfully verified."

def create_bank_account(customer_id: int, branch_id: int, account_type: str,
                        initial_deposit: Decimal, admin_username: str, client_ip: str = "127.0.0.1"):
    """
    Admin creates a new bank account (Savings / Current) for an existing customer.
    """
    cust = db.execute_query("SELECT * FROM CUSTOMER WHERE customer_id = %s", (customer_id,), fetchone=True)
    if not cust:
        return False, "Customer not found.", None

    min_bal = Config.MIN_SAVINGS_BALANCE if account_type == 'Savings' else Config.MIN_CURRENT_BALANCE
    if initial_deposit < min_bal:
        return False, f"Minimum opening balance for {account_type} account is ₹{min_bal:,.2f}.", None

    acc_num = generate_16_digit_account_number(branch_id)
    acc_query = """
        INSERT INTO ACCOUNT (customer_id, branch_id, account_number, account_type, balance, opening_balance, account_status, date_opened)
        VALUES (%s, %s, %s, %s, %s, %s, 'Active', %s)
    """
    acc_id = db.execute_query(acc_query, (customer_id, branch_id, acc_num, account_type, initial_deposit, initial_deposit, date.today()), commit=True)

    # Audit log
    db.execute_query("""
        INSERT INTO AUDIT_LOG (username, action, remarks, ip_address)
        VALUES (%s, 'ACCOUNT_CREATED', %s, %s)
    """, (admin_username, f"Created {account_type} account {acc_num} for customer {cust['name']} with initial deposit ₹{initial_deposit}", client_ip), commit=True)

    return True, f"Account {acc_num} created successfully.", acc_num

def set_account_status(account_id: int, new_status: str, admin_username: str, remarks: str = "", client_ip: str = "127.0.0.1"):
    """Changes account status to 'Active', 'Frozen', or 'Closed'."""
    if new_status not in ('Active', 'Frozen', 'Closed'):
        return False, "Invalid status."

    acc = db.execute_query("SELECT * FROM ACCOUNT WHERE account_id = %s", (account_id,), fetchone=True)
    if not acc:
        return False, "Account not found."

    if new_status == 'Closed' and acc['balance'] > Decimal('0.00'):
        return False, f"Cannot close account with positive balance (₹{acc['balance']:,.2f}). Please withdraw funds first."

    update_query = "UPDATE ACCOUNT SET account_status = %s WHERE account_id = %s"
    db.execute_query(update_query, (new_status, account_id), commit=True)

    db.execute_query("""
        INSERT INTO AUDIT_LOG (username, action, remarks, ip_address)
        VALUES (%s, 'ACCOUNT_STATUS_CHANGE', %s, %s)
    """, (admin_username, f"Account {acc['account_number']} status changed to {new_status}. Remarks: {remarks}", client_ip), commit=True)

    return True, f"Account {acc['account_number']} status updated to {new_status}."

def get_customer_accounts(customer_id: int):
    """Retrieves all accounts for a customer with masked account number."""
    query = "SELECT * FROM ACCOUNT WHERE customer_id = %s"
    accounts = db.execute_query(query, (customer_id,), fetchall=True) or []
    for acc in accounts:
        acc['masked_number'] = mask_account_number(acc['account_number'])
        acc['balance'] = Decimal(str(acc['balance']))
        acc['opening_balance'] = Decimal(str(acc.get('opening_balance', 0.00)))
    return accounts

def get_account_by_number(account_number: str):
    """Retrieves account details by 16-digit account number."""
    query = "SELECT * FROM ACCOUNT WHERE account_number = %s"
    acc = db.execute_query(query, (account_number,), fetchone=True)
    if acc:
        acc['masked_number'] = mask_account_number(acc['account_number'])
        acc['balance'] = Decimal(str(acc['balance']))
        acc['opening_balance'] = Decimal(str(acc.get('opening_balance', 0.00)))
    return acc

def calculate_balance_formula(account_id: int):
    """
    Calculates balance according to the required formula from PDF:
    Closing Balance = Opening Balance + Total Deposits - Total Withdrawals - Transfers Out + Transfers In
    Verifies that calculated balance matches actual database balance.
    """
    acc = db.execute_query("SELECT * FROM ACCOUNT WHERE account_id = %s", (account_id,), fetchone=True)
    if not acc:
        return None

    opening = Decimal(str(acc.get('opening_balance', '0.00')))
    db_balance = Decimal(str(acc.get('balance', '0.00')))

    # Fetch all completed transactions
    txns = db.execute_query("SELECT * FROM TRANSACTION WHERE account_id = %s AND status = 'Completed'", (account_id,), fetchall=True) or []

    total_deposits = Decimal('0.00')
    total_withdrawals = Decimal('0.00')
    transfers_out = Decimal('0.00')
    transfers_in = Decimal('0.00')

    for t in txns:
        amt = Decimal(str(t['amount']))
        t_type = t['transaction_type']
        desc = t.get('description', '').lower()
        if t_type == 'Deposit':
            total_deposits += amt
        elif t_type == 'Withdrawal':
            total_withdrawals += amt
        elif t_type == 'Transfer':
            if 'received' in desc or 'cr' in t.get('reference_no', '').lower():
                transfers_in += amt
            else:
                transfers_out += amt

    # Formula execution
    calculated_balance = opening + total_deposits - total_withdrawals - transfers_out + transfers_in
    is_matching = (calculated_balance == db_balance)

    return {
        'account_number': acc['account_number'],
        'masked_number': mask_account_number(acc['account_number']),
        'account_type': acc['account_type'],
        'account_status': acc['account_status'],
        'opening_balance': opening,
        'total_deposits': total_deposits,
        'total_withdrawals': total_withdrawals,
        'transfers_out': transfers_out,
        'transfers_in': transfers_in,
        'calculated_balance': calculated_balance,
        'db_balance': db_balance,
        'is_matching': is_matching,
        'enquiry_time': datetime.now()
    }
