import sqlite3
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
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


    def register_one(self):
        reg = WorkerRegistry(self.path, self.admin)
        reg.register("w", "Worker", ["git"], {"os": "Linux"}, self.token, self.admin, now=1)
        return reg

    def test_concurrent_writers_and_reopen(self):
        reg = WorkerRegistry(self.path)
        barrier = Barrier(6)

        def add(i):
            barrier.wait(timeout=10)
            other = WorkerRegistry(self.path, self.admin)
            other.register(str(i), "Worker", ["git"], {"os": "Linux"},
                           self.token, self.admin, now=1)
            other.heartbeat(str(i), self.token, now=2)

        with ThreadPoolExecutor(max_workers=6) as pool:
            list(pool.map(add, range(6)))
        self.assertEqual(len(reg.available(now=3)), 6)
        self.assertEqual(len(WorkerRegistry(self.path).list_public()), 6)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM worker_events").fetchone()[0], 12)
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")

    def test_fresh_reads_transitions_and_audit(self):
        reg = self.register_one()
        observer = WorkerRegistry(self.path)
        with self.assertRaises(WorkerError):
            reg.set_status("w", "active", self.admin, now=2)
        reg.heartbeat("w", self.token, now=2)
        self.assertEqual(len(observer.available(now=2, required_capabilities=["git"])), 1)
        self.assertFalse(observer.available(now=2, required_capabilities=["python"]))
        reg.set_status("w", "draining", self.admin, now=3)
        reg.heartbeat("w", self.token, now=4)
        self.assertFalse(observer.available(now=4))
        reg.set_status("w", "suspended", self.admin, now=5)
        with self.assertRaises(WorkerError):
            reg.heartbeat("w", self.token, now=6)
        reg.set_status("w", "registered", self.admin, now=7)
        self.assertFalse(observer.available(now=7))
        reg.heartbeat("w", self.token, now=8)
        reg.set_status("w", "revoked", self.admin, now=9)
        self.assertEqual(observer.public("w")["revoked_at"], 9)
        for status in ("registered", "active", "suspended", "draining"):
            with self.assertRaises(WorkerError):
                reg.set_status("w", status, self.admin, now=10)
        with closing(sqlite3.connect(self.path)) as db:
            events = db.execute("SELECT status FROM worker_events ORDER BY event_id")
            self.assertEqual([r[0] for r in events], ["registered", "active", "draining",
                             "draining", "suspended", "registered", "active", "revoked"])
            dump = "\n".join(db.iterdump())
            self.assertNotIn(self.token, dump)
            self.assertNotIn(self.admin, dump)

    def test_failed_audit_rolls_back_heartbeat(self):
        reg = self.register_one()
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("""CREATE TRIGGER fail_event BEFORE INSERT ON worker_events
                          BEGIN SELECT RAISE(ABORT,'audit unavailable'); END""")
        with self.assertRaises(WorkerError):
            reg.heartbeat("w", self.token, now=2)
        self.assertEqual(WorkerRegistry(self.path).public("w")["status"], "registered")

    def test_legacy_data_and_invalid_schema_preserved(self):
        legacy = b'{"schema":"hive.worker-registry/v1","workers":{}}'
        Path(self.path).write_bytes(legacy)
        with self.assertRaises(WorkerError):
            WorkerRegistry(self.path)
        self.assertEqual(Path(self.path).read_bytes(), legacy)
        Path(self.path).unlink()
        reg = self.register_one()
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("PRAGMA user_version=99")
        with self.assertRaises(WorkerError):
            reg.list_public()
        with self.assertRaises(WorkerError):
            WorkerRegistry(self.path)

    def test_clock_and_snapshot_isolation(self):
        reg = self.register_one()
        result = reg.heartbeat("w", self.token, now=5)
        result["environment"]["os"] = "changed"
        self.assertEqual(reg.public("w")["environment"]["os"], "Linux")
        self.assertFalse(reg.available(now=4))
        self.assertFalse(reg.available(now=8, ttl_seconds=2))
        self.assertTrue(reg.available(now=7, ttl_seconds=2))
        with self.assertRaises(WorkerError):
            reg.heartbeat("w", self.token, now=4)
        for bad in (True, -1, "5", float("inf"), float("nan")):
            with self.assertRaises(WorkerError):
                reg.available(now=5, ttl_seconds=bad)
            with self.assertRaises(WorkerError):
                reg.heartbeat("w", self.token, now=bad)


if __name__ == "__main__":
    unittest.main()
