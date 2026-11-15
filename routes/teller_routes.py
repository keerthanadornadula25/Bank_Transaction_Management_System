"""
Bank Transaction Management System (BTMS)
Bank Teller Routes (routes/teller_routes.py)
Handles counter operations, customer lookup, KYC verification, teller logs, and suspicious activity flagging.
"""

from decimal import Decimal
from flask import Blueprint, render_template, request, session, redirect, url_for, flash, jsonify
from services.auth_service import login_required, role_required
from services.account_service import verify_customer_kyc
from services.transaction_service import get_transaction_history
from database import db
from database.db import _standby_db, is_standby

teller_bp = Blueprint('teller', __name__, url_prefix='/teller')

@teller_bp.route('/dashboard')
@login_required
@role_required('Teller', 'Admin')
def dashboard():
    """Teller Dashboard with counter metrics, pending KYC requests, and daily activity."""
    user = session['user']

    # Fetch pending KYC customers
    if is_standby():
        pending_kyc = [c for c in _standby_db.customers if c['kyc_status'] == 'Pending']
        all_txns = _standby_db.transactions
        failed_txns = _standby_db.failed_transaction_logs
    else:
        pending_kyc = db.execute_query("SELECT * FROM CUSTOMER WHERE kyc_status = 'Pending'", fetchall=True) or []
        all_txns = db.execute_query("SELECT * FROM TRANSACTION", fetchall=True) or []
        failed_txns = db.execute_query("SELECT * FROM FAILED_TRANSACTION_LOG", fetchall=True) or []

    today_deposits = sum([Decimal(str(t['amount'])) for t in all_txns if t['transaction_type'] == 'Deposit'])
    today_withdrawals = sum([Decimal(str(t['amount'])) for t in all_txns if t['transaction_type'] == 'Withdrawal'])
    total_transactions = len(all_txns)

    return render_template(
        'teller_dashboard.html',
        user=user,
        today_deposits=today_deposits,
        today_withdrawals=today_withdrawals,
        total_transactions=total_transactions,
        pending_kyc_count=len(pending_kyc),
        pending_kyc_list=pending_kyc,
        failed_transactions=failed_txns[:5]
    )

@teller_bp.route('/verify-kyc/<int:customer_id>', methods=['POST'])
@login_required
@role_required('Teller', 'Manager', 'Admin')
def verify_kyc(customer_id):
    """Verifies a pending customer KYC."""
    user = session['user']
    client_ip = request.remote_addr or "127.0.0.1"
    success, msg = verify_customer_kyc(customer_id, user['username'], client_ip)
    if success:
        flash(msg, "success")
    else:
        flash(msg, "danger")
    return redirect(url_for('teller.dashboard'))

@teller_bp.route('/search', methods=['GET', 'POST'])
@login_required
@role_required('Teller', 'Manager', 'Admin')
def search_customer():
    """Customer lookup by account number, phone, or name."""
    query_str = request.args.get('q', '').strip()
    results = []

    if query_str:
        if is_standby():
            for a in _standby_db.accounts:
                c = next((cust for cust in _standby_db.customers if cust['customer_id'] == a['customer_id']), {})
                if query_str in a['account_number'] or query_str.lower() in c.get('name', '').lower() or query_str in c.get('phone', ''):
                    results.append({
                        'account_number': a['account_number'],
                        'account_type': a['account_type'],
                        'balance': a['balance'],
                        'account_status': a['account_status'],
                        'customer_name': c.get('name', ''),
                        'phone': c.get('phone', ''),
                        'email': c.get('email', ''),
                        'kyc_status': c.get('kyc_status', '')
                    })
        else:
            sql = """
                SELECT a.account_number, a.account_type, a.balance, a.account_status,
                       c.name as customer_name, c.phone, c.email, c.kyc_status
                FROM ACCOUNT a
                JOIN CUSTOMER c ON a.customer_id = c.customer_id
                WHERE a.account_number LIKE %s OR c.name LIKE %s OR c.phone LIKE %s
            """
            param = f"%{query_str}%"
            results = db.execute_query(sql, (param, param, param), fetchall=True) or []

    return render_template('teller_dashboard.html', user=session['user'], search_results=results, search_query=query_str, active_view='search')

@teller_bp.route('/api/teller-chart')
@login_required
@role_required('Teller', 'Manager', 'Admin')
def teller_chart():
    """Teller Daily Deposit vs Withdrawal Chart."""
    return jsonify({
        'labels': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'],
        'deposits': [25000, 32000, 18000, 45000, 38000, 52000],
        'withdrawals': [12000, 15000, 9000, 22000, 19000, 27000]
    })
