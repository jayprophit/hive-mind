import unittest
from core.cloud_resources import CloudResourceRegistry, CloudRegistryError


def resource(**kw):
    base = dict(id="CLOUD-001", provider="github-actions", resource="hosted runners",
                repository="jayprophit/hive-mind", purpose="platform qualification",
                alternative="local runner", expenditure_class="permanent_free",
                status="candidate", evidence_ref="", acceptor="")
    base.update(kw)
    return base


class CloudResourceTests(unittest.TestCase):
    def test_add_and_serialise_deterministic(self):
        a = CloudResourceRegistry([resource()])
        b = CloudResourceRegistry([resource()])
        self.assertEqual(a.serialise(), b.serialise())
        self.assertEqual(a.validate(), {"valid": True, "entries": 1})

    def test_missing_fields_rejected(self):
        e = resource(); del e["alternative"]
        with self.assertRaises(CloudRegistryError):
            CloudResourceRegistry([e])

    def test_duplicate_id_rejected(self):
        r = CloudResourceRegistry([resource()])
        with self.assertRaises(CloudRegistryError):
            r.add(resource())

    def test_paid_trial_cannot_be_approved(self):
        for cls in ("paid", "trial", "credit"):
            r = CloudResourceRegistry([resource(id="C-"+cls, expenditure_class=cls)])
            with self.assertRaises(CloudRegistryError):
                r.transition("C-"+cls, "approved")

    def test_secrets_rejected(self):
        with self.assertRaises(CloudRegistryError):
            CloudResourceRegistry([resource(secrets_in_registry={"token": "x"})])

    def test_qualified_states_need_evidence(self):
        r = CloudResourceRegistry([resource(status="candidate")])
        r.transition("CLOUD-001", "approved")
        r.transition("CLOUD-001", "configured")
        r.transition("CLOUD-001", "connected")
        with self.assertRaises(CloudRegistryError):
            r.transition("CLOUD-001", "tested")

    def test_independent_acceptance_needs_acceptor(self):
        r = CloudResourceRegistry([resource(status="tested", evidence_ref="ci:123")])
        with self.assertRaises(CloudRegistryError):
            r.transition("CLOUD-001", "independently_accepted")

    def test_valid_lifecycle(self):
        r = CloudResourceRegistry([resource()])
        for status in ("approved", "configured", "connected"):
            r.transition("CLOUD-001", status)
        r._entries["CLOUD-001"]["evidence_ref"] = "ci:1"
        r.transition("CLOUD-001", "tested")
        r2 = CloudResourceRegistry([resource(status="tested", evidence_ref="ci:1", acceptor="reviewer-1")])
        self.assertEqual(r2.transition("CLOUD-001", "independently_accepted")["status"], "independently_accepted")

    def test_invalid_transition_rejected(self):
        r = CloudResourceRegistry([resource()])
        with self.assertRaises(CloudRegistryError):
            r.transition("CLOUD-001", "connected")


if __name__ == "__main__":
    unittest.main()
