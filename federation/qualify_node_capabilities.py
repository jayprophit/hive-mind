#!/usr/bin/env python3
"""Qualify the operator's explicit capability allowlist via real loopback processes."""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
BRIDGE_REV = "503f22c4012adf014d58f566452f08bc0137f4dd"
BRIDGE_TREE = "54cead0754c55b6dbac9fa22ff132c0b2738669c"
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

def git(path, *args):
    return subprocess.check_output(["git", "-C", str(path), *args], text=True).strip()

def request(endpoint, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(endpoint + path, data=data,
                                 headers={"Content-Type": "application/json"})
    try:
        with OPENER.open(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read())

def stop(proc):
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=8)

def await_ready(proc, out):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        lines = out.read_text(encoding="utf-8", errors="replace").splitlines()
        for line in lines:
            if line.startswith("READY "):
                return line.split()[2]
        if proc.poll() is not None:
            raise RuntimeError("node exited before readiness: " + str(proc.returncode))
        time.sleep(.05)
    raise RuntimeError("node readiness timeout")

def node_args(workspace, label, capabilities, token, bridge=None):
    args = [sys.executable, str(ROOT / "federation/node_process.py"),
            "--node-id", label, "--project", "offline-qualification",
            "--port", "0", "--state-file", str(workspace / (label + ".json")),
            "--token", token, "--capabilities", capabilities]
    if bridge:
        endpoint, bridge_token, bridge_root = bridge
        args += ["--agent-bridge-url", endpoint, "--agent-bridge-token", bridge_token,
                 "--agent-bridge-root", str(bridge_root)]
    return args

@contextlib.contextmanager
def node(workspace, label, capabilities, token, bridge=None):
    output = workspace / (label + ".log")
    with output.open("wb") as log:
        proc = subprocess.Popen(node_args(workspace, label, capabilities, token, bridge),
                                stdout=log, stderr=subprocess.STDOUT)
        try:
            yield await_ready(proc, output)
        finally:
            stop(proc)

def refused(response):
    code, body = response
    return (code in (400, 403, 409) and body.get("error") == "capability_unavailable") or (
        code == 200 and body.get("status") == "failed" and body.get("output") is None
        and isinstance(body.get("error"), dict)
        and body["error"].get("code") == "capability_unavailable")

def body(label, tid, capability, payload, token):
    return {"protocol_version": "aetherius.federation/v1", "task_id": tid,
            "source_node": "qualification-peer", "source_project": "offline-peer",
            "target_node": label, "target_project": "offline-qualification",
            "capability": capability, "payload": payload, "trust_token": token}

