"""Synthetic trust fixtures only. These are not release approvals."""
import json
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from core.provenance_lineage import LineageError, ProvenanceRegistry
from hive_app.governance import PolicyEngine
from hive_app.intake_gate import IntakeGate
from hive_app.research_evidence import ResearchEvidence


def digest(data):
    return sha256(data).hexdigest()


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.policy = PolicyEngine()
        self.key = "WP-RI-0003"
        self.policy.grant("owner", "intake.review:P0:" + self.key)
        self.domains = {"owner": "operations", "author": "engineering",
                        "peer": "engineering", "reviewer": "external"}
        for actor in self.domains:
            self.policy.register_identity(actor, actor + "-test-token")
        self.gate = IntakeGate(Path(folder.name) / "gate.db", self.policy, "owner")
        self.proofs = {}
        self.flow = self.session(lambda data, proof: self.proofs.get(proof) == data)

    def session(self, verify=None, key=None):
        return ResearchEvidence(self.gate, key or self.key, "a" * 40, producers={"author"},
                                domains=self.domains, receipt_verifier=verify)

    def prepare(self, number="1", outcome="passed"):
        self.assertTrue(self.flow.review("P0", owner_token="owner-test-token", approved=True))
        record = self.flow.prepare("engineering.file_read")
        claims = dict(authority="Agent-Bridge", receipt_id=number, outcome=outcome,
                      task_id=record["task_id"], envelope_sha256=digest(encode(record)),
                      commit=record["payload"]["commit"])
        self.proofs[number] = encode(claims)
        return claims

    def artifacts(self):
        for kind in ("build", "test"):
            self.flow.artifact(kind, "fixture/" + kind, kind.encode(),
                               expected_sha256=digest(kind.encode()), passed=True)

    def review_ready(self):
        self.flow.receive(self.prepare(), "1")
        self.artifacts()
        return self.flow.snapshot()["head"]

    def accept(self, head, actor="reviewer", token=None, evidence=b"review"):
        self.flow.accept(actor, token or actor + "-test-token", reviewed_head=head,
                         evidence_ref="fixture/review", evidence=evidence)

    @patch("urllib.request.urlopen", side_effect=AssertionError("live dispatch"))
    def test_offline_lineage(self, network):
        self.assertFalse(self.flow.review("P0"))
        head = self.review_ready()
        self.policy.grant("reviewer", "intake.accept:" + head + ":" + digest(b"review"))
        self.accept(head)
        data = self.flow.snapshot()
        self.assertFalse(data["dispatch_enabled"])
        self.assertNotIn("-test-token", json.dumps(data))
        registry = ProvenanceRegistry(data["lineage"]["records"])
        registry.verify_chain(expected_head=data["head"])
        events = registry.lineage_for("REQ-RI-0003")
        self.assertEqual([e["evidence_kind"] for e in events],
                         ["proposal", "checklist", "checklist", "delegation",
                          "execution_receipt", "build", "test", "acceptance"])
        self.assertEqual(events[1]["status"], "blocked")
        self.assertEqual(events[-1]["previous_digest"], head)
        self.assertEqual(events[-1]["status"], "independently_accepted")
        self.assertTrue(all(e["research_id"] == "RI-0003" for e in events))
        network.assert_not_called()

    def test_held_and_out_of_order(self):
        with self.assertRaises(LineageError):
            self.session(key="WP-RI-0007")
        with self.assertRaises(LineageError):
            self.flow.prepare("engineering.file_read")
        self.prepare()
        with self.assertRaises(LineageError):
            self.artifacts()

    def test_unverified_receipt(self):
        self.flow = self.session()
        with self.assertRaises(LineageError):
            self.flow.receive(self.prepare(), "1")

    def test_wrong_scope_even_with_matching_fixture_proof(self):
        claims = self.prepare()
        for key in ("authority", "commit", "task_id", "envelope_sha256"):
            changed = dict(claims, **{key: "wrong"})
            self.proofs["changed"] = encode(changed)
            with self.assertRaises(LineageError):
                self.flow.receive(changed, "changed")
        with self.assertRaises(LineageError):
            self.flow.receive(claims, "wrong")

    def test_retry_preserves_failed_receipt(self):
        self.flow.receive(self.prepare(outcome="failed"), "1")
        retry = self.prepare("2")
        with self.assertRaises(LineageError):
            self.flow.receive(dict(retry, receipt_id="1"), "1")
        self.flow.receive(retry, "2")
        self.artifacts()
        records = self.flow.snapshot()["lineage"]["records"]
        self.assertIn("failed", [r["status"] for r in records])

    def test_mismatch_requires_fresh_review_and_execution(self):
        self.flow.receive(self.prepare(), "1")
        with self.assertRaises(LineageError):
            self.flow.artifact("test", "log", b"changed", expected_sha256=digest(b"ok"), passed=True)
        self.assertEqual(self.flow.snapshot()["state"], "proposed")
        with self.assertRaises(LineageError):
            self.artifacts()

    def test_reviewer_identity_boundary_and_scope(self):
        head = self.review_ready()
        cap = "intake.accept:" + head + ":" + digest(b"review")
        with self.assertRaises(LineageError):
            self.accept(head)
        for actor in self.domains:
            self.policy.grant(actor, cap)
        for actor in ("owner", "author", "peer"):
            with self.assertRaises(LineageError):
                self.accept(head, actor)
        for change in (dict(token="wrong"), dict(evidence=b"other")):
            with self.assertRaises(LineageError):
                self.accept(head, **change)
        with self.assertRaises(LineageError):
            self.accept("b" * 64)
        self.policy.revoke("reviewer", cap)
        with self.assertRaises(LineageError):
            self.accept(head)

    def test_unknown_domain_fails_closed(self):
        del self.domains["author"]
        self.flow = self.session(lambda data, proof: self.proofs.get(proof) == data)
        head = self.review_ready()
        self.policy.grant("reviewer", "intake.accept:" + head + ":" + digest(b"review"))
        with self.assertRaises(LineageError):
            self.accept(head)
