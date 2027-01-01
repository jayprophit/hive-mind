#!/usr/bin/env python3
"""Build benchmark and 5-star repository-readiness scorecard for Hive Mind.

Stdlib only, cross-platform, no network and no subprocesses required.

    python scripts/benchmark_build.py                 # write docs/BENCHMARK-REPORT.md
    python scripts/benchmark_build.py --json out.json # also write machine-readable results
    python scripts/benchmark_build.py --check         # exit 1 if any criterion fails

The scorecard is an automated repository-readiness rubric over measured local
checks (compile, doctor JSON, bootstrap dry run, federation tests, JSON/evidence
validation, secret scan, knowledge DB + FTS latency, docs and CI configuration).
A 5/5 means every criterion in this rubric passed in this run; it is not an
external security audit or a production-certification claim.
"""
from __future__ import annotations

import argparse
import contextlib
import glob
import importlib.util
import io
import json
import os
import platform
import py_compile
import re
import sqlite3
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "BENCHMARK-REPORT.md"


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def run_script_main(path: Path, argv: list[str]) -> tuple[int, str]:
    """Run a repo script's main() in-process (works where subprocess is blocked)."""
    mod = _load(path, "hm_" + path.stem)
    buf = io.StringIO()
    old = sys.argv
    sys.argv = [str(path)] + argv
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            rc = mod.main()
    finally:
        sys.argv = old
    return (0 if rc is None else int(rc)), buf.getvalue()


def check_scripts_compile() -> tuple[bool, str, float]:
    t0 = time.perf_counter()
    files = sorted((ROOT / "scripts").glob("*.py"))
    for f in files:
        py_compile.compile(str(f), doraise=True)
    ms = (time.perf_counter() - t0) * 1000
    return bool(files), f"{len(files)} scripts compile", ms


def check_doctor() -> tuple[bool, str, float]:
    t0 = time.perf_counter()
    rc, out = run_script_main(ROOT / "scripts" / "doctor.py", ["--json"])
    ms = (time.perf_counter() - t0) * 1000
    start = out.find("{")
    d = json.loads(out[start:]) if start >= 0 else {}
    results = {r.get("name"): r.get("status") for r in d.get("results", [])}
    ok = bool(d.get("platform")) and results.get("platform") == "pass" and results.get("python") == "pass"
    return ok, f"doctor JSON {d.get('summary')} (exit={rc}; missing tools are reported by doctor)", ms


def check_bootstrap_dry_run() -> tuple[bool, str, float]:
    t0 = time.perf_counter()
    rc, out = run_script_main(ROOT / "scripts" / "bootstrap.py", [])
    ms = (time.perf_counter() - t0) * 1000
    ok = rc == 0 and "Dry run complete" in out and "Resolved locations" in out
    return ok, f"bootstrap dry run exit={rc}", ms


def check_federation_tests() -> tuple[bool, str, float]:
    t0 = time.perf_counter()
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    loader = unittest.TestLoader()
    suite = loader.discover(str(ROOT / "federation" / "tests"), pattern="test_*.py")
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=0).run(suite)
    ms = (time.perf_counter() - t0) * 1000
    ran = result.testsRun
    ok = ran >= 4 and result.wasSuccessful() and not result.skipped
    detail = f"{ran} tests, failures={len(result.failures)}, errors={len(result.errors)}"
    return ok, detail, ms


def check_json_files() -> tuple[bool, str, float]:
    t0 = time.perf_counter()
    count = 0
    for p in sorted(ROOT.rglob("*.json")):
        if ".git" in p.parts or "node_modules" in p.parts:
            continue
        json.loads(p.read_text(encoding="utf-8"))
        count += 1
    ms = (time.perf_counter() - t0) * 1000
    return count > 0, f"{count} JSON files parse", ms


def check_rea_evidence() -> tuple[bool, str, float]:
    t0 = time.perf_counter()
    files = sorted(glob.glob(str(ROOT / "evidence" / "rea" / "*.json")))
    for f in files:
        d = json.load(open(f, encoding="utf-8"))
        if d.get("coverage") != 1.0 or d.get("analysed_bytes") != d.get("total_bytes") or not d.get("sha256"):
            return False, f"invalid REA evidence {Path(f).name}", (time.perf_counter() - t0) * 1000
    ms = (time.perf_counter() - t0) * 1000
    return bool(files), f"{len(files)} REA records at 100% byte coverage", ms


