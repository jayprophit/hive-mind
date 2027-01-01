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
            self.assertEqual(len(results), len(threads), "every worker must finish")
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
    BIND = dict(tenant="tenant-a", task_id="task-1", worker_id="w1",
                provider_operation="op-1", currency="GBP", policy_version="pol/v1")

    def test_uncertain_holds_capacity_and_evidence_gated_release(self):
        with tempfile.TemporaryDirectory() as td:
            db = str(Path(td) / "budget.sqlite3")
            ledger = governance.DurableBudgetLedger(db)
            ledger.set_budget("a1", 5)
            ids = governance.IdentityStore()
            ids.register("owner", "owner-token")
            ledger.authorize_settler("owner", "tenant-a")
            res = ledger.reserve("a1", 2, **{k: self.BIND[k] for k in ("tenant", "task_id", "worker_id", "provider_operation", "currency")})
            self.assertTrue(res["allowed"])
            rid = res["reservation_id"]
            self.assertTrue(ledger.mark_uncertain(rid, "worker terminated during provider call")["ok"])
            self.assertEqual(ledger.status("a1")["reserved"], 2.0)
            # unauthenticated / no evidence / mismatched binding -> refused
            bad = ledger.reconcile(rid, "released", "", "owner", auth_token="owner-token", identities=ids,
                                   decision="approve_release", **self.BIND)
            self.assertFalse(bad["ok"])
            wrong_actor = ledger.reconcile(rid, "released", "receipt", "owner", auth_token="wrong",
                                           identities=ids, decision="approve_release", **self.BIND)
            self.assertEqual(wrong_actor["error"], "unauthenticated_reconciliation_authority")
            mismatch = ledger.reconcile(rid, "released", "receipt", "owner", auth_token="owner-token",
                                        identities=ids, decision="approve_release****",
                                        tenant="tenant-a", task_id="task-1", worker_id="w1",
                                        provider_operation="op-1", currency="GBP", policy_version="pol/v1")
            self.assertFalse(mismatch["ok"])
            conflict = ledger.reconcile(rid, "committed", "receipt", "owner", auth_token="owner-token",
                                        identities=ids, decision="approve_release", **self.BIND)
            self.assertEqual(conflict["error"], "decision_outcome_conflict")
            self.assertEqual(ledger.status("a1")["reserved"], 2.0)
            self.assertTrue(ledger.reserve("a1", 3)["allowed"])
            self.assertFalse(ledger.reserve("a1", 1)["allowed"])
            good = ledger.reconcile(rid, "released", "provider-receipt:no-charge", "owner",
                                    auth_token="owner-token", identities=ids, decision="approve_release", **self.BIND)
            self.assertTrue(good["ok"], good)
            self.assertEqual(ledger.status("a1")["reserved"], 3.0)
            self.assertEqual(ledger.status("a1")["spent"], 0.0)
            dup = ledger.reconcile(rid, "released", "provider-receipt:no-charge", "owner",
                                   auth_token="owner-token", identities=ids, decision="approve_release", **self.BIND)
            self.assertEqual(dup["error"], "invalid_or_finalized_reservation")

    def test_committed_reconciliation_and_partial_expenditure(self):
        with tempfile.TemporaryDirectory() as td:
            ledger = governance.DurableBudgetLedger(str(Path(td) / "b.sqlite3"))
            ledger.set_budget("a1", 4)
            ids = governance.IdentityStore()
            ids.register("owner", "owner-token")
            ledger.authorize_settler("owner", "tenant-a")
            rid = ledger.reserve("a1", 2, **{k: self.BIND[k] for k in ("tenant", "task_id", "worker_id", "provider_operation", "currency")})["reservation_id"]
            ledger.mark_uncertain(rid, "outcome unknown")
            r = ledger.reconcile(rid, "committed", "provider-invoice:42", "owner", auth_token="owner-token",
                                 identities=ids, decision="approve_commit", actual_amount=1.25, **self.BIND)
            self.assertTrue(r["ok"], r)
            self.assertEqual(r["partial_release"], 0.75)
            st = ledger.status("a1")
            self.assertEqual(st["spent"], 1.25)
            self.assertEqual(st["reserved"], 0.0)

    def test_settlement_requires_tenant_role_and_finite_amount(self):
        with tempfile.TemporaryDirectory() as td:
            ledger = governance.DurableBudgetLedger(str(Path(td) / "auth.sqlite3"))
            ledger.set_budget("a1", 5)
            ids = governance.IdentityStore()
            ids.register("owner", "t")
            ids.register("other", "o")
            ledger.authorize_settler("owner", "tenant-a")
            rid = ledger.reserve("a1", 2, tenant="tenant-a", task_id="task-1", worker_id="w1",
                                 provider_operation="op-1", currency="GBP")["reservation_id"]
            base = dict(auth_token="t", identities=ids, tenant="tenant-a", task_id="task-1",
                        worker_id="w1", provider_operation="op-1", currency="GBP",
                        policy_version="pol/v1", decision="approve_release")
            # authenticated but not authorized settler for tenant
            unauth = ledger.reconcile(rid, "released", "receipt", "other", **dict(base, auth_token="o"))
            self.assertEqual(unauth["error"], "unauthorised_settlement_authority_for_tenant")
            self.assertEqual(ledger.status("a1")["reserved"], 2.0)
            # invalid / non-finite partial amounts rejected
            inf = ledger.reconcile(rid, "committed", "receipt", "owner",
                                   **dict(base, decision="approve_commit", actual_amount=float("inf")))
            self.assertEqual(inf["error"], "invalid_actual_amount")
            ok = ledger.reconcile(rid, "released", "receipt", "owner", **base)
            self.assertTrue(ok["ok"], ok)

    def test_backup_and_restore_budget_and_lease_databases(self):
        from hive_app import backup
        with tempfile.TemporaryDirectory() as td:
            db = str(Path(td) / "budget.sqlite3")
            ledger = governance.DurableBudgetLedger(db)
            ledger.set_budget("a1", 5)
            ledger.reserve("a1", 2)
            bpath = str(Path(td) / "backup.sqlite3")
            res = backup.backup_sqlite(db, bpath)
            self.assertTrue(res["ok"], res)
            self.assertTrue(backup.verify_sqlite(bpath)["ok"])
            restored = str(Path(td) / "restored.sqlite3")
            self.assertTrue(backup.restore_sqlite(bpath, restored)["ok"])
            self.assertEqual(governance.DurableBudgetLedger(restored).status("a1")["reserved"], 2.0)
            stale = str(Path(td) / "stale.sqlite3")
            backup.backup_sqlite(db, stale, created_at=100.0)
            rejected = backup.restore_sqlite(stale, str(Path(td) / "stale_restore.sqlite3"),
                                             max_age_seconds=60, now=1000.0)
            self.assertEqual(rejected["error"], "stale_backup_rejected")
            # rollback protection: older security epoch cannot be restored over newer state
            backup.set_security_epoch(db, 1)
            old_backup = str(Path(td) / "epoch1.sqlite3")
            backup.backup_sqlite(db, old_backup)
            backup.set_security_epoch(db, 2)
            rollback = backup.restore_sqlite(old_backup, str(Path(td) / "rb.sqlite3"),
                                             current_state_path=db)
            self.assertEqual(rollback["error"], "rollback_resurrection_rejected")
            fresh = str(Path(td) / "epoch2.sqlite3")
            backup.backup_sqlite(db, fresh)
            self.assertTrue(backup.restore_sqlite(fresh, str(Path(td) / "ok.sqlite3"),
                                                  current_state_path=db)["ok"])


