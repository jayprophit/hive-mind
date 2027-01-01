import json
import os
import unittest

from core.research_intake import ResearchIntake, IntakeError

SEED = os.path.join(os.path.dirname(os.path.dirname(__file__)), "core", "research_intake_seed.json")


class ResearchSeedTests(unittest.TestCase):
    def setUp(self):
        with open(SEED, encoding="utf-8") as f:
            self.data = json.load(f)
        self.entries = self.data["entries"]

    def test_seed_schema_and_count(self):
        self.assertEqual(self.data["schema"], "hive-mind.research-intake-seed.v1")
        self.assertEqual(len(self.entries), 10)
        self.assertEqual([e["id"] for e in self.entries], sorted(e["id"] for e in self.entries))

    def test_seed_registry_valid_and_deterministic(self):
        reg = ResearchIntake(self.entries)
        self.assertEqual(reg.validate(), {"valid": True, "entries": 10})
        self.assertEqual(ResearchIntake(self.entries).serialise(), reg.serialise())
        self.assertEqual(len(reg.serialise()), len(json.dumps(json.loads(reg.serialise()), sort_keys=True, separators=(",", ":"))))

    def test_no_duplicate_ids(self):
        ids = [e["id"] for e in self.entries]
        self.assertEqual(len(ids), len(set(ids)))

    def test_only_standards_or_papers_may_claim_verified_fact(self):
        for e in self.entries:
            if e.get("verified_fact"):
                self.assertIn(e["source_type"], ("standard", "paper", "docs"), e["id"])

    def test_unverified_narrative_not_adopted_or_experimented(self):
        for e in self.entries:
            if e["source_type"] == "unverified_narrative":
                self.assertIn(e["decision"], ("reference_only", "reject", "needs_legal_review"))

    def test_fiction_reference_only(self):
        for e in self.entries:
            if e["source_type"] == "fiction":
                self.assertEqual(e["decision"], "reference_only")

    def test_duplicate_entry_is_rejected(self):
        reg = ResearchIntake(self.entries)
        with self.assertRaises(IntakeError):
            reg.add(dict(self.entries[0]))

    def test_invalid_classification_rejected(self):
        reg = ResearchIntake(self.entries)
        bad = dict(self.entries[0], id="RI-9999", decision="execute_external_code")
        with self.assertRaises(IntakeError):
            reg.add(bad)

    def test_missing_provenance_rejected(self):
        reg = ResearchIntake(self.entries)
        bad = dict(self.entries[0], id="RI-9998", source_ref="")
        with self.assertRaises(IntakeError):
            reg.add(bad)

    def test_every_entry_has_mechanism_and_licence_gate(self):
        for e in self.entries:
            self.assertTrue(e.get("mechanism"), e["id"])
            self.assertTrue(e.get("license_review"), e["id"])


if __name__ == "__main__":
    unittest.main()
