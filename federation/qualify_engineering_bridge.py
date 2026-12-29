#!/usr/bin/env python3
"""Stage 107: Hive Mind -> Agent-Bridge cross-process engineering capability qualification."""
import hashlib, json, os, socket, subprocess, sys, tempfile, time, urllib.request, urllib.error
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from federation.node import FederationNode
from federation.http_transport import HttpTransport

ROOT = Path(__file__).resolve().parent.parent

def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

def start_node(name, project, token, state_file, caps, ab_url="", ab_token="", ab_root=""):
    args = [sys.executable, str(ROOT / "federation" / "node_process.py"), "--node-id", name, "--project", project,
            "--port", "0", "--state-file", str(state_file), "--token", token, "--capabilities", caps]
    if ab_url:
        args += ["--agent-bridge-url", ab_url, "--agent-bridge-token", ab_token, "--agent-bridge-root", ab_root]
    p = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    line = p.stdout.readline().strip()
    if not line.startswith("READY "):
        err = p.stderr.read()[:800]; p.kill(); raise RuntimeError("node failed: " + line + " " + err)
    parts = line.split(); return p, int(parts[1]), parts[2]

def get_json(url, token):
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
    with urllib.request.urlopen(req, timeout=5) as r: return json.loads(r.read().decode())

def main():
    checks = {}; details = {}
    ab_dir = os.environ.get("AGENT_BRIDGE_DIR", "")
    if not ab_dir or not Path(ab_dir).is_dir(): raise SystemExit("AGENT_BRIDGE_DIR required")
    with tempfile.TemporaryDirectory() as td:
        td = Path(td); ws = td / "workspace"; ws.mkdir()
        (ws / "manifest.json").write_text(json.dumps({"project": "stage107-demo", "marker": "hive-agent-bridge-live", "version": 1}, indent=1))
        (ws / "requirements.md").write_text("# Requirement\n- STAGE107-ENGINEERING-READ\n")
        port = free_port(); token = "stage107-local-token"; env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        ab = subprocess.Popen([sys.executable, "-m", "service", "--host", "127.0.0.1", "--port", str(port), "--root", str(ws),
                               "--token", token, "--profile", "SAFE_EXPLORATION", "--network", "NO_NETWORK"],
                              cwd=ab_dir, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        ab_url = "http://127.0.0.1:%d" % port; deadline = time.time() + 25; health = None
        while time.time() < deadline:
            if ab.poll() is not None: raise RuntimeError("Agent-Bridge exited: " + (ab.stderr.read() or "")[:800])
            try: health = get_json(ab_url + "/health", token); break
            except Exception: time.sleep(0.2)
        if not health: raise RuntimeError("Agent-Bridge not healthy")
        checks["agent_bridge_process_started"] = True
        tr = HttpTransport(timeout=8)
        pa, _, enda = start_node("node-a", "Genesis", "token-a", td / "a.json", "echo.upper")
        pb, _, endb = start_node("node-b", "Ergynth", "token-b", td / "b.json", "engineering.file_read,echo.upper", ab_url, token, str(ws))
        desc_a = tr.get(enda, "/discover"); desc_b = tr.get(endb, "/discover")
        checks["independent_node_processes"] = desc_a.get("project_id") == "Genesis" and desc_b.get("project_id") == "Ergynth"
        checks["capability_discovered"] = "engineering.file_read" in desc_b.get("capabilities", [])
        client = FederationNode("node-orchestrator", "Aetherius_One", ["federation.control"], transport=tr)
        client.register_peer(desc_a, enda, "token-a"); client.register_peer(desc_b, endb, "token-b")
        r1 = client.delegate("node-b", "eng-1", "engineering.file_read", {"path": "manifest.json"}); details["manifest_result"] = r1
        checks["delegated_cross_process_execution"] = r1.get("status") == "completed" and r1.get("output", {}).get("source_runtime") == "Agent-Bridge"
        checks["structured_manifest_result"] = "hive-agent-bridge-live" in r1.get("output", {}).get("content", "")
        expected_sha = hashlib.sha256((ws / "manifest.json").read_bytes()).hexdigest()
        checks["content_digest_matches"] = r1.get("output", {}).get("sha256") == expected_sha
        rdup = client.delegate("node-b", "eng-1", "engineering.file_read", {"path": "manifest.json"})
        checks["duplicate_prevention"] = rdup.get("duplicate_suppressed") is True and rdup.get("output", {}).get("sha256") == expected_sha
        req = urllib.request.Request(endb + "/task", data=json.dumps({"task_id": "bad-107", "capability": "engineering.file_read", "payload": {"path": "manifest.json"}, "trust_token": "wrong"}).encode(), method="POST", headers={"Content-Type": "application/json"})
        try: urllib.request.urlopen(req, timeout=5); checks["permission_refusal"] = False
        except urllib.error.HTTPError as e: checks["permission_refusal"] = e.code == 403
        pb.terminate(); pb.wait(timeout=5)
        rdown = client.delegate("node-b", "eng-down", "engineering.file_read", {"path": "requirements.md"})
        checks["peer_failure_isolated"] = rdown.get("status") == "reconciliation_required"
        local_a = client.delegate("node-a", "local-a-107", "echo.upper", {"text": "still here"})
        checks["unaffected_node_standalone"] = local_a.get("status") == "completed" and local_a.get("output") == "STILL HERE"
        pb2, _, endb2 = start_node("node-b", "Ergynth", "token-b", td / "b.json", "engineering.file_read,echo.upper", ab_url, token, str(ws))
        health_b = tr.get(endb2, "/health"); checks["restart_state_persisted"] = health_b.get("tasks", 0) >= 1
        desc_b2 = tr.get(endb2, "/discover"); client.register_peer(desc_b2, endb2, "token-b")
        r2 = client.delegate("node-b", "eng-2", "engineering.file_read", {"path": "requirements.md"}); details["requirements_result"] = r2
        checks["restart_reconnection_new_engineering_task"] = r2.get("status") == "completed" and "STAGE107-ENGINEERING-READ" in r2.get("output", {}).get("content", "")
        for proc in (pa, pb2, ab):
            try: proc.terminate(); proc.wait(timeout=5)
            except Exception: proc.kill()
    report = {"schema": "aetherius.hive-agent-bridge-engineering-qualification/v1",
              "classification": "INDEPENDENT_PROCESSES_HTTP_HIVE_TO_AGENT_BRIDGE_CAPABILITY",
              "protocol_versions": {"hive": "aetherius.federation/v1", "agent_bridge": "agent-bridge.v1"},
              "checks": checks, "details": details, "ok": all(checks.values()), "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    Path("federation-engineering-report.json").write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"ok": report["ok"], "checks": checks}, sort_keys=True)); return 0 if report["ok"] else 1

if __name__ == "__main__": raise SystemExit(main())
