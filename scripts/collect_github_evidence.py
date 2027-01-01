#!/usr/bin/env python3
"""Read-only GitHub Actions evidence collector feeding Hive Mind outbox and ingestion."""
from __future__ import annotations
import argparse, hashlib, json, os, sys, urllib.request
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core.evidence_sync import Outbox, IngestionService, make_event
from core.results_registry import _redact
from core.portfolio_registry import canonical_repository, PortfolioIdentityError
CONCLUSION = {"success":"PASS","failure":"FAIL","cancelled":"CANCELLED","skipped":"SKIPPED",
              "timed_out":"ERROR","action_required":"BLOCKED","neutral":"SKIPPED","stale":"INCONCLUSIVE"}
def _project_id(repo):
    try: return canonical_repository(repo)
    except PortfolioIdentityError: return repo.split("/")[-1].lower()
def fetch(url, token=None):
    req = urllib.request.Request(url, headers={"Accept":"application/vnd.github+json","User-Agent":"hive-mind-collector"})
    if token: req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=30) as r: return json.load(r)
def run_event(repo, run):
    status = run.get("status"); conclusion = run.get("conclusion"); rid = run.get("id")
    ts = run.get("updated_at") or run.get("created_at")
    outcome = "PENDING" if status != "completed" else CONCLUSION.get(conclusion, "ERROR")
    payload = dict(repository=repo, outcome=outcome, expected="GitHub Actions workflow qualification",
        actual="status=%s conclusion=%s" % (status, conclusion),
        environment={"provider":"github_actions","event":run.get("event"),"branch":run.get("head_branch")},
        evidence={"workflow_id":rid,"workflow_name":run.get("name"),"run_attempt":run.get("run_attempt"),
                  "html_url":run.get("html_url"),"created_at":run.get("created_at"),"updated_at":run.get("updated_at")},
        verification="remotely_verified", commit_sha=run.get("head_sha"), branch=run.get("head_branch"),
        workflow_id=str(rid), component_id="github_actions", timestamp=ts)
    attempt = run.get("run_attempt", 1)
    observation = "%s-%s-%s-%s" % (attempt, status, conclusion or "none", ts or "unknown")
    payload["experiment_id"] = "workflow:%s:%s:attempt:%s" % (repo, rid, attempt)
    return make_event(event_id="gha-obs-%s-%s-%s" % (repo.replace("/","_"), rid, observation),
        project_id=_project_id(repo), source="github_actions_api", payload=payload, created_at=ts)
def error_event(repo, exc, now=None):
    ts = now or datetime.now(timezone.utc).isoformat(timespec="microseconds")
    safe = _redact(str(exc))
    payload = dict(repository=repo, outcome="ERROR", expected="GitHub Actions evidence collection",
        actual="collection failed: %s" % safe, environment={"provider":"github_actions"},
        evidence={"error_type":type(exc).__name__}, verification="reported", component_id="github_actions")
    digest = hashlib.sha256(("%s|%s|%s|%s" % (repo, type(exc).__name__, safe, ts)).encode()).hexdigest()[:20]
    return make_event(event_id="gha-collect-error-%s-%s" % (repo.replace("/","_"), digest),
                      project_id=_project_id(repo), source="github_actions_api", payload=payload, created_at=ts)
def collect(repos, registry, ledger, outbox_path, max_runs=2, token=None, fetcher=None):
    fetcher = fetcher or fetch
    if isinstance(max_runs, bool) or not isinstance(max_runs, int) or max_runs < 1 or max_runs > 100:
        raise ValueError("max_runs must be integer between 1 and 100")
    out = None; ing = None; created = []; errors = []
    try:
        out = Outbox(outbox_path)
        ing = IngestionService(registry, ledger)
        for repo in repos:
            try:
                data = fetcher("https://api.github.com/repos/%s/actions/runs?per_page=%d" % (repo, max_runs), token)
                for run in data.get("workflow_runs", [])[:max_runs]:
                    ev = run_event(repo, run)
                    out.enqueue(ev)
                    drained = ing.drain(out, limit=1000)
                    created.extend(drained)
            except Exception as exc:
                errors.append({"repository": repo, "error": "%s: %s" % (type(exc).__name__, _redact(str(exc)))})
                try:
                    out.enqueue(error_event(repo, exc))
                    created.extend(ing.drain(out, limit=1000))
                except Exception as persist_exc:
                    errors.append({"repository": repo, "persistence_error": _redact(str(persist_exc))})
        drained = ing.drain(out, limit=1000)
        created.extend(drained)
        return {"schema":"hive.github-collector/v1","repos":list(repos),"ingested":created,"errors":errors}
    finally:
        try:
            if ing is not None: ing.close()
        finally:
            if out is not None: out.close()
def main(argv=None):
    p = argparse.ArgumentParser(); p.add_argument("--repos", nargs="+", required=True)
    p.add_argument("--max-runs", type=int, default=2)
    p.add_argument("--registry", default=str(ROOT/"data"/"engineering_memory.sqlite3"))
    p.add_argument("--ledger", default=str(ROOT/"data"/"sync_ledger.sqlite3"))
    p.add_argument("--outbox", default=str(ROOT/"data"/"evidence_outbox.sqlite3"))
    a = p.parse_args(argv)
    result = collect(a.repos, a.registry, a.ledger, a.outbox, a.max_runs, os.environ.get("GITHUB_TOKEN"))
    print(json.dumps(result, indent=2, sort_keys=True)); return 1 if result["errors"] or any(not x.get("sent") for x in result["ingested"]) else 0
if __name__ == "__main__": raise SystemExit(main())
