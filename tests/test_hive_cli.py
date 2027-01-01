import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "scripts" / "hive.py"


def run_cli(*args):
    return subprocess.run([sys.executable, str(CLI), *args], capture_output=True,
                          text=True, timeout=30, cwd=str(ROOT))


class HiveCliTests(unittest.TestCase):
    def test_inventory_json(self):
        r = run_cli("inventory", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertIn("os", data)
        self.assertIn("tools", data)

    def test_plan_does_not_install(self):
        r = run_cli("plan", "--profile", "core", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertFalse(data["executed"])
        self.assertEqual(data["plan"]["profile"], "core")

    def test_preflight_denies_without_required_worker(self):
        r = run_cli("preflight", "--require-worker", "--json")
        self.assertEqual(r.returncode, 1)
        data = json.loads(r.stdout)
        self.assertFalse(data["allowed"])

    def test_scan_reports_files_and_tests(self):
        r = run_cli("scan", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertGreater(data["files"], 0)
        self.assertGreater(data["test_files"], 0)

    def test_workers_empty_and_invalid_registry(self):
        with tempfile.TemporaryDirectory() as td:
            path = str(Path(td) / "workers.json")
            r = run_cli("workers", "--registry", path, "--json")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout)["workers"], [])
            Path(path).write_text("{bad json", encoding="utf-8")
            r2 = run_cli("workers", "--registry", path, "--json")
            self.assertEqual(r2.returncode, 1)

    def test_evidence_hashes_json_files(self):
        with tempfile.TemporaryDirectory() as td:
            Path(td, "ci.json").write_text('{"ok": true}\n', encoding="utf-8")
            r = run_cli("evidence", "--dir", td, "--json")
            self.assertEqual(r.returncode, 0, r.stderr)
            recs = json.loads(r.stdout)["records"]
            self.assertEqual(recs[0]["path"], "ci.json")
            self.assertTrue(recs[0]["json_valid"])
            self.assertEqual(len(recs[0]["sha256"]), 64)


if __name__ == "__main__":
    unittest.main()
