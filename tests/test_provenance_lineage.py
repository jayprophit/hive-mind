import json
import unittest
from core.provenance_lineage import ProvenanceRegistry, LineageError


def rec(**kw):
    base = dict(id="PRV-001", requirement_id="REQ-001", work_package_id="WP-RI-0003",
                repository="jayprophit/hive-mind", commit="abc123",
                evidence_kind="test", evidence_ref="tests/test_x.py",
                evidence_digest="sha256:abc", status="tested")
    base.update(kw)
    return base


class ProvenanceTests(unittest.TestCase):
    def test_append_and_chain(self):
        r = ProvenanceRegistry([rec()])
        d = r.append(rec(id="PRV-002", status="published", evidence_kind="commit",
                         evidence_ref="def456", evidence_digest=""))
        self.assertEqual(len(d), 64)
        self.assertEqual(r.verify_chain()["records"], 2)

    def test_missing_fields_rejected(self):
        with self.assertRaises(LineageError):
            ProvenanceRegistry([rec(commit="")])

    def test_invalid_status_rejected(self):
        with self.assertRaises(LineageError):
            ProvenanceRegistry([rec(status="bogus")])

    def test_test_evidence_requires_digest(self):
        with self.assertRaises(LineageError):
            ProvenanceRegistry([rec(evidence_digest="")])

    def test_independent_acceptance_requires_acceptor(self):
        with self.assertRaises(LineageError):
            ProvenanceRegistry([rec(status="independently_accepted", evidence_kind="acceptance")])
        ProvenanceRegistry([rec(status="independently_accepted", evidence_kind="acceptance", acceptor="independent-reviewer")])

    def test_duplicate_id_rejected(self):
        r = ProvenanceRegistry([rec()])
        with self.assertRaises(LineageError):
            r.append(rec())

    def test_unknown_id_rejected(self):
        with self.assertRaises(LineageError):
            ProvenanceRegistry().get("PRV-X")

    def test_lineage_filter_and_preserves_history(self):
        r = ProvenanceRegistry([rec(status="implemented", evidence_kind="commit", evidence_digest="")])
        r.append(rec(id="PRV-002", status="blocked", evidence_kind="test", evidence_ref="retry-log"))
        r.append(rec(id="PRV-003", evidence_digest="sha256:def"))
        self.assertEqual(len(r.lineage_for("REQ-001")), 3)

    def test_deterministic_serialisation(self):
        a = ProvenanceRegistry([rec()]).serialise()
        b = ProvenanceRegistry([rec()]).serialise()
        self.assertEqual(a, b)

    def test_tamper_detection(self):
        r = ProvenanceRegistry([rec()])
        r._records["PRV-001"]["commit"] = "tampered"
        with self.assertRaises(LineageError):
            r.verify_chain()

    def test_saved_records_round_trip_with_failed_attempt(self):
        original = ProvenanceRegistry([rec(status="failed"), rec(id="PRV-002")])
        saved = original.serialise()
        restored = ProvenanceRegistry(json.loads(saved)["records"])
        self.assertEqual(restored.serialise(), saved)
        self.assertEqual(restored.verify_chain(), original.verify_chain())
        self.assertEqual(restored.get("PRV-001")["status"], "failed")

    def test_import_checks_fields_before_append(self):
        registry = ProvenanceRegistry([rec()])
        saved = registry.get("PRV-001")
        for field in ("commit", "digest", "previous_digest"):
            with self.subTest(field=field), self.assertRaises(LineageError):
                ProvenanceRegistry([dict(saved, **{field: "changed"})])
        for field in ("digest", "previous_digest"):
            with self.assertRaises(LineageError):
                ProvenanceRegistry([{k: v for k, v in saved.items() if k != field}])

    def test_nested_metadata_is_isolated(self):
        source = rec(metadata={"attempts": [1]})
        registry = ProvenanceRegistry([source])
        for obj in (source, registry.get("PRV-001"), registry.lineage_for("REQ-001")[0]):
            obj["metadata"]["attempts"].append(2)
        self.assertEqual(registry.get("PRV-001")["metadata"]["attempts"], [1])
        registry.verify_chain()

    def test_pinned_head_detects_truncation(self):
        registry = ProvenanceRegistry([rec(), rec(id="PRV-002")])
        head = registry.verify_chain()["head"]
        prefix = ProvenanceRegistry([registry.get("PRV-001")])
        with self.assertRaises(LineageError):
            prefix.verify_chain(expected_head=head)

    def test_corrupt_index_or_digest_fails_closed(self):
        for field in ("digest", "id"):
            registry = ProvenanceRegistry([rec()])
            registry._records["PRV-001"][field] = "changed"
            with self.assertRaises(LineageError):
                registry.serialise()
        registry._records.clear()
        with self.assertRaises(LineageError):
            registry.verify_chain()

    def test_blank_claims_rejected(self):
        for change in (dict(commit=" "), dict(evidence_digest="  "),
                       dict(status="independently_accepted", acceptor="  ")):
            with self.assertRaises(LineageError):
                ProvenanceRegistry([rec(**change)])


if __name__ == "__main__":
    unittest.main()
