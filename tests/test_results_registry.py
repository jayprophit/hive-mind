import sqlite3, tempfile, unittest
from pathlib import Path
from core.results_registry import ResultsRegistry, ResultsRegistryError

class ResultsRegistryTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.path = str(Path(self.td.name) / "results.sqlite3")
        self.reg = ResultsRegistry(self.path)

    def tearDown(self):
        self.reg.close(); self.td.cleanup()

    def rec(self, **kw):
        base = dict(project_id="hive-mind", repository="jayprophit/hive-mind", outcome="PASS",
                    expected="ok", actual="ok", environment={"os": "Linux"}, evidence={"log": "ok"})
        base.update(kw); return self.reg.record(**base)

    def test_append_and_fetch(self):
        r = self.rec(requirement_id="REQ-1", component_id="core", commit_sha="abc", test_id="t1")
        self.assertFalse(r["deduplicated"])
        row = self.reg.get(r["result_id"])
        self.assertEqual(row["outcome"], "PASS")
        self.assertEqual(row["requirement_id"], "REQ-1")

    def test_invalid_outcome_rejected(self):
        with self.assertRaises(ResultsRegistryError):
            self.rec(outcome="MAYBE")

    def test_redacts_secrets(self):
        r = self.rec(environment={"api_key": "secret123", "os": "Linux"},
                     evidence={"log": "Bearer abcdef123456", "nested": {"password": "hunter2"}})
        row = self.reg.get(r["result_id"])
        self.assertNotIn("secret123", row["environment_json"])
        self.assertNotIn("hunter2", row["evidence_json"])
        self.assertNotIn("Bearer abcdef123456", row["evidence_json"])

    def test_append_only_blocks_update_delete(self):
        r = self.rec()
        with self.assertRaises(sqlite3.DatabaseError):
            self.reg._db.execute("UPDATE results SET outcome='FAIL'")
        with self.assertRaises(sqlite3.DatabaseError):
            self.reg._db.execute("DELETE FROM results")

    def test_dedup_returns_original_id(self):
        r1 = self.rec(test_id="same", deduplicate=True); r2 = self.rec(test_id="same", deduplicate=True)
        self.assertEqual(r1["result_id"], r2["result_id"]); self.assertTrue(r2["deduplicated"])

    def test_distinct_attempts_not_deduplicated_by_default(self):
        r1 = self.rec(test_id="retry"); r2 = self.rec(test_id="retry")
        self.assertNotEqual(r1["result_id"], r2["result_id"])

    def test_verification_upgrade_preserves_history(self):
        r1 = self.rec(test_id="v", verification="reported", deduplicate=True)
        r2 = self.rec(test_id="v", verification="remotely_verified", deduplicate=True)
        self.assertFalse(r2["deduplicated"]); self.assertTrue(r2["verification_upgraded"])
        self.assertEqual(self.reg.get(r1["result_id"])["verification"], "reported")
        self.assertEqual(self.reg.get(r2["result_id"])["verification"], "remotely_verified")
        self.assertEqual(self.reg.get(r2["result_id"])["previous_result_id"], r1["result_id"])

    def test_upgrade_retry_chain_and_unknown_rank(self):
        def add(level):
            return self.rec(verification=level, deduplicate=True)["result_id"]
        first = add("unknown")
        local = add("locally_verified")
        self.assertEqual(add("locally_verified"), local)
        remote = add("remotely_verified")
        self.assertEqual(self.reg.get(local)["previous_result_id"], first)
        self.assertEqual(self.reg.get(remote)["previous_result_id"], local)
        self.assertEqual(add("unknown"), remote)
        self.assertEqual(add("reported"), remote)
        self.assertEqual(len(self.reg.query()), 3)

    def test_order_by_instant_including_legacy_offsets(self):
        later = self.rec(timestamp="2027-01-01T00:00:00.000002Z")["result_id"]
        earlier = self.rec(timestamp="2027-01-01T01:00:00.000001+01:00")["result_id"]
        self.assertEqual(self.reg.get(earlier)["timestamp"], "2027-01-01T00:00:00.000001Z")
        self.assertEqual([r["result_id"] for r in self.reg.timeline()], [earlier, later])
        self.assertEqual(len(self.reg.query(since="2026-12-31T19:00:00.000002-05:00")), 1)

    def test_boolean_and_invalid_timestamp_rejected(self):
        with self.assertRaises(ResultsRegistryError): self.rec(timestamp="not-a-date")
        with self.assertRaises(ResultsRegistryError): self.rec(timestamp=True)

    def test_lesson_append_only_and_redaction(self):
        l = self.reg.record_lesson(title="token leaked", confidence="low", verification="reported",
                                   correction="Bearer abcdef123456 and api_key=secret")
        row = self.reg.lessons()[0]
        self.assertNotIn("abcdef123456", row["correction"])
        self.assertNotIn("secret", row["correction"])
        with self.assertRaises(sqlite3.DatabaseError):
            self.reg._db.execute("UPDATE lessons SET title='changed'")
        with self.assertRaises(sqlite3.DatabaseError):
            self.reg._db.execute("DELETE FROM lessons")

    def test_history_relation_must_exist(self):
        with self.assertRaises(ResultsRegistryError):
            self.rec(previous_result_id="RES-does-not-exist")
        with self.assertRaises(ResultsRegistryError):
            self.rec(lesson_id="LES-does-not-exist")

    def test_text_fields_redacted_in_columns(self):
        r = self.rec(expected="Bearer abcdef123456", actual="token sk-123456789012345")
        row = self.reg.get(r["result_id"])
        self.assertNotIn("abcdef123456", row["expected"])
        self.assertNotIn("sk-123456789012345", row["actual"])

    def test_failure_preserved_when_later_pass(self):
        f = self.rec(outcome="FAIL", actual="boom", timestamp="2027-01-01T00:00:00Z")
        p = self.rec(outcome="PASS", previous_result_id=f["result_id"], timestamp="2027-01-01T01:00:00Z")
        self.assertEqual(self.reg.get(f["result_id"])["outcome"], "FAIL")
        self.assertEqual(self.reg.get(p["result_id"])["previous_result_id"], f["result_id"])
        self.assertEqual([r["outcome"] for r in self.reg.timeline()], ["FAIL", "PASS"])

    def test_lesson_registry_and_search(self):
        l = self.reg.record_lesson(title="SQLite locking", confidence="confirmed",
                                   verification="locally_verified", correction="use BEGIN IMMEDIATE")
        self.assertTrue(l["ok"])
        self.assertEqual(len(self.reg.lessons(verification="locally_verified")), 1)
        self.assertEqual(self.reg.search("boom"), [])

    def test_persistence_and_export(self):
        self.rec(test_id="persist"); self.reg.close()
        self.reg = ResultsRegistry(self.path)
        self.assertEqual(len(self.reg.export()["results"]), 1)

    def test_ingest_checkpoint_records_historical_failure(self):
        records = [
            dict(repository="jayprophit/Agent-Bridge", commit_sha="3747261", outcome="PASS", workflow_id="ci", timestamp="2027-01-01T00:00:01Z"),
            dict(repository="jayprophit/3D-Blockchain", commit_sha="0e29235", outcome="FAIL", workflow_id="ci", timestamp="2027-01-01T00:00:02Z"),
            dict(repository="jayprophit/3D-Blockchain", commit_sha="d136c3b", outcome="PASS", workflow_id="ci", timestamp="2027-01-01T00:00:03Z"),
        ]
        for x in records:
            self.rec(project_id=x["repository"].split("/")[-1], source="supplied_checkpoint",
                     verification="reported", environment={"source": "supplied"}, **{k:v for k,v in x.items() if k!="repository"} | {"repository": x["repository"]})
        outcomes = [r["outcome"] for r in self.reg.query(repository="jayprophit/3D-Blockchain")]
        self.assertEqual(outcomes, ["FAIL", "PASS"])

if __name__ == "__main__":
    unittest.main()
