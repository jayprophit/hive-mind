"""Real crash/replay and caller-binding qualification."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest

from federation.node import FederationNode, FederationError


def request(payload=None, token="test-token", source="source"):
    return {"protocol_version": "aetherius.federation/v1", "task_id": "task-1", "source_node": source, "source_project": "A",
            "target_node": "target", "target_project": "B", "capability": "effect",
            "payload": {"value": 1} if payload is None else payload, "trust_token": token}


class TestDurableFederation(unittest.TestCase):
    def test_concurrent_remote_claims_once(self):
        n = FederationNode("target", "B", ["effect"])
        entered, release = threading.Event(), threading.Event()
        calls, results = [], []
        def handler(payload):
            calls.append(payload)
            entered.set()
            release.wait(5)
            return {"done": True}
        n.register_handler("effect", handler)
        t = threading.Thread(target=lambda: results.append(n.execute_remote(request(), {"test-token"})))
        t.start()
        try:
            self.assertTrue(entered.wait(5))
            dup = n.execute_remote(request(), {"test-token"})
            self.assertIn(dup["status"], ("running", "reconciliation_required"))
            self.assertEqual(len(calls), 1)
        finally:
            release.set()
            t.join(10)
        self.assertEqual(results[0]["status"], "completed")
        self.assertTrue(n.execute_remote(request(), {"test-token"})["duplicate_suppressed"])

    def test_real_process_dies_after_effect_before_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, effect = str(Path(tmp)/"state.json"), str(Path(tmp)/"effect")
            code = """
import os,sys
from federation.node import FederationNode
n=FederationNode("target","B",["effect"],state_file=sys.argv[1])
def handler(p):
 with open(sys.argv[2],"a") as f:
  f.write("once\\n"); f.flush(); os.fsync(f.fileno())
 os._exit(91)
n.register_handler("effect",handler)
n.execute_remote({"protocol_version":"aetherius.federation/v1","task_id":"task-1","source_node":"source","source_project":"A","target_node":"target","target_project":"B","capability":"effect","payload":{"value":1},"trust_token":"test-token"},{"test-token"})
"""
            p = subprocess.run([sys.executable,"-c",code,path,effect],
                               cwd=str(Path(__file__).resolve().parents[2]), capture_output=True, timeout=15)
            self.assertEqual(p.returncode, 91, p.stderr)
            n = FederationNode("target","B",["effect"],state_file=path)
            def repeat(_):
                with open(effect,"a") as f: f.write("duplicate\n")
            n.register_handler("effect", repeat)
            got = n.execute_remote(request(), {"test-token"})
            self.assertEqual(got["status"], "reconciliation_required")
            self.assertEqual(Path(effect).read_text(), "once\n")

    def test_two_processes_with_shared_state_dispatch_only_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, effect = str(Path(tmp)/"state.json"), str(Path(tmp)/"effect")
            code = """
import os,sys,time,json
from federation.node import FederationNode
n=FederationNode("target","B",["effect"],state_file=sys.argv[1])
def handler(p):
 with open(sys.argv[2],"a") as f:
  f.write("once\\n"); f.flush(); os.fsync(f.fileno())
 time.sleep(0.3)
 return {"done":True}
n.register_handler("effect",handler)
print(json.dumps(n.execute_remote({"protocol_version":"aetherius.federation/v1","task_id":"task-1","source_node":"source","source_project":"A","target_node":"target","target_project":"B","capability":"effect","payload":{"value":1},"trust_token":"test-token"},{"test-token"})))
"""
            import json
            args = [sys.executable,"-c",code,path,effect]
            cwd = str(Path(__file__).resolve().parents[2])
            procs = [subprocess.Popen(args,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(2)]
            try:
                results=[]
                for p in procs:
                    output, err=p.communicate(timeout=15)
                    self.assertEqual(p.returncode,0,err)
                    results.append(json.loads(output))
                self.assertEqual(Path(effect).read_text(),"once\n")
                self.assertIn("completed",[x["status"] for x in results])
                self.assertTrue(any(x.get("duplicate_suppressed") for x in results))
            finally:
                for p in procs:
                    if p.poll() is None:
                        p.kill(); p.communicate()

    def test_conflicting_identity_never_gets_cached_output(self):
        n=FederationNode("target","B",["effect"])
        n.register_handler("effect",lambda p: {"private":p})
        n.execute_remote(request(),{"test-token","other-token"})
        for changed in (request({"value":2}), request(token="other-token"),request(source="other")):
            with self.assertRaises(FederationError) as error:
                n.execute_remote(changed,{"test-token","other-token"})
            self.assertEqual(error.exception.code,"idempotency_conflict")

    def test_missing_initialized_state_does_not_reset_claims(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"node.json"
            n=FederationNode("target","B",["effect"],state_file=path)
            n.register_handler("effect",lambda p: p)
            n.execute_remote(request(),{"test-token"})
            path.unlink()
            with self.assertRaises(FederationError):
                FederationNode("target","B",["effect"],state_file=path)
