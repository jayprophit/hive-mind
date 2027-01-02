"""End-to-end authorised change preparation and verified publication recording."""
from __future__ import annotations
from .active_learning import find_lessons, qualification_requirements_v2, record_application, lesson_effectiveness
from .portfolio_registry import ACTIVE_PROJECTS, canonical_project, canonical_repository, coverage_from_results, PortfolioIdentityError
from .publication_integrity import sha256_bytes, verify_remote_source, PublicationIntegrityError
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
    if canonical != canonical_repo:
        raise ResultsRegistryError("repository does not belong to project")
    local, remote = bytes(local_bytes), bytes(remote_bytes)
    expected, actual = sha256_bytes(local), sha256_bytes(remote)

    def persist(outcome, description):
        return record_application(
            registry, lesson_id=lesson_id, project_id=canonical,
            repository=ACTIVE_PROJECTS[canonical], component_id=component_id,
            outcome=outcome, verification="locally_verified",
            expected="supplied publication bytes match local bytes",
            actual=description,
            evidence={"path": path, "remote_sha256": actual, "local_sha256": expected,
                      "remote_size": len(remote), "local_size": len(local),
                      "retrieval_url": retrieval_url, "workflow_id": workflow_id,
                      "provenance": "caller_supplied"},
            commit_sha=commit_sha, workflow_id=workflow_id, attempt_id=attempt_id)

    # A comparison cannot authenticate the origin of caller-supplied bytes.
    try:
        verify_remote_source(expected, remote, expected_size=len(local))
    except PublicationIntegrityError as exc:
        persist("FAIL", str(exc))
        raise
    return persist("PASS", "supplied bytes match")

def operational_summary(registry, *, project_id=None, lesson_id=None):
    rows = registry.query(limit=None, reconciled=True)
    if project_id:
        try: canonical = canonical_project(project_id)
        except PortfolioIdentityError as exc: raise ResultsRegistryError(str(exc)) from exc
        rows = [r for r in rows if r.get("project_id") == canonical]
    summary = {"schema": "hive.operational-summary/v1", "results": len(rows),
               "coverage": coverage_from_results(rows)}
    if lesson_id:
        summary["lesson_effectiveness"] = lesson_effectiveness(
            registry, lesson_id, project_id=canonical if project_id else None)
    return summary
