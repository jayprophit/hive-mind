"""Protocol version enforcement on federated task submission (baseline test)."""
import unittest
from federation.node import FederationNode, FederationError, PROTOCOL_VERSION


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


if __name__ == "__main__":
    unittest.main(verbosity=2)
