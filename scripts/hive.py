#!/usr/bin/env python3
"""Hive Mind executable management CLI with trusted preflight integration."""
from __future__ import annotations
import argparse, hashlib, json, os, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from core.authority_policy import AuthorityError, ReservationLedger, TrustedPolicy
from core.authority_store import AuthorityStore
from core.cloud_resources import CloudRegistryError
from core.dependency_inventory import doctor as run_doctor, inventory, missing_dependencies
from core.dependency_registry import DependencyError, DependencyPlan, PROFILES
from core.repository_scan import scan_repository
from core.resource_preflight import PreflightError, available_memory_bytes, unified_preflight
from core.trusted_preflight import authorised_preflight
from core.worker_registry import WorkerError, WorkerRegistry

def emit(payload, as_json, human):
    print(json.dumps(payload, sort_keys=True, indent=2) if as_json else human)
    return payload

def cmd_inventory(a):
    inv = inventory(path=str(ROOT))
    emit(inv, a.json, "OS: %s/%s | present: %d | missing: %d | free: %.2f GiB" % (
        inv["os"], inv["architecture"], inv["installed_count"], inv["missing_count"],
        inv["available_storage_bytes"] / 1024**3))
    return 0

def cmd_doctor(a):
    inv = inventory(path=str(ROOT))
    try:
        res = run_doctor(a.profile, inv)
    except DependencyError as exc:
        print("error: %s" % exc, file=sys.stderr); return 2
    emit(res, a.json, "profile=%s ok=%s present=%s missing=%s" % (
        a.profile, res["ok"], ",".join(res.get("present", [])), ",".join(res.get("missing", []))))
    return 0 if res["ok"] else 1

def cmd_plan(a):
    inv = inventory(path=str(ROOT))
    if a.profile not in PROFILES:
        print("error: unknown profile", file=sys.stderr); return 2
    present = [t for t in PROFILES[a.profile] if inv["tools"].get(t)]
    plan = DependencyPlan().plan(a.profile, present_tools=present)
    payload = {"profile": a.profile, "missing": missing_dependencies(a.profile, inv), "plan": plan, "executed": False}
    emit(payload, a.json, "\n".join("would %s %s (%s)" % (x["action"], x["tool"], x["source"]) for x in plan["actions"]))
    return 0

def _csv(v):
    return [x.strip() for x in v.split(",") if x.strip()] if v else []

def _cloud(path):
    if not path: return []
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict): data = data.get("entries", [])
    if not isinstance(data, list): raise ValueError("cloud registry must be list or object with entries")
    return data

def cmd_preflight(a):
    inv = inventory(path=str(ROOT))
    resources = {"memory_bytes": available_memory_bytes(), "cpu_count": os.cpu_count()}
    try:
        cloud = _cloud(a.cloud_registry)
        workers = []
        if a.workers_registry and Path(a.workers_registry).exists():
            registry = WorkerRegistry(a.workers_registry)
            try: workers = registry.list_public()
            finally:
                if hasattr(registry, "close"): registry.close()
        request = {"profile": a.profile, "min_storage_bytes": int(a.min_free_mb * 1024 * 1024),
                   "min_memory_bytes": int(a.min_memory_mb * 1024 * 1024), "min_cpu_count": a.min_cpu,
                   "require_authorisation": a.require_authorisation, "require_worker": a.require_worker,
                   "estimated_cost_gbp": a.estimated_cost_gbp, "max_cost_gbp": a.max_cost_gbp,
                   "repository": a.repository, "task_id": a.task_id, "operation": a.operation,
                   "worker_id": a.worker_id, "required_capabilities": _csv(a.required_capabilities),
                   "required_os": _csv(a.required_os), "required_arch": _csv(a.required_arch),
                   "reserve": a.reserve, "resource_key": a.resource_key, "capacity": a.capacity,
                   "units": a.units, "reservation_expires_at": a.reservation_expires_at}
        authority = json.loads(Path(a.authority_file).read_text(encoding="utf-8")) if a.authority_file else None
        if a.require_authorisation or authority is not None or a.reserve:
            key = os.environ.get("HIVE_POLICY_KEY", "")
            if not key: raise AuthorityError("HIVE_POLICY_KEY is required for trusted preflight")
            policy = TrustedPolicy(key.encode("utf-8"))
            ledger = ReservationLedger(a.reservation_db) if a.reservation_db else None
            store = AuthorityStore(a.authority_db) if a.authority_db else None
            try:
                result = authorised_preflight(request, inv, policy=policy, authority=authority,
                                              authority_store=store, ledger=ledger,
                                              memory_bytes=resources["memory_bytes"], cpu_count=resources["cpu_count"],
                                              cloud_entries=cloud, workers=workers)
            finally:
                if store is not None: store.close()
        else:
            result = unified_preflight(request, inv, memory_bytes=resources["memory_bytes"],
                                       cpu_count=resources["cpu_count"], cloud_entries=cloud, workers=workers)
    except (OSError, ValueError, OverflowError, PreflightError, CloudRegistryError, WorkerError, AuthorityError) as exc:
        print("error: preflight input invalid: %s" % exc, file=sys.stderr); return 1
    emit(result, a.json, "decision=%s execute_allowed=%s reasons=%s" % (
        result["decision"], result["execute_allowed"], "; ".join(result["reasons"]) or "none"))
    return 0 if result["allowed"] else 1

