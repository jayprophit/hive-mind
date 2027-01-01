import unittest
from core.dependency_registry import DependencyPlan, DependencyError, PROFILES, SOFTWARE


def rec(**kw):
    base = dict(id="DEP-001", tool="python", version="3.14", status="installed",
                licence="PSF", evidence="which python3")
    base.update(kw)
    return base


class DependencyTests(unittest.TestCase):
    def test_validation_and_deterministic_serialise(self):
        a = DependencyPlan([rec()]); b = DependencyPlan([rec()])
        self.assertEqual(a.serialise(), b.serialise())
        with self.assertRaises(DependencyError):
            a.add(rec())

    def test_missing_or_unknown_fields(self):
        e = rec(); del e["licence"]
        with self.assertRaises(DependencyError):
            DependencyPlan([e])
        with self.assertRaises(DependencyError):
            DependencyPlan([rec(id="DEP-X", tool="unknown")])

    def test_verified_requires_evidence(self):
        with self.assertRaises(DependencyError):
            DependencyPlan([rec(status="verified", evidence="")])
        DependencyPlan([rec(status="verified", evidence="ci:1")])

    def test_paid_dependency_blocked(self):
        with self.assertRaises(DependencyError):
            DependencyPlan([rec(cost_gbp=1.0)])

    def test_profile_plan_installs_missing_and_verifies_present(self):
        p = DependencyPlan().plan("core", present_tools=("python",))
        actions = {a["tool"]: a["action"] for a in p["actions"]}
        self.assertEqual(actions["python"], "verify")
        self.assertEqual(actions["git"], "install")
        self.assertTrue(p["dry_run"])

    def test_unknown_profile_rejected(self):
        with self.assertRaises(DependencyError):
            DependencyPlan().plan("unknown")

    def test_all_profile_tools_known(self):
        tools = {t for xs in PROFILES.values() for t in xs}
        self.assertFalse(tools - set(SOFTWARE))
        self.assertTrue(all(v["cost_gbp"] == 0.0 for v in SOFTWARE.values()))


if __name__ == "__main__":
    unittest.main()
