"""Independent local Hive Mind node with optional peer federation.

No central authority is required: every node executes local tasks standalone.
Peers are optional; delegation, discovery, permissions, idempotency, evidence
and failure isolation are local per-node records.
"""
from __future__ import annotations
import hashlib, json, os, time
from pathlib import Path

PROTOCOL_VERSION = "aetherius.federation/v1"

class FederationError(ValueError):
    def __init__(self, message, code="federation_error"):
        super().__init__(message); self.code = code

def _sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

class FederationNode:
    def __init__(self, node_id, project_id, capabilities=(), state_file=None, transport=None):
        self.node_id = str(node_id); self.project_id = str(project_id)
        self.capabilities = sorted(set(capabilities)); self.handlers = {}
        self.transport = transport; self.state_file = Path(state_file) if state_file else None
        self.fence = 0; self.tasks = {}; self.peers = {}; self.events = []
        self._load()
    def _load(self):
        if self.state_file and self.state_file.is_file():
            try:
                d = json.loads(self.state_file.read_text(encoding="utf-8"))
                self.fence = int(d.get("fence", 0)); self.tasks = d.get("tasks", {})
                self.peers = d.get("peers", {}); self.events = d.get("events", [])
            except (OSError, ValueError):
                raise FederationError("corrupt node state file", "state_corrupt")
    def _save(self):
        if not self.state_file: return
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.state_file.with_name(self.state_file.name + ".tmp")
        fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            os.write(fd, (json.dumps({"fence": self.fence, "tasks": self.tasks, "peers": self.peers,
                                      "events": self.events[-500:]}, indent=1, sort_keys=True) + "\n").encode())
            os.fsync(fd)
        finally: os.close(fd)
        os.replace(tmp, self.state_file)
    def _event(self, kind, **fields):
        e = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "type": kind, "node": self.node_id}
        e.update(fields); self.events.append(e)
    def register_handler(self, capability, fn):
        self.handlers[capability] = fn
    def discover(self):
        return {"protocol_version": PROTOCOL_VERSION, "node_id": self.node_id,
                "project_id": self.project_id, "capabilities": list(self.capabilities),
                "standalone": True, "transports": ["http"] if self.transport else []}
    def health(self):
        return {"ok": True, "node_id": self.node_id, "project_id": self.project_id,
                "capabilities": list(self.capabilities), "tasks": len(self.tasks), "peers": len(self.peers)}
    def register_peer(self, descriptor, endpoint, trust_token):
        pid = descriptor.get("node_id")
        if not pid or pid == self.node_id: raise FederationError("invalid peer identity", "invalid_peer")
        self.peers[pid] = {"descriptor": descriptor, "endpoint": endpoint.rstrip("/"),
                           "trust_token": str(trust_token), "online": True}
        self._event("peer_registered", peer_id=pid, project=descriptor.get("project_id"))
        self._save(); return dict(self.peers[pid])
    def disconnect_peer(self, peer_id, failed=True):
        if peer_id not in self.peers: raise FederationError("unknown peer", "unknown_peer")
        self.peers[peer_id]["online"] = not failed
        self._event("peer_disconnected" if failed else "peer_reconnected", peer_id=peer_id)
        self._save()
    def _execute_handler(self, task_id, capability, payload):
        if capability not in self.handlers:
            raise FederationError("capability unavailable: " + str(capability), "capability_unavailable")
        out = self.handlers[capability](payload)
        return out
    def _record_task(self, task_id, capability, payload, status, output=None, error=None, origin="local"):
        self.fence += 1
        rec = {"task_id": str(task_id), "capability": capability, "payload_sha256": _sha(payload),
               "status": status, "output": output, "error": error, "origin": origin,
               "fence": self.fence, "node_id": self.node_id, "project_id": self.project_id,
               "evidence": {"input_sha256": _sha(payload), "output_sha256": _sha(output) if output is not None else None}}
        self.tasks[str(task_id)] = rec
        self._event("task_" + status, task_id=str(task_id), capability=capability, origin=origin)
        self._save(); return dict(rec)
    def local_submit(self, task_id, capability, payload):
        tid = str(task_id)
        if tid in self.tasks:
            rec = dict(self.tasks[tid]); rec["duplicate_suppressed"] = True; return rec
        try:
            out = self._execute_handler(tid, capability, payload)
            return self._record_task(tid, capability, payload, "completed", out)
        except FederationError as exc:
            return self._record_task(tid, capability, payload, "failed", error={"code": exc.code, "message": str(exc)})
    def execute_remote(self, task, trusted_tokens):
        if not isinstance(task, dict): raise FederationError("task must be object", "invalid_request")
        token = str(task.get("trust_token", ""))
        if token not in trusted_tokens:
            self._event("permission_refused", task_id=task.get("task_id"), presented=bool(token))
            raise FederationError("permission refused", "permission_denied")
        if task.get("target_node") not in (None, self.node_id):
            raise FederationError("wrong target node", "wrong_target")
        if task.get("target_project") not in (None, self.project_id):
            raise FederationError("wrong target project", "permission_denied")
        # protocol version must be declared and compatible before anything executes
        if task.get("protocol_version") != PROTOCOL_VERSION:
            raise FederationError(
                "unsupported protocol version: " + str(task.get("protocol_version")),
                "protocol_version_unsupported")
        tid = str(task.get("task_id", ""))
        if not tid or task.get("capability") not in self.capabilities:
            raise FederationError("task id or capability invalid", "capability_unavailable")
        if tid in self.tasks:
            rec = dict(self.tasks[tid]); rec["duplicate_suppressed"] = True
            self._event("duplicate_suppressed", task_id=tid); self._save(); return rec
        try:
            out = self._execute_handler(tid, task["capability"], task.get("payload"))
            rec = self._record_task(tid, task["capability"], task.get("payload"), "completed", out, origin="federated")
        except FederationError as exc:
            rec = self._record_task(tid, task["capability"], task.get("payload"), "failed", error={"code": exc.code, "message": str(exc)}, origin="federated")
        return rec
    def delegate(self, peer_id, task_id, capability, payload, timeout=5):
        tid = str(task_id)
        if tid in self.tasks:
            rec = dict(self.tasks[tid]); rec["duplicate_suppressed"] = True; return rec
        peer = self.peers.get(peer_id)
        if not peer:
            return self._record_task(tid, capability, payload, "failed", error={"code": "unknown_peer", "message": peer_id})
        if not peer.get("online"):
            return self._record_task(tid, capability, payload, "failed", error={"code": "peer_offline", "message": peer_id})
        if capability not in (peer["descriptor"].get("capabilities") or []):
            return self._record_task(tid, capability, payload, "failed", error={"code": "capability_unavailable", "message": capability})
        if self.transport is None:
            return self._record_task(tid, capability, payload, "failed", error={"code": "transport_unavailable", "message": "no transport"})
        request = {"protocol_version": PROTOCOL_VERSION, "task_id": tid, "source_node": self.node_id,
                   "source_project": self.project_id, "target_node": peer_id,
                   "target_project": peer["descriptor"].get("project_id"),
                   "capability": capability, "payload": payload, "trust_token": peer["trust_token"]}
        try:
            resp = self.transport.post(peer["endpoint"], "/task", request, timeout=timeout)
        except Exception as exc:  # peer failure isolated locally
            peer["online"] = False
            self._event("peer_failure", peer_id=peer_id, error=type(exc).__name__)
            return self._record_task(tid, capability, payload, "failed",
                                     error={"code": "peer_unreachable", "message": type(exc).__name__}, origin="federated")
        if not isinstance(resp, dict) or resp.get("task_id") != tid:
            return self._record_task(tid, capability, payload, "failed", error={"code": "invalid_response", "message": "protocol mismatch"}, origin="federated")
        rec = {"task_id": tid, "capability": capability, "payload_sha256": _sha(payload),
               "status": resp.get("status", "failed"), "output": resp.get("output"),
               "error": resp.get("error"), "origin": "delegated_to_" + peer_id,
               "fence": resp.get("fence"), "node_id": peer_id, "project_id": resp.get("project_id"),
               "evidence": resp.get("evidence", {}), "duplicate_suppressed": bool(resp.get("duplicate_suppressed"))}
        self.tasks[tid] = rec
        self._event("delegation_" + rec["status"], task_id=tid, peer_id=peer_id, capability=capability)
        self._save(); return dict(rec)
