"""Signed request envelopes binding identity to operation, task, digest and policy.

Uses crypto_provider (Ed25519 when `cryptography` is installed on hosted CI;
pure-Python P-256 prototype fallback otherwise). Shared trust contract adapter:
Hive Mind should reuse Ergynth/Aetherius ONE issuer policy rather than inventing
another identity authority.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time

from . import crypto_provider

SCHEMA = "hive.trust.request/v1"
REQUIRED = ("schema", "actor", "worker_id", "tenant", "operation", "task_id",
            "request_digest", "policy_version", "nonce", "issued_at", "expires_at")


def request_digest(payload) -> str:
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


def _signing_bytes(envelope: dict) -> str:
    unsigned = {k: v for k, v in envelope.items() if k not in ("signature", "algorithm")}
    return json.dumps(unsigned, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def create_signed_request(keypair: dict, *, actor: str, worker_id: str, tenant: str,
                          operation: str, task_id: str, payload, policy_version: str,
                          nonce: str, ttl_seconds: float = 120.0, now: float | None = None) -> dict:
    now = time.time() if now is None else float(now)
    env = {
        "schema": SCHEMA, "actor": str(actor), "worker_id": str(worker_id),
        "tenant": str(tenant), "operation": str(operation), "task_id": str(task_id),
        "request_digest": request_digest(payload), "payload": payload,
        "policy_version": str(policy_version), "nonce": str(nonce),
        "issued_at": now, "expires_at": now + float(ttl_seconds),
    }
    env["signature"] = crypto_provider.sign(keypair, _signing_bytes(env))
    env["algorithm"] = env["signature"].get("algorithm", "unknown")
    return env


def verify_request(envelope: dict, public_key: str, expected: dict | None = None,
                   now: float | None = None, use_nonces=None, require_durable_nonce: bool = False) -> dict:
    now = time.time() if now is None else float(now)
    if not isinstance(envelope, dict) or envelope.get("schema") != SCHEMA:
        return {"ok": False, "reason": "invalid_schema"}
    for field in REQUIRED:
        if field not in envelope:
            return {"ok": False, "reason": "missing_" + field}
    try:
        if float(envelope["expires_at"]) < now:
            return {"ok": False, "reason": "expired"}
        if float(envelope["issued_at"]) > now + 30:
            return {"ok": False, "reason": "issued_in_future"}
    except (TypeError, ValueError):
        return {"ok": False, "reason": "invalid_time"}
    if envelope.get("request_digest") != request_digest(envelope.get("payload")):
        return {"ok": False, "reason": "payload_digest_mismatch"}
    for k, v in (expected or {}).items():
        if envelope.get(k) != v:
            return {"ok": False, "reason": "binding_mismatch_" + k}
    nonce = envelope["nonce"]
    if require_durable_nonce and not isinstance(use_nonces, DurableNonceStore):
        return {"ok": False, "reason": "durable_nonce_store_required"}
    if isinstance(use_nonces, DurableNonceStore):
        claimed = use_nonces.use(nonce, envelope["expires_at"])
        if not claimed:
            return {"ok": False, "reason": "replayed_nonce"}
    elif use_nonces is not None and nonce in use_nonces:
        return {"ok": False, "reason": "replayed_nonce"}
    sig = envelope.get("signature")
    if not isinstance(sig, dict) or not crypto_provider.verify(public_key, _signing_bytes(envelope), sig):
        return {"ok": False, "reason": "invalid_signature"}
    if use_nonces is not None and not isinstance(use_nonces, DurableNonceStore):
        use_nonces.add(nonce)
    return {"ok": True, "algorithm": envelope.get("algorithm"),
            "provider": crypto_provider.provider_info()["provider"],
            "nonce_storage": "durable_sqlite" if isinstance(use_nonces, DurableNonceStore) else "memory_or_none",
            "binding": {k: envelope.get(k) for k in ("actor", "worker_id", "tenant", "operation",
                                                     "task_id", "request_digest", "policy_version")}}


def _open_store(path):
    """Retry only transient SQLite setup contention, never a transaction."""
    deadline = time.monotonic() + 30
    delay = 0.005
    while True:
        con = sqlite3.connect(path, timeout=max(0, deadline - time.monotonic()),
                              isolation_level=None)
        try:
            # Concurrent first opens may return BUSY immediately on WAL setup.
            con.execute("PRAGMA journal_mode=WAL").fetchone()
            con.execute("PRAGMA synchronous=FULL")
            return con
        except BaseException as exc:
            con.close()
            if not isinstance(exc, sqlite3.OperationalError):
                raise
            code = getattr(exc, "sqlite_errorcode", 0) & 0xff
            remaining = deadline - time.monotonic()
            if code not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED) or remaining <= 0:
                raise
            time.sleep(min(delay, remaining))
            delay = min(delay * 2, 0.1)


class DurableNonceStore:
    """Atomic single-use nonce register in SQLite (restart/concurrency safe)."""

    def __init__(self, db_path: str):
        self.db_path = str(db_path)
        con = self._connect()
        try:
            con.execute("CREATE TABLE IF NOT EXISTS used_nonces(nonce TEXT PRIMARY KEY, expires_at REAL NOT NULL)")
            con.commit()
        finally:
            con.close()

    def _connect(self):
        return _open_store(self.db_path)

    def use(self, nonce: str, expires_at: float) -> bool:
        """Atomically claim a nonce; False if already used. Never reuses expired nonces."""
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            row = con.execute("SELECT 1 FROM used_nonces WHERE nonce=?", (str(nonce),)).fetchone()
            if row:
                con.execute("ROLLBACK")
                return False
            con.execute("INSERT INTO used_nonces(nonce, expires_at) VALUES(?,?)", (str(nonce), float(expires_at)))
            con.execute("COMMIT")
            return True
        finally:
            con.close()

    def count(self) -> int:
        con = self._connect()
        try:
            return con.execute("SELECT count(*) FROM used_nonces").fetchone()[0]
        finally:
            con.close()


class IdempotencyStore:
    """Durable operation-id idempotency: interrupted operations are not silently re-executed."""

    def __init__(self, db_path: str):
        self.db_path = str(db_path)
        con = self._connect()
        try:
            con.execute("CREATE TABLE IF NOT EXISTS operations(operation_id TEXT PRIMARY KEY, "
                        "request_digest TEXT NOT NULL, status TEXT NOT NULL, result TEXT, "
                        "tenant TEXT NOT NULL DEFAULT 'default', external_operation_id TEXT NOT NULL DEFAULT '', "
                        "evidence TEXT NOT NULL DEFAULT '', actor TEXT NOT NULL DEFAULT '')")
            for col in ("tenant TEXT NOT NULL DEFAULT 'default'", "external_operation_id TEXT NOT NULL DEFAULT ''",
                        "evidence TEXT NOT NULL DEFAULT ''", "actor TEXT NOT NULL DEFAULT ''"):
                try:
                    con.execute("ALTER TABLE operations ADD COLUMN " + col)
                except sqlite3.OperationalError:
                    pass
            con.commit()
        finally:
            con.close()

    def _connect(self):
        return _open_store(self.db_path)

    def _row(self, con, op_id):
        return con.execute("SELECT request_digest, status, result, tenant, external_operation_id FROM operations WHERE operation_id=?",
                           (str(op_id),)).fetchone()

    def begin(self, operation_id: str, request_digest: str, tenant: str = "default",
              external_operation_id: str = "") -> dict:
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            row = self._row(con, operation_id)
            if row:
                if row[0] != str(request_digest):
                    con.execute("ROLLBACK")
                    return {"ok": False, "error": "operation_digest_conflict"}
                if str(row[3]) != str(tenant):
                    con.execute("ROLLBACK")
                    return {"ok": False, "error": "tenant_scope_conflict"}
                con.execute("ROLLBACK")
                return {"ok": row[1] == "completed", "status": row[1],
                        "result": json.loads(row[2]) if row[2] else None,
                        "external_operation_id": row[4],
                        "re_execute_allowed": False,
                        "requires_reconciliation": row[1] in ("in_progress", "uncertain")}
            con.execute("INSERT INTO operations(operation_id, request_digest, status, result, tenant, external_operation_id) "
                        "VALUES(?,?, 'in_progress', NULL, ?, ?)",
                        (str(operation_id), str(request_digest), str(tenant), str(external_operation_id or "")))
            con.execute("COMMIT")
            return {"ok": True, "status": "in_progress", "started": True, "re_execute_allowed": False}
        finally:
            con.close()

    def complete(self, operation_id: str, result) -> dict:
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            cur = con.execute("UPDATE operations SET status='completed', result=? WHERE operation_id=? AND status='in_progress'",
                              (json.dumps(result, sort_keys=True), str(operation_id)))
            con.execute("COMMIT")
            return {"ok": cur.rowcount == 1, "status": "completed" if cur.rowcount else "unchanged"}
        finally:
            con.close()

    def get(self, operation_id: str) -> dict | None:
        con = self._connect()
        try:
            row = self._row(con, operation_id)
            if not row:
                return None
            return {"operation_id": str(operation_id), "request_digest": row[0], "status": row[1],
                    "result": json.loads(row[2]) if row[2] else None, "tenant": row[3],
                    "external_operation_id": row[4]}
        finally:
            con.close()

    def reconcile(self, operation_id: str, outcome: str, evidence: str, actor: str,) -> dict:
        """Resolve interrupted/uncertain operation only with evidence + actor."""
        if outcome not in ("completed", "cancelled"):
            return {"ok": False, "error": "invalid_outcome"}
        if not str(evidence or "").strip() or not str(actor or "").strip():
            return {"ok": False, "error": "reconciliation_evidence_and_actor_required"}
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            row = self._row(con, operation_id)
            if not row:
                con.execute("ROLLBACK"); return {"ok": False, "error": "unknown_operation"}
            if row[1] not in ("in_progress", "uncertain"):
                con.execute("ROLLBACK"); return {"ok": False, "error": "operation_not_reconcilable"}
            con.execute("UPDATE operations SET status=?, evidence=?, actor=? WHERE operation_id=?",
                        (outcome, str(evidence)[:300], str(actor), str(operation_id)))
            con.execute("COMMIT")
            return {"ok": True, "operation_id": str(operation_id), "status": outcome,
                    "actor": actor, "evidence": str(evidence)[:200]}
        finally:
            con.close()
