import tempfile, unittest
from pathlib import Path
from core.results_registry import ResultsRegistry, ResultsRegistryError
from core.active_learning import find_lessons, qualification_requirements, record_application, lesson_effectiveness
class ActiveLearningTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(); self.r = ResultsRegistry(str(Path(self.td.name)/"r.db"))
        self.l = self.r.record_lesson(title="Cross-platform resource lifecycle management", confidence="confirmed", verification="remotely_verified",
            correction="Close SQLite connections in finally before temp cleanup", applicability="windows database files")["lesson_id"]
        self.r.record_lesson(title="Mandatory dependency interface qualification", confidence="confirmed", verification="remotely_verified",
            correction="Identify dependent consumers and qualify interfaces", applicability="CLI SDK")["lesson_id"]
    def tearDown(self): self.r.close(); self.td.cleanup()
    def test_matching_retrieves_resource_lesson(self):
        m = find_lessons(self.r, "windows SQLite connection cleanup resource")
        self.assertTrue(m); self.assertEqual(m[0]["lesson"]["lesson_id"], self.l); self.assertTrue(m[0]["matched_terms"])
    def test_component_match_and_requirements(self):
        m = find_lessons(self.r, "", component_id="database")
        self.assertTrue(any(x["lesson"]["lesson_id"] == self.l for x in m) and all("database" in x["matched_terms"] for x in m))
        reqs = qualification_requirements(self.r.lessons(limit=None)[0])
        self.assertIn("test resource cleanup on every supported OS", reqs)
    def test_application_evidence_and_effectiveness(self):
        res = record_application(self.r, lesson_id=self.l, project_id="hive-mind", repository="jayprophit/hive-mind",
            component_id="collector", outcome="PASS", verification="remotely_verified", expected="cleanup passes",
            actual="both resources closed", evidence={"workflow_id":"53100000000"}, attempt_id="ATT-1")
        row = self.r.get(res["result_id"]); self.assertEqual(row["lesson_id"], self.l)
        eff = lesson_effectiveness(self.r, self.l); self.assertEqual(eff["applications"], 1); self.assertEqual(eff["success_rate"], 1.0)
    def test_unknown_lesson_and_invalid_outcome(self):
        with self.assertRaises(ResultsRegistryError): record_application(self.r, lesson_id="LES-x", project_id="p", repository="r", component_id="c", outcome="PASS", verification="reported", expected="e", actual="a", evidence={})
        with self.assertRaises(ResultsRegistryError): record_application(self.r, lesson_id=self.l, project_id="p", repository="r", component_id="c", outcome="BOGUS", verification="reported", expected="e", actual="a", evidence={})
    def test_component_search_excludes_unrelated_lessons(self):
        m = find_lessons(self.r, "", component_id="database", limit=10)
        self.assertTrue(m); self.assertTrue(all("database" in x["matched_terms"] for x in m))
    def test_effectiveness_excludes_non_application_and_pending_from_rate(self):
        record_application(self.r, lesson_id=self.l, project_id="p", repository="r", component_id="c", outcome="PASS", verification="reported", expected="e", actual="a", evidence={"test":1})
        record_application(self.r, lesson_id=self.l, project_id="p", repository="r", component_id="c", outcome="PENDING", verification="reported", expected="e", actual="a", evidence={"test":2})
        self.r.record(lesson_id=self.l, project_id="p", repository="r", outcome="FAIL", expected="e", actual="a", environment={}, evidence={}, verification="reported", source="other")
        e = lesson_effectiveness(self.r, self.l)
        self.assertEqual(e["applications"], 2); self.assertEqual(e["resolved_applications"], 1); self.assertEqual(e["success_rate"], 1.0)
        self.assertFalse(e["remotely_verified"]); self.assertFalse(e["independently_accepted"])
    def test_remote_and_independent_verification_bindings(self):
        with self.assertRaises(ResultsRegistryError):
            record_application(self.r, lesson_id=self.l, project_id="p", repository="r", component_id="c", outcome="PASS", verification="remotely_verified", expected="e", actual="a", evidence={"test":1})
        record_application(self.r, lesson_id=self.l, project_id="p", repository="r", component_id="c", outcome="PASS", verification="independently_accepted", expected="e", actual="a", evidence={"reviewer":"Kai"})
        e = lesson_effectiveness(self.r, self.l); self.assertTrue(e["independently_accepted"]); self.assertFalse(e["remotely_verified"])

if __name__ == "__main__": unittest.main()
