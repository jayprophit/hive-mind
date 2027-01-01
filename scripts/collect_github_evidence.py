#!/usr/bin/env python3
"""Read-only GitHub Actions evidence collector feeding Hive Mind outbox and ingestion."""
from __future__ import annotations
import argparse, json, os, sys, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core.evidence_sync import Outbox, IngestionService, make_event

CONCLUSION = {"success":"PASS","failure":"FAIL","cancelled":"CANCELLED","skipped":"SKIPPED",
              "timed_out":"ERROR","action_required":"BLOCKED","neutral":"SKIPPED","stale":"INCONCLUSIVE"}

def fetch(url, token=None):
    req = urllib.request.Request(url, headers={"Accept":"application/vnd.github+json","User-Agent":"hive-mind-collector"})
    if token: req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def run_event(repo, run):
    status = run.get("status"); conclusion = run.get("conclusion")
    outcome = "PENDING" if run.get("status") != "completed" else CONCLUSION.get(conclusion, "ERROR")
    rid = run.get("id"); ts = run.get("updated_at") or run.get("created_at")
    payload = dict(repository=repo, outcome=outcome,
        expected="GitHub Actions workflow qualification", actual="status=%s conclusion=%s" % (run.get("status"), conclusion),
        environment={"provider":"github_actions","event":run.get("event"),"branch":run.get("head_branch")},
        evidence={"workflow_id":rid,"workflow_name":run.get("name"),"run_attempt":run.get("run_attempt"),"html_url":run.get("html_url"),"created_at":run.get("created_at"),"updated_at":run.get("updated_at")},
        verification="remotely_verified", commit_sha=run.get("head_sha"), branch=run.get("head_branch"),
        workflow_id=str(rid), component_id="github_actions", timestamp=ts)
    observation = "%s-%s-%s" % (run.get("run_attempt", 1), run.get("status"), conclusion or "none")
    event_id = "gha-obs-%s-%s-%s" % (repo.replace("/","_"), rid, observation)
    payload["experiment_id"] = "workflow:%s:%s:attempt:%s" % (repo, rid, run.get("run_attempt", 1))
    return make_event(event_id=event_id,
                      project_id=repo.split("/")[-1].lower(), source="github_actions_api",
                      payload=payload, created_at=ts)

def main(argv=None):
    p = argparse.ArgumentParser(); p.add_argument("--repos", nargs="+", required=True)
    p.add_argument("--max-runs", type=int, default=2); p.add_argument("--registry", default=str(ROOT/"data"/"engineering_memory.sqlite3"))
    p.add_argument("--ledger", default=str(ROOT/"data"/"sync_ledger.sqlite3")); p.add_argument("--outbox", default=str(ROOT/"data"/"evidence_outbox.sqlite3"))
    a = p.parse_args(argv); token = os.environ.get("GITHUB_TOKEN")
    out = Outbox(a.outbox); ing = IngestionService(a.registry, a.ledger); created = []
    try:
        for repo in a.repos:
            data = fetch("https://api.github.com/repos/%s/actions/runs?per_page=%d" % (repo, a.max_runs), token)
            for run in data.get("workflow_runs", [])[:a.max_runs]:
                ev = run_event(repo, run); out.enqueue(ev); created.append(ing.drain(out, limit=1000)[0])
        print(json.dumps({"schema":"hive.github-collector/v1","repos":a.repos,"ingested":created}, indent=2, sort_keys=True))
    finally:
        out.close(); ing.close()
    return 0
if __name__ == "__main__": raise SystemExit(main())
