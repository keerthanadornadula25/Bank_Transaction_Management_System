"""
Bank Transaction Management System (BTMS)
Main Application Entry Point (app.py)
"""

import os
from decimal import Decimal
from datetime import datetime
from flask import Flask, render_template

from config import Config
from database import db
from database.db import is_standby

# Import Blueprints
from routes.auth_routes import auth_bp
from routes.customer_routes import customer_bp
from routes.account_routes import account_bp
from routes.transaction_routes import transaction_bp
from routes.transfer_routes import transfer_bp
from routes.teller_routes import teller_bp
from routes.manager_routes import manager_bp
from routes.admin_routes import admin_bp
from routes.auditor_routes import auditor_bp

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Register Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(account_bp)
    app.register_blueprint(transaction_bp)
    app.register_blueprint(transfer_bp)
    app.register_blueprint(teller_bp)
    app.register_blueprint(manager_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(auditor_bp)

    # Template Filters for Banking & Indian Rupee (₹)
    @app.template_filter('inr')
    def inr_filter(value):
        """Formats Decimal/float as Indian Rupee (₹xx,xxx.xx)."""
        try:
            d = Decimal(str(value))
            return f"₹{d:,.2f}"
        except Exception:
            return f"₹{value}"

    @app.template_filter('datetime_in')
    def datetime_in_filter(value):
        """Formats datetime in Indian format (DD/MM/YYYY hh:mm A)."""
        if isinstance(value, str):
            try:
                dt = datetime.fromisoformat(value)
                return dt.strftime("%d-%m-%Y %I:%M %p")
            except Exception:
                return value
        elif isinstance(value, datetime):
            return value.strftime("%d-%m-%Y %I:%M %p")
        return str(value)

    @app.template_filter('mask_acc')
    def mask_acc_filter(value):
        """Masks 16-digit account number as XXXX-1042."""
        s = str(value)
        if len(s) >= 4:
            return f"XXXX-{s[-4:]}"
        return s

    # Context Processors
    @app.context_processor
    def inject_globals():
        return {
            'is_standby': is_standby(),
            'current_year': datetime.now().year,
            'high_value_threshold': Config.HIGH_VALUE_THRESHOLD
        }

    # Error Handlers
    @app.errorhandler(403)
    def forbidden(e):
        return render_template('error.html', code=403, title="Forbidden Access", message=str(e.description if hasattr(e, 'description') else "You do not have permission to access this resource.")), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template('error.html', code=404, title="Page Not Found", message="The page or resource you requested could not be located on the server."), 404

    @app.errorhandler(500)
    def internal_error(e):
        return render_template('error.html', code=500, title="Internal Server Error", message="A banking system error occurred. Please contact the administrator."), 500

    return app

app = create_app()

if __name__ == '__main__':
    print("==================================================================")
    print("BANK TRANSACTION MANAGEMENT SYSTEM (BTMS) STARTED")
    print(f"Server URL: http://127.0.0.1:{Config.PORT}")
    print(f"Database Engine: {'In-Memory Standby (Offline Mode)' if is_standby() else 'Live MySQL InnoDB'}")
    print("Quick Demo Logins available on http://127.0.0.1:5000/login")
    print("==================================================================")
    app.run(host='0.0.0.0', port=Config.PORT, debug=Config.DEBUG)
