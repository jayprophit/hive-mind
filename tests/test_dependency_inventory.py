import unittest
from types import SimpleNamespace
from core.dependency_inventory import inventory, doctor, missing_dependencies, resource_preflight, sqlite_capability
from core.dependency_registry import DependencyError, PROFILES

def inv(**kw):
    base={"os":"Linux","architecture":"x86_64","tools":{k:False for k in __import__('core.dependency_registry',fromlist=['SOFTWARE']).SOFTWARE},
          "available_storage_bytes":1024**3,"total_storage_bytes":4*1024**3,"installed_count":0,"missing_count":0}
    base.update(kw); return base

class InventoryTests(unittest.TestCase):
    def test_executable_names(self):
        installed = {"python3", "sqlite3", "git", "gh", "supabase", "wrangler", "ipfs"}
        result = inventory(which=installed.__contains__)
        for profile in ("core", "cloud"):
            self.assertTrue(doctor(profile, result, min_free_bytes=0)["ok"])
        self.assertTrue(result["tools"]["ipfs-kubo"])
        installed.remove("sqlite3")
        self.assertTrue(inventory(which=installed.__contains__, sqlite_probe=lambda: True)["tools"]["sqlite"])
        self.assertFalse(inventory(which=installed.__contains__, sqlite_probe=lambda: False)["tools"]["sqlite"])
        # A standalone sqlite3 executable alone must not satisfy embedded SQLite consumers.
        with_cli = {"sqlite3"}
        self.assertFalse(inventory(which=with_cli.__contains__, sqlite_probe=lambda: False)["tools"]["sqlite"])

    def test_sqlite_functional_capability(self):
        self.assertTrue(sqlite_capability())

    def test_inventory_injected_environment(self):
        r=inventory(which=lambda n:n in ("git","python"),system=lambda:"TestOS",machine=lambda:"riscv64",disk_usage=lambda p:SimpleNamespace(free=12345,total=99999))
        self.assertEqual(r["os"],"TestOS"); self.assertEqual(r["architecture"],"riscv64"); self.assertTrue(r["tools"]["git"]); self.assertFalse(r["tools"]["node"]); self.assertEqual(r["available_storage_bytes"],12345)
    def test_doctor_missing_and_present(self):
        r=doctor("core",inv(tools={**inv()["tools"],"git":True,"python":True,"sqlite":True}))
        self.assertTrue(r["ok"]); self.assertEqual(r["missing"],[])
        r2=doctor("core",inv())
        self.assertFalse(r2["ok"]); self.assertEqual(set(r2["missing"]),set(PROFILES["core"]))
    def test_storage_preflight_blocks(self):
        r=doctor("core",inv(available_storage_bytes=1))
        self.assertFalse(r["ok"]); self.assertIn("storage",r["reason"])
        self.assertFalse(resource_preflight(inv(available_storage_bytes=1),min_free_bytes=10)["allowed"])
        self.assertTrue(resource_preflight(inv(available_storage_bytes=10),min_free_bytes=10)["allowed"])
    def test_unknown_profile_rejected(self):
        with self.assertRaises(DependencyError): doctor("unknown",inv())
    def test_missing_dependencies_lists_profile_tools(self):
        self.assertEqual(set(missing_dependencies("security",inv())),{"gitleaks","syft","cosign"})
if __name__=="__main__": unittest.main()
