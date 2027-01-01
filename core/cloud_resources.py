"""Canonical cloud resource registry with fail-closed zero-expenditure gates."""
from __future__ import annotations
import json

STATES = ("candidate", "approved", "configured", "connected",
          "tested", "independently_accepted", "suspended", "retired")
FREE_CLASSES = ("permanent_free", "trial", "credit", "grant", "paid")
REQUIRED = ("id", "provider", "resource", "repository", "purpose",
            "alternative", "expenditure_class", "status")


class CloudRegistryError(ValueError):
    pass


class CloudResourceRegistry:
    def __init__(self, entries=None):
        self._entries = {}
        for e in entries or []:
            self.add(e)

    def add(self, entry):
        if not isinstance(entry, dict):
            raise CloudRegistryError("entry must be object")
        missing = [k for k in REQUIRED if not entry.get(k)]
        if missing:
            raise CloudRegistryError("missing fields: %s" % ",".join(missing))
        if entry["id"] in self._entries:
            raise CloudRegistryError("duplicate resource id")
        if entry["status"] not in STATES:
            raise CloudRegistryError("invalid lifecycle status")
        if entry["expenditure_class"] not in FREE_CLASSES:
            raise CloudRegistryError("invalid expenditure class")
        if entry["expenditure_class"] in ("paid", "trial", "credit") and entry["status"] not in ("candidate", "suspended", "retired"):
            raise CloudRegistryError("non-permanent-free resources require owner approval and cannot advance")
        if entry["status"] in ("tested", "independently_accepted") and not entry.get("evidence_ref"):
            raise CloudRegistryError("qualification evidence required")
        if entry["status"] == "independently_accepted" and not entry.get("acceptor"):
            raise CloudRegistryError("acceptor required for independent acceptance")
        if entry.get("secrets_in_registry"):
            raise CloudRegistryError("secrets must not be stored in registry")
        self._entries[entry["id"]] = dict(entry)

    def get(self, rid):
        try:
            return dict(self._entries[rid])
        except KeyError as exc:
            raise CloudRegistryError("unknown resource") from exc

    def transition(self, rid, new_status):
        e = self.get(rid)
        if new_status not in STATES:
            raise CloudRegistryError("invalid status")
        allowed = {"candidate": {"approved", "retired"},
                   "approved": {"configured", "suspended"},
                   "configured": {"connected", "suspended"},
                   "connected": {"tested", "suspended"},
                   "tested": {"independently_accepted", "suspended"},
                   "suspended": {"approved", "retired"},
                   "independently_accepted": {"suspended", "retired"}}
        if new_status not in allowed.get(e["status"], set()):
            raise CloudRegistryError("invalid lifecycle transition")
        if new_status in ("tested", "independently_accepted") and not e.get("evidence_ref"):
            raise CloudRegistryError("qualification evidence required")
        if new_status == "independently_accepted" and not e.get("acceptor"):
            raise CloudRegistryError("acceptor required")
        if new_status == "approved" and e["expenditure_class"] not in ("permanent_free",):
            raise CloudRegistryError("paid/trial resource requires explicit owner authorisation")
        e["status"] = new_status
        self._entries[rid] = e
        return dict(e)

    def validate(self):
        if not self._entries:
            raise CloudRegistryError("registry empty")
        return {"valid": True, "entries": len(self._entries)}

    def serialise(self):
        return json.dumps({"schema": "hive-mind.cloud-resource-registry.v1",
                           "entries": [self._entries[k] for k in sorted(self._entries)]},
                          sort_keys=True, separators=(",", ":"))
