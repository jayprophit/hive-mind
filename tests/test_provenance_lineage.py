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


if __name__ == "__main__":
    unittest.main()
