import tempfile, unittest
from pathlib import Path
from core.publication_integrity import *
class PublicationIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(); self.root = Path(self.td.name)
        (self.root/"pkg").mkdir(); (self.root/"pkg"/"a.py").write_bytes(b"print('ok')\n")
    def tearDown(self): self.td.cleanup()
    def test_relative_manifest_and_tamper(self):
        m = build_manifest(["pkg/a.py"], root=self.root, commit_sha="a"*40)
        self.assertTrue(verify_manifest(m, root=self.root)["ok"])
        (self.root/"pkg"/"a.py").write_bytes(b"tampered")
        self.assertFalse(verify_manifest(m, root=self.root)["ok"])
    def test_absolute_parent_duplicate_and_symlink_rejected(self):
        with self.assertRaises(PublicationIntegrityError): make_entry(str(self.root/"pkg"/"a.py"), root=self.root)
        with self.assertRaises(PublicationIntegrityError): make_entry("../escape", root=self.root)
        with self.assertRaises(PublicationIntegrityError): build_manifest(["pkg/a.py","pkg/a.py"], root=self.root)
        link = self.root/"link.py"; link.symlink_to(self.root/"pkg"/"a.py")
        with self.assertRaises(PublicationIntegrityError): make_entry("link.py", root=self.root)
    def test_malformed_manifest_and_version_rejected(self):
        with self.assertRaises(PublicationIntegrityError): verify_manifest({"schema":"bad"})
        with self.assertRaises(PublicationIntegrityError): verify_manifest({"schema":SCHEMA,"version":2,"files":[]})
        with self.assertRaises(PublicationIntegrityError): verify_manifest({"schema":SCHEMA,"version":1,"files":[{"path":"pkg/a.py"}]})
    def test_commit_binding(self):
        m = build_manifest(["pkg/a.py"], root=self.root, commit_sha="b"*40)
        self.assertEqual(m["files"][0]["commit_sha"], "b"*40)
        with self.assertRaises(PublicationIntegrityError): build_manifest(["pkg/a.py"], root=self.root, commit_sha="short")
    def test_manifest_signature_provenance(self):
        m = build_manifest(["pkg/a.py"], root=self.root)
        sig = sign_manifest(m, b"secret-key")
        self.assertTrue(verify_manifest_signature(m, b"secret-key", sig))
        with self.assertRaises(PublicationIntegrityError): verify_manifest_signature(m, b"wrong", sig)
    def test_remote_byte_and_size_checks(self):
        raw=b"hello"; h=sha256_bytes(raw)
        self.assertTrue(verify_remote_source(h, raw, expected_size=5))
        with self.assertRaises(PublicationIntegrityError): verify_remote_source(h, b"hellp")
        with self.assertRaises(PublicationIntegrityError): verify_remote_source(h, raw, expected_size=4)
    def test_missing_file_fails_closed(self):
        m=build_manifest(["pkg/a.py"], root=self.root); (self.root/"pkg"/"a.py").unlink()
        r=verify_manifest(m, root=self.root); self.assertFalse(r["ok"]); self.assertFalse(r["files"][0]["ok"])
if __name__=="__main__": unittest.main()
