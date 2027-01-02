import tempfile, unittest
from pathlib import Path
from core.authority_policy import AuthorityError, TrustedPolicy
from core.authority_store import AuthorityStore, AuthorityStoreError

KEY = b"test-owner-key-0123456789abcdef"

class AuthorityStoreTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.policy = TrustedPolicy(KEY)
        self.store = AuthorityStore(str(Path(self.td.name) / "authority.sqlite3"))

    def tearDown(self):
        self.store.close(); self.td.cleanup()

    def _auth(self, nonce=None):
        a = self.policy.issue(repository="r", task_id="T1", operations=["build"],
                              worker_id="w1", expires_at=200, now=10)
        if nonce is not None:
            a["payload"]["nonce"] = nonce
            import hashlib, hmac, json
            blob = json.dumps(a["payload"], sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
            a["signature"] = hmac.new(KEY, blob, hashlib.sha256).hexdigest()
        return a

    def test_single_use_consume_blocks_replay(self):
        a = self._auth()
        v = self.store.consume(a, policy=self.policy, repository="r", task_id="T1",
                               operation="build", worker_id="w1", now=20)
        self.assertEqual(v["task_id"], "T1")
        with self.assertRaises(AuthorityStoreError):
            self.store.consume(a, policy=self.policy, repository="r", task_id="T1",
                               operation="build", worker_id="w1", now=21)

    def test_revoked_authority_denied(self):
        a = self._auth()
        self.store.revoke(a["payload"]["nonce"], "owner revoked", now=15)
        with self.assertRaises(AuthorityStoreError):
            self.store.consume(a, policy=self.policy, repository="r", task_id="T1",
                               operation="build", worker_id="w1", now=20)

    def test_invalid_signature_rejected_without_consuming(self):
        a = self._auth(); a["signature"] = "00" * 32
        with self.assertRaises(AuthorityError):
            self.store.consume(a, policy=self.policy, repository="r", task_id="T1",
                               operation="build", worker_id="w1", now=20)
        self.assertIsNone(self.store.status(a["payload"]["nonce"]))

    def test_binding_mismatch_rejected(self):
        a = self._auth()
        with self.assertRaises(AuthorityError):
            self.store.consume(a, policy=self.policy, repository="r", task_id="T2",
                               operation="build", worker_id="w1", now=20)

if __name__ == "__main__":
    unittest.main()
