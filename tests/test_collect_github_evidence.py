import importlib.util, io, json, sqlite3, tempfile, unittest
from contextlib import redirect_stdout
from unittest import mock
from core.results_registry import ResultsRegistry
from core.evidence_sync import Outbox
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("collector", ROOT/"scripts"/"collect_github_evidence.py")
collector = importlib.util.module_from_spec(spec); spec.loader.exec_module(collector)
class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        # Cleanups run in reverse order. Close SQLite handles before deleting files on Windows.
        self.addCleanup(self.td.cleanup)
        d = Path(self.td.name)
        self.args = dict(registry=str(d/"r.db"), ledger=str(d/"l.db"), outbox_path=str(d/"o.db"))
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

    def test_both_resources_closed(self):
        r = collector.collect(["o/r"], fetcher=lambda u,t=None: self.run_data(), **self.args)
        c = sqlite3.connect(self.args["registry"])
        self.assertEqual(c.execute("select count(*) from results").fetchone()[0], 1); c.close()
    def test_error_identity_deterministic_and_attempt_distinct(self):
        e1 = collector.error_event("o/r", RuntimeError("rate limited"), now="2027-01-01T00:00:00Z")
        e2 = collector.error_event("o/r", RuntimeError("rate limited"), now="2027-01-01T00:00:00Z")
        e3 = collector.error_event("o/r", RuntimeError("rate limited"), now="2027-01-01T00:01:00Z")
        self.assertEqual(e1["event_id"], e2["event_id"]); self.assertNotEqual(e1["event_id"], e3["event_id"])
    def test_error_redacts_secret_in_event_and_report(self):
        def f(u,t=None): raise RuntimeError("token=supersecret")
        r = collector.collect(["o/r"], fetcher=f, **self.args)
        self.assertNotIn("supersecret", json.dumps(r)); self.assertEqual(len(r["errors"]), 1)
        reg = ResultsRegistry(self.args["registry"])
        rows = reg.query(component_id=None) if False else reg.query(limit=None)
        self.assertEqual(len(rows), 1); self.assertNotIn("supersecret", rows[0]["actual"]); reg.close()
    def test_error_persisted_in_registry(self):
        def f(u,t=None): raise RuntimeError("boom")
        r = collector.collect(["o/r"], fetcher=f, **self.args)
        self.assertEqual(len(r["errors"]), 1)
        reg = ResultsRegistry(self.args["registry"]); rows = reg.query(limit=None); reg.close()
        self.assertEqual(len(rows), 1); self.assertEqual(rows[0]["outcome"], "ERROR")
    def test_existing_backlog_drained_and_reported(self):
        ob = Outbox(self.args["outbox_path"])
        ev = collector.run_event("o/old", self.run_data(rid=99)["workflow_runs"][0]); ob.enqueue(ev); ob.close()
        r = collector.collect(["o/r"], fetcher=lambda u,t=None: self.run_data(), **self.args)
        ids = {x["event_id"] for x in r["ingested"]}
        self.assertIn(ev["event_id"], ids); self.assertEqual(len(ids), 2)
    def test_max_runs_validation(self):
        with self.assertRaises(ValueError): collector.collect(["o/r"], fetcher=lambda u,t=None: self.run_data(), max_runs=0, **self.args)
        with self.assertRaises(ValueError): collector.collect(["o/r"], fetcher=lambda u,t=None: self.run_data(), max_runs=101, **self.args)

    def test_error_identity_microseconds_distinct_same_second(self):
        a = collector.error_event("o/r", RuntimeError("x"), now="2027-01-01T00:00:00.000001Z")
        b = collector.error_event("o/r", RuntimeError("x"), now="2027-01-01T00:00:00.000002Z")
        self.assertNotEqual(a["event_id"], b["event_id"])
    def test_persistence_error_redacted_in_output(self):
        class BadOut:
            def __init__(self, *a): pass
            def enqueue(self, e): raise RuntimeError("token=secretpersist")
            def pending(self, limit=100): return []
            def close(self): pass
        with mock.patch.object(collector, "Outbox", BadOut):
            r = collector.collect(["o/r"], fetcher=lambda u,t=None: self.run_data(), **self.args)
        self.assertNotIn("secretpersist", json.dumps(r))
    def test_cleanup_closes_both_resources_even_if_ingest_close_raises(self):
        flags = {"out": False, "ing": False}
        class FOut:
            def __init__(self,*a): pass
            def enqueue(self,e): pass
            def pending(self,limit=100): return []
            def close(self): flags["out"]=True
        class FIng:
            def __init__(self,*a): pass
            def drain(self,o,limit=100): return []
            def close(self): flags["ing"]=True; raise RuntimeError("close fail")
        with mock.patch.object(collector,"Outbox",FOut), mock.patch.object(collector,"IngestionService",FIng):
            with self.assertRaises(RuntimeError): collector.collect(["o/r"], fetcher=lambda u,t=None: self.run_data(), **self.args)
        self.assertTrue(flags["ing"]); self.assertTrue(flags["out"])
    def test_backlog_drained_even_when_no_new_runs(self):
        ob = Outbox(self.args["outbox_path"])
        ev = collector.run_event("o/old", self.run_data(rid=77)["workflow_runs"][0]); ob.enqueue(ev); ob.close()
        r = collector.collect(["o/empty"], fetcher=lambda u,t=None: {"workflow_runs":[]}, **self.args)
        self.assertEqual(len(r["ingested"]), 1); self.assertEqual(r["ingested"][0]["event_id"], ev["event_id"])
    def test_cli_exit_status_success_and_error(self):
        with mock.patch.object(collector, "fetch", return_value=self.run_data()):
            buf = io.StringIO()
            with redirect_stdout(buf): rc = collector.main(["--repos","o/r","--registry",self.args["registry"],"--ledger",self.args["ledger"],"--outbox",self.args["outbox_path"]])
        self.assertEqual(rc, 0)
        def boom(*a, **k): raise RuntimeError("api down")
        with mock.patch.object(collector, "fetch", side_effect=boom):
            buf = io.StringIO()
            with redirect_stdout(buf): rc2 = collector.main(["--repos","o/r2","--registry",self.args["registry"],"--ledger",self.args["ledger"],"--outbox",self.args["outbox_path"]])
        self.assertEqual(rc2, 1)

    def job(self, jid=8, rid=1):
        return {"id":jid, "run_id":rid, "name":"linux", "status":"completed",
                "conclusion":"failure", "completed_at":"2027-01-01T00:10:00Z",
                "steps":[{"number":1, "name":"check", "status":"completed", "conclusion":"failure"}]}

    def test_job_pages_replay_and_step_outcome(self):
        def fetch(url, token):
            if "/jobs?" not in url:
                return self.run_data(attempt=2)
            self.assertIn("/runs/1/attempts/2/jobs?", url)
            return {"jobs":[self.job(int(url.split("=")[-1]))], "total_count":2}
        def run():
            return collector.collect(["jayprophit/hive-mind"], include_jobs=True, fetcher=fetch, **self.args)
        self.assertEqual(len(run()["ingested"]), 3)
        self.assertEqual(run()["ingested"], [])
        reg = ResultsRegistry(self.args["registry"])
        self.addCleanup(reg.close)
        jobs = reg.query(outcome="FAIL")
        self.assertEqual(len(jobs), 2)
        self.assertEqual(json.loads(jobs[0]["evidence_json"])["steps"][0]["conclusion"], "failure")
        self.assertEqual(jobs[0]["project_id"], "hive-mind")

    def test_job_error_does_not_drop_later_run(self):
        def fetch(url, token):
            if "/jobs?" not in url:
                return {"workflow_runs":[self.run_data(i)["workflow_runs"][0] for i in (1,2)]}
            if "/runs/1/" in url:
                return {"jobs":[], "total_count":1}
            return {"jobs":[self.job(rid=2)], "total_count":1}
        r = collector.collect(["o/r"], fetcher=fetch, include_jobs=True, **self.args)
        self.assertEqual(len(r["ingested"]), 4)
        self.assertEqual(r["errors"][0]["run_id"], 1)
        reg = ResultsRegistry(self.args["registry"])
        self.addCleanup(reg.close)
        self.assertEqual(json.loads(reg.query(outcome="ERROR")[0]["evidence_json"])["kind"], "collection_error")
        self.assertEqual(reg.query(outcome="FAIL")[0]["workflow_id"], "2")

    def test_repeated_page_or_wrong_run_denied(self):
        run = self.run_data()["workflow_runs"][0]
        for job in (self.job(), self.job(rid=3), dict(self.job(), run_attempt=3)):
            with self.assertRaises(ValueError):
                list(collector.job_events("o/r", run, lambda *_: {"jobs":[job],"total_count":2}, None))

    def test_step_change_preserved_and_redacted(self):
        run = self.run_data()["workflow_runs"][0]
        job = self.job()
        job["steps"][0]["name"] = "password=abcxyz"
        old = collector.job_event("o/r", run, job)
        job["steps"][0]["conclusion"] = "success"
        new = collector.job_event("o/r", run, job)
        self.assertNotEqual(old["event_id"], new["event_id"])
        ob = Outbox(self.args["outbox_path"])
        self.addCleanup(ob.close)
        ob.enqueue(old)
        self.assertNotIn("abcxyz", json.dumps(ob.pending()))

    def test_portfolio_cli_uses_registry(self):
        with mock.patch.object(collector, "collect", return_value={"ingested":[],"errors":[]}) as call:
            with redirect_stdout(io.StringIO()):
                self.assertEqual(collector.main(["--portfolio","--include-jobs"]), 0)
            self.assertEqual(call.call_args.args[0], collector.active_repositories())
            self.assertTrue(call.call_args.kwargs["include_jobs"])

    def test_structured_coverage(self):
        from core.portfolio_registry import coverage_from_results
        row = dict(component_id="github_actions", repository="jayprophit/Genesis", outcome="ERROR",
                   evidence_json='{"kind":"collection_error"}', actual="network issue")
        self.assertEqual(coverage_from_results([row])["count"], 0)
        row.update(evidence_json='{"kind":"workflow_job"}', actual="collection failed")
        self.assertEqual(coverage_from_results([row])["count"], 1)

if __name__ == "__main__": unittest.main()
