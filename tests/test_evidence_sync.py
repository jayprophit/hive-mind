import json, sqlite3, tempfile, unittest
from pathlib import Path
from core.evidence_sync import Outbox, IngestionService, make_event, EvidenceSyncError, validate_event

class EvidenceSyncTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(); self.dir = Path(self.td.name)
        self.outbox = Outbox(str(self.dir / "outbox.sqlite3"))
        self.ing = IngestionService(str(self.dir / "results.sqlite3"), str(self.dir / "ledger.sqlite3"))
        self.payload = dict(repository="jayprophit/Agent-Bridge", outcome="PASS", expected="ci", actual="ci ok",
                            environment={"os": "Linux"}, evidence={"run": 1}, verification="reported")

    def tearDown(self):
        self.outbox.close(); self.ing.close(); self.td.cleanup()

    def event(self, eid="EVT-1", project="agent-bridge", **kw):
        p = dict(self.payload); p.update(kw)
        return make_event(event_id=eid, project_id=project, source="test", payload=p, created_at="2027-01-01T00:00:00Z")

    def test_event_validation_and_schema(self):
        e = self.event(); validate_event(e)
        with self.assertRaises(EvidenceSyncError): validate_event({"schema": "bad"})

    def test_outbox_persists_and_deduplicates(self):
        e = self.event()
        self.assertFalse(self.outbox.enqueue(e)["duplicate"])
        self.assertTrue(self.outbox.enqueue(e)["duplicate"])
        self.outbox.close(); self.outbox = Outbox(str(self.dir / "outbox.sqlite3"))
        self.assertEqual(len(self.outbox.pending()), 1)

    def test_idempotent_ingestion(self):
        e = self.event(); r1 = self.ing.ingest(e); r2 = self.ing.ingest(e)
        self.assertFalse(r1["duplicate"]); self.assertTrue(r2["duplicate"])
        self.assertEqual(r1["result_id"], r2["result_id"])
        self.assertEqual(len(self.ing.registry.query(repository="jayprophit/Agent-Bridge")), 1)

    def test_multiple_projects_queryable(self):
        self.ing.ingest(self.event("EVT-1", "agent-bridge"))
        self.ing.ingest(self.event("EVT-2", "ergynth", repository="jayprophit/Ergynth"))
        self.assertEqual(len(self.ing.registry.query(project_id="agent-bridge")), 1)
        self.assertEqual(len(self.ing.registry.query(project_id="ergynth")), 1)

    def test_failed_ingest_can_retry(self):
        from unittest import mock
        e = self.event("EVT-BAD")
        original = self.ing.registry.record
        calls = {"n": 0}
        def flaky(**kw):
            calls["n"] += 1
            if calls["n"] == 1: raise RuntimeError("temporary failure")
            return original(**kw)
        with mock.patch.object(self.ing.registry, "record", side_effect=flaky):
            with self.assertRaises(EvidenceSyncError): self.ing.ingest(e)
            self.assertEqual(self.ing.status("EVT-BAD")["status"], "failed")
            r = self.ing.ingest(e)
        self.assertFalse(r["duplicate"]); self.assertEqual(self.ing.status("EVT-BAD")["status"], "received")

    def test_duplicate_event_with_different_payload_rejected(self):
        e = self.event(); self.outbox.enqueue(e)
        changed = self.event(actual="different")
        with self.assertRaises(EvidenceSyncError): self.outbox.enqueue(changed)

    def test_outbox_redacts_secrets_before_storage(self):
        e = self.event(environment={"api_key": "secret123", "os": "Linux"}, evidence={"log": "Bearer abcdef123456"})
        self.outbox.enqueue(e)
        stored = self.outbox.pending()[0]
        raw = json.dumps(stored)
        self.assertNotIn("secret123", raw); self.assertNotIn("abcdef123456", raw)

    def test_project_mismatch_rejected(self):
        e = self.event("EVT-M", "agent-bridge", project_id="ergynth")
        with self.assertRaises(EvidenceSyncError): validate_event(e)

    def test_mark_failed_redacts_error_and_preserves_history(self):
        e = self.event(); self.outbox.enqueue(e)
        self.outbox.mark_failed("EVT-1", "token=supersecret failed")
        st = self.outbox.status("EVT-1")
        self.assertEqual(st["status"], "failed"); self.assertNotIn("supersecret", st["last_error"])
        self.assertEqual(len(self.outbox.history("EVT-1")), 1)
        self.assertFalse(self.outbox.mark_sent("EVT-1")["ok"])

    def test_interrupted_ingestion_reuses_deterministic_result(self):
        e = self.event("EVT-INT")
        r1 = self.ing.ingest(e)
        # Simulate ledger loss after result write, then retry same event.
        self.ing._db.execute("DELETE FROM sync_ledger WHERE event_id='EVT-INT'")
        r2 = self.ing.ingest(e)
        self.assertEqual(r1["result_id"], r2["result_id"])
        self.assertEqual(len(self.ing.registry.query(limit=None)), 1)

    def test_distinct_event_ids_with_same_payload_do_not_collapse(self):
        r1 = self.ing.ingest(self.event("EVT-A"))
        r2 = self.ing.ingest(self.event("EVT-B"))
        self.assertNotEqual(r1["result_id"], r2["result_id"])
        self.assertEqual(len(self.ing.registry.query(limit=None)), 2)

    def test_received_duplicate_with_changed_payload_rejected(self):
        e = self.event("EVT-SAME")
        self.ing.ingest(e)
        changed = self.event("EVT-SAME", actual="changed")
        with self.assertRaises(EvidenceSyncError): self.ing.ingest(changed)

    def test_transfer_history_append_only(self):
        e = self.event(); self.outbox.enqueue(e)
        self.outbox.mark_failed("EVT-1", "boom")
        with self.assertRaises(sqlite3.DatabaseError):
            self.outbox._db.execute("UPDATE outbox_transfers SET status='sent'")
        with self.assertRaises(sqlite3.DatabaseError):
            self.outbox._db.execute("DELETE FROM outbox_transfers")

    def test_restart_recovery_preserves_pending_and_received(self):
        e = self.event("EVT-RESTART")
        self.outbox.enqueue(e)
        self.outbox.close(); self.outbox = Outbox(str(self.dir / "outbox.sqlite3"))
        self.assertEqual(self.outbox.pending()[0]["event_id"], "EVT-RESTART")
        r = self.ing.ingest(e); self.ing.close()
        self.ing = IngestionService(str(self.dir / "results.sqlite3"), str(self.dir / "ledger.sqlite3"))
        r2 = self.ing.ingest(e)
        self.assertTrue(r2["duplicate"]); self.assertEqual(r["result_id"], r2["result_id"])

    def test_drain_marks_sent_and_failed(self):
        self.outbox.enqueue(self.event("EVT-OK"))
        self.outbox.enqueue(self.event("EVT-FAIL", outcome="BOGUS"))
        results = self.ing.drain(self.outbox)
        self.assertEqual(len(results), 2)
        self.assertEqual(self.outbox.status("EVT-OK")["status"], "sent")
        self.assertEqual(self.outbox.status("EVT-FAIL")["status"], "failed")
        self.outbox.retry("EVT-FAIL")
        self.assertEqual(self.outbox.status("EVT-FAIL")["status"], "pending")

if __name__ == "__main__": unittest.main()
