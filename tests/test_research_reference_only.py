"""Validate the curated comparison batch and its reference-only boundary."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from urllib.parse import urlsplit

from hive_app import research

ROOT = Path(__file__).resolve().parents[1]
ATLAS = ROOT / "data" / "inspiration-atlas.json"
REGISTER = ROOT / "data" / "research-comparison-batch-007.json"
SEED = ROOT / "core" / "research_intake_seed.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(entries):
    return hashlib.sha256(json.dumps(entries, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


class ResearchReferenceOnlyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.atlas = read(ATLAS)
        cls.register = read(REGISTER)
        cls.records = [r for r in cls.atlas["entries"] if r.get("review_disposition") == "reference_only"]
        cls.seed_ids = {e["id"] for e in read(SEED)["entries"]}

    def test_complete_reference_batch_and_preserved_legacy(self):
        self.assertEqual(len(self.atlas["entries"]), 169)
        self.assertEqual(len(self.atlas["domains"]), 42)
        self.assertEqual(len(self.records), 37)
        self.assertEqual(self.atlas["meta"]["entry_count"], 169)
        self.assertEqual(self.atlas["meta"]["reference_only_batch_count"], 37)
        self.assertEqual(self.atlas["meta"]["legacy_entry_count"], 132)
        self.assertEqual(digest(self.atlas["entries"][:132]),
                         self.atlas["meta"]["legacy_entries_canonical_sha256"])
        self.assertEqual(digest(self.atlas["entries"]), self.atlas["meta"]["content_sha256"])
        ids = [e["id"] for e in self.atlas["entries"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_sources_have_provenance_and_do_not_claim_acceptance(self):
        links = []
        for record in self.records:
            url = urlsplit(record["source_url"])
            self.assertEqual(url.scheme, "https")
            self.assertTrue(url.netloc)
            self.assertIn(record["source_url"], record["source_ref"])
            self.assertIn(record["linked_seed_id"], self.seed_ids)
            self.assertIs(record["source_verified"], False)
            self.assertTrue(record["rights_review"])
            self.assertTrue(record["limitations"])
            self.assertTrue(record["retrieved_at"])
            self.assertIn(record["epistemic_status"], self.atlas["epistemic_legend"])
            links.append(record["source_url"])
        self.assertEqual(len(links), len(set(links)))

    def test_every_reference_mapped_once_to_existing_review_theme(self):
        observed = []
        by_id = {r["id"]: r for r in self.records}
        self.assertEqual(self.register["entries_added"], 37)
        self.assertFalse(self.register["live_dispatch_enabled"])
        self.assertFalse(self.register["independent_acceptance_claimed"])
        for theme in self.register["recommendations"]:
            self.assertFalse(theme["implementation_verified"])
            self.assertEqual(theme["disposition"], "review_required_reference_only")
            self.assertTrue(theme["acceptance"])
            for ident in theme["source_ids"]:
                self.assertEqual(by_id[ident]["comparison_theme"], theme["theme"])
                self.assertIn(by_id[ident]["linked_seed_id"], theme["existing_seed_ids"])
                observed.append(ident)
        self.assertCountEqual(observed, by_id.keys())
        self.assertEqual(len(observed), len(set(observed)))

    def test_all_new_references_refuse_direct_proposal(self):
        for record in self.records:
            with self.subTest(id=record["id"]):
                with self.assertRaisesRegex(ValueError, "reference-only"):
                    research.generate_proposal(record)

    def test_explicit_unknown_or_empty_review_disposition_fails_closed(self):
        legacy = {"id": "fixture", "title": "Fixture", "domain": "engineering",
                  "epistemic_status": "engineering_practice"}
        self.assertTrue(research.proposal_eligible(legacy))
        for disposition in (None, "", "approved", "unknown", False):
            with self.subTest(disposition=disposition):
                with self.assertRaises(ValueError):
                    research.generate_proposal(dict(legacy, review_disposition=disposition))

    def test_fiction_patent_contested_legacy_entries_refused(self):
        for status in research.NON_PROPOSAL_STATES:
            with self.subTest(status=status):
                with self.assertRaises(ValueError):
                    research.generate_proposal({"id": "fixture", "epistemic_status": status})
        self.assertTrue(research.proposal_eligible({"epistemic_status": "engineering_practice"}))

    def test_reference_only_excluded_from_origin_and_related_selection(self):
        # Deliberately high evidence grade and overlapping words; no external service.
        high = dict(self.records[0], epistemic_status="established_scientific_evidence",
                    title="Fixture shared provenance and context",
                    what_to_borrow="Fixture shared provenance and context")
        legacy = {"id": "legacy", "title": high["title"], "domain": "engineering",
                  "what_to_borrow": high["what_to_borrow"], "source_ref": "Local test fixture",
                  "epistemic_status": "engineering_practice"}
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "atlas.json"
            p.write_text(json.dumps({"entries": [high, legacy], "domains": []}))
            summary = research.pipeline_summary(p, limit=12)
        self.assertEqual(summary["selected_signals"], ["legacy"])
        self.assertEqual(summary["review_restricted_signals"], 1)
        self.assertEqual(summary["proposals"][0]["related_signals"], [])

    def test_real_atlas_keeps_legacy_unverified_proposals(self):
        summary = research.pipeline_summary(ATLAS, limit=12)
        restricted = {e["id"] for e in self.records}
        self.assertEqual(len(summary["proposals"]), 12)
        self.assertTrue(restricted.isdisjoint(summary["selected_signals"]))
        self.assertGreaterEqual(summary["review_restricted_signals"], 37)
        for item in summary["proposals"]:
            self.assertEqual(item["status"], "proposed_unverified")
            self.assertFalse(item["is_verified_discovery"])
            self.assertTrue(item["experiment_plan"]["requires_human_approval"])
            self.assertTrue(restricted.isdisjoint(item["related_signals"]))


if __name__ == "__main__":
    unittest.main()
