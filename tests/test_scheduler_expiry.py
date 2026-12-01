import os
import sys
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

os.environ.setdefault("ENCRYPTION_KEY", "ci-only-not-a-production-secret")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bot"))

import scheduler


class SchedulerExpiryTests(unittest.TestCase):
    def setUp(self):
        self.row = {
            "server_id": 1,
            "key_id": "expired-key-1",
            "name": "Test Customer",
            "api_url": "https://127.0.0.1:1234/secret",
            "cert_sha256": "test-cert",
            "server_name": "Test Outline",
            "customer_tg_id": 12345,
            "expiry_date": (datetime.utcnow() - timedelta(minutes=5)).isoformat(),
            "auto_renew_days": 30,
            "warning_sent": 0,
            "data_limit_gb": None,
        }

    def test_expired_key_is_deleted_even_if_legacy_auto_renew_is_set(self):
        with patch.object(scheduler.db, "get_all_tracked_keys", return_value=[self.row]), \
             patch.object(scheduler.oc, "delete_key", return_value=True) as delete_key, \
             patch.object(scheduler.db, "delete_key_record_by_vpn_id") as delete_record, \
             patch.object(scheduler, "_notify_customer"), \
             patch.object(scheduler, "_log_action"):
            scheduler._check_keys()

        delete_key.assert_called_once_with(
            self.row["api_url"], self.row["cert_sha256"], self.row["key_id"]
        )
        delete_record.assert_called_once_with(
            self.row["server_id"], self.row["key_id"]
        )

    def test_failed_expiry_delete_keeps_record_for_retry(self):
        with patch.object(scheduler.db, "get_all_tracked_keys", return_value=[self.row]), \
             patch.object(scheduler.oc, "delete_key", return_value=False) as delete_key, \
             patch.object(scheduler.db, "delete_key_record_by_vpn_id") as delete_record, \
             patch.object(scheduler, "_notify_customer"), \
             patch.object(scheduler, "_log_action"):
            scheduler._check_keys()
            scheduler._check_keys()

        self.assertEqual(delete_key.call_count, 2)
        delete_record.assert_not_called()


if __name__ == "__main__":
    unittest.main()
