import tempfile, unittest
from pathlib import Path
from core.results_registry import ResultsRegistry, ResultsRegistryError
from core.publication_integrity import PublicationIntegrityError
from core.operational_cycle import prepare_change, record_verified_publication, operational_summary
class OperationalCycleTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(); self.r = ResultsRegistry(str(Path(self.td.name)/"r.db"))
        self.l = self.r.record_lesson(title="Published source integrity", confidence="confirmed", verification="remotely_verified",
            correction="Verify published bytes match locally qualified source before closure", applicability="all repositories",
            retest="retrieve commit and compare sha256")["lesson_id"]
    def tearDown(self): self.r.close(); self.td.cleanup()
    def test_prepare_change_returns_lessons_and_requirements(self):
        p = prepare_change(self.r, "hive-mind", "verify published source bytes")
        self.assertEqual(p["schema"], "hive.change-preparation/v1"); self.assertEqual(p["lessons"][0]["lesson"]["lesson_id"], self.l)
        self.assertTrue(p["lessons"][0]["requirements"]["requirements"])
    def test_unknown_project_rejected(self):
        with self.assertRaises(ResultsRegistryError): prepare_change(self.r, "not-a-project", "x")
    def test_verified_publication_records_application(self):
        b=b"qualified source"; sha="a"*40
        res=record_verified_publication(self.r, project_id="hive-mind", repository="jayprophit/hive-mind", component_id="publisher",
            lesson_id=self.l, commit_sha=sha, path="core/x.py", local_bytes=b, remote_bytes=b,
            retrieval_url="https://raw.githubusercontent.com/jayprophit/hive-mind/"+sha+"/core/x.py", attempt_id="ATT-PUB1")
        row=self.r.get(res["result_id"]); self.assertEqual(row["verification"],"locally_verified")
        self.assertEqual(operational_summary(self.r, lesson_id=self.l)["lesson_effectiveness"]["applications"],1)
        self.assertEqual(row["repository"], "jayprophit/hive-mind")
        other = operational_summary(self.r, project_id="genesis", lesson_id=self.l)
        self.assertEqual(other["lesson_effectiveness"]["applications"], 0)
        self.assertEqual(operational_summary(self.r)["coverage"]["count"], 1)

    def test_cross_project_publication_denied(self):
        with self.assertRaisesRegex(ResultsRegistryError, "does not belong"):
            record_verified_publication(self.r, project_id="genesis", repository="jayprophit/hive-mind",
                component_id="publisher", lesson_id=self.l, commit_sha="a"*40, path="core/x.py",
                local_bytes=b"x", remote_bytes=b"x", retrieval_url="https://example.org")
        self.assertEqual(self.r.query(), [])

    def test_mismatched_remote_bytes_recorded_and_rejected(self):
        with self.assertRaises(PublicationIntegrityError):
            record_verified_publication(self.r, project_id="hive-mind", repository="jayprophit/hive-mind", component_id="publisher",
                lesson_id=self.l, commit_sha="a"*40, path="core/x.py", local_bytes=b"local", remote_bytes=b"remote",
                retrieval_url="https://raw.githubusercontent.com/jayprophit/hive-mind/"+("a"*40)+"/core/x.py", attempt_id="ATT-PUB2")
        row, = self.r.query()
        self.assertEqual(row["outcome"], "FAIL")
        self.assertEqual(row["lesson_id"], self.l)
        self.assertEqual(row["verification"], "locally_verified")
if __name__=="__main__": unittest.main()
