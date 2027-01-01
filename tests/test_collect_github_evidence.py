import importlib.util, json, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("collector", ROOT/"scripts"/"collect_github_evidence.py")
collector = importlib.util.module_from_spec(spec); spec.loader.exec_module(collector)
class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(); d = Path(self.td.name)
        self.args = dict(registry=str(d/"r.db"), ledger=str(d/"l.db"), outbox_path=str(d/"o.db"))
    def tearDown(self): self.td.cleanup()
    def run_data(self, rid=1, status="completed", conclusion="success", attempt=1, updated="2027-01-01T00:00:00Z"):
        return {"workflow_runs":[{"id":rid,"status":status,"conclusion":conclusion,"run_attempt":attempt,
            "created_at":"2027-01-01T00:00:00Z","updated_at":updated,"event":"push","head_branch":"main",
            "head_sha":"abc","name":"ci","html_url":"https://example/%s"%rid}]}
    def test_repeated_collection_empty_drain_does_not_fail(self):
        f = lambda url, token=None: self.run_data()
        r1 = collector.collect(["o/r"], fetcher=f, **self.args)
        r2 = collector.collect(["o/r"], fetcher=f, **self.args)
        self.assertEqual(len(r1["ingested"]), 1); self.assertTrue(r1["ingested"][0]["sent"])
        self.assertEqual(r2["ingested"], []); self.assertEqual(r2["errors"], [])
    def test_drain_reports_multiple_pending_events(self):
        d = self.run_data()
        f = lambda url, token=None: {"workflow_runs":[d["workflow_runs"][0], dict(d["workflow_runs"][0], id=2)]}
        r = collector.collect(["o/r"], fetcher=f, **self.args)
        self.assertEqual(len(r["ingested"]), 2)
    def test_repo_failure_isolated_and_error_persisted(self):
        def f(url, token=None):
            if "bad" in url: raise RuntimeError("rate limited")
            return self.run_data()
        r = collector.collect(["o/bad","o/good"], fetcher=f, **self.args)
        self.assertEqual(len(r["errors"]), 1); self.assertTrue(any(x["sent"] for x in r["ingested"]))
    def test_observation_identity_changes_with_status(self):
        f = lambda url, token=None: self.run_data(status="queued", conclusion=None)
        e1 = collector.run_event("o/r", self.run_data(status="queued", conclusion=None)["workflow_runs"][0])
        e2 = collector.run_event("o/r", self.run_data(status="completed", conclusion="success", updated="2027-01-01T00:05:00Z")["workflow_runs"][0])
        self.assertNotEqual(e1["event_id"], e2["event_id"])
    def test_unchanged_observation_is_duplicate(self):
        run = self.run_data()["workflow_runs"][0]
        self.assertEqual(collector.run_event("o/r", run)["event_id"], collector.run_event("o/r", run)["event_id"])
if __name__ == "__main__": unittest.main()
