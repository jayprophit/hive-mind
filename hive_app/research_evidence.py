"""Offline, single-writer evidence session. No transport or dispatch authority."""
from hashlib import sha256
import json
import re

from core.provenance_lineage import LineageError, ProvenanceRegistry
from .bridge_integration import BridgeClient
from .intake_plan import seed_plan


def _hash(data):
    return sha256(data).hexdigest()


def _canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


class ResearchEvidence:
    """Construct in a trusted host; never populate trust settings from a receipt.

    receipt_verifier validates an external proof against the exact canonical
    claims bytes. No verifier means no execution evidence can be admitted.
    domains maps authenticated principals to independently established review
    boundaries. The host supplies the complete producer roster for this revision.
    """

    def __init__(self, gate, package_id, commit, *, producers, domains, receipt_verifier=None):
        package = next((p for p in seed_plan()["packages"]
                        if p["work_package_id"] == package_id), None)
        if not package or not re.fullmatch("[0-9a-f]{40}", commit):
            raise LineageError("unknown package or invalid revision")
        self._gate = gate
        self._verify = receipt_verifier
        self._domains = dict(domains)
        self._producers = frozenset(producers) | {gate.owner}
        if not self._producers - {gate.owner}:
            raise LineageError("distinct execution principal required")
        self._registry = ProvenanceRegistry()
        self._state = "proposed"
        self._artifacts = set()
        self._task = None
        self._seen = set()
        roster = {p: self._domains.get(p) for p in self._producers}
        self._scope = dict(producer_roster_sha256=_hash(_canonical(roster)),
                           repository="jayprophit/hive-mind", commit=commit,
                           requirement_id=package["requirement_id"], work_package_id=package_id,
                           proposal_id=package["proposal_id"], research_id=package["origin_signal"],
                           proposal_sha256=_hash(_canonical(package)))
        self._event("proposal", package["origin_source_ref"], "proposed", _canonical(package))

    def _event(self, kind, ref, status, data, **extra):
        head = self._registry.verify_chain()
        return self._registry.append(dict(
            self._scope, id=f"{self._scope['work_package_id']}:{head['records'] + 1}",
            evidence_kind=kind, evidence_ref=ref, status=status,
            evidence_digest="sha256:" + _hash(data), **extra))

    def _require(self, state):
        if self._state != state:
            raise LineageError("unexpected work-package transition")

    def review(self, priority, *, owner_token=None, approved=False):
        self._require("proposed")
        result = self._gate.review(self._scope["work_package_id"], priority,
                                   owner_token=owner_token, approved=approved)
        allowed = (result["result"] == "awaiting_independent_review"
                   and result["proposal_sha256"] == self._scope["proposal_sha256"])
        self._event("checklist", str(result["attempt"]), "proposed" if allowed else "blocked",
                    _canonical(result), reasons=result["reasons"], priority=priority)
        if allowed:
            self._state = "reviewed"
        return allowed

    def prepare(self, capability):
        self._require("reviewed")
        # submit_task only constructs an envelope. Forbid network even in tests.
        def offline(*args):
            raise LineageError("dispatch disabled")

        task_id = self._scope["work_package_id"] + ":" + self._registry.verify_chain()["head"]
        envelope = BridgeClient("", transport=offline).submit_task(
            task_id, capability, dict(self._scope), target_project="HiveMind")
        if not envelope["ok"]:
            raise LineageError("invalid delegation")
        record = envelope["record"]
        self._event("delegation", task_id, "proposed", _canonical(record))
        self._task = dict(task_id=task_id, envelope_sha256=_hash(_canonical(record)))
        self._state = "awaiting_receipt"
        return record

    def receive(self, claims, proof):
        self._require("awaiting_receipt")
        expected = dict(self._task, authority="Agent-Bridge", commit=self._scope["commit"])
        if (not isinstance(claims, dict) or set(claims) != set(expected) | {"receipt_id", "outcome"}
                or any(claims[k] != v for k, v in expected.items())
                or claims["outcome"] not in ("passed", "failed")
                or not isinstance(claims["receipt_id"], str) or not claims["receipt_id"].strip()
                or claims["receipt_id"] in self._seen):
            raise LineageError("unmatched receipt")
        data = _canonical(claims)
        if self._verify is None or self._verify(data, proof) is not True:
            raise LineageError("unverified receipt")
        passed = claims["outcome"] == "passed"
        self._event("execution_receipt", claims["receipt_id"], "implemented" if passed else "failed",
                    data, task_id=self._task["task_id"], envelope_sha256=self._task["envelope_sha256"])
        self._seen.add(claims["receipt_id"])
        self._state = "executed" if passed else "proposed"

    def artifact(self, kind, ref, content, *, expected_sha256, passed):
        self._require("executed")
        if (kind not in ("test", "build") or kind in self._artifacts
                or not isinstance(content, bytes) or not content or type(passed) is not bool):
            raise LineageError("invalid artifact")
        matches = _hash(content) == expected_sha256
        status = ("tested" if kind == "test" else "implemented") if passed and matches else "failed"
        self._event(kind, ref, status, content, task_id=self._task["task_id"], digest_matches=matches)
        if status == "failed":
            self._state = "proposed"
            self._artifacts.clear()
            if not matches:
                raise LineageError("artifact digest mismatch")
            return
        self._artifacts.add(kind)
        if self._artifacts == {"test", "build"}:
            self._state = "awaiting_independent_review"

    def accept(self, reviewer, token, *, reviewed_head, evidence_ref, evidence):
        self._require("awaiting_independent_review")
        self._registry.verify_chain(expected_head=reviewed_head)
        policy = self._gate.policy
        principals = self._producers | {reviewer}
        if (not isinstance(reviewed_head, str) or not reviewed_head or not isinstance(reviewer, str)
                or not reviewer.strip() or policy.require_auth is not True or reviewer in self._producers
                or any(not isinstance(self._domains.get(p), str) or not self._domains[p].strip()
                       for p in principals)
                or self._domains[reviewer].strip().casefold() in {
                    self._domains[p].strip().casefold() for p in self._producers}
                or not isinstance(evidence, bytes) or not evidence):
            raise LineageError("independence or review evidence missing")
        # An external administrator must grant authority for this exact review.
        capability = "intake.accept:" + reviewed_head + ":" + _hash(evidence)
        check = policy.check(reviewer, capability, auth_token=token)
        if not check["authenticated"] or not check["allowed"]:
            raise LineageError("reviewer not authorised")
        self._event("acceptance", evidence_ref, "independently_accepted", evidence,
                    acceptor=reviewer, reviewed_head=reviewed_head)
        self._state = "independently_accepted"

    def snapshot(self):
        return dict(state=self._state, dispatch_enabled=False, head=self._registry.verify_chain()["head"],
                    lineage=json.loads(self._registry.serialise()))
