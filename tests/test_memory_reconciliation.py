import gzip
import sqlite3
import tempfile
import unittest
from pathlib import Path

from core.results_registry import ResultsRegistry
from core.operational_cycle import operational_summary


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        snapshot = Path(__file__).resolve().parents[1] / "data" / "engineering_memory.sqlite3.gz"
        db = Path(folder.name) / "memory.sqlite3"
        db.write_bytes(gzip.decompress(snapshot.read_bytes()))
        self.registry = ResultsRegistry(db)
        self.addCleanup(self.registry.close)

    def test_preserve_both_ci_classifications(self):
        r = self.registry
        self.assertEqual(r.get("RES-4708fa42c7c57355bc7720e1")["outcome"], "BLOCKED")
        rows = [x for x in r.query(reconciled=True, limit=None)
                if x["workflow_id"] == "53190778693" and x["source"] in
                ("github_actions_collector", "GitHub Actions commit lookup")]
        self.assertEqual([x["outcome"] for x in rows], ["CANCELLED"])
        data = r.export()
        self.assertEqual(len(data["results"]) - len(data["result_aliases"]),
                         operational_summary(r)["results"])

    def test_application_counted_once(self):
        r = self.registry
        lesson = "LES-eb4ab0a717a66c33b71102f0"
        rows = [x for x in r.query(reconciled=True, limit=None)
                if x["lesson_id"] == lesson and x["commit_sha"] == "025f0995dc5425698eef3f5e5cc66b4fd14612ae"
                and x["source"] == "active_learning"]
        self.assertIn("RES-955dfa2bf52b975f2af273d7", {x["result_id"] for x in rows})
        self.assertNotIn("RES-035ea21f96c6dc1861e1d774", {x["result_id"] for x in rows})
        from core.active_learning import lesson_effectiveness
        stats = lesson_effectiveness(r, lesson, commit_sha=rows[0]["commit_sha"])
        self.assertEqual(stats["applications"], len(rows))

    def test_links_cannot_be_removed_replaced_or_chained(self):
        db = self.registry._db
        for sql in ("DELETE FROM result_aliases", "UPDATE result_aliases SET reason='changed'",
                    "INSERT OR REPLACE INTO result_aliases SELECT * FROM result_aliases LIMIT 1",
                    "INSERT INTO result_aliases SELECT canonical_id,alias_id,reason FROM result_aliases LIMIT 1"):
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute(sql)
