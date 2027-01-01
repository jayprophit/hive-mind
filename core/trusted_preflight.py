"""Integrate signed authority and atomic reservations with unified preflight."""
from __future__ import annotations
import sqlite3
from .authority_policy import AuthorityError, ReservationLedger, TrustedPolicy
from .authority_store import AuthorityStoreError
from .resource_preflight import PreflightError, unified_preflight


def authorised_preflight(request, inv, *, policy: TrustedPolicy, authority=None,
                         authority_store=None, ledger: ReservationLedger | None = None,
                         memory_bytes=None, cpu_count=None, cloud_entries=(),
                         workers=(), now=None, heartbeat_ttl_seconds=120):
    """Run resource preflight, reserve, then consume single-use authority; compensate on failure."""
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
        # Signature/binding verification fails fast before resource checks.
        policy.verify(authority, repository=repository, task_id=task_id,
                      operation=operation, worker_id=worker_id, now=now)
        if authority_store is None:
            return {"schema": "hive.preflight/v1", "allowed": False, "decision": "deny",
                    "execute_allowed": False, "authority_verified": False,
                    "checks": [], "reasons": ["persistent authority store required"],
                    "authorised_preflight": True, "reservation": None}
        authority_verified = True

    selected_workers = list(workers)
    if request.get("require_worker") and worker_id:
        selected_workers = [w for w in selected_workers if isinstance(w, dict) and w.get("worker_id") == worker_id]

    base = unified_preflight(dict(request, require_authorisation=False), inv,
                             memory_bytes=memory_bytes, cpu_count=cpu_count,
                             cloud_entries=cloud_entries, workers=selected_workers,
                             now=now, heartbeat_ttl_seconds=heartbeat_ttl_seconds)
    result = dict(base)
    result.setdefault("reservation", None)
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
        except (AuthorityError, KeyError, TypeError, ValueError, sqlite3.Error) as exc:
            result["allowed"] = False
            result["execute_allowed"] = False
            result["reasons"] = list(result.get("reasons", [])) + ["reservation error: %s" % exc]
            return result
        if not reservation.get("ok"):
            result["allowed"] = False
            result["execute_allowed"] = False
            result["reasons"] = list(result.get("reasons", [])) + ["resource reservation denied"]
    if authority_verified and authority_store is not None:
        try:
            authority_store.consume(authority, policy=policy, repository=repository,
                                    task_id=task_id, operation=operation,
                                    worker_id=worker_id, now=now)
        except (AuthorityError, AuthorityStoreError, sqlite3.Error) as exc:
            result["allowed"] = False
            result["execute_allowed"] = False
            result["authority_verified"] = False
            result["reasons"] = list(result.get("reasons", [])) + ["authority rejected: %s" % exc]
            result["reservation_released"] = None
            if reservation and reservation.get("ok") and (reservation.get("reservation_id") or reservation.get("id")) is not None:
                try:
                    ledger.release(reservation.get("reservation_id") or reservation.get("id"), now=now)
                    result["reservation_released"] = True
                except Exception as cleanup_exc:
                    result["reservation_released"] = False
                    result["reasons"] = list(result["reasons"]) + ["reservation cleanup failed: %s" % cleanup_exc]
            result["reservation"] = reservation
            result["authorised_preflight"] = True
            return result
    result["reservation"] = reservation
    result["reservation_released"] = False
    result["execute_allowed"] = bool(result["allowed"] and authority_verified)
    result["authorised_preflight"] = True
    return result
