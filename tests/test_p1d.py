"""HM-F030 signed dispatch enforcement and provider qualification tests."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hive_app import crypto, mesh  # noqa: E402


class SignedDispatchTests(unittest.TestCase):
    def test_crypto_worker_token_dispatch_rejected_signed_allowed(self):
        keys = crypto.generate_keypair()
        reg = mesh.WorkerRegistry()
        reg.register("w-crypto", "legacy-secret", ["job"], public_key=keys["public_key"])
        sched = mesh.MeshScheduler(reg)
        # legacy token must not authenticate a crypto identity
        denied = sched.dispatch("t1", "job", "w-crypto", "legacy-secret")
        self.assertFalse(denied["ok"])
        self.assertEqual(denied["error"], "unauthenticated_worker")
        ch = reg.issue_challenge("w-crypto")
        sig = crypto.sign(keys["private_key"], ch["challenge"])
        out = sched.dispatch_signed("t1", "job", "w-crypto", ch["nonce"], sig)
        self.assertTrue(out["ok"], out)
        # completion also requires signed proof, not legacy token
        bad = sched.complete("t1", "w-crypto", "legacy-secret", {"v": 1})
        self.assertFalse(bad["ok"])
        ch2 = reg.issue_challenge("w-crypto")
        sig2 = crypto.sign(keys["private_key"], ch2["challenge"])
        done = sched.complete_signed("t1", "w-crypto", ch2["nonce"], sig2, {"v": 2})
        self.assertTrue(done["ok"], done)
        self.assertEqual(done["result"], {"v": 2})

    def test_signed_dispatch_rejects_replayed_and_wrong_worker(self):
        k1 = crypto.generate_keypair()
        k2 = crypto.generate_keypair()
        reg = mesh.WorkerRegistry()
        reg.register("w1", "x", ["job"], public_key=k1["public_key"])
        reg.register("w2", "y", ["job"], public_key=k2["public_key"])
        sched = mesh.MeshScheduler(reg)
        ch = reg.issue_challenge("w1")
        sig = crypto.sign(k1["private_key"], ch["challenge"])
        self.assertTrue(sched.dispatch_signed("t1", "job", "w1", ch["nonce"], sig)["ok"])
        replay = sched.dispatch_signed("t2", "job", "w1", ch["nonce"], sig)
        self.assertFalse(replay["ok"])
        self.assertEqual(replay["detail"], "replayed_nonce")
        ch2 = reg.issue_challenge("w1")
        sig2 = crypto.sign(k1["private_key"], ch2["challenge"])
        wrong = sched.dispatch_signed("t3", "job", "w2", ch2["nonce"], sig2)
        self.assertFalse(wrong["ok"])
        self.assertEqual(wrong["detail"], "worker_mismatch")

    def test_legacy_worker_without_crypto_state_still_works(self):
        reg = mesh.WorkerRegistry()
        reg.register("legacy", "tok", ["job"])
        sched = mesh.MeshScheduler(reg)
        self.assertTrue(sched.dispatch("t1", "job", "legacy", "tok")["ok"])


if __name__ == "__main__":
    unittest.main()
