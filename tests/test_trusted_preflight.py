import tempfile, unittest
from pathlib import Path
from core.authority_policy import ReservationLedger, TrustedPolicy
from core.dependency_registry import SOFTWARE
from core.trusted_preflight import authorised_preflight
from core.authority_store import AuthorityStore

KEY = b"test-owner-key-0123456789abcdef"

def inv():
    return {"os": "Linux", "architecture": "x86_64", "tools": {k: True for k in SOFTWARE},
            "available_storage_bytes": 1024**3, "total_storage_bytes": 4 * 1024**3}

def worker():
    return {"worker_id": "fishstick", "status": "active", "authenticated": True,
            "capabilities": ["python", "git"], "heartbeat_at": 90,
            "environment": {"os": "Linux", "arch": "x86_64"}}

class TrustedPreflightTests(unittest.TestCase):
    def test_denies_without_signed_authority(self):
        p = TrustedPolicy(KEY)
        req = {"profile": "core", "repository": "jayprophit/hive-mind", "task_id": "T1",
               "operation": "build", "worker_id": "fishstick", "require_worker": True,
               "required_capabilities": ["python"]}
        r = authorised_preflight(req, inv(), policy=p, workers=[worker()], now=100)
        self.assertFalse(r["allowed"]); self.assertFalse(r["execute_allowed"])

    def test_verifies_authority_and_reserves(self):
        p = TrustedPolicy(KEY)
        auth = p.issue(repository="jayprophit/hive-mind", task_id="T1", operations=["build"],
                       worker_id="fishstick", expires_at=200, now=10)
        with tempfile.TemporaryDirectory() as td:
            ledger = ReservationLedger(str(Path(td) / "res.sqlite3"))
            req = {"profile": "core", "repository": "jayprophit/hive-mind", "task_id": "T1",
                   "operation": "build", "worker_id": "fishstick", "require_worker": True,
                   "required_capabilities": ["python"], "reserve": True,
                   "resource_key": "macos-intel", "capacity": 1, "reservation_expires_at": 300}
            store = AuthorityStore(str(Path(td) / "authority.sqlite3"))
            try:
                r = authorised_preflight(req, inv(), policy=p, authority=auth, authority_store=store,
                                         ledger=ledger, workers=[worker()], now=100)
                self.assertTrue(r["allowed"]); self.assertTrue(r["execute_allowed"])
                self.assertTrue(r["reservation"]["ok"])
                self.assertEqual(len(ledger.active("macos-intel", now=100)), 1)
                r2 = authorised_preflight(req, inv(), policy=p, authority=auth, authority_store=store,
                                          ledger=ledger, workers=[worker()], now=101)
                self.assertFalse(r2["allowed"]); self.assertFalse(r2["execute_allowed"])
            finally:
                store.close()

    def test_wrong_worker_authority_denied(self):
        p = TrustedPolicy(KEY)
        auth = p.issue(repository="jayprophit/hive-mind", task_id="T1", operations=["build"],
                       worker_id="other", expires_at=200, now=10)
        req = {"repository": "jayprophit/hive-mind", "task_id": "T1", "operation": "build",
               "worker_id": "fishstick", "require_worker": True, "require_authorisation": True}
        with self.assertRaises(Exception):
            authorised_preflight(req, inv(), policy=p, authority=auth, workers=[worker()], now=100)

if __name__ == "__main__":
    unittest.main()
