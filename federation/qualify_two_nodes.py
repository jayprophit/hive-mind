#!/usr/bin/env python3
"""Qualify two independent Hive Mind node processes over HTTP federation."""
import json, os, socket, subprocess, sys, tempfile, time, urllib.error, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from federation.node import FederationNode
from federation.http_transport import HttpTransport

ROOT = Path(__file__).resolve().parent.parent

def start_node(name, project, token, state_file, caps="echo.upper,math.add"):
    p = subprocess.Popen([sys.executable, str(ROOT / "federation" / "node_process.py"),
                          "--node-id", name, "--project", project, "--port", "0",
                          "--state-file", str(state_file), "--token", token, "--capabilities", caps],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    line = p.stdout.readline().strip()
    if not line.startswith("READY "):
        err = p.stderr.read()[:500]
        p.kill()
        raise RuntimeError("node failed to start: " + line + " " + err)
    parts = line.split()
    return p, int(parts[1]), parts[2]

def post_direct(endpoint, path, body, token=None):
    data = json.dumps(body).encode()
    req = urllib.request.Request(endpoint + path, data=data, method="POST",
                                 headers={"Content-Type": "application/json", **({"X-Test-Token": token} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try: payload = json.loads(e.read().decode())
        except Exception: payload = {"error": "http_error"}
        return e.code, payload

def main():
    checks = {}; details = {}
    with tempfile.TemporaryDirectory() as td:
        td = Path(td); tr = HttpTransport(timeout=6)
        # Standalone startup and local task execution for node A before B exists.
        pa, porta, enda = start_node("node-a", "Genesis", "token-a", td / "a.json")
        checks["node_a_standalone_start"] = True
        desc_a = tr.get(enda, "/discover")
        checks["discover_a"] = desc_a.get("project_id") == "Genesis" and "echo.upper" in desc_a.get("capabilities", [])
        st, local = post_direct(enda, "/local", {"trust_token": "token-a", "task_id": "local-a-1", "capability": "echo.upper", "payload": {"text": "standalone"}})
        checks["standalone_local_execution"] = st == 200 and local.get("status") == "completed" and local.get("output") == "STANDALONE"
        # Start independent node B.
        pb, portb, endb = start_node("node-b", "Aetherius_One", "token-b", td / "b.json")
        desc_b = tr.get(endb, "/discover")
        checks["discover_b_independent_process"] = desc_b.get("project_id") == "Aetherius_One"
        # Facilitator node registers both peers.
        client = FederationNode("node-client", "HiveMind", ["federation.control"], transport=tr)
        client.register_peer(desc_a, enda, "token-a"); client.register_peer(desc_b, endb, "token-b")
        # Cross-project delegation Aetherius_One project task via node B.
        r1 = client.delegate("node-b", "cross-1", "echo.upper", {"text": "federated"})
        checks["cross_project_delegation"] = r1.get("status") == "completed" and r1.get("output") == "FEDERATED" and r1.get("project_id") == "Aetherius_One"
        details["cross_1"] = r1
        # Duplicate task from a fresh client is suppressed and not re-executed by B.
        client2 = FederationNode("node-client", "HiveMind", ["federation.control"], transport=tr)
        client2.register_peer(desc_b, endb, "token-b")
        rdup = client2.delegate("node-b", "cross-1", "echo.upper", {"text": "federated"})
        checks["duplicate_prevention"] = rdup.get("status") == "completed" and rdup.get("output") == "FEDERATED" and rdup.get("duplicate_suppressed") is True
        # An authenticated but different source/payload is a conflict, never a cached result.
        st_conflict, conflict = post_direct(endb, "/task", {"protocol_version":"aetherius.federation/v1", "task_id": "cross-1", "capability": "echo.upper",
            "payload": {"text": "should-not-run"}, "source_node": "other", "source_project": "Aetherius_One",
            "trust_token": "token-b"})
        checks["conflicting_replay_refused"] = st_conflict == 409 and conflict.get("error") == "idempotency_conflict"
        # Permission refusal direct to node B with wrong token.
        st_bad, bad = post_direct(endb, "/task", {"task_id": "bad-1", "capability": "echo.upper", "payload": {"text": "x"}, "trust_token": "wrong-token"})
        checks["permission_refusal"] = st_bad == 403 and bad.get("error") == "permission_denied"
        # Disconnect/kill node B, observe failure, restart from same state, reconnect and complete.
        pb.terminate(); pb.wait(timeout=5)
        rdown = client.delegate("node-b", "cross-down", "echo.upper", {"text": "down"})
        checks["peer_failure_isolated"] = rdown.get("status") == "reconciliation_required" and rdown.get("error", {}).get("code") == "peer_unreachable"
        checks["peer_marked_offline"] = client.peers["node-b"]["online"] is False
        pb2, portb2, endb2 = start_node("node-b", "Aetherius_One", "token-b", td / "b.json")
        desc_b2 = tr.get(endb2, "/discover")
        health_b2 = tr.get(endb2, "/health")
        checks["restart_state_persisted"] = health_b2.get("tasks", 0) >= 1
        client.register_peer(desc_b2, endb2, "token-b")
        r2 = client.delegate("node-b", "cross-after", "math.add", {"a": 19, "b": 23})
        checks["reconnection_delegation"] = r2.get("status") == "completed" and r2.get("output") == 42
        details["cross_after"] = r2
        pa.terminate(); pb2.terminate()
        try: pa.wait(timeout=5)
        except Exception: pa.kill()
        try: pb2.wait(timeout=5)
        except Exception: pb2.kill()
    report = {"schema": "aetherius.hive-federation-qualification/v1",
              "classification": "TWO_INDEPENDENT_NODE_PROCESSES_HTTP_OPTIONAL_FEDERATION",
              "checks": checks, "details": details, "ok": all(checks.values()),
              "protocol_version": "aetherius.federation/v1",
              "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    out = Path("federation-qualification-report.json")
    out.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"ok": report["ok"], "checks": checks}, sort_keys=True))
    return 0 if report["ok"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
