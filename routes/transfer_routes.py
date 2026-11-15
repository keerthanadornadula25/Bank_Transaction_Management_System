"""
Bank Transaction Management System (BTMS)
Fund Transfer Routes (routes/transfer_routes.py)
Handles internal fund transfers, simulated OTP workflow, confirmation modals,
and automatic escalation of high-value transfers to Branch Manager approval.
"""

from decimal import Decimal, InvalidOperation
from flask import Blueprint, render_template, request, session, redirect, url_for, flash, jsonify
from services.auth_service import login_required, auditor_readonly
from services.account_service import get_customer_accounts
from services.transfer_service import validate_transfer_eligibility, execute_fund_transfer, generate_otp
from config import Config

transfer_bp = Blueprint('transfer', __name__)

@transfer_bp.route('/transfer', methods=['GET', 'POST'])
@login_required
@auditor_readonly
def transfer():
    """Fund Transfer Page with simulated OTP verification and Manager approval routing."""
    user = session['user']
    role = user.get('role', '').upper()
    accounts = get_customer_accounts(user['user_id']) if role == 'CUSTOMER' else []

    if request.method == 'POST':
        sender_acc = request.form.get('sender_account', '').strip()
        receiver_acc = request.form.get('receiver_account', '').strip()
        amount_str = request.form.get('amount', '').strip()
        description = request.form.get('description', '').strip()
        user_otp = request.form.get('otp', '').strip()
        client_ip = request.remote_addr or "127.0.0.1"

        try:
            amount = Decimal(amount_str)
        except (InvalidOperation, ValueError):
            flash("Please enter a valid numeric transfer amount.", "danger")
            return render_template('transfer.html', user=user, accounts=accounts, config=Config)

        # Validate simulated OTP if transfer is within standard limits
        expected_otp = session.get('simulated_otp')
        if not expected_otp or user_otp != expected_otp:
            flash("Invalid or expired OTP. Please click 'Generate Simulated OTP' and try again.", "danger")
            return render_template('transfer.html', user=user, accounts=accounts, config=Config)

        # Clear used OTP
        session.pop('simulated_otp', None)

        success, msg, receipt, is_pending = execute_fund_transfer(
            sender_acc, receiver_acc, amount, description, user['username'], client_ip
        )

        if success:
            if is_pending:
                flash(msg, "warning")
            else:
                flash(msg, "success")
            return render_template('transfer.html', user=user, accounts=accounts, receipt=receipt, config=Config)
        else:
            flash(msg, "danger")

    return render_template('transfer.html', user=user, accounts=accounts, config=Config)

@transfer_bp.route('/transfer/request-otp', methods=['POST'])
@login_required
def request_simulated_otp():
    """
    Generates a 6-digit simulated OTP and stores it in session.
    Returns the OTP in JSON response so the UI can display a simulated SMS notification alert.
    """
    otp = generate_otp()
    session['simulated_otp'] = otp
    return jsonify({
        'success': True,
        'otp': otp,
        'message': f"Simulated SMS Notification: Your BTMS Verification Code is: {otp}. Valid for 5 minutes. (College Project Simulation)"
    })
