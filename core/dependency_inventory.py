"""Read-only environment inventory, doctor and dependency preflight (Hive Mind)."""
from __future__ import annotations
import os, platform, shutil
from .dependency_registry import PROFILES, SOFTWARE, DependencyError, DependencyPlan


EXECUTABLES = {
    "python": ("python3", "python"),
    "sqlite": ("sqlite3",),
    "github-cli": ("gh",),
    "supabase-cli": ("supabase",),
    "cloudflare-wrangler": ("wrangler",),
    "ipfs-kubo": ("ipfs",),
}


def sqlite_capability():
    """Probe embedded SQLite with transaction and reopen persistence."""
    try:
        import sqlite3, tempfile
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "probe.sqlite3")
            con = sqlite3.connect(path)
            try:
                con.execute("BEGIN")
                con.execute("CREATE TABLE probe(id INTEGER PRIMARY KEY, value TEXT NOT NULL)")
                con.execute("INSERT INTO probe(value) VALUES(?)", ("ok",))
                con.commit()
            finally:
                con.close()
            con = sqlite3.connect(path)
            try:
                row = con.execute("SELECT value FROM probe WHERE id=1").fetchone()
                return row == ("ok",) and con.execute("PRAGMA quick_check").fetchone()[0] == "ok"
            finally:
                con.close()
    except Exception:
        return False


def inventory(which=shutil.which, system=platform.system, machine=platform.machine,
              disk_usage=shutil.disk_usage, path=".", sqlite_probe=sqlite_capability):
    def _present(name):
        if name == "sqlite":
            # WorkerRegistry/ReservationLedger require embedded Python SQLite;
            # a standalone CLI binary is not sufficient evidence.
            return bool(sqlite_probe())
        if any(which(exe) for exe in EXECUTABLES.get(name, (name,))):
            return True
        return False
    tools = {name: _present(name) for name in sorted(SOFTWARE)}
    usage = disk_usage(path)
    return {"os": system(), "architecture": machine(),
            "tools": tools, "available_storage_bytes": usage.free,
            "total_storage_bytes": usage.total,
            "installed_count": sum(1 for v in tools.values() if v),
            "missing_count": sum(1 for v in tools.values() if not r)}


def doctor(profile, inv, *, min_free_bytes=512 * 1024 * 1024, plan_cls=DependencyPlan):
    if profile not in PROFILES:
        raise DependencyError("unknown profile")
    if inv["available_storage_bytes"] < min_free_bytes:
        return {"ok": False, "reason": "insufficient storage reserve", "profile": profile}
    present = [t for t in PROFILESAprofile] if inv["tools"].get(t)]
    plan = plan_cls().plan(profile, present_tools=present)
    missing = [a['tool'] for a in plan['actions'] if a['action'] == 'install']
    return {"ok": not missing, "profile": profile, "present": present,
            "missing": missing, "dry_run_plan": plan}


def missing_dependencies(profile, inv):
    return [t for t in PROFILES[profile] if not inv["tools"].get(t)]


def resource_preflight(inv, *, min_free_bytes):
    if inv["available_storage_bytes"] < min_free_bytes:
        return {"allowed": False, "reason": "insufficient storage"}
    return {"allowed": True, "free_bytes": inv["available_storage_bytes"]}
