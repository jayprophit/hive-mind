"""Independent local Hive Mind node with durable, identity-bound task claims.

A node retains its own task authority. An ambiguous dispatch is never replayed
automatically, even after process loss. Local in-memory nodes are supported
but make no restart durability claim.
"""
from __future__ import annotations
import contextlib
import copy
import hashlib
import json
import math
import os
import secrets
import tempfile
import threading
import time
from pathlib import Path

PROTOCOL_VERSION = "aetherius.federation/v1"


class FederationError(ValueError):
    def __init__(self, message, code="federation_error"):
        super().__init__(message)
        self.code = code


def _sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def _snapshot(value):
    """Detach a strict JSON value without coercing caller-owned Python objects."""
    kind = type(value)
    if value is None or kind in (str, int, bool):
        return value
    if kind is float:
        if not math.isfinite(value):
            raise ValueError("nonfinite JSON number")
        return value
    if kind is list:
        return [_snapshot(item) for item in value]
    if kind is dict and all(type(key) is str for key in value):
        return {key: _snapshot(item) for key, item in value.items()}
    raise ValueError("only JSON values with string object keys are supported")


def _strict_loads(raw):
    def object_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON object key")
            result[key] = value
        return result
    return _snapshot(json.loads(raw, object_pairs_hook=object_pairs))


def _request_snapshot(value):
    try:
        snap = _snapshot(value)
        _sha(snap)  # also prove canonical serialization before reserving a task
        return snap
    except (ValueError, TypeError, RuntimeError, OverflowError) as exc:
        raise FederationError("invalid JSON request", "invalid_request") from exc


@contextlib.contextmanager
def _file_lock(path, timeout=10.0):
    fd = os.open(str(path), os.O_CREAT | os.O_RDWR, 0o600)
    locked = False
    try:
        if os.name == "nt":
            import msvcrt
            if os.fstat(fd).st_size == 0:
                os.write(fd, b"0")
            def acquire():
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            def release():
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            def acquire():
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            def release():
                fcntl.flock(fd, fcntl.LOCK_UN)
        deadline = time.monotonic() + timeout
        while not locked:
            try:
                acquire()
                locked = True
            except OSError:
                if time.monotonic() >= deadline:
                    raise FederationError("node state lock unavailable", "state_locked")
                time.sleep(0.02)
        yield
    finally:
        try:
            if locked:
                release()
        finally:
            os.close(fd)


