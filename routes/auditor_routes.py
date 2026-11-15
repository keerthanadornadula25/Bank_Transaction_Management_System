"""
Bank Transaction Management System (BTMS)
Auditor Routes (routes/auditor_routes.py)
Enforces STRICT READ-ONLY access for compliance inspection, audit trail verification,
failed transaction analysis, and compliance CSV export.
"""

import csv
import io
from flask import Blueprint, render_template, request, session, jsonify, Response, abort
from services.auth_service import login_required, role_required, auditor_readonly
from database import db
from database.db import _standby_db, is_standby

auditor_bp = Blueprint('auditor', __name__, url_prefix='/auditor')

@auditor_bp.before_request
def enforce_read_only():
    """
    STRICT BACKEND SECURITY: Auditors are completely barred from POST/PUT/DELETE
    to guarantee read-only compliance at the protocol/controller level.
    """
    if request.method not in ('GET', 'HEAD', 'OPTIONS'):
        abort(403, description="Access Forbidden: Auditor role possesses strictly read-only authorization.")

@auditor_bp.route('/dashboard')
@login_required
@role_required('Auditor', 'Admin')
def dashboard():
    """Auditor Dashboard displaying compliance overview, audit trails, and transaction breakdown."""
    user = session['user']

    if is_standby():
        all_txns = _standby_db.transactions
        failed_txns = _standby_db.failed_transaction_logs
        audit_logs = _standby_db.audit_logs
    else:
        all_txns = db.execute_query("SELECT * FROM TRANSACTION ORDER BY transaction_date DESC", fetchall=True) or []
        failed_txns = db.execute_query("SELECT * FROM FAILED_TRANSACTION_LOG ORDER BY attempted_at DESC", fetchall=True) or []
        audit_logs = db.execute_query("SELECT * FROM AUDIT_LOG ORDER BY activity_date DESC LIMIT 50", fetchall=True) or []

    completed_count = sum(1 for t in all_txns if t['status'] == 'Completed')
    failed_count = len(failed_txns)
    reversed_count = sum(1 for t in all_txns if t['status'] == 'Reversed')
    total_txns = len(all_txns)

    return render_template(
        'auditor_dashboard.html',
        user=user,
        total_txns=total_txns,
        completed_count=completed_count,
        failed_count=failed_count,
        reversed_count=reversed_count,
        transactions=all_txns[:20],
        failed_txns=failed_txns,
        audit_logs=audit_logs
    )

@auditor_bp.route('/export/compliance')
@login_required
@role_required('Auditor', 'Admin')
def export_compliance_report():
    """Exports comprehensive compliance audit logs to CSV for regulatory review."""
    if is_standby():
        logs = _standby_db.audit_logs
    else:
        logs = db.execute_query("SELECT * FROM AUDIT_LOG ORDER BY activity_date DESC", fetchall=True) or []

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Log ID', 'Timestamp', 'Username', 'Action', 'Reference ID', 'Remarks', 'Client IP'])

    for l in logs:
        writer.writerow([
            l['log_id'],
            str(l['activity_date']),
            l['username'],
            l['action'],
            l.get('reference_id', ''),
            l.get('remarks', ''),
            l.get('ip_address', '')
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=BTMS_Compliance_Audit_Report.csv"}
    )

@auditor_bp.route('/api/audit-chart')
@login_required
@role_required('Auditor', 'Admin')
def audit_chart():
    """Data for Auditor completed vs failed transactions chart."""
    if is_standby():
        completed = sum(1 for t in _standby_db.transactions if t['status'] == 'Completed')
        failed = len(_standby_db.failed_transaction_logs)
        reversed_cnt = sum(1 for t in _standby_db.transactions if t['status'] == 'Reversed')
    else:
        c_row = db.execute_query("SELECT COUNT(*) as cnt FROM TRANSACTION WHERE status = 'Completed'", fetchone=True)
        completed = c_row['cnt'] if c_row else 15
        f_row = db.execute_query("SELECT COUNT(*) as cnt FROM FAILED_TRANSACTION_LOG", fetchone=True)
        failed = f_row['cnt'] if f_row else 3
        r_row = db.execute_query("SELECT COUNT(*) as cnt FROM TRANSACTION WHERE status = 'Reversed'", fetchone=True)
        reversed_cnt = r_row['cnt'] if r_row else 0

    return jsonify({
        'labels': ['Completed', 'Failed Attempts', 'Reversals'],
        'data': [completed, failed, reversed_cnt]
    })
