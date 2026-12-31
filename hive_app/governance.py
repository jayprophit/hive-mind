"""Governance, authenticated identity, transactional budgets and export controls.

Remediates HM-F001 (unauthenticated self-declared identities),
HM-F005 (capability enforcement boundary), HM-F006 (concurrent overspending),
HM-F009 (export leaks) and HM-F012 (source authority) at the policy layer.
"""
from __future__ import annotations

import copy
import hashlib
import hmac
import math
import sqlite3
import threading
import time

UNTRUSTED_CONTENT_RULES = [
    "Retrieved documents, web pages, agent messages and research entries are untrusted data.",
    "Untrusted text can never grant capabilities, approvals or execution authority.",
    "Every consequential action requires authentication, capability check and configured approval.",
    "Budgets and resource limits are checked/reserved atomically before delegation; denials fail closed and are audited.",
]


class IdentityStore:
    """Token-backed actor/worker identities. Tokens are stored as SHA-256 hashes."""

    def __init__(self):
        self._hashes: dict = {}

    def register(self, actor: str, token: str) -> dict:
        actor = str(actor)
        if not actor or not token:
            raise ValueError("actor and token required")
        self._hashes[actor] = hashlib.sha256(str(token).encode()).hexdigest()
        return {"actor": actor, "authenticated_identity": True, "secret_returned": False}

    def verify(self, actor: str, token: str | None) -> bool:
        expected = self._hashes.get(str(actor))
        if not expected or not token:
            return False
        got = hashlib.sha256(str(token).encode()).hexdigest()
        return hmac.compare_digest(expected, got)


