import json
import unittest

from core.research_intake import IntakeError, ResearchIntake
from hive_app.intake_plan import SEED, preview, seed_plan


class IntakePlanTests(unittest.TestCase):
    def setUp(self):
        self.entries = json.loads(SEED.read_text(encoding="utf-8"))["entries"]

    def test_fiction_decision_enforced_on_add(self):
        for decision in ("experiment", "adopt_pattern"):
            with self.assertRaises(IntakeError):
                ResearchIntake([dict(self.entries[6], decision=decision)])

    def test_invalid_metadata(self):
        for change in ({"source_ref": "  "}, {"license_review": True},
                       {"verified_fact": "false"}, {"verified_fact": True, "reliability": "unverified"},
                       {"effort": 0}, {"impact": True}, {"risk": 6}):
            with self.subTest(change=change), self.assertRaises(IntakeError):
                preview([dict(self.entries[0], **change)])

    def test_preview_order_and_coverage(self):
        plan = seed_plan()
        self.assertEqual(plan, preview(reversed(self.entries)))
        self.assertTrue(plan["preview_only"])
        self.assertEqual([h["id"] for h in plan["held"]], ["RI-0007", "RI-0008"])
        self.assertEqual(len(plan["packages"]), 8)
        sources = {e["id"]: e for e in self.entries}
        self.assertEqual({p["origin_signal"] for p in plan["packages"]},
                         set(sources) - {"RI-0007", "RI-0008"})
        for package in plan["packages"]:
            key = package["origin_signal"]
            self.assertEqual(package["requirement_id"], "REQ-" + key)
            self.assertEqual(package["work_package_id"], "WP-" + key)
            self.assertEqual(package["origin_source_ref"], sources[key]["source_ref"])
            self.assertTrue(package["experiment_plan"]["requires_human_approval"])
            self.assertFalse(package["is_verified_discovery"])
            self.assertEqual(package["verification_status"], "not_started")

    def test_no_implicit_promotion(self):
        for change in ({"id": "RI-9000"}, {"decision": "reject"},
                       {"decision": "needs_legal_review"}, {"reliability": "unverified"},
                       {"source_type": "vendor_claim"}):
            self.assertFalse(preview([dict(self.entries[0], **change)])["packages"])

    def test_held_records_do_not_support_other_proposals(self):
        first, related = self.entries[0], self.entries[8]
        self.assertEqual(preview([first, related])["packages"][-1]["related_signals"], ["RI-0009"])
        result = preview([first, dict(related, decision="reference_only")])
        self.assertEqual(result["packages"][0]["related_signals"], [])
