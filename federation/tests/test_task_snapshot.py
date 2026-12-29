"""Task/result identity is immutable across local handler and transport boundaries."""
import threading
import unittest
from federation.node import FederationNode, FederationError, _sha


class TaskSnapshotTests(unittest.TestCase):
    def test_local_handler_sees_claimed_snapshot_not_mutated_caller(self):
        node = FederationNode("n", "P", ["effect"])
        payload = {"items": [7]}
        claimed = threading.Event()
        release = threading.Event()
        original = node._claim

        def claim(*args):
            result = original(*args)
            claimed.set()
            release.wait(5)
            return result

        node._claim = claim
        node.register_handler("effect", lambda p: {"value": p["items"][0]})
        records = []
        thread = threading.Thread(target=lambda: records.append(node.local_submit("id", "effect", payload)))
        thread.start()
        try:
            self.assertTrue(claimed.wait(5))
            payload["items"][0] = 99
        finally:
            release.set()
            thread.join(5)
        self.assertEqual(records[0]["output"], {"value": 7})
        self.assertEqual(records[0]["payload_sha256"], _sha({"items": [7]}))

    def test_mutable_handler_output_is_not_a_public_or_ledger_alias(self):
        node = FederationNode("n", "P", ["effect"])
        shared = {"value": [1]}
        node.register_handler("effect", lambda p: shared)
        original = node.local_submit("id", "effect", {})
        shared["value"].append(2)
        original["output"]["value"].append(3)
        replay = node.local_submit("id", "effect", {})
        self.assertEqual(replay["output"], {"value": [1]})
        self.assertEqual(replay["evidence"]["output_sha256"], _sha(replay["output"]))

    def test_invalid_output_is_uncertain_not_completed(self):
        node = FederationNode("n", "P", ["effect"])
        calls = []
        node.register_handler("effect", lambda p: (calls.append(1), {"bad": float("nan")})[1])
        result = node.local_submit("id", "effect", {})
        self.assertEqual(result["status"], "reconciliation_required")
        self.assertIsNone(result["output"])
        self.assertIsNone(result["evidence"]["output_sha256"])
        self.assertEqual(node.local_submit("id", "effect", {})["status"], "reconciliation_required")
        self.assertEqual(calls, [1])

    def test_handler_federation_error_after_effect_is_uncertain(self):
        node = FederationNode("n", "P", ["effect"])
        calls = []
        def handler(_):
            calls.append(1)
            raise FederationError("failure after effect", "capability_unavailable")
        node.register_handler("effect", handler)
        result = node.local_submit("id", "effect", {})
        self.assertEqual(result["status"], "reconciliation_required")
        self.assertEqual(node.local_submit("id", "effect", {})["status"], "reconciliation_required")
        self.assertEqual(calls, [1])

    def test_non_json_payload_rejected_before_claim_or_handler(self):
        node = FederationNode("n", "P", ["effect"])
        calls = []
        node.register_handler("effect", calls.append)
        for value in ({1: "noncanonical"}, {"bad": float("inf")}, {"bad": object()}):
            with self.subTest(value=value):
                with self.assertRaises(FederationError) as cm:
                    node.local_submit("id", "effect", value)
                self.assertEqual(cm.exception.code, "invalid_request")
        self.assertEqual(node.tasks, {})
        self.assertEqual(calls, [])

    def test_changed_peer_binding_conflicts_and_descriptor_is_detached(self):
        class Transport:
            def post(self, endpoint, path, obj, timeout=5):
                out = "RESULT"
                return {"task_id": obj["task_id"], "node_id": obj["target_node"],
                        "project_id": obj["target_project"], "capability": obj["capability"],
                        "payload_sha256": _sha(obj["payload"]), "status": "completed", "output": out,
                        "evidence": {"input_sha256": _sha(obj["payload"]), "output_sha256": _sha(out)}}
        node = FederationNode("n", "P", [], transport=Transport())
        descriptor = {"node_id": "other", "project_id": "Q", "capabilities": ["effect"]}
        node.register_peer(descriptor, "http://peer", "secret-one")
        descriptor["project_id"] = "mutated"
        result = node.delegate("other", "id", "effect", {})
        self.assertEqual(result["project_id"], "Q")
        node.register_peer({"node_id": "other", "project_id": "Q", "capabilities": ["effect"]},
                           "http://new-peer", "secret-two")
        with self.assertRaises(FederationError) as cm:
            node.delegate("other", "id", "effect", {})
        self.assertEqual(cm.exception.code, "idempotency_conflict")

    def test_transport_cannot_change_claimed_payload_and_result_hash(self):
        class MutatingTransport:
            def post(self, endpoint, path, obj, timeout=5):
                obj["payload"]["value"] = 9
                out = "RESULT"
                return {"task_id": obj["task_id"], "node_id": obj["target_node"],
                        "project_id": obj["target_project"], "capability": obj["capability"],
                        "payload_sha256": _sha(obj["payload"]), "status": "completed", "output": out,
                        "evidence": {"input_sha256": _sha(obj["payload"]), "output_sha256": _sha(out)}}
        node = FederationNode("n", "P", [], transport=MutatingTransport())
        node.register_peer({"node_id": "other", "project_id": "Q", "capabilities": ["effect"]},
                           "http://peer", "secret")
        payload = {"value": 1}
        result = node.delegate("other", "id", "effect", payload)
        self.assertEqual(result["status"], "reconciliation_required")
        self.assertEqual(result["payload_sha256"], _sha({"value": 1}))
        self.assertEqual(payload, {"value": 1})

    def test_completed_null_has_a_verified_output_digest(self):
        peer = FederationNode("other", "Q", ["effect"])
        peer.register_handler("effect", lambda p: None)
        class DirectTransport:
            def post(self, endpoint, path, obj, timeout=5):
                return peer.execute_remote(obj, {"secret"})
        node = FederationNode("n", "P", [], transport=DirectTransport())
        node.register_peer(peer.discover(), "http://peer", "secret")
        result = node.delegate("other", "id", "effect", {})
        self.assertEqual(result["status"], "completed")
        self.assertIsNone(result["output"])
        self.assertEqual(result["evidence"]["output_sha256"], _sha(None))

    def test_corrupt_cached_result_refused_without_reexecution(self):
        node = FederationNode("n", "P", ["effect"])
        calls = []
        node.register_handler("effect", lambda p: (calls.append(1), {"value": 1})[1])
        node.local_submit("id", "effect", {})
        node.tasks["id"]["output"]["value"] = 2
        with self.assertRaises(FederationError) as cm:
            node.local_submit("id", "effect", {})
        self.assertEqual(cm.exception.code, "reconciliation_required")
        self.assertEqual(calls, [1])

    def test_noncanonical_remote_result_held_and_not_replayed(self):
        class Transport:
            def post(self, endpoint, path, obj, timeout=5):
                return {"task_id": obj["task_id"], "node_id": obj["target_node"],
                        "project_id": obj["target_project"], "capability": obj["capability"],
                        "payload_sha256": _sha(obj["payload"]), "status": "completed",
                        "output": {"bad": float("nan")}, "evidence": {}}
        node = FederationNode("n", "P", [], transport=Transport())
        node.register_peer({"node_id": "other", "project_id": "Q", "capabilities": ["effect"]},
                           "http://peer", "secret")
        result = node.delegate("other", "id", "effect", {})
        self.assertEqual(result["status"], "reconciliation_required")
        self.assertIsNone(result["output"])
        self.assertEqual(node.delegate("other", "id", "effect", {})["status"], "reconciliation_required")

    def test_http_duplicate_keys_and_nonfinite_values_are_rejected_before_claim(self):
        import urllib.error
        import urllib.request
        from federation.http_transport import NodeHTTPServer
        node = FederationNode("n", "P", ["effect"])
        calls = []
        node.register_handler("effect", calls.append)
        server = NodeHTTPServer(node, {"token"}).start()
        try:
            for payload in ('{"trust_token":"token","task_id":"id","capability":"effect","payload":{"key":1,"key":2}}',
                            '{"trust_token":"token","task_id":"id","capability":"effect","payload":1e999}'):
                req = urllib.request.Request(server.endpoint + "/local", data=payload.encode(),
                                             method="POST", headers={"Content-Type":"application/json"})
                with self.assertRaises(urllib.error.HTTPError) as cm:
                    urllib.request.urlopen(req, timeout=5)
                self.assertEqual(cm.exception.code, 400)
                cm.exception.close()
            self.assertEqual(node.tasks, {})
            self.assertEqual(calls, [])
        finally:
            server.stop()
