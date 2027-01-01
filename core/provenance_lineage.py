"""Append-only provenance and evidence lineage registry (RI-0003/RI-0005)."""
from __future__ import annotations
from copy import deepcopy
import hashlib
import json

STATUSES = {"proposed", "implemented", "tested", "published",
            "independently_accepted", "rejected", "blocked", "failed"}
REQUIRED = ("id", "requirement_id", "work_package_id", "repository",
            "commit", "evidence_kind", "evidence_ref", "status")


class LineageError(ValueError):
    pass


class ProvenanceRegistry:
    """Record evidence claims. A name alone does not authenticate a reviewer.

    Chain checks establish internal consistency. Retain a trusted head separately
    to detect truncation or replacement of the entire history.
    """

    def __init__(self, records=None):
        self._records = {}
        self._digests = []
        for r in records or []:
            self.append(r)

    @staticmethod
    def _digest(record, previous):
        payload = {"record": {k: record[k] for k in sorted(record)},
                   "previous": previous}
        return hashlib.sha256(json.dumps(payload, sort_keys=True,
                                         separators=(",", ":")).encode()).hexdigest()

    def append(self, record):
        if not isinstance(record, dict):
            raise LineageError("record must be object")
        missing = [k for k in REQUIRED if not isinstance(record.get(k), str) or not record[k].strip()]
        if missing:
            raise LineageError("missing fields: %s" % ",".join(missing))
        if record["status"] not in STATUSES:
            raise LineageError("invalid status")
        if record["evidence_kind"] in ("test", "build", "artifact") and not (
                isinstance(record.get("evidence_digest"), str) and record["evidence_digest"].strip()):
            raise LineageError("evidence_digest required for this evidence_kind")
        if record["status"] == "independently_accepted" and not (
                isinstance(record.get("acceptor"), str) and record["acceptor"].strip()):
            raise LineageError("acceptor required for independent acceptance")
        previous = self._digests[-1] if self._digests else ""
        # Saved records carry both fields. Never silently repair a broken link.
        saved = "digest" in record or "previous_digest" in record
        clean = deepcopy(record)
        supplied = clean.pop("digest", None)
        if saved and clean.get("previous_digest") != previous:
            raise LineageError("previous digest mismatch")
        clean["previous_digest"] = previous
        digest = self._digest(clean, previous)
        if saved and supplied != digest:
            raise LineageError("record digest mismatch")
        clean["digest"] = digest
        if clean["id"] in self._records:
            raise LineageError("duplicate record id")
        self._records[clean["id"]] = clean
        self._digests.append(digest)
        return digest

    def get(self, record_id):
        try:
            return deepcopy(self._records[record_id])
        except KeyError as exc:
            raise LineageError("unknown record id") from exc

    def verify_chain(self, *, expected_head=None):
        if len(self._records) != len(self._digests):
            raise LineageError("record count mismatch")
        previous = ""
        for (key, rec), digest in zip(self._records.items(), self._digests):
            payload = {k: v for k, v in rec.items() if k != "digest"}
            if (rec.get("id") != key or rec.get("digest") != digest
                    or rec.get("previous_digest") != previous
                    or self._digest(payload, previous) != digest):
                raise LineageError("chain verification failed")
            previous = digest
        if expected_head is not None and previous != expected_head:
            raise LineageError("unexpected chain head")
        return {"valid": True, "records": len(self._digests), "head": previous}

    def lineage_for(self, requirement_id):
        return [deepcopy(r) for r in self._records.values()
                if r["requirement_id"] == requirement_id]

    def serialise(self):
        self.verify_chain()
        return json.dumps({"schema": "hive-mind.provenance-lineage.v1",
                           "records": list(self._records.values())},
                          sort_keys=True, separators=(",", ":"))
