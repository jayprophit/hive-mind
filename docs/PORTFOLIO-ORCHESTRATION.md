# Portfolio orchestration and Projects Pi handoff

Owner direction recorded 2027-01-01. This supersedes the earlier proposal to retire Hive Mind after communication-bridge absorption. Projects is a portfolio-wide Pi chat, not a repository. Do not create a Projects repository.

## Responsibilities

| Component | Responsibility |
|---|---|
| Jonathan Powell | Owner; approves consequential decisions, merges, releases and spend |
| Projects Pi chat | Interim owner-facing portfolio coordination, requirements, review and handoff |
| Hive Mind | Intended permanent portfolio coordination and evidence/status aggregation |
| Agent-Bridge | Existing authorised engineering execution service and capability registry |
| Agent-Bridge-Comm | Existing versioned communication, acknowledgement and delivery evidence |
| Aetherius ONE | User-facing engineering workspace and harness |
| Ergynth | Engineering workflow and qualification integration |
| Genesis | Model/intelligence provider; independent evaluation before substitution |

Hive Mind should reuse its existing collective task board, governance, and Agent-Bridge integration instead of creating a parallel execution engine. Projects Pi chat can submit owner-reviewed work requests and read status through the existing approved interface when connected. It must remain a manual, owner-facing fallback until the connection has been qualified. This document is a responsibility and handoff contract, not a claim that any service is deployed or that a transport is operational.

## Shared workspace

Primary environment: Jubilant Fishstick (4 cores, 16 GB RAM, 32 GB storage).

