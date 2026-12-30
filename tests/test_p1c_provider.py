"""Production crypto provider abstraction tests; hard vector runs on hosted CI."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hive_app import crypto_provider  # noqa: E402


class CryptoProviderTests(unittest.TestCase):
    def test_provider_info_honest_label(self):
        info = crypto_provider.provider_info()
        self.assertIn("provider", info)
        if info["production_candidate"]:
            self.assertFalse(info["prototype"])
            self.assertEqual(info["provider"], "cryptography-ed25519")
        else:
            self.assertTrue(info["prototype"])
            self.assertEqual(info["provider"], "pure-python-p256-prototype")

    def test_provider_sign_verify_roundtrip(self):
        k = crypto_provider.generate_keypair()
        sig = crypto_provider.sign(k, "worker-challenge")
        self.assertTrue(crypto_provider.verify(k["public_key"], "worker-challenge", sig))
        self.assertFalse(crypto_provider.verify(k["public_key"], "other-message", sig))

    @unittest.skipIf(crypto_provider.provider_info()["prototype"],
                     "cryptography Ed25519 not installed on this runtime (hosted CI installs it)")
    def test_rfc8032_vector_with_established_library(self):
        v = crypto_provider.RFC8032_VECTOR_1
        keys = {"private_key": v["private_key"], "algorithm": "Ed25519"}
        sig = crypto_provider.sign(keys, v["message"])
        self.assertEqual(sig["signature"], v["signature"])
        self.assertTrue(crypto_provider.verify(v["public_key"], v["message"],
                                               {"algorithm": "Ed25519", "signature": sig["signature"]}))


if __name__ == "__main__":
    unittest.main()
