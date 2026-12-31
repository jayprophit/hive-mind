"""SQLite backup/restore helpers with integrity verification (HM-P1F-006)."""
from __future__ import annotations

import sqlite3


def backup_sqlite(source: str, destination: str) -> dict:
    src = sqlite3.connect(str(source), timeout=30)
    dst = sqlite3.connect(str(destination), timeout=30)
    try:
        src.backup(dst)
        dst.commit()
        ok = dst.execute("PRAGMA integrity_check").fetchone()[0]
        return {"ok": ok == "ok", "integrity": ok, "source": str(source), "destination": str(destination)}
    finally:
        dst.close()
        src.close()


def verify_sqlite(path: str) -> dict:
    con = sqlite3.connect(str(path), timeout=30)
    try:
        rows = con.execute("PRAGMA integrity_check").fetchall()
        return {"ok": rows == [("ok",)], "result": rows[0][0] if rows else "empty"}
    finally:
        con.close()


def restore_sqlite(backup_path: str, destination: str) -> dict:
    check = verify_sqlite(backup_path)
    if not check["ok"]:
        return {"ok": False, "error": "backup_integrity_failed", "integrity": check}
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
