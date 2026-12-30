"""P1 investigation/remediation tests: HM-F013..HM-F024."""
from __future__ import annotations

import json
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hive_app import collective, governance, mesh, research, service  # noqa: E402


class P1RemediationTests(unittest.TestCase):
    def test_hm_f013_f014_f021_calibration_confidence_collusion(self):
        props = [
            {"proposal_id": "a1", "claim": "X", "evidence_score": 0.8, "evidence_ref": "same-source", "model": "m1"},
            {"proposal_id": "a2", "claim": "X", "evidence_score": 0.8, "evidence_ref": "same-source", "model": "m1"},
        ]
        r = collective.collective_reason(props, correlations={"a1": "m1", "a2": "m1"})
        self.assertLess(r["calibrated_confidence"], r["weighted_share"])
        self.assertTrue(r["confidence_inflation_flag"])
        self.assertTrue(r["collusion_flags"])
        self.assertEqual(r["collusion_flags"][0]["evidence_ref"], "same-source")
        self.assertFalse(r["consensus_is_proof"])

    def test_hm_f015_worker_capability_verification(self):
        reg = mesh.WorkerRegistry()
        reg.register("w1", "tok", ["gpu_training", "claimed_extra"])
        self.assertFalse(reg.discover(require_verified_capabilities=True))
        res = reg.verify_capabilities("w1", ["gpu_training", "not_declared"], "probe-evidence:1")
        self.assertTrue(res["ok"])
        self.assertEqual(res["verified_capabilities"], ["gpu_training"])
        self.assertEqual(len(reg.discover(require_verified_capabilities=True)), 1)
        self.assertFalse(reg.discover(capability="claimed_extra"))

    def test_hm_f016_stale_and_replayed_telemetry(self):
        reg = mesh.WorkerRegistry()
        reg.register("w1", "tok", ["job"])
        now = time.time()
        self.assertTrue(reg.report_telemetry("w1", "tok", {"power_w": 5}, seq=1,
                                             timestamp=now - 1000)["error"] == "stale_telemetry")
        self.assertTrue(reg.report_telemetry("w1", "tok", {"power_w": 5}, seq=1, timestamp=now)["ok"])
        replay = reg.report_telemetry("w1", "tok", {"power_w": 5}, seq=1, timestamp=now)
        self.assertEqual(replay["error"], "replayed_or_out_of_order_telemetry")
        future = reg.report_telemetry("w1", "tok", {"power_w": 5}, seq=2, timestamp=now + 1000)
        self.assertEqual(future["error"], "future_timestamp")

    def test_hm_f017_durable_multiprocess_budget_ledger(self):
        with tempfile.TemporaryDirectory() as td:
            db = str(Path(td) / "budgets.sqlite3")
            setup = governance.DurableBudgetLedger(db)
            setup.set_budget("a1", 5)
            results = []
            lock = threading.Lock()

            def attempt():
                ledger = governance.DurableBudgetLedger(db)  # separate connection per worker
                r = ledger.reserve("a1", 1)
                with lock:
                    results.append(r)
                if r.get("allowed"):
                    ledger.commit(r["reservation_id"], 1)

            threads = [threading.Thread(target=attempt) for _ in range(20)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            self.assertEqual(sum(1 for r in results if r.get("allowed")), 5)
            status = governance.DurableBudgetLedger(db).status("a1")
            self.assertEqual(status["spent"], 5.0)
            self.assertEqual(status["reserved"], 0.0)

    def test_hm_f018_checkpoint_integrity(self):
        reg = mesh.WorkerRegistry()
        reg.register("w1", "tok", ["job"])
        sched = mesh.MeshScheduler(reg, default_lease_seconds=0)
        sched.dispatch("t1", "job", "w1", "tok")
        cp = sched.checkpoint("t1", "w1", "tok", {"progress": 0.5})
        self.assertTrue(cp["ok"])
        self.assertTrue(sched.verify_checkpoint("t1")["valid"])
        stolen = dict(sched.checkpoints["t1"])
        stolen["worker_id"] = "w2"
        self.assertFalse(sched.verify_checkpoint("t1", stolen)["valid"])
        tampered = json.loads(json.dumps(sched.checkpoints["t1"]))
        tampered["state"]["progress"] = 1.0
        self.assertFalse(sched.verify_checkpoint("t1", tampered)["valid"])
        rec = sched.recover_expired("t1")
        self.assertTrue(rec["checkpoint_valid"])

    def test_hm_f019_tenant_cross_search_and_export_isolation(self):
        mem = collective.MemoryStore()
        mem.put("m1", "semantic", "alpha-secret", "src", permission="shared", tenant="a")
        mem.put("m1", "semantic", "beta-secret", "src", permission="shared", tenant="b")
        self.assertEqual(mem.query(tenant="a")[0]["content"], "alpha-secret")
        self.assertNotIn("beta", json.dumps(mem.export(tenant="a")))
        self.assertFalse(mem.delete("m1", tenant="c"))
        self.assertTrue(mem.delete("m1", tenant="a"))
        self.assertIsNone(mem.get("m1", tenant="a"))

    def test_hm_f020_source_independence_groups(self):
        signals = [
            {"id": "s1", "creator": "Same Author", "source_ref": "Same Author — A (2020)"},
            {"id": "s2", "creator": "Same Author", "source_ref": "Same Author — B (2021)"},
            {"id": "s3", "creator": "Other", "source_ref": "Other — C (2022)"},
        ]
        ind = research.source_independence(signals)
        self.assertEqual(ind["distinct_source_groups"], 2)
        self.assertFalse(ind["independent"])
        self.assertEqual(ind["shared_groups"][0]["source_group"], "same author")
        self.assertTrue(research.source_independence([signals[0], signals[2]])["independent"])

    def test_hm_f022_authenticated_write_paths_absent_and_threat_model(self):
        for path in ("/api/health", "/api/mesh", "/api/export", "/api/research"):
            status, _, _, _ = service.dispatch("POST", path)
            self.assertEqual(status, 405)
        doc = (ROOT / "docs" / "WRITE-PATH-THREAT-MODEL.md").read_text(encoding="utf-8")
        self.assertIn("write endpoints are disabled", doc)
        self.assertIn("authenticated", doc)

    def test_hm_f023_candidate_qualification_label(self):
        bench = collective.reasoning_benchmark()
        self.assertTrue(bench["fixture_only"])
        self.assertTrue(bench["external_validation_required"])
        report = (ROOT / "scripts" / "benchmark_build.py").read_text(encoding="utf-8")
        self.assertIn("not executed by this stdlib benchmark", report)

    def test_hm_f024_resource_exhaustion_limits(self):
        reg = mesh.WorkerRegistry()
        reg.register("w1", "tok", ["job"])
        sched = mesh.MeshScheduler(reg)
        q = {"max_units": 2, "max_tasks": 1}
        self.assertTrue(sched.dispatch("t1", "job", "w1", "tok", units=1, quota=q)["ok"])
        second = sched.dispatch("t2", "job", "w1", "tok", units=1, quota=q)
        self.assertEqual(second["error"], "quota_exceeded")


if __name__ == "__main__":
    unittest.main()
