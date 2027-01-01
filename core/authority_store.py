"""Persistent single-use and revocation ledger for signed task authority."""
from __future__ import annotations
import math, sqlite3, time


class AuthorityStoreError(ValueError):
    pass


class AuthorityStore:
    def __init__(self, path):
        self.path = str(path)
        self._db = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA synchronous=FULL")
        self._db.execute("PRAGMA busy_timeout=30000")
        self._db.execute("BEGIN IMMEDIATE")
        self._db.execute("CREATE TABLE IF NOT EXISTS authority_nonces(nonce TEXT PRIMARY KEY, status TEXT NOT NULL, task_id TEXT NOT NULL, worker_id TEXT NOT NULL, expires_at REAL NOT NULL, reason TEXT NOT NULL DEFAULT '', consumed_at REAL)")
        self._db.execute("COMMIT")

    def _tx(self):
        con = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("PRAGMA busy_timeout=30000")
        con.execute("BEGIN IMMEDIATE")
        return con

    def consume(self, authority, *, policy, repository, task_id, operation, worker_id, now=None):
        """Verify signature/bindings then atomically mark nonce single-use."""
        verified = policy.verify(authority, repository=repository, task_id=task_id,
                                 operation=operation, worker_id=worker_id, now=now)
        nonce = verified.get("nonce")
        expires = verified.get("expires_at")
        if not isinstance(nonce, str) or not nonce or not isinstance(expires, (int, float)) or isinstance(expires, bool) or not math.isfinite(expires):
            raise AuthorityStoreError("invalid authority nonce or expiry")
        now = time.time() if now is None else float(now)
        con = self._tx()
        try:
            row = con.execute("SELECT status FROM authority_nonces WHERE nonce=?", (nonce,)).fetchone()
            if row:
                con.execute("ROLLBACK")
                if row[0] == "revoked":
                    raise AuthorityStoreError("authority revoked")
                raise AuthorityStoreError("authority replay rejected")
            con.execute("INSERT INTO authority_nonces(nonce,status,task_id,worker_id,expires_at,reason,consumed_at) VALUES(?,?,?,?,?,'',?)",
                        (nonce, "used", task_id, worker_id, float(expires), now))
            con.execute("COMMIT")
            return verified
        except Exception:
            try: con.execute("ROLLBACK")
            except sqlite3.Error: pass
            raise
        finally:
            con.close()

    def revoke(self, nonce, reason, now=None):
        if not isinstance(nonce, str) or not nonce:
            raise AuthorityStoreError("nonce required")
        if not isinstance(reason, str) or not reason.strip():
            raise AuthorityStoreError("revocation reason required")
        now = time.time() if now is None else float(now)
        con = self._tx()
        try:
            row = con.execute("SELECT 1 FROM authority_nonces WHERE nonce=?", (nonce,)).fetchone()
            if row:
                con.execute("UPDATE authority_nonces SET status='revoked',reason=? WHERE nonce=?", (reason.strip(), nonce))
            else:
                # revocation before first use, expiry 0 marks unusable until consume check sees revoked
                con.execute("INSERT INTO authority_nonces(nonce,status,task_id,worker_id,expires_at,reason,consumed_at) VALUES(?,'revoked','','',0,?,?)", (nonce, reason.strip(), now))
            con.execute("COMMIT")
            return {"ok": True, "nonce": nonce, "status": "revoked"}
        except Exception:
            con.execute("ROLLBACK"); raise
        finally:
            con.close()

    def status(self, nonce):
        con = self._db
        row = con.execute("SELECT status,reason,consumed_at FROM authority_nonces WHERE nonce=?", (nonce,)).fetchone()
        if not row:
            return None
        return {"nonce": nonce, "status": row[0], "reason": row[1], "consumed_at": row[2]}

    def close(self):
        self._db.close()
