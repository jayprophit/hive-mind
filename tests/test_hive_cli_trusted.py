import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from core.authority_policy import ReservationLedger, TrustedPolicy
from core.worker_registry import WorkerRegistry

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "scripts" / "hive.py"
KEY = "test-policy-key-0123456789abcdef"
ADMIN = "test-admin-token-0123456789"
WORKER_TOKEN = "worker-token-0123456789abcdef"


def run_cli(args, env=None):
    full_env = os.environ.copy()
    full_env.pop("HIVE_POLICY_KEY", None)
    if env:
        full_env.update(env)
    return subprocess.run([sys.executable, str(CLI), *args], capture_output=True,
                          text=True, timeout=30, cwd=str(ROOT), env=full_env)


class TrustedCliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.workers = str(self.dir / "workers.sqlite3")
        self.ledger = str(self.dir / "reservations.sqlite3")
        self.authority_db = str(self.dir / "authority.sqlite3")
        self.authority = self.dir / "authority.json"
        now = time.time()
        policy = TrustedPolicy(KEY.encode())
        auth = policy.issue(repository="jayprophit/hive-mind", task_id="T1",
                            operations=["build"], worker_id="fishstick",
                            expires_at=now + 3600, now=now)
        self.authority.write_text(json.dumps(auth), encoding="utf-8")
        reg = WorkerRegistry(self.workers, admin_token=ADMIN)
        reg.register("fishstick", "Jubilant Fishstick", ["python", "git"],
                      {"os": "Linux", "arch": "x86_64"}, WORKER_TOKEN, ADMIN, now=now)
        reg.heartbeat("fishstick", WORKER_TOKEN, now=now)
        if hasattr(reg, "close"):
            reg.close()
        self.env = {"HIVE_POLICY_KEY": KEY}

    def tearDown(self):
        self.tmp.cleanup()

    def _args(self, *extra):
        return ["preflight", "--repository", "jayprophit/hive-mind", "--task-id", "T1",
                "--operation", "build", "--worker-id", "fishstick",
                "--authority-file", str(self.authority), "--authority-db", self.authority_db, "--require-authorisation",
                "--require-worker", "--required-capabilities", "python",
                "--workers-registry", self.workers, "--json", *extra]

    def test_valid_signed_authority_with_worker_and_reservation(self):
        expiry = time.time() + 1200
        r = run_cli(self._args("--reservation-db", self.ledger, "--reserve",
                               "--resource-key", "macos-intel", "--capacity",  "1",
                               "--reservation-expires-at", str(expiry)), self.env)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        data = json.loads(r.stdout)
        self.assertTrue(data["allowed"])
        self.assertTrue(data["authority_verified"])
        self.assertTrue(data["execute_allowed"])
        self.assertTrue(data["reservation"]["ok"])

    def test_missing_policy_key_denied(self):
        r = run_cli(self._args())
        self.assertEqual(r.returncode, 1)
        self.assertIn("HIVE_POLICY_KEY", r.stderr)

    def test_malformed_authority_file_denied(self):
        self.authority.write_text("{not json", encoding="utf-8")
        r = run_cli(self._args(), self.env)
        self.assertEqual(r.returncode, 1)

    def test_wrong_worker_authority_denied(self):
        now = time.time()
        bad = TrustedPolicy(KEY.encode()).issue(repository="jayprophit/hive-mind", task_id="T1",
                                                operations=["build"], worker_id="other-worker",
                                                expires_at=now + 3600, now=now)
        self.authority.write_text(json.dumps(bad), encoding="utf-8")
        r = run_cli(self._args(), self.env)
        self.assertEqual(r.returncode, 1)

    def test_reservation_contention_denied(self):
        ledger = ReservationLedger(self.ledger)
        expiry = time.time() + 1200
        first = ledger.reserve("T0", "other", "macos-intel", units=1, capacity=1,
                               expires_at=expiry, now=time.time())
        self.assertTrue(first["ok"])
        r = run_cli(self._args("--reservation-db", self.ledger, "--reserve",
                               "--resource-key", "macos-intel", "--capacity",  "1",
                               "--reservation-expires-at", str(expiry)), self.env)
        self.assertEqual(r.returncode, 1)
        data = json.loads(r.stdout)
        self.assertFalse(data["allowed"])

    def test_read_only_commands_still_work(self):
        for args in (["inventory", "--json"], ["plan", "--profile", "core", "--json"],
                     ["scan", "--json"]):
            r = run_cli(args)
            self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
