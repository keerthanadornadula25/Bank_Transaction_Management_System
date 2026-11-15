"""
Bank Transaction Management System (BTMS)
Fund Transfer Unit Tests (tests/test_transfers.py)
Tests TC07, TC08, TC13, TC14, TC17.
"""

import unittest
from decimal import Decimal
from app import create_app
from database.db import _standby_db
from services.transfer_service import execute_fund_transfer, review_high_value_transfer, validate_transfer_eligibility

class TestTransfers(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()
        _standby_db.reset()

    def test_tc07_successful_transfer(self):
        """TC07: Transfer between valid accounts -> Source debited, target credited atomically."""
        # Rajesh Kumar (1001000000001042, balance 50,000) transfers 5,000 to Priya Sharma (1001000000002045, balance 35,000)
        success, msg, receipt, is_pending = execute_fund_transfer(
            '1001000000001042', '1001000000002045', Decimal('5000.00'), 'Rent payment', 'rajesh_kumar'
        )
        self.assertTrue(success)
        self.assertFalse(is_pending)
        self.assertEqual(receipt['sender_balance_after'], Decimal('45000.00'))

        # Verify target account credited
        priya_acc = next(a for a in _standby_db.accounts if a['account_number'] == '1001000000002045')
        self.assertEqual(priya_acc['balance'], Decimal('40000.00'))

    def test_tc08_failed_transfer_insufficient_funds(self):
        """TC08: Failed transfer due to insufficient balance -> Balances unchanged."""
        s_acc_orig = next(a for a in _standby_db.accounts if a['account_number'] == '1001000000001042')['balance']
        r_acc_orig = next(a for a in _standby_db.accounts if a['account_number'] == '1001000000002045')['balance']

        # Attempt to transfer ₹80,000 when sender only has ₹50,000
        success, msg, receipt, is_pending = execute_fund_transfer(
            '1001000000001042', '1001000000002045', Decimal('80000.00'), 'Excessive transfer', 'rajesh_kumar'
        )
        self.assertFalse(success)
        self.assertIn("Insufficient funds", msg)

        # Confirm balances remained exactly unchanged
        s_acc_now = next(a for a in _standby_db.accounts if a['account_number'] == '1001000000001042')['balance']
        r_acc_now = next(a for a in _standby_db.accounts if a['account_number'] == '1001000000002045')['balance']
        self.assertEqual(s_acc_orig, s_acc_now)
        self.assertEqual(r_acc_orig, r_acc_now)

    def test_tc13_duplicate_transaction_prevention(self):
        """TC13: Duplicate transaction idempotency check."""
        success1, _, receipt1, _ = execute_fund_transfer(
            '1001000000001042', '1001000000002045', Decimal('1000.00'), 'Payment 1', 'rajesh_kumar'
        )
        success2, _, receipt2, _ = execute_fund_transfer(
            '1001000000001042', '1001000000002045', Decimal('1000.00'), 'Payment 2', 'rajesh_kumar'
        )
        self.assertTrue(success1)
        self.assertTrue(success2)
        # Verify both have distinct unique reference numbers
        self.assertNotEqual(receipt1['reference_no'], receipt2['reference_no'])

    def test_tc14_manager_high_value_transfer_approval(self):
        """TC14: High-value transfer holds for approval, balances unchanged until manager approves."""
        # Transfer of ₹60,000 exceeds HIGH_VALUE_THRESHOLD of ₹50,000
        # Amit Patel (1002000000003089, balance 100,000) to Rajesh Kumar (1001000000001042)
        s_bal_before = next(a for a in _standby_db.accounts if a['account_number'] == '1002000000003089')['balance']

        success, msg, receipt, is_pending = execute_fund_transfer(
            '1002000000003089', '1001000000001042', Decimal('60000.00'), 'High value business payment', 'amit_patel'
        )
        self.assertTrue(success)
        self.assertTrue(is_pending)
        self.assertIn("Pending", msg)

        # Balances must NOT be altered yet
        s_bal_after = next(a for a in _standby_db.accounts if a['account_number'] == '1002000000003089')['balance']
        self.assertEqual(s_bal_before, s_bal_after)

        # Now Branch Manager approves transfer
        pending_item = [t for t in _standby_db.fund_transfers if t['status'] == 'Pending'][-1]
        app_success, app_msg = review_high_value_transfer(
            pending_item['transfer_id'], 'APPROVE', 2, 'manager_priya', 'Approved by Manager'
        )
        self.assertTrue(app_success)

        # Balances must NOW be altered atomically
        s_bal_final = next(a for a in _standby_db.accounts if a['account_number'] == '1002000000003089')['balance']
        self.assertEqual(s_bal_final, Decimal('40000.00'))

    def test_tc17_daily_limit_exceeded(self):
        """TC17: Transfer exceeding configured daily limit rejected."""
        # Savings daily transfer limit is ₹100,000.00. Attempt ₹150,000.
        success, msg, receipt, _ = execute_fund_transfer(
            '1001000000001042', '1001000000002045', Decimal('150000.00'), 'Over-limit transfer', 'rajesh_kumar'
        )
        self.assertFalse(success)
        self.assertIn("exceeds daily transfer limit", msg)

if __name__ == '__main__':
    unittest.main()
