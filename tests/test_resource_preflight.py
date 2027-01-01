import unittest
from core.dependency_registry import SOFTWARE
from core.resource_preflight import PreflightError, unified_preflight


def inv(**kw):
    base = {"os": "Linux", "architecture": "x86_64",
            "tools": {k: True for k in SOFTWARE},
            "available_storage_bytes": 1024**3, "total_storage_bytes": 4 * 1024**3}
    base.update(kw)
    return base


def cloud(**kw):
    base = dict(id="C-1", provider="github", resource="actions", repository="jayprophit/hive-mind",
                purpose="ci", alternative="local", expenditure_class="permanent_free",
                status="connected", evidence_ref="", acceptor="")
    base.update(kw)
    return base


class PreflightTests(unittest.TestCase):
    def test_allow_read_only_core_on_verified_host(self):
        r = unified_preflight({"profile": "core"}, inv(), memory_bytes=4 * 1024**3,
                              cpu_count=4)
        self.assertTrue(r["allowed"])
        self.assertFalse(r["execute_allowed"])

    def test_missing_dependency_blocks(self):
        tools = {k: True for k in SOFTWARE}
        tools["git"] = False
        r = unified_preflight({"profile": "core"}, inv(tools=tools), memory_bytes=10**9)
        self.assertFalse(r["allowed"])
        self.assertTrue(any("dependencies" == c["name"] and not c["ok"] for c in r["checks"]))

    def test_storage_and_unknown_memory_fail_closed(self):
        r = unified_preflight({"profile": "core", "min_storage_bytes": 2 * 1024**3},
                              inv(), memory_bytes=10**9)
        self.assertFalse(r["allowed"])
        r2 = unified_preflight({"profile": "core", "min_memory_bytes": 1024**3}, inv(),
                               memory_bytes=None)
        self.assertFalse(r2["allowed"])

    def test_worker_and_authorisation_required_for_execution(self):
        req = {"profile": "core", "require_worker": True, "require_authorisation": True,
               "authorised": True}
        self.assertFalse(unified_preflight(req, inv(), memory_bytes=10**9)["allowed"])
        worker = {"worker_id": "w1", "status": "active", "authenticated": True}
        r = unified_preflight(req, inv(), memory_bytes=10**9, workers=[worker])
        self.assertTrue(r["allowed"])
        self.assertTrue(r["execute_allowed"])

    def test_cloud_profile_requires_valid_free_entry(self):
        r = unified_preflight({"profile": "cloud"}, inv(), memory_bytes=10**9)
        self.assertFalse(r["allowed"])
        r2 = unified_preflight({"profile": "cloud"}, inv(), memory_bytes=10**9,
                               cloud_entries=[cloud()])
        self.assertTrue(r2["allowed"])

    def test_paid_cost_requires_authorisation(self):
        req = {"profile": "core", "estimated_cost_gbp": 1.0, "max_cost_gbp": 1.0}
        self.assertFalse(unified_preflight(req, inv(), memory_bytes=10**9)["allowed"])
        req["authorised"] = True
        self.assertTrue(unified_preflight(req, inv(), memory_bytes=10**9)["allowed"])


if __name__ == "__main__":
    unittest.main()
