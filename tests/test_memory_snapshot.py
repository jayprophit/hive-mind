import gzip
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from core.results_registry import ResultsRegistry
from scripts.memory_snapshot import snapshot_command


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.archive = self.root / "snapshot.gz"
        self.db = self.root / "live.db"
        self.reg = ResultsRegistry(self.db)
        self.addCleanup(self.reg.close)

    def record(self):
        self.reg.record(project_id="hive-mind", repository="jayprophit/hive-mind",
                        actual="timeout", expected="completion", outcome="FAIL",
                        environment={}, evidence={})

    def test_backup_with_open_writer_and_restore(self):
        self.record()
        self.reg._db.execute("BEGIN IMMEDIATE")
        try:
            self.reg._db.execute("INSERT INTO schema_meta VALUES ('not_committed','1')")
            info = snapshot_command("create", self.archive, self.db)
        finally:
            self.reg._db.rollback()
        self.assertEqual(info["results"], 1)
        self.assertEqual(info, snapshot_command("verify", self.archive))
        restored = self.root / "restored.db"
        self.assertEqual(info, snapshot_command("restore", self.archive, restored))
        with closing(sqlite3.connect(restored)) as con:
            self.assertEqual(con.execute("SELECT outcome FROM results").fetchone(), ("FAIL",))
            self.assertIsNone(con.execute("SELECT value FROM schema_meta WHERE key='not_committed'").fetchone())
        with self.assertRaises(FileExistsError):
            snapshot_command("restore", self.archive, restored)

    def test_stale_snapshot_refused_and_history_preserved(self):
        self.record()
        snapshot_command("create", self.archive, self.db)
        before = self.archive.read_bytes()
        other = self.root / "old.db"
        ResultsRegistry(other).close()
        with self.assertRaisesRegex(ValueError, "historical rows"):
            snapshot_command("create", self.archive, other)
        self.assertEqual(self.archive.read_bytes(), before)
        self.record()
        self.assertEqual(snapshot_command("create", self.archive, self.db)["results"], 2)

    def test_corrupt_archive_cannot_be_restored(self):
        self.archive.write_bytes(b"invalid")
        dest = self.root / "new.db"
        with self.assertRaises(gzip.BadGzipFile):
            snapshot_command("restore", self.archive, dest)
        self.assertFalse(dest.exists())

    def test_missing_database_not_created(self):
        missing = self.root / "missing.db"
        with self.assertRaises(sqlite3.OperationalError):
            snapshot_command("create", self.archive, missing)
        self.assertFalse(missing.exists())
        self.assertFalse(self.archive.exists())

    def test_concurrent_writer_is_refused(self):
        lock = self.archive.with_name(self.archive.name + ".lock")
        lock.write_text("another process")
        with self.assertRaises(FileExistsError):
            snapshot_command("create", self.archive, self.db)
        self.assertEqual(lock.read_text(), "another process")
        self.assertFalse(self.archive.exists())

    def test_same_count_different_history_is_rejected(self):
        self.record()
        snapshot_command("create", self.archive, self.db)
        before = self.archive.read_bytes()
        other = self.root / "different.db"
        with closing(ResultsRegistry(other)) as reg:
            reg.record(project_id="hive-mind", repository="jayprophit/hive-mind",
                       actual="ok", expected="ok", outcome="PASS", environment={}, evidence={})
        with self.assertRaisesRegex(ValueError, "historical rows"):
            snapshot_command("create", self.archive, other)
        self.assertEqual(self.archive.read_bytes(), before)
