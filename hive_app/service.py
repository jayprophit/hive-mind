"""Pure service layer for the Hive Mind full-stack app (stdlib only).

Read-only API over the repository's portable stack definition, SQLite knowledge
base, federation metadata and benchmark report. No third-party packages, no
outbound network and no writes to the knowledge base.
"""
from __future__ import annotations

import json
import os
import platform
import re
import sqlite3
import sys
import time
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "knowledge.db"
STACK_PATH = ROOT / "core" / "stack.yaml"
REPORT_PATH = ROOT / "docs" / "BENCHMARK-REPORT.md"
STATIC_DIR = Path(__file__).resolve().parent / "static"

STATIC_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
}

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Cache-Control": "no-store",
    "Content-Security-Policy": "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:",
}


# ---------------------------------------------------------------------------
# Repository readers
# ---------------------------------------------------------------------------
def read_stack(path: Path | None = None) -> dict:
    """Parse the small, stable subset of core/stack.yaml without PyYAML."""
    text = Path(path or STACK_PATH).read_text(encoding="utf-8")
    out: dict = {"name": "", "version": "", "schema": "", "ports": {}, "components": []}
    section = ""
    current = None
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line.startswith(" "):
            key, _, value = line.partition(":")
            section = key.strip()
            if section in ("name", "version", "schema"):
                out[section] = value.strip()
            continue
        stripped = line.strip()
        if section == "ports" and ":" in stripped:
            k, _, v = stripped.partition(":")
            try:
                out["ports"][k.strip()] = int(v.strip())
            except ValueError:
                pass
        elif section == "components":
            if line.startswith("  - "):
                current = {}
                out["components"].append(current)
                if stripped[2:].startswith("id:"):
                    current["id"] = stripped[2:].partition(":")[2].strip()
                continue
            if current is not None and ":" in stripped:
                k, _, v = stripped.partition(":")
                k = k.strip()
                if k in ("label", "role", "required", "id"):
                    current[k] = v.strip()
    return out


def _connect_ro(db_path: Path | None = None) -> sqlite3.Connection:
    target = Path(db_path or DB_PATH).resolve()
    con = sqlite3.connect("file:%s?mode=ro" % target.as_posix(), uri=True)
    con.row_factory = sqlite3.Row
    return con


def knowledge_stats(db_path: Path | None = None) -> dict:
    con = _connect_ro(db_path)
    try:
        counts = {}
        for table in ("documents", "headings", "chunks", "links", "facts"):
            counts[table] = con.execute("SELECT count(*) FROM %s" % table).fetchone()[0]
        integrity = con.execute("PRAGMA quick_check").fetchone()[0]
        return {"integrity": integrity, "counts": counts, "db": "data/knowledge.db"}
    finally:
        con.close()


def _fts_query(text: str) -> str:
    tokens = [t for t in re.split(r"[^0-9A-Za-z_]+", text) if len(t) >= 2]
    return " AND ".join('"%s"*' % t.replace('"', "") for t in tokens)


def knowledge_search(query: str, limit: int = 5, db_path: Path | None = None) -> dict:
    q = (query or "").strip()[:120]
    try:
        limit = max(1, min(int(limit), 20))
    except (TypeError, ValueError):
        limit = 5
    if not q:
        return {"query": q, "limit": limit, "count": 0, "results": []}
    match = _fts_query(q)
    if not match:
        return {"query": q, "limit": limit, "count": 0, "results": []}
    con = _connect_ro(db_path)
    try:
        rows = con.execute(
            "SELECT path, heading, snippet(chunks_fts, 0, '[', ']', '...', 12) AS snippet,"
            " bm25(chunks_fts) AS rank FROM chunks_fts WHERE chunks_fts MATCH ? "
            "ORDER BY rank LIMIT ?",
            (match, limit),
        ).fetchall()
        results = [{"path": r["path"], "heading": r["heading"], "snippet": r["snippet"],
                    "rank": round(float(r["rank"]), 4)} for r in rows]
        return {"query": q, "limit": limit, "count": len(results), "results": results}
    finally:
        con.close()


