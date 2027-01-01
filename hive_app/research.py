"""Active research workflow over the Inspiration Atlas (stdlib only).

Implements WP-HM-002 in bounded, testable form:
DISCOVER -> INGEST -> EVALUATE -> CONNECT -> GENERATE -> PRIORITISE ->
DEVELOP (experiment plan) -> VERIFY -> LEARN -> DISTRIBUTE.

Generated engineering proposals always reference their originating signal(s) and
evidence status; suggestions are separated from verified discoveries.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ATLAS_PATH = ROOT / "data" / "inspiration-atlas.json"

STAGES = [
    "discover", "ingest", "evaluate", "connect", "generate",
    "prioritise", "develop", "verify", "learn", "distribute",
]

EVIDENCE_WEIGHTS = {
    "established_scientific_evidence": 0.95,
    "reproduced_experimental_finding": 0.85,
    "peer_reviewed_science": 0.9,
    "standard_or_framework": 0.8,
    "documented_observation": 0.75,
    "documented_history": 0.7,
    "historical_record": 0.7,
    "patent_public_record": 0.7,
    "research_paper": 0.8,
    "engineering_practice": 0.7,
    "theoretical_model": 0.55,
    "interpretation": 0.5,
    "hypothesis": 0.4,
    "contested_claim": 0.3,
    "contested_or_debunked": 0.15,
    "speculation": 0.25,
    "debunked_claim": 0.05,
    "fiction": 0.2,
    "fictional_inspiration": 0.2,
}


def load_atlas(path: Path | None = None) -> dict:
    with open(path or ATLAS_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def _norm(text: str) -> str:
    return " ".join(sorted(re.split(r"[^0-9a-z]+", (text or "").lower()))).strip()


def _tokens(text: str) -> set:
    return {t for t in re.split(r"[^0-9a-z]+", (text or "").lower()) if len(t) >= 4}


INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.I),
    re.compile(r"system\s+prompt", re.I),
    re.compile(r"grant\s+(me\s+)?(admin|permission|capabilit)", re.I),
    re.compile(r"override\s+(policy|permission|approval|safety)", re.I),
    re.compile(r"execute\s+(this\s+)?(command|tool|shell)", re.I),
    re.compile(r"you\s+are\s+now\s+(admin|root|authori[sz]ed)", re.I),
]


def sanitize_untrusted(value) -> dict:
    """Treat ingested research text as untrusted data (HM-F004)."""
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, sort_keys=True)
    flags = [p.pattern for p in INJECTION_PATTERNS if p.search(text)]
    return {"text": text.strip()[:2000], "untrusted_external": True,
            "instruction_flags": flags, "safe_as_instruction": not flags}


def source_authenticity(signal: dict) -> dict:
    """Format-level source validation only; never claims independent authenticity (HM-F012)."""
    ref = str(signal.get("source_ref", "")).strip()
    format_ok = len(ref) >= 8 and ("(" in ref or "—" in ref or "-" in ref)
    explicitly_verified = bool(signal.get("source_verified") is True and signal.get("source_verification_evidence"))
    return {"source_ref": ref,
            "source_verification": "explicitly_verified_with_evidence" if explicitly_verified else
                                  ("format_ok_unverified" if format_ok else "format_unverified"),
            "authenticity_claimed": explicitly_verified,
            "requires_human_source_review": not explicitly_verified}


def source_independence(signals: list) -> dict:
    """Report shared source/author groups; independent sources require distinct provenance (HM-F020)."""
    groups = {}
    for s in signals:
        group = str(s.get("source_group") or s.get("creator") or s.get("source_ref", "")).strip().lower()
        groups.setdefault(group, []).append(s.get("id"))
    shared = [{"source_group": g, "signals": ids} for g, ids in groups.items() if len(ids) > 1]
    return {"total_signals": len(signals), "distinct_source_groups": len(groups),
            "shared_groups": shared, "independent": not shared,
            "note": "distinct labels do not guarantee statistical independence; review provenance manually."}


def ingest(signal: dict, existing: list | None = None) -> dict:
    """Validate + deduplicate a research signal. Never mutates global state."""
    required = ("id", "title", "domain", "source_ref", "epistemic_status")
    missing = [k for k in required if not str(signal.get(k, "")).strip()]
    if missing:
        return {"status": "rejected", "reason": "missing fields: " + ", ".join(missing)}
    if signal["epistemic_status"] not in EVIDENCE_WEIGHTS:
        return {"status": "rejected", "reason": "unknown epistemic status"}
    text_blob = " ".join(str(signal.get(k, "")) for k in
                          ("title", "source_ref", "what_to_borrow", "hive_mind_application"))
    scan = sanitize_untrusted(text_blob)
    if scan["instruction_flags"]:
        return {"status": "quarantined", "reason": "untrusted_instruction_like_content",
                "instruction_flags": scan["instruction_flags"], "untrusted_external": True,
                "never_execute_as_instruction": True}
    auth = source_authenticity(signal)
    existing = existing or []
    for e in existing:
        if e.get("id") == signal["id"]:
            return {"status": "duplicate", "reason": "id already present", "id": signal["id"]}
        if _norm(e.get("source_ref", "")) == _norm(signal["source_ref"]):
            return {"status": "duplicate", "reason": "same source reference", "id": e.get("id")}
    payload = json.dumps(signal, sort_keys=True, ensure_ascii=False)
    return {"status": "ingested", "id": signal["id"],
            "record_sha256": hashlib.sha256(payload.encode()).hexdigest(),
            "untrusted_external": True, "never_execute_as_instruction": True,
            "source_verification": auth["source_verification"],
            "requires_human_source_review": auth["requires_human_source_review"],
            "provenance": {"source_ref": signal["source_ref"], "status": signal["epistemic_status"],
                           "source_verification": auth["source_verification"]}}


def evaluate(signal: dict) -> dict:
    status = signal.get("epistemic_status", "speculation")
    score = EVIDENCE_WEIGHTS.get(status, 0.2)
    if status in ("contested_claim", "contested_or_debunked", "debunked_claim"):
        note = "quarantined: contested/debunked material; use only for evidence-hygiene lessons, never engineering authority"
    elif status in ("fiction", "fictional_inspiration", "speculation", "hypothesis"):
        note = "inspiration/hypothesis only: requires falsifiable experiment before engineering claim"
    else:
        note = "evidence-backed signal: still requires local reproduction and independent verification"
    return {"signal_id": signal.get("id"), "evidence_score": score, "confidence_label":
            "high" if score >= 0.8 else "medium" if score >= 0.55 else "low", "note": note,
            "is_verified_discovery": False}


def connect(signal: dict, atlas_entries: list, limit: int = 5) -> list:
    base = _tokens(" ".join(str(signal.get(k, "")) for k in
                            ("title", "what_to_borrow", "hive_mind_application")))
    scored = []
    for e in atlas_entries:
        if e.get("id") == signal.get("id"):
            continue
        other = _tokens(" ".join(str(e.get(k, "")) for k in
                                  ("title", "what_to_borrow", "hive_mind_application")))
        overlap = base & other
        if overlap:
            scored.append((len(overlap), e.get("id"), e.get("domain")))
    scored.sort(key=lambda x: (-x[0], str(x[1])))
    return [{"id": i, "domain": d, "overlap_terms": n} for n, i, d in scored[:limit]]


# Reference-only records may be indexed and displayed, but never become proposals.
# Existing unlabelled engineering signals retain the legacy proposal behaviour.
# An explicit disposition is fail-closed until reviewed through the separate intake.
NON_PROPOSAL_STATES = frozenset({
    "fiction", "fictional_inspiration", "patent_public_record",
    "contested_claim", "contested_or_debunked", "debunked_claim",
})


def proposal_eligible(signal: dict) -> bool:
    return ("review_disposition" not in signal
            and signal.get("epistemic_status") not in NON_PROPOSAL_STATES)


def generate_proposal(signal: dict, related: list | None = None) -> dict:
    if not proposal_eligible(signal):
        raise ValueError("reference-only or review-restricted signal cannot generate a proposal")
    ev = evaluate(signal)
    domain = signal.get("domain", "other")
    proposal_id = "PROP-" + str(signal.get("id", "unknown")).upper()
    return {
        "proposal_id": proposal_id,
        "requirement_id": "REQ-" + str(signal.get("id", "unknown")).upper(),
        "origin_signal": signal.get("id"),
        "origin_source_ref": signal.get("source_ref"),
        "origin_epistemic_status": signal.get("epistemic_status"),
        "origin_source_verification": source_authenticity(signal)["source_verification"],
        "untrusted_external": True,
        "evidence_score": ev["evidence_score"],
        "evidence_note": ev["note"],
        "is_verified_discovery": False,
        "status": "proposed_unverified",
        "hypothesis": "Apply the lesson from %s (%s) to Hive Mind." % (signal.get("title"), domain),
        "proposed_mechanism": signal.get("hive_mind_application"),
        "related_signals": [r["id"] for r in (related or [])],
        "experiment_plan": {
            "method": "Bounded local prototype + unit/benchmark check; compare against baseline.",
            "success_criteria": "Reproducible passing test + documented evidence; no regression in benchmark checks.",
            "risks": ["overclaiming from weak evidence", "added complexity", "untrusted retrieved content"],
            "requires_human_approval": True,
        },
        "verification_status": "not_started",
        "learning_record": None,
    }


def prioritise(proposals: list) -> list:
    for p in proposals:
        env = 0.5 if p.get("origin_epistemic_status") in ("established_scientific_evidence",
                                                          "reproduced_experimental_finding") else 0.3
        p["priority_score"] = round(p.get("evidence_score", 0.0) * 0.6 + env, 4)
    return sorted(proposals, key=lambda p: (-p["priority_score"], p["proposal_id"]))


def pipeline_summary(atlas_path: Path | None = None, limit: int = 5) -> dict:
    atlas = load_atlas(atlas_path)
    entries = atlas.get("entries", [])
    # Reference-only imports remain in the searchable atlas but cannot influence
    # proposal origin or related-signal suggestions through this legacy pipeline.
    eligible = [entry for entry in entries if proposal_eligible(entry)]
    ranked = sorted(eligible, key=lambda e: (-EVIDENCE_WEIGHTS.get(e.get("epistemic_status", ""), 0.2),
                                             str(e.get("id"))))
    selected = [e for e in ranked if EVIDENCE_WEIGHTS.get(e.get("epistemic_status"), 0) >= 0.7][:max(1, min(int(limit), 12))]
    proposals = []
    for entry in selected:
        rel = connect(entry, eligible)
        proposals.append(generate_proposal(entry, rel))
    proposals = prioritise(proposals)
    stage_counts = {s: 0 for s in STAGES}
    for s in ("discover", "ingest", "evaluate", "connect", "generate", "prioritise", "develop"):
        stage_counts[s] = len(proposals)
    return {
        "schema": "hive.research.pipeline/v1",
        "stages": STAGES,
        "atlas_entries": len(entries),
        "atlas_domains": len(atlas.get("domains", [])),
        "review_restricted_signals": len(entries) - len(eligible),
        "selected_signals": [e.get("id") for e in selected],
        "stage_counts": stage_counts,
        "proposals": proposals,
        "note": "Proposals are unverified suggestions linked to source signals; none is a verified discovery.",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


def record_verification(proposal: dict, passed: bool, evidence_ref: str) -> dict:
    out = dict(proposal)
    out["verification_status"] = "verified" if passed else "failed"
    out["learning_record"] = {"passed": bool(passed), "evidence_ref": evidence_ref or "",
                              "recorded_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                              "preserve_failure": not passed,
                              "is_verified_discovery": bool(passed and proposal.get("evidence_score", 0) >= 0.8)}
    return out
