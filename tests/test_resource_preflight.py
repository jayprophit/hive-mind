import unittest
from core.dependency_registry import SOFTWARE
from core.resource_preflight import PreflightError, unified_preflight


def inv(**kw):
    base = {"os": "Linux", "architecture": "x86_64", "tools": {k: True for k in SOFTWARE},
            "available_storage_bytes": 1024**3, "total_storage_bytes": 4 * 1024**3}
    base.update(kw); return base


def auth():
    return {"verified": True, "authority": "owner", "evidence": "owner-decision:test"}


def cloud(**kw):
    base = dict(id="C-1", provider="github", resource="actions", repository="jayprophit/hive-mind",
                purpose="ci", alternative="local", expenditure_class="permanent_free",
                status="connected", evidence_ref="", acceptor="")
    base.update(kw); return base


class PreflightTests(unittest.TestCase):
    def test_allow_read_only_core_on_verified_host(self):
        r = unified_preflight({"profile": "core"}, inv(), memory_bytes=4 * 1024**3, cpu_count=4)
        self.assertTrue(r["allowed"]); self.assertFalse(r["execute_allowed"])

    def test_missing_dependency_blocks(self):
        tools = {k: True for k in SOFTWARE}; tools["git"] = False
        r = unified_preflight({"profile": "core"}, inv(tools=tools), memory_bytes=10**9)
        self.assertFalse(r["allowed"])

    def test_storage_and_unknown_memory_fail_closed(self):
        self.assertFalse(unified_preflight({"profile": "core", "min_storage_bytes": 2 * 1024**3}, inv(), memory_bytes=10**9)["allowed"])
        self.assertFalse(unified_preflight({"profile": "core", "min_memory_bytes": 1024**3}, inv(), memory_bytes=None)["allowed"])

    def test_worker_auth_and_fresh_heartbeat_required(self):
        req = {"profile": "core", "require_worker": True, "require_authorisation": True,
               "authorisation": auth(), "required_capabilities": ["python"]}
        self.assertFalse(unified_preflight(req, inv(), memory_bytes=10**9, now=100)["allowed"])
        worker = {"worker_id": "w1", "status": "active", "authenticated": True,
                  "capabilities": ["python"], "heartbeat_at": 90}
        r = unified_preflight(req, inv(), memory_bytes=10**9, workers=[worker], now=100)
        self.assertTrue(r["allowed"]); self.assertTrue(r["execute_allowed"])
        stale = dict(worker, heartbeat_at=-100)
        self.assertFalse(unified_preflight(req, inv(), memory_bytes=10**9, workers=[stale], now=100)["allowed"])
        wrongcap = dict(worker, capabilities=["git"])
        self.assertFalse(unified_preflight(req, inv(), memory_bytes=10**9, workers=[wrongcap], now=100)["allowed"])

    def test_boolean_authorisation_claim_rejected(self):
        req = {"profile": "core", "require_authorisation": True, "authorised": True}
        r = unified_preflight(req, inv(), memory_bytes=10**9)
        self.assertFalse(r["allowed"]); self.assertFalse(r["execute_allowed"])

    def test_cloud_profile_requires_usable_lifecycle(self):
        self.assertFalse(unified_preflight({"profile": "cloud"}, inv(), memory_bytes=10**9)["allowed"])
        self.assertTrue(unified_preflight({"profile": "cloud"}, inv(), memory_bytes=10**9, cloud_entries=[cloud()])["allowed"])
        self.assertFalse(unified_preflight({"profile": "cloud"}, inv(), memory_bytes=10**9,
                                           cloud_entries=[cloud(status="candidate")])["allowed"])

    def test_invalid_numeric_inputs_rejected(self):
        for bad in ("1", -1, float("nan"), True):
            with self.assertRaises(PreflightError):
                unified_preflight({"profile": "core", "min_storage_bytes": bad}, inv())

    def test_paid_cost_requires_verified_authority(self):
        req = {"profile": "core", "estimated_cost_gbp": 1.0, "max_cost_gbp": 1.0}
        self.assertFalse(unified_preflight(req, inv(), memory_bytes=10**9)["allowed"])
        req["authorisation"] = auth()
        self.assertTrue(unified_preflight(req, inv(), memory_bytes=10**9)["allowed"])


if __name__ == "__main__":
    unittest.main()
