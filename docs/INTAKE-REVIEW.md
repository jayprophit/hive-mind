# Research package review

The preview extends WP-HM-002. The four digits in RI, REQ-RI and WP-RI
link each source, proposed requirement and work package. Existing milestone
identifiers remain unchanged. This review covers the inspected modules only.

| Work package | Existing implementation | Remaining test or change |
| --- | --- | --- |
| WP-RI-0006 | PolicyEngine checks identity, grants and revocation (HM-F001, HM-F005). | This change adds a local P0/P1 owner checklist and durable failure history. Independent review pending. |
| WP-RI-0002 | WP-HM-006 bridge adapter exposes submit_task. | Exercise a typed round trip and denied grant with a local transport. |
| WP-RI-0003 | record_verification stores an evidence reference. | Recompute an artefact digest and bind it to a command and revision. |
| WP-RI-0009 | TaskBoard uses a task ID key. | Verify replay identity across sources and retries. |
| WP-RI-0010 | The bridge adapter exposes HTTP operations. | Test grouping by resolved problem type across translated messages. |
| WP-RI-0001 | TaskBoard holds attempts and checkpoints in memory. | Rebuild task state after an interrupted attempt. |
| WP-RI-0005 | generate_proposal links source and requirement. | Link test, revision, artefact and acceptance records. |
| WP-RI-0004 | TaskBoard stores a single local value per ID. | Compare replicated updates in both orders and retain verification attempts. |

## Local checklist

Run `python -m unittest discover -s tests -p test_intake_gate.py -v` from the
repository root. The fixture uses temporary identities and a test database.
It exercises seed_plan, proposal selection, policy checks, SQLite persistence and
history after reopening. Test approval conveys no project authority.

The trusted host configures IntakeGate with a private file path, an authenticated
PolicyEngine and the owner identity. For each review it supplies the priority,
owner credential and explicit decision outside the research data. Require a grant
scoped to the priority and package, e.g. `intake.review:P0:WP-RI-0006`.
Keep these inputs under trusted host control.
Review loads the canonical proposal and records its SHA-256, decision and reasons.
The digest identifies the proposal reviewed. It provides no build attestation.

Only blocked and awaiting_independent_review outcomes exist. Storage errors
propagate. The local SQLite history requires trusted storage.
No approval is reused. No proposal is accepted, dispatched or marked verified.
