#!/usr/bin/env python3
"""Run one independent Hive Mind node process with local handlers and HTTP endpoints."""
from __future__ import annotations
import argparse, hashlib, json, signal, sys, time, urllib.parse, urllib.request
from pathlib import Path, PurePosixPath, PureWindowsPath
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from federation.node import FederationNode, FederationError
from federation.http_transport import NodeHTTPServer

class _RefuseBridgeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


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
        parsed = urllib.parse.urlsplit(base)
        if (parsed.scheme not in ("http", "https") or not parsed.hostname
                or parsed.username or parsed.password or parsed.query or parsed.fragment):
            ap.error("agent bridge URL must be an explicit HTTP(S) endpoint")
        if not args.agent_bridge_root.strip():
            ap.error("agent bridge requires an operator-configured workspace root")
        configured_root = args.agent_bridge_root
        # The node's authority is the configured endpoint, not another origin
        # selected by a redirect or ambient process proxy settings.
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _RefuseBridgeRedirect())

        def _engineering_file_read(payload):
            if not isinstance(payload, dict):
                raise FederationError("read payload must be an object", "invalid_request")
            if "root" in payload and payload["root"] != configured_root:
                raise FederationError("requested root is outside configured workspace", "permission_denied")
            path = payload.get("path")
            if (not isinstance(path, str) or not path.strip() or "\x00" in path
                    or PurePosixPath(path).is_absolute()
                    or PureWindowsPath(path).drive or PureWindowsPath(path).root
                    or ".." in PurePosixPath(path).parts or ".." in PureWindowsPath(path).parts):
                raise FederationError("read path must be relative to configured workspace", "invalid_request")
            q = urllib.parse.urlencode({"root": configured_root, "path": path})
            req = urllib.request.Request(base + "/v1/workspace/file?" + q, method="GET")
            if args.agent_bridge_token: req.add_header("Authorization", "Bearer " + args.agent_bridge_token)
            try:
                with opener.open(req, timeout=8) as r: data = json.loads(r.read().decode())
            except Exception as exc:
                raise RuntimeError("agent-bridge request failed: " + type(exc).__name__)
            if not isinstance(data, dict) or not data.get("ok"):
                raise RuntimeError("agent-bridge refused read: " + str(data.get("error", "unknown"))[:160])
            content = data.get("content", "")
            return {"ok": True, "path": data.get("path", path), "content": content,
                    "bytes": len(content.encode("utf-8")), "sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
                    "source_runtime": "Agent-Bridge", "protocol_version": "agent-bridge.v1"}
        node.register_handler("engineering.file_read", _engineering_file_read)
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
