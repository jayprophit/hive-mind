"""Unified read-only resource preflight for Hive Mind install/cloud/worker tasks."""
from __future__ import annotations

import os
import shutil

from .cloud_resources import CloudRegistryError, CloudResourceRegistry
from .dependency_inventory import doctor
from .dependency_registry import DependencyError

SUPPORTED_OS = {"Linux", "Darwin", "Windows"}
SUPPORTED_ARCH = {"x86_64", "amd64", "AMD64", "arm64", "aarch64"}
USABLE_CLOUD_STATES = {"configured", "connected", "tested", "independently_accepted"}


class PreflightError(ValueError):
    pass


def _check(checks, name, ok, reason=""):
    checks.append({"name": name, "ok": bool(ok), "reason": "" if ok else reason})
    return bool(ok)


def available_memory_bytes(meminfo_path="/proc/meminfo"):
    try:
        with open(meminfo_path, encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) * 1024
    except (OSError, ValueError, IndexError):
        pass
    try:
        pages = os.sysconf("SC_AVPHYS_PAGES")
        size = os.sysconf("SC_PAGE_SIZE")
        if pages > 0 and size > 0:
            return int(pages * size)
    except (ValueError, OSError, AttributeError):
        pass
    return None


def host_resources(path="."):
    usage = shutil.disk_usage(path)
    return {"memory_bytes": available_memory_bytes(), "cpu_count": os.cpu_count(),
            "available_storage_bytes": usage.free, "total_storage_bytes": usage.total}


def unified_preflight(request, inv, *, memory_bytes=None, cpu_count=None,
                      cloud_entries=(), workers=()):
    """Return a fail-closed preflight decision. Performs no installation or dispatch."""
    if not isinstance(request, dict):
        raise PreflightError("request must be object")
    profile = request.get("profile", "core")
    checks = []
    min_storage = int(request.get("min_storage_bytes", 512 * 1024 * 1024))
    min_memory = int(request.get("min_memory_bytes", 0))
    min_cpu = int(request.get("min_cpu_count", 0))
    authorised = bool(request.get("authorised", False))
    require_auth = bool(request.get("require_authorisation", False))
    require_worker = bool(request.get("require_worker", False))
    estimated_cost = float(request.get("estimated_cost_gbp", 0.0))
    max_cost = float(request.get("max_cost_gbp", 0.0))

    _check(checks, "operating_system", inv.get("os") in SUPPORTED_OS,
           "unsupported operating system: %s" % inv.get("os"))
    _check(checks, "architecture", inv.get("architecture") in SUPPORTED_ARCH,
           "unsupported CPU architecture: %s" % inv.get("architecture"))

    try:
        dep = doctor(profile, inv, min_free_bytes=0)
        ok = dep["ok"] and isinstance(dep.get("dry_run_plan"), dict)
        reason = "missing dependencies: %s" % ",".join(dep.get("missing", [])) if not ok else ""
    except (DependencyError, KeyError, TypeError) as exc:
        ok, reason = False, "dependency profile invalid: %s" % exc
    _check(checks, "dependencies", ok, reason)

    storage = inv.get("available_storage_bytes")
    _check(checks, "storage", isinstance(storage, (int, float)) and storage >= min_storage,
           "storage unknown or below reserve (%s < %s)" % (storage, min_storage))

    if min_memory > 0:
        _check(checks, "memory", isinstance(memory_bytes, int) and memory_bytes >= min_memory,
               "memory unknown or below requirement (%s < %s)" % (memory_bytes, min_memory))
    else:
        _check(checks, "memory", True)

    if min_cpu > 0:
        _check(checks, "cpu", isinstance(cpu_count, int) and cpu_count >= min_cpu,
               "CPU count unknown or below requirement (%s < %s)" % (cpu_count, min_cpu))
    else:
        _check(checks, "cpu", True)

    cloud_ok, cloud_reason = True, ""
    try:
        reg = CloudResourceRegistry(cloud_entries)
        if cloud_entries:
            reg.validate()
            for entry in cloud_entries:
                if entry.get("expenditure_class") != "permanent_free" and not authorised:
                    cloud_ok, cloud_reason = False, "non-free cloud resource lacks owner authorisation"
                    break
        elif profile == "cloud":
            cloud_ok, cloud_reason = False, "cloud profile requires a validated cloud registry entry"
    except (CloudRegistryError, TypeError, ValueError) as exc:
        cloud_ok, cloud_reason = False, "invalid cloud registry: %s" % exc
    _check(checks, "cloud_resources", cloud_ok, cloud_reason)

    if require_worker:
        active = [w for w in workers if isinstance(w, dict) and w.get("status") == "active"
                  and w.get("authenticated") is True]
        _check(checks, "worker_availability", bool(active), "no authenticated active worker available")
    else:
        _check(checks, "worker_availability", True)

    _check(checks, "authorisation", authorised or not require_auth,
           "owner authorisation required for execution")
    _check(checks, "expenditure", estimated_cost <= max_cost and (estimated_cost <= 0.0 or authorised),
           "estimated cost exceeds authorised limit or requires owner authorisation")

    reasons = [c["reason"] for c in checks if not c["ok"]]
    allowed = not reasons
    return {"schema": "hive.preflight/v1", "allowed": allowed,
            "decision": "allow" if allowed else "deny", "profile": profile,
            "execute_allowed": bool(allowed and authorised),
            "checks": checks, "reasons": reasons}
