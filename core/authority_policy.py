"""Trusted task authority verification and atomic resource reservations (HM-PRE-F001/F005/F006)."""
from __future__ import annotations
import hashlib, hmac, json, math, secrets, sqlite3, time


class AuthorityError(ValueError):
    pass


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


class TrustedPolicy:
    """Owner-side HMAC signing authority; zero-spend ceiling is server-owned."""
    def __init__(self, key_bytes: bytes, zero_spend_only: bool = True):
        if not isinstance(key_bytes, bytes) or len(key_bytes) < 16:
            raise AuthorityError("policy key must be at least 16 bytes")
        self._key = key_bytes
        self.zero_spend_only = bool(zero_spend_only)

    def issue(self, *, repository, task_id, operations, worker_id, expires_at, max_cost_gbp=0.0, now=None):
        now = time.time() if now is None else float(now)
        if not isinstance(repository, str) or not repository.strip():
            raise AuthorityError("repository required")
        if not isinstance(task_id, str) or not task_id.strip():
            raise AuthorityError("task_id required")
        if not isinstance(operations, list) or not operations or not all(isinstance(o, str) and o for o in operations):
            raise AuthorityError("operations required")
        if not isinstance(worker_id, str) or not worker_id.strip():
            raise AuthorityError("worker_id required")
        if isinstance(max_cost_gbp, bool) or not isinstance(max_cost_gbp, (int, float)) or not math.isfinite(max_cost_gbp) or max_cost_gbp < 0:
            raise AuthorityError("max_cost_gbp must be finite and non-negative")
        if self.zero_spend_only and max_cost_gbp != 0:
            raise AuthorityError("zero-spend policy forbids positive authority")
        if not isinstance(expires_at, (int, float)) or isinstance(expires_at, bool) or not math.isfinite(expires_at) or expires_at <= now:
            raise AuthorityError("expires_at must be in the future")
        payload = {"schema": "hive.authority/v1", "repository": repository.strip(),
                   "task_id": task_id.strip(), "operations": sorted(set(operations)),
                   "worker_id": worker_id.strip(), "max_cost_gbp": float(max_cost_gbp),
                   "issued_at": now, "expires_at": float(expires_at), "nonce": secrets.token_hex(16)}
        sig = hmac.new(self._key, _canonical(payload), hashlib.sha256).hexdigest()
        return {"payload": payload, "signature": sig}

    def verify(self, authority, *, repository, task_id, operation, worker_id, now=None):
        now = time.time() if now is None else float(now)
        if not isinstance(authority, dict) or not isinstance(authority.get("payload"), dict):
            raise AuthorityError("authority object required")
        if not isinstance(authority.get("signature"), str):
            raise AuthorityError("authority signature required")
        payload = authority["payload"]
        expected = hmac.new(self._key, _canonical(payload), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, authority["signature"]):
            raise AuthorityError("invalid authority signature")
        if payload.get("schema") != "hive.authority/v1":
            raise AuthorityError("invalid authority schema")
        if payload.get("repository") != repository or payload.get("task_id") != task_id:
            raise AuthorityError("authority binding mismatch")
        if payload.get("worker_id") != worker_id or operation not in payload.get("operations", []):
            raise AuthorityError("operation or worker not authorised")
        expires = payload.get("expires_at")
        if not isinstance(expires, (int, float)) or isinstance(expires, bool) or not math.isfinite(expires) or now >= expires:
            raise AuthorityError("authority expired")
        cost = payload.get("max_cost_gbp")
        if not isinstance(cost, (int, float)) or isinstance(cost, bool) or not math.isfinite(cost) or cost < 0:
            raise AuthorityError("invalid expenditure authority")
        if self.zero_spend_only and cost != 0:
            raise AuthorityError("zero-spend policy violation")
        return dict(payload)


class ReservationLedger:
    """Transactional SQLite reservation store with expiry and bounded units."""
    def __init__(self, path):
        self.path = str(path)
        self._init()

    def _connect(self):
        con = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("PRAGMA synchronous=FULL")
        con.execute("PRAGMA busy_timeout=30000")
        con.row_factory = sqlite3.Row
        return con

    def _init(self):
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            con.execute("CREATE TABLE IF NOT EXISTS reservations(id TEXT PRIMARY KEY, task_id TEXT NOT NULL, worker_id TEXT NOT NULL, resource_key TEXT NOT NULL, units INTEGER NOT NULL, expires_at REAL NOT NULL, status TEXT NOT NULL, created_at REAL NOT NULL)")
            con.execute("COMMIT")
        finally:
            con.close()

    def reserve(self, task_id, worker_id, resource_key, units=1, expires_at=None, capacity=1, now=None):
        now = time.time() if now is None else float(now)
        if not isinstance(units, int) or isinstance(units, bool) or units <= 0:
            raise AuthorityError("units must be positive integer")
        if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity <= 0:
            raise AuthorityError("capacity must be positive integer")
        if not isinstance(expires_at, (int, float)) or isinstance(expires_at, bool) or not math.isfinite(expires_at) or expires_at <= now:
            raise AuthorityError("reservation expiry must be in the future")
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            con.execute("UPDATE reservations SET status='expired' WHERE status='active' AND expires_at<=?", (now,))
            used = con.execute("SELECT COALESCE(SUM(units),0) FROM reservations WHERE resource_key=? AND status='active'", (resource_key,)).fetchone()[0]
            if used + units > capacity:
                con.execute("ROLLBACK")
                return {"ok": False, "reason": "capacity_unavailable", "used": used, "capacity": capacity}
            rid = "res-" + secrets.token_hex(12)
            con.execute("INSERT INTO reservations VALUES(?,?,?,?,?,?,'active',?)", (rid, task_id, worker_id, resource_key, units, float(expires_at), now))
            con.execute("COMMIT")
            return {"ok": True, "reservation_id": rid, "resource_key": resource_key, "units": units, "expires_at": float(expires_at)}
        except Exception:
            con.execute("ROLLBACK")
            raise
        finally:
            con.close()

    def release(self, reservation_id, now=None):
        now = time.time() if now is None else float(now)
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            cur = con.execute("UPDATE reservations SET status='released' WHERE id=? AND status='active'", (reservation_id,))
            con.execute("COMMIT")
            return {"ok": cur.rowcount == 1}
        finally:
            con.close()

    def expire_stale(self, now=None):
        now = time.time() if now is None else float(now)
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            cur = con.execute("UPDATE reservations SET status='expired' WHERE status='active' AND expires_at<=?", (now,))
            con.execute("COMMIT")
            return cur.rowcount
        finally:
            con.close()

    def active(self, resource_key=None, now=None):
        now = time.time() if now is None else float(now)
        con = self._connect()
        try:
            if resource_key is None:
                rows = con.execute("SELECT * FROM reservations WHERE status='active' AND expires_at>? ORDER BY created_at", (now,)).fetchall()
            else:
                rows = con.execute("SELECT * FROM reservations WHERE status='active' AND expires_at>? AND resource_key=? ORDER BY created_at", (now, resource_key)).fetchall()
            return [dict(r) for r in rows]
        finally:
            con.close()
