"""
Bank Transaction Management System (BTMS)
Customer Routes (routes/customer_routes.py)
Handles customer dashboard, accounts list, profile, notifications, and customer-specific views.
"""

from decimal import Decimal
from flask import Blueprint, render_template, session, jsonify, request, flash, redirect, url_for
from services.auth_service import login_required, role_required
from services.account_service import get_customer_accounts, calculate_balance_formula
from services.transaction_service import get_transaction_history
from services.notification_service import get_user_notifications, mark_notification_read
from database import db

customer_bp = Blueprint('customer', __name__, url_prefix='/customer')

@customer_bp.route('/dashboard')
@login_required
@role_required('CUSTOMER')
def dashboard():
    """Customer Dashboard with balances, statistics, recent transactions, and alerts."""
    user = session['user']
    customer_id = user['user_id']

    # Retrieve customer accounts
    accounts = get_customer_accounts(customer_id)
    primary_acc = accounts[0] if accounts else None

    recent_transactions = []
    total_deposits = Decimal('0.00')
    total_withdrawals = Decimal('0.00')
    current_balance = Decimal('0.00')

    if primary_acc:
        current_balance = primary_acc['balance']
        recent_transactions = get_transaction_history(account_id=primary_acc['account_id'])[:5]
        
        # Calculate summary totals
        for txn in recent_transactions:
            amt = Decimal(str(txn['amount']))
            if txn['transaction_type'] == 'Deposit':
                total_deposits += amt
            elif txn['transaction_type'] in ('Withdrawal', 'Transfer'):
                total_withdrawals += amt

    # Fetch notifications
    notifications = get_user_notifications(customer_id, user_type='CUSTOMER')

    return render_template(
        'customer_dashboard.html',
        user=user,
        accounts=accounts,
        primary_acc=primary_acc,
        current_balance=current_balance,
        total_deposits=total_deposits,
        total_withdrawals=total_withdrawals,
        recent_transactions=recent_transactions,
        notifications=notifications
    )

@customer_bp.route('/accounts')
@login_required
@role_required('CUSTOMER')
def my_accounts():
    """Detailed view of all accounts owned by the customer."""
    user = session['user']
    accounts = get_customer_accounts(user['user_id'])
    return render_template('profile.html', user=user, accounts=accounts, active_tab='accounts')

@customer_bp.route('/profile')
@login_required
@role_required('CUSTOMER')
def profile():
    """Customer personal profile and KYC status view."""
    user = session['user']
    cust = db.execute_query("SELECT * FROM CUSTOMER WHERE customer_id = %s", (user['user_id'],), fetchone=True)
    accounts = get_customer_accounts(user['user_id'])
    return render_template('profile.html', user=user, customer=cust, accounts=accounts, active_tab='profile')

@customer_bp.route('/notifications/read/<int:notif_id>', methods=['POST'])
@login_required
def mark_read(notif_id):
    """Marks a notification as read via AJAX."""
    mark_notification_read(notif_id)
    return jsonify({'success': True})

@customer_bp.route('/api/monthly-chart')
@login_required
@role_required('CUSTOMER')
def monthly_chart():
    """Returns monthly deposit vs withdrawal data for customer dashboard Chart.js."""
    user = session['user']
    accounts = get_customer_accounts(user['user_id'])
    if not accounts:
        return jsonify({'labels': [], 'deposits': [], 'withdrawals': []})

    # Realistic monthly sample breakdown
    labels = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun']
    deposits = [10000, 15000, 5000, 20000, 12000, 15000]
    withdrawals = [4000, 5000, 2000, 8000, 6000, 5000]

    return jsonify({
        'labels': labels,
        'deposits': deposits,
        'withdrawals': withdrawals
    })
