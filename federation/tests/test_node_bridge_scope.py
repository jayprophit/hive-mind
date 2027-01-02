"""Real isolated node-process qualification of engineering read scope."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parents[2]


class BridgeScopeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.calls = []
        self.redirect_calls = []
        owner = self

        class RedirectSink(BaseHTTPRequestHandler):
            def log_message(self, *args): pass
            def do_GET(self):
                owner.redirect_calls.append(self.headers.get("Authorization"))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"ok":true,"path":"manifest.json","content":"redirected"}')

        self.sink = self.start_server(RedirectSink)

        class Bridge(BaseHTTPRequestHandler):
            def log_message(self, *args): pass
            def do_GET(self):
                query = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
                owner.calls.append((query, self.headers.get("Authorization")))
                path = query.get("path", [""])[0]
                if path == "redirect.json":
                    self.send_response(302)
                    self.send_header("Location", f"http://127.0.0.1:{owner.sink.server_port}/redirect")
                    self.end_headers()
                    return
                content = "configured fixture"
                payload = {"ok": True, "path": path, "content": content}
                raw = json.dumps(payload).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        self.bridge = self.start_server(Bridge)
        self.root = str(Path(self.tmp.name) / "allowed")
        self.node = subprocess.Popen([
            sys.executable, str(ROOT / "federation/node_process.py"), "--node-id", "test-node",
            "--project", "fixture", "--state-file", str(Path(self.tmp.name) / "node.json"),
            "--token", "test-node-token", "--capabilities", "engineering.file_read,echo.upper",
            "--agent-bridge-url", f"http://127.0.0.1:{self.bridge.server_port}",
            "--agent-bridge-token", "synthetic-bridge-token", "--agent-bridge-root", self.root,
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.addCleanup(self.stop_node)
        line = self.node.stdout.readline().strip()
        self.assertTrue(line.startswith("READY "), line)
        self.endpoint = line.split()[2]

    def start_server(self, handler):
        srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        return srv

    def stop_node(self):
        if self.node.poll() is None:
            self.node.terminate()
        try:
            self.node.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            self.node.kill()
            self.node.communicate()

    def submit(self, task, payload, capability="engineering.file_read"):
        body = {"task_id": task, "capability": capability, "payload": payload,
                "trust_token": "test-node-token", "protocol_version":"aetherius.federation/v1",
                "target_node":"test-node", "target_project": "fixture"}
        req = urllib.request.Request(self.endpoint + "/task", data=json.dumps(body).encode(),
                                     method="POST", headers={"Content-Type":"application/json"})
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            with exc:
                return json.loads(exc.read())

    def test_caller_cannot_override_configured_workspace_root(self):
        result = self.submit("override", {"root": str(Path(self.tmp.name) / "other"),
                                           "path": "manifest.json"})
        self.assertNotEqual(result.get("status"), "completed")
        self.assertEqual(self.calls, [])

    def test_bridge_redirect_is_not_followed_or_given_credentials(self):
        result = self.submit("redirect", {"path": "redirect.json"})
        self.assertNotEqual(result.get("status"), "completed")
        self.assertEqual(self.redirect_calls, [])
        self.assertEqual(len(self.calls), 1)

    def test_relative_scope_and_normal_standalone_work(self):
        result = self.submit("valid", {"path": "manifest.json"})
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["output"]["sha256"], hashlib.sha256(b"configured fixture").hexdigest())
        self.assertEqual(self.calls[0][0], {"root": [self.root], "path": ["manifest.json"]})
        self.assertEqual(self.calls[0][1], "Bearer synthetic-bridge-token")
        for index, path in enumerate(("../outside", "/absolute", "C:/outside", "..\\outside")):
            r = self.submit(f"bad-{index}", {"path": path})
            self.assertNotEqual(r.get("status"), "completed", path)
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.submit("local", {"text":"works"}, "echo.upper")["output"], "WORKS")
