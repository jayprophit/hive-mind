"""Inspiration atlas integrity and API tests (missing/needed cross-domain coverage)."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hive_app import service  # noqa: E402

ATLAS = ROOT / "data" / "inspiration-atlas.json"

REQUIRED_DOMAINS = {
    "film", "tv", "books", "comics", "games", "anime", "animation", "art",
    "history", "patents", "science", "technology", "theory",
    "conspiracy_studies", "research", "development", "futures",
}
REQUIRED_FIELDS = (
    "id", "domain", "title", "year", "creator", "source_type", "epistemic_status",
    "source_ref", "what_to_borrow", "hive_mind_application",
)


class InspirationAtlasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(ATLAS.read_text(encoding="utf-8"))
        cls.entries = cls.data["entries"]
        cls.domains = {d["id"] for d in cls.data["domains"]}

    def test_schema_and_coverage(self):
        self.assertEqual(self.data["schema"], "hive.atlas/v1")
        self.assertGreaterEqual(len(self.entries), 50)
        self.assertGreaterEqual(len(self.domains), 15)
        self.assertTrue(REQUIRED_DOMAINS.issubset(self.domains))
        used = {e["domain"] for e in self.entries}
        self.assertEqual(used, self.domains, "every atlas domain has at least one entry")

    def test_entries_have_required_fields_and_unique_ids(self):
        legend = self.data["epistemic_legend"]
        ids = set()
        for e in self.entries:
            for field in REQUIRED_FIELDS:
                self.assertIn(field, e)
                self.assertTrue(str(e[field]).strip(), "%s %s" % (e.get("id"), field))
            self.assertNotIn(e["id"], ids)
            ids.add(e["id"])
            self.assertIn(e["epistemic_status"], legend, e["id"])

    def test_contested_claims_are_labeled_not_promoted(self):
        for e in self.entries:
            if e["domain"] == "conspiracy_studies":
                self.assertIn(e["epistemic_status"],
                              ("contested_or_debunked", "documented_history"), e["id"])

    def test_atlas_api_stats_search_and_filters(self):
        status, _, body, _ = service.dispatch("GET", "/api/atlas/stats")
        self.assertEqual(status, 200)
        stats = json.loads(body)
        self.assertEqual(stats["entry_count"], len(self.entries))
        self.assertEqual(stats["domain_count"], len(self.domains))
        self.assertEqual({d["id"] for d in stats["domains"]}, self.domains)

        status, _, body, _ = service.dispatch("GET", "/api/atlas/search?domain=patents")
        self.assertEqual(status, 200)
        res = json.loads(body)
        self.assertGreaterEqual(res["count"], 3)
        self.assertTrue(all(e["domain"] == "patents" for e in res["results"]))

        status, _, body, _ = service.dispatch("GET", "/api/atlas/search?q=provenance&limit=5")
        self.assertEqual(status, 200)
        res = json.loads(body)
        self.assertGreaterEqual(res["count"], 1)
        self.assertLessEqual(res["count"], 5)
        for e in res["results"]:
            self.assertTrue(e["hive_mind_application"])
            self.assertTrue(e["source_ref"])

        status, _, body, _ = service.dispatch(
            "GET", "/api/atlas/search?status=contested_or_debunked&limit=10")
        self.assertEqual(status, 200)
        res = json.loads(body)
        self.assertGreaterEqual(res["count"], 1)
        self.assertTrue(all(e["epistemic_status"] == "contested_or_debunked" for e in res["results"]))

        status, _, body, _ = service.dispatch("GET", "/api/atlas")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["schema"], "hive.atlas/v1")


if __name__ == "__main__":
    unittest.main()
