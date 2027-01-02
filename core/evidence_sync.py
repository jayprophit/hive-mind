"""Versioned evidence events, durable outbox and idempotent ingestion."""
from __future__ import annotations
import hashlib, json, secrets, sqlite3
from datetime import datetime, timezone
from .results_registry import ResultsRegistry, _redact
SCHEMA = "hive.evidence-event/v1"
class EvidenceSyncError(ValueError): pass
def _ts(value=None):
    if value is None: return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if not isinstance(value, str): raise EvidenceSyncError("timestamp must be string")
    try:
        p = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if p.tzinfo is None: raise ValueError
        return p.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError as e: raise EvidenceSyncError("invalid timestamp") from e
def make_event(*, event_id=None, project_id, source, payload, created_at=None):
    if not project_id or not source or not isinstance(payload, dict): raise EvidenceSyncError("project_id, source and payload required")
    return {"schema": SCHEMA, "event_id": event_id or "EVT-" + secrets.token_hex(12),
            "project_id": project_id, "source": source, "created_at": _ts(created_at), "payload": payload}
def validate_event(e):
    if not isinstance(e, dict): raise EvidenceSyncError("event must be object")
    for k in ("event_id","project_id","source","schema","created_at","payload"):
        if k not in e: raise EvidenceSyncError("missing event field: %s" % k)
    if e["schema"] != SCHEMA: raise EvidenceSyncError("unsupported event schema")
    for k in ("event_id","project_id","source"):
        if not isinstance(e[k], str) or not e[k]: raise EvidenceSyncError("invalid " + k)
    _ts(e["created_at"])
    if not isinstance(e["payload"], dict): raise EvidenceSyncError("payload must be object")
    if e["payload"].get("project_id") not in (None, e["project_id"]): raise EvidenceSyncError("event and payload project_id disagree")
    if e["payload"].get("source") not in (None, e["source"]): raise EvidenceSyncError("event and payload source disagree")
    return e
class Outbox:
    def __init__(self, path):
        self.path = str(path); self._db = None
        try:
            self._db = sqlite3.connect(self.path, timeout=30, isolation_level=None)
            for p in ("PRAGMA journal_mode=WAL","PRAGMA synchronous=FULL","PRAGMA busy_timeout=30000,","BEGIN IMMEDIATE"): self._db.execute(p.rstrip(","))
            self._db.execute("CREATE TABLE IF NOT EXISTS outbox(event_id TEXT PRIMARY KEY,event_json TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'pending',attempts INTEGER NOT NULL DEFAULT 0,last_error TEXT,created_at TEXT NOT NULL,updated_at TEXT NOT NULL)")
            self._db.execute("CREATE TABLE IF NOT EXISTS outbox_transfers(id INTEGER PRIMARY KEY AUTOINCREMENT,event_id TEXT NOT NULL,status TEXT NOT NULL,error TEXT,attempt INTEGER NOT NULL,timestamp TEXT NOT NULL)")
            self._db.execute("CREATE TRIGGER IF NOT EXISTS outbox_transfers_no_update BEFORE UPDATE ON outbox_transfers BEGIN SELECT RAISE(ABORT,'append-only transfer history'); END")
            self._db.execute("CREATE TRIGGER IF NOT EXISTS outbox_transfers_no_delete BEFORE DELETE ON outbox_transfers BEGIN SELECT RAISE(ABORT,'append-only transfer history'); END")
            self._db.execute("COMMIT")
        except Exception:
            if self._db is not None: self._db.close()
            raise
    def _tx(self):
        c = self._db; c.execute("BEGIN IMMEDIATE"); return c
    def enqueue(self, event):
        validate_event(event); now = _ts(); safe = _redact(event); js = json.dumps(safe, sort_keys=True)
        c = self._tx()
        try:
            row = c.execute("SELECT status,event_json FROM outbox WHERE event_id=?", (event["event_id"],)).fetchone()
            if row:
                c.execute("ROLLBACK")
                if row[1] != js: raise EvidenceSyncError("duplicate event_id with different payload")
                return {"ok": True, "duplicate": True, "event_id": event["event_id"], "status": row[0]}
            c.execute("INSERT INTO outbox(event_id,event_json,status,attempts,last_error,created_at,updated_at) VALUES(?,?,'pending',0,NULL,?,?)", (event["event_id"], js, safe["created_at"], now))
            c.execute("COMMIT")
            return {"ok": True, "duplicate": False, "event_id": event["event_id"], "status": "pending"}
        except Exception:
            try: c.execute("ROLLBACK")
            except sqlite3.Error: pass
            raise
    def pending(self, limit=100):
        return [json.loads(r[0]) for r in self._db.execute("SELECT event_json FROM outbox WHERE status='pending' ORDER BY rowid LIMIT ?", (int(limit),))]
    def _transition(self, event_id, status, error=None):
        c = self._tx()
        try:
            err = None if error is None else _redact(str(error))
            cur = c.execute("UPDATE outbox SET status=?,attempts=attempts+1,last_error=?,updated_at=? WHERE event_id=? AND status='pending'", (status, err, _ts(), event_id))
            if cur.rowcount == 1:
                c.execute("INSERT INTO outbox_transfers(event_id,status,error,attempt,timestamp) SELECT event_id,?,?,attempts,? FROM outbox WHERE event_id=?", (status, err, _ts(), event_id))
            c.execute("COMMIT")
            return {"ok": cur.rowcount == 1, "event_id": event_id, "status": status}
        except Exception:
            try: c.execute("ROLLBACK")
            except sqlite3.Error: pass
            raise
    def mark_sent(self, event_id): return self._transition(event_id, "sent")
    def mark_failed(self, event_id, error): return self._transition(event_id, "failed", error)
    def retry(self, event_id):
        c = self._tx()
        try:
            cur = c.execute("UPDATE outbox SET status='pending',updated_at=? WHERE event_id=? AND status='failed'", (_ts(), event_id))
            c.execute("COMMIT"); return {"ok": cur.rowcount == 1, "event_id": event_id, "status": "pending"}
        except Exception:
            try: c.execute("ROLLBACK")
            except sqlite3.Error: pass
            raise
    def history(self, event_id):
        return [{"status": r[0], "error": r[1], "attempt": r[2], "timestamp": r[3]} for r in self._db.execute("SELECT status,error,attempt,timestamp FROM outbox_transfers WHERE event_id=? ORDER BY id", (event_id,))]
    def status(self, event_id):
        r = self._db.execute("SELECT status,attempts,last_error,updated_at FROM outbox WHERE event_id=?", (event_id,)).fetchone()
        return None if not r else {"event_id": event_id, "status": r[0], "attempts": r[1], "last_error": r[2], "updated_at": r[3]}
    def close(self): self._db.close()
