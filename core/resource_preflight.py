"""Fail-closed unified resource preflight (HM-INSTALL, HM-CLOUD, workers)."""
from __future__ import annotations
import os, shutil, sys, time
from .cloud_resources import CloudRegistryError, CloudResourceRegistry
from .dependency_inventory import doctor
from .dependency_registry import DependencyError

SUPPORTED_OS = {"Linux", "Darwin", "Windows"}
SUPPORTED_ARCH = {"x86_64", "amd64", "AMD64", "arm64", "aarch64"}
USABLE_CLOUD = {"configured", "connected", "tested", "independently_accepted"}
POLICY_MAX_GBP = 0.0


class PreflightError(ValueError):
    pass


def _nonneg_number(value, name, integer=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise PreflightError("%s must be numeric" % name)
    if integer and not isinstance(value, int):
        raise PreflightError("%s must be integer" % name)
    if value < 0 or value > sys.float_info.max:
        raise PreflightError("%s must be finite and non-negative" % name)
    return value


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
        pages, size = os.sysconf("SC_AVPHYS_PAGES"), os.sysconf("SC_PAGE_SIZE")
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
                      cloud_entries=(), workers=(), now=None,
                      heartbeat_ttl_seconds=120):
    if not isinstance(request, dict):
        raise PreflightError("request must be object")
    profile = request.get("profile", "core")
    checks = []
    min_storage = int(_nonneg_number(request.get("min_storage_bytes", 512 * 1024 * 1024), "min_storage_bytes", True))
    min_memory = int(_nonneg_number(request.get("min_memory_bytes", 0), "min_memory_bytes", True))
    min_cpu = int(_nonneg_number(request.get("min_cpu_count", 0), "min_cpu_count", True))
    estimated_cost = float(_nonneg_number(request.get("estimated_cost_gbp", 0.0), "estimated_cost_gbp"))
    max_cost = float(_nonneg_number(request.get("max_cost_gbp", 0.0), "max_cost_gbp"))
    require_worker = request.get("require_worker", False)
    require_auth = request.get("require_authorisation", False)
    if not isinstance(require_worker, bool) or not isinstance(require_auth, bool):
        raise PreflightError("authorisation/worker flags must be booleans")
    if request.get("authorised") is not None and not isinstance(request.get("authorised"), bool):
        raise PreflightError("authorised must be boolean")
    ttl = float(_nonneg_number(heartbeat_ttl_seconds, "heartbeat_ttl_seconds"))

    _check(checks, "operating_system", inv.get("os") in SUPPORTED_OS, "unsupported OS: %s" % inv.get("os"))
    _check(checks, "architecture", inv.get("architecture") in SUPPORTED_ARCH,
           "unsupported architecture: %s" % inv.get("architecture"))
    required_os = request.get("required_os", [])
    required_arch = request.get("required_arch", [])
    if not isinstance(required_os, list) or not isinstance(required_arch, list):
        raise PreflightError("required_os/required_arch must be lists")
    _check(checks, "required_os", not required_os or inv.get("os") in required_os, "task OS requirement not met")
    _check(checks, "required_arch", not required_arch or inv.get("architecture") in required_arch,
           "task architecture requirement not met")

    try:
        dep = doctor(profile, inv, min_free_bytes=0)
        ok = dep["ok"] and isinstance(dep.get("dry_run_plan"), dict)
        reason = "missing dependencies: %s" % ",".join(dep.get("missing", [])) if not ok else ""
    except (DependencyError, KeyError, TypeError) as exc:
        ok, reason = False, "dependency profile invalid: %s" % exc
    _check(checks, "dependencies", ok, reason)

    storage = inv.get("available_storage_bytes")
    _check(checks, "storage", type(storage) is int
           and storage >= min_storage, "storage unknown or below reserve")
    _check(checks, "memory", min_memory == 0 or (type(memory_bytes) is int and memory_bytes >= min_memory),
           "memory unknown or below requirement")
    _check(checks, "cpu", min_cpu == 0 or (type(cpu_count) is int and cpu_count >= min_cpu),
           "CPU count unknown or below requirement")

    cloud_ok, cloud_reason = True, ""
    try:
        if cloud_entries:
            CloudResourceRegistry(cloud_entries).validate()
            usable = 0
            for entry in cloud_entries:
                if entry.get("status") not in USABLE_CLOUD:
                    cloud_ok, cloud_reason = False, "cloud resource lifecycle not usable: %s" % entry.get("status")
                    break
                if entry.get("expenditure_class") != "permanent_free":
                    cloud_ok, cloud_reason = False, "non-free cloud resource requires separate owner policy"
                    break
                usable += 1
            if cloud_ok and profile == "cloud" and usable == 0:
                cloud_ok, cloud_reason = False, "no usable cloud resource"
        elif profile == "cloud":
            cloud_ok, cloud_reason = False, "cloud profile requires validated cloud registry evidence"
    except (CloudRegistryError, TypeError, ValueError) as exc:
        cloud_ok, cloud_reason = False, "invalid cloud registry: %s" % exc
    _check(checks, "cloud_resources", cloud_ok, cloud_reason)

    # A request cannot attest to its own authority. Dispatch remains disabled
    # pending a trusted verifier and single-use task/worker reservations.
    verified_auth = False
    if require_worker:
        caps = request.get("required_capabilities", [])
        if not isinstance(caps, list) or not all(isinstance(c, str) and c for c in caps):
            raise PreflightError("required_capabilities must be list of strings")
        now_value = time.time() if now is None else _nonneg_number(now, "now")
        matched = []
        for w in workers:
            if not isinstance(w, dict) or w.get("status") != "active" or w.get("authenticated") is not True:
                continue
            hb = w.get("heartbeat_at")
            if type(hb) not in (int, float) or not 0 <= hb <= now_value or now_value - hb > ttl:
                continue
            env = w.get("environment", {})
            if not isinstance(env, dict) or (required_os and env.get("os") not in required_os):
                continue
            if required_arch and env.get("arch") not in required_arch:
                continue
            if not isinstance(w.get("worker_id"), str) or not w["worker_id"].strip():
                continue
            wc = w.get("capabilities", [])
            if not isinstance(wc, list) or any(c not in wc for c in caps):
                continue
            matched.append(w.get("worker_id"))
        _check(checks, "worker_availability", bool(matched),
               "no fresh authenticated capability-matched worker")
    else:
        _check(checks, "worker_availability", True)

    _check(checks, "authorisation", verified_auth if require_auth else True,
           "independently verified owner authority required")
    policy_ok = estimated_cost <= max_cost <= POLICY_MAX_GBP
    _check(checks, "expenditure", policy_ok, "expenditure exceeds the zero-cost policy")
    reasons = [c["reason"] for c in checks if not c["ok"]]
    allowed = not reasons
    return {"schema": "hive.preflight/v1", "allowed": allowed,
            "decision": "allow" if allowed else "deny", "profile": profile,
            "execute_allowed": bool(allowed and verified_auth),
            "authority_verified": verified_auth, "checks": checks, "reasons": reasons}
