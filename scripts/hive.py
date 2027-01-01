#!/usr/bin/env python3
"""Hive Mind executable management CLI (read-only commands and fail-closed preflight)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.cloud_resources import CloudRegistryError
from core.dependency_inventory import doctor as run_doctor, inventory, missing_dependencies
from core.dependency_registry import DependencyError, DependencyPlan, PROFILES
from core.repository_scan import scan_repository
from core.resource_preflight import PreflightError, available_memory_bytes, unified_preflight
from core.worker_registry import WorkerError, WorkerRegistry


def _emit(payload, as_json, human):
    if as_json:
        print(json.dumps(payload, sort_keys=True, indent=2))
    else:
        print(human)
    return payload


def cmd_inventory(args):
    inv = inventory(path=str(ROOT))
    text = "OS: %s/%s | tools present: %s | missing: %s | free storage: %.2f GiB" % (
        inv["os"], inv["architecture"], inv["installed_count"], inv["missing_count"],
        inv["available_storage_bytes"] / 1024**3)
    _emit(inv, args.json, text)
    return 0


def cmd_doctor(args):
    inv = inventory(path=str(ROOT))
    try:
        res = run_doctor(args.profile, inv)
    except DependencyError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    text = "profile=%s ok=%s present=%s missing=%s" % (
        args.profile, res["ok"], ",".join(res.get("present", [])),
        ",".join(res.get("missing", [])))
    _emit(res, args.json, text)
    return 0 if res["ok"] else 1


def cmd_plan(args):
    inv = inventory(path=str(ROOT))
    if args.profile not in PROFILES:
        print("error: unknown profile", file=sys.stderr)
        return 2
    present = [t for t in PROFILES[args.profile] if inv["tools"].get(t)]
    plan = DependencyPlan().plan(args.profile, present_tools=present)
    payload = {"profile": args.profile, "missing": missing_dependencies(args.profile, inv),
               "plan": plan, "executed": False}
    text = "\n".join("would %s %s (%s)" % (a["action"], a["tool"], a["source"])
                     for a in plan["actions"])
    _emit(payload, args.json, text)
    return 0


def _load_cloud_entries(path):
    if not path:
        return []
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, dict):
        data = data.get("entries", [])
    if not isinstance(data, list):
        raise ValueError("cloud registry must be a list or object with entries")
    return data


def cmd_preflight(args):
    inv = inventory(path=str(ROOT))
    resources = {"memory_bytes": available_memory_bytes(), "cpu_count": os.cpu_count()}
    try:
        cloud_entries = _load_cloud_entries(args.cloud_registry)
        workers = []
        if args.workers_registry and Path(args.workers_registry).exists():
            workers = WorkerRegistry(args.workers_registry).list_public()
        request = {"profile": args.profile,
                   "min_storage_bytes": int(args.min_free_mb * 1024 * 1024),
                   "min_memory_bytes": int(args.min_memory_mb * 1024 * 1024),
                   "min_cpu_count": args.min_cpu,
                   "authorised": args.authorised,
                   "require_authorisation": args.require_authorisation,
                   "require_worker": args.require_worker,
                   "estimated_cost_gbp": args.estimated_cost_gbp,
                   "max_cost_gbp": args.max_cost_gbp}
        result = unified_preflight(request, inv, memory_bytes=resources["memory_bytes"],
                                   cpu_count=resources["cpu_count"],
                                   cloud_entries=cloud_entries, workers=workers)
    except (OSError, ValueError, OverflowError, PreflightError, CloudRegistryError, WorkerError) as exc:
        print("error: preflight input invalid: %s" % exc, file=sys.stderr)
        return 1
    text = "decision=%s execute_allowed=%s reasons=%s" % (
        result["decision"], result["execute_allowed"], "; ".join(result["reasons"]) or "none")
    _emit(result, args.json, text)
    return 0 if result["allowed"] else 1


def cmd_workers(args):
    path = Path(args.registry)
    if not path.exists():
        payload = {"schema": "hive.workers/v1", "registry": str(path), "workers": []}
        _emit(payload, args.json, "no workers registered")
        return 0
    try:
        workers = WorkerRegistry(path).list_public()
    except WorkerError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 1
    payload = {"schema": "hive.workers/v1", "registry": str(path), "workers": workers}
    text = "\n".join("%s %s %s" % (w["worker_id"], w["status"], ",".join(w["capabilities"]))
                     for w in workers) or "no workers registered"
    _emit(payload, args.json, text)
    return 0


def cmd_scan(args):
    root = Path(args.root).resolve() if args.root else ROOT
    try:
        result = scan_repository(root)
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 1
    if args.output:
        Path(args.output).write_text(json.dumps(result, sort_keys=True, indent=2) + "\n",
                                     encoding="utf-8")
    text = "root=%s files=%d python=%d tests=%d docs=%d" % (
        result["root"], result["files"], result["python_modules"],
        result["test_files"], result["doc_files"])
    text += " complete=%s errors=%d gaps=%s" % (
        result["complete"], len(result["traversal_errors"]), ",".join(result["gap_hints"]))
    _emit(result, args.json, text)
    return 0 if result["complete"] else 1


def cmd_status(args):
    inv = inventory(path=str(ROOT))
    status = {"schema": "hive.status/v1", "inventory": inv, "health": None, "stack": None,
              "knowledge": None}
    try:
        from hive_app import service
        status["health"] = service.health()
        status["stack"] = service.read_stack()
        status["knowledge"] = service.knowledge_stats()
    except Exception as exc:  # status remains useful with inventory evidence
        status["service_error"] = "%s: %s" % (type(exc).__name__, exc)
    text = "health=%s stack_components=%s knowledge_docs=%s" % (
        (status["health"] or {}).get("status", "unavailable"),
        (status["stack"] or {}).get("component_count", "unknown"),
        ((status["knowledge"] or {}).get("counts") or {}).get("documents", "unknown"))
    _emit(status, args.json, text)
    return 0


def cmd_evidence(args):
    base = Path(args.dir)
    if not base.exists():
        payload = {"schema": "hive.evidence/v1", "directory": str(base), "records": []}
        _emit(payload, args.json, "no evidence directory")
        return 0
    records = []
    for path in sorted(p for p in base.rglob("*") if p.is_file()):
        raw = path.read_bytes()
        record = {"path": str(path.relative_to(base)), "bytes": len(raw),
                  "sha256": hashlib.sha256(raw).hexdigest()}
        if path.suffix.lower() == ".json":
            try:
                json.loads(raw.decode("utf-8"))
                record["json_valid"] = True
            except (ValueError, UnicodeDecodeError):
                record["json_valid"] = False
        records.append(record)
    payload = {"schema": "hive.evidence/v1", "directory": str(base), "records": records}
    text = "%d evidence files" % len(records)
    _emit(payload, args.json, text)
    return 0


def build_parser():
    parser = argparse.ArgumentParser(prog="hive", description="Hive Mind management CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    def add(name, func, help_text):
        common = argparse.ArgumentParser(add_help=False)
        common.add_argument("--json", action="store_true", help="emit JSON")
        p = sub.add_parser(name, parents=[common], help=help_text)
        p.set_defaults(func=func)
        return p

    add("inventory", cmd_inventory, "show environment inventory")
    p = add("doctor", cmd_doctor, "check a dependency profile")
    p.add_argument("--profile", default="core")
    p = add("plan", cmd_plan, "show a dry-run dependency plan")
    p.add_argument("--profile", default="core")
    p = add("preflight", cmd_preflight, "run unified resource preflight")
    p.add_argument("--profile", default="core")
    p.add_argument("--min-free-mb", type=float, default=512)
    p.add_argument("--min-memory-mb", type=float, default=0)
    p.add_argument("--min-cpu", type=int, default=0)
    p.add_argument("--cloud-registry", default="", help="JSON cloud registry path")
    p.add_argument("--workers-registry", default="", help="worker registry SQLite path")
    p.add_argument("--authorised", action="store_true")
    p.add_argument("--require-authorisation", action="store_true")
    p.add_argument("--require-worker", action="store_true")
    p.add_argument("--estimated-cost-gbp", type=float, default=0.0)
    p.add_argument("--max-cost-gbp", type=float, default=0.0)
    p = add("workers", cmd_workers, "list registered workers")
    p.add_argument("--registry", default=str(ROOT / "data" / "workers.sqlite3"))
    p = add("scan", cmd_scan, "scan repository structure")
    p.add_argument("--root", default="")
    p.add_argument("--output", default="")
    add("status", cmd_status, "show service, stack and knowledge status")
    p = add("evidence", cmd_evidence, "list evidence files and hashes")
    p.add_argument("--dir", default=str(ROOT / "evidence"))
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