def _atomic_json(path, value):
    fd, tmp = tempfile.mkstemp(prefix=".hive-state-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(value, f, sort_keys=True, allow_nan=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
        if os.name != "nt":
            dfd = os.open(str(path.parent), os.O_RDONLY)
            try:
                os.fsync(dfd)
            finally:
                os.close(dfd)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


class FederationNode:
    def __init__(self, node_id, project_id, capabilities=(), state_file=None, transport=None):
        self.node_id = str(node_id); self.project_id = str(project_id)
        self.capabilities = sorted(set(capabilities)); self.handlers = {}
        self.transport = transport
        self.state_file = Path(state_file).resolve() if state_file else None
        self._lock = threading.RLock()
        self.fence = 0; self.tasks = {}; self.peers = {}; self.events = []
        if self.state_file:
            self.state_file.parent.mkdir(parents=True, exist_ok=True)
            self._marker = self.state_file.with_name(self.state_file.name + ".initialized")
            self._lock_path = self.state_file.with_name(self.state_file.name + ".lock")
            with self._guard(initialise=True):
                pass

    @contextlib.contextmanager
    def _guard(self, initialise=False):
        with self._lock:
            if self.state_file is None:
                yield
            else:
                with _file_lock(self._lock_path):
                    self._load(initialise=initialise)
                    yield

    def _load(self, initialise=False):
        try:
            raw = self.state_file.read_text(encoding="utf-8")
        except FileNotFoundError:
            if not initialise or self._marker.exists():
                raise FederationError("initialized node state missing", "state_missing")
            self._save()
            raw = self.state_file.read_text(encoding="utf-8")
        try:
            d = _strict_loads(raw)
            if (not isinstance(d, dict) or not isinstance(d.get("tasks"), dict)
                    or not isinstance(d.get("peers"), dict) or not isinstance(d.get("events"), list)
                    or type(d.get("fence")) is not int or d["fence"] < 0
                    or any(not isinstance(v, dict) for v in d["tasks"].values())):
                raise ValueError("invalid state shape")
            if (d.get("node_id", self.node_id) != self.node_id
                    or d.get("project_id", self.project_id) != self.project_id):
                raise ValueError("state belongs to a different node")
            self.fence = d["fence"]; self.tasks = d["tasks"]
            self.peers = d["peers"]; self.events = d["events"]
        except (OSError, ValueError, TypeError, RuntimeError):
            raise FederationError("corrupt or mismatched node state file", "state_corrupt")
        if self._marker.exists():
            try:
                marker = _strict_loads(self._marker.read_text(encoding="utf-8"))
                if marker != {"node_id": self.node_id, "project_id": self.project_id}:
                    raise ValueError("marker belongs to another node")
            except (ValueError, OSError, RuntimeError):
                raise FederationError("node state marker invalid", "state_corrupt")
        elif initialise:
            _atomic_json(self._marker, {"node_id": self.node_id, "project_id": self.project_id})
        else:
            raise FederationError("node initialization marker missing", "state_missing")

    def _save(self):
        if self.state_file:
            _atomic_json(self.state_file, {"node_id": self.node_id, "project_id": self.project_id,
                "fence": self.fence, "tasks": self.tasks, "peers": self.peers,
                "events": self.events[-500:]})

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
        with self._guard():
            return {"ok": True, "node_id": self.node_id, "project_id": self.project_id,
                    "capabilities": list(self.capabilities), "tasks": len(self.tasks), "peers": len(self.peers)}

    def register_peer(self, descriptor, endpoint, trust_token):
        descriptor = _request_snapshot(descriptor)
        if not isinstance(descriptor, dict):
            raise FederationError("invalid peer descriptor", "invalid_peer")
        pid = descriptor.get("node_id")
        if not isinstance(pid, str) or not pid or pid == self.node_id:
            raise FederationError("invalid peer identity", "invalid_peer")
        with self._guard():
            self.peers[pid] = {"descriptor": descriptor, "endpoint": endpoint.rstrip("/"),
                               "trust_token": str(trust_token), "online": True}
            self._event("peer_registered", peer_id=pid, project=descriptor.get("project_id"))
            self._save()
            return copy.deepcopy(self.peers[pid])

    def disconnect_peer(self, peer_id, failed=True):
        with self._guard():
            if peer_id not in self.peers:
                raise FederationError("unknown peer", "unknown_peer")
            self.peers[peer_id]["online"] = not failed
            self._event("peer_disconnected" if failed else "peer_reconnected", peer_id=peer_id)
            self._save()

    def _execute_handler(self, task_id, capability, payload):
        if capability not in self.handlers:
            raise FederationError("capability unavailable: " + str(capability), "capability_unavailable")
        return self.handlers[capability](payload)

    def _public(self, record):
        return copy.deepcopy({k: v for k,v in record.items() if k not in ("request_sha256", "claim_id")})

    def _validate_cached(self, record, tid, capability, payload):
        """Reject stale/corrupt receipts rather than publishing unbound output."""
        payload_digest = _sha(payload)
        try:
            status = record["status"]
            evidence = record["evidence"]
            if (record["task_id"] != tid or record["capability"] != capability
                    or record["payload_sha256"] != payload_digest
                    or evidence["input_sha256"] != payload_digest
                    or status not in ("running", "completed", "failed", "reconciliation_required")):
                raise ValueError("cached claim mismatch")
            if status == "completed":
                if record["error"] is not None or evidence["output_sha256"] != _sha(_snapshot(record["output"])):
                    raise ValueError("cached result mismatch")
            elif record["output"] is not None or evidence["output_sha256"] is not None:
                raise ValueError("unexpected cached result")
        except (KeyError, ValueError, TypeError, RuntimeError, OverflowError) as exc:
            raise FederationError("cached receipt requires reconciliation", "reconciliation_required") from exc

    def _claim(self, tid, capability, payload, identity, origin):
        if not tid or type(capability) is not str or not capability:
            raise FederationError("task id and capability required", "invalid_request")
        digest = _sha({"capability": capability, "payload": payload, "identity": identity})
        with self._guard():
            old = self.tasks.get(tid)
            if old is not None:
                if not old.get("request_sha256"):
                    raise FederationError("historical task lacks identity binding; reconcile without replay",
                                          "reconciliation_required")
                if old["request_sha256"] != digest:
                    raise FederationError("task id already bound to a different request or caller",
                                          "idempotency_conflict")
                self._validate_cached(old, tid, capability, payload)
                result = self._public(old)
                result["duplicate_suppressed"] = True
                if old["status"] == "running":
                    result["status"] = "reconciliation_required"
                    result["error"] = {"code": "reconciliation_required",
                                       "message": "prior task may still be in flight or interrupted"}
                return None, result
            self.fence += 1
            claim = secrets.token_hex(16)
            rec = {"task_id": tid, "capability": capability, "payload_sha256": _sha(payload),
                   "status": "running", "output": None, "error": None, "origin": origin,
                   "request_sha256": digest, "claim_id": claim,
                   "fence": self.fence, "node_id": self.node_id, "project_id": self.project_id,
                   "evidence": {"input_sha256": _sha(payload), "output_sha256": None}}
            self.tasks[tid] = rec
            self._event("task_claimed", task_id=tid, capability=capability, origin=origin)
            self._save()
            return claim, None

    def _finish(self, tid, claim, status, output=None, error=None, delegated=None):
        # Validate and detach before mutating the running claim. If a callback
        # returned an invalid/ambiguous result, never advertise completion.
        try:
            output, error = _snapshot(output), _snapshot(error)
            delegated = _snapshot(delegated)
            if status == "completed":
                output_digest = _sha(output)
            else:
                output = None
                output_digest = None
        except (ValueError, TypeError, RuntimeError, OverflowError):
            status, output, delegated, output_digest = "reconciliation_required", None, None, None
            error = {"code": "invalid_result", "message": "result is not canonical JSON"}
        with self._guard():
            rec = self.tasks.get(tid)
            if not rec or rec.get("claim_id") != claim or rec.get("status") != "running":
                raise FederationError("task claim no longer current", "reconciliation_required")
            rec.update(status=status, output=output, error=error)
            rec["evidence"]["output_sha256"] = output_digest
            if delegated is not None:
                rec.update(node_id=delegated.get("node_id"), project_id=delegated.get("project_id"),
                           duplicate_suppressed=delegated.get("duplicate_suppressed") is True)
                if status == "completed":
                    rec["evidence"] = delegated["evidence"]
            self._event("task_" + status, task_id=tid, capability=rec["capability"], origin=rec["origin"])
            self._save()
            return self._public(rec)

    def _submit(self, tid, capability, payload, identity, origin):
        payload = _request_snapshot(payload)
        identity = _request_snapshot(identity)
        claim, duplicate = self._claim(tid, capability, payload, identity, origin)
        if duplicate is not None:
            return duplicate
        handler = self.handlers.get(capability)
        if handler is None:
            # The handler has not been invoked, so this refusal is durable.
            return self._finish(tid, claim, "failed",
                                error={"code": "capability_unavailable", "message": str(capability)})
        try:
            out = handler(payload)
        except Exception as exc:
            return self._finish(tid, claim, "reconciliation_required",
                                error={"code": "reconciliation_required", "message": type(exc).__name__})
        return self._finish(tid, claim, "completed", output=out)

    def local_submit(self, task_id, capability, payload, caller_token=None):
        identity = {"origin": "local", "credential": _sha(caller_token) if caller_token is not None else None}
        return self._submit(str(task_id), capability, payload, identity, "local")

    def execute_remote(self, task, trusted_tokens):
        if not isinstance(task, dict):
            raise FederationError("task must be object", "invalid_request")
        token = task.get("trust_token")
        if not isinstance(token, str) or token not in trusted_tokens:
            raise FederationError("permission refused", "permission_denied")
        task = _request_snapshot(task)
        if task.get("trust_token") != token:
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
        identity = {"origin":"federated", "credential":_sha(token),
                    "source_node":task.get("source_node"), "source_project":task.get("source_project"),
                    "target_node":self.node_id, "target_project":self.project_id}
        return self._submit(tid, task["capability"], task.get("payload"), identity, "federated")

    def delegate(self, peer_id, task_id, capability, payload, timeout=5):
        tid = str(task_id)
        payload = _request_snapshot(payload)
        with self._guard():
            peer = copy.deepcopy(self.peers.get(peer_id))
        identity = {"origin": "delegated", "peer": peer_id,
                    "target_project": peer["descriptor"].get("project_id") if peer else None,
                    "endpoint": peer["endpoint"] if peer else None,
                    "credential": _sha(peer["trust_token"]) if peer else None}
        claim, duplicate = self._claim(tid, capability, payload, identity, "delegated_to_" + peer_id)
        if duplicate is not None:
            return duplicate
        if not peer:
            return self._finish(tid, claim, "failed", error={"code": "unknown_peer", "message": peer_id})
        if not peer.get("online"):
            return self._finish(tid, claim, "failed", error={"code": "peer_offline", "message": peer_id})
        if capability not in (peer["descriptor"].get("capabilities") or []):
            return self._finish(tid, claim, "failed", error={"code": "capability_unavailable", "message": capability})
        if self.transport is None:
            return self._finish(tid, claim, "failed", error={"code": "transport_unavailable", "message": "no transport"})
        request = {"protocol_version": PROTOCOL_VERSION, "task_id": tid, "source_node": self.node_id,
                   "source_project": self.project_id, "target_node": peer_id,
                   "target_project": peer["descriptor"].get("project_id"),
                   "capability": capability, "payload": _snapshot(payload), "trust_token": peer["trust_token"]}
        try:
            resp = self.transport.post(peer["endpoint"], "/task", request, timeout=timeout)
        except Exception as exc:
            with self._guard():
                current = self.peers.get(peer_id)
                if (current and current.get("endpoint") == peer["endpoint"]
                        and current.get("trust_token") == peer["trust_token"]
                        and current.get("descriptor") == peer["descriptor"]):
                    current["online"] = False
                self._event("peer_failure", peer_id=peer_id, error=type(exc).__name__)
                self._save()
            return self._finish(tid, claim, "reconciliation_required",
                                error={"code": "peer_unreachable", "message": type(exc).__name__})
        try:
            resp = _snapshot(resp)
            _sha(resp)
        except (ValueError, TypeError, RuntimeError, OverflowError):
            return self._finish(tid, claim, "reconciliation_required",
                                error={"code": "invalid_response", "message": "noncanonical JSON response"})
        if (not isinstance(resp, dict) or resp.get("task_id") != tid
                or resp.get("node_id") != peer_id or resp.get("project_id") != peer["descriptor"].get("project_id")
                or resp.get("capability") != capability or resp.get("payload_sha256") != _sha(payload)):
            return self._finish(tid, claim, "reconciliation_required",
                                error={"code": "invalid_response", "message": "protocol mismatch"})
        status = resp.get("status")
        evidence = resp.get("evidence")
        if status == "completed" and ("output" not in resp or resp.get("error") is not None
                or not isinstance(evidence, dict)
                or evidence.get("input_sha256") != _sha(payload)
                or evidence.get("output_sha256") != _sha(resp.get("output"))):
            return self._finish(tid, claim, "reconciliation_required",
                                error={"code": "evidence_mismatch", "message": "remote evidence mismatch"})
        if status not in ("completed", "failed", "reconciliation_required") or (
                status != "completed" and resp.get("output") is not None):
            return self._finish(tid, claim, "reconciliation_required",
                                error={"code": "invalid_response", "message": "inconsistent response state"})
        return self._finish(tid, claim, status,
                            output=resp.get("output"), error=resp.get("error"), delegated=resp)
