"""Full-stack app tests: pure dispatch on every OS; live HTTP smoke where sockets work."""
from __future__ import annotations

import json
import sys
import threading
import unittest
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hive_app import service  # noqa: E402


def _json(body: bytes) -> dict:
    return json.loads(body.decode("utf-8"))


class FullStackDispatchTests(unittest.TestCase):
    def test_health_endpoint(self):
        status, ctype, body, headers = service.dispatch("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        self.assertEqual(headers.get("X-Content-Type-Options"), "nosniff")
        d = _json(body)
        self.assertEqual(d["status"], "ok")
        self.assertEqual(d["service"], "hive-mind")
        self.assertTrue(d["db_present"])

    def test_stack_endpoint(self):
        status, _, body, _ = service.dispatch("GET", "/api/stack")
        self.assertEqual(status, 200)
        d = _json(body)
        self.assertGreaterEqual(d["component_count"], 8)
        ids = {c.get("id") for c in d["stack"]["components"]}
        self.assertIn("ollama", ids)
        self.assertIn("grafana", ids)
        self.assertIn("opencode", ids)

    def test_knowledge_stats_and_search(self):
        status, _, body, _ = service.dispatch("GET", "/api/knowledge/stats")
        self.assertEqual(status, 200)
        stats = _json(body)
        self.assertEqual(stats["integrity"], "ok")
        self.assertGreater(stats["counts"]["documents"], 0)
        self.assertGreater(stats["counts"]["chunks"], 0)

        status, _, body, _ = service.dispatch("GET", "/api/knowledge/search?q=hive&limit=3")
        self.assertEqual(status, 200)
        res = _json(body)
        self.assertGreater(res["count"], 0)
        self.assertLessEqual(res["count"], 3)
        for hit in res["results"]:
            self.assertIn("path", hit)
            self.assertIn("snippet", hit)

    def test_search_empty_and_xss_input_are_safe(self):
        status, _, body, _ = service.dispatch("GET", "/api/knowledge/search?q=%3Cscript%3E")
        self.assertEqual(status, 200)
        res = _json(body)
        self.assertIn("results", res)
        status, _, body, _ = service.dispatch("GET", "/api/knowledge/search?q=%21%21%21")
        self.assertEqual(status, 200)
        self.assertEqual(_json(body)["count"], 0)
        status, _, body, _ = service.dispatch("GET", "/api/knowledge/search?q=")
        self.assertEqual(status, 200)
        self.assertEqual(_json(body)["results"], [])

    def test_federation_and_benchmark_endpoints(self):
        status, _, body, _ = service.dispatch("GET", "/api/federation")
        self.assertEqual(status, 200)
        f = _json(body)
        self.assertEqual(f["protocol_version"], "aetherius.federation/v1")
        self.assertTrue(f["local_first"])
        status, _, body, _ = service.dispatch("GET", "/api/benchmark")
        self.assertEqual(status, 200)
        b = _json(body)
        self.assertTrue(b["available"])
        self.assertEqual(len(b["areas"]), 10)
        self.assertTrue(all(a["stars"] == 5 for a in b["areas"]))
        self.assertEqual(b["criteria_passed"], b["criteria_total"])

    def test_static_dashboard_and_404_and_method(self):
        status, ctype, body, headers = service.dispatch("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", ctype)
        self.assertIn(b"Hive Mind", body)
        self.assertIn("Content-Security-Policy", headers)
        for asset in ("/static/style.css", "/static/app.js"):
            status, _, body, _ = service.dispatch("GET", asset)
            self.assertEqual(status, 200, asset)
            self.assertGreater(len(body), 100)
        status, _, _, _ = service.dispatch("GET", "/nope")
        self.assertEqual(status, 404)
        status, _, body, headers = service.dispatch("POST", "/api/health")
        self.assertEqual(status, 405)
        self.assertEqual(headers.get("Allow"), "GET, HEAD")
        status, _, _, _ = service.dispatch("GET", "/static/../service.py")
        self.assertEqual(status, 404)


@unittest.skipIf(sys.platform == "ios", "iOS Python sandbox cannot bind local sockets")
class FullStackHttpTests(unittest.TestCase):
    def test_live_http_server(self):
        from hive_app.server import make_server
        httpd = make_server("127.0.0.1", 0)
        port = httpd.server_address[1]
        t = threading.Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        try:
            with urllib.request.urlopen("http://127.0.0.1:%d/api/health" % port, timeout=5) as r:
                self.assertEqual(r.status, 200)
                self.assertEqual(json.loads(r.read().decode())["status"], "ok")
            with urllib.request.urlopen("http://127.0.0.1:%d/" % port, timeout=5) as r:
                self.assertEqual(r.status, 200)
                self.assertIn(b"Hive Mind", r.read())
        finally:
            httpd.shutdown()
            httpd.server_close()
            t.join(timeout=5)


if __name__ == "__main__":
    unittest.main()
