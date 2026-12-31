"""Persistent worker leases with fencing, heartbeats and restart reconciliation.

SQLite WAL + BEGIN IMMEDIATE provides atomic claims across processes. A task has
one authoritative lease row; fence increments on every acquisition/reclaim and
superseded workers are rejected on renewal/checkpoint/completion.
"""
from __future__ import annotations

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
                "checkpoint TEXT, result TEXT, updated_at REAL NOT NULL DEFAULT 0)"
            )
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
            "SELECT task_id, worker_id, capability, fence, expires_at, state, checkpoint, result, updated_at "
            "FROM leases WHERE task_id=?", (str(task_id),)).fetchone()
        if not r:
            return None
        return {"task_id": r[0], "worker_id": r[1], "capability": r[2], "fence": r[3],
                "expires_at": r[4], "state": r[5],
                "checkpoint": json.loads(r[6]) if r[6] else None,
                "result": json.loads(r[7]) if r[7] else None, "updated_at": r[8]}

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

    def state(self, task_id: str) -> dict | None:
        con = self._connect()
        try:
            return self._row(con, task_id)
        finally:
            con.close()


def guarded_execute(manager: DurableLeaseManager, task_id: str, worker_id: str, fence: int,
                    fn, now: float | None = None) -> dict:
    """Enforce fencing immediately before a local side-effecting callback.

    External providers must also receive an idempotency key + fence/epoch for full
    downstream enforcement; this guard prevents stale local callbacks.
    """
    now = time.time() if now is None else float(now)
    st = manager.state(task_id)
    if not st or st["state"] != "active":
        return {"executed": False, "error": "no_active_lease"}
    if st["worker_id"] != str(worker_id) or int(st["fence"]) != int(fence):
        return {"executed": False, "error": "stale_worker_or_fence"}
    if float(st["expires_at"]) < now:
        return {"executed": False, "error": "lease_expired"}
    result = fn(st)
    return {"executed": True, "result": result, "fence": int(fence),
            "task_id": str(task_id), "worker_id": str(worker_id)}


def lease_status() -> dict:
    return {
        "schema": "hive.lease/v1",
        "implemented": ["durable_sqlite_leases", "atomic_acquire", "heartbeat_renewal", "checkpoints",
                        "expiry_reclaim", "fencing_tokens", "stale_worker_rejection",
                        "duplicate_completion_suppression", "restart_reconciliation"],
        "coordination": "Reuse Ergynth persistent execution controller where integrated; this is a portable bounded lease store, not a competing programme scheduler.",
    }
