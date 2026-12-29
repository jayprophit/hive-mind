"""HTTP transport/server for optional federated nodes (stdlib only)."""
from __future__ import annotations
import json, threading, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from federation.node import _strict_loads

class HttpTransport:
    def __init__(self, timeout=5): self.timeout = timeout
    def get(self, endpoint, path="/discover", timeout=None):
        req = urllib.request.Request(endpoint.rstrip("/") + path, method="GET")
        with urllib.request.urlopen(req, timeout=timeout or self.timeout) as r:
            return _strict_loads(r.read().decode())
    def post(self, endpoint, path, obj, timeout=None):
        data = json.dumps(obj, allow_nan=False).encode()
        req = urllib.request.Request(endpoint.rstrip("/") + path, data=data, method="POST",
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout or self.timeout) as r:
            return _strict_loads(r.read().decode())

class NodeHTTPServer:
    def __init__(self, node, trusted_tokens, host="127.0.0.1", port=0):
        self.node = node; self.trusted_tokens = set(trusted_tokens); self.host = host; self.port = port
        owner = self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def _send(self, code, payload):
                raw = json.dumps(payload, allow_nan=False).encode(); self.send_response(code)
                self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(raw)))
                self.end_headers(); self.wfile.write(raw)
            def do_GET(self):
                if self.path == "/discover": self._send(200, owner.node.discover())
                elif self.path == "/health": self._send(200, owner.node.health())
                else: self._send(404, {"error": "not_found"})
            def do_POST(self):
                if self.path not in ("/task", "/local"): return self._send(404, {"error": "not_found"})
                try:
                    n = int(self.headers.get("Content-Length", "0") or 0)
                    if n < 0 or n > 1000000:
                        return self._send(413, {"error": "invalid_length"})
                    body = _strict_loads(self.rfile.read(n).decode() or "{}")
                    if self.path == "/local":
                        if body.get("trust_token") not in owner.trusted_tokens:
                            return self._send(403, {"error": "permission_denied"})
                        return self._send(200, owner.node.local_submit(body["task_id"], body["capability"], body.get("payload"), caller_token=body.get("trust_token")))
                    return self._send(200, owner.node.execute_remote(body, owner.trusted_tokens))
                except Exception as exc:
                    code = getattr(exc, "code", "error")
                    status = (403 if code in ("permission_denied", "wrong_target") else
                              409 if code in ("idempotency_conflict", "reconciliation_required") else 400)
                    self._send(status, {"error": code, "message": str(exc)[:200]})
        self.httpd = ThreadingHTTPServer((host, port), Handler)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
    def start(self): self.thread.start(); return self
    def stop(self): self.httpd.shutdown(); self.httpd.server_close()
    @property
    def endpoint(self): return f"http://{self.host}:{self.port}"
