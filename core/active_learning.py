"""Active engineering learning: lesson retrieval, matching and application evidence."""
from __future__ import annotations
import re
from .results_registry import ResultsRegistry, ResultsRegistryError
_STOP = {"the","and","for","with","from","that","this","must","into","when","are","not","all","any","use","using","change","changes"}
def _terms(text):
    return {t for t in re.findall(r"[a-z0-9]+", str(text).lower()) if len(t) >= 4 and t not in _STOP}
def find_lessons(registry, text="", *, component_id=None, limit=10, min_score=0):
    lessons = registry.lessons(limit=None) if hasattr(registry, "lessons") else registry
    query = _terms(text)
    scored = []
    conf = {"confirmed": 4, "high": 3, "medium": 2, "low": 1, "unverified": 0}
    ver = {"independently_accepted": 4, "remotely_verified": 3, "locally_verified": 2, "reported": 1, "unknown": 0}
    for lesson in lessons:
        hay = " ".join(str(lesson.get(k, "")) for k in ("title","context","outcome","cause","correction","retest","applicability"))
        overlap = sorted(query & _terms(hay))
        component_hit = bool(component_id and component_id.lower() in hay.lower())
        if component_hit: overlap.append(component_id.lower())
        if (query or component_id) and not overlap: continue
        elif not query and not component_id: pass
        score = len(set(overlap)) * 10 + conf.get(lesson.get("confidence", ""), 0) + ver.get(lesson.get("verification", ""), 0)
        if score >= min_score:
            scored.append((score, lesson, sorted(set(overlap))))
    scored.sort(key=lambda x: (-x[0], x[1].get("lesson_id", "")))
    return [{"lesson": l, "score": s, "matched_terms": m} for s, l, m in scored[:limit]]
def qualification_requirements(lesson):
    text = " ".join(str(lesson.get(k, "")) for k in ("correction","retest","applicability")).lower()
    reqs = ["apply documented corrective pattern", "record qualification evidence", "preserve original failure history"]
    if any(w in text for w in ("windows","cross-platform","operating system","resource","close")):
        reqs += ["test resource cleanup on every supported OS", "close connections/files in finally"]
    if any(w in text for w in ("dependency","interface","consumer","integration","contract")):
        reqs += ["identify dependent consumers", "qualify every dependent interface and fixture"]
    return sorted(set(reqs))
def record_application(registry, *, lesson_id, project_id, repository, component_id, outcome, verification,
                       expected, actual, evidence, commit_sha=None, workflow_id=None, timestamp=None, attempt_id=None):
    if not any(l["lesson_id"] == lesson_id for l in registry.lessons(limit=None)):
        raise ResultsRegistryError("unknown lesson_id")
    if outcome not in {"PASS","FAIL","PARTIAL","BLOCKED","REGRESSION","INCONCLUSIVE","PENDING"}:
        raise ResultsRegistryError("invalid application outcome")
    if not isinstance(evidence, dict) or not evidence:
        raise ResultsRegistryError("application evidence required")
    if verification == "remotely_verified" and not (commit_sha or workflow_id or any(k in evidence for k in ("workflow_id","html_url","url","job_id","artifact"))):
        raise ResultsRegistryError("remote verification requires remote evidence binding")
    if verification == "independently_accepted" and not any(k in evidence for k in ("reviewer","acceptor","acceptance_id")):
        raise ResultsRegistryError("independent acceptance requires reviewer evidence")
    import secrets
    aid = attempt_id or "ATT-" + secrets.token_hex(8)
    ev = dict(evidence); ev["attempt_id"] = aid
    return registry.record(project_id=project_id, repository=repository, outcome=outcome,
        expected=expected, actual=actual, environment={"lesson_id": lesson_id, "component_id": component_id, "attempt_id": aid},
        evidence=ev, verification=verification, source="active_learning", component_id=component_id,
        commit_sha=commit_sha, workflow_id=workflow_id, timestamp=timestamp, lesson_id=lesson_id)
def lesson_effectiveness(registry, lesson_id):
    rows = registry.query(limit=None)
    apps = [r for r in rows if r.get("lesson_id") == lesson_id and r.get("source") == "active_learning"]
    counts = {}
    for r in apps: counts[r["outcome"]] = counts.get(r["outcome"], 0) + 1
    resolved = [r for r in apps if r.get("outcome") not in ("PENDING","BLOCKED","INCONCLUSIVE")]
    return {"lesson_id": lesson_id, "applications": len(apps), "outcomes": counts,
            "resolved_applications": len(resolved),
            "success_rate": ((counts.get("PASS", 0) / len(resolved)) if resolved else None),
            "remotely_verified": any(r.get("verification") == "remotely_verified" for r in apps),
            "independently_accepted": any(r.get("verification") == "independently_accepted" for r in apps)}
