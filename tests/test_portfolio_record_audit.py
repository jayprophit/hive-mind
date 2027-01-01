"""Offline work-record audit regressions against the published synthetic fixture."""
import copy
import importlib.util
import tempfile
import unittest
from pathlib import Path
from scripts.portfolio_record_audit import AuditError, audit, read_record

FIXTURE = Path(__file__).resolve().parents[1] / "docs/PORTFOLIO-WORK-RECORD.example.json"

@unittest.skipUnless(importlib.util.find_spec("jsonschema"),
                     "optional jsonschema qualification dependency missing")
class RecordAuditTests(unittest.TestCase):
    def setUp(self):
        self.record = read_record(FIXTURE)

    def test_preserves_failure_and_retry(self):
        report = audit([self.record])
        self.assertEqual(report["outcomes"], {"fail": 1, "pass": 1})
        self.assertEqual(report["synthetic_records"], 1)
        self.assertEqual(report["synthetic_outcomes"], {"fail": 1, "pass": 1})
        self.assertEqual(report["non_synthetic_outcomes"], {})
        self.assertFalse(report["qualification_claimed"])

    def test_reported_ci_is_separate_from_native_qualification(self):
        self.record["attempts"]["example-002"]["mode"] = "reported_ci"
        report = audit([self.record])
        self.assertEqual(report["modes"], {"reported_ci": 1, "synthetic": 1})
        self.assertFalse(report["qualification_claimed"])

    def test_identical_replay_counted_once(self):
        report = audit([self.record, copy.deepcopy(self.record)])
        self.assertEqual(report["records"], 1)
        self.assertEqual(report["attempts"], 2)
        self.assertEqual(report["identical_replays"], 1)

    def test_conflicting_snapshot(self):
        other = copy.deepcopy(self.record)
        other["remaining"].append("other snapshot")
        with self.assertRaisesRegex(AuditError, "conflicting snapshots"):
            audit([self.record, other])

    def test_duplicate_scope(self):
        other = copy.deepcopy(self.record)
        other["work_id"] = "OTHER-ID"
        other["repository"] = other["repository"].upper()
        with self.assertRaisesRegex(AuditError, "duplicate repository"):
            audit([self.record, other])

    def test_distinct_scope(self):
        other = copy.deepcopy(self.record)
        other["work_id"] = "OTHER-ID"
        other["scope_id"] = "other-scope"
        self.assertEqual(audit([self.record, other])["records"], 2)

    def test_missing_evidence(self):
        self.record["attempts"]["example-002"]["evidence_refs"] = []
        with self.assertRaisesRegex(AuditError, "schema"):
            audit([self.record])

    def test_missing_retry_parent(self):
        self.record["attempts"]["example-002"]["supersedes"] = "missing"
        with self.assertRaisesRegex(AuditError, "missing attempt"):
            audit([self.record])

    def test_retry_cycle(self):
        self.record["attempts"]["example-001"]["supersedes"] = "example-002"
        with self.assertRaisesRegex(AuditError, "retry cycle"):
            audit([self.record])

    def test_synthetic_cannot_be_accepted(self):
        self.record["review_state"] = "accepted"
        with self.assertRaisesRegex(AuditError, "schema"):
            audit([self.record])

    def test_duplicate_json_key(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "record.json"
            path.write_text('{"a":1,"a":2}', encoding="utf-8")
            with self.assertRaisesRegex(AuditError, "duplicate JSON key"):
                read_record(path)

    def test_nonfinite_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "record.json"
            path.write_text('{"a":NaN}', encoding="utf-8")
            with self.assertRaisesRegex(AuditError, "non-finite"):
                read_record(path)

    def test_report_deterministic(self):
        other = copy.deepcopy(self.record)
        other["work_id"] = "OTHER-ID"
        other["scope_id"] = "other-scope"
        self.assertEqual(audit([self.record, other]), audit([other, self.record]))

if __name__ == "__main__":
    unittest.main()
