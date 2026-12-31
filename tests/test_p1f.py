"""P1f tests: durable nonces, evidence-gated budgets, persistent worker leases."""
from __future__ import annotations

import json
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hive_app import crypto_provider, governance, lease, trust  # noqa: E402


class DurableNonceAndTrustTests(unittest.TestCase):
    def test_concurrent_nonce_claim_and_restart(self):
        with tempfile.TemporaryDirectory() as td:
            db = str(Path(td) / "nonces.sqlite3")
            results = []
            lock = threading.Lock()

            def attempt():
                store = trust.DurableNonceStore(db)
                ok = store.use("nonce-1", time.time() + 60)
                with lock:
                    results.append(ok)

            threads = [threading.Thread(target=attempt) for _ in range(20)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            self.assertEqual(sum(1 for x in results if x), 1)
            self.assertFalse(trust.DurableNonceStore(db).use("nonce-1", time.time() + 60))
            self.assertTrue(trust.DurableNonceStore(db).use("nonce-2", time.time() + 60))

    def test_signed_request_durable_replay_and_required_store(self):
        keys = crypto_provider.generate_keypair()
        with tempfile.TemporaryDirectory() as td:
            db = str(Path(td) / "nonces.sqlite3")
            env = trust.create_signed_request(
                keys, actor="a", worker_id="w1", tenant="t", operation="task.dispatch",
                task_id="task-1", payload={"x": 1}, policy_version="p1", nonce="n-1")
            store1 = trust.DurableNonceStore(db)
            self.assertTrue(trust.verify_request(env, keys["public_key"], use_nonces=store1)["ok"])
            store2 = trust.DurableNonceStore(db)
            self.assertEqual(trust.verify_request(env, keys["public_key"], use_nonces=store2)["reason"],
                             "replayed_nonce")
            env2 = trust.create_signed_request(
                keys, actor="a", worker_id="w1", tenant="t", operation="task.dispatch",
                task_id="task-1", payload={"x": 1}, policy_version="p1", nonce="n-2")
            mem = set()
            r = trust.verify_request(env2, keys["public_key"], use_nonces=mem, require_durable_nonce=True)
            self.assertEqual(r["reason"], "durable_nonce_store_required")


class DurableBudgetReconciliationTests(unittest.TestCase):
    def test_uncertain_holds_capacity_and_evidence_gated_release(self):
        with tempfile.TemporaryDirectory() as td:
            db = str(Path(td) / "budget.sqlite3")
            ledger = governance.DurableBudgetLedger(db)
            ledger.set_budget("a1", 5)
            res = ledger.reserve("a1", 2)
            self.assertTrue(res["allowed"])
            rid = res["reservation_id"]
            self.assertTrue(ledger.mark_uncertain(rid, "worker terminated during provider call")["ok"])
            self.assertEqual(ledger.status("a1")["reserved"], 2.0)
            # no evidence -> refused; capacity remains held
            bad = ledger.reconcile(rid, "released", "", "owner")
            self.assertFalse(bad["ok"])
            self.assertEqual(ledger.status("a1")["reserved"], 2.0)
            self.assertTrue(ledger.reserve("a1", 3)["allowed"])
            self.assertFalse(ledger.reserve("a1", 1)["allowed"])
            good = ledger.reconcile(rid, "released", "provider-receipt:no-charge", "owner")
            self.assertTrue(good["ok"])
            self.assertEqual(ledger.status("a1")["reserved"], 3.0)
            self.assertEqual(ledger.status("a1")["spent"], 0.0)

    def test_committed_reconciliation_charges_spent(self):
        with tempfile.TemporaryDirectory() as td:
            ledger = governance.DurableBudgetLedger(str(Path(td) / "b.sqlite3"))
            ledger.set_budget("a1", 4)
            rid = ledger.reserve("a1", 2)["reservation_id"]
            ledger.mark_uncertain(rid, "outcome unknown")
            r = ledger.reconcile(rid, "committed", "provider-invoice:42", "owner")
            self.assertTrue(r["ok"])
            st = ledger.status("a1")
            self.assertEqual(st["spent"], 2.0)
            self.assertEqual(st["reserved"], 0.0)


class DurableLeaseTests(unittest.TestCase):
    def test_concurrent_acquire_single_winner_and_fencing_reclaim(self):
        with tempfile.TemporaryDirectory() as td:
            db = str(Path(td) / "leases.sqlite3")
            wins = []
            lock = threading.Lock()

            def claim(i):
                mgr = lease.DurableLeaseManager(db)
                r = mgr.acquire("task-1", "w%d" % i, "job", ttl=5.0, now=1000.0)
                with lock:
                    wins.append(r)

            threads = [threading.Thread(target=claim, args=(i,)) for i in range(12)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            ok = [r for r in wins if r.get("ok")]
            self.assertEqual(len(ok), 1)
            winner = ok[0]["worker_id"]
            fence1 = ok[0]["fence"]
            self.assertTrue(lease.DurableLeaseManager(db).renew("task-1", winner, fence1, 10.0, now=1001.0)["ok"])
            self.assertTrue(lease.DurableLeaseManager(db).checkpoint("task-1", winner, fence1,
                                                                     {"p": 1}, now=1001.0)["ok"])
            # expired: reclaim to new worker with incremented fence
            rec = lease.DurableLeaseManager(db).reclaim_expired("task-1", "w-new", ttl=5.0, now=9999.0)
            self.assertTrue(rec["ok"])
            self.assertEqual(rec["fence"], fence1 + 1)
            self.assertEqual(rec["checkpoint"], {"p": 1})
            old = lease.DurableLeaseManager(db).complete("task-1", winner, fence1, {"x": 1}, now=9999.0)
            self.assertFalse(old["ok"])
            self.assertEqual(old["error"], "stale_worker_or_fence")
            done = lease.DurableLeaseManager(db).complete("task-1", "w-new", rec["fence"],
                                                          {"x": 2}, now=9999.0)
            self.assertTrue(done["ok"])
            dup = lease.DurableLeaseManager(db).complete("task-1", "w-new", rec["fence"],
                                                         {"x": 3}, now=9999.0)
            self.assertTrue(dup["duplicate_suppressed"])
            self.assertEqual(dup["result"], {"x": 2})
            state = lease.DurableLeaseManager(db).state("task-1")
            self.assertEqual(state["state"], "completed")
            self.assertEqual(state["result"], {"x": 2})

    def test_heartbeat_expiry_and_release(self):
        with tempfile.TemporaryDirectory() as td:
            mgr = lease.DurableLeaseManager(str(Path(td) / "l.sqlite3"))
            a = mgr.acquire("t", "w1", ttl=10, now=100)
            self.assertTrue(a["ok"])
            self.assertTrue(mgr.heartbeat("t", "w1", a["fence"], 20, now=105)["ok"])
            self.assertEqual(mgr.renew("t", "w1", a["fence"], 10, now=126)["error"], "lease_expired")
            self.assertTrue(mgr.release("t", "w1", a["fence"])["ok"])
            b = mgr.acquire("t", "w2", ttl=10, now=200)
            self.assertTrue(b["ok"])
            self.assertEqual(b["fence"], a["fence"] + 1)


if __name__ == "__main__":
    unittest.main()
