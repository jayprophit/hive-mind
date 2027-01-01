import unittest
from core.portfolio_registry import ACTIVE_PROJECTS, ABSORBED_PROJECTS, PortfolioIdentityError, canonical_project, reconcile_identity, active_project_count, initial_coverage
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
if __name__ == "__main__": unittest.main()
