import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bot"))
import paramiko
import ssh_client


class SSHHostKeyPolicyTests(unittest.TestCase):
    def test_unknown_hosts_are_rejected_and_configured_known_hosts_are_loaded(self):
        with tempfile.NamedTemporaryFile() as known_hosts:
            with patch.dict(os.environ, {"SSH_KNOWN_HOSTS_FILE": known_hosts.name}):
                with patch("ssh_client.paramiko.SSHClient") as ssh_client_mock:
                    client = ssh_client_mock.return_value
                    ssh_client._make_client("vpn.example", 22, "root", "password", None)
                    client.load_system_host_keys.assert_called_once_with()
                    client.load_host_keys.assert_called_once_with(known_hosts.name)
                    policy = client.set_missing_host_key_policy.call_args.args[0]
                    self.assertIsInstance(policy, paramiko.RejectPolicy)


if __name__ == "__main__":
    unittest.main()
