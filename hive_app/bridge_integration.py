"""Agent-Bridge / Agent-Bridge Comm federation adapter (WP-HM-006, stdlib only).

Hive Mind keeps its own permanent service identity and delegates governed
execution to Agent-Bridge. Agent-Bridge remains the sole execution authority;
Agent-Bridge Comm remains the durable communication authority. This module uses
the qualified Agent-Bridge HTTP workspace interface (agent-bridge.v1) and is
testable with an injected transport (no network required).
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request

SERVICE_MANIFEST = {
    "schema": "hive.bridge-integration/v1",
    "service_id": "hive-mind",
    "project_id": "HiveMind",
    "protocol_version": "aetherius.federation/v1",
    "capabilities": ["echo.upper", "math.add", "engineering.file_read"],
    "bridge_interface": {
        "protocol": "agent-bridge.v1",
        "health_path": "/health",
        "workspace_read_path": "/v1/workspace/file",
        "auth": "Bearer token via environment/vault reference only",
        "execution_authority": "Agent-Bridge",
        "communication_authority": "Agent-Bridge Comm",
    },
    "authority_boundary": "Hive Mind coordinates/plans/reasons; it never executes tools directly or grants itself capabilities.",
    "comm_integration": {
        "repository": "jayprophit/agent-bridge-comm",
        "durable_records": "issue-backed message queue with stable message IDs and digest correlation",
        "status": "contract-compatible; live queue exchange requires authorized credentials/queue access",
    },
}


class BridgeClient:
    """Minimal signed-request client for Agent-Bridge health/workspace reads."""

    def __init__(self, base_url: str, token: str = "", transport=None, timeout: float = 8.0):
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.transport = transport
        self.timeout = timeout
        self.last_error = ""

    def _get(self, path: str, params: dict | None = None) -> dict:
        url = self.base_url + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        if self.transport is not None:
            return self.transport(url, self.token)
        req = urllib.request.Request(url, method="GET")
        if self.token:
            req.add_header("Authorization", "Bearer " + self.token)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as exc:  # fail closed, do not leak token
            self.last_error = type(exc).__name__
            return {"ok": False, "error": "bridge_unreachable", "detail": type(exc).__name__}

    def health(self) -> dict:
        data = self._get("/health")
        return {"ok": bool(data.get("ok", "status" in data)), "raw": data}

    def workspace_file_read(self, root: str, path: str) -> dict:
        """Read-only engineering capability delegated to Agent-Bridge workspace API."""
        data = self._get("/v1/workspace/file", {"root": root, "path": path})
        if not isinstance(data, dict) or not data.get("ok"):
            return {"ok": False, "error": str(data.get("error", "refused"))[:160],
                    "source_runtime": "Agent-Bridge"}
        content = data.get("content", "")
        return {"ok": True, "path": data.get("path", path), "content": content,
                "bytes": len(content.encode("utf-8")), "source_runtime": "Agent-Bridge",
                "protocol_version": "agent-bridge.v1"}

    def submit_task(self, task_id: str, capability: str, payload: dict, target_project: str = "") -> dict:
        """Structured task delegation record for an upstream federation node.

        Execution is performed by a Hive node's registered handler which calls
        Agent-Bridge; this method validates the envelope before delegation.
        """
        if not task_id or not capability:
            return {"ok": False, "error": "task_id_and_capability_required"}
        return {"ok": True, "record": {"task_id": str(task_id), "capability": str(capability),
                                        "payload": payload, "target_project": target_project,
                                        "protocol_version": SERVICE_MANIFEST["protocol_version"],
                                        "delegate": "registered_hive_node_handler",
                                        "authority": "Agent-Bridge"}}


def service_manifest() -> dict:
    return dict(SERVICE_MANIFEST)
