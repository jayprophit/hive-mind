import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.repository_scan import scan_repository


class ScanTests(unittest.TestCase):
    def test_gap_hints_and_limit(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, "widget.py").touch()
            scan = scan_repository(root)
            self.assertEqual(scan["gap_hints"], ["no_root_readme", "no_python_test_filenames"])
            self.assertEqual(scan["unmatched_python_stems"], ["widget"])
            Path(root, "test_widget.py").touch()
            Path(root, "README.md").touch()
            scan = scan_repository(root)
            self.assertTrue(scan["complete"])
            self.assertFalse(scan["gap_hints"])
            self.assertFalse(scan["unmatched_python_stems"])
            for limit in (1, 0, True, float("nan")):
                with self.assertRaises(ValueError):
                    scan_repository(root, max_files=limit)

    def test_traversal_error_suppresses_absence_claims(self):
        def walk(root, onerror, followlinks):
            self.assertFalse(followlinks)
            onerror(PermissionError(13, "denied", str(Path(root, "tests"))))
            yield root, [], ["widget.py"]

        with patch("core.repository_scan.os.walk", walk):
            scan = scan_repository()
        self.assertFalse(scan["complete"])
        self.assertEqual(scan["traversal_errors"], [{"path": "tests", "errno": 13}])
        self.assertFalse(scan["gap_hints"])
        self.assertFalse(scan["unmatched_python_stems"])
