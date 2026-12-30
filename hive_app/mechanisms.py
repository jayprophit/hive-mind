"""Selectable collective-intelligence mechanisms (bounded, deterministic tests).

Implemented mechanisms are small, testable foundations; they are benchmarked as
mechanism checks, not presented as proven general collective intelligence.
"""
from __future__ import annotations

import hashlib
import math
import random

from . import collective


def mixture_of_experts(task: dict, experts: list) -> dict:
    need = set(task.get("capabilities", []))
    scored = []
    for e in experts:
        overlap = need & set(e.get("capabilities", []))
        if overlap:
            scored.append((len(overlap), float(e.get("quality", 0.5)), e.get("id")))
    scored.sort(key=lambda x: (-x[0], -x[1], str(x[2])))
    chosen = [{"expert": i, "match": n, "quality": q} for n, q, i in scored[:int(task.get("top_k", 2))]]
    return {"mechanism": "mixture_of_experts", "routed_to": chosen, "unrouted": not chosen}


def mixture_of_agents(responses: list, correlations: dict | None = None) -> dict:
    proposals = []
    for i, r in enumerate(responses):
        proposals.append({"proposal_id": r.get("id", "agent-%d" % i), "claim": r.get("claim"),
                          "evidence_score": r.get("evidence_score", 0.5),
                          "evidence_ref": r.get("evidence_ref", ""),
                          "model": r.get("model", "unknown")})
    result = collective.collective_reason(proposals, correlations=correlations)
    result["mechanism"] = "mixture_of_agents"
    return result


class Blackboard:
    """Shared workspace with attributions and resolution state."""

    def __init__(self):
        self.posts: list = []

    def post(self, author: str, content, kind: str = "note", evidence_ref: str = "") -> dict:
        post = {"seq": len(self.posts) + 1, "author": str(author), "content": content,
                "kind": kind, "evidence_ref": evidence_ref, "untrusted_external": True,
                "resolved": False, "never_executes_instructions": True}
        self.posts.append(post)
        return dict(post)

    def resolve(self, seq: int, resolution: str) -> dict:
        for p in self.posts:
            if p["seq"] == seq:
                p["resolved"] = True
                p["resolution"] = resolution
                return dict(p)
        raise KeyError(seq)

    def snapshot(self) -> dict:
        return {"mechanism": "blackboard", "posts": [dict(p) for p in self.posts]}


def multi_agent_debate(topic: str, proposals: list, rounds: int = 1) -> dict:
    history = []
    current = [dict(p) for p in proposals]
    for r in range(max(1, int(rounds))):
        crit = [collective.critique(p) for p in current]
        history.append({"round": r + 1, "topic": topic, "critiques": crit})
        # penalise proposals with critique flags for next round weighting
        for p, c in zip(current, crit):
            if not c["acceptable"]:
                p["evidence_score"] = max(0.0, float(p.get("evidence_score", 0.5)) * 0.8)
    result = collective.collective_reason(current)
    return {"mechanism": "multi_agent_debate", "topic": topic, "rounds": history,
            "synthesis": result, "consensus_is_proof": False}


def ant_colony_route(graph: dict, start: str, goal: str, iterations: int = 12, seed: int = 7) -> dict:
    """Deterministic ACO-style routing over a small weighted graph."""
    rng = random.Random(seed)
    edges = []
    for a, nbrs in graph.items():
        for b, w in nbrs.items():
            edges.append([a, b, float(w), 1.0])  # pheromone
    def neighbors(node):
        return [e for e in edges if e[0] == node]
    best = None
    for _ in range(max(1, int(iterations))):
        choices = []
        for e in neighbors(start):
            # simple greedy-pheromone walk toward goal
            path, node, visited, cost = [start], e[1], {start}, e[2]
            visited.add(node); path.append(node)
            while node != goal and len(path) < len(graph) + 2:
                opts = [x for x in neighbors(node) if x[1] not in visited]
                if not opts:
                    break
                nxt = max(opts, key=lambda x: (x[3] / max(x[2], 0.001), -x[2], x[1]))
                node = nxt[1]; visited.add(node); path.append(node); cost += nxt[2]
            if node == goal:
                choices.append((cost, path))
        if not choices:
            break
        choices.sort(key=lambda x: (x[0], x[1]))
        cost, path = choices[0]
        if best is None or cost < best[0]:
            best = (cost, path)
        if best:
            for e in edges:
                if len(best[1]) > 1 and any(best[1][i] == e[0] and best[1][i + 1] == e[1] for i in range(len(best[1]) - 1)):
                    e[3] += 1.0 / max(best[0], 0.001)
    if best is None:
        return {"mechanism": "ant_colony_routing", "found": False, "path": [], "cost": None}
    return {"mechanism": "ant_colony_routing", "found": True, "path": best[1], "cost": round(best[0], 4)}


