"""Research pipeline, collective intelligence, governance and bridge tests."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hive_app import bridge_integration, collective, governance, research, service  # noqa: E402


class ResearchPipelineTests(unittest.TestCase):
    def test_ingest_validation_and_dedup(self):
        base = {"id": "sig-test-1", "title": "Test signal", "domain": "physics",
                "source_ref": "Author — Work (2020)", "epistemic_status": "hypothesis"}
        self.assertEqual(research.ingest(base)["status"], "ingested")
        self.assertEqual(research.ingest(base, existing=[base])["status"], "duplicate")
        dup_ref = dict(base, id="sig-test-2")
        self.assertEqual(research.ingest(dup_ref, existing=[base])["status"], "duplicate")
        self.assertEqual(research.ingest({"id": "x"})["status"], "rejected")

    def test_pipeline_proposals_trace_to_source_and_stay_unverified(self):
        summary = research.pipeline_summary(limit=3)
        self.assertEqual(summary["schema"], "hive.research.pipeline/v1")
        self.assertEqual(len(summary["stages"]), 10)
        self.assertEqual(len(summary["proposals"]), 3)
        for p in summary["proposals"]:
            self.assertTrue(p["origin_signal"])
            self.assertTrue(p["origin_source_ref"])
            self.assertFalse(p["is_verified_discovery"])
            self.assertEqual(p["status"], "proposed_unverified")
            self.assertTrue(p["experiment_plan"]["requires_human_approval"])
            self.assertIn("priority_score", p)

    def test_verification_records_failure_and_keeps_provenance(self):
        proposal = research.generate_proposal({
            "id": "sig-v", "title": "Verify me", "domain": "engineering",
            "source_ref": "Test — Verify (2026)", "epistemic_status": "engineering_practice",
            "hive_mind_application": "Add a bounded check.",
        })
        failed = research.record_verification(proposal, False, "run/123")
        self.assertEqual(failed["verification_status"], "failed")
        self.assertTrue(failed["learning_record"]["preserve_failure"])
        self.assertFalse(failed["learning_record"]["is_verified_discovery"])
        passed = research.record_verification(
            dict(proposal, evidence_score=0.9), True, "run/124")
        self.assertEqual(passed["verification_status"], "verified")
        self.assertTrue(passed["learning_record"]["is_verified_discovery"])


class CollectiveTests(unittest.TestCase):
    def test_agent_registry_discovery_and_team(self):
        reg = collective.AgentRegistry()
        reg.register("a1", "researcher", ["search", "reason"])
        reg.register("a2", "coder", ["code", "reason"])
        reg.register("a3", "reviewer", ["review"])
        self.assertEqual(len(reg.discover(capability="reason")), 2)
        team = reg.assemble_team(["search", "code", "review"])
        self.assertTrue(team["complete"])
        self.assertEqual(len(team["team"]), 3)
        missing = reg.assemble_team(["quantum"])
        self.assertFalse(missing["complete"])
        self.assertEqual(missing["uncovered"], ["quantum"])

    def test_task_board_dependencies_and_balance(self):
        board = collective.TaskBoard()
        board.add("t2", priority=9, depends_on=["t1"], capability="w1")
        board.add("t1", priority=1, capability="w1")
        result = board.schedule({"w1": 1, "w2": 1})
        self.assertEqual(result["ordered"], ["t1", "t2"])
        self.assertEqual(result["blocked"], [])

    def test_memory_types_versioning_correction_and_retention(self):
        mem = collective.MemoryStore(max_entries=3)
        mem.put("m1", "semantic", "v1", "atlas", confidence=0.8)
        rec = mem.put("m1", "semantic", "v2", "atlas", confidence=0.9)
        self.assertEqual(rec["version"], 2)
        self.assertEqual(rec["supersedes"], "v1")
        self.assertEqual(rec["modification_kind"], "memory_update")
        self.assertFalse(rec["model_finetune_performed"])
        fixed = mem.correct("m1", "v3", "contradiction found", "review")
        self.assertEqual(fixed["version"], 3)
        self.assertEqual(fixed["correction_reason"], "contradiction found")
        for i in range(4):
            mem.put("tmp%d" % i, "episodic", i, "test")
        self.assertLessEqual(len(mem.query()), 3)
        self.assertEqual(mem.export()["schema"], "hive.memory/v1")
        with self.assertRaises(ValueError):
            mem.put("bad", "unknown_type", "x", "test")

    def test_collective_reasoning_preserves_disagreement(self):
        proposals = [
            {"proposal_id": "p1", "claim": "use-cache", "evidence_score": 0.9, "evidence_ref": "e1"},
            {"proposal_id": "p2", "claim": "use-cache", "evidence_score": 0.8, "evidence_ref": "e2"},
            {"proposal_id": "p3", "claim": "avoid-cache", "evidence_score": 0.6, "evidence_ref": "e3",
             "contested": True},
        ]
        result = collective.collective_reason(proposals, quorum=0.6)
        self.assertEqual(result["consensus"], "use-cache")
        self.assertTrue(result["quorum_met"])
        self.assertFalse(result["consensus_is_proof"])
        self.assertTrue(result["requires_independent_review"])
        self.assertEqual(len(result["disagreement_preserved"]), 1)
        self.assertEqual(result["contested_preserved"], ["p3"])
        flags = collective.critique({"proposal_id": "x", "claim": "c", "confidence": 0.95})
        self.assertIn("missing_evidence_reference", flags["flags"])
        self.assertTrue(collective.detect_contradictions([
            {"proposal_id": "a", "topic": "t", "polarity": "pro"},
            {"proposal_id": "b", "topic": "t", "polarity": "con"},
        ]))

    def test_reasoning_fixture_and_status(self):
        bench = collective.reasoning_benchmark()
        self.assertFalse(bench["consensus_is_proof"])
        self.assertGreaterEqual(bench["collective_accuracy"], bench["individual_accuracy"])
        status = collective.collective_status()
        self.assertEqual(status["schema"], "hive.collective/v1")
        self.assertIn("collective_memory", status["layers"])
        self.assertIn("authority_boundary", status)


class GovernanceTests(unittest.TestCase):
    def test_permissions_approval_budget_revocation_and_audit(self):
        pe = governance.PolicyEngine()
        pe.register_identity("a1", "secret-a1")
        pe.define_role("worker", ["read", "delegate"])
        pe.grant("a1", "delegate", budget=10, requires_approval=True)
        denied = pe.check("a1", "delegate", auth_token="secret-a1", estimated_cost=5)
        self.assertFalse(denied["allowed"])
        self.assertIn("approval_required", denied["reasons"])
        ok = pe.check("a1", "delegate", auth_token="secret-a1", approved=True, estimated_cost=5)
        self.assertTrue(ok["allowed"])
        over = pe.check("a1", "delegate", auth_token="secret-a1", approved=True, estimated_cost=99)
        self.assertIn("budget_exceeded", over["reasons"])
        pe.revoke("a1", "delegate")
        revoked = pe.check("a1", "delegate", auth_token="secret-a1", approved=True, estimated_cost=1)
        self.assertIn("revoked", revoked["reasons"])
        not_granted = pe.check("a2", "delegate")
        self.assertIn("not_granted", not_granted["reasons"])
        self.assertIn("unauthenticated", not_granted["reasons"])
        self.assertTrue(not_granted["untrusted_content_cannot_grant_authority"])
        self.assertGreaterEqual(len(pe.audit_log), 5)
        summary = governance.policy_summary()
        self.assertEqual(summary["schema"], "hive.governance/v1")
        self.assertTrue(summary["mechanisms"]["untrusted_content"])


class BridgeIntegrationTests(unittest.TestCase):
    def test_manifest_and_fake_transport_read(self):
        manifest = bridge_integration.service_manifest()
        self.assertEqual(manifest["service_id"], "hive-mind")
        self.assertEqual(manifest["bridge_interface"]["execution_authority"], "Agent-Bridge")
        seen = {}

        def fake_transport(url, token):
            seen["url"] = url
            seen["token"] = token
            if url.endswith("/health"):
                return {"ok": True, "status": "healthy"}
            return {"ok": True, "path": "manifest.json", "content": "hello-hive"}

        client = bridge_integration.BridgeClient("http://127.0.0.1:9", "test-token", transport=fake_transport)
        self.assertTrue(client.health()["ok"])
        read = client.workspace_file_read("/tmp/ws", "manifest.json")
        self.assertTrue(read["ok"])
        self.assertEqual(read["source_runtime"], "Agent-Bridge")
        self.assertEqual(read["sha256"] if "sha256" in read else len(read["content"]), len("hello-hive"))
        self.assertIn("/v1/workspace/file?", seen["url"])
        self.assertEqual(seen["token"], "test-token")
        bad = bridge_integration.BridgeClient("http://127.0.0.1:9", "",
                                              transport=lambda u, t: {"ok": False, "error": "refused"})
        refused = bad.workspace_file_read("/tmp", "x")
        self.assertFalse(refused["ok"])
        self.assertEqual(refused["source_runtime"], "Agent-Bridge")
        self.assertFalse(client.submit_task("", "x", {})["ok"])


class ApiIntegrationTests(unittest.TestCase):
    def test_new_endpoints_and_v1_alias_and_export(self):
        for path in ("/api/research?limit=2", "/api/collective", "/api/governance",
                     "/api/bridge", "/api/export", "/api/v1/health", "/api/v1/atlas/stats"):
            status, ctype, body, _ = service.dispatch("GET", path)
            self.assertEqual(status, 200, path)
            self.assertIn("application/json", ctype)
            json.loads(body)
        status, _, body, _ = service.dispatch("GET", "/api/research?limit=2")
        self.assertEqual(len(json.loads(body)["proposals"]), 2)
        status, _, body, _ = service.dispatch("GET", "/api/export")
        export = json.loads(body)
        self.assertEqual(export["schema"], "hive.export/v1")
        self.assertEqual(export["atlas"]["schema"], "hive.atlas/v1")
        self.assertGreaterEqual(export["atlas"]["domain_count"], 40)
        status, _, _, _ = service.dispatch("POST", "/api/research")
        self.assertEqual(status, 405)


if __name__ == "__main__":
    unittest.main()
