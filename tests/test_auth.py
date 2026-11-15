"""
Bank Transaction Management System (BTMS)
Authentication & Authorization Unit Tests (tests/test_auth.py)
Tests TC01, TC02, TC03, TC10, TC15.
"""

import unittest
from decimal import Decimal
from app import create_app
from database import db
from database.db import _standby_db

class TestAuthAndSecurity(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()
        _standby_db.reset()

    def test_tc01_valid_login(self):
        """TC01: Enter valid username and password -> Login successful."""
        response = self.client.post('/login', data={
            'username': 'rajesh_kumar',
            'password': 'Customer@123'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Welcome back", response.data)
        with self.client.session_transaction() as sess:
            self.assertIn('user', sess)
            self.assertEqual(sess['user']['username'], 'rajesh_kumar')
            self.assertEqual(sess['user']['role'], 'CUSTOMER')

    def test_tc02_invalid_password(self):
        """TC02: Enter invalid password -> Error message displayed."""
        response = self.client.post('/login', data={
            'username': 'rajesh_kumar',
            'password': 'WrongPassword999'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Invalid username or password", response.data)

    def test_tc03_customer_registration(self):
        """TC03: Create new customer bank account -> Registered with Pending KYC."""
        response = self.client.post('/register', data={
            'name': 'Sunil Gavaskar',
            'dob': '1970-07-10',
            'phone': '9988776655',
            'email': 'sunil.g@email.com',
            'address': 'Marine Drive, Mumbai',
            'username': 'sunil_g',
            'password': 'SunilPassword@123',
            'confirm_password': 'SunilPassword@123'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Registration successful", response.data)

    def test_tc10_unauthorized_admin_access(self):
        """TC10: Unauthorized customer access to admin panel -> Access denied."""
        # Login as customer first
        self.client.post('/login', data={
            'username': 'rajesh_kumar',
            'password': 'Customer@123'
        }, follow_redirects=True)

        # Attempt to access admin dashboard
        response = self.client.get('/admin/dashboard', follow_redirects=True)
        self.assertIn(b"Access denied", response.data)

    def test_tc15_auditor_read_only_restriction(self):
        """TC15: Auditor read-only restriction -> Modifying operations blocked."""
        # Login as auditor
        self.client.post('/login', data={
            'username': 'auditor_anita',
            'password': 'Auditor@123'
        }, follow_redirects=True)

        # Auditor can view dashboard
        dash_res = self.client.get('/auditor/dashboard')
        self.assertEqual(dash_res.status_code, 200)

        # Auditor cannot execute deposit (POST) -> 403 Forbidden
        post_res = self.client.post('/deposit', data={
            'account_number': '1001000000001042',
            'amount': '1000.00',
            'description': 'Attempted modification by auditor'
        })
        self.assertEqual(post_res.status_code, 403)

if __name__ == '__main__':
    unittest.main()
