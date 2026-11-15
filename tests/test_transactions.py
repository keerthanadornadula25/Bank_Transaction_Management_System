"""
Bank Transaction Management System (BTMS)
Deposit, Withdrawal & Statement Unit Tests (tests/test_transactions.py)
Tests TC04, TC05, TC06, TC09, TC11, TC12, TC16.
"""

import unittest
from decimal import Decimal
from app import create_app
from database.db import _standby_db
from services.transaction_service import process_deposit, process_withdrawal
from services.account_service import calculate_balance_formula

class TestTransactions(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()
        _standby_db.reset()

    def test_tc04_successful_deposit(self):
        """TC04: Process cash deposit of ₹5,000 -> Balance increases by ₹5,000."""
        # Initial balance of Rajesh Kumar is ₹50,000
        success, msg, receipt = process_deposit('1001000000001042', Decimal('5000.00'), 'Demo deposit', 'teller_suresh')
        self.assertTrue(success)
        self.assertEqual(receipt['balance_after'], Decimal('55000.00'))
        self.assertEqual(receipt['amount'], Decimal('5000.00'))

    def test_tc05_successful_withdrawal(self):
        """TC05: Withdrawal within balance -> Balance updated, receipt generated."""
        success, msg, receipt = process_withdrawal('1001000000001042', Decimal('2000.00'), 'Demo withdrawal', 'rajesh_kumar')
        self.assertTrue(success)
        self.assertEqual(receipt['balance_after'], Decimal('48000.00'))

    def test_tc06_withdrawal_exceeding_balance(self):
        """TC06: Withdrawal exceeding balance -> Rejected with insufficient funds error."""
        # Attempt withdrawal of ₹90,000 when balance is ₹50,000
        success, msg, receipt = process_withdrawal('1001000000001042', Decimal('90000.00'), 'Excessive withdrawal', 'rajesh_kumar')
        self.assertFalse(success)
        self.assertIn("Insufficient funds", msg)
        self.assertIsNone(receipt)

    def test_tc09_statement_generation(self):
        """TC09: Download mini-statement -> Accurate balance and history displayed."""
        info = calculate_balance_formula(1) # Rajesh Kumar's account ID 1
        self.assertIsNotNone(info)
        self.assertTrue(info['is_matching'])
        self.assertEqual(info['calculated_balance'], Decimal('50000.00'))

    def test_tc11_pending_kyc_restriction(self):
        """TC11: Pending KYC customer cannot perform deposit or withdrawal."""
        # Account 1002000000004012 belongs to Sneha Reddy whose KYC is Pending
        success, msg, receipt = process_deposit('1002000000004012', Decimal('1000.00'), 'Deposit test', 'sneha_reddy')
        self.assertFalse(success)
        self.assertIn("KYC verification is pending", msg)

    def test_tc12_frozen_account_restriction(self):
        """TC12: Frozen account cannot perform transactions."""
        # Account 1001000000005099 belongs to Vikram Singh and is Frozen
        success, msg, receipt = process_withdrawal('1001000000005099', Decimal('1000.00'), 'Withdrawal test', 'vikram_singh')
        self.assertFalse(success)
        self.assertIn("Frozen", msg)

    def test_tc16_invalid_account_number(self):
        """TC16: Non-existent account number rejected."""
        success, msg, receipt = process_deposit('9999999999999999', Decimal('500.00'), 'Invalid acc test', 'teller_suresh')
        self.assertFalse(success)
        self.assertIn("does not exist", msg)

if __name__ == '__main__':
    unittest.main()