[Open shared workspace](https://jubilant-fishstick-6vx4g9gj5prf56jr.github.dev/?workspace=%2Fworkspaces%2Fgenesis-portfolio%2FActive.code-workspace).

Portfolio root: /workspaces/genesis-portfolio. Keep Special Sniffle intact until migration and preservation have been verified. Repository checkouts remain separately versioned; the shared machine is not a shared authorization boundary.

The current 12 active checkout names reported by the owner-facing environment are:

- Genesis
- Agent-Bridge
- agent-bridge-comm
- hive-mind
- Aetherius_One
- Ergynth
- Aetherius-OS
- Materials-Atlas-Table-Codex---MAT
- financial-system-build
- passive-incomes
- 3D-Blockchain
- ai-supply-chain

Confirm actual paths, remotes and exact commits before use. The portfolio catalogue is an inventory; catalogue discovery is not development or release completion.

## Work and evidence handoff

Use the existing communication protocol where qualified; otherwise use a manual reviewable handoff. Each work record should contain:

- Stable work/requirement ID; repository and exact base commit; dependencies.
- Owner-approved scope, acceptance criteria and any external approval gate.
- Candidate branch and exact result commit, if one exists.
- Build/test outcomes including environment, toolchain, exact head, CI run or local evidence location.
- Blockers, remediation attempts, independent review status and remaining work.

Keep implementation, local tests, hosted CI, independent acceptance, owner approval and merge/release as distinct states. Do not infer successful execution from a message acknowledgement, an installed tool, a plan or a green check on a superseded commit. Never publish credentials, sensitive logs, workspace secrets or private artifacts as handoff evidence.

## Portable portfolio work history

Every authorised work item has one permanent ID and a canonical record. Reuse the existing TaskBoard, MemoryStore, governance and Agent-Bridge-Comm delivery records where applicable rather than introducing another execution queue or duplicating source records. Reconcile existing IDs and provenance before importing earlier history. Preserve conflicting observations for review, rather than silently replacing them.

Use a stable work identity (repository, requirement ID and reviewed scope); base and result commits identify revisions, not new requirements. Check existing requirements, active work, branches and PRs before assigning a new item. If work already exists, reuse its ID and document the handoff. Intentional independent review/reproduction is a separate attempt linked to the same item, not duplicate implementation. Existing authorised work ownership and coordination controls remain in force.

Record **every attempt**: successful, failed, blocked, skipped, cancelled, or not run. Append a new attempt on retry or changed revision; retain earlier failures and the links to their remediation. Record whether the result was native, cross-compiled, emulated, mocked, static analysis, or a synthetic fixture. Keep exact source revision, run identity, environment/toolchain, outcome, evidence reference, and blocker/reason when applicable. Never treat skipped, mocked, pending or old-head results as live qualification. A new success does not erase a previous failure, and a result that lacks evidence stays unverified. The portable [work record schema](PORTFOLIO-WORK-RECORD.schema.json) describes an interchange format for review; it is not a claim that live ingestion or deduplication is implemented.

| Surface | Intended view of the same record |
|---|---|
| Obsidian | Linked requirements, decisions, handoff summaries, failures and lessons learned |
| Graphify | Code and knowledge relationships, dependencies, impact and related work; rebuild from reviewed sources |
| TODO / AGENTS handoff | Remaining tasks, acceptance criteria, blockers and references to work IDs |
| Grafana / Hive Mind dashboard | Derived status, pass/fail/blocked counts, freshness and qualification coverage |
| GitHub | Versioned source changes, issues, PRs and exact-head CI evidence |
| Agent-Bridge-Comm | Reviewed handoff and acknowledgement references; a delivery receipt is not implementation evidence |
| Mail (where configured and authorised) | Sanitised notification and handoff summaries with record IDs, never the authoritative work store |

These are projections, not independent copies of the authoritative status. Maintain a clear freshness marker and reconcile disagreement against source evidence. Keep private records and sensitive artifacts under their existing access/retention policies; only share redacted references approved for the recipient. Do not publish internal mail, credentials, or raw identifying data to public repositories or decentralized ledgers.

### Model-independent continuation and Genesis pipeline

A replacement AI assistant receives the same authorised, versioned work record, repository/base/head, decisions, unresolved issues, test history and acceptance gates. It can resume the approved engineering scope without requiring the original model's conversation or hidden reasoning. Model/provider identity and version should be recorded when known; unknown is valid. The model does not acquire new permissions or approval authority by reading a record.

For Genesis, this history can provide retrieval context, reproducible evaluation cases and a candidate learning corpus. Keep evidence/reference retrieval separate from model training, and distinguish a training experiment from a verified improvement. Review ownership, licence, sensitive data, consent, retention and dataset provenance before any export or fine-tuning. Preserve failures and correction history for evaluation; do not automatically treat every AI output or successful test as high-quality training data. Genesis remains a consumer of the same versioned handoff contract when independently qualified; replacing a model must not require replacing the engineering record.

## Integration qualification gates

1. Review current Hive Mind collective and governance functionality; retain existing controls. Reconcile the open PRs against their current base without overwriting others' work.
2. Review Agent-Bridge's and Agent-Bridge-Comm's current interfaces and exact-head qualification. Preserve capability checks, authorization, isolation, message integrity and acknowledgements.
3. Demonstrate an owner-reviewed, non-mutating status handoff from Projects Pi chat to Hive Mind and back through the approved interface using a synthetic work record. Verify the record and its provenance; keep live job dispatch disabled until separately approved and qualified.
4. Demonstrate a synthetic work record with a failed attempt followed by a passing retry; independently review that both attempts remain visible and that re-import does not create duplicate work. Compare the projections when available; label unconnected views as pending.
5. Verify a local full-stack health/status build on the shared environment using existing repository tests. Report frontend/backend, platform and decentralized support as separate evidence categories.
6. Only claim that Hive Mind is the active portfolio orchestrator once this handoff and its independent review are complete. Until then, Projects Pi remains the interim coordinator.

## Portfolio priorities and constraints

Primary sequence: Agent-Bridge and Agent-Bridge-Comm, Hive Mind, Aetherius ONE, Ergynth, Genesis. Work on other active repositories when dependency work is needed; preserve separate evidence and ownership. Use isolated feature branches and worktrees, reviewed changes, and explicit release approval. Never treat the shared Codespace as authorization to use unrelated repos, services or credentials. No additional paid resources; confirm remaining allowance before any billable operation. Preserve existing work, licences, independent acceptance and genuine security gates, and keep heavy builds within the shared resource capacity.

Cross-platform qualification must distinguish native tests, emulated tests, cross-compilation, mocks and unsupported targets. No single Linux Codespace demonstrates every OS or device.

## Read-only record audit pilot

Run with Python and the optional `jsonschema` validation package available:

```sh
python3 -c "import jsonschema"
python3 -m unittest discover -s tests -p test_portfolio_record_audit.py -v
python3 scripts/portfolio_record_audit.py docs/PORTFOLIO-WORK-RECORD.example.json docs/PORTFOLIO-WORK-RECORD.example.json
```

The auditor consumes explicitly supplied record files, counts identical replays once, refuses conflicting snapshots and different IDs for the same repository/requirement/scope, validates retry links, and retains every outcome. Synthetic and non-synthetic outcomes are reported separately; structural validation does not prove evidence or acceptance. No record is modified. The optional dependency is not required for the existing stdlib runtime; skipped tests do not qualify the pilot. Live persistence and dashboard/communication projections remain separate integration work.

## Hosted CI observations

`reported_ci` records the conclusion retrieved from a hosted workflow at an exact revision, not direct reproduction or native platform coverage. Use its original run identity and evidence reference; do not infer independent acceptance, release readiness, or current-base compatibility. Preserve local merge analysis separately as `static_analysis` and use distinct attempt IDs for blocked and conflicting results. Provisional observations keyed by repository/PR must be reconciled with existing requirement IDs before they contribute to completion accounting. Do not publish private diagnostic logs or credential-bearing material.

## Structural closure and synthetic observations

A `closed` record must contain an accepted review state, approved owner state, an exact result revision, no remaining work and a non-synthetic passing attempt at that result revision. These are consistency checks on reported metadata, not proof that a review or approval occurred, that an attempt was independently reproduced, or that a release is ready. Every audit still reports `qualification_claimed: false`. An attempt labelled `synthetic` is counted in synthetic outcomes even when its parent work record describes real work; real records can retain synthetic fixtures without inflating non-synthetic pass counts. Other modes retain their explicit labels; a reported CI or mocked observation is not native qualification.

## Repository roadmap source crosswalk

See [the source index and master roadmap](portfolio/README.md), including all 12 active projects, pinned native registries and explicit reconciliation gaps. The structural validator verifies IDs, dependency links and count integrity; it does not assert completion, independent acceptance or live execution. Use source-local observations as pointers to reviewed work records, not as new task identities.
