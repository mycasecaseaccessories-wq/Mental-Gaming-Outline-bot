import os
import sys
import tempfile
import unittest

os.environ.setdefault("ENCRYPTION_KEY", "ci-only-not-a-production-secret")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bot"))

import database as db


class DeviceRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        db.DB_PATH = os.path.join(self.temp_dir.name, "test.db")
        db.init_db()
        self.server_id = db.add_server(
            "Test VPN", "https://127.0.0.1:1234/secret", "test-cert-fingerprint"
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_device_limit_snapshot_and_atomic_slot_reservations(self):
        package_id = db.create_package("Three Device Plan", 30, 9000, self.server_id, 20, "MMK", 3)
        package = db.get_package(package_id)
        self.assertEqual(package["device_limit"], 3)

        order_id = db.create_purchase_order(54321, "Device Customer", package)
        order = db.get_purchase_order(order_id)
        self.assertEqual(order["device_limit"], 3)

        first_key_id = db.add_key_record(self.server_id, "outline-key-1", "Device 1")
        db.add_customer_device(order_id, 54321, "iPhone", self.server_id, "outline-key-1", first_key_id)
        second_key_id = db.add_key_record(self.server_id, "outline-key-2", "Device 2")
        db.add_customer_device(order_id, 54321, "Laptop", self.server_id, "outline-key-2", second_key_id)
        self.assertEqual(db.count_active_customer_devices(order_id, 54321), 2)

        reservation = db.reserve_customer_device(order_id, 54321, "Tablet", self.server_id, 3)
        self.assertIsNotNone(reservation)
        # A pending reservation consumes the final slot immediately.
        self.assertIsNone(db.reserve_customer_device(order_id, 54321, "Extra Phone", self.server_id, 3))
        self.assertTrue(db.complete_customer_device_reservation(
            reservation, self.server_id, "outline-key-3", 999
        ))
        self.assertEqual(db.count_active_customer_devices(order_id, 54321), 3)
        self.assertIsNone(db.reserve_customer_device(order_id, 54321, "Fourth", self.server_id, 3))

        devices = db.get_customer_devices(order_id, 54321)
        self.assertEqual([d["device_name"] for d in devices], ["iPhone", "Laptop", "Tablet"])
        db.mark_customer_device_revoked(int(devices[0]["id"]))
        self.assertEqual(db.count_active_customer_devices(order_id, 54321), 2)


if __name__ == "__main__":
    unittest.main()
