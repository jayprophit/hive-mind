"""Versioned evidence events, durable outbox and idempotent ingestion for Hive Mind."""
from __future__ import annotations
import json, secrets, sqlite3, time
from datetime import datetime, timezone
from .results_registry import ResultsRegistry, ResultsRegistryError, _redact
import hashlib

SCHEMA = "hive.evidence-event/v1"
STATUSES = ("pending", "sent", "failed")

class EvidenceSyncError(ValueError):
    pass

def _ts(value=None):
    if value is None:
        return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if not isinstance(value, str):
        raise EvidenceSyncError("timestamp must be string")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None: raise ValueError("timezone required")
        return parsed.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError as exc:
        raise EvidenceSyncError("invalid timestamp") from exc

def make_event(*, event_id=None, project_id, source, payload, created_at=None):
    if not project_id or not source or not isinstance(payload, dict):
        raise EvidenceSyncError("project_id, source and payload required")
    return {"schema": SCHEMA, "event_id": event_id or "EVT-" + secrets.token_hex(12),
            "project_id": project_id, "source": source, "created_at": _ts(created_at),
            "payload": payload}

def validate_event(event):
    if not isinstance(event, dict): raise EvidenceSyncError("event must be object")
    for key in ("event_id", "project_id", "source", "schema", "created_at", "payload"):
        if key not in event: raise EvidenceSyncError("missing event field: %s" % key)
    if event["schema"] != SCHEMA: raise EvidenceSyncError("unsupported event schema")
    if not isinstance(event["event_id"], str) or not event["event_id"]:
        raise EvidenceSyncError("invalid event_id")
    if not isinstance(event["project_id"], str) or not event["project_id"]:
        raise EvidenceSyncError("invalid project_id")
    if not isinstance(event["source"], str) or not event["source"]:
        raise EvidenceSyncError("invalid source")
    _ts(event["created_at"])
    if not isinstance(event["payload"], dict): raise EvidenceSyncError("payload must be object")
    if event["payload"].get("project_id") is not None and event["payload"]["project_id"] != event["project_id"]:
        raise EvidenceSyncError("event and payload project_id disagree")
    return event

