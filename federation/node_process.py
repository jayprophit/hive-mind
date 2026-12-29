#!/usr/bin/env python3
"""Run one independent Hive Mind node process with local handlers and HTTP endpoints."""
from __future__ import annotations
import argparse, hashlib, json, signal, sys, time, urllib.parse, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from federation.node import FederationNode
from federation.http_transport import NodeHTTPServer

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--node-id", required=True); ap.add_argument("--project", required=True)
    ap.add_argument("--port", type=int, default=0); ap.add_argument("--state-file", required=True)
    ap.add_argument("--token", required=True); ap.add_argument("--capabilities", default="echo.upper,math.add")
    ap.add_argument("--agent-bridge-url", default=""); ap.add_argument("--agent-bridge-token", default="")
    ap.add_argument("--agent-bridge-root", default="")
    args = ap.parse_args()
    caps = [x for x in args.capabilities.split(",") if x]
    node = FederationNode(args.node_id, args.project, caps, state_file=args.state_file)
    node.register_handler("echo.upper", lambda p: str(p.get("text", "")).upper())
    node.register_handler("math.add", lambda p: int(p.get("a", 0)) + int(p.get("b", 0)))
    if args.agent_bridge_url:
        base = args.agent_bridge_url.rstrip("/")
        def _engineering_file_read(payload):
            path = str((payload or {}).get("path", "")).strip()
            if not path: raise ValueError("path is required")
            root = str((payload or {}).get("root", args.agent_bridge_root))
            q = urllib.parse.urlencode({"root": root, "path": path})
            req = urllib.request.Request(base + "/v1/workspace/file?" + q, method="GET")
            if args.agent_bridge_token: req.add_header("Authorization", "Bearer " + args.agent_bridge_token)
            try:
                with urllib.request.urlopen(req, timeout=8) as r: data = json.loads(r.read().decode())
            except Exception as exc:
                raise RuntimeError("agent-bridge request failed: " + type(exc).__name__)
            if not isinstance(data, dict) or not data.get("ok"):
                raise RuntimeError("agent-bridge refused read: " + str(data.get("error", "unknown"))[:160])
            content = data.get("content", "")
            return {"ok": True, "path": data.get("path", path), "content": content,
                    "bytes": len(content.encode("utf-8")), "sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
                    "source_runtime": "Agent-Bridge", "protocol_version": "agent-bridge.v1"}
        node.register_handler("engineering.file_read", _engineering_file_read)
    # Discovery and local execution must implement the same operator-selected
    # capability set. Registering a handler does not grant execution authority.
    configured = set(caps)
    unavailable = configured.difference(node.handlers)
    if unavailable:
        ap.error("configured capabilities have no handler: " + ", ".join(sorted(unavailable)))
    for capability in set(node.handlers).difference(configured):
        del node.handlers[capability]

    server = NodeHTTPServer(node, {args.token}, port=args.port).start()
    print(f"READY {server.port} {server.endpoint}", flush=True)
    stop = False
    def _stop(*_):
        nonlocal stop; stop = True
    signal.signal(signal.SIGTERM, _stop); signal.signal(signal.SIGINT, _stop)
    try:
        while not stop: time.sleep(0.1)
    finally:
        server.stop()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
