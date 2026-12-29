"""Protocol version enforcement on federated task submission (baseline test)."""
import unittest
from federation.node import FederationNode, FederationError, PROTOCOL_VERSION, _sha


class ProtocolVersionTests(unittest.TestCase):
    def setUp(self):
        self.a = FederationNode("a", "Genesis", [])
        self.b = FederationNode("b", "Aetherius_One", ["echo.upper"])
        self.calls = []
        self.b.register_handler("echo.upper", lambda p: (self.calls.append(p), p["text"].upper())[1])
        self.accept = {"tb"}

    def _task(self, version):
        t = {"task_id": "pv-1", "capability": "echo.upper", "payload": {"text": "x"},
             "trust_token": "tb", "target_node": "b", "target_project": "Aetherius_One"}
        if version is not None:
            t["protocol_version"] = version
        return t

    def test_unsupported_protocol_version_is_refused_without_execution(self):
        with self.assertRaises(FederationError) as cm:
            self.b.execute_remote(self._task("aetherius.federation/v0"), self.accept)
        self.assertEqual(cm.exception.code, "protocol_version_unsupported")
        self.assertEqual(self.calls, [])
        self.assertEqual(self.b.tasks, {})

    def test_missing_protocol_version_is_refused(self):
        with self.assertRaises(FederationError) as cm:
            self.b.execute_remote(self._task(None), self.accept)
        self.assertEqual(cm.exception.code, "protocol_version_unsupported")
        self.assertEqual(self.calls, [])

    def test_current_protocol_version_is_accepted(self):
        rec = self.b.execute_remote(self._task(PROTOCOL_VERSION), self.accept)
        self.assertEqual(rec["status"], "completed")
        self.assertEqual(rec["output"], "X")
        self.assertEqual(len(self.calls), 1)

    def test_malformed_protocol_versions_are_refused(self):
        for bad in ("", "aetherius.federation/v1 ", "AETHERIUS.FEDERATION/V1", 123, 1.0,
                    ["v1"], {"v": 1}, True):
            with self.subTest(bad=bad):
                with self.assertRaises(FederationError) as cm:
                    self.b.execute_remote(self._task(bad), self.accept)
                self.assertEqual(cm.exception.code, "protocol_version_unsupported")
        self.assertEqual(self.calls, [])
        self.assertEqual(self.b.tasks, {})

    def test_sender_envelope_carries_current_protocol_version(self):
        seen = {}

        class CaptureTransport:
            def post(inner_self, endpoint, path, obj, timeout=5):
                seen.update(obj)
                return {"task_id": obj["task_id"], "status": "completed", "output": "X",
                        "node_id": "b", "project_id": "Aetherius_One", "fence": 1,
                        "capability": obj["capability"], "payload_sha256": _sha(obj["payload"]),
                        "evidence": {"input_sha256": _sha(obj["payload"]), "output_sha256": _sha("X")}}

        client = FederationNode("s", "HiveMind", [], transport=CaptureTransport())
        client.register_peer(self.b.discover(), "http://b", "tb")
        rec = client.delegate("b", "sender-1", "echo.upper", {"text": "x"})
        self.assertEqual(seen.get("protocol_version"), PROTOCOL_VERSION)
        self.assertEqual(seen.get("source_node"), "s")
        self.assertEqual(rec["status"], "completed")
        self.assertEqual(self.calls, [])  # this test uses its own node; b was not invoked

    def test_permission_check_precedes_protocol_version(self):
        t = self._task("wrong-version")
        t["trust_token"] = "nope"
        with self.assertRaises(FederationError) as cm:
            self.b.execute_remote(t, self.accept)
        self.assertEqual(cm.exception.code, "permission_denied")


if __name__ == "__main__":
    unittest.main(verbosity=2)
