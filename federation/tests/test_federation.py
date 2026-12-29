import tempfile, unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from federation.node import FederationNode, FederationError

class DirectTransport:
    def __init__(self): self.nodes = {}
    def post(self, endpoint, path, obj, timeout=5):
        n = self.nodes[endpoint]
        if path == "/local": return n.local_submit(obj["task_id"], obj["capability"], obj.get("payload"))
        return n.execute_remote(obj, {n._accept_token})

class FederationTests(unittest.TestCase):
    def setUp(self):
        self.a = FederationNode("a", "Genesis", ["echo.upper"])
        self.b = FederationNode("b", "Aetherius_One", ["echo.upper", "math.add"])
        self.a.register_handler("echo.upper", lambda p: p["text"].upper())
        self.b.register_handler("echo.upper", lambda p: p["text"].upper())
        self.b.register_handler("math.add", lambda p: p["a"] + p["b"])
        self.t = DirectTransport(); self.t.nodes = {"http://a": self.a, "http://b": self.b}
        self.b._accept_token = "tb"; self.a._accept_token = "ta"
        self.client = FederationNode("c", "HiveMind", [], transport=self.t)
        self.client.register_peer(self.a.discover(), "http://a", "ta")
        self.client.register_peer(self.b.discover(), "http://b", "tb")
    def test_standalone_and_capability_refusal(self):
        self.assertEqual(self.a.local_submit("t1", "echo.upper", {"text":"solo"})["output"], "SOLO")
        missing = self.a.local_submit("t2", "math.add", {"a":1,"b":2})
        self.assertEqual(missing["status"], "failed"); self.assertEqual(missing["error"]["code"], "capability_unavailable")
    def test_delegation_and_duplicate_prevention(self):
        r = self.client.delegate("b", "x1", "echo.upper", {"text":"fed"})
        self.assertEqual(r["status"], "completed"); self.assertEqual(r["output"], "FED")
        again = self.client.delegate("b", "x1", "echo.upper", {"text":"fed"})
        self.assertTrue(again["duplicate_suppressed"]); self.assertEqual(again["output"], "FED")
        with self.assertRaises(FederationError) as cm:
            self.client.delegate("b", "x1", "echo.upper", {"text":"changed"})
        self.assertEqual(cm.exception.code, "idempotency_conflict")
    def test_permission_denied_and_offline_recovery(self):
        with self.assertRaises(FederationError) as cm:
            self.b.execute_remote({"task_id":"bad","capability":"echo.upper","payload":{"text":"x"},"trust_token":"wrong"}, {"tb"})
        self.assertEqual(cm.exception.code, "permission_denied")
        self.client.disconnect_peer("b")
        off = self.client.delegate("b", "x2", "echo.upper", {"text":"x"})
        self.assertEqual(off["status"], "failed"); self.assertEqual(off["error"]["code"], "peer_offline")
        self.client.disconnect_peer("b", failed=False)
        self.assertEqual(self.client.delegate("b", "x3", "math.add", {"a":2,"b":3})["output"], 5)
    def test_persistent_state_reload(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)/"state.json"; n = FederationNode("n", "Ergynth", ["echo.upper"], state_file=p)
            n.register_handler("echo.upper", lambda x: x["text"].upper())
            n.local_submit("p1", "echo.upper", {"text":"persist"})
            n2 = FederationNode("n", "Ergynth", ["echo.upper"], state_file=p)
            self.assertIn("p1", n2.tasks); self.assertTrue(n2.local_submit("p1", "echo.upper", {"text":"persist"})["duplicate_suppressed"])

if __name__ == "__main__": unittest.main()
