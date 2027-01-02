"""Authoritative active-project and absorbed-project identity registry."""
from __future__ import annotations
import json
ACTIVE_PROJECTS = {
    "agent-bridge": "jayprophit/Agent-Bridge",
    "agent-bridge-comm": "jayprophit/agent-bridge-comm",
    "hive-mind": "jayprophit/hive-mind",
    "aetherius-one": "jayprophit/Aetherius_One",
    "ergynth": "jayprophit/Ergynth",
    "genesis": "jayprophit/Genesis",
    "aetherius-os": "jayprophit/Aetherius-OS",
    "mat": "jayprophit/Materials-Atlas-Table-Codex---MAT",
    "financial-ai-system": "jayprophit/financial-system-build",
    "ai-supply-chain": "jayprophit/ai-supply-chain",
    "passive-incomes": "jayprophit/passive-incomes",
    "3d-blockchain": "jayprophit/3D-Blockchain",
}
ABSORBED_PROJECTS = {
    "genesis-model": {"parent": "genesis", "status": "absorbed", "aliases": ["genesis model", "genesis-model", "genesis_model"]},
    "pi-agent": {"parent": "aetherius-one", "status": "absorbed", "aliases": ["pi-agent", "pi agent", "pi_agent"]},
    "ide-workspace": {"parent": "aetherius-one", "status": "predecessor", "aliases": ["ide-workspace", "ide workspace", "ide_workspace"]},
}
UNVERIFIED_ALIASES = {"ai-chat-conversation": {"candidate_parent": "aetherius-one", "candidate_project": "pi-agent", "status": "unverified"}}
REGISTRY_VERSION = 1
class PortfolioIdentityError(ValueError): pass
def _norm(value):
    if not isinstance(value, str) or not value.strip(): raise PortfolioIdentityError("project identifier required")
    return value.strip().lower().replace("_", "-").replace(" ", "-")
def canonical_project(value):
    key = _norm(value)
    if key in ACTIVE_PROJECTS: return key
    for alias in ABSORBED_PROJECTS:
        if key == alias or key in [_norm(x) for x in ABSORBED_PROJECTS[alias]["aliases"]]:
            return ABSORBED_PROJECTS[alias]["parent"]
    raise PortfolioIdentityError("unknown project: %s" % value)
def reconcile_identity(value):
    key = _norm(value)
    if key in ACTIVE_PROJECTS:
        return {"input": value, "project": key, "parent": key, "status": "active", "repository": ACTIVE_PROJECTS[key]}
    for alias, info in ABSORBED_PROJECTS.items():
        if key == alias or key in [_norm(x) for x in info["aliases"]]:
            parent = info["parent"]
            return {"input": value, "project": alias, "parent": parent,
                    "status": info["status"], "repository": ACTIVE_PROJECTS[parent]}
    if key in UNVERIFIED_ALIASES:
        info = UNVERIFIED_ALIASES[key]
        return {"input": value, "project": key, "parent": None, "candidate_parent": info["candidate_parent"],
                "candidate_project": info["candidate_project"], "status": "unverified", "repository": None}
    raise PortfolioIdentityError("unknown project: %s" % value)
def canonical_repository(repo):
    if not isinstance(repo, str) or "/" not in repo: raise PortfolioIdentityError("repository path required")
    target = repo.strip().lower()
    for name, path in ACTIVE_PROJECTS.items():
        if path.lower() == target: return name
    raise PortfolioIdentityError("unknown repository: %s" % repo)
def reconcile_repository(repo):
    return reconcile_identity(canonical_repository(repo))
def active_repositories(): return list(ACTIVE_PROJECTS.values())
def coverage_from_results(results):
    present = []
    for row in results:
        if not isinstance(row, dict): continue
        # Collection failures are valid history but do not establish ingestion coverage.
        if row.get("component_id") == "github_actions" and row.get("outcome") == "ERROR":
            evidence = row.get("evidence_json") or row.get("evidence") or {}
            if isinstance(evidence, str):
                try:
                    evidence = json.loads(evidence)
                except ValueError:
                    evidence = {}
            kind = evidence.get("kind") if isinstance(evidence, dict) else None
            if kind == "collection_error":
                continue
            if not kind and ("collection failed" in str(row.get("actual", "")).lower()
                             or "error_type" in str(row.get("evidence_json", ""))):
                continue
        repo = row.get("repository")
        try: present.append(canonical_repository(repo))
        except PortfolioIdentityError: pass
    covered = sorted(set(present) & set(ACTIVE_PROJECTS))
    return {"covered": covered, "count": len(covered), "total": len(ACTIVE_PROJECTS),
            "percent": round(100.0 * len(covered) / len(ACTIVE_PROJECTS), 1),
            "missing": sorted(set(ACTIVE_PROJECTS) - set(covered))}
def active_project_count(): return len(ACTIVE_PROJECTS)
def initial_coverage(repositories):
    present = {repo.lower() for repo in repositories}
    covered = [name for name, repo in ACTIVE_PROJECTS.items() if repo.lower() in present]
    return {"covered": covered, "count": len(covered), "total": len(ACTIVE_PROJECTS),
            "percent": round(100.0 * len(covered) / len(ACTIVE_PROJECTS), 1),
            "missing": sorted(set(ACTIVE_PROJECTS) - set(covered))}
