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
from core.portfolio_registry import active_repositories, canonical_repository, PortfolioIdentityError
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
        evidence={"kind":"collection_error","error_type":type(exc).__name__}, verification="reported", component_id="github_actions")
    digest = hashlib.sha256(("%s|%s|%s|%s" % (repo, type(exc).__name__, safe, ts)).encode()).hexdigest()[:20]
    return make_event(event_id="gha-collect-error-%s-%s" % (repo.replace("/","_"), digest),
                      project_id=_project_id(repo), source="github_actions_api", payload=payload, created_at=ts)
def job_event(repo, run, job):
    """Keep each job and its step conclusions attached to one workflow attempt."""
    rid, jid = run["id"], job["id"]
    attempt = run.get("run_attempt")
    if type(jid) is not int or jid <= 0 or job.get("run_id") != rid:
        raise ValueError("job identity mismatch")
    if job.get("run_attempt", attempt) != attempt:
        raise ValueError("job attempt mismatch")
    status, conclusion = job["status"], job.get("conclusion")
    steps = [{k: step.get(k) for k in ("number", "name", "status", "conclusion",
                                        "started_at", "completed_at")} for step in job["steps"]]
    ts = job.get("completed_at") or job.get("started_at") or run.get("created_at")
    if not ts:
        raise ValueError("missing job timestamp")
    evidence = {"kind": "workflow_job", "run_id": rid, "run_attempt": attempt,
                "job_id": jid, "name": job["name"], "steps": steps,
                "status": status, "conclusion": conclusion,
                "url": f"https://github.com/{repo}/actions/runs/{rid}/job/{jid}"}
    payload = dict(repository=repo, expected="GitHub Actions job completes successfully",
                   actual=f"status={status} conclusion={conclusion}",
                   outcome=CONCLUSION.get(conclusion, "ERROR") if status == "completed" else "PENDING",
                   environment={"provider": "github_actions", "job": job["name"]},
                   evidence=evidence, verification="remotely_verified", component_id="github_actions",
                   workflow_id=str(rid), test_id=str(jid), commit_sha=run.get("head_sha"),
                   branch=run.get("head_branch"), timestamp=ts,
                   experiment_id=f"workflow:{repo}:{rid}:attempt:{attempt}")
    # Steps can change while the job status remains in_progress.
    encoded = json.dumps(_redact(payload), sort_keys=True, separators=(",", ":")).encode()
    return make_event(event_id="gha-job-" + hashlib.sha256(encoded).hexdigest(),
                      project_id=_project_id(repo), source="github_actions_api",
                      payload=payload, created_at=ts)


def job_events(repo, run, fetcher, token):
    rid, attempt = run["id"], run["run_attempt"]
    if any(type(n) is not int or n < 1 for n in (rid, attempt)):
        raise ValueError("invalid run or attempt")
    root = f"https://api.github.com/repos/{repo}/actions/runs/{rid}/attempts/{attempt}/jobs"
    seen = set()
    page = 1
    while True:
        response = fetcher(f"{root}?per_page=100&page={page}", token)
        jobs, total = response["jobs"], response["total_count"]
        if type(total) is not int or total < 0 or not isinstance(jobs, list):
            raise ValueError("invalid jobs response")
        for job in jobs:
            if job["id"] in seen:
                raise ValueError("repeated job across pages")
            seen.add(job["id"])
            yield job_event(repo, run, job)
        if len(seen) == total:
            return
        if not jobs or len(seen) > total:
            raise ValueError("incomplete or inconsistent job pagination")
        page += 1


def collect(repos, registry, ledger, outbox_path, max_runs=2, token=None, fetcher=None, *, include_jobs=False):
    fetcher = fetcher or fetch
    if isinstance(max_runs, bool) or not isinstance(max_runs, int) or max_runs < 1 or max_runs > 100:
        raise ValueError("max_runs must be integer between 1 and 100")
    out = None; ing = None; created = []; errors = []
    try:
        out = Outbox(outbox_path)
        ing = IngestionService(registry, ledger)
        repos = list(repos)

        def drain_all():
            while True:
                batch = ing.drain(out, limit=1000)
                created.extend(batch)
                if len(batch) < 1000:
                    return

        def failure(repo, exc, run_id=None):
            errors.append({"repository": repo, "run_id": run_id,
                           "error": f"{type(exc).__name__}: {_redact(str(exc))}"})
            try:
                event = error_event(repo, exc)
                if run_id is not None:
                    event["payload"]["workflow_id"] = str(run_id)
                out.enqueue(event)
            except Exception as persist_exc:
                errors.append({"repository": repo, "persistence_error": _redact(str(persist_exc))})

        for repo in repos:
            try:
                data = fetcher("https://api.github.com/repos/%s/actions/runs?per_page=%d" % (repo, max_runs), token)
                runs = data["workflow_runs"]
                if not isinstance(runs, list):
                    raise ValueError("invalid workflow_runs")
            except Exception as exc:
                failure(repo, exc)
                continue
            for run in runs[:max_runs]:
                try:
                    out.enqueue(run_event(repo, run))
                    if include_jobs:
                        for event in job_events(repo, run, fetcher, token):
                            out.enqueue(event)
                except Exception as exc:
                    failure(repo, exc, run.get("id") if isinstance(run, dict) else None)
                drain_all()
        drain_all()
        return {"schema":"hive.github-collector/v1","repos":list(repos),"ingested":created,"errors":errors}
    finally:
        try:
            if ing is not None: ing.close()
        finally:
            if out is not None: out.close()
def main(argv=None):
    p = argparse.ArgumentParser()
    scope = p.add_mutually_exclusive_group(required=True)
    scope.add_argument("--repos", nargs="+")
    scope.add_argument("--portfolio", action="store_true", help="Collect every active canonical repository")
    p.add_argument("--include-jobs", action="store_true", help="Include paginated job and step evidence")
    p.add_argument("--max-runs", type=int, default=2)
    p.add_argument("--registry", default=str(ROOT/"data"/"engineering_memory.sqlite3"))
    p.add_argument("--ledger", default=str(ROOT/"data"/"sync_ledger.sqlite3"))
    p.add_argument("--outbox", default=str(ROOT/"data"/"evidence_outbox.sqlite3"))
    a = p.parse_args(argv)
    result = collect(active_repositories() if a.portfolio else a.repos, a.registry, a.ledger, a.outbox, a.max_runs, os.environ.get("GITHUB_TOKEN"), include_jobs=a.include_jobs)
    print(json.dumps(result, indent=2, sort_keys=True)); return 1 if result["errors"] or any(not x.get("sent") for x in result["ingested"]) else 0
if __name__ == "__main__": raise SystemExit(main())
