"""Signed request binding tests (worker/tenant/operation/task/digest/policy)."""
from __future__ import annotations

import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hive_app import crypto_provider, trust  # noqa: E402


class SignedRequestBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keys = crypto_provider.generate_keypair()

    def _make(self, **over):
        kw = dict(actor="agent-1", worker_id="w1", tenant="tenant-a", operation="task.dispatch",
                  task_id="t1", payload={"x": 1}, policy_version="policy/v1", nonce="n1")
        kw.update(over)
        return trust.create_signed_request(self.keys, **kw)

    def test_valid_binding_and_replay(self):
        env = self._make()
        nonces = set()
        expected = {"worker_id": "w1", "tenant": "tenant-a", "operation": "task.dispatch", "task_id": "t1"}
        r = trust.verify_request(env, self.keys["public_key"], expected=expected, use_nonces=nonces)
        self.assertTrue(r["ok"], r)
        replay = trust.verify_request(env, self.keys["public_key"], expected=expected, use_nonces=nonces)
        self.assertEqual(replay["reason"], "replayed_nonce")

    def test_binding_mismatches_rejected(self):
        env = self._make()
        for field, value in (("tenant", "tenant-b"), ("worker_id", "w2"),
                             ("operation", "task.complete"), ("task_id", "t2")):
            r = trust.verify_request(env, self.keys["public_key"], expected={field: value})
            self.assertFalse(r["ok"], field)
            self.assertEqual(r["reason"], "binding_mismatch_" + field)

    def test_payload_tamper_expiry_and_wrong_key(self):
        env = self._make()
        tampered = dict(env, payload={"x": 2})
        self.assertEqual(trust.verify_request(tampered, self.keys["public_key"])["reason"],
                         "payload_digest_mismatch")
        expired = dict(env, expires_at=time.time() - 1)
        self.assertEqual(trust.verify_request(expired, self.keys["public_key"])["reason"], "expired")
        other = crypto_provider.generate_keypair()
        self.assertEqual(trust.verify_request(env, other["public_key"])["reason"], "invalid_signature")
        forged = dict(env)
        forged["tenant"] = "tenant-b"
        self.assertEqual(trust.verify_request(forged, self.keys["public_key"])["reason"],
                         "invalid_signature")

    def test_policy_version_is_bound(self):
        env = self._make(ttl_seconds=60)
        r = trust.verify_request(env, self.keys["public_key"], expected={"policy_version": "policy/v2"})
        self.assertEqual(r["reason"], "binding_mismatch_policy_version")


if __name__ == "__main__":
    unittest.main()
