"""Hosted-runner-only genuine multi-process qualification tests."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@unittest.skipIf(sys.platform == "ios", "iOS Python sandbox has no subprocess support")
class MultiProcessQualificationTests(unittest.TestCase):
    def test_hm_f017_f028_real_independent_processes_share_budget(self):
        import subprocess
        with tempfile.TemporaryDirectory() as td:
            db = str(Path(td) / "budget.sqlite3")
            setup = subprocess.run(
                [sys.executable, "-c",
                 "import sys; sys.path.insert(0, sys.argv[1]);"
                 "from hive_app.governance import DurableBudgetLedger as L;"
                 "print(L(sys.argv[2]).set_budget('a1', 5))",
                 str(ROOT), db],
                capture_output=True, text=True, timeout=30, check=True)
            self.assertIn("limit", setup.stdout)
            code = (
                "import sys; sys.path.insert(0, sys.argv[1]);\n"
                "from hive_app.governance import DurableBudgetLedger as L\n"
                "led = L(sys.argv[2])\n"
                "r = led.reserve('a1', 1)\n"
                "if r.get('allowed'):\n"
                "    led.commit(r['reservation_id'], 1)\n"
                "print('ALLOWED' if r.get('allowed') else 'DENIED:' + str(r.get('error')))\n"
            )
            procs = [subprocess.Popen([sys.executable, "-c", code, str(ROOT), db],
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                     for _ in range(20)]
            outputs = []
            for p in procs:
                out, err = p.communicate(timeout=60)
                self.assertEqual(p.returncode, 0, err[:300])
                outputs.append(out.strip())
            allowed = sum(1 for o in outputs if o == "ALLOWED")
            self.assertEqual(allowed, 5, outputs)
            status = subprocess.run(
                [sys.executable, "-c",
                 "import sys,json; sys.path.insert(0, sys.argv[1]);"
                 "from hive_app.governance import DurableBudgetLedger as L;"
                 "print(json.dumps(L(sys.argv[2]).status('a1')))",
                 str(ROOT), db], capture_output=True, text=True, timeout=30, check=True)
            st = json.loads(status.stdout)
            self.assertEqual(st["spent"], 5.0)
            self.assertEqual(st["reserved"], 0.0)


if __name__ == "__main__":
    unittest.main()
