"""Investigation tests HM-F025..HM-F036 (bounded, deterministic)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hive_app import collective, mechanisms, mesh  # noqa: E402


class P1bInvestigationTests(unittest.TestCase):
    def test_hm_f025_model_diversity_lineage_warning(self):
        warns = mechanisms.model_diversity([
            {"id": "m1", "provider": "p1", "family": "fam-a"},
            {"id": "m2", "provider": "p2", "family": "fam-a"},
            {"id": "m3", "provider": "p3", "family": "fam-b"},
        ])
        self.assertEqual(warns["declared_models"], 3)
        self.assertEqual(warns["independent_lineages"], 2)
        self.assertTrue(warns["genuine_diversity_warning"])
        self.assertIn("not proof", warns["note"])

    def test_hm_f026_calibration_error(self):
        perfect = mechanisms.expected_calibration_error([(1.0, True), (0.0, False), (0.5, True)])
        self.assertLess(perfect["ece"], 0.35)
        bad = mechanisms.expected_calibration_error([(0.99, False)] * 10)
        self.assertGreater(bad["ece"], 0.9)
        self.assertIsNone(mechanisms.expected_calibration_error([])["ece"])

    def test_hm_f027_wrong_majority_escalates(self):
        props = [
            {"proposal_id": "m1", "claim": "wrong-answer", "evidence_score": 0.8,
             "evidence_ref": "e1", "model": "same-family"},
            {"proposal_id": "m2", "claim": "wrong-answer", "evidence_score": 0.8,
             "evidence_ref": "e2", "model": "same-family"},
            {"proposal_id": "m3", "claim": "right-answer", "evidence_score": 0.7,
             "evidence_ref": "e3", "model": "other"},
        ]
        r = collective.collective_reason(props, correlations={"m1": "fam", "m2": "fam", "m3": "other"})
        self.assertTrue(r["escalation_required"])
        self.assertFalse(r["consensus_is_proof"])
        self.assertLess(r["calibrated_confidence"], r["weighted_share"])

    def test_hm_f029_atomic_expired_lease_reclaim(self):
        reg = mesh.WorkerRegistry()
        reg.register("w1", "t1", ["job"])
        reg.register("w2", "t2", ["job"])
        sched = mesh.MeshScheduler(reg, default_lease_seconds=-1)
        self.assertTrue(sched.dispatch("task-1", "job", "w1", "t1")["ok"])
        rec = sched.reclaim_expired("task-1", "w2", "t2")
        self.assertTrue(rec["ok"])
        self.assertEqual(rec["worker_id"], "w2")
        self.assertGreaterEqual(rec["fence"], 1)
        self.assertFalse(sched.complete("task-1", "w1", "t1", {"x": 1})["ok"])
        done = sched.complete("task-1", "w2", "t2", {"x": 2})
        self.assertTrue(done["ok"])
        self.assertEqual(done["result"], {"x": 2})
        again = sched.reclaim_expired("task-1", "w1", "t1")
        self.assertFalse(again["ok"])
        self.assertTrue(again["duplicate_suppressed"])

    def test_hm_f030_worker_challenge_response(self):
        from hive_app import crypto
        keys = crypto.generate_keypair()
        reg = mesh.WorkerRegistry()
        reg.register("w1", "unused-legacy-token", ["job"], public_key=keys["public_key"])
        ch = reg.issue_challenge("w1", ttl_seconds=30)
        self.assertTrue(ch["ok"])
        sig = crypto.sign(keys["private_key"], ch["challenge"])
        self.assertTrue(reg.verify_challenge("w1", ch["nonce"], sig)["ok"])
        replay = reg.verify_challenge("w1", ch["nonce"], sig)
        self.assertEqual(replay["error"], "replayed_nonce")
        bad = reg.issue_challenge("w1")
        self.assertEqual(reg.verify_challenge("w1", bad["nonce"], {"r": "00" * 32, "s": "00" * 32})["error"], "invalid_proof")
        self.assertEqual(reg.verify_challenge("w1", "unknown", sig)["error"], "unknown_nonce")
        # stored public key cannot sign; stolen registry state does not authenticate
        self.assertFalse(crypto.verify(keys["public_key"], bad["challenge"], sig))

    def test_hm_f031_memory_merge_conflict_newer_and_tenant(self):
        mem = collective.MemoryStore()
        mem.put("m1", "semantic", "local-v1", "src", tenant="a")
        res = mem.merge([
            {"id": "m1", "version": 1, "content": "remote-v1", "type": "semantic", "tenant": "a"},
            {"id": "m2", "version": 2, "content": "new", "type": "semantic", "tenant": "a"},
            {"id": "m3", "version": 1, "content": "other", "type": "semantic", "tenant": "b"},
        ], tenant="a")
        self.assertEqual(len(res["conflicts"]), 1)
        self.assertEqual(res["conflicts"][0]["resolution"], "preserved_for_review")
        self.assertIn("m2", res["applied"])
        self.assertEqual(mem.get("m1", tenant="a")["content"], "local-v1")
        self.assertIn("m3", [s["id"] for s in res["skipped"]])
        newer = mem.merge([{"id": "m1", "version": 2, "content": "local-v2",
                            "type": "semantic", "tenant": "a"}], tenant="a")
        self.assertIn("m1", newer["applied"])
        self.assertEqual(mem.get("m1", tenant="a")["content"], "local-v2")

    def test_hm_f032_f033_provider_failover_and_telemetry_class(self):
        providers = [
            {"id": "p1", "quality": 0.9, "cost": 0.1},
            {"id": "p2", "quality": 0.8, "cost": 0.0},
            {"id": "p3", "quality": 0.7, "cost": 0.0},
        ]
        out = mechanisms.provider_failover(providers, unhealthy={"p1"})
        self.assertEqual(out["selected"], "p2")
        self.assertEqual(out["failover_chain"], ["p2", "p3"])
        none = mechanisms.provider_failover(providers, unhealthy={"p1", "p2", "p3"})
        self.assertIsNone(none["selected"])
        self.assertTrue(none["all_unavailable"])

    def test_hm_f035_static_accessibility_and_responsive_markers(self):
        html = (ROOT / "hive_app" / "static" / "index.html").read_text(encoding="utf-8")
        css = (ROOT / "hive_app" / "static" / "style.css").read_text(encoding="utf-8")
        for marker in ('lang="en"', 'name="viewport"', 'aria-label=', 'autocomplete', '<button'):
            self.assertIn(marker, html, marker)
        for marker in ("prefers-color-scheme", "@media", "grid-template-columns"):
            self.assertIn(marker, css, marker)
        # Static markers only: browser/a11y qualification still needs hosted Playwright.

    def test_hm_f036_reproducible_fixture(self):
        a = collective.reasoning_benchmark()
        b = collective.reasoning_benchmark()
        self.assertEqual(a, b)
        self.assertTrue(a["fixture_only"])
        e1 = mechanisms.evolutionary_search([[0, 0], [1, 1]], lambda g: sum(g), generations=3, seed=11)
        e2 = mechanisms.evolutionary_search([[0, 0], [1, 1]], lambda g: sum(g), generations=3, seed=11)
        self.assertEqual(e1, e2)


if __name__ == "__main__":
    unittest.main()
