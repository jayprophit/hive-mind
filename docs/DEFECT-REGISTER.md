# Defect register — HM-F001 to HM-F012 remediation record

Status meanings: **remediated-in-code** = bounded mechanism + automated test added; does not imply external audit or production acceptance.

| ID | Finding | Root cause / risk | Remediation + evidence | Status |
|---|---|---|---|---|
| HM-F001 | Self-declared identities could be mistaken for authenticated | No token-backed identity in policy checks | `governance.IdentityStore` hashed tokens + `PolicyEngine.check` rejects unauthenticated; test `test_hm_f001_unauthenticated_identity_denied` | remediated-in-code |
| HM-F002 | Consensus could amplify correlated model errors | Unweighted belief in repeated identical claims | `collective_reason(..., correlations=...)` discounts grouped voters by √group size; test `test_hm_f002_correlated_consensus_discounted` | remediated-in-code |
| HM-F003 | Collective memory could leak across tenants | Single shared key space | `MemoryStore` tenant-scoped keys/put/get/query/export; test `test_hm_f003_memory_tenant_isolation` | remediated-in-code |
| HM-F004 | Research ingestion could introduce malicious instructions | External text treated as trusted data | `research.sanitize_untrusted` + injection-pattern quarantine; returned `never_execute_as_instruction`; test `test_hm_f004_research_ingestion_quarantines_instructions` | remediated-in-code |
| HM-F005 | Capability grants may not be enforced at every boundary | Policy decisions separated from callbacks | `PolicyEngine.guarded_call` authorizes/reserves before callback; test `test_hm_f005_boundary_enforcement_and_f009_export_redaction` | remediated-in-code |
| HM-F006 | Per-actor budgets may allow concurrent overspend | Non-atomic check-then-spend | `authorize_and_reserve` locked reservation ledger + commit/release; 30-thread test yields exactly 10 allowed for budget 10 | remediated-in-code |
| HM-F007 | Task dependencies may contain cycles/permanent blocks | No cycle reporting | `TaskBoard.cycles()` DFS detection included in schedule result; test `test_hm_f007_task_cycles_flagged` | remediated-in-code |
| HM-F008 | Worker interruption may produce duplicate execution | No lease/idempotency recovery model | `mesh.MeshScheduler` leases, checkpoints, interrupt recovery, duplicate-suppressed completion; test `test_hm_f008_mesh_leases_checkpoints_duplicate_suppression` | remediated-in-code (in-process model) |
| HM-F009 | Exports may expose restricted/sensitive metadata | Unfiltered recursive export | `governance.sanitize_export` removes credential keys and restricted records; `/api/export` sanitized; test included above | remediated-in-code |
| HM-F010 | Deterministic benchmark may overstate collective intelligence | Fixture could look like general evidence | Benchmark now returns `fixture_only: true`, `external_validation_required: true`; test `test_hm_f010_benchmark_labeled_fixture_only` | remediated-in-code |
| HM-F011 | Distributed workers may report inaccurate capabilities/telemetry | Self-reported telemetry unverified | `mesh.WorkerRegistry` separates self-reported vs measured telemetry, flags mismatches, energy summary measured-only; test `test_hm_f011_worker_telemetry_mismatch_and_energy` | remediated-in-code (in-process model) |
| HM-F012 | Research references may be unvalidated | Source refs accepted without checks | `research.source_authenticity` format check, never claims verified without evidence; ingest records `format_ok_unverified`; test `test_hm_f012_source_authenticity_never_claimed` | remediated-in-code |

## Additional findings HM-F013..HM-F024 (investigated this phase)

| ID | Finding | Remediation / investigation evidence | Status |
|---|---|---|---|
| HM-F013 | Correlation discount calibration | Discount remains an experimental heuristic; calibrated_confidence/independence_factor exposed; fixture tests only; empirical calibration open | investigated-in-code |
| HM-F014 | Collective confidence inflation | `calibrated_confidence` lowers confidence under correlated voters; `confidence_inflation_flag`; test F013/F014 | remediated-in-code |
| HM-F015 | Untrusted worker capability declarations | `declared_capabilities` vs `verified_capabilities`; discovery can require verified capabilities; test | remediated-in-code |
| HM-F016 | Stale/replayed worker telemetry | `report_telemetry` rejects stale timestamps, future timestamps and non-monotonic sequences; test | remediated-in-code |
| HM-F017 | Persistent multi-process budget consistency | SQLite WAL `DurableBudgetLedger` with BEGIN IMMEDIATE reserve/commit/release across connections; 20-thread test | remediated-in-code |
| HM-F018 | Checkpoint authenticity | Checkpoint digest binds task+worker+state; tampered/stolen checkpoint rejected; recovery verifies | remediated-in-code |
| HM-F019 | Cross-tenant knowledge leakage | Tenant-scoped keys/search/export/delete tests extend HM-F003 | remediated-in-code (tests) |
| HM-F020 | Research provenance/source independence | `source_independence` groups shared authors/sources; warns distinct labels do not prove statistical independence | investigated-in-code |
| HM-F021 | Agent collusion/correlated failures | Duplicate evidence-ref collusion flags + correlation discount; no claim of statistical independence | remediated-in-code |
| HM-F022 | Authenticated write-path coverage | Write endpoints intentionally disabled (405); threat model documented in `docs/WRITE-PATH-THREAT-MODEL.md`; no write path claimed | controlled-open |
| HM-F023 | Candidate-controlled qualification policies | Benchmark explicitly fixture-only; self-assessment not independent acceptance; independent reviewer required | open (policy) |
| HM-F024 | Distributed workload resource exhaustion | Mesh quotas enforce max units + max active tasks; queue/body limits remain for real deployment | remediated-in-code (model) |

