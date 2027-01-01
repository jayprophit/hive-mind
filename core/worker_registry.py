"""SQLite worker directory. Each mutation and its audit event commit together."""
from __future__ import annotations

import contextlib
import hashlib
import hmac
import json
from pathlib import Path
import re
import sqlite3
import time
import sys

DEFAULT_HEARTBEAT_TTL = 120.0
# Only a heartbeat can activate a worker. Resuming requires a new heartbeat.
_TRANSITIONS = {
    "registered": {"suspended", "revoked"},
    "active": {"draining", "suspended", "revoked"},
    "draining": {"registered", "suspended", "revoked"},
    "suspended": {"registered", "revoked"},
    "revoked": set(),
}
STATUSES = tuple(_TRANSITIONS)
_SCHEMA = {
    "workers": """CREATE TABLE workers (
        worker_id TEXT PRIMARY KEY NOT NULL, name TEXT NOT NULL,
        capabilities TEXT NOT NULL, environment TEXT NOT NULL,
        auth_fingerprint TEXT NOT NULL, status TEXT NOT NULL,
        registered_at REAL NOT NULL, heartbeat_at REAL NOT NULL,
        changed_at REAL NOT NULL)""",
    "worker_events": """CREATE TABLE worker_events (
        event_id INTEGER PRIMARY KEY, worker_id TEXT NOT NULL REFERENCES workers,
        event TEXT NOT NULL, status TEXT NOT NULL, occurred_at REAL NOT NULL)""",
}


class WorkerError(ValueError):
    pass


def _timestamp(value):
    if type(value) not in (int, float) or not 0 <= value <= sys.float_info.max:
        raise WorkerError("expected finite non-negative time")
    return float(value)


def _text(value):
    if not isinstance(value, str) or not value.strip():
        raise WorkerError("expected non-empty string")
    return value


def _fingerprint(token):
    return hashlib.sha256(_text(token).encode("utf-8")).hexdigest()


def _inventory(caps, env):
    if not isinstance(caps, (list, tuple)) or not caps:
        raise WorkerError("missing capabilities")
    for cap in caps:
        _text(cap)
    if not isinstance(env, dict):
        raise WorkerError("invalid environment")
    _text(env.get("os"))
    if "arch" in env:
        _text(env["arch"])
    try:
        return json.dumps(caps), json.dumps(env, allow_nan=False, sort_keys=True)
    except (TypeError, ValueError) as exc:
        raise WorkerError("invalid inventory") from exc


def _public(row):
    status = row["status"]
    if status not in STATUSES or not re.fullmatch("[0-9a-f]{64}", row["auth_fingerprint"]):
        raise WorkerError("invalid stored worker")
    caps = json.loads(row["capabilities"])
    env = json.loads(row["environment"])
    _inventory(caps, env)
    start, last, changed = map(_timestamp, (row["registered_at"], row["heartbeat_at"], row["changed_at"]))
    if not start <= last <= changed:
        raise WorkerError("invalid stored timestamps")
    return dict(worker_id=_text(row["worker_id"]), name=_text(row["name"]),
                capabilities=caps, environment=env, status=status,
                registered_at=start, heartbeat_at=last, authenticated=status != "revoked",
                revoked_at=changed if status == "revoked" else None)


