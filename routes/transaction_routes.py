"""
Bank Transaction Management System (BTMS)
Transaction Routes (routes/transaction_routes.py)
Handles deposit, withdrawal, transaction history, statement generation, CSV export, and receipts.
"""

import csv
import io
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from flask import Blueprint, render_template, request, session, redirect, url_for, flash, jsonify, Response
from services.auth_service import login_required, auditor_readonly
from services.account_service import get_customer_accounts, get_account_by_number
from services.transaction_service import process_deposit, process_withdrawal, get_transaction_history
from database import db

transaction_bp = Blueprint('transaction', __name__)

@transaction_bp.route('/deposit', methods=['GET', 'POST'])
@login_required
@auditor_readonly
def deposit():
    """Cash Deposit Page for Customer self-deposit or Teller counter deposit."""
    user = session['user']
    role = user.get('role', '').upper()
    accounts = get_customer_accounts(user['user_id']) if role == 'CUSTOMER' else []

    if request.method == 'POST':
        acc_number = request.form.get('account_number', '').strip()
        amount_str = request.form.get('amount', '').strip()
        description = request.form.get('description', '').strip()
        client_ip = request.remote_addr or "127.0.0.1"

        try:
            amount = Decimal(amount_str)
        except (InvalidOperation, ValueError):
            flash("Please enter a valid numeric deposit amount.", "danger")
            return render_template('deposit.html', user=user, accounts=accounts)

        success, msg, receipt = process_deposit(acc_number, amount, description, user['username'], client_ip)
        if success:
            flash(msg, "success")
            return render_template('deposit.html', user=user, accounts=accounts, receipt=receipt)
        else:
            flash(msg, "danger")

    return render_template('deposit.html', user=user, accounts=accounts)

@transaction_bp.route('/withdrawal', methods=['GET', 'POST'])
@login_required
@auditor_readonly
def withdrawal():
    """Cash Withdrawal Page for Customer or Teller counter withdrawal."""
    user = session['user']
    role = user.get('role', '').upper()
    accounts = get_customer_accounts(user['user_id']) if role == 'CUSTOMER' else []

    if request.method == 'POST':
        acc_number = request.form.get('account_number', '').strip()
        amount_str = request.form.get('amount', '').strip()
        description = request.form.get('description', '').strip()
        client_ip = request.remote_addr or "127.0.0.1"

        try:
            amount = Decimal(amount_str)
        except (InvalidOperation, ValueError):
            flash("Please enter a valid numeric withdrawal amount.", "danger")
            return render_template('withdrawal.html', user=user, accounts=accounts)

        success, msg, receipt = process_withdrawal(acc_number, amount, description, user['username'], client_ip)
        if success:
            flash(msg, "success")
            return render_template('withdrawal.html', user=user, accounts=accounts, receipt=receipt)
        else:
            flash(msg, "danger")

    return render_template('withdrawal.html', user=user, accounts=accounts)

@transaction_bp.route('/transactions')
@login_required
def history():
    """Transaction History with filters, status badges, and search."""
    user = session['user']
    role = user.get('role', '').upper()

    # Query parameters for filtering
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    txn_type = request.args.get('type', 'ALL')
    status = request.args.get('status', 'ALL')
    search = request.args.get('search', '').strip()

    account_id = None
    accounts = []
    if role == 'CUSTOMER':
        accounts = get_customer_accounts(user['user_id'])
        selected_acc_num = request.args.get('account_number')
        if selected_acc_num:
            acc = next((a for a in accounts if a['account_number'] == selected_acc_num), None)
            account_id = acc['account_id'] if acc else (accounts[0]['account_id'] if accounts else None)
        else:
            account_id = accounts[0]['account_id'] if accounts else None

    transactions = get_transaction_history(
        account_id=account_id,
        start_date=start_date,
        end_date=end_date,
        txn_type=txn_type,
        status=status,
        search=search
    )

    return render_template(
        'transactions.html',
        user=user,
        accounts=accounts,
        transactions=transactions,
        filters={
            'start_date': start_date,
            'end_date': end_date,
            'type': txn_type,
            'status': status,
            'search': search
        }
    )

@transaction_bp.route('/statements')
@login_required
def statements():
    """Account Statement Generation, Date Range Filtering & Print/PDF View."""
    user = session['user']
    role = user.get('role', '').upper()

    accounts = get_customer_accounts(user['user_id']) if role == 'CUSTOMER' else []
    primary_acc = accounts[0] if accounts else None
    account_id = primary_acc['account_id'] if primary_acc else None

    period = request.args.get('period', 'all')
    custom_start = request.args.get('start_date', '').strip()
    custom_end = request.args.get('end_date', '').strip()

    today = datetime.now().date()
    start_date = None
    end_date = None

    if period == '1m':
        start_date = (today - timedelta(days=30)).strftime('%Y-%m-%d')
        end_date = today.strftime('%Y-%m-%d')
    elif period == '2m':
        start_date = (today - timedelta(days=60)).strftime('%Y-%m-%d')
        end_date = today.strftime('%Y-%m-%d')
    elif period == '3m':
        start_date = (today - timedelta(days=90)).strftime('%Y-%m-%d')
        end_date = today.strftime('%Y-%m-%d')
    elif period == '6m':
        start_date = (today - timedelta(days=180)).strftime('%Y-%m-%d')
        end_date = today.strftime('%Y-%m-%d')
    elif period == 'custom':
        start_date = custom_start if custom_start else None
        end_date = custom_end if custom_end else None

    transactions = get_transaction_history(
        account_id=account_id,
        start_date=start_date,
        end_date=end_date
    )

    return render_template(
        'statements.html',
        user=user,
        accounts=accounts,
        primary_acc=primary_acc,
        transactions=transactions,
        selected_period=period,
        start_date=custom_start or (start_date if period != 'all' else ''),
        end_date=custom_end or (end_date if period != 'all' else '')
    )

@transaction_bp.route('/export/statement')
@login_required
def export_statement_csv():
    """Exports transaction statement as a CSV download with optional date filtering."""
    user = session['user']
    role = user.get('role', '').upper()

    account_id = None
    if role == 'CUSTOMER':
        accounts = get_customer_accounts(user['user_id'])
        if accounts:
            account_id = accounts[0]['account_id']

    period = request.args.get('period', 'all')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    if period in ('1m', '2m', '3m', '6m'):
        today = datetime.now().date()
        days_map = {'1m': 30, '2m': 60, '3m': 90, '6m': 180}
        start_date = (today - timedelta(days=days_map[period])).strftime('%Y-%m-%d')
        end_date = today.strftime('%Y-%m-%d')

    txns = get_transaction_history(
        account_id=account_id,
        start_date=start_date,
        end_date=end_date
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Transaction ID', 'Reference Number', 'Date', 'Type', 'Amount (INR)', 'Balance After (INR)', 'Status', 'Description'])

    for t in txns:
        writer.writerow([
            t['transaction_id'],
            t['reference_no'],
            str(t['transaction_date']),
            t['transaction_type'],
            f"{Decimal(str(t['amount'])):.2f}",
            f"{Decimal(str(t['balance_after'])):.2f}",
            t['status'],
            t['description']
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=BTMS_Account_Statement.csv"}
    )
