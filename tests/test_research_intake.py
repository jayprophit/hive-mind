import hashlib
import unittest

from core.research_intake import ResearchIntake, IntakeError


def sample(**kw):
    base = dict(id="RI-001", title="Durable workflow event history", source_type="docs",
                source_ref="https://example.invalid/temporal", retrieved_at="2027-01-01",
                reliability="medium", license_review="reference only",
                summary="Event-sourced workflow history", mechanism="retain attempt history",
                decision="experiment", impact=5, effort=3, risk=2)
    base.update(kw)
    return base


class ResearchIntakeTests(unittest.TestCase):
    def setUp(self):
        self.r = ResearchIntake([sample()])

    def test_valid_entry_and_lookup(self):
        self.assertEqual(self.r.get("RI-001")["id"], "RI-001")
        self.assertEqual(self.r.validate(), {"valid": True, "entries": 1})

    def test_invalid_source_type_rejected(self):
        with self.assertRaises(IntakeError):
            self.r.add(sample(id="RI-002", source_type="rumour"))

    def test_duplicate_id_rejected(self):
        with self.assertRaises(IntakeError):
            self.r.add(sample())

    def test_required_fields(self):
        e = sample(id="RI-003"); del e["source_ref"]
        with self.assertRaises(IntakeError):
            self.r.add(e)

    def test_rights_review_required(self):
        for st in ("patent", "open_source", "vendor_claim"):
            with self.assertRaises(IntakeError):
                self.r.add(sample(id="RI-X"+st, source_type=st, license_review=""))

    def test_unverified_narrative_not_adopted(self):
        with self.assertRaises(IntakeError):
            self.r.add(sample(id="RI-004", source_type="unverified_narrative", decision="adopt_pattern"))

    def test_fiction_reference_only_allowed(self):
        self.r.add(sample(id="RI-005", source_type="fiction", decision="reference_only",
                          title="JARVIS-style status UI"))
        self.assertEqual(self.r.get("RI-005")["decision"], "reference_only")

    def test_verified_fact_only_for_standards_papers_docs(self):
        with self.assertRaises(IntakeError):
            self.r.add(sample(id="RI-006", source_type="fiction", verified_fact=True))
        self.r.add(sample(id="RI-007", source_type="standard", verified_fact=True))

    def test_scoring_bounds_and_determinism(self):
        self.assertEqual(self.r.score("RI-001"), 2.0)
        self.r.add(sample(id="RI-008", impact=9))
        with self.assertRaises(IntakeError):
            self.r.score("RI-008")

    def test_deterministic_serialisation(self):
        a = ResearchIntake([sample()]).serialise()
        b = ResearchIntake([sample()]).serialise()
        self.assertEqual(a, b)
        self.assertEqual(hashlib.sha256(a.encode()).hexdigest(), hashlib.sha256(b.encode()).hexdigest())


if __name__ == "__main__":
    unittest.main()
