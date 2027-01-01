"""Append-only engineering results, evidence and learning registry (Hive Mind)."""
from __future__ import annotations
import hashlib, json, os, re, secrets, sqlite3, time

OUTCOMES = {"PASS", "FAIL", "PARTIAL", "BLOCKED", "SKIPPED", "ERROR", "REGRESSION",
            "INCONCLUSIVE", "CANCELLED", "PENDING", "FLAKY", "NOT_TESTED"}
VERIFICATION = {"reported", "locally_verified", "remotely_verified", "independently_accepted", "unknown"}
SCHEMA_VERSION = 1
_SECRET_KEY = re.compile(r"(token|secret|password|passwd|authorization|api[_-]?key|credential|cookie)", re.I)
_SECRET_VALUE = re.compile(r"(Bearer\s+[A-Za-z0-9._~+/=-]+|gh[pousr]_[A-Za-z0-9]+|sk-[A-Za-z0-9]{12,})")

class ResultsRegistryError(ValueError):
    pass

def _redact(value):
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            if _SECRET_KEY.search(str(k)):
                out[k] = "[REDACTED]"
            else:
                out[k] = _redact(v)
        return out
    if isinstance(value, list):
        return [_redact(v) for v in value]
    if isinstance(value, str):
        return _SECRET_VALUE.sub("[REDACTED]", value)
    return value

