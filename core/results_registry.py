"""Append-only engineering results, evidence and learning registry (Hive Mind)."""
from __future__ import annotations
import hashlib, json, re, secrets, sqlite3, time
from datetime import datetime, timezone

OUTCOMES = {"PASS", "FAIL", "PARTIAL", "BLOCKED", "SKIPPED", "ERROR", "REGRESSION",
            "INCONCLUSIVE", "CANCELLED", "PENDING", "FLAKY", "NOT_TESTED"}
VERIFICATION = ("unknown", "reported", "locally_verified", "remotely_verified", "independently_accepted")
_VRANK = {v: i for i, v in enumerate(VERIFICATION)}
SCHEMA_VERSION = 3
_SECRET_KEY = re.compile(r"(token|secret|password|passwd|authorization|api[_-]?key|credential|cookie)", re.I)
_SECRET_VALUE = re.compile(r"(Bearer\s+[A-Za-z0-9._~+/=-]+|gh[pousr]_[A-Za-z0-9]+|sk-[A-Za-z0-9]{12,}|(?:api[_-]?key|token|secret|password|passwd)\s*[:=]\s*\S+)", re.I)

class ResultsRegistryError(ValueError):
    pass

def _redact(value):
    if isinstance(value, dict):
        return {k: ("[REDACTED]" if _SECRET_KEY.search(str(k)) else _redact(v)) for k, v in value.items()}
    if isinstance(value, list):
        return [_redact(v) for v in value]
    if isinstance(value, str):
        return _SECRET_VALUE.sub("[REDACTED]", value)
    return value

def _text(value):
    return None if value is None else _redact(str(value))

def _ts(value):
    if value is None:
        value = datetime.now(timezone.utc).isoformat()
    if not isinstance(value, str) or not value:
        raise ResultsRegistryError("timestamp must be ISO-8601 string")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:  # legacy records used naive UTC
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")
    except (ValueError, OverflowError) as exc:
        raise ResultsRegistryError("invalid timestamp") from exc