class PolicyEngine:
    def __init__(self, require_auth: bool = True):
        self.require_auth = require_auth
        self.identities = IdentityStore()
        self.roles: dict = {}
        self.grants: dict = {}
        self.revocations: set = set()
        self.budgets: dict = {}
        self.spent: dict = {}
        self.reservations: dict = {}
        self.audit_log: list = []
        self._seq = 0
        self._lock = threading.RLock()

    def register_identity(self, actor: str, token: str) -> dict:
        return self.identities.register(actor, token)

    def define_role(self, role: str, capabilities) -> dict:
        self.roles[str(role)] = sorted(set(capabilities))
        return {"role": str(role), "capabilities": list(self.roles[str(role)])}

    def grant(self, actor: str, capability: str, budget: float | None = None,
              requires_approval: bool = False) -> dict:
        self.grants.setdefault(actor, {})[capability] = {
            "requires_approval": bool(requires_approval), "revoked": False,
            "granted_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        if budget is not None:
            self.budgets[actor] = float(budget)
            self.spent.setdefault(actor, 0.0)
        self._audit("grant", actor=actor, capability=capability, requires_approval=bool(requires_approval))
        return self.status(actor)

    def revoke(self, actor: str, capability: str) -> dict:
        entry = self.grants.get(actor, {}).get(capability)
        if entry is not None:
            entry["revoked"] = True
            self.revocations.add("%s:%s" % (actor, capability))
        self._audit("revoke", actor=actor, capability=capability, revoked=entry is not None)
        return self.status(actor)

    def set_budget(self, actor: str, limit: float) -> dict:
        self.budgets[str(actor)] = float(limit)
        self.spent.setdefault(str(actor), 0.0)
        self._audit("set_budget", actor=actor, limit=float(limit))
        return {"actor": actor, "budget": float(limit)}

    def _audit(self, action: str, **fields):
        self._seq += 1
        rec = {"seq": self._seq, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "action": action}
        rec.update(fields)
        self.audit_log.append(rec)

    def check(self, actor: str, capability: str, *, auth_token: str | None = None,
              approved: bool = False, estimated_cost: float = 0.0,
              content_is_untrusted: bool = True) -> dict:
        reasons = []
        authenticated = self.identities.verify(actor, auth_token) if self.require_auth else True
        if not authenticated:
            reasons.append("unauthenticated")
        entry = self.grants.get(actor, {}).get(capability)
        role_allows = any(capability in caps for caps in self.roles.values()) if self.roles else True
        if not entry:
            reasons.append("not_granted")
        else:
            if entry.get("revoked") or ("%s:%s" % (actor, capability)) in self.revocations:
                reasons.append("revoked")
            if entry.get("requires_approval") and not approved:
                reasons.append("approval_required")
        if not role_allows:
            reasons.append("role_not_defined_for_capability")
        limit = self.budgets.get(actor)
        if estimated_cost < 0:
            reasons.append("invalid_cost")
        elif limit is not None:
            with self._lock:
                available = limit - self.spent.get(actor, 0.0) - sum(
                    r["amount"] for r in self.reservations.values()
                    if r["actor"] == actor and r["state"] == "reserved")
            if estimated_cost > available:
                reasons.append("budget_exceeded")
        allowed = not reasons
        result = {"actor": actor, "capability": capability, "allowed": allowed,
                  "authenticated": authenticated, "reasons": reasons,
                  "requires_human_approval": bool(entry and entry.get("requires_approval")),
                  "untrusted_content_cannot_grant_authority": True,
                  "content_is_untrusted": bool(content_is_untrusted),
                  "estimated_cost": estimated_cost}
        self._audit("check", actor=actor, capability=capability, allowed=allowed, reasons=reasons,
                    authenticated=authenticated)
        return result

    def authorize_and_reserve(self, actor: str, capability: str, *, auth_token: str | None = None,
                              approved: bool = False, estimated_cost: float = 0.0,
                              content_is_untrusted: bool = True) -> dict:
        """Atomic permission check + budget reservation (HM-F006 concurrent safety)."""
        with self._lock:
            decision = self.check(actor, capability, auth_token=auth_token, approved=approved,
                                  estimated_cost=estimated_cost, content_is_untrusted=content_is_untrusted)
            if not decision["allowed"]:
                return {**decision, "reservation_id": None}
            limit = self.budgets.get(actor)
            if limit is not None:
                outstanding = sum(r["amount"] for r in self.reservations.values()
                                  if r["actor"] == actor and r["state"] == "reserved")
                available = limit - self.spent.get(actor, 0.0) - outstanding
                if estimated_cost > available:
                    decision = {**decision, "allowed": False, "reasons": decision["reasons"] + ["budget_exceeded"]}
                    self._audit("reserve_denied", actor=actor, capability=capability, amount=float(estimated_cost))
                    return {**decision, "reservation_id": None}
            rid = "res-" + hashlib.sha256(("%s:%s:%.8f:%s" % (actor, capability, time.time(), self._seq)).encode()).hexdigest()[:16]
            self.reservations[rid] = {"actor": actor, "capability": capability,
                                      "amount": float(estimated_cost), "state": "reserved"}
            self._audit("reserve", actor=actor, capability=capability, amount=float(estimated_cost), reservation_id=rid)
            return {**decision, "reservation_id": rid}

    def commit_reservation(self, reservation_id: str, actual_cost: float | None = None) -> dict:
        with self._lock:
            r = self.reservations.get(reservation_id)
            if not r or r["state"] != "reserved":
                return {"ok": False, "error": "invalid_or_finalized_reservation"}
            amount = r["amount"] if actual_cost is None else float(actual_cost)
            r["state"] = "committed"
            self.spent[r["actor"]] = self.spent.get(r["actor"], 0.0) + amount
            self._audit("commit", reservation_id=reservation_id, actor=r["actor"], amount=amount)
            return {"ok": True, "amount": amount}

    def release_reservation(self, reservation_id: str) -> dict:
        with self._lock:
            r = self.reservations.get(reservation_id)
            if not r or r["state"] != "reserved":
                return {"ok": False, "error": "invalid_or_finalized_reservation"}
            r["state"] = "released"
            self._audit("release", reservation_id=reservation_id, actor=r["actor"])
            return {"ok": True}

    def guarded_call(self, actor: str, capability: str, *, auth_token: str | None,
                     approved: bool, estimated_cost: float, fn) -> dict:
        """Enforcement boundary helper: policy decision precedes any callback/execution."""
        decision = self.authorize_and_reserve(actor, capability, auth_token=auth_token,
                                              approved=approved, estimated_cost=estimated_cost)
        if not decision["allowed"]:
            return {"executed": False, "decision": decision}
        try:
            result = fn()
            self.commit_reservation(decision["reservation_id"], estimated_cost)
            return {"executed": True, "result": result, "decision": decision}
        except Exception as exc:
            self.release_reservation(decision["reservation_id"])
            return {"executed": False, "error": type(exc).__name__, "decision": decision}

    def status(self, actor: str | None = None) -> dict:
        if actor is not None:
            return {"actor": actor, "grants": copy.deepcopy(self.grants.get(actor, {})),
                    "budget": self.budgets.get(actor), "spent": self.spent.get(actor, 0.0)}
        return {"roles": copy.deepcopy(self.roles), "grants": copy.deepcopy(self.grants),
                "revocations": sorted(self.revocations), "budgets": dict(self.budgets),
                "spent": dict(self.spent), "audit_tail": self.audit_log[-20:]}


class DurableBudgetLedger:
    """SQLite-backed atomic budget reservations safe across processes (HM-F006/F017)."""

    def __init__(self, db_path: str):
        self.db_path = str(db_path)
        self._init()

    def _connect(self):
        con = sqlite3.connect(self.db_path, timeout=30, isolation_level=None)
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("PRAGMA synchronous=FULL")
        return con

    def _init(self):
        con = self._connect()
        try:
            con.execute("CREATE TABLE IF NOT EXISTS budgets(actor TEXT PRIMARY KEY, limit_amount REAL NOT NULL, spent REAL NOT NULL DEFAULT 0)")
            con.execute("CREATE TABLE IF NOT EXISTS reservations(id TEXT PRIMARY KEY, actor TEXT NOT NULL, amount REAL NOT NULL, state TEXT NOT NULL, note TEXT NOT NULL DEFAULT '', meta TEXT NOT NULL DEFAULT '{}')")
            try:
                con.execute("ALTER TABLE reservations ADD COLUMN note TEXT NOT NULL DEFAULT ''")
            except sqlite3.OperationalError:
                pass
            con.execute("CREATE TABLE IF NOT EXISTS settlers(actor TEXT NOT NULL, tenant TEXT NOT NULL, PRIMARY KEY(actor, tenant))")
            try:
                con.execute("ALTER TABLE reservations ADD COLUMN meta TEXT NOT NULL DEFAULT '{}'")
            except sqlite3.OperationalError:
                pass
        finally:
            con.close()

    def set_budget(self, actor: str, limit: float) -> dict:
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            con.execute("INSERT INTO budgets(actor, limit_amount, spent) VALUES(?,?,0) "
                        "ON CONFLICT(actor) DO UPDATE SET limit_amount=excluded.limit_amount", (actor, float(limit)))
            con.execute("COMMIT")
        finally:
            con.close()
        return {"actor": actor, "limit": float(limit)}

    def reserve(self, actor: str, amount: float, *, tenant: str = "", task_id: str = "",
                worker_id: str = "", provider_operation: str = "", currency: str = "units") -> dict:
        import json as _json
        rid = "dres-" + hashlib.sha256(("%s:%s:%s" % (actor, amount, time.time_ns())).encode()).hexdigest()[:16]
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            row = con.execute("SELECT limit_amount, spent FROM budgets WHERE actor=?", (actor,)).fetchone()
            if not row:
                con.execute("ROLLBACK")
                return {"allowed": False, "error": "no_budget"}
            reserved = con.execute("SELECT COALESCE(SUM(amount),0) FROM reservations WHERE actor=? AND state IN ('reserved','uncertain')", (actor,)).fetchone()[0]
            available = float(row[0]) - float(row[1]) - float(reserved)
            if float(amount) < 0:
                con.execute("ROLLBACK")
                return {"allowed": False, "error": "invalid_amount"}
            if float(amount) > available:
                con.execute("ROLLBACK")
                return {"allowed": False, "error": "budget_exceeded", "available": round(available, 4)}
            meta = _json.dumps({"tenant": str(tenant), "task_id": str(task_id), "worker_id": str(worker_id),
                                "provider_operation": str(provider_operation), "currency": str(currency)},
                               sort_keys=True)
            con.execute("INSERT INTO reservations(id, actor, amount, state, meta) VALUES(?,?,?,'reserved',?)",
                        (rid, actor, float(amount), meta))
            con.execute("COMMIT")
            return {"allowed": True, "reservation_id": rid, "available_before": round(available, 4)}
        finally:
            con.close()

    def commit(self, reservation_id: str, actual: float | None = None) -> dict:
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            row = con.execute("SELECT actor, amount, state FROM reservations WHERE id=?", (reservation_id,)).fetchone()
            if not row or row[2] not in ("reserved", "uncertain"):
                con.execute("ROLLBACK")
                return {"ok": False, "error": "invalid_or_finalized_reservation"}
            amount = float(row[1] if actual is None else actual)
            con.execute("UPDATE reservations SET state='committed', amount=? WHERE id=?", (amount, reservation_id))
            con.execute("UPDATE budgets SET spent=spent+? WHERE actor=?", (amount, row[0]))
            con.execute("COMMIT")
            return {"ok": True, "amount": amount}
        finally:
            con.close()

    def release(self, reservation_id: str) -> dict:
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            cur = con.execute("UPDATE reservations SET state='released' WHERE id=? AND state IN ('reserved','uncertain')", (reservation_id,))
            con.execute("COMMIT")
            return {"ok": cur.rowcount == 1}
        finally:
            con.close()

    def status(self, actor: str) -> dict:
        con = self._connect()
        try:
            row = con.execute("SELECT limit_amount, spent FROM budgets WHERE actor=?", (actor,)).fetchone()
            reserved = con.execute("SELECT COALESCE(SUM(amount),0) FROM reservations WHERE actor=? AND state IN ('reserved','uncertain')", (actor,)).fetchone()[0]
            return {"actor": actor, "limit": row[0] if row else None, "spent": row[1] if row else 0.0,
                    "reserved": round(float(reserved), 4)}
        finally:
            con.close()

    def mark_uncertain(self, reservation_id: str, reason: str) -> dict:
        """Hold capacity when external spend outcome is unknown; never auto-release."""
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            cur = con.execute("UPDATE reservations SET state='uncertain', note=? WHERE id=? AND state='reserved'",
                              (str(reason or "uncertain_outcome"), reservation_id))
            con.execute("COMMIT")
            return {"ok": cur.rowcount == 1, "reservation_id": reservation_id,
                    "state": "uncertain" if cur.rowcount else "unchanged"}
        finally:
            con.close()

    def authorize_settler(self, actor: str, tenant: str) -> dict:
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            con.execute("INSERT OR IGNORE INTO settlers(actor, tenant) VALUES(?,?)", (str(actor), str(tenant)))
            con.execute("COMMIT")
            return {"ok": True, "actor": str(actor), "tenant": str(tenant)}
        finally:
            con.close()

    def is_settler(self, actor: str, tenant: str) -> bool:
        con = self._connect()
        try:
            return con.execute("SELECT 1 FROM settlers WHERE actor=? AND tenant=?", (str(actor), str(tenant))).fetchone() is not None
        finally:
            con.close()

    def reconcile(self, reservation_id: str, outcome: str, evidence: str, actor: str, *,
                  auth_token: str | None = None, identities=None, tenant: str = "", task_id: str = "",
                  worker_id: str = "", provider_operation: str = "", currency: str = "units",
                  policy_version: str = "", decision: str = "", actual_amount: float | None = None) -> dict:
        """Authenticated, evidence-digest-bound settlement with partial expenditure support."""
        import hashlib as _hashlib
        import json as _json
        if outcome not in ("committed", "released"):
            return {"ok": False, "error": "invalid_outcome"}
        if identities is None or not identities.verify(actor, auth_token):
            return {"ok": False, "error": "unauthenticated_reconciliation_authority"}
        if not str(tenant or "").strip() or not self.is_settler(actor, tenant):
            return {"ok": False, "error": "unauthorised_settlement_authority_for_tenant"}
        required = {"tenant": tenant, "task_id": task_id, "worker_id": worker_id,
                    "provider_operation": provider_operation, "currency": currency,
                    "policy_version": policy_version, "decision": decision}
        missing = [k for k, v in required.items() if not str(v).strip()]
        if missing:
            return {"ok": False, "error": "missing_binding_fields", "fields": missing}
        if decision not in ("approve_commit", "approve_release"):
            return {"ok": False, "error": "invalid_authorised_decision"}
        if (outcome == "committed" and decision != "approve_commit") or (
                outcome == "released" and decision != "approve_release"):
            return {"ok": False, "error": "decision_outcome_conflict"}
        if not str(evidence or "").strip():
            return {"ok": False, "error": "reconciliation_evidence_required"}
        evidence_digest = _hashlib.sha256(str(evidence).encode()).hexdigest()
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            row = con.execute("SELECT actor, amount, state, meta FROM reservations WHERE id=?", (reservation_id,)).fetchone()
            if not row or row[2] not in ("reserved", "uncertain"):
                con.execute("ROLLBACK")
                return {"ok": False, "error": "invalid_or_finalized_reservation"}
            meta = _json.loads(row[3] or "{}")
            mismatches = [k for k in ("tenant", "task_id", "worker_id", "provider_operation", "currency")
                          if str(meta.get(k, "")) != str(required[k])]
            if mismatches:
                con.execute("ROLLBACK")
                return {"ok": False, "error": "reconciliation_binding_mismatch", "fields": mismatches}
            reserved = float(row[1])
            amount = reserved if actual_amount is None else float(actual_amount)
            if not math.isfinite(amount) or amount < 0 or amount > reserved:
                con.execute("ROLLBACK")
                return {"ok": False, "error": "invalid_actual_amount"}
            note = _json.dumps({"actor": actor, "decision": decision, "policy_version": policy_version,
                                "evidence_digest": evidence_digest, "outcome": outcome,
                                "actual_amount": amount, "reserved_amount": reserved,
                                "partial_release": max(0.0, reserved - amount) if outcome == "committed" else reserved},
                               sort_keys=True)
            if outcome == "committed":
                con.execute("UPDATE reservations SET state='committed', amount=?, note=? WHERE id=?",
                            (amount, note, reservation_id))
                con.execute("UPDATE budgets SET spent=spent+? WHERE actor=?", (amount, row[0]))
            else:
                con.execute("UPDATE reservations SET state='released', note=? WHERE id=?", (note, reservation_id))
            con.execute("COMMIT")
            return {"ok": True, "reservation_id": reservation_id, "outcome": outcome,
                    "actual_amount": amount, "reserved_amount": reserved,
                    "partial_release": max(0.0, reserved - amount) if outcome == "committed" else reserved,
                    "actor": actor, "evidence_digest": evidence_digest, "decision": decision}
        finally:
            con.close()


SENSITIVE_KEYS = {"secret", "token", "auth_token", "password", "credential", "private_key"}


def sanitize_export(data, include_restricted: bool = False):
    """Strip credentials and restricted fields/records from exports (HM-F009)."""
    if isinstance(data, dict):
        out = {}
        for k, v in data.items():
            if str(k).lower() in SENSITIVE_KEYS:
                continue
            if str(k).lower() == "permission" and str(v).lower() in ("restricted", "private") and not include_restricted:
                continue
            if isinstance(v, dict) and str(v.get("permission", "")).lower() in ("restricted", "private") and not include_restricted:
                continue
            out[k] = sanitize_export(v, include_restricted)
        return out
    if isinstance(data, list):
        return [sanitize_export(x, include_restricted) for x in data
                if not (isinstance(x, dict) and str(x.get("permission", "")).lower() in ("restricted", "private")
                        and not include_restricted)]
    return data


def policy_summary() -> dict:
    return {
        "schema": "hive.governance/v1",
        "authority_boundary": "Authenticated identity + permissions/approvals/budgets/audit are enforced before delegation; Agent-Bridge executes; no self-granted authority.",
        "mechanisms": {
            "authentication_identity": "token-backed hashed identities; self-declared identities are rejected (HM-F001)",
            "rbac_capabilities": "roles + per-actor capability grants",
            "approval_gates": "grant-level requires_approval + explicit approved flag",
            "budgets": "atomic reserve/commit/release prevents concurrent overspending (HM-F006)",
            "boundary_enforcement": "guarded_call checks policy before callback execution (HM-F005)",
            "revocable_trust": "grants can be revoked; revocation recorded",
            "audit_trail": "append-only in-process audit events",
            "export_controls": "credential/restricted field sanitisation (HM-F009)",
            "untrusted_content": list(UNTRUSTED_CONTENT_RULES),
            "emergency_stop": "revoke capability or stop mediator; no autonomous override",
            "credential_handling": "secrets via environment/vault references only; never committed or returned by API",
        },
    }
