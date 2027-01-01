"""Universal installation / dependency register planner (Hive Mind)."""
from __future__ import annotations
import json

PROFILES = {
    "core": ["git", "python", "sqlite"],
    "full-stack": ["node", "postgresql", "openapi"],
    "cloud": ["github-cli", "supabase-cli", "cloudflare-wrangler"],
    "ai": ["onnxruntime", "pytorch", "transformers"],
    "agents": ["mcp-sdk", "agent-bridge", "agent-bridge-comm"],
    "testing": ["pytest", "playwright", "qemu"],
    "embedded": ["arduino-cli", "qemu"],
    "decentralised": ["nostr-sdk", "ipfs-kubo", "libp2p"],
    "security": ["gitleaks", "syft", "cosign"],
}
SOFTWARE = {
    "git": {"source": "official/distro", "scope": "shared", "cost_gbp": 0.0},
    "python": {"source": "official/distro", "scope": "shared", "cost_gbp": 0.0},
    "sqlite": {"source": "stdlib/system", "scope": "embedded", "cost_gbp": 0.0},
    "node": {"source": "official LTS", "scope": "shared", "cost_gbp": 0.0},
    "postgresql": {"source": "official/distro", "scope": "service", "cost_gbp": 0.0},
    "openapi": {"source": "schema standard", "scope": "project", "cost_gbp": 0.0},
    "github-cli": {"source": "github release", "scope": "shared", "cost_gbp": 0.0},
    "supabase-cli": {"source": "official release", "scope": "profile", "cost_gbp": 0.0},
    "cloudflare-wrangler": {"source": "official npm", "scope": "profile", "cost_gbp": 0.0},
    "onnxruntime": {"source": "official pip", "scope": "isolated", "cost_gbp": 0.0},
    "pytorch": {"source": "official pip", "scope": "isolated", "cost_gbp": 0.0},
    "transformers": {"source": "official pip", "scope": "isolated", "cost_gbp": 0.0},
    "mcp-sdk": {"source": "official pip", "scope": "isolated", "cost_gbp": 0.0},
    "agent-bridge": {"source": "authorised internal repo", "scope": "shared", "cost_gbp": 0.0},
    "agent-bridge-comm": {"source": "authorised internal repo", "scope": "shared", "cost_gbp": 0.0},
    "pytest": {"source": "official pip", "scope": "isolated", "cost_gbp": 0.0},
    "playwright": {"source": "official npm/pip", "scope": "isolated", "cost_gbp": 0.0},
    "qemu": {"source": "official/distro", "scope": "profile", "cost_gbp": 0.0},
    "arduino-cli": {"source": "official release", "scope": "profile", "cost_gbp": 0.0},
    "nostr-sdk": {"source": "official package", "scope": "isolated", "cost_gbp": 0.0},
    "ipfs-kubo": {"source": "official release", "scope": "profile", "cost_gbp": 0.0},
    "libp2p": {"source": "official package", "scope": "isolated", "cost_gbp": 0.0},
    "gitleaks": {"source": "official release", "scope": "shared", "cost_gbp": 0.0},
    "syft": {"source": "official release", "scope": "shared", "cost_gbp": 0.0},
    "cosign": {"source": "sigstore release", "scope": "shared", "cost_gbp": 0.0},
}
REQUIRED = ("id", "tool", "version", "status", "licence", "evidence")


class DependencyError(ValueError):
    pass


class DependencyPlan:
    def __init__(self, records=None):
        self._records = {}
        for r in records or []:
            self.add(r)

    def add(self, record):
        if not isinstance(record, dict):
            raise DependencyError("record must be object")
        missing = [k for k in REQUIRED if not record.get(k)]
        if missing:
            raise DependencyError("missing fields: %s" % ",".join(missing))
        if record["tool"] not in SOFTWARE:
            raise DependencyError("unknown tool: %s" % record["tool"])
        if record["id"] in self._records:
            raise DependencyError("duplicate dependency id")
        if record.get("status") in ("verified", "qualified") and not record.get("evidence"):
            raise DependencyError("evidence required for verified/qualified")
        if record.get("cost_gbp", 0.0) != 0.0:
            raise DependencyError("paid dependency requires owner authorisation")
        self._records[record["id"]] = dict(record)

    def plan(self, profile, *, present_tools=()):
        if profile not in PROFILES:
            raise DependencyError("unknown profile")
        present = set(present_tools)
        actions = []
        for tool in PROFILES[profile]:
            spec = SOFTWARE[tool]
            if spec["cost_gbp"] != 0.0:
                raise DependencyError("paid tool blocked")
            if tool in present:
                actions.append({"tool": tool, "action": "verify", "source": spec["source"], "scope": spec["scope"]})
            else:
                actions.append({"tool": tool, "action": "install", "source": spec["source"], "scope": spec["scope"], "version": "pinned-at-install"})
        return {"profile": profile, "dry_run": True, "actions": actions}

    def serialise(self):
        return json.dumps({"schema": "hive-mind.dependency-registry.v1",
                           "records": [self._records[k] for k in sorted(self._records)]},
                          sort_keys=True, separators=(",", ":"))