class ResultsRegistry:
    def __init__(self, path):
        self.path = str(path)
        self._db = None
        try:
            self._db = sqlite3.connect(self.path, timeout=30, isolation_level=None)
            self._db.create_function("utc_stamp", 1, _ts, deterministic=True)
            self._db.execute("PRAGMA journal_mode=WAL")
            self._db.execute("PRAGMA synchronous=FULL")
            self._db.execute("PRAGMA foreign_keys=ON")
            self._db.execute("PRAGMA busy_timeout=30000")
            self._db.execute("BEGIN IMMEDIATE")
            self._db.execute("CREATE TABLE IF NOT EXISTS schema_meta(key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            row = self._db.execute("SELECT value FROM schema_meta WHERE key='schema_version'").fetchone()
            version = 1 if row is None else int(row[0])
            if version > SCHEMA_VERSION:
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
            self._db.execute("""CREATE TRIGGER IF NOT EXISTS lessons_no_update BEFORE UPDATE ON lessons
                BEGIN SELECT RAISE(ABORT,'append-only lessons registry'); END""")
            self._db.execute("""CREATE TRIGGER IF NOT EXISTS lessons_no_delete BEFORE DELETE ON lessons
                BEGIN SELECT RAISE(ABORT,'append-only lessons registry'); END""")
            # Explicit, reviewed pairs only. Never infer equivalence from matching content.
            self._db.execute("""CREATE TABLE IF NOT EXISTS result_aliases(
                alias_id TEXT PRIMARY KEY NOT NULL REFERENCES results(result_id),
                canonical_id TEXT NOT NULL REFERENCES results(result_id),
                reason TEXT NOT NULL CHECK(length(trim(reason)) > 0),
                CHECK(alias_id <> canonical_id))""")
            self._db.execute("""CREATE TRIGGER IF NOT EXISTS aliases_validate BEFORE INSERT ON result_aliases
                WHEN NOT EXISTS (SELECT 1 FROM results a JOIN results b
                    ON a.project_id=b.project_id AND a.repository=b.repository
                    WHERE a.result_id=NEW.alias_id AND b.result_id=NEW.canonical_id)
                OR EXISTS (SELECT 1 FROM result_aliases WHERE alias_id IN (NEW.alias_id,NEW.canonical_id)
                    OR canonical_id=NEW.alias_id)
                BEGIN SELECT RAISE(ABORT,'invalid result alias'); END""")
            self._db.execute("""CREATE TRIGGER IF NOT EXISTS aliases_no_update BEFORE UPDATE ON result_aliases
                BEGIN SELECT RAISE(ABORT,'append-only result aliases'); END""")
            self._db.execute("""CREATE TRIGGER IF NOT EXISTS aliases_no_delete BEFORE DELETE ON result_aliases
                BEGIN SELECT RAISE(ABORT,'append-only result aliases'); END""")
            self._db.execute("INSERT OR REPLACE INTO schema_meta(key,value) VALUES('schema_version',?)", (str(SCHEMA_VERSION),))
            self._db.execute("COMMIT")
        except Exception:
            if self._db is not None: self._db.close()
            raise

    def _tx(self):
        con = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        try:
            con.execute("PRAGMA journal_mode=WAL"); con.execute("PRAGMA busy_timeout=30000")
            con.execute("PRAGMA foreign_keys=ON"); con.execute("BEGIN IMMEDIATE"); return con
        except Exception:
            con.close(); raise

    def record(self, *, project_id, repository, outcome, expected, actual, environment,
               evidence, verification="reported", source="", timestamp=None, result_id=None,
               requirement_id=None, component_id=None, experiment_id=None, test_id=None,
               commit_sha=None, branch=None, workflow_id=None, root_cause=None,
               remediation_id=None, previous_result_id=None, lesson_id=None, fingerprint=None,
               deduplicate=False):
        if outcome not in OUTCOMES: raise ResultsRegistryError("invalid outcome")
        if verification not in VERIFICATION: raise ResultsRegistryError("invalid verification level")
        if not project_id or not repository: raise ResultsRegistryError("project_id and repository required")
        expected_t, actual_t, root_t, source_t = _text(expected), _text(actual), _text(root_cause), _text(source)
        env = _redact(environment if environment is not None else {})
        ev = _redact(evidence if evidence is not None else {})
        payload = _redact({"expected": expected_t, "actual": actual_t, "environment": env,
                           "evidence": ev, "source": source_t, "root_cause": root_t})
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        base = "|".join([str(project_id), str(repository), str(outcome), str(commit_sha or ""),
                         str(test_id or ""), str(workflow_id or ""), canonical])
        if deduplicate or fingerprint:
            fp = fingerprint or hashlib.sha256(base.encode()).hexdigest()
        else:
            # Distinct attempts remain distinct unless caller explicitly asks for content deduplication.
            fp = hashlib.sha256((base + "|" + secrets.token_hex(16)).encode()).hexdigest()
        rid = result_id or "RES-" + secrets.token_hex(12)
        ts = _ts(timestamp)
        con = self._tx()
        upgraded = False
        try:
            if previous_result_id and not con.execute("SELECT 1 FROM results WHERE result_id=?", (previous_result_id,)).fetchone():
                raise ResultsRegistryError("previous_result_id does not exist")
            if lesson_id and not con.execute("SELECT 1 FROM lessons WHERE lesson_id=?", (lesson_id,)).fetchone():
                raise ResultsRegistryError("lesson_id does not exist")
            if deduplicate or fingerprint:
                old = con.execute("SELECT result_id,verification FROM results WHERE fingerprint=?", (fp,)).fetchone()
                if old:
                    # Include upgrades written by earlier versions without rewriting history.
                    best_id, best_level = old
                    best_fp = fp
                    for level in reversed(VERIFICATION):
                        if _VRANK[level] <= _VRANK[best_level]:
                            break
                        candidate = hashlib.sha256((fp + "|verification|" + level).encode()).hexdigest()
                        match = con.execute("SELECT result_id FROM results WHERE fingerprint=? AND verification=?",
                                            (candidate, level)).fetchone()
                        if match:
                            best_id, best_level, best_fp = match[0], level, candidate
                            break
                    if _VRANK[verification] <= _VRANK[best_level]:
                        con.execute("ROLLBACK")
                        return {"ok": True, "deduplicated": True, "result_id": best_id,
                                "fingerprint": best_fp, "verification_upgraded": False}
                    previous_result_id = best_id
                    upgraded = True
                    fp = hashlib.sha256((fp + "|verification|" + verification).encode()).hexdigest()
            con.execute("""INSERT INTO results(result_id,project_id,repository,requirement_id,component_id,
                experiment_id,test_id,commit_sha,branch,workflow_id,environment_json,expected,actual,outcome,
                evidence_json,root_cause,remediation_id,previous_result_id,lesson_id,verification,source,
                timestamp,fingerprint,payload_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (rid, project_id, repository, requirement_id, component_id, experiment_id, test_id,
                 commit_sha, branch, workflow_id, json.dumps(env, sort_keys=True), expected_t,
                 actual_t, outcome, json.dumps(ev, sort_keys=True), root_t, remediation_id,
                 previous_result_id, lesson_id, verification, source_t, ts, fp, canonical))
            con.execute("COMMIT")
            return {"ok": True, "deduplicated": False, "result_id": rid, "fingerprint": fp, "timestamp": ts,
                    "verification_upgraded": upgraded}
        except Exception:
            con.execute("ROLLBACK"); raise
        finally:
            con.close()

    def get(self, result_id):
        cur = self._db.execute("SELECT * FROM results WHERE result_id=?", (result_id,))
        row = cur.fetchone()
        if not row: return None
        return dict(zip([d[0] for d in cur.description], row))

    def query(self, *, project_id=None, repository=None, outcome=None, requirement_id=None,
              verification=None, since=None, limit=100, reconciled=False):
        """Read original rows by default. Reconciled queries omit explicit aliases before filtering."""
        sql = "SELECT * FROM results WHERE 1=1"; args = []
        if reconciled:
            sql += " AND result_id NOT IN (SELECT alias_id FROM result_aliases)"
        for col, val in [("project_id", project_id), ("repository", repository), ("outcome", outcome),
                         ("requirement_id", requirement_id), ("verification", verification)]:
            if val is not None: sql += " AND %s=?" % col; args.append(val)
        if since is not None: sql += " AND utc_stamp(timestamp)>=?"; args.append(_ts(since))
        sql += " ORDER BY utc_stamp(timestamp) ASC, result_id ASC"
        if limit is not None: sql += " LIMIT ?"; args.append(int(limit))
        cur = self._db.execute(sql, args)
        return [dict(zip([d[0] for d in cur.description], r)) for r in cur.fetchall()]

    def search(self, text, *, limit=100):
        like = "%" + str(_redact(str(text))) + "%"
        cur = self._db.execute("SELECT * FROM results WHERE payload_json LIKE ? OR root_cause LIKE ? OR evidence_json LIKE ? ORDER BY utc_stamp(timestamp) ASC LIMIT ?", (like, like, like, int(limit)))
        return [dict(zip([d[0] for d in cur.description], r)) for r in cur.fetchall()]

    def record_lesson(self, *, title, confidence, verification, project_id=None, context="",
                      attempted="", outcome="", cause="", correction="", retest="", applicability="",
                      evidence=None, timestamp=None, lesson_id=None):
        if not title: raise ResultsRegistryError("title required")
        if confidence not in {"unverified", "low", "medium", "high", "confirmed"}:
            raise ResultsRegistryError("invalid confidence")
        if verification not in VERIFICATION: raise ResultsRegistryError("invalid verification level")
        lid = lesson_id or "LES-" + secrets.token_hex(12)
        ev = json.dumps(_redact(evidence or {}), sort_keys=True)
        ts = _ts(timestamp)
        con = self._tx()
        try:
            con.execute("INSERT INTO lessons(lesson_id,project_id,title,context,attempted,outcome,cause,correction,retest,applicability,confidence,verification,evidence_json,timestamp) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (lid, project_id, _text(title), _text(context), _text(attempted), _text(outcome),
                         _text(cause), _text(correction), _text(retest), _text(applicability),
                         confidence, verification, ev, ts))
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
        sql += " ORDER BY utc_stamp(timestamp) ASC"
        if limit is not None: sql += " LIMIT ?"; args.append(int(limit))
        cur = self._db.execute(sql, args)
        return [dict(zip([d[0] for d in cur.description], r)) for r in cur.fetchall()]

    def timeline(self, *, project_id=None, repository=None):
        rows = self.query(project_id=project_id, repository=repository, limit=None)
        return rows

    def export(self):
        aliases = self._db.execute("SELECT alias_id, canonical_id, reason FROM result_aliases ORDER BY alias_id")
        return {"schema_version": SCHEMA_VERSION, "results": self.timeline(), "lessons": self.lessons(limit=None),
                "result_aliases": [dict(zip(("alias_id", "canonical_id", "reason"), row)) for row in aliases]}

    def close(self):
        if self._db is not None:
            self._db.close(); self._db = None
