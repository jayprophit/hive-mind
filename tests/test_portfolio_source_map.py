"""Structural regression coverage; no provider or live job execution."""
from copy import deepcopy
import importlib.util
from pathlib import Path
import unittest

PATH = Path(__file__).resolve().parents[1] / "scripts" / "validate_portfolio_source_map.py"
SPEC = importlib.util.spec_from_file_location("portfolio_source_map", PATH)
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


class PortfolioSourceMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = MOD.load_snapshot()

    def cases(self):
        return deepcopy(self.snapshot)

    def test_actual_snapshot(self):
        result = MOD.validate(*self.snapshot)
        self.assertEqual(result["projects"], 12)
        self.assertEqual(result["roadmap_milestones"], 121)
        self.assertEqual(result["roadmap_subwork"], 487)
        self.assertEqual(result["source_observations"], 8118)
        self.assertEqual(result["distinct_repo_kind_id"], 6137)
        self.assertEqual(result["atomic_mappings_accepted"], 0)

    def test_missing_project(self):
        r, i, m = self.cases()
        del m["GEN"]
        with self.assertRaisesRegex(ValueError, "project coverage"):
            MOD.validate(r, i, m)

    def test_duplicate_milestone(self):
        r, i, m = self.cases()
        r["milestones"].append(r["milestones"][0])
        with self.assertRaisesRegex(ValueError, "duplicate milestone"):
            MOD.validate(r, i, m)

    def test_cycle(self):
        r, i, m = self.cases()
        r["milestones"][0]["depends_on"] = [r["milestones"][0]["id"]]
        with self.assertRaisesRegex(ValueError, "dependency cycle"):
            MOD.validate(r, i, m)

    def test_unknown_dependency(self):
        r, i, m = self.cases()
        r["milestones"][0]["depends_on"] = ["UNKNOWN"]
        with self.assertRaisesRegex(ValueError, "unknown dependency"):
            MOD.validate(r, i, m)

    def test_source_blob_missing(self):
        r, i, m = self.cases()
        m["GEN"]["sources"][0]["blob_sha"] = None
        with self.assertRaisesRegex(ValueError, "missing blob SHA"):
            MOD.validate(r, i, m)

    def test_source_index_not_real(self):
        r, i, m = self.cases()
        m["ABC"]["records"][0][2] = 99999
        with self.assertRaisesRegex(ValueError, "invalid source index"):
            MOD.validate(r, i, m)

    def test_duplicate_exact_observation(self):
        r, i, m = self.cases()
        m["FIN"]["records"].append(m["FIN"]["records"][0])
        with self.assertRaisesRegex(ValueError, "duplicate exact observation"):
            MOD.validate(r, i, m)

    def test_repeat_observations_not_new_identities(self):
        r, i, m = self.cases()
        self.assertEqual(m["FIN"]["counts"]["repeated_kind_and_id"], 217)
        self.assertEqual(m["PI"]["counts"]["repeated_kind_and_id"], 1764)
        m["PI"]["counts"]["distinct_kind_and_id"] += 1
        with self.assertRaisesRegex(ValueError, "map count mismatch"):
            MOD.validate(r, i, m)

    def test_unverified_acceptance_rejected(self):
        r, i, m = self.cases()
        i["independent_acceptance_claimed"] = True
        with self.assertRaisesRegex(ValueError, "unsupported scope or acceptance"):
            MOD.validate(r, i, m)

    def test_source_mapping_cannot_claim_acceptance(self):
        r, i, m = self.cases()
        i["milestone_sources"][0]["atomic_mapping_status"] = "accepted"
        with self.assertRaisesRegex(ValueError, "source link mismatch"):
            MOD.validate(r, i, m)

    def test_foreign_project_group_rejected(self):
        r, i, m = self.cases()
        m["GEN"]["sources"][0]["provisional_milestone_groups"] = ["HMP-HM-01"]
        with self.assertRaisesRegex(ValueError, "foreign"):
            MOD.validate(r, i, m)


if __name__ == "__main__":
    unittest.main()
