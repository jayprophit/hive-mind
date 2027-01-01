"""End-to-end authorised change preparation and verified publication recording."""
from __future__ import annotations
from .active_learning import find_lessons, qualification_requirements_v2, record_application, lesson_effectiveness
from .portfolio_registry import canonical_project, canonical_repository, coverage_from_results, PortfolioIdentityError
from .publication_integrity import sha256_bytes, verify_bytes, verify_remote_source, PublicationIntegrityError
from .results_registry import ResultsRegistryError

def prepare_change(registry, project_id, text, *, component_id=None, limit=5):
    try: canonical = canonical_project(project_id)
    except PortfolioIdentityError as exc: raise ResultsRegistryError(str(exc)) from exc
    matches = find_lessons(registry, text, component_id=component_id, limit=limit)
    return {"schema": "hive.change-preparation/v1", "project_id": canonical,
            "lessons": [{"lesson": m["lesson"], "score": m["score"], "matched_terms": m["matched_terms"],
                         "requirements": qualification_requirements_v2(m["lesson"])} for m in matches]}

def record_verified_publication(registry, *, project_id, repository, component_id, lesson_id,
                                commit_sha, path, local_bytes, remote_bytes, retrieval_url,
                                workflow_id=None, attempt_id=None):
    try:
        canonical = canonical_project(project_id); canonical_repo = canonical_repository(repository)
    except PortfolioIdentityError as exc: raise ResultsRegistryError(str(exc)) from exc
    expected = sha256_bytes(bytes(local_bytes))
    verify_remote_source(expected, bytes(remote_bytes), expected_size=len(local_bytes))
    actual = sha256_bytes(bytes(remote_bytes))
    return record_application(
        registry, lesson_id=lesson_id, project_id=canonical, repository=canonical_repo,
        component_id=component_id, outcome="PASS", verification="remotely_verified",
        expected="published source matches locally qualified source",
        actual="retrieved source hash matches local hash",
        evidence={"path": path, "remote_sha256": actual, "local_sha256": expected,
                  "retrieval_url": retrieval_url, "workflow_id": workflow_id},
        commit_sha=commit_sha, workflow_id=workflow_id, attempt_id=attempt_id)

def operational_summary(registry, *, project_id=None, lesson_id=None):
    rows = registry.query(limit=None)
    if project_id:
        try: canonical = canonical_project(project_id)
        except PortfolioIdentityError as exc: raise ResultsRegistryError(str(exc)) from exc
        rows = [r for r in rows if r.get("project_id") == canonical]
    summary = {"schema": "hive.operational-summary/v1", "results": len(rows),
               "coverage": coverage_from_results(rows)}
    if lesson_id:
        summary["lesson_effectiveness"] = lesson_effectiveness(registry, lesson_id)
    return summary
