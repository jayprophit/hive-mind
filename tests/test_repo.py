"""Repository integrity/readiness tests for Hive Mind (stdlib unittest)."""
from __future__ import annotations

import glob
import json
import py_compile
import re
import sqlite3
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class RepoIntegrityTests(unittest.TestCase):
    def test_scripts_compile(self):
        files = sorted((ROOT / "scripts").glob("*.py"))
        self.assertTrue(files)
        for f in files:
            py_compile.compile(str(f), doraise=True)

    def test_all_json_parses(self):
        files = [p for p in ROOT.rglob("*.json") if ".git" not in p.parts and "node_modules" not in p.parts]
        self.assertTrue(files)
        for p in files:
            json.loads(p.read_text(encoding="utf-8"))

    def test_rea_evidence_complete(self):
        files = sorted(glob.glob(str(ROOT / "evidence" / "rea" / "*.json")))
        self.assertTrue(files)
        for f in files:
            with open(f, encoding="utf-8") as fh:
                d = json.load(fh)
            self.assertEqual(d.get("coverage"), 1.0, f)
            self.assertEqual(d.get("analysed_bytes"), d.get("total_bytes"), f)
            self.assertTrue(d.get("sha256"), f)

    def test_required_docs_present(self):
        required = [
            "README.md", "LICENSE", "AI_ASSISTANCE.md", "DECENTRALISED_DATA_POLICY.md",
            "GOVERNANCE_AND_COMPLIANCE.md", "ONBOARDING_AND_NETWORK_ID.md",
            "docs/TROUBLESHOOTING.md", "docs/BENCHMARK-REPORT.md", "docs/TEAM-BRIEF.md",
            "docs/FULL-STACK-APP.md", "docs/INSPIRATION-ATLAS.md", "docs/FUTURE-PROOFING.md",
            "docs/COLLECTIVE-INTELLIGENCE.md", "docs/RESEARCH-WORKFLOW.md",
            "docs/CROSS-PLATFORM-QUALIFICATION.md", "TODO_AI_HANDOFF.md", "AGENTS.md",
        ]
        for name in required:
            p = ROOT / name
            self.assertTrue(p.is_file(), name)
            self.assertGreater(p.stat().st_size, 0, name)

    def test_no_hardcoded_secrets(self):
        patterns = [
            re.compile(r"AKIA[0-9A-Z]{16}"),
            re.compile(r"ghp_[A-Za-z0-9]{30,}"),
            re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
            re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
            re.compile(r"\bsk-[A-Za-z0-9]{24,}"),
        ]
        suffix = {".py", ".md", ".json", ".yaml", ".yml", ".txt", ".sh", ".ps1", ".js", ".ts", ".html"}
        hits = []
        for p in ROOT.rglob("*"):
            if not p.is_file() or ".git" in p.parts or p.suffix.lower() not in suffix:
                continue
            if p.stat().st_size > 500_000:
                continue
            text = p.read_text(encoding="utf-8", errors="ignore")
            if any(pat.search(text) for pat in patterns):
                hits.append(str(p.relative_to(ROOT)))
        self.assertEqual(hits, [])

    def test_stack_definition_is_portable(self):
        text = (ROOT / "core" / "stack.yaml").read_text(encoding="utf-8")
        for marker in ("schema: stack/v1", "requirements:", "ports:", "components:"):
            self.assertIn(marker, text)
        self.assertGreaterEqual(text.count("- id:"), 8)

    def test_platform_docs_and_ci_matrix(self):
        for plat in ("windows", "macos", "linux"):
            self.assertTrue((ROOT / "platforms" / plat / "README.md").is_file(), plat)
        wf = (ROOT / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
        for marker in (
            "ubuntu-latest", "ubuntu-24.04-arm", "windows-latest",
            "runner: macos-15-intel", "runner: macos-15", "loader.discover",
            "benchmark_build.py", "QUALIFICATION_SUMMARY",
        ):
            self.assertIn(marker, wf)
        self.assertIn("expected_arch: x86_64", wf)
        self.assertIn("expected_arch: arm64", wf)

    def test_knowledge_db_integrity(self):
        con = sqlite3.connect(str(ROOT / "data" / "knowledge.db"))
        try:
            for table in ("documents", "chunks", "facts"):
                self.assertGreater(con.execute(f"SELECT count(*) FROM {table}").fetchone()[0], 0, table)
            self.assertEqual(con.execute("PRAGMA quick_check").fetchone()[0], "ok")
            self.assertGreater(con.execute(
                "SELECT count(*) FROM chunks_fts WHERE chunks_fts MATCH 'hive'").fetchone()[0], 0)
        finally:
            con.close()

    def test_benchmark_script_and_docs_present(self):
        bench = ROOT / "scripts" / "benchmark_build.py"
        self.assertTrue(bench.is_file())
        py_compile.compile(str(bench), doraise=True)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for marker in ("## Build benchmark", "docs/BENCHMARK-REPORT.md"):
            self.assertIn(marker, readme)


if __name__ == "__main__":
    unittest.main()