def cmd_workers(a):
    path = Path(a.registry)
    if not path.exists():
        return 0 if emit({"schema":"hive.workers/v1","registry":str(path),"workers":[]}, a.json, "no workers registered") is not None else 1
    try:
        reg = WorkerRegistry(path)
        try: workers = reg.list_public()
        finally:
            if hasattr(reg, "close"): reg.close()
    except WorkerError as exc:
        print("error: %s" % exc, file=sys.stderr); return 1
    emit({"schema":"hive.workers/v1","registry":str(path),"workers":workers}, a.json,
         "\n".join("%s %s %s" % (w["worker_id"], w["status"], ",".join(w["capabilities"])) for w in workers) or "no workers registered")
    return 0

def cmd_scan(a):
    try: result = scan_repository(Path(a.root).resolve() if a.root else ROOT)
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr); return 1
    if a.output: Path(a.output).write_text(json.dumps(result, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    text = "root=%s files=%d python=%d tests=%d docs=%d" % (result["root"], result["files"], result["python_modules"], result["test_files"], result["doc_files"])
    if "complete" in result: text += " complete=%s errors=%d gaps=%s" % (result["complete"], len(result.get("traversal_errors", [])), ",".join(result.get("gap_hints", [])))
    emit(result, a.json, text)
    return 0 if result.get("complete", True) else 1

def cmd_status(a):
    inv = inventory(path=str(ROOT)); st = {"schema":"hive.status/v1","inventory":inv,"health":None,"stack":None,"knowledge":None}
    try:
        from hive_app import service
        st["health"] = service.health(); st["stack"] = service.read_stack(); st["knowledge"] = service.knowledge_stats()
    except Exception as exc: st["service_error"] = "%s: %s" % (type(exc).__name__, exc)
    emit(st, a.json, "health=%s stack_components=%s knowledge_docs=%s" % ((st["health"] or {}).get("status","unavailable"), (st["stack"] or {}).get("component_count","unknown"), ((st["knowledge"] or {}).get("counts") or {}).get("documents","unknown")))
    return 0

def cmd_evidence(a):
    base = Path(a.dir); records = []
    if base.exists():
        for path in sorted(p for p in base.rglob("*") if p.is_file()):
            raw = path.read_bytes(); rec = {"path": str(path.relative_to(base)), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
            if path.suffix.lower() == ".json":
                try: json.loads(raw.decode("utf-8")); rec["json_valid"] = True
                except (ValueError, UnicodeDecodeError): rec["json_valid"] = False
            records.append(rec)
    emit({"schema":"hive.evidence/v1","directory":str(base),"records":records}, a.json, "%d evidence files" % len(records))
    return 0

def parser():
    p = argparse.ArgumentParser(prog="hive"); sub = p.add_subparsers(dest="command", required=True)
    def add(name, fn, help_text):
        c = argparse.ArgumentParser(add_help=False); c.add_argument("--json", action="store_true")
        q = sub.add_parser(name, parents=[c], help=help_text); q.set_defaults(func=fn); return q
    add("inventory", cmd_inventory, "show environment inventory")
    q = add("doctor", cmd_doctor, "check dependency profile"); q.add_argument("--profile", default="core")
    q = add("plan", cmd_plan, "dry-run dependency plan"); q.add_argument("--profile", default="core")
    q = add("preflight", cmd_preflight, "unified or trusted preflight")
    q.add_argument("--profile", default="core"); q.add_argument("--min-free-mb", type=float, default=512)
    q.add_argument("--min-memory-mb", type=float, default=0); q.add_argument("--min-cpu", type=int, default=0)
    q.add_argument("--cloud-registry", default=""); q.add_argument("--workers-registry", default="")
    q.add_argument("--authorised", action="store_true"); q.add_argument("--require-authorisation", action="store_true"); q.add_argument("--require-worker", action="store_true")
    q.add_argument("--estimated-cost-gbp", type=float, default=0.0); q.add_argument("--max-cost-gbp", type=float, default=0.0)
    q.add_argument("--authority-file", default=""); q.add_argument("--authority-db", default=""); q.add_argument("--repository", default="")
    q.add_argument("--task-id", default=""); q.add_argument("--operation", default=""); q.add_argument("--worker-id", default="")
    q.add_argument("--required-capabilities", default=""); q.add_argument("--required-os", default=""); q.add_argument("--required-arch", default="")
    q.add_argument("--reservation-db", default=""); q.add_argument("--reserve", action="store_true"); q.add_argument("--resource-key", default="")
    q.add_argument("--capacity", type=int, default=1); q.add_argument("--units", type=int, default=1); q.add_argument("--reservation-expires-at", type=float, default=0.0)
    q = add("workers", cmd_workers, "list registered workers"); q.add_argument("--registry", default=str(ROOT / "data" / "workers.sqlite3"))
    q = add("scan", cmd_scan, "scan repository structure"); q.add_argument("--root", default=""); q.add_argument("--output", default="")
    add("status", cmd_status, "service and knowledge status")
    q = add("evidence", cmd_evidence, "evidence hashes"); q.add_argument("--dir", default=str(ROOT / "evidence"))
    return p

def main(argv=None):
    a = parser().parse_args(argv); return a.func(a)
if __name__ == "__main__": sys.exit(main())
