import os
from decimal import Decimal
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'btms_secure_secret_key_college_project_2026')
    DEBUG = os.getenv('DEBUG', 'True').lower() in ('true', '1', 't')
    PORT = int(os.getenv('PORT', 5000))

    # MySQL Configuration
    MYSQL_HOST = os.getenv('MYSQL_HOST', 'localhost')
    MYSQL_PORT = int(os.getenv('MYSQL_PORT', 3306))
    MYSQL_USER = os.getenv('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', '')
    MYSQL_DB = os.getenv('MYSQL_DB', 'bank_transaction_management')

    # Banking Business Rules (using Decimal!)
    SAVINGS_DAILY_TRANSFER_LIMIT = Decimal(os.getenv('SAVINGS_DAILY_TRANSFER_LIMIT', '100000.00'))
    CURRENT_DAILY_TRANSFER_LIMIT = Decimal(os.getenv('CURRENT_DAILY_TRANSFER_LIMIT', '500000.00'))
    HIGH_VALUE_THRESHOLD = Decimal(os.getenv('HIGH_VALUE_THRESHOLD', '50000.00'))
    DEFAULT_TRANSFER_FEE = Decimal(os.getenv('DEFAULT_TRANSFER_FEE', '0.00'))
    MIN_SAVINGS_BALANCE = Decimal(os.getenv('MIN_SAVINGS_BALANCE', '1000.00'))
    MIN_CURRENT_BALANCE = Decimal(os.getenv('MIN_CURRENT_BALANCE', '5000.00'))
    MAX_LOGIN_ATTEMPTS = int(os.getenv('MAX_LOGIN_ATTEMPTS', 5))

    # Session settings
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = False  # Set to True for HTTPS in production
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = 3600  # 1 hour
