"""
Bank Transaction Management System (BTMS)
Account Routes (routes/account_routes.py)
Handles balance enquiry, balance formula verification, and account lookup APIs.
"""

from flask import Blueprint, render_template, request, session, jsonify, flash, redirect, url_for
from services.auth_service import login_required
from services.account_service import calculate_balance_formula, get_customer_accounts, get_account_by_number
from database import db

account_bp = Blueprint('account', __name__)

@account_bp.route('/balance')
@login_required
def balance_enquiry():
    """
    Balance Enquiry Page:
    Displays opening balance, total deposits, withdrawals, transfers, and verifies
    Closing Balance formula: Opening + Deposits - Withdrawals - Transfers Out + Transfers In.
    """
    user = session['user']
    role = user.get('role', '').upper()

    selected_account_id = request.args.get('account_id')

    if role == 'CUSTOMER':
        accounts = get_customer_accounts(user['user_id'])
        if not accounts:
            flash("No bank accounts found for your profile.", "warning")
            return redirect(url_for('customer.dashboard'))
        
        # Default to first account if none selected
        account_id = int(selected_account_id) if selected_account_id else accounts[0]['account_id']
    else:
        # Staff can inspect any account provided via query
        accounts = db.execute_query("SELECT * FROM ACCOUNT", fetchall=True) or []
        account_id = int(selected_account_id) if selected_account_id else (accounts[0]['account_id'] if accounts else None)

    balance_info = calculate_balance_formula(account_id) if account_id else None

    return render_template(
        'balance.html',
        user=user,
        accounts=accounts,
        selected_account_id=account_id,
        balance_info=balance_info
    )

@account_bp.route('/api/account/lookup/<account_number>')
@login_required
def lookup_account(account_number):
    """
    AJAX endpoint for receiver account validation during fund transfers.
    Returns account holder name, status, and KYC state so the sender can confirm.
    """
    acc = get_account_by_number(account_number)
    if not acc:
        return jsonify({'found': False, 'message': 'Account number does not exist.'}), 404

    return jsonify({
        'found': True,
        'account_number': acc['account_number'],
        'masked_number': acc['masked_number'],
        'customer_name': acc.get('customer_name', 'Bank Customer'),
        'account_status': acc['account_status'],
        'kyc_status': acc.get('kyc_status', 'Verified')
    })
