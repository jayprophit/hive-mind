import tempfile, unittest
from pathlib import Path
from core.publication_integrity import *
class PublicationIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(); self.root = Path(self.td.name)
        (self.root / "a.py").write_bytes(b"print('ok')\n")
    def tearDown(self): self.td.cleanup()
    def test_manifest_verify_and_tamper(self):
        m = build_manifest([self.root/"a.py"], commit_sha="abc", metadata={"repo":"r"})
        self.assertTrue(verify_manifest(m, root=self.root)["ok"])
        (self.root/"a.py").write_bytes(b"tampered")
        self.assertFalse(verify_manifest(m, root=self.root)["ok"])
    def test_byte_and_size_verification(self):
        raw = b"hello"; h = sha256_bytes(raw)
        self.assertTrue(verify_remote_source(h, raw, expected_size=5))
        with self.assertRaises(PublicationIntegrityError): verify_remote_source(h, b"hellp")
        with self.assertRaises(PublicationIntegrityError): verify_remote_source(h, raw, expected_size=4)
    def test_invalid_manifest_rejected(self):
        with self.assertRaises(PublicationIntegrityError): verify_manifest({"schema":"bad"})
    def test_missing_file_fails_closed(self):
        m = build_manifest([self.root/"a.py"]); (self.root/"a.py").unlink()
        r = verify_manifest(m, root=self.root); self.assertFalse(r["ok"]); self.assertEqual(r["files"][0]["error"], "missing")
    def test_manifest_hashes_real_sha256(self):
        e = make_entry(self.root/"a.py", commit_sha="deadbeef")
        self.assertEqual(e["sha256"], sha256_file(self.root/"a.py")); self.assertEqual(e["commit_sha"], "deadbeef")
if __name__ == "__main__": unittest.main()