def evolutionary_search(population: list, fitness, generations: int = 10, seed: int = 3) -> dict:
    """Simple deterministic evolutionary optimisation over integer genomes."""
    rng = random.Random(seed)
    pop = [list(p) for p in population]
    history = []
    for g in range(max(1, int(generations))):
        scored = sorted(((float(fitness(p)), p) for p in pop), key=lambda x: (-x[0], x[1]))
        history.append({"generation": g, "best": scored[0][0]})
        elite = [p for _s, p in scored[:max(1, len(pop) // 3)]]
        pop = [list(p) for p in elite]
        while len(pop) < len(population):
            a = rng.choice(elite)
            child = [max(0, min(9, x + rng.choice((-1, 0, 0, 1)))) for x in a]
            pop.append(child)
    final = max(pop, key=lambda p: (fitness(p), [-x for x in p]))
    return {"mechanism": "evolutionary_search", "best": final, "fitness": float(fitness(final)),
            "history": history, "seeded": seed}


def bayesian_update(prior: float, sensitivity: float, false_positive: float, observed: bool) -> float:
    prior = max(1e-9, min(1 - 1e-9, float(prior)))
    if observed:
        num = sensitivity * prior
        den = num + false_positive * (1 - prior)
    else:
        num = (1 - sensitivity) * prior
        den = num + (1 - false_positive) * (1 - prior)
    return round(num / den, 6)


def model_diversity(models: list) -> dict:
    """Distinguish declared distinct model names from likely-independent lineages (HM-F025)."""
    groups = {}
    for m in models:
        key = str(m.get("weights_hash") or m.get("family") or m.get("provider") or m.get("id") or "unknown")
        groups.setdefault(key, []).append(m.get("id"))
    shared = [{"lineage_key": k, "models": ids} for k, ids in groups.items() if len(ids) > 1]
    return {"declared_models": len(models), "independent_lineages": len(groups),
            "shared_lineage_groups": shared, "genuine_diversity_warning": bool(shared),
            "note": "declared names/providers are not proof of independent training or error distributions"}


def expected_calibration_error(predictions: list, bins: int = 10) -> dict:
    """Expected Calibration Error from (confidence, correct_bool) pairs (HM-F026)."""
    if not predictions:
        return {"ece": None, "bins": []}
    n = len(predictions)
    buckets = [[] for _ in range(max(1, int(bins)))]
    for conf, correct in predictions:
        c = max(0.0, min(1.0, float(conf)))
        idx = min(len(buckets) - 1, int(c * len(buckets)))
        buckets[idx].append((c, 1.0 if correct else 0.0))
    rows, ece = [], 0.0
    for i, b in enumerate(buckets):
        if not b:
            continue
        avg_conf = sum(x[0] for x in b) / len(b)
        avg_acc = sum(x[1] for x in b) / len(b)
        weight = len(b) / n
        ece += weight * abs(avg_acc - avg_conf)
        rows.append({"bin": i, "count": len(b), "avg_confidence": round(avg_conf, 4),
                     "accuracy": round(avg_acc, 4)})
    return {"ece": round(ece, 4), "n": n, "bins": rows}


def provider_failover(providers: list, unhealthy=None) -> dict:
    """Ordered provider failover preserving provider independence metadata (HM-F033)."""
    unhealthy = {str(x) for x in (unhealthy or [])}
    ordered = [p for p in providers if str(p.get("id")) not in unhealthy and p.get("healthy", True)]
    ordered.sort(key=lambda p: (-float(p.get("quality", 0.5)), float(p.get("cost", 0.0)), str(p.get("id"))))
    return {"selected": ordered[0].get("id") if ordered else None,
            "failover_chain": [p.get("id") for p in ordered],
            "unavailable": sorted(unhealthy), "all_unavailable": not ordered}


def mechanism_catalog() -> dict:
    return {
        "schema": "hive.mechanisms/v1",
        "implemented": {
            "mixture_of_experts": "capability routing",
            "mixture_of_agents": "evidence-weighted synthesis with correlation discount",
            "blackboard": "attributed shared workspace (untrusted content, no execution)",
            "multi_agent_debate": "critique rounds + synthesis preserving disagreement",
            "ant_colony_routing": "deterministic pheromone routing",
            "evolutionary_search": "seeded evolutionary optimisation",
            "bayesian_update": "uncertainty update from evidence",
            "collective_reasoning": "independent proposals, consensus not proof",
        },
        "catalogued_not_implemented": [
            "swarm intelligence", "genetic programming", "particle swarm optimisation",
            "artificial bee colony", "artificial immune systems", "cellular automata",
            "market-based coordination", "neuro-symbolic reasoning", "causal reasoning",
            "Monte Carlo tree search", "active learning", "continual learning",
            "meta-learning", "reservoir computing", "neuromorphic computing",
            "federated learning", "ensemble learning", "independent verification agent",
        ],
        "note": "Selective bounded mechanisms only; each requires benchmark and independent review before claims.",
    }
