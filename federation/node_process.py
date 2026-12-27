#!/usr/bin/env python3
"""Run one independent Hive Mind node process with local handlers and HTTP endpoints."""
from __future__ import annotations
import argparse, signal, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from federation.node import FederationNode
from federation.http_transport import NodeHTTPServer

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--node-id", required=True); ap.add_argument("--project", required=True)
    ap.add_argument("--port", type=int, default=0); ap.add_argument("--state-file", required=True)
    ap.add_argument("--token", required=True); ap.add_argument("--capabilities", default="echo.upper,math.add")
    args = ap.parse_args()
    caps = [x for x in args.capabilities.split(",") if x]
    node = FederationNode(args.node_id, args.project, caps, state_file=args.state_file)
    node.register_handler("echo.upper", lambda p: str(p.get("text", "")).upper())
    node.register_handler("math.add", lambda p: int(p.get("a", 0)) + int(p.get("b", 0)))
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
