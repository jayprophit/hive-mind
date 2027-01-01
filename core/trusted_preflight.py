"""Integrate signed authority and atomic reservations with unified preflight."""
from __future__ import annotations
from .authority_policy import AuthorityError, ReservationLedger, TrustedPolicy
from .resource_preflight import PreflightError, unified_preflight


def authorised_preflight(request, inv, *, policy: TrustedPolicy, authority=None,
                         ledger: ReservationLedger | None = None, memory_bytes=None,
                         cpu_count=None, cloud_entries=(), workers=(), now=None,
                         heartbeat_ttl_seconds=120):
    """Run resource preflight, cryptographically verify task authority, then reserve atomically."""
    if not isinstance(request, dict):
        raise PreflightError("request must be object")
    if not isinstance(policy, TrustedPolicy):
        raise AuthorityError("trusted policy required")
    repository = request.get("repository", "")
    task_id = request.get("task_id", "")
    operation = request.get("operation", "")
    worker_id = request.get("worker_id", "")
    require_auth = bool(request.get("require_authorisation", True))
    authority_verified = False
    if authority is not None or require_auth:
        if not isinstance(authority, dict):
            return {"schema": "hive.preflight/v1", "allowed": False, "decision": "deny",
                    "execute_allowed": False, "authority_verified": False,
                    "checks": [], "reasons": ["signed authority required"],
                    "authorised_preflight": True, "reservation": None}
        policy.verify(authority, repository=repository, task_id=task_id,
                      operation=operation, worker_id=worker_id, now=now)
        authority_verified = True

    selected_workers = list(workers)
    if request.get("require_worker") and worker_id:
        selected_workers = [w for w in selected_workers if isinstance(w, dict) and w.get("worker_id") == worker_id]

    base = unified_preflight(dict(request, require_authorisation=False), inv,
                             memory_bytes=memory_bytes, cpu_count=cpu_count,
                             cloud_entries=cloud_entries, workers=selected_workers,
                             now=now, heartbeat_ttl_seconds=heartbeat_ttl_seconds)
    result = dict(base)
    result["authority_verified"] = authority_verified and base["allowed"]
    if not base["allowed"]:
        result["execute_allowed"] = False
        result["authorised_preflight"] = True
        return result
    reservation = None
    if request.get("reserve"):
        if ledger is None:
            result["allowed"] = False
            result["execute_allowed"] = False
            result["reasons"] = list(result.get("reasons", [])) + ["reservation ledger required"]
            return result
        try:
            reservation = ledger.reserve(task_id, worker_id, request["resource_key"],
                                         units=int(request.get("units", 1)),
                                         expires_at=request["reservation_expires_at"],
                                         capacity=int(request.get("capacity", 1)), now=now)
        expect (AuthorityError, KeyError, TypeError, ValueError) as exc:
            result["allowed"] = False
            result["execute_allowed"] = False
            result["reasons"] = list(result.get("reasons", [])) + ["reservation error: %s" % exc]
            return result
        if not reservation.get("ok"):
            result["allowed"] = False
            result["execute_allowed"] = False
            result["reasons"] = list(result.get("reasons", [])) + ["resource reservation denied"]
    result["reservation"] = reservation
    result["execute_allowed"] = bool(result["allowed"] and authority_verified)
    result["authorised_preflight"] = True
    return result
