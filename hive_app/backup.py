"""SQLite backup/restore helpers with integrity verification (HM-P1F-006)."""
from __future__ import annotations

import sqlite3
import time


def get_security_epoch(path: str) -> int:
    con = sqlite3.connect(str(path), timeout=30)
    try:
        try:
            return int(con.execute("SELECT epoch FROM _hive_security_state LIMIT 1").fetchone()[0])
        except Exception:
            return 0
    finally:
        con.close()


def set_security_epoch(path: str, epoch: int) -> int:
    con = sqlite3.connect(str(path), timeout=30)
    try:
        con.execute("CREATE TABLE IF NOT EXISTS _hive_security_state(epoch INTEGER NOT NULL)")
        con.execute("DELETE FROM _hive_security_state")
        con.execute("INSERT INTO _hive_security_state(epoch) VALUES(?)", (int(epoch),))
        con.commit()
        return int(epoch)
    finally:
        con.close()


def backup_sqlite(source: str, destination: str, created_at: float | None = None) -> dict:
    created = time.time() if created_at is None else float(created_at)
    security_epoch = get_security_epoch(str(source))
    src = sqlite3.connect(str(source), timeout=30)
    dst = sqlite3.connect(str(destination), timeout=30)
    try:
        src.backup(dst)
        dst.execute("CREATE TABLE IF NOT EXISTS _hive_backup_meta(created_at REAL NOT NULL, source TEXT NOT NULL)")
        dst.execute("ALTER TABLE _hive_backup_meta ADD COLUMN security_epoch INTEGER NOT NULL DEFAULT 0") if False else None
        cols = [r[1] for r in dst.execute("PRAGMA table_info(_hive_backup_meta)")]
        if "security_epoch" not in cols and cols:
            dst.execute("ALTER TABLE _hive_backup_meta ADD COLUMN security_epoch INTEGER NOT NULL DEFAULT 0")
        dst.execute("DELETE FROM _hive_backup_meta")
        dst.execute("INSERT INTO _hive_backup_meta(created_at, source, security_epoch) VALUES(?,?,?)",
                    (created, str(source), int(security_epoch)))
        dst.commit()
        ok = dst.execute("PRAGMA integrity_check").fetchone()[0]
        return {"ok": ok == "ok", "integrity": ok, "source": str(source),
                "destination": str(destination), "created_at": created, "security_epoch": int(security_epoch)}
    finally:
        dst.close()
        src.close()


def verify_sqlite(path: str) -> dict:
    con = sqlite3.connect(str(path), timeout=30)
    try:
        rows = con.execute("PRAGMA integrity_check").fetchall()
        created = None
        epoch = 0
        try:
            row = con.execute("SELECT created_at, security_epoch FROM _hive_backup_meta ORDER BY created_at DESC LIMIT 1").fetchone()
            if row:
                created = float(row[0])
                epoch = int(row[1] or 0)
        except sqlite3.OperationalError:
            pass
        return {"ok": rows == [("ok",)], "result": rows[0][0] if rows else "empty",
                "created_at": created, "security_epoch": epoch}
    finally:
        con.close()


def restore_sqlite(backup_path: str, destination: str, max_age_seconds: float | None = None,
                   now: float | None = None, current_state_path: str | None = None,
                   reject_rollback: bool = True) -> dict:
    check = verify_sqlite(backup_path)
    if not check["ok"]:
        return {"ok": False, "error": "backup_integrity_failed", "integrity": check}
    if current_state_path and reject_rollback:
        current_epoch = get_security_epoch(str(current_state_path))
        backup_epoch = int(check.get("security_epoch") or 0)
        if backup_epoch < current_epoch:
            return {"ok": False, "error": "rollback_resurrection_rejected",
                    "backup_security_epoch": backup_epoch, "current_security_epoch": current_epoch,
                    "note": "older security state could resurrect revoked keys/nonces/settlements"}
    if max_age_seconds is not None:
        now = time.time() if now is None else float(now)
        if check.get("created_at") is None:
            return {"ok": False, "error": "backup_has_no_timestamp"}
        age = now - float(check["created_at"])
        if age > float(max_age_seconds):
            return {"ok": False, "error": "stale_backup_rejected", "age_seconds": round(age, 2),
                    "note": "restoring old snapshots can resurrect revoked identities/nonces/settled budget state"}
    src = sqlite3.connect(str(backup_path), timeout=30)
    dst = sqlite3.connect(str(destination), timeout=30)
    try:
        src.backup(dst)
        dst.commit()
        result = verify_sqlite(str(destination))
        return {"ok": result["ok"], "restored_to": str(destination), "integrity": result}
    finally:
        dst.close()
        src.close()
