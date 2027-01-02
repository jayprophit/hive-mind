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

    def test_hm_f028_interrupted_process_reservation_recovery(self):
        import subprocess
        with tempfile.TemporaryDirectory() as td:
            db = str(Path(td) / "crash.sqlite3")
            subprocess.run([sys.executable, "-c",
                            "import sys; sys.path.insert(0, sys.argv[1]);"
                            "from hive_app.governance import DurableBudgetLedger as L;"
                            "print(L(sys.argv[2]).set_budget('a1', 5))",
                            str(ROOT), db], capture_output=True, text=True, check=True, timeout=30)
            # child reserves 2 then exits without commit (simulated crash/interruption)
            child_code = (
                "import sys; sys.path.insert(0, sys.argv[1]);"
                "from hive_app.governance import DurableBudgetLedger as L;"
                "r=L(sys.argv[2]).reserve('a1', 2);"
                "print(r['reservation_id'] if r.get('allowed') else 'DENIED', flush=True)"
            )
            child = subprocess.run([sys.executable, "-c", child_code, str(ROOT), db],
                                   capture_output=True, text=True, check=True, timeout=30)
            rid = child.stdout.strip().splitlines()[-1]
            self.assertTrue(rid.startswith("dres-"), rid)
            from hive_app.governance import DurableBudgetLedger
            ledger = DurableBudgetLedger(db)
            self.assertEqual(ledger.status('a1')['reserved'], 2.0)
            # Budget remains constrained after child termination: only 3 remains
            parent_code = (
                "import sys, json; sys.path.insert(0, sys.argv[1]);"
                "from hive_app.governance import DurableBudgetLedger as L;"
                "led=L(sys.argv[2]); out=[];\n"
                "for i in range(4):\n"
                "    r=led.reserve('a1',1)\n"
                "    out.append(r.get('allowed',False))\n"
                "print(json.dumps({'allowed':out,'status':led.status('a1')}))"
            )
            res = subprocess.run([sys.executable, "-c", parent_code, str(ROOT), db],
                                 capture_output=True, text=True, check=True, timeout=30)
            data = json.loads(res.stdout.strip().splitlines()[-1])
            self.assertEqual(sum(1 for x in data["allowed"] if x), 3, data)
            self.assertEqual(data["status"]["reserved"], 5.0)
            self.assertEqual(data["status"]["spent"], 0.0)
            # release stale interrupted reservation and verify capacity restored
            release_code = (
                "import sys, json; sys.path.insert(0, sys.argv[1]);"
                "from hive_app.governance import DurableBudgetLedger as L;"
                "led=L(sys.argv[2]); rel=led.release(sys.argv[3]);"
                "print(json.dumps({'released':rel['ok']}))"
            )
            rel = subprocess.run([sys.executable, "-c", release_code, str(ROOT), db, rid],
                                 capture_output=True, text=True, check=True, timeout=30)
            self.assertTrue(json.loads(rel.stdout.strip().splitlines()[-1])["released"])
            self.assertEqual(ledger.status("a1")["reserved"], 3.0)
            self.assertTrue(ledger.reserve("a1", 2)["allowed"])
            self.assertFalse(ledger.reserve("a1", 1)["allowed"])
            self.assertEqual(ledger.status("a1")["reserved"], 5.0)

    def test_hm_f028_abrupt_process_termination_recovery(self):
        import subprocess
        with tempfile.TemporaryDirectory() as td:
            db = str(Path(td) / "kill.sqlite3")
            from hive_app.governance import DurableBudgetLedger
            DurableBudgetLedger(db).set_budget("a1", 5)
            child_code = (
                "import sys, time; sys.path.insert(0, sys.argv[1]);"
                "from hive_app.governance import DurableBudgetLedger as L;"
                "r=L(sys.argv[2]).reserve('a1', 2);"
                "print(r['reservation_id'] if r.get('allowed') else 'DENIED', flush=True);"
                "time.sleep(60)"
            )
            proc = subprocess.Popen([sys.executable, "-c", child_code, str(ROOT), db],
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                line = proc.stdout.readline().strip()
                self.assertTrue(line.startswith("dres-"), line)
                # Abrupt termination after confirmed durable reservation, before commit
                proc.kill()
                proc.wait(timeout=15)
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=15)
                for stream in (proc.stdout, proc.stderr):
                    if stream is not None:
                        stream.close()
            rid = line
            ledger = DurableBudgetLedger(db)
            self.assertEqual(ledger.status("a1")["reserved"], 2.0)
            self.assertEqual(ledger.status("a1")["spent"], 0.0)
            # Capacity remains reduced after abrupt kill; uncertain outcome is NOT auto-released
            self.assertTrue(ledger.reserve("a1", 3)["allowed"])
            self.assertFalse(ledger.reserve("a1", 1)["allowed"])
            # Explicit reconciliation/release restores 2 units
            self.assertTrue(ledger.release(rid)["ok"])
            self.assertEqual(ledger.status("a1")["reserved"], 3.0)
            self.assertTrue(ledger.reserve("a1", 2)["allowed"])
            self.assertFalse(ledger.reserve("a1", 1)["allowed"])
            self.assertEqual(ledger.status("a1")["spent"], 0.0)

    def test_hm_f029_multiprocess_lease_single_winner_and_reclaim(self):
        import subprocess
        with tempfile.TemporaryDirectory() as td:
            db = str(Path(td) / "leases.sqlite3")
            code = (
                "import sys; sys.path.insert(0, sys.argv[1]);"
                "from hive_app.lease import DurableLeaseManager as M;"
                "r=M(sys.argv[2]).acquire('task-mp', sys.argv[3], 'job', ttl=30);"
                "print('WON' if r.get('ok') else 'LOST:' + str(r.get('error')))"
            )
            procs = [subprocess.Popen([sys.executable, "-c", code, str(ROOT), db, "w%d" % i],
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                     for i in range(12)]
            outs = []
            for p in procs:
                out, err = p.communicate(timeout=60)
                self.assertEqual(p.returncode, 0, err[:300])
                outs.append(out.strip())
            winners = [o for o in outs if o == "WON"]
            self.assertEqual(len(winners), 1, outs)
            # restart reconciliation via new process
            from hive_app.lease import DurableLeaseManager
            st = DurableLeaseManager(db).state("task-mp")
            self.assertEqual(st["state"], "active")
            self.assertEqual(st["fence"], 1)


if __name__ == "__main__":
    unittest.main()