## Additional investigation targets HM-F025..HM-F036 (P1b)

| ID | Finding | Evidence / current position | Status |
|---|---|---|---|
| HM-F025 | Declared model diversity not genuine independence | `mechanisms.model_diversity` groups by weights_hash/family/provider; warns shared lineage | investigated-in-code |
| HM-F026 | Confidence calibration on held-out data | `mechanisms.expected_calibration_error` (ECE) implemented + synthetic test; no held-out model eval yet | partial |
| HM-F027 | Incorrect majority / consensus failure | `escalation_required` on collusion/disagreement/low calibrated confidence; wrong-majority test escalates; does not claim correction | remediated-in-code (flag) |
| HM-F028 | Durable budgets across processes/restarts | Durable SQLite ledger; hosted independent-process tests passed Ubuntu+Windows (52846559890 / 52853864840); escalation: `mark_uncertain` holds capacity, evidence+actor gated `reconcile` commit/release; abrupt-kill test preserved; lease manager added separately | hosted-tested (reconciliation additions pending hosted) |
| HM-F029 | Atomic expired-lease recovery | `mesh.MeshScheduler.reclaim_expired` with fence increment; old worker completion rejected; test | remediated-in-code (model) |
| HM-F030 | Cryptographic worker identity evidence | P-256 prototype + Ed25519 provider on hosted; crypto workers require signed dispatch; signed request envelope (`hive.trust.request/v1`) with **DurableNonceStore SQLite** atomic replay prevention, restart/concurrency tests, `require_durable_nonce`; legacy auth inventory documented; security/shared trust qualification still open | remediated-in-code (trust integration open) |
| HM-F031 | Distributed memory consistency/conflicts | `MemoryStore.merge` tenant-scoped; same-version conflict preserved for review; newer applied; test | remediated-in-code |
| HM-F032 | Telemetry accuracy vs measured hardware | Existing self-vs-measured reconciliation (HM-F011); no physical hardware measurement in this runtime | open for physical |
| HM-F033 | Cross-provider outage/failover | `mechanisms.provider_failover` ordered chain + all-unavailable result; no live provider outage test | model-only |
| HM-F034 | Evidence provenance across federated agents | Research source groups + untrusted labels; no live federated provenance exchange yet | open |
| HM-F035 | Browser accessibility/responsive qualification | Static marker audit test (lang/viewport/aria/media/prefers-color-scheme); hosted Playwright not yet run | partial |
| HM-F036 | Independent benchmark reproducibility | Deterministic fixture equality test; no independent held-out dataset/scoring yet | partial |

## Hosted regression evidence

See `docs/HOSTED-QUALIFICATION.md`: hosted verify-repo runs `52795166499` (3c083967) and
`52807735415` (2b19de46) reported success (Linux/Windows smoke + live HTTP test; macOS
opt-in skipped). Hosted regression success is **not** independent defect closure;
all defects remain without independent acceptance (0/24 closed).

## P1g coordination hardening (HM-P1F-001..010 investigations)

| ID | Evidence / status |
|---|---|
| HM-P1F-001 | Budget reconciliation now requires authenticated IdentityStore actor token + authorised decision (`approve_commit`/`approve_release`); unauthenticated/mismatched rejected (test_p1f) |
| HM-P1F-002 | Reconciliation binds tenant/task/worker/provider_operation/currency/policy_version and evidence SHA-256 digest; partial expenditure supported; evidence-gated settle only |
| HM-P1F-003 | `lease.guarded_execute` enforces active lease + exact worker/fence immediately before local callback; stale worker blocked before side effect; downstream external providers still need idempotency/fence propagation |
| HM-P1F-004 | `trust.IdempotencyStore` durably records operation_id+request_digest; interrupted in-progress is not re-executed, digest conflict rejected, restart-safe completed result reuse |
| HM-P1F-006 | `hive_app/backup.py` SQLite online backup + integrity verify + restore; budget/lease restore test |
| HM-P1F-005/007/008/009/010 | Shared issuer lifecycle, full legacy removal, live federation, held-out multi-model evaluation, functional 19-view UI remain open |

## Closure criteria

Each item requires: bounded mechanism + regression test + hosted CI pass + independent reviewer acceptance for closure to `closed`. Current statuses remain `remediated-in-code` until independent review.