class WorkerRegistry:
    def __init__(self, path, admin_token=None):
        self.path = Path(path).absolute()
        self.admin_token = admin_token
        if self.path.exists():
            # Another process may be creating the schema in its first transaction.
            for delay in (0.01, 0.03, 0.1, 0.3, 0):
                try:
                    with self._transaction():
                        break
                except WorkerError as exc:
                    if not delay or str(exc) != "registry initializing":
                        raise
                    time.sleep(delay)

    @contextlib.contextmanager
    def _transaction(self, write=False, initialize=False):
        try:
            if initialize:
                self.path.parent.mkdir(parents=True, exist_ok=True)
            mode = "rwc" if initialize else ("rw" if write else "ro")
            uri = self.path.as_uri() + "?mode=" + mode
            with contextlib.closing(sqlite3.connect(uri, uri=True, timeout=10,
                                                   isolation_level=None)) as db:
                db.row_factory = sqlite3.Row
                db.execute("PRAGMA foreign_keys=ON")
                if write:
                    # SQLite can return BUSY immediately during a journal mode change.
                    for delay in (0.01, 0.03, 0.1, 0.3, 0):
                        try:
                            journal = db.execute("PRAGMA journal_mode=WAL").fetchone()[0]
                            break
                        except sqlite3.OperationalError as exc:
                            if not delay or getattr(exc, "sqlite_errorcode", None) != sqlite3.SQLITE_BUSY:
                                raise
                            time.sleep(delay)
                    if journal != "wal":
                        raise WorkerError("WAL unavailable")
                    db.execute("PRAGMA synchronous=FULL")
                db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                version = db.execute("PRAGMA user_version").fetchone()[0]
                tables = dict(db.execute("SELECT name, sql FROM sqlite_master WHERE type='table'"))
                if initialize and not tables and version == 0:
                    for sql in _SCHEMA.values():
                        db.execute(sql)
                    db.execute("PRAGMA user_version=1")
                elif not tables and version == 0:
                    raise WorkerError("registry initializing")
                elif version != 1 or tables != _SCHEMA:
                    raise WorkerError("invalid worker registry schema")
                yield db
                db.commit()
        except (sqlite3.Error, OSError, json.JSONDecodeError) as exc:
            raise WorkerError("worker registry unavailable or invalid") from exc

    def require_admin(self, admin_token):
        if not hmac.compare_digest(_fingerprint(admin_token), _fingerprint(self.admin_token)):
            raise WorkerError("authorization denied")

    @staticmethod
    def _row(db, worker_id):
        row = db.execute("SELECT * FROM workers WHERE worker_id=?", (_text(worker_id),)).fetchone()
        if row is None:
            raise WorkerError("unknown worker")
        return row

    def _record(self, db, worker_id, event):
        row = self._row(db, worker_id)
        db.execute("INSERT INTO worker_events(worker_id,event,status,occurred_at) VALUES (?,?,?,?)",
                   (worker_id, event, row["status"], row["changed_at"]))
        return _public(row)

    def register(self, worker_id, name, capabilities, environment, token, admin_token, now=None):
        self.require_admin(admin_token)
        _text(worker_id)
        name = _text(name).strip()
        caps, env = _inventory(capabilities, environment)
        if len(_text(token).strip()) < 16:
            raise WorkerError("worker token must be at least 16 characters")
        stamp = _timestamp(time.time() if now is None else now)
        with self._transaction(write=True, initialize=True) as db:
            if db.execute("SELECT 1 FROM workers WHERE worker_id=?", (worker_id,)).fetchone():
                raise WorkerError("duplicate worker id")
            db.execute("INSERT INTO workers VALUES (?,?,?,?,?,'registered',?,?,?)",
                       (worker_id, name, caps, env, _fingerprint(token), stamp, stamp, stamp))
            return self._record(db, worker_id, "register")

    def heartbeat(self, worker_id, token, *, capabilities=None, environment=None, now=None):
        with self._transaction(write=True) as db:
            row = self._row(db, worker_id)
            worker = _public(row)
            if not hmac.compare_digest(_fingerprint(token), row["auth_fingerprint"]):
                raise WorkerError("authorization denied")
            if row["status"] in ("revoked", "suspended"):
                raise WorkerError("worker disabled")
            stamp = _timestamp(time.time() if now is None else now)
            if stamp < row["changed_at"]:
                raise WorkerError("heartbeat timestamp regression")
            caps, env = _inventory(worker["capabilities"] if capabilities is None else capabilities,
                                   worker["environment"] if environment is None else environment)
            status = "draining" if row["status"] == "draining" else "active"
            db.execute("""UPDATE workers SET capabilities=?,environment=?,status=?,
                          heartbeat_at=?,changed_at=? WHERE worker_id=?""",
                       (caps, env, status, stamp, stamp, worker_id))
            return self._record(db, worker_id, "heartbeat")

    def set_status(self, worker_id, status, admin_token, now=None):
        self.require_admin(admin_token)
        with self._transaction(write=True) as db:
            row = self._row(db, worker_id)
            if _text(status) not in _TRANSITIONS[_public(row)["status"]]:
                raise WorkerError("invalid worker transition")
            stamp = _timestamp(time.time() if now is None else now)
            if stamp < row["changed_at"]:
                raise WorkerError("status timestamp regression")
            db.execute("UPDATE workers SET status=?,changed_at=? WHERE worker_id=?",
                       (status, stamp, worker_id))
            return self._record(db, worker_id, "set_status")

    def public(self, worker_id):
        with self._transaction() as db:
            return _public(self._row(db, worker_id))

    def list_public(self):
        if not self.path.exists():
            return []
        with self._transaction() as db:
            return [_public(row) for row in db.execute("SELECT * FROM workers ORDER BY worker_id")]

    def available(self, now=None, ttl_seconds=DEFAULT_HEARTBEAT_TTL, required_capabilities=()):
        stamp = _timestamp(time.time() if now is None else now)
        ttl = _timestamp(ttl_seconds)
        if not isinstance(required_capabilities, (tuple, list, set, frozenset)):
            raise WorkerError("invalid capability filter")
        needed = {_text(c) for c in required_capabilities}
        return [w for w in self.list_public() if w["status"] == "active"
                and 0 <= stamp - w["heartbeat_at"] <= ttl
                and needed.issubset(w["capabilities"])]