def check_required_docs() -> tuple[bool, str, float]:
    t0 = time.perf_counter()
    docs = [
        "README.md", "LICENSE", "AI_ASSISTANCE.md", "DECENTRALISED_DATA_POLICY.md",
        "GOVERNANCE_AND_COMPLIANCE.md", "ONBOARDING_AND_NETWORK_ID.md",
        "docs/TEAM-BRIEF.md", "docs/GAP-ANALYSIS.md", "docs/REQUEST-LEDGER.md",
        "docs/REA-EVIDENCE.md", "docs/LEGAL-REVIEW.md", "docs/TROUBLESHOOTING.md",
        "docs/BENCHMARK-REPORT.md", "docs/FULL-STACK-APP.md", "docs/INSPIRATION-ATLAS.md",
        "docs/FUTURE-PROOFING.md", "docs/COLLECTIVE-INTELLIGENCE.md", "docs/RESEARCH-WORKFLOW.md",
        "docs/CROSS-PLATFORM-QUALIFICATION.md", "TODO_AI_HANDOFF.md", "AGENTS.md",
    ]
    missing = [d for d in docs if not (ROOT / d).is_file() or (ROOT / d).stat().st_size == 0]
    ms = (time.perf_counter() - t0) * 1000
    return not missing, ("all required docs present" if not missing else "missing: " + ", ".join(missing)), ms


def check_knowledge_db() -> tuple[bool, str, float]:
    t0 = time.perf_counter()
    db = ROOT / "data" / "knowledge.db"
    con = sqlite3.connect(str(db))
    try:
        counts = {t: con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
                  for t in ("documents", "chunks", "facts")}
        q0 = time.perf_counter()
        n = con.execute("SELECT count(*) FROM chunks_fts WHERE chunks_fts MATCH 'hive'").fetchone()[0]
        qms = (time.perf_counter() - q0) * 1000
        integrity = con.execute("PRAGMA quick_check").fetchone()[0]
    finally:
        con.close()
    total_ms = (time.perf_counter() - t0) * 1000
    ok = all(v > 0 for v in counts.values()) and integrity == "ok" and qms < 250.0
    detail = f"docs={counts['documents']} chunks={counts['chunks']} facts={counts['facts']} fts_hits={n} fts_ms={qms:.2f}"
    return ok, detail, total_ms


SECRET_PATTERNS = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"ghp_[A-Za-z0-9]{30,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\bsk-[A-Za-z0-9]{24,}"),
]
TEXT_SUFFIXES = {".py", ".md", ".json", ".yaml", ".yml", ".txt", ".sh", ".ps1", ".js", ".ts", ".html", ".cfg", ".ini"}


def check_secret_scan() -> tuple[bool, str, float]:
    t0 = time.perf_counter()
    hits = []
    for p in ROOT.rglob("*"):
        if not p.is_file() or ".git" in p.parts or p.suffix.lower() not in TEXT_SUFFIXES:
            continue
        if p.stat().st_size > 500_000:
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        for pat in SECRET_PATTERNS:
            if pat.search(text):
                hits.append(str(p.relative_to(ROOT)))
                break
    ms = (time.perf_counter() - t0) * 1000
    return not hits, ("no hard-coded credentials detected" if not hits else "possible secrets: " + ", ".join(hits)), ms


def check_stack_config() -> tuple[bool, str, float]:
    t0 = time.perf_counter()
    text = (ROOT / "core" / "stack.yaml").read_text(encoding="utf-8")
    needed = ("schema: stack/v1", "components:", "ports:", "requirements:")
    ok = all(n in text for n in needed) and text.count("- id:") >= 8
    ms = (time.perf_counter() - t0) * 1000
    return ok, f"stack.yaml schema/components present ({text.count('- id:')} components)", ms


def check_module_layout() -> tuple[bool, str, float]:
    t0 = time.perf_counter()
    expected = ["federation", "scripts", "hermes", "opencode", "obsidian-vault", "grafana", "docs", "platforms", "tests"]
    missing = [d for d in expected if not (ROOT / d).is_dir()]
    ms = (time.perf_counter() - t0) * 1000
    return not missing, ("layers present: " + ", ".join(expected) if not missing else "missing: " + ", ".join(missing)), ms


