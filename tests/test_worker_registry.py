import tempfile
import unittest
from pathlib import Path
from core.worker_registry import WorkerError, WorkerRegistry


class WorkerRegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.tmp.name) / "workers.json")
        self.admin = "admin-secret-value-1234"
        self.token = "worker-token-value-1234567890"

    def tearDown(self):
        self.tmp.cleanup()

    def test_register_heartbeat_and_public_hides_secret(self):
        reg = WorkerRegistry(self.path, admin_token=self.admin)
        w = reg.register("fishstick", "Jubilant Fishstick", ["python", "git"],
                         {"os": "Linux", "arch": "x86_64"}, self.token, self.admin, now=10)
        self.assertEqual(w["status"], "registered")
        self.assertNotIn("auth_fingerprint", w)
        w2 = reg.heartbeat("fishstick", self.token, now=20)
        self.assertEqual(w2["status"], "active")
        self.assertEqual(len(reg.available(now=20)), 1)
        self.assertEqual(len(reg.available(now=200)), 0)

    def test_wrong_token_denied(self):
        reg = WorkerRegistry(self.path, admin_token=self.admin)
        reg.register("w1", "Worker", ["python"], {"os": "Linux"}, self.token, self.admin)
        with self.assertRaises(WorkerError):
            reg.heartbeat("w1", "wrong-token-000000000")
        with self.assertRaises(WorkerError):
            WorkerRegistry(self.path, admin_token=self.admin).register(
                "w2", "Worker2", ["git"], {"os": "Linux"}, self.token, "wrong-admin")

    def test_revoke_and_persistence(self):
        reg = WorkerRegistry(self.path, admin_token=self.admin)
        reg.register("w1", "Worker", ["python"], {"os": "Linux"}, self.token, self.admin)
        reg.heartbeat("w1", self.token)
        reg.set_status("w1", "revoked", self.admin)
        reloaded = WorkerRegistry(self.path, admin_token=self.admin)
        self.assertEqual(reloaded.public("w1")["status"], "revoked")
        with self.assertRaises(WorkerError):
            reloaded.heartbeat("w1", self.token)


if __name__ == "__main__":
    unittest.main()