class IngestionService:
    def __init__(self, registry_path, ledger_path):
        self.registry = None; self._db = None
        try:
            self.registry = ResultsRegistry(registry_path); self.ledger_path = str(ledger_path)
            self._db = sqlite3.connect(self.ledger_path, timeout=30, isolation_level=None)
            for p in ("PRAGMA journal_mode=WAL","PRAGMA synchronous=FULL","PRAGMA busy_timeout=30000","BEGIN IMMEDIATE"): self._db.execute(p)
            self._db.execute("CREATE TABLE IF NOT EXISTS sync_ledger(event_id TEXT PRIMARY KEY,project_id TEXT NOT NULL,status TEXT NOT NULL,result_id TEXT,error TEXT,received_at TEXT NOT NULL,updated_at TEXT NOT NULL,payload_hash TEXT)")
            cols = {r[1] for r in self._db.execute("PRAGMA table_info(sync_ledger)")}
            if "payload_hash" not in cols: self._db.execute("ALTER TABLE sync_ledger ADD COLUMN payload_hash TEXT")
            self._db.execute("COMMIT")
        except Exception:
            if self._db is not None: self._db.close()
            if self.registry is not None: self.registry.close()
            raise
    def ingest(self, event):
        validate_event(event); now = _ts()
        ph = hashlib.sha256(json.dumps(_redact(event), sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        row = self._db.execute("SELECT status,result_id,payload_hash FROM sync_ledger WHERE event_id=?", (event["event_id"],)).fetchone()
        if row and row[2] is not None and row[2] != ph: raise EvidenceSyncError("duplicate event_id with different payload")
        if row and row[0] == "received": return {"ok": True, "duplicate": True, "event_id": event["event_id"], "result_id": row[1]}
        c = self._db; c.execute("BEGIN IMMEDIATE")
        try:
            if row is None: c.execute("INSERT INTO sync_ledger(event_id,project_id,status,result_id,error,received_at,updated_at,payload_hash) VALUES(?,?,'pending',NULL,NULL,?,?,?)", (event["event_id"], event["project_id"], now, now, ph))
            else: c.execute("UPDATE sync_ledger SET status='pending',error=NULL,updated_at=?,payload_hash=? WHERE event_id=?", (now, ph, event["event_id"]))
            c.execute("COMMIT")
        except Exception:
            c.execute("ROLLBACK"); raise
        try:
            p = dict(event["payload"]); p.setdefault("project_id", event["project_id"]); p.setdefault("source", event["source"]); p.setdefault("timestamp", event["created_at"])
            rid = "RES-EVT-" + hashlib.sha256(event["event_id"].encode()).hexdigest()[:20]
            existing = self.registry.get(rid)
            if existing: rec = {"result_id": existing["result_id"]}
            else:
                p["result_id"] = rid; p["fingerprint"] = "EVTFP:" + event["event_id"]; p["deduplicate"] = False
                try: rec = self.registry.record(**p)
                except sqlite3.IntegrityError:
                    existing = self.registry.get(rid)
                    if not existing: raise
                    rec = {"result_id": existing["result_id"]}
            c.execute("BEGIN IMMEDIATE")
            try:
                c.execute("UPDATE sync_ledger SET status='received',result_id=?,error=NULL,updated_at=? WHERE event_id=?", (rec["result_id"], _ts(), event["event_id"]))
                c.execute("COMMIT")
            except Exception:
                c.execute("ROLLBACK"); raise
            return {"ok": True, "duplicate": False, "event_id": event["event_id"], "result_id": rec["result_id"]}
        except Exception as e:
            c.execute("BEGIN IMMEDIATE")
            try:
                c.execute("UPDATE sync_ledger SET status='failed',error=?,updated_at=? WHERE event_id=?", (_redact(str(e)), _ts(), event["event_id"]))
                c.execute("COMMIT")
            except Exception:
                c.execute("ROLLBACK")
            raise EvidenceSyncError("ingestion failed: %s" % e) from e
    def status(self, event_id):
        r = self._db.execute("SELECT project_id,status,result_id,error,received_at,updated_at FROM sync_ledger WHERE event_id=?", (event_id,)).fetchone()
        return None if not r else {"event_id": event_id, "project_id": r[0], "status": r[1], "result_id": r[2], "error": r[3], "received_at": r[4], "updated_at": r[5]}
    def drain(self, outbox, limit=100):
        out = []
        for e in outbox.pending(limit):
            try:
                ing = self.ingest(e); outbox.mark_sent(e["event_id"]); out.append({"event_id": e["event_id"], "sent": True, "result": ing})
            except Exception as x:
                outbox.mark_failed(e["event_id"], x); out.append({"event_id": e["event_id"], "sent": False, "error": str(x)})
        return out
    def close(self): self.registry.close(); self._db.close()
