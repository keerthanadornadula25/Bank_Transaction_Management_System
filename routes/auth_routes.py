"""
Bank Transaction Management System (BTMS)
Authentication and Public Routes (routes/auth_routes.py)
Handles public landing, about, services, contact pages, login/logout,
registration, and 1-click Quick Demo Role Login for examination.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from services.auth_service import authenticate_user, quick_demo_login, login_required
from services.account_service import register_customer
from database.db import is_standby

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/')
def home():
    """Professional Landing Page."""
    return render_template('index.html', is_standby=is_standby())

@auth_bp.route('/about')
def about():
    """About Page explaining BTMS background and SE project rationale."""
    return render_template('about.html')

@auth_bp.route('/services')
def services():
    """Services Page highlighting core banking capabilities."""
    return render_template('services.html')

@auth_bp.route('/contact', methods=['GET', 'POST'])
def contact():
    """Demonstration Contact Page."""
    if request.method == 'POST':
        name = request.form.get('name')
        flash(f"Thank you, {name}! Your demonstration feedback has been logged successfully.", "success")
        return redirect(url_for('auth.contact'))
    return render_template('contact.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """
    Login page with standard username/password authentication
    and QUICK DEMO LOGIN buttons for the 5 roles.
    """
    if 'user' in session:
        return redirect(url_for('auth.role_dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        client_ip = request.remote_addr or "127.0.0.1"

        if not username or not password:
            flash("Please enter both username and password.", "danger")
            return render_template('login.html', is_standby=is_standby())

        success, msg, user_data = authenticate_user(username, password, client_ip)
        if success:
            session.clear()
            session['user'] = user_data
            flash(f"Welcome back, {user_data['name']}!", "success")
            return redirect(url_for('auth.role_dashboard'))
        else:
            flash(msg, "danger")

    return render_template('login.html', is_standby=is_standby())

@auth_bp.route('/quick-login/<role_name>', methods=['GET', 'POST'])
def quick_demo(role_name):
    """
    Instantly authenticates as one of the 5 seeded roles using the database.
    Designed specifically for smooth college examination and presentation.
    """
    client_ip = request.remote_addr or "127.0.0.1"
    success, msg, user_data = quick_demo_login(role_name, client_ip)

    if success:
        session.clear()
        session['user'] = user_data
        flash(f"Quick Demo: Authenticated as {user_data['role']} ({user_data['name']})", "info")
        return redirect(url_for('auth.role_dashboard'))
    else:
        flash(msg, "danger")
        return redirect(url_for('auth.login'))

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Customer self-registration with default Pending KYC."""
    if 'user' in session:
        return redirect(url_for('auth.role_dashboard'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        dob = request.form.get('dob', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        address = request.form.get('address', '').strip()
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        # Basic form validations
        if not all([name, dob, phone, email, address, username, password]):
            flash("All fields are required.", "danger")
            return render_template('register.html')

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template('register.html')

        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "danger")
            return render_template('register.html')

        client_ip = request.remote_addr or "127.0.0.1"
        success, msg = register_customer(name, dob, phone, email, address, username, password, client_ip)
        if success:
            flash(msg, "success")
            return redirect(url_for('auth.login'))
        else:
            flash(msg, "danger")

    return render_template('register.html')

@auth_bp.route('/logout')
def logout():
    """Logs out user and clears session."""
    session.clear()
    flash("You have been logged out successfully.", "info")
    return redirect(url_for('auth.login'))

@auth_bp.route('/dashboard')
@login_required
def role_dashboard():
    """Redirects authenticated user to their role-specific dashboard."""
    role = session['user'].get('role', '').upper()
    if role == 'CUSTOMER':
        return redirect(url_for('customer.dashboard'))
    elif role == 'TELLER':
        return redirect(url_for('teller.dashboard'))
    elif role == 'MANAGER':
        return redirect(url_for('manager.dashboard'))
    elif role == 'ADMIN':
        return redirect(url_for('admin.dashboard'))
    elif role == 'AUDITOR':
        return redirect(url_for('auditor.dashboard'))
    else:
        flash("Unknown user role.", "danger")
        return redirect(url_for('auth.login'))
