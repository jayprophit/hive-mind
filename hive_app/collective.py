"""Bounded collective-intelligence mechanisms (WP-HM-003/004/005, stdlib only).

This module provides reusable, testable mechanisms for:
- agent identities, roles, capabilities, discovery and team assembly
- task decomposition, dependency scheduling and workload balancing
- collective reasoning (independent proposals, critique/evidence comparison,
  contradiction detection, weighted consensus, disagreement preservation)
- collective memory types, versioning, correction, retention and feedback loop.

It does not execute tools or grant authority: Agent-Bridge remains the execution
authority and Agent-Bridge Comm remains the communication authority.
"""
from __future__ import annotations

import copy
import math
import time
from collections import Counter

COLLECTIVE_LAYERS = {
    "collective_memory": "Shared knowledge and persistent context",
    "collective_reasoning": "Multiple perspectives and evidence synthesis",
    "collective_learning": "Feedback, evaluation and improvement",
    "collective_perception": "Distributed information gathering",
    "collective_planning": "Task decomposition and coordination",
    "collective_creativity": "Invention and multidisciplinary synthesis",
    "collective_execution": "Delegation and governed workflows (via Agent-Bridge)",
    "collective_verification": "Independent review and contradiction detection",
    "coordination_governance": "Identity, roles, authority, consensus, scheduling, budgets, permissions",
}