def check_platform_and_ci() -> tuple[bool, str, float]:
    t0 = time.perf_counter()
    plats = all((ROOT / "platforms" / p / "README.md").is_file() for p in ("windows", "macos", "linux"))
    wf = (ROOT / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
    ci_ok = ("ubuntu-latest" in wf and "ubuntu-24.04-arm" in wf
             and "windows-latest" in wf and "runner: macos-15-intel" in wf
             and "runner: macos-15" in wf and "loader.discover" in wf
             and "QUALIFICATION_SUMMARY" in wf and "benchmark_build.py" in wf)
    ms = (time.perf_counter() - t0) * 1000
    ok = plats and ci_ok
    return ok, f"platform docs={plats}, CI matrix+tests+benchmark={ci_ok}", ms


def check_federation_feature_markers() -> tuple[bool, str, float]:
    t0 = time.perf_counter()
    test = (ROOT / "federation" / "tests" / "test_federation.py").read_text(encoding="utf-8")
    needed = ["permission_denied", "duplicate_suppressed", "persistent_state_reload", "offline"]
    ok = all(n in test for n in needed)
    ms = (time.perf_counter() - t0) * 1000
    return ok, "federation tests cover permission, dedupe, persistence, offline recovery", ms


def check_fullstack() -> tuple[bool, str, float]:
    t0 = time.perf_counter()
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from hive_app import service
    status, _, body, _ = service.dispatch("GET", "/api/health")
    health = json.loads(body) if status == 200 else {}
    status2, _, body2, _ = service.dispatch("GET", "/api/stack")
    stack = json.loads(body2) if status2 == 200 else {}
    status3, _, body3, _ = service.dispatch("GET", "/api/knowledge/stats")
    stats = json.loads(body3) if status3 == 200 else {}
    status4, _, body4, _ = service.dispatch("GET", "/api/knowledge/search?q=hive&limit=3")
    search = json.loads(body4) if status4 == 200 else {}
    status5, _, body5, _ = service.dispatch("GET", "/api/federation")
    fed = json.loads(body5) if status5 == 200 else {}
    status6, _, body6, _ = service.dispatch("GET", "/")
    status7, _, _, _ = service.dispatch("POST", "/api/health")
    status8, _, body8, _ = service.dispatch("GET", "/api/atlas/stats")
    atlas_stats = json.loads(body8) if status8 == 200 else {}
    status9, _, body9, _ = service.dispatch("GET", "/api/atlas/search?domain=film&limit=2")
    atlas_hits = json.loads(body9) if status9 == 200 else {}
    extra_ok = True
    for p in ("/api/research?limit=1", "/api/collective", "/api/governance", "/api/bridge",
              "/api/export", "/api/v1/health"):
        st, _, bd, _ = service.dispatch("GET", p)
        if st != 200 or not json.loads(bd):
            extra_ok = False
    ok = (health.get("status") == "ok" and stack.get("component_count", 0) >= 8
          and stats.get("counts", {}).get("documents", 0) > 0 and search.get("count", 0) > 0
          and fed.get("protocol_version") == "aetherius.federation/v1"
          and status6 == 200 and b"Hive Mind" in body6 and status7 == 405
          and atlas_stats.get("entry_count", 0) >= 120 and atlas_hits.get("count", 0) >= 1 and extra_ok)
    ms = (time.perf_counter() - t0) * 1000
    return ok, "full-stack endpoints (health/stack/knowledge/federation/atlas/research/collective/governance/bridge/v1) respond locally", ms


def check_atlas() -> tuple[bool, str, float]:
    t0 = time.perf_counter()
    path = ROOT / "data" / "inspiration-atlas.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = data.get("entries", [])
    domains = {d.get("id") for d in data.get("domains", [])}
    required_domains = {
        "film", "tv", "books", "comics", "games", "anime", "animation", "art",
        "history", "patents", "science", "technology", "theory",
        "conspiracy_studies", "research", "development", "futures",
        "physics", "chemistry", "biology", "astronomy", "geology", "mathematics",
        "computer_science", "artificial_intelligence", "neuroscience",
        "biological_intelligence", "engineering", "emerging_computing",
        "materials_science", "medicine", "sustainability", "agriculture",
        "philosophy", "religious_texts", "unconventional_research", "economics",
        "sociology", "linguistics", "manufacturing", "research_methodology",
        "intellectual_property",
    }
    required_statuses = {
        "established_scientific_evidence", "reproduced_experimental_finding",
        "documented_observation", "historical_record", "interpretation",
        "theoretical_model", "hypothesis", "speculation", "contested_claim",
        "debunked_claim", "fictional_inspiration",
    }
    required_fields = ("id", "domain", "title", "year", "creator", "source_type",
                       "epistemic_status", "source_ref", "what_to_borrow", "hive_mind_application")
    legend = data.get("epistemic_legend", {})
    ids = set()
    problems = []
    for e in entries:
        for f in required_fields:
            if not str(e.get(f, "")).strip():
                problems.append("%s missing %s" % (e.get("id"), f))
        if e.get("id") in ids:
            problems.append("duplicate id %s" % e.get("id"))
        ids.add(e.get("id"))
        if e.get("epistemic_status") not in legend:
            problems.append("bad status %s" % e.get("epistemic_status"))
        if e.get("domain") == "conspiracy_studies" and e.get("epistemic_status") not in (
                "contested_or_debunked", "documented_history"):
            problems.append("conspiracy label %s" % e.get("id"))
    ok = (data.get("schema") == "hive.atlas/v1" and len(entries) >= 120
          and required_domains.issubset(domains) and {e.get("domain") for e in entries} == domains
          and required_statuses.issubset(set(legend)) and not problems)
    ms = (time.perf_counter() - t0) * 1000
    detail = ("%d signals across %d domains, provenance/epistemic labels valid" % (len(entries), len(domains))
              if ok else "; ".join(problems[:3]) or "atlas coverage incomplete")
    return ok, detail, ms


def check_research_workflow() -> tuple[bool, str, float]:
    t0 = time.perf_counter()
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from hive_app import research
    summary = research.pipeline_summary(limit=2)
    ok = (summary.get("schema") == "hive.research.pipeline/v1"
          and len(summary.get("stages", [])) == 10
          and len(summary.get("proposals", [])) == 2
          and all(p.get("origin_signal") and p.get("origin_source_ref")
                  and p.get("is_verified_discovery") is False for p in summary["proposals"]))
    ms = (time.perf_counter() - t0) * 1000
    return ok, "10-stage research pipeline produces traceable unverified proposals", ms


def check_collective_governance() -> tuple[bool, str, float]:
    t0 = time.perf_counter()
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from hive_app import bridge_integration, collective, governance
    bench = collective.reasoning_benchmark()
    status = collective.collective_status()
    pe = governance.PolicyEngine()
    pe.register_identity("a1", "bench-token")
    pe.define_role("worker", ["delegate"])
    pe.grant("a1", "delegate", budget=2, requires_approval=True)
    gate_ok = (not pe.check("a1", "delegate", auth_token="bench-token", estimated_cost=1)["allowed"]
               and pe.check("a1", "delegate", auth_token="bench-token", approved=True, estimated_cost=1)["allowed"]
               and not pe.check("a1", "delegate", auth_token="bench-token", approved=True, estimated_cost=9)["allowed"]
               and not pe.check("a1", "delegate", estimated_cost=1)["allowed"])
    manifest = bridge_integration.service_manifest()
    ok = (status.get("schema") == "hive.collective/v1"
          and bench.get("collective_accuracy", 0) >= bench.get("individual_accuracy", 0)
          and bench.get("consensus_is_proof") is False and gate_ok
          and manifest.get("bridge_interface", {}).get("execution_authority") == "Agent-Bridge")
    ms = (time.perf_counter() - t0) * 1000
    return ok, "collective reasoning fixture + memory/task/governance gates + bridge manifest", ms


def check_tests_and_benchmark_present() -> tuple[bool, str, float]:
    t0 = time.perf_counter()
    tests = sorted((ROOT / "tests").glob("test_*.py"))
    ok = bool(tests) and (ROOT / "scripts" / "benchmark_build.py").is_file()
    ms = (time.perf_counter() - t0) * 1000
    return ok, f"{len(tests)} repo test modules + benchmark script present", ms


def check_gitignore_state() -> tuple[bool, str, float]:
    t0 = time.perf_counter()
    text = (ROOT / ".gitignore").read_text(encoding="utf-8")
    needed = [".env", "*.db", "*.lock"]
    ok = all(n in text for n in needed)
    ms = (time.perf_counter() - t0) * 1000
    return ok, "runtime state/secret files ignored (.env, *.db, *.lock)", ms


def check_licensing_governance() -> tuple[bool, str, float]:
    t0 = time.perf_counter()
    lic = (ROOT / "LICENSE").read_text(encoding="utf-8", errors="ignore")
    ai = (ROOT / "AI_ASSISTANCE.md").read_text(encoding="utf-8", errors="ignore")
    gov = (ROOT / "GOVERNANCE_AND_COMPLIANCE.md").read_text(encoding="utf-8", errors="ignore")
    dp = (ROOT / "DECENTRALISED_DATA_POLICY.md").read_text(encoding="utf-8", errors="ignore")
    ok = ("GNU AFFERO GENERAL PUBLIC LICENSE" in lic.upper() and "AI" in ai and gov.strip() and dp.strip())
    ms = (time.perf_counter() - t0) * 1000
    return ok, "AGPL licence + AI disclosure + governance + data policy present", ms


def check_readme_sections() -> tuple[bool, str, float]:
    t0 = time.perf_counter()
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    needed = ["## Quick start", "## Verified status", "## Troubleshooting", "## Build benchmark", "## Full-stack app", "## Inspiration atlas", "## Collective intelligence", "docs/BENCHMARK-REPORT.md"]
    missing = [n for n in needed if n not in text]
    ms = (time.perf_counter() - t0) * 1000
    return not missing, ("README covers quick start, status, troubleshooting, benchmark" if not missing else "missing: " + ", ".join(missing)), ms


CHECKS = [
    ("scripts_compile", "Scripts compile cleanly", check_scripts_compile),
    ("doctor", "Doctor JSON smoke", check_doctor),
    ("bootstrap", "Bootstrap dry run", check_bootstrap_dry_run),
    ("federation_tests", "Federation unit tests", check_federation_tests),
    ("federation_features", "Federation security/reliability coverage", check_federation_feature_markers),
    ("json_files", "All committed JSON parses", check_json_files),
    ("rea_evidence", "REA evidence at 100% byte coverage", check_rea_evidence),
    ("required_docs", "Required documentation present", check_required_docs),
    ("readme_sections", "README navigation/benchmark section", check_readme_sections),
    ("stack_config", "Portable stack definition", check_stack_config),
    ("module_layout", "Repository layer structure", check_module_layout),
    ("fullstack", "Full-stack API + dashboard endpoint logic", check_fullstack),
    ("atlas", "Inspiration atlas coverage + epistemic labels", check_atlas),
    ("research", "Active research workflow traceability", check_research_workflow),
    ("collective_governance", "Collective reasoning, governance and bridge contracts", check_collective_governance),
    ("secret_scan", "No hard-coded credentials", check_secret_scan),
    ("gitignore", "Runtime state ignored", check_gitignore_state),
    ("knowledge_db", "Knowledge DB integrity + FTS latency", check_knowledge_db),
    ("licensing_governance", "Licence, AI disclosure, governance", check_licensing_governance),
    ("platform_ci", "Platform docs + CI matrix/tests/benchmark", check_platform_and_ci),
    ("tests_benchmark", "Repo tests + benchmark script present", check_tests_and_benchmark_present),
]

RUBRIC = [
    ("Functionality", ["scripts_compile", "doctor", "bootstrap", "federation_tests", "fullstack", "atlas", "research", "collective_governance"]),
    ("Architecture", ["stack_config", "module_layout"]),
    ("Security", ["secret_scan", "federation_features", "gitignore", "collective_governance"]),
    ("Reliability", ["federation_tests", "federation_features", "rea_evidence", "knowledge_db"]),
    ("Performance", ["_performance"]),
    ("Documentation", ["required_docs", "readme_sections", "platform_ci", "atlas"]),
    ("Compatibility", ["platform_ci", "scripts_compile"]),
    ("Sustainability", ["licensing_governance", "required_docs"]),
    ("Deployment", ["bootstrap", "doctor", "platform_ci", "fullstack"]),
    ("Maintainability", ["tests_benchmark", "federation_tests", "readme_sections"]),
]


def run_all() -> dict:
    results = {}
    timings = {}
    t0 = time.perf_counter()
    for cid, label, fn in CHECKS:
        ok, detail, ms = fn()
        results[cid] = {"ok": bool(ok), "detail": detail, "ms": round(ms, 2)}
        timings[cid] = round(ms, 2)
    total_ms = (time.perf_counter() - t0) * 1000
    # Performance criterion: whole benchmark under 30 s and FTS under 250 ms (checked above).
    results["_performance"] = {
        "ok": total_ms < 30_000.0,
        "detail": f"full benchmark {total_ms:.1f} ms (< 30000 ms budget)",
        "ms": round(total_ms, 2),
    }
    stars = {}
    for cat, ids in RUBRIC:
        stars[cat] = 5 if all(results[i]["ok"] for i in ids) else (3 if all(results[i]["ok"] for i in ids[:1]) else 1)
    return {"results": results, "stars": stars, "total_ms": round(total_ms, 2)}


def render(data: dict) -> str:
    res = data["results"]
    stars = data["stars"]
    passed = sum(1 for cid, _l, _f in CHECKS if res[cid]["ok"])
    lines = [
        "# Build benchmark and 5-star readiness report",
        "",
        "Generated by `scripts/benchmark_build.py` from live, local, stdlib-only checks. "
        "This is an automated repository-readiness rubric (functionality, architecture, "
        "security, reliability, performance, documentation, compatibility, sustainability, "
        "deployment, maintainability). A 5/5 means every rubric criterion passed in this run; "
        "it is not an external security audit or a production-certification claim.",
        "",
        f"- Environment: Python {platform.python_version()} on {platform.platform()}",
        f"- Total measured time: **{data['total_ms']:.1f} ms**",
        f"- Criteria passed: **{passed}/{len(CHECKS)}**",
        "",
        "## Scorecard",
        "",
        "| Area | Stars | Evidence criteria |",
        "|---|---:|---|",
    ]
    for cat, ids in RUBRIC:
        l = len(res[cat]["detail"]) if False else ""
        lines.append(f"| {cat} | {'⭐' * stars[cat]} ({stars[cat]}/5) | {', '.join(ids)} |")
    lines += [
        "",
        "## Measured checks",
        "",
        "| Check | Result | Time (ms) | Detail |",
        "|---|---|---:|---|",
    ]
    for cid, label, _fn in CHECKS:
        r = res[cid]
        lines.append(f"| {label} | {'PASS' if r['ok'] else 'FAIL'} | {r['ms']:.2f} | {r['detail']} |")
    lines += [
        "",
        "## Honest boundaries",
        "",
        "- Local run proves Python scripts, config/document validation, federation unit "
        "tests and knowledge DB behaviour on this machine only.",
        "- Hosted Ubuntu/Windows smoke (and opt-in macOS smoke) are defined in "
        "`.github/workflows/build.yml`; cross-OS qualification evidence is in the workflow runs.",
        "- The two-node HTTP process qualification and Agent-Bridge qualification are "
        "separate workflow-dispatched jobs (`hive-federation-qualification.yml`, "
        "`hive-engineering-bridge.yml`) and are not executed by this stdlib benchmark.",
        "- The older static 12-target Polsia/Ergynth harness (`scripts/benchmark_targets.py`) "
        "targets an external app checkout; it is not part of this repository's build score.",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="Run Hive Mind build benchmark and scorecard")
    ap.add_argument("--json", metavar="PATH", help="also write machine-readable JSON")
    ap.add_argument("--check", action="store_true", help="exit 1 if any criterion fails")
    args = ap.parse_args()
    data = run_all()
    OUT.write_text(render(data), encoding="utf-8")
    if args.json:
        Path(args.json).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    passed = sum(1 for cid, _l, _f in CHECKS if data["results"][cid]["ok"])
    star_values = list(data["stars"].values())
    print(f"wrote {OUT.relative_to(ROOT)} | checks {passed}/{len(CHECKS)} | "
          f"stars {sum(star_values)}/{5 * len(star_values)} | {data['total_ms']:.1f} ms")
    for cid, label, _fn in CHECKS:
        if not data["results"][cid]["ok"]:
            print(f"FAIL {cid}: {data['results'][cid]['detail']}")
    if args.check and (passed != len(CHECKS) or any(v != 5 for v in star_values)):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
