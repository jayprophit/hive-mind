"""SQLite backup/restore helpers with integrity verification (HM-P1F-006)."""
from __future__ import annotations

import sqlite3
import time


def backup_sqlite(source: str, destination: str, created_at: float | None = None) -> dict:
    created = time.time() if created_at is None else float(created_at)
    src = sqlite3.connect(str(source), timeout=30)
    dst = sqlite3.connect(str(destination), timeout=30)
    try:
        src.backup(dst)
        dst.execute("CREATE TABLE IF NOT EXISTS _hive_backup_meta(created_at REAL NOT NULL, source TEXT NOT NULL)")
        dst.execute("DELETE FROM _hive_backup_meta")
        dst.execute("INSERT INTO _hive_backup_meta(created_at, source) VALUES(?,?)", (created, str(source)))
        dst.commit()
        ok = dst.execute("PRAGMA integrity_check").fetchone()[0]
        return {"ok": ok == "ok", "integrity": ok, "source": str(source),
                "destination": str(destination), "created_at": created}
    finally:
        dst.close()
        src.close()


def verify_sqlite(path: str) -> dict:
    con = sqlite3.connect(str(path), timeout=30)
    try:
        rows = con.execute("PRAGMA integrity_check").fetchall()
        created = None
        try:
            row = con.execute("SELECT created_at FROM _hive_backup_meta ORDER BY created_at DESC LIMIT 1").fetchone()
            if row:
                created = float(row[0])
        except sqlite3.OperationalError:
            pass
        return {"ok": rows == [("ok",)], "result": rows[0][0] if rows else "empty", "created_at": created}
    finally:
        con.close()


def restore_sqlite(backup_path: str, destination: str, max_age_seconds: float | None = None,
                   now: float | None = None) -> dict:
    check = verify_sqlite(backup_path)
    if not check["ok"]:
        return {"ok": False, "error": "backup_integrity_failed", "integrity": check}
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
