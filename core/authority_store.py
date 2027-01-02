"""Persistent single-use and revocation ledger for signed task authority."""
from __future__ import annotations
import math, sqlite3, time


class AuthorityStoreError(ValueError):
    pass


class AuthorityStore:
    def __init__(self, path):
        self.path = str(path)
        self._db = None
        try:
            self._db = sqlite3.connect(self.path, timeout=30, isolation_level=None)
            self._db.execute("PRAGMA journal_mode=WAL")
            self._db.execute("PRAGMA synchronous=FULL")
            self._db.execute("PRAGMA busy_timeout=30000")
            self._db.execute("BEGIN IMMEDIATE")
            self._db.execute("CREATE TABLE IF NOT EXISTS authority_nonces(nonce TEXT PRIMARY KEY, status TEXT NOT NULL, task_id TEXT NOT NULL, worker_id TEXT NOT NULL, expires_at REAL NOT NULL, reason TEXT NOT NULL DEFAULT '', consumed_at REAL, revoked_at REAL)")
            cols = {r[1] for r in self._db.execute("PRAGMA table_info(authority_nonces)")}
            if "revoked_at" not in cols:
                self._db.execute("ALTER TABLE authority_nonces ADD COLUMN revoked_at REAL")
            self._db.execute("UPDATE authority_nonces SET expires_at=-1 WHERE status='revoked' AND expires_at=0")
            self._db.execute("COMMIT")
        except Exception:
            if self._db is not None:
                try: self._db.close()
                except sqlite3.Error: pass
            raise

    def _tx(self):
        con = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        try:
            con.execute("PRAGMA journal_mode=WAL")
            con.execute("PRAGMA busy_timeout=30000")
            con.execute("BEGIN IMMEDIATE")
            return con
        except Exception:
            con.close(); raise

    def consume(self, authority, *, policy, repository, task_id, operation, worker_id, now=None):
        """Verify signature/bindings then atomically mark nonce single-use."""
        verified = policy.verify(authority, repository=repository, task_id=task_id,
                                 operation=operation, worker_id=worker_id, now=now)
        nonce = verified.get("nonce")
        expires = verified.get("expires_at")
        if not isinstance(nonce, str) or not nonce or not isinstance(expires, (int, float)) or isinstance(expires, bool) or not math.isfinite(expires):
            raise AuthorityStoreError("invalid authority nonce or expiry")
        con = self._tx()
        try:
            # Recheck expiry after lock acquisition to close contention window.
            effective_now = time.time() if now is None else float(now)
            if effective_now >= float(expires):
                raise AuthorityStoreError("authority expired")
            row = con.execute("SELECT status FROM authority_nonces WHERE nonce=?", (nonce,)).fetchone()
            if row:
                if row[0] == "revoked":
                    raise AuthorityStoreError("authority revoked")
                raise AuthorityStoreError("authority replay rejected")
            con.execute("INSERT INTO authority_nonces(nonce,status,task_id,worker_id,expires_at,reason,consumed_at) VALUES(?,?,?,?,?,'',?)",
                        (nonce, "used", task_id, worker_id, float(expires), effective_now))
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
            row = con.execute("SELECT status,reason,revoked_at FROM authority_nonces WHERE nonce=?", (nonce,)).fetchone()
            if row and row[0] == "revoked":
                con.execute("ROLLBACK")
                return {"ok": True, "nonce": nonce, "status": "revoked", "revoked_at": row[2], "reason": row[1]}
            if row:
                con.execute("UPDATE authority_nonces SET status='revoked',reason=?,revoked_at=? WHERE nonce=?", (reason.strip(), now, nonce))
            else:
                con.execute("INSERT INTO authority_nonces(nonce,status,task_id,worker_id,expires_at,reason,consumed_at,revoked_at) VALUES(?,'revoked','','',-1,?,NULL,?)", (nonce, reason.strip(), now))
            con.execute("COMMIT")
            return {"ok": True, "nonce": nonce, "status": "revoked", "revoked_at": now}
        except Exception:
            try: con.execute("ROLLBACK")
            except sqlite3.Error: pass
            raise
        finally:
            con.close()

    def status(self, nonce):
        row = self._db.execute("SELECT status,reason,consumed_at,revoked_at FROM authority_nonces WHERE nonce=?", (nonce,)).fetchone()
        if not row:
            return None
        return {"nonce": nonce, "status": row[0], "reason": row[1], "consumed_at": row[2], "revoked_at": row[3]}

    def purge_expired(self, cutoff, now=None):
        """Remove terminal entries with a known expiry older than cutoff."""
        if isinstance(cutoff, bool) or not isinstance(cutoff, (int, float)) or not math.isfinite(cutoff):
            raise AuthorityStoreError("valid cutoff required")
        cutoff = float(cutoff)
        trusted_now = time.time() if now is None else float(now)
        if cutoff > trusted_now:
            raise AuthorityStoreError("purge cutoff cannot be in the future")
        con = self._tx()
        try:
            n = con.execute("DELETE FROM authority_nonces WHERE status IN ('used','revoked') AND expires_at > 0 AND expires_at < ?", (cutoff,)).rowcount
            con.execute("COMMIT")
            return n
        except Exception:
            try: con.execute("ROLLBACK")
            except sqlite3.Error: pass
            raise
        finally:
            con.close()

    def close(self):
        if self._db is not None:
            self._db.close(); self._db = None
