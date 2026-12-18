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

    def test_customer_can_cancel_before_receipt_but_not_after_submission(self):
        cancellable = payments.create_order(456, 8, "7 Days", 1000, "MMK", 7, None, 2)
        self.assertTrue(payments.set_method(cancellable, "WavePay"))
        self.assertTrue(payments.cancel_order(cancellable, 456))

        submitted = payments.create_order(456, 8, "7 Days", 1000, "MMK", 7, None, 2)
        self.assertTrue(payments.set_method(submitted, "WavePay"))
        self.assertTrue(payments.submit_receipt(submitted, proof_text="REF-456"))
        self.assertFalse(payments.cancel_order(submitted, 456))

    def test_only_supported_methods_are_accepted(self):
        order_id = payments.create_order(789, 9, "1 Month", 3000, "MMK", 30, None, 2)
        self.assertFalse(payments.set_method(order_id, "Unknown Wallet"))
        self.assertTrue(payments.set_method(order_id, "AYA Pay"))

    def test_payment_accounts_default_disabled_and_admin_configurable(self):
        methods = payments.list_payment_methods()
        self.assertEqual({row["method"] for row in methods},
                         {"KBZPay", "WavePay", "AYA Pay", "Manual Payment"})
        self.assertTrue(all(not row["is_active"] for row in methods))
        self.assertIsNone(payments.toggle_payment_method("KBZPay"))
        self.assertTrue(payments.save_payment_method("KBZPay", "Shop Name", "09-123456789", "Use KBZPay"))
        self.assertTrue(payments.set_payment_qr("KBZPay", "telegram-file-id"))
        self.assertTrue(payments.toggle_payment_method("KBZPay"))
        active = payments.list_payment_methods(active_only=True)
        self.assertEqual(len(active), 1)
        self.assertEqual(active[0]["account_name"], "Shop Name")
        self.assertEqual(active[0]["qr_file_id"], "telegram-file-id")
        self.assertFalse(payments.toggle_payment_method("KBZPay") is None)
        self.assertEqual(len(payments.list_payment_methods(active_only=True)), 0)


if __name__ == "__main__":
    unittest.main()
