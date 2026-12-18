import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bot"))
import payment_store as payments


class PaymentOrderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        payments.DB_PATH = os.path.join(self.tmp.name, "test.db")
        payments.init_db()

    def tearDown(self):
        self.tmp.cleanup()

    def test_order_receipt_and_single_review_lifecycle(self):
        order_id = payments.create_order(
            tg_user_id=123, package_id=7, package_name="30 Days",
            amount=5000, currency="MMK", duration_days=30,
            data_limit_gb=50, server_id=2,
        )
        self.assertTrue(payments.set_method(order_id, "KBZPay"))
        self.assertEqual(payments.get_waiting_order(123)["id"], order_id)
        self.assertTrue(payments.submit_receipt(order_id, proof_text="TXN-123"))
        self.assertFalse(payments.submit_receipt(order_id, proof_text="duplicate"))
        self.assertTrue(payments.review_order(order_id, "approved", 999))
        self.assertFalse(payments.review_order(order_id, "rejected", 999))
        self.assertEqual(payments.get_order(order_id)["status"], "approved")

    def test_customer_cannot_cancel_after_receipt_submission(self):
        order_id = payments.create_order(456, 8, "7 Days", 1000, "MMK", 7, None, 2)
        self.assertTrue(payments.set_method(order_id, "WavePay"))
        self.assertFalse(payments.cancel_order(order_id, 456))
        self.assertTrue(payments.submit_receipt(order_id, proof_text="REF-456"))
        self.assertFalse(payments.cancel_order(order_id, 456))

    def test_only_supported_methods_are_accepted(self):
        order_id = payments.create_order(789, 9, "1 Month", 3000, "MMK", 30, None, 2)
        self.assertFalse(payments.set_method(order_id, "Unknown Wallet"))
        self.assertTrue(payments.set_method(order_id, "AYA Pay"))


if __name__ == "__main__":
    unittest.main()
