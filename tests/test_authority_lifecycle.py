import sqlite3, tempfile, time, unittest
from pathlib import Path
from core.authority_policy import AuthorityError, TrustedPolicy
from core.authority_store import AuthorityStore, AuthorityStoreError
from core.trusted_preflight import authorised_preflight
from core.dependency_registry import SOFTWARE

KEY = b"test-owner-key-0123456789abcdef"
INV = {"available_storage_bytes": 10**9, "total_storage_bytes": 2*10**9,
       "tools": {k: True for k in SOFTWARE}, "os": "Linux", "architecture": "x86_64"}

class AuthorityLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.path = str(Path(self.td.name) / "authority.sqlite3")
        self.policy = TrustedPolicy(KEY)
        self.store = AuthorityStore(self.path)

    def tearDown(self):
        self.store.close(); self.td.cleanup()

    def _auth(self, expires=200, now=10):
        return self.policy.issue(repository="jayprophit/hive-mind", task_id="T1", operations=["build"],
                                 worker_id="fishstick", expires_at=expires, now=now)

    def test_persistence_across_store_restart(self):
        a = self._auth()
        self.store.consume(a, policy=self.policy, repository="jayprophit/hive-mind", task_id="T1",
                           operation="build", worker_id="fishstick", now=20)
        self.store.close()
        reopened = AuthorityStore(self.path)
        try:
            self.assertEqual(reopened.status(a["payload"]["nonce"])["status"], "used")
            with self.assertRaises(AuthorityStoreError):
                reopened.consume(a, policy=self.policy, repository="jayprophit/hive-mind", task_id="T1",
                                 operation="build", worker_id="fishstick", now=21)
        finally:
            reopened.close(); self.store = AuthorityStore(self.path)

    def test_expired_authority_rejected_and_not_stored(self):
        a = self._auth(expires=100)
        with self.assertRaises(AuthorityError):
            self.store.consume(a, policy=self.policy, repository="jayprophit/hive-mind", task_id="T1",
                               operation="build", worker_id="fishstick", now=100)
        self.assertIsNone(self.store.status(a["payload"]["nonce"]))

    def test_revoke_after_consumption_keeps_both_timestamps(self):
        a = self._auth()
        self.store.consume(a, policy=self.policy, repository="jayprophit/hive-mind", task_id="T1",
                           operation="build", worker_id="fishstick", now=20)
        self.store.revoke(a["payload"]["nonce"], "incident", now=30)
        s = self.store.status(a["payload"]["nonce"])
        self.assertEqual(s["consumed_at"], 20)
        self.assertEqual(s["revoked_at"], 30)
        self.assertEqual(s["status"], "revoked")

    def test_purge_expired_removes_only_terminal_old_rows(self):
        a = self._auth(); self.store.consume(a, policy=self.policy, repository="jayprophit/hive-mind", task_id="T1",
                                             operation="build", worker_id="fishstick", now=20)
        b = self._auth(expires=999)
        self.store.consume(b, policy=self.policy, repository="jayprophit/hive-mind", task_id="T1",
                           operation="build", worker_id="fishstick", now=20)
        self.store.revoke(b["payload"]["nonce"], "old", now=30)
        self.assertEqual(self.store.purge_expired(500), 1)
        self.assertIsNone(self.store.status(a["payload"]["nonce"]))

    def test_trusted_preflight_consumes_once_and_rejects_replay(self):
        a = self._auth()
        req = {"profile": "core", "repository": "jayprophit/hive-mind", "task_id": "T1",
               "operation": "build", "worker_id": "fishstick", "require_worker": True,
               "required_capabilities": ["python"], "require_authorisation": True}
        workers = [{"worker_id": "fishstick", "status": "active", "authenticated": True,
                    "capabilities": ["python", "git"], "heartbeat_at": 20,
                    "environment": {"os": "Linux", "arch": "x86_64"}}]
        first = authorised_preflight(req, dict(INV), policy=self.policy, authority=a,
                                     authority_store=self.store, workers=workers, now=20)
        self.assertTrue(first["allowed"]); self.assertTrue(first["execute_allowed"])
        second = authorised_preflight(req, dict(INV), policy=self.policy, authority=a,
                                      authority_store=self.store, workers=workers, now=21)
        self.assertFalse(second["allowed"]); self.assertFalse(second["execute_allowed"])
        self.assertIn("replay", " ".join(second["reasons"]))

    def test_revoked_before_use_survives_retention_and_blocks_consumption(self):
        a = self._auth()
        self.store.revoke(a["payload"]["nonce"], "pre-use block", now=15)
        self.assertEqual(self.store.purge_expired(500), 0)
        s = self.store.status(a["payload"]["nonce"])
        self.assertEqual(s["status"], "revoked")
        self.assertEqual(s["revoked_at"], 15)
        with self.assertRaises(AuthorityStoreError):
            self.store.consume(a, policy=self.policy, repository="jayprophit/hive-mind",
                               task_id="T1", operation="build", worker_id="fishstick", now=20)

    def test_purge_rejects_future_cutoff(self):
        with self.assertRaises(AuthorityStoreError):
            self.store.purge_expired(10**12, now=500)

    def test_repeated_revocation_is_idempotent(self):
        a = self._auth()
        self.store.revoke(a["payload"]["nonce"], "first", now=15)
        r = self.store.revoke(a["payload"]["nonce"], "second", now=50)
        self.assertEqual(r["revoked_at"], 15)
        s = self.store.status(a["payload"]["nonce"])
        self.assertEqual(s["reason"], "first")
        self.assertEqual(s["revoked_at"], 15)

    def test_legacy_zero_expiry_revocation_is_migrated_and_preserved(self):
        legacy_path = str(Path(self.td.name) / "legacy.sqlite3")
        con = sqlite3.connect(legacy_path)
        con.execute("CREATE TABLE authority_nonces(nonce TEXT PRIMARY KEY, status TEXT NOT NULL, task_id TEXT NOT NULL, worker_id TEXT NOT NULL, expires_at REAL NOT NULL, reason TEXT NOT NULL DEFAULT '', consumed_at REAL)")
        con.execute("INSERT INTO authority_nonces(nonce,status,task_id,worker_id,expires_at,reason,consumed_at) VALUES('legacy','revoked','','',0,'legacy block',NULL)")
        con.commit(); con.close()
        legacy = AuthorityStore(legacy_path)
        try:
            cols = {r[1] for r in legacy._db.execute("PRAGMA table_info(authority_nonces)")}
            self.assertIn("revoked_at", cols)
            self.assertEqual(legacy.purge_expired(500), 0)
            st = legacy.status("legacy")
            self.assertEqual(st["status"], "revoked")
            self.assertEqual(st["reason"], "legacy block")
        finally:
            legacy.close()

    def test_init_failure_closes_connection_directly(self):
        from unittest import mock
        class FakeCon:
            def __init__(self): self.closed = False
            def execute(self, *a, **k): raise sqlite3.OperationalError("init failure")
            def close(self): self.closed = True
        fake = FakeCon()
        with mock.patch("core.authority_store.sqlite3.connect", return_value=fake):
            with self.assertRaises(sqlite3.OperationalError):
                AuthorityStore("ignored.sqlite3")
        self.assertTrue(fake.closed)

    def test_concurrent_consumption_allows_only_one_winner(self):
        import threading
        from concurrent.futures import ThreadPoolExecutor
        a = self._auth()
        barrier = threading.Barrier(2)
        def attempt():
            st = AuthorityStore(self.path)
            try:
                barrier.wait(timeout=5)
                st.consume(a, policy=self.policy, repository="jayprophit/hive-mind",
                           task_id="T1", operation="build", worker_id="fishstick", now=20)
                return "ok"
            except AuthorityStoreError:
                return "rejected"
            finally:
                st.close()
        with ThreadPoolExecutor(max_workers=2) as ex:
            results = [f.result(timeout=10) for f in [ex.submit(attempt), ex.submit(attempt)]]
        self.assertEqual(results.count("ok"), 1)
        self.assertEqual(results.count("rejected"), 1)

    def test_missing_persistent_store_is_structured_denial(self):
        a = self._auth()
        req = {"profile": "core", "repository": "jayprophit/hive-mind", "task_id": "T1",
               "operation": "build", "worker_id": "fishstick", "require_worker": False,
               "required_capabilities": [], "require_authorisation": True}
        r = authorised_preflight(req, dict(INV), policy=self.policy, authority=a, now=20)
        self.assertFalse(r["allowed"]); self.assertFalse(r["execute_allowed"])
        self.assertIn("persistent authority store required", " ".join(r["reasons"]))

    def test_reservation_compensated_when_authority_consumption_replays(self):
        from core.authority_policy import ReservationLedger
        a = self._auth()
        self.store.consume(a, policy=self.policy, repository="jayprophit/hive-mind",
                           task_id="T1", operation="build", worker_id="fishstick", now=20)
        ledger = ReservationLedger(str(Path(self.td.name) / "res-comp.sqlite3"))
        req = {"profile": "core", "repository": "jayprophit/hive-mind", "task_id": "T1",
               "operation": "build", "worker_id": "fishstick", "require_worker": False,
               "required_capabilities": [], "require_authorisation": True,
               "reserve": True, "resource_key": "cpu", "capacity": 1,
               "reservation_expires_at": 300}
        r = authorised_preflight(req, dict(INV), policy=self.policy, authority=a,
                                 authority_store=self.store, ledger=ledger, now=21)
        self.assertFalse(r["allowed"]); self.assertFalse(r["execute_allowed"])
        self.assertTrue(r["reservation_released"])
        self.assertEqual(ledger.active("cpu", now=21), [])

    def test_reservation_cleanup_failure_is_surfaced(self):
        class BrokenLedger:
            def reserve(self, *a, **k): return {"ok": True, "reservation_id": "res-7"}
            def release(self, *a, **k): raise sqlite3.OperationalError("release locked")
        a = self._auth()
        self.store.consume(a, policy=self.policy, repository="jayprophit/hive-mind",
                           task_id="T1", operation="build", worker_id="fishstick", now=20)
        req = {"profile": "core", "repository": "jayprophit/hive-mind", "task_id": "T1",
               "operation": "build", "worker_id": "fishstick", "require_worker": False,
               "required_capabilities": [], "require_authorisation": True,
               "reserve": True, "resource_key": "cpu", "capacity": 1,
               "reservation_expires_at": 300}
        r = authorised_preflight(req, dict(INV), policy=self.policy, authority=a,
                                 authority_store=self.store, ledger=BrokenLedger(), now=21)
        self.assertFalse(r["allowed"]); self.assertFalse(r["reservation_released"])
        self.assertIn("reservation cleanup failed", " ".join(r["reasons"]))

    def test_init_failure_does_not_leak_connection(self):
        bad = "/nonexistent-directory-xyz/authority.sqlite3"
        with self.assertRaises(sqlite3.Error):
            AuthorityStore(bad)

if __name__ == "__main__":
    unittest.main()