class Outbox:
    def __init__(self, path):
        self.path = str(path); self._db = None
        try:
            self._db = sqlite3.connect(self.path, timeout=30, isolation_level=None)
            self._db.execute("PRAGMA journal_mode=WAL")
            self._db.execute("PRAGMA synchronous=FULL")
            self._db.execute("PRAGMA busy_timeout=30000")
            self._db.execute("BEGIN IMMEDIATE")
            self._db.execute("""CREATE TABLE IF NOT EXISTS outbox(
                event_id TEXT PRIMARY KEY, event_json TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
                attempts INTEGER NOT NULL DEFAULT 0, last_error TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""")
            self._db.execute("""CREATE TABLE IF NOT EXISTS outbox_transfers(
                id INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT NOT NULL, status TEXT NOT NULL,
                error TEXT, attempt INTEGER NOT NULL, timestamp TEXT NOT NULL)""")
            self._db.execute("""CREATE TRIGGER IF NOT EXISTS outbox_transfers_no_update BEFORE UPDATE ON outbox_transfers
                BEGIN SELECT RAISE(ABORT,'append-only transfer history'); END""")
            self._db.execute("""CREATE TRIGGER IF NOT EXISTS outbox_transfers_no_delete BEFORE DELETE ON outbox_transfers
                BEGIN SELECT RAISE(ABORT,'append-only transfer history'); END""")
            self._db.execute("COMMIT")
        except Exception:
            if self._db is not None: self._db.close()
            raise

    def enqueue(self, event):
        validate_event(event)
        now = _ts()
        con = self._db
        con.execute("BEGIN IMMEDIATE")
        try:
            row = con.execute("SELECT status FROM outbox WHERE event_id=?", (event["event_id"],)).fetchone()
            safe = _redact(event)
            safe_json = json.dumps(safe, sort_keys=True)
            if row:
                old_json = con.execute("SELECT event_json FROM outbox WHERE event_id=?", (event["event_id"],)).fetchone()[0]
                con.execute("ROLLBACK")
                if old_json != safe_json:
                    raise EvidenceSyncError("duplicate event_id with different payload")
                return {"ok": True, "duplicate": True, "event_id": event["event_id"], "status": row[0]}
            con.execute("INSERT INTO outbox(event_id,event_json,status,attempts,last_error,created_at,updated_at) VALUES(?,?,'pending',0,NULL,?,?)",
                        (event["event_id"], safe_json, safe["created_at"], now))
            con.execute("COMMIT")
            return {"ok": True, "duplicate": False, "event_id": event["event_id"], "status": "pending"}
        except Exception:
            try: con.execute("ROLLBACK")
            except sqlite3.Error: pass
            raise

    def pending(self, limit=100):
        cur = self._db.execute("SELECT event_json FROM outbox WHERE status='pending' ORDER BY rowid LIMIT ?", (int(limit),))
        return [json.loads(r[0]) for r in cur.fetchall()]

    def mark_sent(self, event_id):
        now = _ts(); con = self._db; con.execute("BEGIN IMMEDIATE")
        try:
            cur = con.execute("UPDATE outbox SET status='sent',attempts=attempts+1,last_error=NULL,updated_at=? WHERE event_id=? AND status='pending'", (now, event_id))
            if cur.rowcount == 1:
                con.execute("INSERT INTO outbox_transfers(event_id,status,error,attempt,timestamp) SELECT event_id,'sent',NULL,attempts,? FROM outbox WHERE event_id=?", (now, event_id))
            con.execute("COMMIT")
            return {"ok": cur.rowcount == 1, "event_id": event_id, "status": "sent"}
        except Exception:
            try: con.execute("ROLLBACK")
            except sqlite3.Error: pass
            raise

    def mark_failed(self, event_id, error):
        now = _ts(); con = self._db; con.execute("BEGIN IMMEDIATE")
        try:
            safe_error = _redact(str(error))
            cur = con.execute("UPDATE outbox SET status='failed',attempts=attempts+1,last_error=?,updated_at=? WHERE event_id=? AND status='pending'", (safe_error, now, event_id))
            if cur.rowcount == 1:
                con.execute("INSERT INTO outbox_transfers(event_id,status,error,attempt,timestamp) SELECT event_id,'failed',last_error,attempts,? FROM outbox WHERE event_id=?", (now, event_id))
            con.execute("COMMIT")
            return {"ok": cur.rowcount == 1, "event_id": event_id, "status": "failed"}
        except Exception:
            try: con.execute("ROLLBACK")
            except sqlite3.Error: pass
            raise

    def history(self, event_id):
        cur = self._db.execute("SELECT status,error,attempt,timestamp FROM outbox_transfers WHERE event_id=? ORDER BY id", (event_id,))
        return [{"status": r[0], "error": r[1], "attempt": r[2], "timestamp": r[3]} for r in cur.fetchall()]

    def retry(self, event_id):
        now = _ts(); con = self._db; con.execute("BEGIN IMMEDIATE")
        try:
            cur = con.execute("UPDATE outbox SET status='pending',updated_at=? WHERE event_id=? AND status='failed'", (now, event_id))
            con.execute("COMMIT")
            return {"ok": cur.rowcount == 1, "event_id": event_id, "status": "pending"}
        except Exception:
            try: con.execute("ROLLBACK")
            except sqlite3.Error: pass
            raise

    def status(self, event_id):
        row = self._db.execute("SELECT status,attempts,last_error,updated_at FROM outbox WHERE event_id=?", (event_id,)).fetchone()
        if not row: return None
        return {"event_id": event_id, "status": row[0], "attempts": row[1], "last_error": row[2], "updated_at": row[3]}

    def close(self):
        self._db.close()

