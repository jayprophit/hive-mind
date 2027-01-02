"""Exercise the shipped portfolio archive in the ordinary native test matrix."""
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from scripts.memory_snapshot import snapshot_command


class PortfolioArchiveTests(unittest.TestCase):
    def test_published_workflows_and_jobs_survive_restore(self):
        archive = Path(__file__).resolve().parents[1] / "data" / "engineering_memory.sqlite3.gz"
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "restored.db"
            counts = snapshot_command("restore", archive, db)
            self.assertGreaterEqual(counts["result_aliases"], 8)
            self.assertGreaterEqual(counts["lessons"], 4)
            with closing(sqlite3.connect(db)) as connection:
                observed = set()
                for project, run, payload in connection.execute(
                    "SELECT project_id, workflow_id, evidence_json FROM results "
                    "WHERE source='github_actions_api' AND verification='remotely_verified' "
                    "AND component_id='github_actions'"
                ):
                    kind = json.loads(payload).get("kind")
                    if kind != "collection_error":
                        observed.add((project, run, kind == "workflow_job"))
                # Preserve the January checkpoint even as new projects join the portfolio.
                for project, run in [
                    ["3d-blockchain","52934872493"],
                    ["aetherius-one","53109616208"],
                    ["aetherius-os","53199051583"],
                    ["agent-bridge","53109613706"],
                    ["agent-bridge-comm","53170382588"],
                    ["ai-supply-chain","52930944241"],
                    ["ergynth","52919107385"],
                    ["financial-ai-system","53105409385"],
                    ["genesis","53109612452"],
                    ["hive-mind","53245225370"],
                    ["mat","52922404568"],
                    ["passive-incomes","52896325093"]
                ]:
                    with self.subTest(project=project):
                        self.assertIn((project, run, False), observed)
                        self.assertIn((project, run, True), observed)
