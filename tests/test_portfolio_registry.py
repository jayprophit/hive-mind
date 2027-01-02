import unittest
from core.portfolio_registry import ACTIVE_PROJECTS, ABSORBED_PROJECTS, PortfolioIdentityError, canonical_project, reconcile_identity, active_project_count, initial_coverage, canonical_repository, coverage_from_results, UNVERIFIED_ALIASES
class PortfolioRegistryTests(unittest.TestCase):
    def test_exactly_twelve_active_projects(self):
        self.assertEqual(active_project_count(), 12)
        self.assertNotIn("genesis-model", ACTIVE_PROJECTS); self.assertNotIn("pi-agent", ACTIVE_PROJECTS)
    def test_absorbed_projects_resolve_to_parents(self):
        self.assertEqual(canonical_project("Genesis Model"), "genesis")
        self.assertEqual(canonical_project("Pi-Agent"), "aetherius-one")
        self.assertEqual(canonical_project("IDE-Workspace"), "aetherius-one")
    def test_alias_reconciliation_preserves_status(self):
        self.assertEqual(reconcile_identity("Genesis Model")["status"], "absorbed")
        self.assertEqual(reconcile_identity("IDE-Workspace")["status"], "predecessor")
        self.assertEqual(reconcile_identity("Pi-Agent")["repository"], "jayprophit/Aetherius_One")
    def test_unknown_project_rejected(self):
        with self.assertRaises(PortfolioIdentityError): canonical_project("unknown")
    def test_twelve_repo_coverage_is_100_percent(self):
        r = initial_coverage(ACTIVE_PROJECTS.values())
        self.assertEqual(r["count"], 12); self.assertEqual(r["percent"], 100.0); self.assertEqual(r["missing"], [])
    def test_absorbed_do_not_count_as_active(self):
        self.assertNotIn("genesis-model", initial_coverage(["jayprophit/Genesis"])["covered"])

    def test_repository_path_resolution_and_coverage_from_evidence(self):
        self.assertEqual(canonical_repository("jayprophit/Aetherius_One"), "aetherius-one")
        rows = [{"repository": "jayprophit/Aetherius_One"}, {"repository": "jayprophit/Genesis"}]
        c = coverage_from_results(rows); self.assertEqual(c["count"], 2); self.assertEqual(c["total"], 12)
    def test_ai_chat_alias_stays_unverified(self):
        r = reconcile_identity("Ai-Chat-conversation")
        self.assertEqual(r["status"], "unverified"); self.assertIsNone(r["parent"])
        self.assertIn("ai-chat-conversation", UNVERIFIED_ALIASES)
        with self.assertRaises(PortfolioIdentityError): canonical_project("Ai-Chat-conversation")


    def test_collection_error_does_not_count_as_ingested_coverage(self):
        rows = [
            {"repository": "jayprophit/Genesis", "component_id": "github_actions", "outcome": "PASS", "actual": "status=completed"},
            {"repository": "jayprophit/Aetherius_One", "component_id": "github_actions", "outcome": "ERROR", "actual": "collection failed: 403", "evidence_json": "{\"error_type\": \"HTTPError\"}"},
            {"repository": "jayprophit/Ergynth", "component_id": "github_actions", "outcome": "ERROR", "actual": "remote collection failed"},
        ]
        c = coverage_from_results(rows)
        self.assertEqual(c["covered"], ["genesis"]); self.assertEqual(c["count"], 1)
    def test_failed_project_test_still_counts_as_collected_evidence(self):
        c = coverage_from_results([{"repository":"jayprophit/Genesis","component_id":"github_actions","outcome":"FAIL","actual":"status=completed conclusion=failure"}])
        self.assertEqual(c["covered"], ["genesis"])

if __name__ == "__main__": unittest.main()