class IngestionService:
    def __init__(self, registry_path, ledger_path):
        self.registry = None; self._db = None
        try:
            self.registry = ResultsRegistry(registry_path)
            self.ledger_path = str(ledger_path)
            self._db = sqlite3.connect(self.ledger_path, timeout=30, isolation_level=None)
            self._db.execute("PRAGMA journal_mode=WAL")
            self._db.execute("PRAGMA synchronous=FULL")
            self._db.execute("PRAGMA busy_timeout=30000")
            self._db.execute("BEGIN IMMEDIATE")
            self._db.execute("""CREATE TABLE IF NOT EXISTS sync_ledger(
                event_id TEXT PRIMARY KEY, project_id TEXT NOT NULL, status TEXT NOT NULL,
                result_id TEXT, error TEXT, received_at TEXT NOT NULL, updated_at TEXT NOT NULL,
                payload_hash TEXT)""")
            cols = {r[1] for r in self._db.execute("PRAGMA table_info(sync_ledger)")}
            if "payload_hash" not in cols:
                self._db.execute("ALTER TABLE sync_ledger ADD COLUMN payload_hash TEXT")
            self._db.execute("COMMIT")
        except Exception:
            if self._db is not None: self._db.close()
            if self.registry is not None: self.registry.close()
            raise

    def ingest(self, event):
        validate_event(event)
        now = _ts()
        payload_hash = hashlib.sha256(json.dumps(_redact(event), sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        row = self._db.execute("SELECT status,result_id,payload_hash FROM sync_ledger WHERE event_id=?", (event["event_id"],)).fetchone()
        if row and row[2] is not None and row[2] != payload_hash:
            raise EvidenceSyncError("duplicate event_id with different payload")
        if row and row[0] == "received":
            return {"ok": True, "duplicate": True, "event_id": event["event_id"], "result_id": row[1]}
        # A failed transfer may be retried; received events are immutable.
        self._db.execute("BEGIN IMMEDIATE")
        try:
            if row is None:
                self._db.execute("INSERT INTO sync_ledger(event_id,project_id,status,result_id,error,received_at,updated_at,payload_hash) VALUES(?,?,'pending',NULL,NULL,?,?,?)",
                                 (event["event_id"], event["project_id"], now, now, payload_hash))
            else:
                self._db.execute("UPDATE sync_ledger SET status='pending',error=NULL,updated_at=>,payload_hash=? WHERE event_id=?", (now, payload_hash, event["event_id"]))
            self._db.execute("COMMIT")
        except Exception:
            self._db.execute("ROLLBACK"); raise
        try:
            payload = dict(event["payload"])
            payload.setdefault("project_id", event["project_id"])
            payload.setdefault("source", event["source"])
            payload.setdefault("timestamp", event["created_at"])
            deterministic_id = "RES-EVT-" + hashlib.sha256(event["event_id"].encode()).hexdigest()[:20]
            existing = self.registry.get(deterministic_id)
            if existing:
                rec = {"result_id": existing["result_id"]}
            else:
                payload["result_id"] = deterministic_id
                payload["fingerprint"] = "EVTFP:" + event["event_id"]
                payload["deduplicate"] = False
                try:
                    rec = self.registry.record(**payload)
                except sqlite3.IntegrityError:
                    existing = self.registry.get(deterministic_id)
                    if not existing: raise
                    rec = {"result_id": existing["result_id"]}
            con = self._db; con.execute("BEGIN IMMEDIATE")
            try:
                con.execute("UPDATE sync_ledger SET status='received',result_id=?,error=NULL,updated_at=? WHERE event_id=?",
                            (rec["result_id"], _ts(), event["event_id"]))
                con.execute("COMMIT")
            except Exception:
                con.execute("ROLLBACK"); raise
            return {"ok": True, "duplicate": False, "event_id": event["event_id"], "result_id": rec["result_id"]}
        except Exception as exc:
            con = self._db; con.execute("BEGIN IMMEDIATE")
            try:
                con.execute("UPDATE sync_ledger SET status='failed',error=>,updated_at=? WHERE event_id=?",
                            (_redact(str(exc)), _ts(), event["event_id"]))
                con.execute("COMMIT")
            except Exception:
                con.execute("ROLLBACK")
            raise EvidenceSyncError("ingestion failed: %s" % exc) from exc

    def status(self, event_id):
        row = self._db.execute("SELECT project_id,status,result_id,error,received_at,updated_at FROM sync_ledger WHERE event_id=?", (event_id,)).fetchone()
        if not row: return None
        return {"event_id": event_id, "project_id": row[0], "status": row[1], "result_id": row[2],
                "error": row[3], "received_at": row[4], "updated_at": row[5]}

    def drain(self, outbox, limit=100):
        results = []
        for event in outbox.pending(limit):
            try:
                ing = self.ingest(event)
                outbox.mark_sent(event["event_id"])
                results.append({"event_id": event["event_id"], "sent": True, "result": ing})
            except Exception as exc:
                outbox.mark_failed(event["event_id"], exc)
                results.append({"event_id": event["event_id"], "sent": False, "error": str(exc)})
        return results

    def close(self):
        self.registry.close(); self._db.close()