def federation_info() -> dict:
    version = "unknown"
    try:
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from federation import node as fednode
        version = getattr(fednode, "PROTOCOL_VERSION", version)
    except Exception:
        pass
    return {
        "protocol_version": version,
        "capabilities": ["echo.upper", "math.add"],
        "mode": "standalone-or-federated",
        "local_first": True,
    }


def benchmark_summary(report_path: Path | None = None) -> dict:
    path = Path(report_path or REPORT_PATH)
    if not path.is_file():
        return {"available": False}
    text = path.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r"Criteria passed:\s*\*\*(\d+)/(\d+)\*\*", text)
    passed, total = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
    t = re.search(r"Total measured time:\s*\*\*([0-9.]+)\s*ms\*\*", text)
    areas = []
    for line in text.splitlines():
        if line.startswith("| ") and "⭐" in line:
            parts = [p.strip() for p in line.strip("|").split("|")]
            if len(parts) >= 2:
                areas.append({"area": parts[0], "stars": parts[1].count("⭐"),
                              "max": 5, "criteria": parts[2] if len(parts) > 2 else ""})
    return {
        "available": True,
        "criteria_passed": passed,
        "criteria_total": total,
        "total_ms": float(t.group(1)) if t else None,
        "areas": areas,
    }


def health() -> dict:
    return {
        "status": "ok",
        "service": "hive-mind",
        "version": "4.0.0",
        "python": platform.python_version(),
        "platform": platform.platform(),
        "db_present": DB_PATH.is_file(),
        "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


# ---------------------------------------------------------------------------
# Testable dispatch (no sockets required)
# ---------------------------------------------------------------------------
def dispatch(method: str, target: str, db_path: Path | None = None,
             report_path: Path | None = None, static_dir: Path | None = None) -> tuple[int, str, bytes, dict]:
    """Route a request; returns (status, content_type, body_bytes, headers)."""
    method = method.upper()
    if method not in ("GET", "HEAD"):
        body = json.dumps({"error": "method_not_allowed"}).encode()
        return 405, "application/json; charset=utf-8", body, {"Allow": "GET, HEAD"}
    parts = urlsplit(target)
    path = parts.path
    qs = parse_qs(parts.query)
    headers = dict(SECURITY_HEADERS)

    def json_response(status: int, payload: dict):
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        return status, "application/json; charset=utf-8", body, headers

    if path == "/api/health":
        return json_response(200, health())
    if path == "/api/stack":
        stack = read_stack()
        return json_response(200, {"stack": stack, "component_count": len(stack["components"])})
    if path == "/api/knowledge/stats":
        return json_response(200, knowledge_stats(db_path))
    if path == "/api/knowledge/search":
        q = qs.get("q", [""])[0]
        limit = qs.get("limit", ["5"])[0]
        return json_response(200, knowledge_search(q, limit, db_path))
    if path == "/api/federation":
        return json_response(200, federation_info())
    if path == "/api/benchmark":
        return json_response(200, benchmark_summary(report_path))

    if path == "/" or path == "/index.html":
        return _static("index.html", static_dir)
    if path.startswith("/static/"):
        rel = path[len("/static/"):]
        if "/" in rel or "\\" in rel or ".." in rel:
            return json_response(404, {"error": "not_found"})
        return _static(rel, static_dir)
    return json_response(404, {"error": "not_found", "path": path})


def _static(rel: str, static_dir: Path | None = None):
    base = Path(static_dir or STATIC_DIR).resolve()
    target = (base / rel).resolve()
    headers = dict(SECURITY_HEADERS)
    if base not in target.parents or not target.is_file():
        body = json.dumps({"error": "not_found"}).encode()
        return 404, "application/json; charset=utf-8", body, headers
    ctype = STATIC_TYPES.get(target.suffix.lower(), "application/octet-stream")
    return 200, ctype, target.read_bytes(), headers