class AgentRegistry:
    def __init__(self):
        self.agents: dict = {}

    def register(self, agent_id: str, role: str, capabilities, availability: bool = True,
                 compatible: bool = True) -> dict:
        rec = {"agent_id": str(agent_id), "role": str(role),
               "capabilities": sorted(set(capabilities)), "availability": bool(availability),
               "compatible": bool(compatible), "registered_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        self.agents[rec["agent_id"]] = rec
        return copy.deepcopy(rec)

    def discover(self, capability: str = "", role: str = "") -> list:
        out = []
        for a in self.agents.values():
            if capability and capability not in a["capabilities"]:
                continue
            if role and a["role"] != role:
                continue
            out.append(copy.deepcopy(a))
        return sorted(out, key=lambda x: (-int(x["availability"]), x["agent_id"]))

    def assemble_team(self, required_capabilities, max_size: int = 6) -> dict:
        """Dynamic specialist team: one available compatible agent per needed capability."""
        need = sorted(set(required_capabilities))
        team, uncovered = [], []
        used = set()
        for cap in need:
            candidates = [a for a in self.agents.values()
                          if a["availability"] and a["compatible"] and cap in a["capabilities"]
                          and a["agent_id"] not in used]
            candidates.sort(key=lambda a: (len(a["capabilities"]), a["agent_id"]))
            if candidates and len(team) < max_size:
                pick = candidates[0]
                team.append({"agent_id": pick["agent_id"], "role": pick["role"], "assigned_capability": cap})
                used.add(pick["agent_id"])
            else:
                uncovered.append(cap)
        return {"team": team, "uncovered": uncovered, "complete": not uncovered,
                "hierarchy": {"coordinator": team[0]["agent_id"] if team else None,
                              "members": [t["agent_id"] for t in team[1:]]}}


class TaskBoard:
    def __init__(self):
        self.tasks: dict = {}

    def add(self, task_id: str, priority: int = 5, depends_on=None, capability: str = "",
            estimated_units: int = 1) -> dict:
        self.tasks[str(task_id)] = {"task_id": str(task_id), "priority": int(priority),
                                    "depends_on": list(depends_on or []), "capability": capability,
                                    "estimated_units": max(1, int(estimated_units)), "status": "pending",
                                    "attempts": 0, "checkpoint": None}
        return copy.deepcopy(self.tasks[str(task_id)])

    def schedule(self, agent_capacity: dict | None = None) -> dict:
        """Dependency-aware priority scheduling with workload balancing; cycle safe."""
        capacity = {k: max(1, int(v)) for k, v in (agent_capacity or {"local": 1}).items()}
        load = {k: 0 for k in capacity}
        pending = [t for t in self.tasks.values() if t["status"] == "pending"]
        ordered, blocked, remaining = [], [], {t["task_id"]: t for t in pending}
        done = {tid for tid, t in self.tasks.items() if t.get("status") == "completed"}
        while remaining:
            ready = [t for t in remaining.values()
                     if all(d in done or d not in self.tasks for d in t["depends_on"])]
            if not ready:
                blocked.extend(sorted(remaining)); break
            ready.sort(key=lambda t: (-t["priority"], t["estimated_units"], t["task_id"]))
            chosen = None
            for t in ready:
                cap = t.get("capability") or "local"
                if cap in capacity and load[cap] + t["estimated_units"] <= capacity[cap]:
                    chosen = t; break
            if chosen is None:
                # fallback to least-loaded worker key (workload balancing)
                cap = min(capacity, key=lambda k: load[k])
                chosen = ready[0]
                load[cap] += chosen["estimated_units"]
                chosen["assigned"] = cap
            else:
                cap = chosen.get("capability") or "local"
                load[cap] += chosen["estimated_units"]
                chosen["assigned"] = cap
            ordered.append(chosen["task_id"])
            done.add(chosen["task_id"])
            remaining.pop(chosen["task_id"])
        return {"ordered": ordered, "blocked": blocked, "load": load, "workers": list(capacity),
                "cycles": self.cycles()}

    def cycles(self) -> list:
        """Return task IDs participating in dependency cycles (HM-F007)."""
        state, found = {}, set()
        def visit(node, stack):
            if node not in self.tasks:
                return
            if state.get(node) == 1:
                found.update(stack[stack.index(node):] if node in stack else [node])
                return
            if state.get(node) == 2:
                return
            state[node] = 1
            stack.append(node)
            for dep in self.tasks[node].get("depends_on", []):
                visit(dep, stack)
            stack.pop()
            state[node] = 2
        for tid in self.tasks:
            visit(tid, [])
        return sorted(found)


class MemoryStore:
    """Versioned collective memory; updates local memory, never claims model training."""

    ALLOWED_TYPES = ("working", "episodic", "semantic", "procedural", "collective")

    def __init__(self, max_entries: int = 100):
        self.max_entries = max(1, int(max_entries))
        self.entries: dict = {}

    @staticmethod
    def _key(tenant: str, mem_id: str) -> str:
        return str(tenant) + "::" + str(mem_id)

    def put(self, mem_id: str, memory_type: str, content, source: str, confidence: float = 0.5,
            permission: str = "shared", tenant: str = "default") -> dict:
        if memory_type not in self.ALLOWED_TYPES:
            raise ValueError("invalid memory type")
        legacy_id = str(mem_id)
        mem_id = self._key(tenant, mem_id)
        prev = self.entries.get(mem_id)
        version = (prev["version"] + 1) if prev else 1
        rec = {"id": legacy_id, "tenant": str(tenant), "type": memory_type, "content": content, "source": source,
               "confidence": max(0.0, min(float(confidence), 1.0)), "permission": permission,
               "version": version, "supersedes": prev["content"] if prev else None,
               "created_at": prev["created_at"] if prev else time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "modification_kind": "memory_update", "model_finetune_performed": False}
        self.entries[mem_id] = rec
        self._enforce_retention()
        return copy.deepcopy(rec)

    def correct(self, mem_id: str, corrected_content, reason: str, source: str, tenant: str = "default") -> dict:
        key = self._key(tenant, mem_id)
        if key not in self.entries:
            raise KeyError(mem_id)
        rec = self.put(mem_id, self.entries[key]["type"], corrected_content, source,
                       confidence=self.entries[key]["confidence"], permission=self.entries[key]["permission"], tenant=tenant)
        rec["correction_reason"] = reason
        self.entries[key] = rec
        return copy.deepcopy(rec)

    def delete(self, mem_id: str, tenant: str = "default") -> bool:
        return self.entries.pop(self._key(tenant, mem_id), None) is not None

    def get(self, mem_id: str, tenant: str = "default") -> dict | None:
        rec = self.entries.get(self._key(tenant, mem_id))
        return copy.deepcopy(rec) if rec else None

    def query(self, memory_type: str = "", permission: str = "", tenant: str | None = "default") -> list:
        out = [e for e in self.entries.values()
               if (not memory_type or e["type"] == memory_type)
               and (not permission or e["permission"] == permission)
               and (tenant is None or e.get("tenant") == tenant)]
        return [copy.deepcopy(e) for e in sorted(out, key=lambda x: (x["tenant"], x["id"]))]

    def _enforce_retention(self):
        if len(self.entries) > self.max_entries:
            for k in sorted(self.entries, key=lambda k: self.entries[k]["updated_at"])[:len(self.entries) - self.max_entries]:
                self.entries.pop(k, None)

    def export(self, tenant: str | None = "default") -> dict:
        return {"schema": "hive.memory/v1", "tenant_scope": tenant, "entries": self.query(tenant=tenant),
                "note": "Memory updates are not model fine-tuning."}

    def merge(self, remote_entries: list, tenant: str = "default") -> dict:
        """Conflict-aware merge for distributed memory (HM-F031).

        Same version + different content -> preserved as a conflict for review;
        strictly newer version replaces local; older/equal duplicate skipped.
        """
        applied, skipped, conflicts = [], [], []
        for incoming in remote_entries:
            if incoming.get("tenant", tenant) != tenant:
                skipped.append({"id": incoming.get("id"), "reason": "tenant_mismatch"})
                continue
            mem_id = incoming.get("id")
            if not mem_id:
                continue
            local = self.get(mem_id, tenant=tenant)
            in_ver = int(incoming.get("version", 1))
            if local is None:
                key = self._key(tenant, mem_id)
                rec = copy.deepcopy(incoming)
                rec["tenant"] = tenant
                rec.setdefault("version", 1)
                self.entries[key] = rec
                self._enforce_retention()
                applied.append(mem_id)
                continue
            lv = int(local.get("version", 1))
            if in_ver == lv and incoming.get("content") != local.get("content"):
                conflicts.append({"id": mem_id, "local_version": lv, "remote_version": in_ver,
                                  "resolution": "preserved_for_review", "local": local.get("content"),
                                  "remote": incoming.get("content")})
            elif in_ver > lv:
                key = self._key(tenant, mem_id)
                rec = copy.deepcopy(incoming)
                rec["tenant"] = tenant
                rec["supersedes"] = local.get("content")
                self.entries[key] = rec
                applied.append(mem_id)
            else:
                skipped.append({"id": mem_id, "reason": "not_newer"})
        return {"applied": applied, "skipped": skipped, "conflicts": conflicts,
                "conflict_policy": "preserve_for_review", "tenant": tenant}


def critique(proposal: dict, evidence_refs: list | None = None) -> dict:
    """Independent critique of a proposal; flags missing evidence/uncertainty."""
    flags = []
    if not proposal.get("evidence_refs") and not evidence_refs:
        flags.append("missing_evidence_reference")
    if proposal.get("confidence", 0.5) > 0.8 and not proposal.get("evidence_refs"):
        flags.append("overconfidence")
    if not str(proposal.get("claim", "")).strip():
        flags.append("empty_claim")
    return {"proposal_id": proposal.get("proposal_id"), "flags": flags,
            "acceptable": not flags, "critique": "flag:" + ",".join(flags) if flags else "evidence present"}


def detect_contradictions(proposals: list) -> list:
    """Find opposing claims sharing a topic key with explicit polarity."""
    out = []
    by_topic: dict = {}
    for p in proposals:
        topic = str(p.get("topic") or p.get("proposal_id") or "").strip().lower()
        by_topic.setdefault(topic, []).append(p)
    for topic, items in by_topic.items():
        positives = [p for p in items if p.get("polarity", "pro") == "pro"]
        negatives = [p for p in items if p.get("polarity") == "con"]
        if positives and negatives:
            out.append({"topic": topic, "pro": [p.get("proposal_id") for p in positives],
                        "con": [p.get("proposal_id") for p in negatives],
                        "resolution": "preserved_disagreement"})
    return out


def collective_reason(proposals: list, weights: dict | None = None, quorum: float = 0.6,
                     correlations: dict | None = None) -> dict:
    """Weighted-evidence synthesis; correlated voters are discounted (HM-F002); consensus is not proof."""
    if not proposals:
        return {"consensus": None, "confidence": 0.0, "disagreement_preserved": [], "consensus_is_proof": False,
                "quorum_met": False, "synthesis": "no proposals"}
    weights = weights or {}
    correlations = correlations or {}
    raw_votes: dict = {}
    for p in proposals:
        claim = p.get("claim")
        w = float(weights.get(p.get("proposal_id"), p.get("weight", 1.0)))
        ev = float(p.get("evidence_score", 0.5))
        power = max(0.0, w * (0.5 + ev))
        group = correlations.get(p.get("proposal_id"), p.get("correlation_group") or p.get("model") or p.get("proposal_id"))
        raw_votes.setdefault(claim, {"items": [], "supporters": [], "evidence": []})
        raw_votes[claim]["items"].append((power, group))
        raw_votes[claim]["supporters"].append(p.get("proposal_id"))
        raw_votes[claim]["evidence"].append(p.get("evidence_ref", ""))
    votes: dict = {}
    total = 0.0
    for claim, d in raw_votes.items():
        counts = Counter(g for _pw, g in d["items"])
        weight = sum(power / (counts[g] ** 0.5) for power, g in d["items"])
        votes[claim] = {"weight": weight, "supporters": d["supporters"], "evidence": d["evidence"]}
        total += weight
    ranked = sorted(votes.items(), key=lambda kv: (-kv[1]["weight"], str(kv[0])))
    consensus_claim, consensus_data = ranked[0]
    share = consensus_data["weight"] / total if total else 0.0
    disagreement = [{"claim": c, "weight_share": round(d["weight"], 4), "supporters": d["supporters"],
                     "evidence": d["evidence"]}
                    for c, d in ranked[1:]]
    contested = [p.get("proposal_id") for p in proposals if p.get("contested")]
    all_groups = []
    for p in proposals:
        all_groups.append((correlations or {}).get(p.get("proposal_id"),
                          p.get("correlation_group") or p.get("model") or p.get("proposal_id")))
    independence_factor = 1.0 / (1.0 + 0.25 * max(0, len(proposals) - len(set(all_groups))))
    evidence_counts = Counter(p.get("evidence_ref") for p in proposals if p.get("evidence_ref"))
    collusion_flags = [{"evidence_ref": ref, "count": n} for ref, n in evidence_counts.items() if n > 1]
    calibrated = round(share * independence_factor, 4)
    return {
        "consensus": consensus_claim, "weighted_share": round(share, 4),
        "confidence": round(share, 4), "calibrated_confidence": calibrated,
        "confidence_inflation_flag": calibrated < round(share, 4),
        "quorum_met": share >= quorum,
        "votes": {str(k): {"weight": round(v["weight"], 4), "supporters": v["supporters"]}
                  for k, v in votes.items()},
        "disagreement_preserved": disagreement, "contested_preserved": contested,
        "collusion_flags": collusion_flags,
        "correlation_discount_applied": bool(correlations) or any(p.get("correlation_group") or p.get("model") for p in proposals),
        "independence_factor": round(independence_factor, 4),
        "escalation_required": bool(collusion_flags or disagreement or calibrated < 0.6),
        "escalation_reason": ("collusion_or_shared_evidence" if collusion_flags else
                              "disagreement_preserved" if disagreement else
                              "low_calibrated_confidence" if calibrated < 0.6 else None),
        "consensus_is_proof": False, "requires_independent_review": True,
        "synthesis": "consensus=%s (share=%.2f); minority views preserved=%d" % (consensus_claim, share, len(disagreement)),
    }


def reasoning_benchmark() -> dict:
    """Small deterministic fixture: compare individual accuracy to collective synthesis."""
    questions = [
        {"topic": "q1", "correct": "A", "individuals": [("agent1", "A"), ("agent2", "A"), ("agent3", "B")]},
        {"topic": "q2", "correct": "C", "individuals": [("agent1", "C"), ("agent2", "D"), ("agent3", "C")]},
        {"topic": "q3", "correct": "B", "individuals": [("agent1", "A"), ("agent2", "B"), ("agent3", "B")]},
    ]
    ind_correct, total_votes = 0, 0
    coll_correct = 0
    for q in questions:
        proposals = []
        for i, (agent, ans) in enumerate(q["individuals"]):
            proposals.append({"proposal_id": "%s-%s" % (q["topic"], agent), "claim": ans,
                              "evidence_ref": "fixture-%s" % agent, "evidence_score": 0.6})
            if ans == q["correct"]:
                ind_correct += 1
            total_votes += 1
        result = collective_reason(proposals, quorum=0.5)
        if result["consensus"] == q["correct"]:
            coll_correct += 1
    return {"schema": "hive.collective-reasoning-benchmark/v1", "questions": len(questions),
            "individual_accuracy": round(ind_correct / total_votes, 4) if total_votes else 0.0,
            "collective_accuracy": round(coll_correct / len(questions), 4),
            "method": "deterministic fixture (majority-style weighted synthesis)",
            "fixture_only": True, "external_validation_required": True,
            "boundary": "mechanism check only; not evidence of general collective superiority",
            "consensus_is_proof": False}


def collective_status() -> dict:
    return {
        "schema": "hive.collective/v1",
        "layers": COLLECTIVE_LAYERS,
        "authority_boundary": "Agent-Bridge executes; Agent-Bridge Comm communicates; Genesis owns native models; Hive Mind coordinates.",
        "mechanisms": {
            "agent_organisation": ["identities", "specialist_roles", "dynamic_teams", "hierarchy", "peer_discovery", "replacement_ready"],
            "task_management": ["decomposition", "dependencies", "priority_scheduling", "workload_balancing", "checkpoints"],
            "collective_reasoning": ["independent_proposals", "critique", "evidence_comparison", "contradiction_detection",
                                    "weighted_consensus", "disagreement_preservation", "confidence", "synthesis"],
            "collective_memory": ["working", "episodic", "semantic", "procedural", "collective", "versioning",
                                  "correction", "retention", "permission_sharing"],
        },
        "reasoning_benchmark": reasoning_benchmark(),
        "consensus_is_proof": False,
    }
