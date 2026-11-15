"""
Bank Transaction Management System (BTMS)
Administrator Routes (routes/admin_routes.py)
Handles full banking management: customers, accounts, employees, branches,
transaction limit policies, fee rules, audit inspection, and system metrics.
"""

from decimal import Decimal, InvalidOperation
from datetime import datetime, date
from flask import Blueprint, render_template, request, session, redirect, url_for, flash, jsonify
from werkzeug.security import generate_password_hash

from services.auth_service import login_required, role_required
from services.account_service import create_bank_account, set_account_status
from database import db
from database.db import _standby_db, is_standby

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.route('/dashboard')
@login_required
@role_required('Admin')
def dashboard():
    """Administrator Dashboard with high-level system metrics and quick action tabs."""
    user = session['user']

    if is_standby():
        customers = _standby_db.customers
        accounts = _standby_db.accounts
        employees = _standby_db.employees
        branches = _standby_db.branches
        txns = _standby_db.transactions
        failed_txns = _standby_db.failed_transaction_logs
        audit_logs = _standby_db.audit_logs
        daily_limits = _standby_db.daily_limits
        fee_rules = _standby_db.fee_rules
    else:
        customers = db.execute_query("SELECT * FROM CUSTOMER", fetchall=True) or []
        accounts = db.execute_query("""
            SELECT a.*, c.name as customer_name, b.branch_name
            FROM ACCOUNT a
            JOIN CUSTOMER c ON a.customer_id = c.customer_id
            JOIN BRANCH b ON a.branch_id = b.branch_id
        """, fetchall=True) or []
        employees = db.execute_query("""
            SELECT e.*, b.branch_name
            FROM EMPLOYEE e
            JOIN BRANCH b ON e.branch_id = b.branch_id
        """, fetchall=True) or []
        branches = db.execute_query("SELECT * FROM BRANCH", fetchall=True) or []
        txns = db.execute_query("SELECT * FROM TRANSACTION ORDER BY transaction_date DESC", fetchall=True) or []
        failed_txns = db.execute_query("SELECT * FROM FAILED_TRANSACTION_LOG ORDER BY attempted_at DESC", fetchall=True) or []
        audit_logs = db.execute_query("SELECT * FROM AUDIT_LOG ORDER BY activity_date DESC LIMIT 50", fetchall=True) or []
        daily_limits = db.execute_query("SELECT * FROM DAILY_LIMITS", fetchall=True) or []
        fee_rules = db.execute_query("SELECT * FROM FEE_RULES", fetchall=True) or []

    metrics = {
        'total_customers': len(customers),
        'total_accounts': len(accounts),
        'total_employees': len(employees),
        'total_branches': len(branches),
        'total_transactions': len(txns),
        'total_failed': len(failed_txns)
    }

    return render_template(
        'admin_dashboard.html',
        user=user,
        metrics=metrics,
        customers=customers,
        accounts=accounts,
        employees=employees,
        branches=branches,
        recent_transactions=txns[:15],
        failed_transactions=failed_txns[:15],
        audit_logs=audit_logs[:20],
        daily_limits=daily_limits,
        fee_rules=fee_rules
    )

@admin_bp.route('/accounts/create', methods=['POST'])
@login_required
@role_required('Admin')
def create_account_action():
    """Admin creates a new bank account for an existing customer."""
    user = session['user']
    customer_id = int(request.form.get('customer_id'))
    branch_id = int(request.form.get('branch_id', 1))
    account_type = request.form.get('account_type', 'Savings')
    initial_deposit_str = request.form.get('initial_deposit', '1000.00')

    try:
        initial_deposit = Decimal(initial_deposit_str)
    except (InvalidOperation, ValueError):
        flash("Invalid initial deposit amount.", "danger")
        return redirect(url_for('admin.dashboard'))

    client_ip = request.remote_addr or "127.0.0.1"
    success, msg, acc_no = create_bank_account(customer_id, branch_id, account_type, initial_deposit, user['username'], client_ip)
    if success:
        flash(msg, "success")
    else:
        flash(msg, "danger")

    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/accounts/status/<int:account_id>', methods=['POST'])
@login_required
@role_required('Admin')
def change_account_status(account_id):
    """Changes account status to Active, Frozen, or Closed."""
    user = session['user']
    new_status = request.form.get('status')
    remarks = request.form.get('remarks', '')
    client_ip = request.remote_addr or "127.0.0.1"

    success, msg = set_account_status(account_id, new_status, user['username'], remarks, client_ip)
    if success:
        flash(msg, "success")
    else:
        flash(msg, "danger")

    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/employees/create', methods=['POST'])
@login_required
@role_required('Admin')
def create_employee_action():
    """Admin creates a new employee and assigns their role."""
    name = request.form.get('name', '').strip()
    role = request.form.get('role', 'Teller')
    branch_id = int(request.form.get('branch_id', 1))
    phone = request.form.get('phone', '').strip()
    email = request.form.get('email', '').strip()
    username = request.form.get('username', '').strip()
    password = request.form.get('password', 'Staff@123')

    if is_standby():
        new_emp_id = len(_standby_db.employees) + 1
        _standby_db.employees.append({
            'employee_id': new_emp_id,
            'name': name,
            'role': role,
            'branch_id': branch_id,
            'phone': phone,
            'email': email
        })
        _standby_db.logins.append({
            'login_id': len(_standby_db.logins) + 1,
            'user_id': new_emp_id,
            'user_type': 'EMPLOYEE',
            'username': username,
            'password_hash': generate_password_hash(password),
            'role': role,
            'last_login': None,
            'failed_attempts': 0,
            'account_status': 'Active'
        })
    else:
        emp_query = "INSERT INTO EMPLOYEE (name, role, branch_id, phone, email) VALUES (%s, %s, %s, %s, %s)"
        emp_id = db.execute_query(emp_query, (name, role, branch_id, phone, email), commit=True)
        login_query = "INSERT INTO LOGIN (user_id, user_type, username, password_hash, role) VALUES (%s, 'EMPLOYEE', %s, %s, %s)"
        db.execute_query(login_query, (emp_id, username, generate_password_hash(password), role), commit=True)

    flash(f"Employee {name} created with role {role}.", "success")
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/limits/update', methods=['POST'])
@login_required
@role_required('Admin')
def update_limits():
    """Updates daily limits policy."""
    acc_type = request.form.get('account_type')
    max_daily = Decimal(request.form.get('max_daily'))
    max_single = Decimal(request.form.get('max_single'))
    threshold = Decimal(request.form.get('threshold'))

    if is_standby():
        for l in _standby_db.daily_limits:
            if l['account_type'] == acc_type:
                l['max_daily_transfer'] = max_daily
                l['max_single_transfer'] = max_single
                l['high_value_threshold'] = threshold
    else:
        db.execute_query("""
            UPDATE DAILY_LIMITS
            SET max_daily_transfer = %s, max_single_transfer = %s, high_value_threshold = %s
            WHERE account_type = %s
        """, (max_daily, max_single, threshold, acc_type), commit=True)

    flash(f"Daily transaction limits updated for {acc_type} accounts.", "success")
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/api/admin-chart')
@login_required
@role_required('Admin')
def admin_chart():
    """System-wide metrics for Admin Chart.js."""
    return jsonify({
        'categories': ['Customers', 'Accounts', 'Transactions', 'Audit Logs', 'Failed Txns'],
        'values': [5, 5, 20, 25, 4]
    })
