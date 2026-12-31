"""Persistent worker leases with fencing, heartbeats and restart reconciliation.

SQLite WAL + BEGIN IMMEDIATE provides atomic claims across processes. A task has
one authoritative lease row; fence increments on every acquisition/reclaim and
superseded workers are rejected on renewal/checkpoint/completion.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time


class DurableLeaseManager:
    def __init__(self, db_path: str):
        self.db_path = str(db_path)
        con = self._connect()
        try:
            con.execute(
                "CREATE TABLE IF NOT EXISTS leases("
                "task_id TEXT PRIMARY KEY, worker_id TEXT, capability TEXT, fence INTEGER NOT NULL DEFAULT 0, "
                "expires_at REAL NOT NULL DEFAULT 0, state TEXT NOT NULL DEFAULT 'none', "
                "checkpoint TEXT, result TEXT, updated_at REAL NOT NULL DEFAULT 0, "
                "executing INTEGER NOT NULL DEFAULT 0, execution_id TEXT, execution_started_at REAL)"
            )
            for col in ("executing INTEGER NOT NULL DEFAULT 0", "execution_id TEXT", "execution_started_at REAL"):
                try:
                    con.execute("ALTER TABLE leases ADD COLUMN " + col)
                except sqlite3.OperationalError:
                    pass
            con.commit()
        finally:
            con.close()

    def _connect(self):
        con = sqlite3.connect(self.db_path, timeout=30, isolation_level=None)
        con.execute("PRAGMA busy_timeout=30000")
        try:
            con.execute("PRAGMA journal_mode=WAL")
        except sqlite3.OperationalError:
            pass
        con.execute("PRAGMA synchronous=FULL")
        return con

    def _row(self, con, task_id):
        r = con.execute(
            "SELECT task_id, worker_id, capability, fence, expires_at, state, checkpoint, result, updated_at, executing, execution_id, execution_started_at "
            "FROM leases WHERE task_id=?", (str(task_id),)).fetchone()
        if not r:
            return None
        return {"task_id": r[0], "worker_id": r[1], "capability": r[2], "fence": r[3],
                "expires_at": r[4], "state": r[5],
                "checkpoint": json.loads(r[6]) if r[6] else None,
                "result": json.loads(r[7]) if r[7] else None, "updated_at": r[8],
                "executing": bool(r[9]), "execution_id": r[10], "execution_started_at": r[11]}

    def acquire(self, task_id: str, worker_id: str, capability: str = "", ttl: float = 30.0,
                now: float | None = None) -> dict:
        now = time.time() if now is None else float(now)
        tid = str(task_id)
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            row = self._row(con, tid)
            if row and row["state"] == "completed":
                con.execute("ROLLBACK")
                return {"ok": False, "error": "task_already_completed", "duplicate_suppressed": True,
                        "result": row["result"]}
            if row and row["state"] == "active" and row.get("executing"):
                con.execute("ROLLBACK")
                return {"ok": False, "error": "lease_executing_reconciliation_required",
                        "holder": row["worker_id"], "fence": row["fence"]}
            if row and row["state"] == "active" and float(row["expires_at"]) >= now:
                con.execute("ROLLBACK")
                return {"ok": False, "error": "lease_held_by_other", "holder": row["worker_id"],
                        "fence": row["fence"], "expires_at": row["expires_at"]}
            fence = (row["fence"] + 1) if row else 1
            checkpoint = row["checkpoint"] if row else None
            con.execute(
                "INSERT INTO leases(task_id, worker_id, capability, fence, expires_at, state, checkpoint, result, updated_at) "
                "VALUES(?,?,?,?,?,'active',?,NULL,?) ON CONFLICT(task_id) DO UPDATE SET "
                "worker_id=excluded.worker_id, capability=excluded.capability, fence=excluded.fence, "
                "expires_at=excluded.expires_at, state='active', result=NULL, updated_at=excluded.updated_at",
                (tid, str(worker_id), str(capability), fence, now + float(ttl),
                 json.dumps(checkpoint) if checkpoint is not None else None, now))
            con.execute("COMMIT")
            return {"ok": True, "task_id": tid, "worker_id": str(worker_id), "fence": fence,
                    "expires_at": now + float(ttl), "checkpoint": checkpoint,
                    "reclaimed_from": row["worker_id"] if row else None}
        finally:
            con.close()

    def renew(self, task_id: str, worker_id: str, fence: int, ttl: float = 30.0,
              now: float | None = None) -> dict:
        now = time.time() if now is None else float(now)
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            row = self._row(con, task_id)
            if not row or row["state"] != "active":
                con.execute("ROLLBACK"); return {"ok": False, "error": "no_active_lease"}
            if row["worker_id"] != str(worker_id) or int(row["fence"]) != int(fence):
                con.execute("ROLLBACK"); return {"ok": False, "error": "stale_worker_or_fence"}
            if float(row["expires_at"]) < now:
                con.execute("ROLLBACK"); return {"ok": False, "error": "lease_expired"}
            expires = now + float(ttl)
            con.execute("UPDATE leases SET expires_at=?, updated_at=? WHERE task_id=?",
                        (expires, now, str(task_id)))
            con.execute("COMMIT")
            return {"ok": True, "task_id": str(task_id), "fence": int(fence), "expires_at": expires}
        finally:
            con.close()

    heartbeat = renew

    def checkpoint(self, task_id: str, worker_id: str, fence: int, state: dict,
                   now: float | None = None) -> dict:
        now = time.time() if now is None else float(now)
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            row = self._row(con, task_id)
            if not row or row["state"] != "active":
                con.execute("ROLLBACK"); return {"ok": False, "error": "no_active_lease"}
            if row["worker_id"] != str(worker_id) or int(row["fence"]) != int(fence):
                con.execute("ROLLBACK"); return {"ok": False, "error": "stale_worker_or_fence"}
            if float(row["expires_at"]) < now:
                con.execute("ROLLBACK"); return {"ok": False, "error": "lease_expired"}
            con.execute("UPDATE leases SET checkpoint=?, updated_at=? WHERE task_id=?",
                        (json.dumps(state, sort_keys=True), now, str(task_id)))
            con.execute("COMMIT")
            return {"ok": True, "task_id": str(task_id), "fence": int(fence)}
        finally:
            con.close()

    def release(self, task_id: str, worker_id: str, fence: int) -> dict:
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            row = self._row(con, task_id)
            if not row or row["state"] != "active":
                con.execute("ROLLBACK"); return {"ok": False, "error": "no_active_lease"}
            if row["worker_id"] != str(worker_id) or int(row["fence"]) != int(fence):
                con.execute("ROLLBACK"); return {"ok": False, "error": "stale_worker_or_fence"}
            con.execute("UPDATE leases SET state='released', updated_at=? WHERE task_id=?",
                        (time.time(), str(task_id)))
            con.execute("COMMIT")
            return {"ok": True, "task_id": str(task_id), "fence": int(fence)}
        finally:
            con.close()

    def complete(self, task_id: str, worker_id: str, fence: int, result, now: float | None = None) -> dict:
        now = time.time() if now is None else float(now)
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            row = self._row(con, task_id)
            if row and row["state"] == "completed":
                con.execute("ROLLBACK")
                return {"ok": True, "duplicate_suppressed": True, "result": row["result"],
                        "fence": row["fence"]}
            if not row or row["state"] != "active":
                con.execute("ROLLBACK"); return {"ok": False, "error": "no_active_lease"}
            if row["worker_id"] != str(worker_id) or int(row["fence"]) != int(fence):
                con.execute("ROLLBACK"); return {"ok": False, "error": "stale_worker_or_fence"}
            if float(row["expires_at"]) < now:
                con.execute("ROLLBACK"); return {"ok": False, "error": "lease_expired"}
            con.execute("UPDATE leases SET state='completed', result=?, updated_at=? WHERE task_id=?",
                        (json.dumps(result, sort_keys=True), now, str(task_id)))
            con.execute("COMMIT")
            return {"ok": True, "duplicate_suppressed": False, "result": result, "fence": int(fence)}
        finally:
            con.close()

    def reclaim_expired(self, task_id: str, new_worker_id: str, ttl: float = 30.0,
                        now: float | None = None) -> dict:
        now = time.time() if now is None else float(now)
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            row = self._row(con, task_id)
            if not row:
                con.execute("ROLLBACK"); return {"ok": False, "error": "unknown_task"}
            if row["state"] == "completed":
                con.execute("ROLLBACK"); return {"ok": False, "error": "task_already_completed",
                                                 "duplicate_suppressed": True, "result": row["result"]}
            if row.get("executing"):
                con.execute("ROLLBACK"); return {"ok": False,
                        "error": "execution_in_progress_reconciliation_required"}
            if row["state"] != "active" or float(row["expires_at"]) >= now:
                con.execute("ROLLBACK"); return {"ok": False, "error": "lease_not_expired"}
            fence = int(row["fence"]) + 1
            con.execute("UPDATE leases SET worker_id=?, fence=?, expires_at=?, updated_at=? WHERE task_id=?",
                        (str(new_worker_id), fence, now + float(ttl), now, str(task_id)))
            con.execute("COMMIT")
            return {"ok": True, "task_id": str(task_id), "worker_id": str(new_worker_id),
                    "fence": fence, "expires_at": now + float(ttl),
                    "checkpoint": row["checkpoint"], "previous_worker": row["worker_id"]}
        finally:
            con.close()

    def begin_execution(self, task_id: str, worker_id: str, fence: int,
                        extend_ttl: float = 30.0, now: float | None = None) -> dict:
        """Lock lease under exact fence; blocks reclaim while callback executes."""
        now = time.time() if now is None else float(now)
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            row = self._row(con, task_id)
            if not row or row["state"] != "active":
                con.execute("ROLLBACK"); return {"ok": False, "error": "no_active_lease"}
            if row["worker_id"] != str(worker_id) or int(row["fence"]) != int(fence):
                con.execute("ROLLBACK"); return {"ok": False, "error": "stale_worker_or_fence"}
            if float(row["expires_at"]) < now:
                con.execute("ROLLBACK"); return {"ok": False, "error": "lease_expired"}
            if row.get("executing"):
                con.execute("ROLLBACK")
                return {"ok": True, "execution_id": row.get("execution_id"), "already_executing": True}
            import uuid
            exec_id = "exe-" + hashlib.sha256((str(task_id) + str(worker_id) + str(fence) + str(now)).encode()).hexdigest()[:16]
            expires = now + float(extend_ttl)
            con.execute("UPDATE leases SET executing=1, execution_id=?, execution_started_at=?, expires_at=?, updated_at=? WHERE task_id=?",
                        (exec_id, now, expires, now, str(task_id)))
            con.execute("COMMIT")
            return {"ok": True, "execution_id": exec_id, "fence": int(fence), "expires_at": expires}
        finally:
            con.close()

    def end_execution(self, task_id: str, worker_id: str, fence: int, execution_id: str) -> dict:
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            row = self._row(con, task_id)
            if not row or not row.get("executing") or row.get("execution_id") != str(execution_id):
                con.execute("ROLLBACK"); return {"ok": False, "error": "execution_identity_mismatch"}
            con.execute("UPDATE leases SET executing=0, execution_id=NULL, execution_started_at=NULL WHERE task_id=?",
                        (str(task_id),))
            con.execute("COMMIT")
            return {"ok": True, "execution_id": str(execution_id)}
        finally:
            con.close()

    def reconcile_execution(self, task_id: str, worker_id: str, fence: int, evidence: str) -> dict:
        if not str(evidence or "").strip():
            return {"ok": False, "error": "reconciliation_evidence_required"}
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            row = self._row(con, task_id)
            if not row or not row.get("executing"):
                con.execute("ROLLBACK"); return {"ok": False, "error": "no_execution_to_reconcile"}
            if row["worker_id"] != str(worker_id) or int(row["fence"]) != int(fence):
                con.execute("ROLLBACK"); return {"ok": False, "error": "stale_worker_or_fence"}
            con.execute("UPDATE leases SET executing=0, execution_id=NULL, execution_started_at=NULL, state='released' WHERE task_id=?",
                        (str(task_id),))
            con.execute("COMMIT")
            return {"ok": True, "reconciled": True, "task_id": str(task_id), "evidence": str(evidence)[:120]}
        finally:
            con.close()

    def state(self, task_id: str) -> dict | None:
        con = self._connect()
        try:
            return self._row(con, task_id)
        finally:
            con.close()


def guarded_execute(manager: DurableLeaseManager, task_id: str, worker_id: str, fence: int,
                    fn, now: float | None = None) -> dict:
    """Lock lease execution under fence; reclaim blocked during callback.

    Crash during callback leaves executing=1 requiring explicit reconciliation;
    external providers must also enforce an idempotency key + fence where possible.
    """
    now = time.time() if now is None else float(now)
    try:
        started = manager.begin_execution(task_id, worker_id, fence, now=now)
    except Exception as exc:
        # begin_execution expects a kwarg; fallback call signature compatibility
        started = manager.begin_execution(task_id, worker_id, fence, now=now)
    if not started.get("ok"):
        return {"executed": False, "error": started.get("error")}
    if started.get("already_executing"):
        return {"executed": False, "error": "execution_requires_reconciliation",
                "execution_id": started.get("execution_id")}
    try:
        result = fn(manager.state(task_id))
        return {"executed": True, "result": result, "fence": int(fence),
                "execution_id": started["execution_id"],
                "task_id": str(task_id), "worker_id": str(worker_id)}
    finally:
        manager.end_execution(task_id, worker_id, fence, started["execution_id"])


def lease_status() -> dict:
    return {
        "schema": "hive.lease/v1",
        "implemented": ["durable_sqlite_leases", "atomic_acquire", "heartbeat_renewal", "checkpoints",
                        "expiry_reclaim", "fencing_tokens", "stale_worker_rejection",
                        "duplicate_completion_suppression", "restart_reconciliation"],
        "coordination": "Reuse Ergynth persistent execution controller where integrated; this is a portable bounded lease store, not a competing programme scheduler.",
    }
