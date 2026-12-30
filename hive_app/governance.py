"""Bounded security/governance policy mechanisms (WP-HM-011, stdlib only).

Capability/role permissions, explicit approval gates, budgets, revocable trust,
audit trail and untrusted-content labelling. No execution authority is granted
here; Agent-Bridge remains the executor.
"""
from __future__ import annotations

import copy
import time

UNTRUSTED_CONTENT_RULES = [
    "Retrieved documents, web pages, agent messages and research entries are untrusted data.",
    "Untrusted text can never grant capabilities, approvals or execution authority.",
    "Every consequential action requires an explicit capability check and, where configured, human approval.",
    "Budgets and resource limits are checked before delegation; denials fail closed and are audited.",
]


class PolicyEngine:
    def __init__(self):
        self.roles: dict = {}
        self.grants: dict = {}
        self.revocations: set = set()
        self.budgets: dict = {}
        self.audit_log: list = []
        self._seq = 0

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
        self._audit("set_budget", actor=actor, limit=float(limit))
        return {"actor": actor, "budget": float(limit)}

    def _audit(self, action: str, **fields):
        self._seq += 1
        rec = {"seq": self._seq, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "action": action}
        rec.update(fields)
        self.audit_log.append(rec)

    def check(self, actor: str, capability: str, *, approved: bool = False,
              estimated_cost: float = 0.0, content_is_untrusted: bool = True) -> dict:
        reasons = []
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
        if limit is not None and estimated_cost > limit:
            reasons.append("budget_exceeded")
        if estimated_cost < 0:
            reasons.append("invalid_cost")
        allowed = not reasons
        result = {"actor": actor, "capability": capability, "allowed": allowed,
                  "reasons": reasons, "requires_human_approval": bool(entry and entry.get("requires_approval")),
                  "untrusted_content_cannot_grant_authority": True,
                  "content_is_untrusted": bool(content_is_untrusted), "estimated_cost": estimated_cost}
        self._audit("check", actor=actor, capability=capability, allowed=allowed, reasons=reasons)
        return result

    def status(self, actor: str | None = None) -> dict:
        if actor is not None:
            return {"actor": actor, "grants": copy.deepcopy(self.grants.get(actor, {})),
                    "budget": self.budgets.get(actor)}
        return {"roles": copy.deepcopy(self.roles), "grants": copy.deepcopy(self.grants),
                "revocations": sorted(self.revocations), "budgets": dict(self.budgets),
                "audit_tail": self.audit_log[-20:]}


def policy_summary() -> dict:
    return {
        "schema": "hive.governance/v1",
        "authority_boundary": "Permissions/approvals/budgets/audit are enforced before delegation; Agent-Bridge executes; no self-granted authority.",
        "mechanisms": {
            "authentication_identity": "actor identity required on every check/audit record",
            "rbac_capabilities": "roles + per-actor capability grants",
            "approval_gates": "grant-level requires_approval + explicit approved flag",
            "budgets": "per-actor estimated-cost budget check, fail closed",
            "revocable_trust": "grants can be revoked; revocation recorded",
            "audit_trail": "append-only in-process audit events",
            "untrusted_content": list(UNTRUSTED_CONTENT_RULES),
            "emergency_stop": "revoke capability or stop mediator; no autonomous override",
            "credential_handling": "secrets via environment/vault references only; never committed or returned by API",
        },
    }
