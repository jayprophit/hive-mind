"""Research intake register for Hive Mind (no automatic external ingestion).

Captures provenance, rights, reliability, candidate mechanism and decision.
Never copies external code and never treats unverified claims as facts.
"""
from __future__ import annotations
import json

SOURCE_TYPES = {"standard", "paper", "patent", "docs", "open_source", "vendor_claim",
                "journalism", "fiction", "history", "unverified_narrative", "other"}
DECISIONS = {"adopt_pattern", "experiment", "reference_only", "reject", "needs_legal_review"}
RELIABILITY = {"high", "medium", "low", "unverified"}
REQUIRED = ("id", "title", "source_type", "source_ref", "retrieved_at",
            "reliability", "license_review", "summary", "mechanism", "decision")


class IntakeError(ValueError):
    pass


class ResearchIntake:
    def __init__(self, entries=None):
        self._entries = {}
        for e in entries or []:
            self.add(e)

    def add(self, entry):
        if not isinstance(entry, dict):
            raise IntakeError("entry must be an object")
        missing = [k for k in REQUIRED if not isinstance(entry.get(k), str) or not entry[k].strip()]
        if missing:
            raise IntakeError("missing fields: %s" % ", ".join(missing))
        if entry["id"] in self._entries:
            raise IntakeError("duplicate work id: %s" % entry["id"])
        if entry["source_type"] not in SOURCE_TYPES:
            raise IntakeError("invalid source_type")
        if entry["reliability"] not in RELIABILITY:
            raise IntakeError("invalid reliability")
        if entry["decision"] not in DECISIONS:
            raise IntakeError("invalid decision")
        if entry["source_type"] == "fiction" and entry["decision"] != "reference_only":
            raise IntakeError("fiction is reference-only")
        if type(entry.get("verified_fact", False)) is not bool:
            raise IntakeError("verified_fact must be boolean")
        if entry["reliability"] == "unverified" and entry.get("verified_fact"):
            raise IntakeError("unverified source cannot assert a fact")
        if entry["source_type"] == "unverified_narrative" and entry["decision"] in ("adopt_pattern", "experiment"):
            raise IntakeError("unverified narrative cannot be adopted as fact")
        # Facts must be separated from claims; only verified standards/papers may mark verified_fact.
        if entry.get("verified_fact") and entry["source_type"] not in ("standard", "paper", "docs"):
            raise IntakeError("verified_fact not allowed for this source type")
        self._entries[entry["id"]] = dict(entry)

    def get(self, work_id):
        try:
            return dict(self._entries[work_id])
        except KeyError as exc:
            raise IntakeError("unknown work id") from exc

    def score(self, work_id):
        e = self.get(work_id)
        impact = e.get("impact", 3)
        effort = e.get("effort", 3)
        risk = e.get("risk", 3)
        if not all(type(x) is int and 1 <= x <= 5 for x in (impact, effort, risk)):
            raise IntakeError("scores must be integers 1..5")
        return round((impact * 2) / (effort + risk), 3)

    def validate(self):
        if not self._entries:
            raise IntakeError("register is empty")
        for work_id in self._entries:
            self.score(work_id)
        return {"valid": True, "entries": len(self._entries)}

    def serialise(self):
        return json.dumps({"schema": "hive-mind.research-intake.v1",
                           "entries": [self._entries[k] for k in sorted(self._entries)]},
                          sort_keys=True, separators=(",", ":"), ensure_ascii=True)