class ResultsRegistry:
    def __init__(self, path):
        self.path = str(path)
        self._db = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        try:
            self._db.execute("PRAGMA journal_mode=WAL")
            self._db.execute("PRAGMA synchronous=FULL")
            self._db.execute("PRAGMA foreign_keys=ON")
            self._db.execute("PRAGMA busy_timeout=30000")
            self._db.execute("BEGIN IMMEDIATE")
            self._db.execute("CREATE TABLE IF NOT EXISTS schema_meta(key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            row = self._db.execute("SELECT value FROM schema_meta WHERE key='schema_version'").fetchone()
            if row is None:
                self._db.execute("INSERT INTO schema_meta(key,value) VALUES('schema_version',?)", (str(SCHEMA_VERSION),))
            elif int(row[0]) != SCHEMA_VERSION:
                raise ResultsRegistryError("unsupported results registry schema version")
            self._db.execute("""CREATE TABLE IF NOT EXISTS results(
                result_id TEXT PRIMARY KEY, project_id TEXT NOT NULL, repository TEXT NOT NULL,
                requirement_id TEXT, component_id TEXT, experiment_id TEXT, test_id TEXT,
                commit_sha TEXT, branch TEXT, workflow_id TEXT, environment_json TEXT NOT NULL,
                expected TEXT, actual TEXT, outcome TEXT NOT NULL, evidence_json TEXT NOT NULL,
                root_cause TEXT, remediation_id TEXT, previous_result_id TEXT, lesson_id TEXT,
                verification TEXT NOT NULL, source TEXT, timestamp TEXT NOT NULL,
                fingerprint TEXT UNIQUE, payload_json TEXT NOT NULL)""")
            self._db.execute("""CREATE TABLE IF NOT EXISTS lessons(
                lesson_id TEXT PRIMARY KEY, project_id TEXT, title TEXT NOT NULL, context TEXT,
                attempted TEXT, outcome TEXT, cause TEXT, correction TEXT, retest TEXT,
                applicability TEXT, confidence TEXT NOT NULL, verification TEXT NOT NULL,
                evidence_json TEXT NOT NULL, timestamp TEXT NOT NULL)""")
            self._db.execute("""CREATE TRIGGER IF NOT EXISTS results_no_update BEFORE UPDATE ON results
                BEGIN SELECT RAISE(ABORT,'append-only results registry'); END""")
            self._db.execute("""CREATE TRIGGER IF NOT EXISTS results_no_delete BEFORE DELETE ON results
                BEGIN SELECT RAISE(ABORT,'append-only results registry'); END""")
            self._db.execute("""CREATE TRIGGER IF NOT EXISTS,lessons_no_update BEFORE UPDATE ON lessons
                BEGIN SELECT RAISE(ABORT,'append-only lessons registry'); END""")
            self._db.execute("""CREATE TRIGGER IF NOT EXISTS lessons_no_delete BEFORE DELETE ON lessons
                BEGIN SELECT RAISE(ABORT,'append-only lessons registry'); END""")
            self._db.execute("COMMIT")
        except Exception:
            self._db.close(); raise

    def _tx(self):
        con = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        con.execute("PRAGMA journal_mode=WAL"); con.execute("PRAGMA busy_timeout=30000")
        con.execute("BEGIN IMMEDIATE"); return con

    @staticmethod
    def _timestamp(value):
        if value is None: return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        if not isinstance(value, str) or not value: raise ResultsRegistryError("timestamp must be string")
        return value

    def record(self, *, project_id, repository, outcome, expected, actual, environment,
               evidence, verification="reported", source="", timestamp=None, result_id=None,
               requirement_id=None, component_id=None, experiment_id=None, test_id=None,
               commit_sha=None, branch=None, workflow_id=None, root_cause=None,
               remediation_id=None, previous_result_id=None, lesson_id=None, fingerprint=None):
        if outcome not in OUTCOMES: raise ResultsRegistryError("invalid outcome")
        if verification not in VERIFICATION: raise ResultsRegistryError("invalid verification level")
        if not project_id or not repository: raise ResultsRegistryError("project_id and repository required")
        env = _redact(environment if environment is not None else {})
        ev = _redact(evidence if evidence is not None else {})
        payload = _redact({"expected": expected, "actual": actual, "environment": env,
                           "evidence": ev, "source": source})
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        fp = fingerprint or hashlib.sha256("|".join([str(project_id), str(repository), str(outcome),
             str(commit_sha or ""), str(test_id or ""), str(workflow_id or ""), canonical]).encode()).hexdigest()
        rid = result_id or "RES-" + secrets.token_hex(12)
        ts = self._timestamp(timestamp)
        con = self._tx()
        try:
            exists = con.execute("SELECT result_id FROM results WHERE fingerprint=?", (fp,)).fetchone()
            if exists:
                con.execute("ROLLBACK")
                return {"ok": True, "deduplicated": True, "result_id": exists[0], "fingerprint": fp}
            con.execute("""INSERT INTO results(result_id,project_id,repository,requirement_id,component_id,
                experiment_id,test_id,commit_sha,branch,workflow_id,environment_json,expected,actual,outcome,
                evidence_json,root_cause,remediation_id,previous_result_id,lesson_id,verification,source,
                timestamp,fingerprint,payload_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (rid, project_id, repository, requirement_id, component_id, experiment_id, test_id,
                 commit_sha, branch, workflow_id, json.dumps(env, sort_keys=True), str(expected),
                 str(actual), outcome, json.dumps(ev, sort_keys=True), root_cause, remediation_id,
                 previous_result_id, lesson_id, verification, source, ts, fp, canonical))
            con.execute("COMMIT")
            return {"ok": True, "deduplicated": False, "result_id": rid, "fingerprint": fp, "timestamp": ts}
        except Exception:
            con.execute("ROLLBACK"); raise
        finally:
            con.close()

    def get(self, result_id):
        cur = self._db.execute("SELECT * FROM results WHERE result_id=?", (result_id,))
        row = cur.fetchone()
        if not row: return None
        cols = [d[0] for d in cur.description]
        return dict(zip(cols, row))

    def query(self, *, project_id=None, repository=None, outcome=None, requirement_id=None,
              verification=None, since=None, limit=100):
        sql = "SELECT * FROM results WHERE 1=1"; args = []
        for col, val in [("project_id", project_id), ("repository", repository), ("outcome", outcome),
                         ("requirement_id", requirement_id), ("verification", verification)]:
            if val is not None: sql += " AND %s=?" % col; args.append(val)
        if since: sql += " AND timestamp>=?"; args.append(since)
        sql += " ORDER BY timestamp ASC, result_id ASC LIMIT ?"; args.append(int(limit))
        cur = self._db.execute(sql, args); cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]

    def search(self, text, *, limit=100):
        like = "%" + str(text) + "%"
        cur = self._db.execute("SELECT * FROM results WHERE payload_json LIKE ? OR root_cause LIKE ? OR evidence_json LIKE ? ORDER BY timestamp ASC LIMIT ?", (like, like, like, int(limit)))
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]

    def record_lesson(self, *, title, confidence, verification, project_id=None, context="",
                      attempted="", outcome="", cause="", correction="", retest="", applicability="",
                      evidence=None, timestamp=None, lesson_id=None):
        if not title: raise ResultsRegistryError("title required")
        if confidence not in {"unverified", "low", "medium", "high", "confirmed"}:
            raise ResultsRegistryError("invalid confidence")
        if verification not in VERIFICATION: raise ResultsRegistryError("invalid verification level")
        lid = lesson_id or "LES-" + secrets.token_hex(12)
        ev = json.dumps(_redact(evidence or {}), sort_keys=True)
        ts = self._timestamp(timestamp)
        con = self._tx()
        try:
            con.execute("INSERT INTO lessons(lesson_id,project_id,title,context,attempted,outcome,cause,correction,retest,applicability,confidence,verification,evidence_json,timestamp) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (lid, project_id, title, context, attempted, outcome, cause, correction, retest,
                         applicability, confidence, verification, ev, ts))
            con.execute("COMMIT")
            return {"ok": True, "lesson_id": lid, "timestamp": ts}
        except Exception:
            con.execute("ROLLBACK"); raise
        finally:
            con.close()

    def lessons(self, *, project_id=None, verification=None, limit=100):
        sql = "SELECT * FROM lessons WHERE 1=1"; args = []
        if project_id: sql += " AND project_id=?"; args.append(project_id)
        if verification: sql += " AND verification=?"; args.append(verification)
        sql += " ORDER BY timestamp ASC LIMIT ?"; args.append(int(limit))
        cur = self._db.execute(sql, args); cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]

    def timeline(self, *, project_id=None, repository=None):
        rows = self.query(project_id=project_id, repository=repository, limit=100000)
        return sorted(rows, key=lambda r: (r["timestamp"], r["result_id"]))

    def export(self):
        return {"schema_version": SCHEMA_VERSION, "results": self.timeline(), "lessons": self.lessons(limit=100000)}

    def close(self):
        self._db.close()
