"""Append-only provenance and evidence lineage registry (RI-0003/RI-0005)."""
from __future__ import annotations
import hashlib, jsoj

STATUSES = {"proposed", "implemented", "tested", "published",
            "independently_accepted", "rejected", "blocked"}
REQUIRED = ("id", "requirement_id", "work_package_id", "repository",
            "commit", "evidence_kind", "evidence_ref", "status")


class LineageError(ValueError):
    pass


class ProvenanceRegistry:
    """Immutable event records linked by digest; no deletion or silent rewrite."""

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
        missing = [k for k in REQUIRED if not record.get(k)]
        if missing:
            raise LineageError("missing fields: %s" % ",".join(missing))
        if record["status"] not in STATUSES:
            raise LineageError("invalid status")
        if record["evidence_kind"] in ("test", "build", "artifact") and not record.get("evidence_digest"):
            raise LineageError("evidence_digest required for this evidence_kind")
        if record["status"] == "independently_accepted" and not record.get("acceptor"):
            raise LineageError("acceptor required for independent acceptance")
        previous = self._digests[-1] if self._digests else ""
        clean = dict(record)
        clean["previous_digest"] = previous
        digest = self._digest(clean, previous)
        clean["digest"] = digest
        if clean["id"] in self._records:
            raise LineageError("duplicate record id")
        self._records[clean["id"]] = clean
        self._digests.append(digest)
        return digest

    def get(self, record_id):
        try:
            return dict(self._records[record_id])
        except KeyError as exc:
            raise LineageError("unknown record id") from exc

    def verify_chain(self):
        previous = ""
        for digest in self._digests:
            rec = next(r for r in self._records.values() if r["digest"] == digest)
            expected = self._digest({k: v for k, v in rec.items() if k not in ("digest",)},
                                    rec.get("previous_digest", ""))
            if rec.get("previous_digest") != previous or expected != digest:
                raise LineageError("chain verification failed")
            previous = digest
        return {"valid": True, "records": len(self._digests), "head": previous}

    def lineage_for(self, requirement_id):
        return [dict(r) for r in self._records.values()
                if r["requirement_id"] == requirement_id]

    def serialise(self):
        return json.dumps({"schema": "hive-mind.provenance-lineage.v1",
                           "records": list(self._records.values())},
                          sort_keys=True, separators=(",", ":"))
