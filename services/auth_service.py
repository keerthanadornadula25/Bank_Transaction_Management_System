"""
Bank Transaction Management System (BTMS)
Authentication Service (services/auth_service.py)
Handles user authentication, Werkzeug password hashing, session management,
account lockout on repeated failures, and role-based access control (RBAC).
"""

from functools import wraps
from datetime import datetime
from flask import session, redirect, url_for, flash, request, abort
from werkzeug.security import generate_password_hash, check_password_hash

from config import Config
from database import db

def hash_password(password: str) -> str:
    """Hashes a plain-text password using Werkzeug's secure hashing."""
    return generate_password_hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plain-text password against the stored hash."""
    return check_password_hash(hashed_password, plain_password)

def authenticate_user(username: str, password: str, client_ip: str = "127.0.0.1"):
    """
    Authenticates a user against the MySQL LOGIN table.
    Enforces maximum login attempts and temporary lockout.
    Records audit logs for success and failure.
    """
    query = "SELECT * FROM LOGIN WHERE username = %s"
    user = db.execute_query(query, (username,), fetchone=True)

    if not user:
        _log_audit(None, username, "LOGIN_FAILED", "User not found", client_ip)
        return False, "Invalid username or password.", None

    # Check if account is locked
    if user.get('account_status') == 'Locked':
        _log_audit(user.get('user_id'), username, "LOGIN_BLOCKED", "Account locked due to repeated failures", client_ip)
        return False, "Your account has been locked due to excessive failed attempts. Please contact Administrator.", None

    # Check password
    if not verify_password(password, user['password_hash']):
        # Increment failed attempts
        failed_query = "UPDATE LOGIN SET failed_attempts = failed_attempts + 1 WHERE username = %s"
        db.execute_query(failed_query, (username,), commit=True)
        
        attempts = user.get('failed_attempts', 0) + 1
        remaining = max(0, Config.MAX_LOGIN_ATTEMPTS - attempts)

        if attempts >= Config.MAX_LOGIN_ATTEMPTS:
            db.execute_query("UPDATE LOGIN SET account_status = 'Locked' WHERE username = %s", (username,), commit=True)
            _log_audit(user.get('user_id'), username, "ACCOUNT_LOCKED", f"Account locked after {attempts} failed attempts", client_ip)
            return False, "Account locked due to repeated incorrect password attempts. Contact Admin.", None

        _log_audit(user.get('user_id'), username, "LOGIN_FAILED", f"Incorrect password. Attempts left: {remaining}", client_ip)
        return False, f"Invalid username or password. {remaining} attempt(s) remaining.", None

    # Successful login: reset failed attempts and update last_login
    update_query = "UPDATE LOGIN SET last_login = %s, failed_attempts = 0 WHERE username = %s"
    db.execute_query(update_query, (datetime.now(), username), commit=True)

    # Fetch extra profile details based on user_type
    profile = {}
    if user['user_type'] == 'CUSTOMER':
        cust = db.execute_query("SELECT * FROM CUSTOMER WHERE customer_id = %s", (user['user_id'],), fetchone=True)
        if cust:
            profile = cust
    else:
        emp = db.execute_query("SELECT * FROM EMPLOYEE WHERE employee_id = %s", (user['user_id'],), fetchone=True)
        if emp:
            profile = emp

    _log_audit(user['user_id'], username, "LOGIN_SUCCESS", f"User logged in successfully as {user['role']}", client_ip)

    return True, "Login successful.", {
        'login_id': user['login_id'],
        'user_id': user['user_id'],
        'user_type': user['user_type'],
        'username': user['username'],
        'role': user['role'],
        'name': profile.get('name', username),
        'kyc_status': profile.get('kyc_status', 'Verified') if user['user_type'] == 'CUSTOMER' else 'Verified',
        'branch_id': profile.get('branch_id', 1)
    }

def quick_demo_login(role_name: str, client_ip: str = "127.0.0.1"):
    """
    Authenticates one of the 5 seeded demo accounts directly for examination convenience.
    Validates against the actual database and creates a real session.
    """
    demo_accounts = {
        'CUSTOMER': 'rajesh_kumar',
        'TELLER': 'teller_suresh',
        'MANAGER': 'manager_priya',
        'ADMIN': 'admin_vikram',
        'AUDITOR': 'auditor_anita'
    }
    username = demo_accounts.get(role_name.upper())
    if not username:
        return False, "Invalid demo role selected.", None

    query = "SELECT * FROM LOGIN WHERE username = %s"
    user = db.execute_query(query, (username,), fetchone=True)
    if not user:
        return False, f"Demo account '{username}' not found in database.", None

    # Reset attempts & update login time
    db.execute_query("UPDATE LOGIN SET last_login = %s, failed_attempts = 0 WHERE username = %s", (datetime.now(), username), commit=True)

    profile = {}
    if user['user_type'] == 'CUSTOMER':
        cust = db.execute_query("SELECT * FROM CUSTOMER WHERE customer_id = %s", (user['user_id'],), fetchone=True)
        if cust:
            profile = cust
    else:
        emp = db.execute_query("SELECT * FROM EMPLOYEE WHERE employee_id = %s", (user['user_id'],), fetchone=True)
        if emp:
            profile = emp

    _log_audit(user['user_id'], username, "QUICK_DEMO_LOGIN", f"Quick demo login for {role_name}", client_ip)

    return True, f"Demo login as {role_name} successful.", {
        'login_id': user['login_id'],
        'user_id': user['user_id'],
        'user_type': user['user_type'],
        'username': user['username'],
        'role': user['role'],
        'name': profile.get('name', username),
        'kyc_status': profile.get('kyc_status', 'Verified') if user['user_type'] == 'CUSTOMER' else 'Verified',
        'branch_id': profile.get('branch_id', 1)
    }

def _log_audit(user_id, username, action, remarks, ip_address="127.0.0.1"):
    try:
        query = """
            INSERT INTO AUDIT_LOG (user_id, username, action, remarks, ip_address)
            VALUES (%s, %s, %s, %s, %s)
        """
        db.execute_query(query, (user_id, username, action, remarks, ip_address), commit=True)
    except Exception:
        pass

# ==============================================================================
# RBAC DECORATORS
# ==============================================================================
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for('auth.login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

def role_required(*allowed_roles):
    """Restricts access to specified user roles (e.g. 'CUSTOMER', 'Teller', 'Manager', 'Admin', 'Auditor')."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user' not in session:
                flash("Authentication required.", "warning")
                return redirect(url_for('auth.login'))
            user_role = session['user'].get('role')
            # Normalize casing for check
            allowed_normalized = [r.lower() for r in allowed_roles]
            if user_role.lower() not in allowed_normalized:
                flash("Access denied: You do not have permission to view this resource.", "danger")
                return redirect(url_for('auth.role_dashboard'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def auditor_readonly(f):
    """
    Enforces read-only permissions for Auditor on the backend.
    Auditors are strictly prohibited from performing POST, PUT, DELETE operations.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = session.get('user', {})
        if user.get('role', '').lower() == 'auditor' and request.method in ('POST', 'PUT', 'DELETE'):
            abort(403, description="Auditors are strictly prohibited from modifying or creating banking records.")
        return f(*args, **kwargs)
    return decorated_function