@contextlib.contextmanager
def bridge_service(checkout, workspace):
    token = secrets.token_hex(24)
    endpoint = None
    bridge_root = workspace / "bridge-workspace"
    bridge_root.mkdir()
    expected = "explicit capability scope marker"
    (bridge_root / "marker.txt").write_text(expected, encoding="utf-8")
    log_path = workspace / "bridge.log"
    with log_path.open("wb") as log:
        proc = subprocess.Popen([sys.executable, "-m", "service", "--host", "127.0.0.1",
                                 "--port", "0", "--root", str(bridge_root), "--token", token,
                                 "--profile", "SAFE_EXPLORATION", "--network", "NO_NETWORK"],
                                cwd=checkout, stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    raise RuntimeError("pinned Agent-Bridge exited before readiness")
                if endpoint is None:
                    prefix = "serving /v1 on http://127.0.0.1:"
                    for line in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
                        if line.startswith(prefix):
                            port = int(line[len(prefix):])
                            if not 0 < port < 65536:
                                raise RuntimeError("invalid Agent-Bridge bound port")
                            endpoint = f"http://127.0.0.1:{port}"
                            break
                    if endpoint is None:
                        time.sleep(.1)
                        continue
                try:
                    # /health probes Ollama, which is unrelated to a bounded
                    # file read and can exceed the request timeout on Windows.
                    # Capabilities is the actual authenticated offline API.
                    req = urllib.request.Request(endpoint + "/v1/capabilities",
                                                 headers={"Authorization": "Bearer " + token})
                    with OPENER.open(req, timeout=5) as resp:
                        caps = json.loads(resp.read())
                        if (resp.status == 200 and caps.get("ok") is True
                                and caps.get("owner_profile") == "SAFE_EXPLORATION"
                                and caps.get("network_policy") == "NO_NETWORK"):
                            break
                        raise RuntimeError("Agent-Bridge offline policy is not active")
                except (OSError, urllib.error.URLError):
                    time.sleep(.1)
            else:
                raise RuntimeError("pinned Agent-Bridge readiness timeout")
            yield (endpoint, token, bridge_root), expected
        finally:
            stop(proc)

def main():
    checks = {}
    token = secrets.token_hex(24)
    bridge_checkout = Path(os.environ["AGENT_BRIDGE_DIR"]).resolve()
    bridge_revision = git(bridge_checkout, "rev-parse", "HEAD")
    bridge_tree = git(bridge_checkout, "rev-parse", "HEAD^{tree}")
    if (bridge_revision, bridge_tree) != (BRIDGE_REV, BRIDGE_TREE):
        raise RuntimeError("exact merged Agent-Bridge pin is required")
    if git(bridge_checkout, "status", "--porcelain", "--untracked-files=no"):
        raise RuntimeError("Agent-Bridge tracked tree is dirty")
    failure = None
    try:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            with node(work, "basic", "math.add", token) as endpoint:
                _, desc = request(endpoint, "/discover")
                checks["discovery_exact_allowlist"] = desc["capabilities"] == ["math.add"]
                _, health = request(endpoint, "/health")
                checks["health_exact_allowlist"] = health["capabilities"] == ["math.add"]
                hidden = body("basic", "hidden", "echo.upper", {"text":"hidden"}, token)
                checks["local_hidden_echo_refused"] = refused(request(endpoint, "/local", hidden))
                hidden["task_id"] = "remote-hidden"
                checks["federated_hidden_echo_refused"] = refused(request(endpoint, "/task", hidden))
                for route in ("/local", "/task"):
                    status, data = request(endpoint, route, body("basic", "sum"+route,
                                                                  "math.add", {"a":2,"b":3}, token))
                    checks["enabled_math"+route] = status == 200 and data.get("output") == 5 and data.get("status") == "completed"
            with (work / "bad-capability.log").open("wb") as log:
                proc = subprocess.Popen(node_args(work, "bad", "engineering.file_read", token),
                                        stdout=log, stderr=subprocess.STDOUT)
                try:
                    try:
                        exit_code = proc.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        exit_code = None
                    checks["unwired_capability_rejected_before_ready"] = (
                        exit_code is not None and exit_code != 0
                        and "READY " not in (work / "bad-capability.log").read_text(encoding="utf-8"))
                finally:
                    stop(proc)
            with bridge_service(bridge_checkout, work) as (bridge, expected):
                with node(work, "private", "math.add", token, bridge) as endpoint:
                    hidden = body("private", "hidden-bridge", "engineering.file_read",
                                  {"path":"marker.txt"}, token)
                    checks["local_unadvertised_bridge_read_refused"] = refused(request(endpoint, "/local", hidden))
                    hidden["task_id"] = "remote-hidden-bridge"
                    checks["federated_unadvertised_bridge_read_refused"] = refused(request(endpoint, "/task", hidden))
                with node(work, "enabled", "engineering.file_read", token, bridge) as endpoint:
                    _, desc = request(endpoint, "/discover")
                    checks["bridge_discovery_exact_allowlist"] = desc["capabilities"] == ["engineering.file_read"]
                    for route in ("/local", "/task"):
                        status, data = request(endpoint, route, body("enabled", "read"+route,
                                               "engineering.file_read", {"path":"marker.txt"}, token))
                        output = data.get("output") or {}
                        checks["enabled_pinned_bridge_read"+route] = (
                            status == 200 and data.get("status") == "completed"
                            and output.get("content") == expected
                            and output.get("sha256") == hashlib.sha256(expected.encode()).hexdigest())
                    checks["enabled_bridge_node_hidden_math_refused"] = refused(request(endpoint, "/local",
                        body("enabled", "hidden-math", "math.add", {"a":3,"b":4}, token)))
    except Exception as exc:
        failure = type(exc).__name__ + ': ' + str(exc)[:300]
    report = {"schema":"hive.node-capability-qualification/v1",
              "hive_revision":git(ROOT,"rev-parse","HEAD"),
              "hive_tree":git(ROOT,"rev-parse","HEAD^{tree}"),
              "tracked_worktree_modified":bool(git(ROOT,"status","--porcelain","--untracked-files=no")),
              "bridge_revision":bridge_revision, "bridge_tree":bridge_tree,
              "checks":checks,"passed":sum(checks.values()),"total":13,
              "failure":failure,"ok":failure is None and len(checks)==13 and all(checks.values())}
    Path(os.environ.get("HIVE_CAPABILITY_REPORT", "node-capability-report.json")).write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report,sort_keys=True))
    return 0 if report["ok"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
