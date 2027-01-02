import tempfile, unittest
from pathlib import Path
from core.authority_policy import AuthorityError, ReservationLedger, TrustedPolicy

KEY = b"owner-secret-key-0123456789abcdef"

class AuthorityPolicyTests(unittest.TestCase):
    def test_issue_and_verify_bound_authority(self):
        p = TrustedPolicy(KEY)
        a = p.issue(repository="jayprophit/hive-mind", task_id="T-1", operations=["build", "test"],
                    worker_id="fishstick", expires_at=200, now=10)
        v = p.verify(a, repository="jayprophit/hive-mind", task_id="T-1", operation="test", worker_id="fishstick", now=20)
        self.assertEqual(v["max_cost_gbp"], 0.0)
        for kwargs in ({"worker_id": "other"}, {"operation": "deploy"}, {"task_id": "T-2"}):
            base = dict(repository="jayprophit/hive-mind", task_id="T-1", operation="build", worker_id="fishstick", now=20)
            base.update(kwargs)
            with self.assertRaises(AuthorityError):
                p.verify(a, **base)

    def test_tamper_expiry_and_zero_spend_policy(self):
        p = TrustedPolicy(KEY)
        a = p.issue(repository="r", task_id="t", operations=["build"], worker_id="w", expires_at=100, now=10)
        a["payload"]["expires_at"] = 999
        with self.assertRaises(AuthorityError):
            p.verify(a, repository="r", task_id="t", operation="build", worker_id="w", now=20)
        with self.assertRaises(AuthorityError):
            p.issue(repository="r", task_id="t", operations=["build"], worker_id="w", expires_at=100, now=10, max_cost_gbp=1)
        a2 = p.issue(repository="r", task_id="t", operations=["build"], worker_id="w", expires_at=100, now=10)
        with self.assertRaises(AuthorityError):
            p.verify(a2, repository="r", task_id="t", operation="build", worker_id="w", now=100)

    def test_reservation_capacity_expiry_and_release(self):
        with tempfile.TemporaryDirectory() as td:
            ledger = ReservationLedger(str(Path(td) / "res.sqlite3"))
            r1 = ledger.reserve("t1", "w1", "macos-intel", units=1, capacity=1, expires_at=200, now=10)
            self.assertTrue(r1["ok"])
            r2 = ledger.reserve("t2", "w2", "macos-intel", units=1, capacity=1, expires_at=200, now=11)
            self.assertFalse(r2["ok"])
            self.assertEqual(len(ledger.active("macos-intel", now=20)), 1)
            self.assertTrue(ledger.release(r1["reservation_id"])["ok"])
            r3 = ledger.reserve("t2", "w2", "macos-intel", units=1, capacity=1, expires_at=200, now=12)
            self.assertTrue(r3["ok"])
            self.assertEqual(ledger.expire_stale(now=201), 1)
            self.assertEqual(ledger.active(now=202), [])

    def test_concurrent_transactions_are_serialised(self):
        with tempfile.TemporaryDirectory() as td:
            a = ReservationLedger(str(Path(td) / "res.sqlite3"))
            b = ReservationLedger(str(Path(td) / "res.sqlite3"))
            self.assertTrue(a.reserve("t1", "w1", "gpu", capacity=1, expires_at=100, now=1)["ok"])
            self.assertFalse(b.reserve("t2", "w2", "gpu", capacity=1, expires_at=100, now=2)["ok"])

if __name__ == "__main__":
    unittest.main()
