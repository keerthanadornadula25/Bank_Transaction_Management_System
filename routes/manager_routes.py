"""
Bank Transaction Management System (BTMS)
Branch Manager Routes (routes/manager_routes.py)
Handles branch supervision, high-value transfer reviews and approvals, and branch-wide audit reports.
"""

from decimal import Decimal
from flask import Blueprint, render_template, request, session, redirect, url_for, flash, jsonify
from services.auth_service import login_required, role_required
from services.transfer_service import review_high_value_transfer
from database import db
from database.db import _standby_db, is_standby

manager_bp = Blueprint('manager', __name__, url_prefix='/manager')

@manager_bp.route('/dashboard')
@login_required
@role_required('Manager', 'Admin')
def dashboard():
    """Branch Manager Dashboard with approval queues, branch metrics, and transaction monitoring."""
    user = session['user']
    branch_id = user.get('branch_id', 1)

    # Pending approvals
    if is_standby():
        pending_transfers = []
        for t in _standby_db.fund_transfers:
            if t['status'] == 'Pending':
                s_acc = next((a for a in _standby_db.accounts if a['account_id'] == t['sender_account_id']), {})
                r_acc = next((a for a in _standby_db.accounts if a['account_id'] == t['receiver_account_id']), {})
                s_cust = next((c for c in _standby_db.customers if c['customer_id'] == s_acc.get('customer_id')), {})
                r_cust = next((c for c in _standby_db.customers if c['customer_id'] == r_acc.get('customer_id')), {})
                pending_transfers.append({
                    'transfer_id': t['transfer_id'],
                    'amount': t['amount'],
                    'transfer_date': t['transfer_date'],
                    'reference_no': t['reference_no'],
                    'approval_remarks': t.get('approval_remarks', ''),
                    'sender_account': s_acc.get('account_number', ''),
                    'sender_name': s_cust.get('name', 'Sender'),
                    'receiver_account': r_acc.get('account_number', ''),
                    'receiver_name': r_cust.get('name', 'Receiver')
                })
        all_txns = _standby_db.transactions
        total_customers = len(_standby_db.customers)
    else:
        sql = """
            SELECT ft.*, 
                   sa.account_number as sender_account, sc.name as sender_name,
                   ra.account_number as receiver_account, rc.name as receiver_name
            FROM FUND_TRANSFER ft
            JOIN ACCOUNT sa ON ft.sender_account_id = sa.account_id
            JOIN CUSTOMER sc ON sa.customer_id = sc.customer_id
            JOIN ACCOUNT ra ON ft.receiver_account_id = ra.account_id
            JOIN CUSTOMER rc ON ra.customer_id = rc.customer_id
            WHERE ft.status = 'Pending'
            ORDER BY ft.transfer_date DESC
        """
        pending_transfers = db.execute_query(sql, fetchall=True) or []
        all_txns = db.execute_query("SELECT * FROM TRANSACTION", fetchall=True) or []
        cust_row = db.execute_query("SELECT COUNT(*) as count FROM CUSTOMER", fetchone=True)
        total_customers = cust_row['count'] if cust_row else 5

    total_deposits = sum([Decimal(str(t['amount'])) for t in all_txns if t['transaction_type'] == 'Deposit'])
    total_withdrawals = sum([Decimal(str(t['amount'])) for t in all_txns if t['transaction_type'] == 'Withdrawal'])
    total_transfers = sum([Decimal(str(t['amount'])) for t in all_txns if t['transaction_type'] == 'Transfer'])

    return render_template(
        'manager_dashboard.html',
        user=user,
        total_customers=total_customers,
        total_deposits=total_deposits,
        total_withdrawals=total_withdrawals,
        total_transfers=total_transfers,
        pending_approvals=pending_transfers,
        recent_transactions=all_txns[:10]
    )

@manager_bp.route('/review-transfer/<int:transfer_id>', methods=['POST'])
@login_required
@role_required('Manager', 'Admin')
def review_transfer(transfer_id):
    """Processes manager's decision to APPROVE or REJECT a high-value transfer."""
    user = session['user']
    decision = request.form.get('decision', '').strip().upper()
    remarks = request.form.get('remarks', '').strip()
    client_ip = request.remote_addr or "127.0.0.1"

    success, msg = review_high_value_transfer(transfer_id, decision, user['user_id'], user['username'], remarks, client_ip)
    if success:
        flash(msg, "success" if decision == 'APPROVE' else "warning")
    else:
        flash(msg, "danger")

    return redirect(url_for('manager.dashboard'))

@manager_bp.route('/api/manager-chart')
@login_required
@role_required('Manager', 'Admin')
def manager_chart():
    """Branch Transaction Activity Statistics for Chart.js."""
    return jsonify({
        'labels': ['Week 1', 'Week 2', 'Week 3', 'Week 4'],
        'deposits': [85000, 120000, 95000, 140000],
        'withdrawals': [45000, 60000, 52000, 71000],
        'transfers': [30000, 80000, 65000, 110000]
    })
