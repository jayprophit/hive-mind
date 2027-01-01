import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hive_app.governance import PolicyEngine
from hive_app.intake_gate import IntakeGate
from hive_app.intake_plan import seed_plan


class IntakeGateTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "review.db"
        self.policy = PolicyEngine()
        self.token = "local-test-owner-only"
        self.policy.register_identity("owner", self.token)
        self.package = next(p for p in seed_plan()["packages"]
                            if p["origin_signal"] == "RI-0006")
        self.key = self.package["work_package_id"]
        self.cap = "intake.review:P0:" + self.key
        self.policy.grant("owner", self.cap)
        self.gate = IntakeGate(self.path, self.policy, "owner")

    def test_missing_approval_then_restart_and_review(self):
        failed = self.gate.review(self.key, "P0", owner_token=self.token)
        self.assertEqual(failed["result"], "blocked")
        gate = IntakeGate(self.path, self.policy, "owner")
        result = gate.review(self.key, "P0", owner_token=self.token, approved=True)
        self.assertEqual(result["result"], "awaiting_independent_review")
        self.assertFalse(result["accepted"] or result["dispatch_enabled"])
        history = gate.history(self.key)
        self.assertEqual([r["result"] for r in history], ["blocked", result["result"]])
        self.assertIn("owner_approval_required", history[0]["reasons"])
        self.assertEqual(history[0]["digest"], result["proposal_sha256"])
        self.assertNotIn(self.token, json.dumps([history, self.policy.audit_log]))
        self.assertEqual(seed_plan()["packages"][0]["verification_status"], "not_started")

    def test_p1_requires_separate_grant_and_explicit_boolean(self):
        for approval in (True, "true", 1):
            self.assertEqual(self.gate.review(self.key, "P1", owner_token=self.token,
                                             approved=approval)["result"], "blocked")
        self.policy.grant("owner", "intake.review:P1:" + self.key)
        for approval in (False, "true", 1, True):
            result = self.gate.review(self.key, "P1", owner_token=self.token, approved=approval)
            self.assertEqual(result["result"] == "awaiting_independent_review", approval is True)

    def test_wrong_identity_revocation_and_disabled_auth(self):
        self.policy.register_identity("worker", "worker-token")
        for token in (None, "worker-token"):
            result = self.gate.review(self.key, "P0", approved=True, owner_token=token)
            self.assertIn("unauthenticated", result["reasons"])
        self.policy.revoke("owner", self.cap)
        result = self.gate.review(self.key, "P0", approved=True, owner_token=self.token)
        self.assertIn("revoked", result["reasons"])
        self.policy.require_auth = False
        result = self.gate.review(self.key, "P0", approved=True, owner_token=self.token)
        self.assertIn("authentication_disabled", result["reasons"])

    def test_held_unknown_ungranted_and_unsupported(self):
        for key, priority in (("WP-RI-0007", "P0"), ("WP-RI-0008", "P0"),
                              ("unknown", "P1"), ("WP-RI-0003", "P0"), (self.key, "P2")):
            result = self.gate.review(key, priority, approved=True, owner_token=self.token)
            self.assertEqual(result["result"], "blocked")

    def test_failed_audit_write_stops_review(self):
        with patch("hive_app.intake_gate.sqlite3.connect", side_effect=sqlite3.OperationalError):
            with self.assertRaises(sqlite3.OperationalError):
                self.gate.review(self.key, "P0", approved=True, owner_token=self.token)