class FencingGuardAndIdempotencyTests(unittest.TestCase):
    def test_fencing_guard_blocks_stale_worker_before_side_effect(self):
        with tempfile.TemporaryDirectory() as td:
            mgr = lease.DurableLeaseManager(str(Path(td) / "l.sqlite3"))
            a = mgr.acquire("t", "w1", ttl=5, now=100)
            self.assertTrue(lease.guarded_execute(mgr, "t", "w1", a["fence"], lambda st: "ok", now=101)["executed"])
            rec = mgr.reclaim_expired("t", "w2", ttl=5, now=999)
            self.assertTrue(rec["ok"])
            called = []
            denied = lease.guarded_execute(mgr, "t", "w1", a["fence"], lambda st: called.append(1), now=999)
            self.assertFalse(denied["executed"])
            self.assertEqual(denied["error"], "stale_worker_or_fence")
            self.assertEqual(called, [])
            ok = lease.guarded_execute(mgr, "t", "w2", rec["fence"], lambda st: "done", now=999)
            self.assertEqual(ok["result"], "done")

    def test_idempotency_store_interrupted_operation_not_reexecuted(self):
        with tempfile.TemporaryDirectory() as td:
            st = trust.IdempotencyStore(str(Path(td) / "ops.sqlite3"))
            first = st.begin("op-1", "digest-a")
            self.assertTrue(first["ok"])
            retry = st.begin("op-1", "digest-a")
            self.assertFalse(retry["re_execute_allowed"])
            self.assertEqual(retry["status"], "in_progress")
            self.assertTrue(retry["requires_reconciliation"])
            conflict = st.begin("op-1", "digest-b")
            self.assertEqual(conflict["error"], "operation_digest_conflict")
            st2 = trust.IdempotencyStore(str(Path(td) / "ops.sqlite3"))
            self.assertTrue(st2.complete("op-1", {"result": 42})["ok"])
            again = trust.IdempotencyStore(str(Path(td) / "ops.sqlite3")).begin("op-1", "digest-a")
            self.assertEqual(again["status"], "completed")
            self.assertEqual(again["result"], {"result": 42})
            self.assertFalse(again["re_execute_allowed"])

    def test_lease_execution_lock_blocks_reclaim_during_callback_and_crash_needs_reconcile(self):
        with tempfile.TemporaryDirectory() as td:
            mgr = lease.DurableLeaseManager(str(Path(td) / "exec.sqlite3"))
            a = mgr.acquire("t", "w1", ttl=5, now=100)
            started = mgr.begin_execution("t", "w1", a["fence"], extend_ttl=30, now=101)
            self.assertTrue(started["ok"])
            blocked = mgr.reclaim_expired("t", "w2", ttl=5, now=999)
            self.assertFalse(blocked["ok"])
            self.assertEqual(blocked["error"], "execution_in_progress_reconciliation_required")
            self.assertFalse(mgr.acquire("t", "w2", ttl=5, now=999)["ok"])
            # simulate crash: execution lock remains; explicit evidence reconciliation required
            self.assertFalse(mgr.reclaim_expired("t", "w2", ttl=5, now=999)["ok"])
            self.assertFalse(mgr.reconcile_execution("t", "w1", a["fence"], "")["ok"])
            rec = mgr.reconcile_execution("t", "w1", a["fence"], "checkpoint:external-op-unknown")
            self.assertTrue(rec["ok"])
            # after reconciliation lease released; new worker can acquire with higher fence
            b = mgr.acquire("t", "w2", ttl=5, now=1000)
            self.assertTrue(b["ok"])
            self.assertGreater(b["fence"], a["fence"])

    def test_strict_crypto_registry_rejects_legacy_identity(self):
        from hive_app import crypto, mesh
        reg = mesh.WorkerRegistry(strict_crypto=True)
        with self.assertRaises(ValueError):
            reg.register("legacy", "token", ["job"])
        keys = crypto.generate_keypair()
        with self.assertRaises(ValueError):
            reg.register("crypto", "unused", ["job"], public_key=keys["public_key"])
        ch = reg.issue_enrollment_challenge("crypto")
        sig = crypto.sign(keys["private_key"], ch["message"])
        reg.register("crypto", "unused", ["job"], public_key=keys["public_key"],
                     enrollment_nonce=ch["nonce"], enrollment_signature=sig)
        self.assertEqual(reg.workers["crypto"]["public_key"], keys["public_key"])
        # replay of enrollment nonce rejected
        with self.assertRaises(ValueError):
            reg.register("crypto2", "unused", ["job"], public_key=keys["public_key"],
                         enrollment_nonce=ch["nonce"], enrollment_signature=sig)

    def test_idempotency_tenant_scope_and_evidence_gated_reconciliation(self):
        with tempfile.TemporaryDirectory() as td:
            st2 = trust.IdempotencyStore(str(Path(td) / "ops2.sqlite3"))
            self.assertTrue(st2.begin("op-2", "d", tenant="tenant-a", external_operation_id="ext-9")["ok"])
            self.assertEqual(st2.begin("op-2", "d", tenant="tenant-b")["error"], "tenant_scope_conflict")
            self.assertFalse(st2.reconcile("op-2", "cancelled", "", "owner")["ok"])
            self.assertTrue(st2.reconcile("op-2", "cancelled", "provider-confirmed-cancelled", "owner")["ok"])
            after = st2.begin("op-2", "d", tenant="tenant-a")
            self.assertEqual(after["status"], "cancelled")
            self.assertFalse(after["re_execute_allowed"])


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
