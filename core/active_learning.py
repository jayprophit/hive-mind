"""Active engineering learning: lesson retrieval, matching and application evidence."""
from __future__ import annotations
import re, hashlib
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
def _json_field(row, key):
    import json
    v = row.get(key)
    if isinstance(v, str):
        try: return json.loads(v)
        except Exception: return {}
    return v or {}

def qualification_requirements_v2(lesson):
    reqs = qualification_requirements(lesson)
    out = []
    for i, text in enumerate(reqs):
        cat = "general"
        if "cleanup" in text or "operating system" in text or "close " in text: cat = "cross_platform"
        elif "dependency" in text or "consumer" in text or "interface" in text: cat = "dependency_interface"
        elif "evidence" in text or "history" in text: cat = "evidence_preservation"
        out.append({"id": f"REQ-{i+1:02d}", "category": cat, "text": text, "mandatory": True, "qualification": "exact-source execution"})
    return {"schema": "hive.lesson.requirements/v1", "version": 1, "lesson_id": lesson.get("lesson_id"), "requirements": out}

def record_application(registry, *, lesson_id, project_id, repository, component_id, outcome, verification,
                       expected, actual, evidence, commit_sha=None, workflow_id=None, timestamp=None, attempt_id=None):
    if not any(l["lesson_id"] == lesson_id for l in registry.lessons(limit=None)):
        raise ResultsRegistryError("unknown lesson_id")
    if outcome not in {"PASS","FAIL","PARTIAL","BLOCKED","REGRESSION","INCONCLUSIVE","PENDING"}:
        raise ResultsRegistryError("invalid application outcome")
    if not isinstance(evidence, dict) or not evidence:
        raise ResultsRegistryError("application evidence required")
    if verification == "remotely_verified":
        digest = str(evidence.get("remote_sha256", ""))
        url = str(evidence.get("retrieval_url", ""))
        if not (commit_sha and re.fullmatch(r"[0-9a-f]{40}", str(commit_sha)) and re.fullmatch(r"[0-9a-f]{64}", digest) and url.startswith("https://")):
            raise ResultsRegistryError("remote verification requires commit, retrieved digest and HTTPS retrieval URL")
    if verification == "independently_accepted":
        rec = evidence.get("acceptance_record")
        if not (isinstance(rec, dict) and rec.get("record_id") and rec.get("reviewer_id") and re.fullmatch(r"[0-9a-f]{64}", str(rec.get("evidence_sha256", ""))) and isinstance(rec.get("authorised"), bool)):
            raise ResultsRegistryError("independent acceptance requires authorised structured acceptance record")
        if rec.get("authorised") is not True:
            raise ResultsRegistryError("acceptance record is not authorised")
    import secrets
    aid = attempt_id or "ATT-" + secrets.token_hex(8)
    if not re.fullmatch(r"ATT-[A-Za-z0-9._:-]{1,64}", str(aid)):
        raise ResultsRegistryError("invalid attempt_id")
    for prior in registry.query(limit=None):
        if (prior.get("lesson_id") == lesson_id and _json_field(prior, "environment_json").get("attempt_id") == aid):
            raise ResultsRegistryError("duplicate attempt_id for lesson")
    ev = dict(evidence); ev["attempt_id"] = aid
    return registry.record(project_id=project_id, repository=repository, outcome=outcome,
        expected=expected, actual=actual, environment={"lesson_id": lesson_id, "component_id": component_id, "attempt_id": aid},
        evidence=ev, verification=verification, source="active_learning", component_id=component_id,
        commit_sha=commit_sha, workflow_id=workflow_id, timestamp=timestamp, lesson_id=lesson_id)
def lesson_effectiveness(registry, lesson_id, *, commit_sha=None, component_id=None, project_id=None):
    rows = registry.query(project_id=project_id, limit=None, reconciled=True)
    apps = []; excluded_fixture = 0
    for r in rows:
        if r.get("lesson_id") != lesson_id or r.get("source") != "active_learning": continue
        if _json_field(r, "evidence_json").get("fixture") is True:
            excluded_fixture += 1; continue
        if commit_sha and r.get("commit_sha") != commit_sha: continue
        if component_id and r.get("component_id") != component_id: continue
        apps.append(r)
    # one observation per attempt: latest observation wins
    by_attempt = {}
    for r in apps: by_attempt[_json_field(r, "environment_json").get("attempt_id") or r.get("result_id")] = r
    apps = list(by_attempt.values())
    counts = {}
    for r in apps: counts[r["outcome"]] = counts.get(r["outcome"], 0) + 1
    resolved = [r for r in apps if r.get("outcome") not in ("PENDING","BLOCKED","INCONCLUSIVE")]
    by_c = {}; by_sha = {}
    for r in apps:
        c = r.get("component_id") or "unknown"; by_c[c] = by_c.get(c, 0) + 1
        sha = r.get("commit_sha") or "unbound"; by_sha[sha] = by_sha.get(sha, 0) + 1
    return {"lesson_id": lesson_id, "applications": len(apps), "outcomes": counts,
            "resolved_applications": len(resolved),
            "success_rate": ((counts.get("PASS", 0) / len(resolved)) if resolved else None),
            "remotely_verified": any(r.get("verification") == "remotely_verified" for r in apps),
            "independently_accepted": any(r.get("verification") == "independently_accepted" for r in apps),
            "fixture_observations_excluded": excluded_fixture,
            "by_component": by_c, "by_commit": by_sha}
