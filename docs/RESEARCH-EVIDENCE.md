# Offline research evidence review

Run `python -m unittest discover -s tests -p test_research_evidence.py -v`.
This integration branch starts at PR #14 (which includes #13) and reuses the
two unchanged files from PR #15 at d18449f4612cfd3252bbe63134f29fc1723751bf.
Reconcile dependencies before merging. No upstream PR is accepted by this test.

## Trust and data flow

1. A trusted host constructs one ResearchEvidence session per canonical seed
   package and revision. Supply an IntakeGate, complete producer IDs including
   implementers and executors, and independently verified identity-to-domain
   mappings. Use stable IDs. The owner is included automatically.
2. Call review with a P0/P1 owner decision. A blocked attempt stays in the
   history. prepare only builds a BridgeClient envelope. It never executes it.
3. receive expects normalised claims plus an external proof. The claims are
   authority (Agent-Bridge), commit, task_id, envelope_sha256, receipt_id and
   outcome (passed or failed). This is a local adapter contract. The injected
   verifier must authenticate the original receipt and bind all six fields to
   the supplied canonical JSON bytes. Without it the workflow stops here.
   Keep original proof material under the receipt ID in trusted storage.
4. A trusted runner supplies the test and build bytes, pinned expected SHA-256
   hex digests, result flags and references. No paths are opened. A failed
   execution or invalid digest requires a fresh review. No automatic retries.
5. Only after both checks pass may a separate reviewer submit evidence. An
   external administrator must grant intake.accept:<head>:<evidence SHA-256>
   to the authenticated reviewer for this exact history and evidence. No
   grant is created by this module. The review conclusion is local to this
   work package. It cannot approve a PR, release, or dispatch.
6. Store snapshot() in protected storage and retain its head independently.
   ProvenanceRegistry(records).verify_chain(expected_head=trusted_head)
   checks history consistency. Never treat an arbitrary imported status or
   acceptor string as proof of independent approval.

## Qualification still required

The supplied tests use synthetic receipts, local test principals and simulated
domain assignments. No production receipt verifier or identity directory is
bundled. A real host must verify the producer roster, reviewer separation and
evidence sources outside the session. The session is single-writer and in
memory. Snapshot verification does not resume execution. Only checklist
attempts are persisted automatically by IntakeGate. Live dispatch stays off.
