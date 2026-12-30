"""HM-F030 asymmetric worker identity, persistent challenges and revocation tests."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hive_app import crypto, mesh  # noqa: E402


class CryptoIdentityTests(unittest.TestCase):
    def test_ecdsa_sign_verify_and_tamper(self):
        k = crypto.generate_keypair()
        sig = crypto.sign(k["private_key"], "challenge-1")
        self.assertTrue(crypto.verify(k["public_key"], "challenge-1", sig))
        self.assertFalse(crypto.verify(k["public_key"], "challenge-2", sig))
        bad = dict(sig)
        bad["r"] = "%064x" % ((int(sig["r"], 16) + 1) % crypto.N)
        self.assertFalse(crypto.verify(k["public_key"], "challenge-1", bad))
        self.assertFalse(crypto.verify("00" * 128, "challenge-1", sig))

    def test_persistent_challenge_single_use_revocation(self):
        k = crypto.generate_keypair()
        with tempfile.TemporaryDirectory() as td:
            db = str(Path(td) / "identity.sqlite3")
            reg = mesh.WorkerRegistry(state_db=db)
            reg.register("w1", "legacy-unused", ["job"], public_key=k["public_key"])
            ch = reg.issue_challenge("w1", ttl_seconds=30)
            self.assertTrue(ch["ok"])
            sig = crypto.sign(k["private_key"], ch["challenge"])
            # new registry instance (simulated restart) accepts and burns the nonce
            reg2 = mesh.WorkerRegistry(state_db=db)
            self.assertTrue(reg2.verify_challenge("w1", ch["nonce"], sig)["ok"])
            reg3 = mesh.WorkerRegistry(state_db=db)
            self.assertEqual(reg3.verify_challenge("w1", ch["nonce"], sig)["error"], "replayed_nonce")
            # revoke persisted across restart
            reg3.revoke_identity("w1")
            reg4 = mesh.WorkerRegistry(state_db=db)
            ch2 = reg4.issue_challenge("w1")
            self.assertEqual(ch2["error"], "identity_revoked")

    def test_worker_without_public_key_cannot_challenge(self):
        reg = mesh.WorkerRegistry()
        reg.register("legacy", "token", ["job"])
        res = reg.issue_challenge("legacy")
        self.assertEqual(res["error"], "no_crypto_identity")


if __name__ == "__main__":
    unittest.main()
