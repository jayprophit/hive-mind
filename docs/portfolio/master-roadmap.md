# Hive Mind — Master portfolio build roadmap

**Version:** planning baseline 1 · 2027-01-01  
**Scope:** 12 active repositories, 121 milestone groups, 487 provisional sub-work items; 12 common qualification stages. All milestones begin **unassessed** until reconciled against canonical source requirements. This is a proposed work breakdown, not a claim that these groups exhaust all source requirements or that any has been accepted.

## Owner direction

Hive Mind is the intended permanent portfolio coordinator. Projects Pi is the interim owner-facing conversation, not a repository. Use existing work, evidence and approval records; do not create a parallel execution queue or change permissions. Act only within reviewed scope; authorised agents remain responsible for producing and independently validating evidence. Maintain £0 additional expenditure. Development, integration and release are different gates.

Shared environment: [Jubilant Fishstick](https://jubilant-fishstick-6vx4g9gj5prf56jr.github.dev/?workspace=%2Fworkspaces%2Fgenesis-portfolio%2FActive.code-workspace) — 4 cores, 16 GB RAM, 32 GB storage; portfolio root `/workspaces/genesis-portfolio`. Inspect current resources before heavy work; proposed reserve 4 GiB. Preserve Special Sniffle and existing uncommitted work until verified migration.

## Build order and critical path

| Order | Project | Repository | Default branch | Responsibility |
|---|---|---|---|---|
| 0 | Portfolio foundation | Hive Mind + existing project registers | — | Scope, baseline, evidence, standard gates, human review |
| 1 | Agent-Bridge | [Agent-Bridge](https://github.com/jayprophit/Agent-Bridge) | `main` | Authenticated, provider-neutral engineering interface; reviewed local/offline build and verification services. |
| 2 | Agent-Bridge-Comm | [agent-bridge-comm](https://github.com/jayprophit/agent-bridge-comm) | `main` | Versioned, durable communication, status, handoffs and review evidence. |
| 3 | Hive Mind | [hive-mind](https://github.com/jayprophit/hive-mind) | `main` | Permanent portfolio coordinator and authoritative engineering history. |
| 4 | Aetherius ONE | [Aetherius_One](https://github.com/jayprophit/Aetherius_One) | `main` | Engineering workspace, IDE, harness, visual creation and verification interface. |
| 5 | Ergynth | [Ergynth](https://github.com/jayprophit/Ergynth) | `main` | Governed business and engineering workflow interface with evidence-backed operations. |
| 6 | Genesis | [Genesis](https://github.com/jayprophit/Genesis) | `main` | Persistent intelligence, separately qualified native model subsystem, identity and memory. |
| 7 | Aetherius OS | [Aetherius-OS](https://github.com/jayprophit/Aetherius-OS) | `master` | Original operating-system ecosystem and device platform. |
| 8 | Materials Atlas Table Codex | [Materials-Atlas-Table-Codex---MAT](https://github.com/jayprophit/Materials-Atlas-Table-Codex---MAT) | `main` | Scientific atlas, local-first reader, structured research and materials data. |
| 9 | 3D+ Blockchain | [3D-Blockchain](https://github.com/jayprophit/3D-Blockchain) | `main` | Authenticated graph ledger with main chain, arbitrary connections, content-addressed references and explorer. |
| 10 | Financial AI System | [financial-system-build](https://github.com/jayprophit/financial-system-build) | `main` | Deterministic financial recordkeeping, risk controls and simulation; live actions separately gated. |
| 11 | AI Supply Chain | [ai-supply-chain](https://github.com/jayprophit/ai-supply-chain) | `main` | Local-first supply-chain system covering varied commerce and goods/services flows. |
| 12 | Passive Incomes | [passive-incomes](https://github.com/jayprophit/passive-incomes) | `main` | Reusable product factory and commercial readiness pipeline; distinguish ideas from accepted products. |

**Critical path:** shared foundation → Agent-Bridge + Comm (compatible work in parallel) → Hive Mind coordination → Aetherius ONE workspace/harness → Ergynth reviewed workflow → core engineering demonstration `HMP-P07` → Genesis native-model evaluation and owner substitution decision `HMP-P08` → remaining product integration → independent release decisions and ongoing maintenance.

Genesis corpus/model research, MAT scientific work and low-risk independent product improvements may proceed early if genuinely independent and resource-compatible. 3D+ Blockchain proof-of-concept interfaces may be evaluated early where needed, but speculative network/economic research must not block the core. Sequence 7–12 is recommended after the core; scope/dependency-approved parallel work is allowed. A milestone's dependencies govern completion evidence, not every preliminary task.

The stage order is a proposed dependency plan. Existing source identities and approvals take precedence. If a milestone is already evidenced, reconcile it rather than rebuild. New HMP IDs are planning group IDs, never replacements for permanent requirement/defect/batch IDs. The companion JSON is data for reviewed import/crosswalk, not a runnable agent dispatch configuration.

## Twelve common qualification stages for every applicable requirement

| Stage | Phase | Minimum evidence before advancing |
|---|---|---|
| S00 | Scope and source recovery | Recover canonical source IDs, approved scope, provenance and baseline; record missing/contradicted requirements. |
| S01 | Requirements and acceptance criteria | Review functional/non-functional criteria and dependencies, risks, owner decisions and measurable expected results. |
| S02 | Design and ownership | Approve modular, versioned interfaces, reuse analysis, design/UX, data ownership, security and licence boundaries. |
| S03 | Environment and baseline | Record exact revisions/toolchains, reproducible setup, fixtures, resource reserve and existing build/test outcomes. |
| S04 | Implementation | Implement reviewed bounded changes with traceability, original assets, unit tests, source control and rollback plan. |
| S05 | Integration | Verify interfaces, migrations, UI/backend and applicable decentralised design, error/recovery and offline flows. |
| S06 | Build and functional verification | Run exact-head relevant build, unit, integration, UI and regression tests; classify skip/fail and unavailable evidence. |
| S07 | Defensive assurance | Review permissions, privacy, data integrity, dependency/secret/malware scan summaries, licence and supply-chain provenance. |
| S08 | Platform and quality | Qualify applicable OS/devices; label native/emulated/cross-compiled/mocked; test accessibility, performance and resource usage. |
| S09 | Documentation and operational readiness | Verify install/upgrade/rollback, backup/restore, support, onboarding and user-facing limits; publish candidate and read back. |
| S10 | Independent review and acceptance | Independent exact-revision reproduction, review of evidence, defect resolution and acceptance criteria; no self-acceptance. |
| S11 | Owner release and maintenance | Owner decision for merge/release/external effects; verify release artifact, supported scope and maintenance; preserve earlier evidence. |

## Blocker triage and prioritisation (Projects Pi policy reconciled)

| Priority | Definition | Treatment |
|---|---|---|
| P0 — Critical | Security/privacy exposure, destructive or data-loss risk, unusable core foundation | Pause affected action, preserve protected evidence and notify owner; do not pause unrelated safe tasks. |
| P1 — Release/CI blocker | Required build/test/CI, integration, current-base compatibility or missing required acceptance evidence | Address before dependent feature work; verify exact revisions and approval. |
| P2 — Material functional gap | Missing capability, provider qualification, Graphify, history/projection/platform gap with manual fallback | Schedule next compatible reviewed batch; preserve workaround. |
| P3 — Non-blocking defect | Localised docs, accessibility, performance, maintainability or manageable compatibility | Batch subject to dependencies, risks and resources. |
| P4 — Research/optional | Speculative hardware, future SDKs and research not required for release | Register and evaluate separately; do not displace core or claim implementation. |

Within a level, order by: Safety and reversibility; Critical-path dependency effect; Reproduction clarity and acceptance criteria; Resources and storage; Age and regression risk; Owner direction. Reuse permanent blocker IDs and review the smallest safe deterministic reproduction. Preserve actual attempts and exit codes. Do not repeat unchanged failed routes. Stop affected activity and seek decision for security/privacy, destructive or data-loss risk, protected merges, permission/credential changes, spending, production operations, inadequate resources or missing genuine approval. Continue unrelated safe work.

Blocker lifecycle: `NEW` → `TRIAGED` → `REPRODUCED` → `ROOT_CAUSE_IDENTIFIED` → `FIX_IN_PROGRESS` → `LOCALLY_VERIFIED` → `PUBLISHED` → `HOSTED_QUALIFIED` → `INDEPENDENTLY_ACCEPTED` → `CLOSED`. Exceptions: `DUPLICATE`, `CANNOT_REPRODUCE`, `BLOCKED_EXTERNAL`, `WONT_FIX`, `REGRESSION`. A successful CI run alone is not closure.

Mandatory checkpoint fields: `blocker_id`, `source_requirement_id`, `priority`, `state`, `repository`, `exact_revision`, `pr_or_run`, `reproduction_result_and_exit`, `root_cause_status`, `attempts`, `impact`, `approval_required`, `next_step`.

## Detailed work breakdown structure

Each planning group has sub-work IDs and a completion evidence gate. Each sub-work must be mapped to the existing atomic requirements or decomposed into new reviewed leaf requirements. Do not mark a group done on the basis of a checklist or passing unrelated tests.

## 0. Shared portfolio milestones (12 milestones; 60 sub-work items)

### HMP-P00 — Recover and reconcile the complete scope

**Prerequisites for completion:** None beyond standing owner scope and permissions..

- [ ] `HMP-P00.01` — Verify the 12 active repository identities and default branches.
- [ ] `HMP-P00.02` — Import existing requirement, defect, scope, work-package, handoff and release registries; preserve IDs.
- [ ] `HMP-P00.03` — Compare portfolio v4.1, existing Hive Mind, Projects Pi and repo programme definitions; resolve contradictions.
- [ ] `HMP-P00.04` — Inventory the broader previously reported 605 references as maintained projects, authorised forks, dependencies, historical archives or out-of-scope; no bulk cloning.
- [ ] `HMP-P00.05` — Record unknown, missing and private sources and request owner decisions only when required.

**Exit evidence:** One reviewed source-to-requirement crosswalk, with known coverage and explicit gaps; no invented or silently discarded scope.

### HMP-P01 — Preserve workspace and reproducible environment

**Prerequisites for completion:** `HMP-P00`.

- [ ] `HMP-P01.01` — Inspect Jubilant Fishstick resources and current worktrees; preserve Special Sniffle and uncommitted work.
- [ ] `HMP-P01.02` — Inventory OS, runtime and tool versions; verify Crabbox, gh, Docker, language/build/test utilities and needed libraries without broad upgrades.
- [ ] `HMP-P01.03` — Define per-repo setup, lockfiles, checksums, dependency caches and minimum storage reserve.
- [ ] `HMP-P01.04` — Establish repeatable base builds using authorised no-extra-cost routes; document missing native facilities.
- [ ] `HMP-P01.05` — Coordinate resource use and retain diagnostics without exposing secrets.

**Exit evidence:** Recorded environment identity, clean-room setup instructions, baseline build receipts, preserved data and real blocker register.

### HMP-P02 — Common requirements, evidence and release gates

**Prerequisites for completion:** `HMP-P00`.

- [ ] `HMP-P02.01` — Map permanent source IDs to work items; separate plans from evidence.
- [ ] `HMP-P02.02` — Establish source revision, test outcome, platform, provenance and artifact digest records.
- [ ] `HMP-P02.03` — Define common baseline, verification, security, accessibility, privacy, licence and acceptance gates.
- [ ] `HMP-P02.04` — Specify owner decisions, approval boundaries, budget caps and maintenance responsibilities.
- [ ] `HMP-P02.05` — Reconcile current source documentation conflicts and record versioned decisions.

**Exit evidence:** Reviewed shared definitions and evidence contract; no fabricated qualification, no duplicate counting.

### HMP-P03 — Shared interfaces and ownership map

**Prerequisites for completion:** `HMP-P00`, `HMP-P02`.

- [ ] `HMP-P03.01` — Map repository component ownership, overlaps, versioned API contracts and compatibility constraints.
- [ ] `HMP-P03.02` — Reconcile Aetherius ONE, Hive Mind, Agent-Bridge, Comm, Ergynth and Genesis responsibilities.
- [ ] `HMP-P03.03` — Identify reusable libraries and data adapters; require explicit compatibility and versioning.
- [ ] `HMP-P03.04` — Establish reviewable, read-only status and handoff formats before any external effects.
- [ ] `HMP-P03.05` — Record migration/retirement criteria and backwards-compatibility tests.

**Exit evidence:** Versioned interface and ownership matrix with contract tests and owner-reviewed changes.

### HMP-P04 — Common platform and release profiles

**Prerequisites for completion:** `HMP-P01`, `HMP-P02`.

- [ ] `HMP-P04.01` — Map OS, architecture, devices, build tools and supported contexts per project.
- [ ] `HMP-P04.02` — Distinguish native, simulated, cross-compiled, browser-tested and mocked evidence.
- [ ] `HMP-P04.03` — Build repeatable package and offline install profiles; record unsupported environments.
- [ ] `HMP-P04.04` — Set shared accessibility, localization, performance and resource criteria.
- [ ] `HMP-P04.05` — Apply defensive dependency/secret/malware scan summaries, SBOM and provenance; keep confidential details protected.

**Exit evidence:** Published platform matrix and repeatable package/evidence rules; explicit limitations and no assumption of universal native coverage.

### HMP-P05 — History and knowledge reconciliation

**Prerequisites for completion:** `HMP-P00`, `HMP-P02`.

- [ ] `HMP-P05.01` — Import existing commit, PR, CI, owner decision, TODO, defect and handoff records using source IDs.
- [ ] `HMP-P05.02` — Keep all pass/fail/blocked/skipped histories and provenance; track import cursors and counts.
- [ ] `HMP-P05.03` — Reconcile aliases and superseded records, avoiding duplicate closure credit.
- [ ] `HMP-P05.04` — Flag missing evidence and disagreements for human review.
- [ ] `HMP-P05.05` — Build a read-only reporting baseline for Obsidian, Graphify and other views.

**Exit evidence:** Verified replay-safe historical catalogue with source coverage metric and unresolved mappings; no claims about inaccessible history.

### HMP-P06 — Independent qualification and approval protocol

**Prerequisites for completion:** `HMP-P02`.

- [ ] `HMP-P06.01` — Define independent reviewer eligibility and evidence boundary for each repo.
- [ ] `HMP-P06.02` — Specify exact-revision reproduction, negative tests, recovery and artifact checks.
- [ ] `HMP-P06.03` — Require separate owner acceptance/merge/release and spend decisions.
- [ ] `HMP-P06.04` — Retain review records, defects, conflicts and rejected candidates without rewriting history.
- [ ] `HMP-P06.05` — Document acceptance handoffs and rollback criteria.

**Exit evidence:** Reviewer-produced evidence accepted against recorded requirements; approval is distinct from source completion.

### HMP-P07 — Core engineering foundation demonstration

**Prerequisites for completion:** `HMP-AB-07`, `HMP-ABC-07`, `HMP-HM-07`, `HMP-AO-07`, `HMP-ERG-06`.

- [ ] `HMP-P07.01` — Demonstrate a supervised, bounded build/test task in a designated non-production project using existing authorised components.
- [ ] `HMP-P07.02` — Verify status reporting, artifact provenance, failure retention and reviewed handoff.
- [ ] `HMP-P07.03` — Verify that each component's interface maintains its existing restrictions.
- [ ] `HMP-P07.04` — Repeat the manual qualification with changed inputs and a separate reviewer.
- [ ] `HMP-P07.05` — Record host availability, cost, rollback and unresolved capabilities; continue a manual route where needed.

**Exit evidence:** End-to-end reviewed non-production engineering demonstration, including a failure and recovery, with no new permissions or unsupervised external actions.

### HMP-P08 — Native Genesis model substitution evaluation

**Prerequisites for completion:** `HMP-P07`, `HMP-GEN-08`.

- [ ] `HMP-P08.01` — Compare existing approved model and Genesis under same held-out engineering tasks.
- [ ] `HMP-P08.02` — Assess quality, resource use, instruction following, privacy and failure handling.
- [ ] `HMP-P08.03` — Review differences with independent evaluator; keep safe fallback.
- [ ] `HMP-P08.04` — Only change default model following owner approval and evaluation.
- [ ] `HMP-P08.05` — Preserve model-neutral interfaces and rollback plan.

**Exit evidence:** Revision-bound comparative evidence and explicit owner decision; fallback remains available if criteria not met.

### HMP-P09 — Cross-product system integration and regression

**Prerequisites for completion:** `HMP-P07`, `HMP-OS-09`, `HMP-MAT-08`, `HMP-BC-08`, `HMP-FIN-08`, `HMP-SC-08`, `HMP-PI-08`.

- [ ] `HMP-P09.01` — Review versioned contracts, app/module compatibility and data boundaries across the 12 projects.
- [ ] `HMP-P09.02` — Demonstrate representative local workflows with explicit test data; no live payment/marketplace or unapproved external effects.
- [ ] `HMP-P09.03` — Run supported platform suites, data migrations, recovery and accessibility checks.
- [ ] `HMP-P09.04` — Reconcile open defects, stale evidence and regressions; preserve independent review.
- [ ] `HMP-P09.05` — Confirm optional research features do not block minimum supported release unless required by owner.

**Exit evidence:** Cross-repo exact-version release candidate matrix, tested representative workflows, compatibility and recovery evidence.

### HMP-P10 — Portfolio release and maintenance readiness

**Prerequisites for completion:** `HMP-P06`, `HMP-P09`, `HMP-AB-09`, `HMP-ABC-09`, `HMP-HM-09`, `HMP-AO-09`, `HMP-ERG-08`, `HMP-GEN-10`, `HMP-OS-10`, `HMP-MAT-09`, `HMP-BC-09`, `HMP-FIN-09`, `HMP-SC-09`, `HMP-PI-09`.

- [ ] `HMP-P10.01` — Confirm all mandatory scope is mapped and independently accepted or formally deferred by owner (not counted as delivered).
- [ ] `HMP-P10.02` — Verify each repo package, release notes, source/artefact match, licences, backup and recovery.
- [ ] `HMP-P10.03` — Record approved limitations, support and data retention.
- [ ] `HMP-P10.04` — Confirm user-controlled upgrades, monitoring and issue response.
- [ ] `HMP-P10.05` — Obtain explicit owner release decisions per product.

**Exit evidence:** All declared mandatory release scope accepted at exact candidate revision, all external gates resolved or owner-approved scope exclusions separately recorded.

### HMP-P11 — Continuing maintenance and future scope

**Prerequisites for completion:** `HMP-P10`.

- [ ] `HMP-P11.01` — Track dependencies, standard updates, performance, support and defects; requalify changed revisions.
- [ ] `HMP-P11.02` — Preserve closed requirements and superseded evidence.
- [ ] `HMP-P11.03` — Classify new projects and scope-change requests through the same registry.
- [ ] `HMP-P11.04` — Maintain historical backfill coverage and review unverified sources.
- [ ] `HMP-P11.05` — Publish new release decisions under versioned baselines.

**Exit evidence:** Maintenance dashboard and change-control history; perpetual research and new scope do not falsely imply a permanently closed portfolio.

## 1. Agent-Bridge (9 milestones; 36 sub-work items)

**Canonical repository:** [jayprophit/Agent-Bridge](https://github.com/jayprophit/Agent-Bridge) · ID 1366437060 · `main` · README blob `e1f3a52611e5984104140c919a570776adc522bf`.

**Reconcile existing sources:** `REQUIREMENT_REGISTRY_v3.json`; `GLOBAL_CAPABILITY_CLOSURE_MATRIX.json`; `docs/requirements/PROBLEM_SOLUTION_REGISTRY.json`; `TODO_AI_HANDOFF.md`. Registry directories and README excerpts were inspected, not every source requirement.

### HMP-AB-01 — Baseline and current blockers

**Prerequisites for completion:** `HMP-P00`, `HMP-P01`.

- [ ] `HMP-AB-01.01` — Reconcile v3 requirements, global capability matrix and prior acceptance reports.
- [ ] `HMP-AB-01.02` — Review issue #44 and exact main failure; reproduce in an approved Windows test setting with independent review.
- [ ] `HMP-AB-01.03` — Inspect PRs #40–43 and their stacking/provenance; check existing fixes before any duplicate.
- [ ] `HMP-AB-01.04` — Verify local vs hosted regression baseline, skipped tests and unsupported routes.

**Exit evidence:** Root-cause review and exact-head baseline; unresolved failures remain visible.

### HMP-AB-02 — Stable shared interfaces and registry

**Prerequisites for completion:** `HMP-AB-01`, `HMP-P03`.

- [ ] `HMP-AB-02.01` — Reconcile capability identifiers and owner namespaces, including EXEC-005.
- [ ] `HMP-AB-02.02` — Review existing versioned request/result, tool/resource and artifact contracts; avoid parallel registries.
- [ ] `HMP-AB-02.03` — Document compatibility and input/output schemas.
- [ ] `HMP-AB-02.04` — Map unknown, mocked and unsupported capabilities to evidence rather than treating registration as readiness.

**Exit evidence:** Versioned registry crosswalk and deterministic contract validation.

### HMP-AB-03 — Local build adapters and portable toolchain profiles

**Prerequisites for completion:** `HMP-AB-02`, `HMP-P04`.

- [ ] `HMP-AB-03.01` — Reconcile existing native, Codespaces, GitHub API/CI and Crabbox implementations.
- [ ] `HMP-AB-03.02` — Verify installed versions, path resolution, and availability; qualify no-extra-cost representative local builds.
- [ ] `HMP-AB-03.03` — Reconcile platform registry, package manifests and dry-run installer pilots if still valid.
- [ ] `HMP-AB-03.04` — Classify additional providers and tool necessity before installation; no unapproved new infrastructure.

**Exit evidence:** Reproducible approved local build/receipt, versioned profiles, explicit mock/live support and failure modes.

### HMP-AB-04 — Defensive boundary and failure-handling review

**Prerequisites for completion:** `HMP-AB-02`.

- [ ] `HMP-AB-04.01` — Review existing permission, isolation, secret handling, consent and resource constraints without weakening controls.
- [ ] `HMP-AB-04.02` — Review Windows failure and existing fixes using approved regression procedures.
- [ ] `HMP-AB-04.03` — Verify rejected requests and failure reporting; distinguish user approval from test outcomes.
- [ ] `HMP-AB-04.04` — Review cancellation/recovery semantics and protected evidence handling.

**Exit evidence:** Independent boundary and regression evidence; no live unqualified provider enablement.

### HMP-AB-05 — Language and format interoperability

**Prerequisites for completion:** `HMP-AB-03`.

- [ ] `HMP-AB-05.01` — Inventory required languages, file formats, archives and build systems from project scope.
- [ ] `HMP-AB-05.02` — Qualify representative Python, JS/TS, C/C++, Rust, Go and other actually required toolchains.
- [ ] `HMP-AB-05.03` — Test safe read/write and conversion on fixtures, size limits, portability and licensing.
- [ ] `HMP-AB-05.04` — Record native targets requiring separate machines; avoid unnecessary installations.

**Exit evidence:** Scoped compatibility matrix backed by reproducible fixture tests; unknown formats remain unknown.

### HMP-AB-06 — Management views and reviewed status handoff

**Prerequisites for completion:** `HMP-AB-02`, `HMP-ABC-04`.

- [ ] `HMP-AB-06.01` — Reconcile existing capability and engineering dashboards.
- [ ] `HMP-AB-06.02` — Validate read-only inventory, approval visibility, test results, diagnostics and documentation.
- [ ] `HMP-AB-06.03` — Verify message and receipt identities through Comm in an approved non-mutating demonstration.
- [ ] `HMP-AB-06.04` — Add accessible UI status and operator review paths where existing scope requires.

**Exit evidence:** Demonstrated reviewed status transfer and truthful view of provider/test/approval state.

### HMP-AB-07 — Core candidate qualification

**Prerequisites for completion:** `HMP-AB-03`, `HMP-AB-04`, `HMP-AB-05`, `HMP-AB-06`.

- [ ] `HMP-AB-07.01` — Reproduce required scoped build and test suites including Windows regression.
- [ ] `HMP-AB-07.02` — Check Linux/Windows/macOS where available; separate platform coverage.
- [ ] `HMP-AB-07.03` — Verify versioned artifacts and failed-run preservation.
- [ ] `HMP-AB-07.04` — Obtain independent review of existing core candidate.

**Exit evidence:** Exact candidate regression and interface verification, review evidence and documented pending owner approval.

### HMP-AB-08 — Complete remaining capability scope

**Prerequisites for completion:** `HMP-AB-07`.

- [ ] `HMP-AB-08.01` — Map remaining canonical AI, software, device, physical and integration requirements by applicable scope.
- [ ] `HMP-AB-08.02` — Qualify required adapters on authorised representative fixtures/devices; preserve owner authorisation boundaries.
- [ ] `HMP-AB-08.03` — Complete non-core management interfaces, documentation and package portability.
- [ ] `HMP-AB-08.04` — Resolve or explicitly classify every deferred requirement with owner.

**Exit evidence:** Source-ID-by-source-ID evidence and disposition; no fabricated 100% coverage.

### HMP-AB-09 — Release readiness

**Prerequisites for completion:** `HMP-AB-08`, `HMP-P06`.

- [ ] `HMP-AB-09.01` — Complete independent acceptance across approved scope.
- [ ] `HMP-AB-09.02` — Verify package, documentation, license and rollback.
- [ ] `HMP-AB-09.03` — Address remaining defects or obtain explicit scope decisions.
- [ ] `HMP-AB-09.04` — Request owner merge and release approval.

**Exit evidence:** Signed/reviewed exact-release evidence and owner release decision.

## 2. Agent-Bridge-Comm (9 milestones; 34 sub-work items)

**Canonical repository:** [jayprophit/agent-bridge-comm](https://github.com/jayprophit/agent-bridge-comm) · ID 1514629920 · `main` · README blob `4b804840a0876dd508db2bcba524ffb417f295fe`.

**Reconcile existing sources:** `requirements/programme_crosswalk.json`; `requirements/federation_registry.json`; `qualification/`; `docs/`. Registry directories and README excerpts were inspected, not every source requirement.

### HMP-ABC-01 — Communication baseline and PR dependency repair

**Prerequisites for completion:** `HMP-P00`, `HMP-P01`.

- [ ] `HMP-ABC-01.01` — Reconcile programme crosswalk B-series and federation requirements.
- [ ] `HMP-ABC-01.02` — Review #62–68 history, #68 conflict and current main revisions; preserve original qualification.
- [ ] `HMP-ABC-01.03` — Inspect open review evidence and latest CI without modifying default branch.
- [ ] `HMP-ABC-01.04` — Identify protocol version ownership between Bridge and Comm.

**Exit evidence:** Reviewed compatibility baseline and remaining conflict list; no old pass treated as current acceptance.

### HMP-ABC-02 — Versioned message and schema compatibility

**Prerequisites for completion:** `HMP-ABC-01`, `HMP-P03`.

- [ ] `HMP-ABC-02.01` — Map existing envelope, identity, acknowledgements and protocol versions.
- [ ] `HMP-ABC-02.02` — Verify legacy compatibility, explicit errors and existing public/private boundaries.
- [ ] `HMP-ABC-02.03` — Reconcile MCP/A2A and other genuinely required message formats.
- [ ] `HMP-ABC-02.04` — Preserve clear source references and conformance fixtures.

**Exit evidence:** Versioned message interoperability test results for supported formats.

### HMP-ABC-03 — Durability and recovery qualification

**Prerequisites for completion:** `HMP-ABC-02`.

- [ ] `HMP-ABC-03.01` — Verify current queue persistence, backup/restore, retries, event ordering and recovery using authorised synthetic records.
- [ ] `HMP-ABC-03.02` — Test duplicate message handling and lost acknowledgements.
- [ ] `HMP-ABC-03.03` — Review concurrency, fencing and integrity regressions with independent reviewer.
- [ ] `HMP-ABC-03.04` — Preserve failed and superseded observations.

**Exit evidence:** Durability/restore/replay evidence with no loss or duplicate accounting on supported tests.

### HMP-ABC-04 — Read-only status and reviewer handoff

**Prerequisites for completion:** `HMP-ABC-02`.

- [ ] `HMP-ABC-04.01` — Qualify reviewed report, receipt and acknowledgement exchange.
- [ ] `HMP-ABC-04.02` — Confirm privacy labels, sanitized data and routing boundaries.
- [ ] `HMP-ABC-04.03` — Test interrupted and resumed handoffs without external effect.
- [ ] `HMP-ABC-04.04` — Reconcile open engineering handoff evidence across repos.

**Exit evidence:** Verified status exchange, recoverable record identity and no conflation of delivery with implementation.

### HMP-ABC-05 — Transport compatibility and defensive review

**Prerequisites for completion:** `HMP-ABC-03`, `HMP-ABC-04`.

- [ ] `HMP-ABC-05.01` — Review existing HTTP/TLS, WebSocket and local transport controls.
- [ ] `HMP-ABC-05.02` — Verify approved transport interoperability and refusal behaviour in isolated fixtures.
- [ ] `HMP-ABC-05.03` — Review version compatibility and protected diagnostic handling.
- [ ] `HMP-ABC-05.04` — Validate management UI status and privacy boundaries.

**Exit evidence:** Versioned transport/management evidence; no unreviewed permission or network expansion.

### HMP-ABC-06 — Federation and decentralised evidence readiness

**Prerequisites for completion:** `HMP-ABC-05`.

- [ ] `HMP-ABC-06.01` — Reconcile existing federation registry with Hive Mind and consumer requirements.
- [ ] `HMP-ABC-06.02` — Review supported signed status/provenance exchange and connection boundaries.
- [ ] `HMP-ABC-06.03` — Evaluate Nostr/ledger references for public-safe metadata; keep private records off public relays.
- [ ] `HMP-ABC-06.04` — Document offline and unavailable-network behaviour.

**Exit evidence:** Approved non-mutating interoperability evidence; no external relay/service qualification without approval.

### HMP-ABC-07 — Qualify core release candidate

**Prerequisites for completion:** `HMP-ABC-03`, `HMP-ABC-04`, `HMP-ABC-05`.

- [ ] `HMP-ABC-07.01` — Review exact current-base #68 or successor candidate.
- [ ] `HMP-ABC-07.02` — Run relevant unit, integration, durability and supported hosted suites.
- [ ] `HMP-ABC-07.03` — Obtain independent evidence for current revision and preserve pending owner merge approval.

**Exit evidence:** Current-base qualified candidate, review receipt and no unresolved mandatory core regression.

### HMP-ABC-08 — Complete programme crosswalk and consumers

**Prerequisites for completion:** `HMP-ABC-06`, `HMP-ABC-07`.

- [ ] `HMP-ABC-08.01` — Reconcile every ABCOMM requirement ID and remaining integrations.
- [ ] `HMP-ABC-08.02` — Verify approved consumer compatibility across core and product repos.
- [ ] `HMP-ABC-08.03` — Complete documentation, management UI and offline fallback.
- [ ] `HMP-ABC-08.04` — Resolve protocol, adapter and privacy gaps without duplicating Bridge functionality.

**Exit evidence:** Source requirements mapped to evidence, explicitly recorded gaps and applicable platform coverage.

### HMP-ABC-09 — Release readiness

**Prerequisites for completion:** `HMP-ABC-08`, `HMP-P06`.

- [ ] `HMP-ABC-09.01` — Independently review transport, persistence and consumer regressions.
- [ ] `HMP-ABC-09.02` — Verify release docs, versioning, licensing and recovery.
- [ ] `HMP-ABC-09.03` — Obtain owner acceptance and release decision.

**Exit evidence:** Exact-release acceptance and supported transport matrix.

## 3. Hive Mind (9 milestones; 36 sub-work items)

**Canonical repository:** [jayprophit/hive-mind](https://github.com/jayprophit/hive-mind) · ID 1454420236 · `main` · README blob `03093fd2974f873ccfafad607d0c0d7f75a275f6`.

**Reconcile existing sources:** `docs/DEFECT-REGISTER.md`; `docs/BLOCKER-REGISTER.md`; `docs/REQUEST-LEDGER.md`; `docs/REQUIREMENT-AUDIT-100.md`; `obsidian-vault/`; `docs/PORTFOLIO-ORCHESTRATION.md (candidate PR stack)`. Registry directories and README excerpts were inspected, not every source requirement.

### HMP-HM-01 — Permanent orchestrator scope reconciliation

**Prerequisites for completion:** `HMP-P00`, `HMP-P03`.

- [ ] `HMP-HM-01.01` — Reconcile Hive Mind main README retirement statement with owner's permanent coordinator decision and PRs #6–9.
- [ ] `HMP-HM-01.02` — Review existing core, collective, governance, task board and knowledge services.
- [ ] `HMP-HM-01.03` — Map Projects Pi as interim conversation; no Projects repo.
- [ ] `HMP-HM-01.04` — Reconcile v4.1 archive only from available verified artifact.

**Exit evidence:** Reviewed canonical scope and responsibility map; preserve history and superseded decisions.

### HMP-HM-02 — Portfolio registry and historic coverage

**Prerequisites for completion:** `HMP-HM-01`, `HMP-P05`.

- [ ] `HMP-HM-02.01` — Integrate the 12 repository identities/default branches and wider inventory via existing records.
- [ ] `HMP-HM-02.02` — Reconcile requirement, defect, work, attempt, owner and evidence IDs.
- [ ] `HMP-HM-02.03` — Validate stale, duplicate and conflicting records; retain history.
- [ ] `HMP-HM-02.04` — Map historical backfill cursors and unavailable sources.

**Exit evidence:** Reviewed scope crosswalk and deterministic read-only audit; no duplicated authority.

### HMP-HM-03 — Priority and dependency views

**Prerequisites for completion:** `HMP-HM-02`, `HMP-P03`.

- [ ] `HMP-HM-03.01` — Represent the agreed milestone hierarchy, dependencies, blockers and explicit approval decisions.
- [ ] `HMP-HM-03.02` — Provide reviewer-facing due/ready/blocked/accepted statuses and change history.
- [ ] `HMP-HM-03.03` — Record existing work ownership and pending manual handoffs.
- [ ] `HMP-HM-03.04` — Test deterministic reporting and missing-scope warnings; keep unqualified external actions disabled.

**Exit evidence:** Reviewable dependency and progress views with explicit human decision points.

### HMP-HM-04 — Obsidian, Graphify and progress projections

**Prerequisites for completion:** `HMP-HM-02`.

- [ ] `HMP-HM-04.01` — Reconcile existing vault and project matrix; preserve daily notes and prior failures.
- [ ] `HMP-HM-04.02` — Derive linked Obsidian and TODO views from reviewed records; test replay/no-op and preservation.
- [ ] `HMP-HM-04.03` — Qualify Graphify dependency and knowledge graph generation where installed.
- [ ] `HMP-HM-04.04` — Derive Grafana metrics and dashboard/authorized notification summaries with freshness and source links.

**Exit evidence:** Repeatable projection verification on sample and reviewed records; disconnected views labelled pending.

### HMP-HM-05 — Existing collective and handoff integration

**Prerequisites for completion:** `HMP-HM-03`, `HMP-ABC-04`, `HMP-AB-02`.

- [ ] `HMP-HM-05.01` — Review role definitions, existing approval and data boundaries.
- [ ] `HMP-HM-05.02` — Demonstrate model-neutral, read-only status handoff with Projects Pi using existing approved interfaces.
- [ ] `HMP-HM-05.03` — Reconcile receipt, signatures, record versions and review provenance.
- [ ] `HMP-HM-05.04` — Keep manual fallback and test paused/unavailable service behaviour.

**Exit evidence:** Independent-reviewed status handoff on synthetic and approved evidence; no expansion of execution rights.

### HMP-HM-06 — Governance, privacy and quality gate review

**Prerequisites for completion:** `HMP-HM-04`, `HMP-HM-05`.

- [ ] `HMP-HM-06.01` — Reconcile PRs #6–9 and correct skipped audit test reporting.
- [ ] `HMP-HM-06.02` — Verify existing record validation, privacy, access checks, backup and restore.
- [ ] `HMP-HM-06.03` — Evaluate existing federation compatibility and owner decision logging.
- [ ] `HMP-HM-06.04` — Record Graphify, hosted and platform limitations without claiming unverified integration.

**Exit evidence:** Exact-revision audit passes with no missing required tests; independent privacy/recovery review.

### HMP-HM-07 — Core coordination qualification

**Prerequisites for completion:** `HMP-HM-03`, `HMP-HM-04`, `HMP-HM-05`, `HMP-HM-06`, `HMP-AB-06`, `HMP-ABC-07`.

- [ ] `HMP-HM-07.01` — Demonstrate reviewed preparation, progress reporting and completion evidence for a designated local build task.
- [ ] `HMP-HM-07.02` — Verify failure, retry, duplicate replay and handoff while preserving restrictions.
- [ ] `HMP-HM-07.03` — Compare Obsidian/TODO/dashboard against source history.
- [ ] `HMP-HM-07.04` — Independently review and seek approval before changing Projects Pi from interim coordinator.

**Exit evidence:** Qualified portfolio status/coordinator candidate with manual approval and documented fallback.

### HMP-HM-08 — Complete portfolio integration

**Prerequisites for completion:** `HMP-HM-07`.

- [ ] `HMP-HM-08.01` — Map all active projects to status views, source requirements and reviewed milestones.
- [ ] `HMP-HM-08.02` — Resolve missing adapters, reports, accessibility, backups and evidence gaps.
- [ ] `HMP-HM-08.03` — Qualify supported integrations including appropriate privacy-preserving decentralised references.
- [ ] `HMP-HM-08.04` — Adopt accepted records for wider inventory without counting dormant dependencies as active projects.

**Exit evidence:** Complete agreed portfolio scope registry with coverage and evidence; remaining external gates visible.

### HMP-HM-09 — Release readiness and operating handoff

**Prerequisites for completion:** `HMP-HM-08`, `HMP-P06`.

- [ ] `HMP-HM-09.01` — Independently verify progress accounting and reviewed coordination behaviour.
- [ ] `HMP-HM-09.02` — Test upgrade, backup, restore and documentation.
- [ ] `HMP-HM-09.03` — Obtain owner approval of permanent coordinator and release.
- [ ] `HMP-HM-09.04` — Preserve Projects Pi manual continuity and rollback path.

**Exit evidence:** Owner-accepted coordinator release with exact revision, independent review and recovery evidence.

## 4. Aetherius ONE (9 milestones; 35 sub-work items)

**Canonical repository:** [jayprophit/Aetherius_One](https://github.com/jayprophit/Aetherius_One) · ID 1503436834 · `main` · README blob `893f2f9aca163ff796b072db13c2bb94845cba927c29f4c4211e7ee74553aec2`.

**Reconcile existing sources:** `registry/AONE_WORK_PACKAGES.json`; `registry/WORK_PACKAGES.json`; `registry/REQUIREMENT_CROSSWALK.json`; `registry/PI_AGENT_BACKLOG.json`; `registry/CROSS_REPO_PROGRAMME.json`; `harness/`. Registry directories and README excerpts were inspected, not every source requirement.

### HMP-AO-01 — Scope and predecessor reconciliation

**Prerequisites for completion:** `HMP-P00`, `HMP-P01`, `HMP-P03`.

- [ ] `HMP-AO-01.01` — Map AONE work packages, crosswalk, Pi-Agent backlog and IDE-Workspace migration.
- [ ] `HMP-AO-01.02` — Verify source history, licensing, overlap, archive preservation and outstanding independent acceptance.
- [ ] `HMP-AO-01.03` — Reconcile older Hive Mind role descriptions with permanent coordinator decision.
- [ ] `HMP-AO-01.04` — Identify existing builds, harnesses and missing scope.

**Exit evidence:** Reviewed scope/capability ownership, migration receipts and current baseline.

### HMP-AO-02 — Workspace and engineering UX foundations

**Prerequisites for completion:** `HMP-AO-01`.

- [ ] `HMP-AO-02.01` — Verify existing workspace, repository and settings screens.
- [ ] `HMP-AO-02.02` — Implement/repair file navigation, editor, diff, search and resource visibility in original UI.
- [ ] `HMP-AO-02.03` — Validate accessible keyboard/touch layouts and local-first behaviour.
- [ ] `HMP-AO-02.04` — Qualify safe offline workspace operation, error reporting and recovery.

**Exit evidence:** Working original workspace UI and reviewed local backend/data contracts.

### HMP-AO-03 — Engineering harness and review workflow

**Prerequisites for completion:** `HMP-AO-02`, `HMP-AB-02`.

- [ ] `HMP-AO-03.01` — Map existing harness rules, instruction hierarchy, checkers and fixtures.
- [ ] `HMP-AO-03.02` — Add missing required build/test evidence checks in the local development workflow.
- [ ] `HMP-AO-03.03` — Validate human review, stop/retry status and no-secret logs.
- [ ] `HMP-AO-03.04` — Test portability and reproducible handoff fixtures.

**Exit evidence:** Revision-bound harness tests and transparent approval/status handling.

### HMP-AO-04 — Toolchain, language and file support

**Prerequisites for completion:** `HMP-AO-03`, `HMP-AB-03`, `HMP-P04`.

- [ ] `HMP-AO-04.01` — Reconcile registered environments and supported tools.
- [ ] `HMP-AO-04.02` — Test selected code, documents, archives, structured data and creative/scientific formats within declared scope.
- [ ] `HMP-AO-04.03` — Qualify editor, debugger, diagnostics and package integration using approved local examples.
- [ ] `HMP-AO-04.04` — Record unsupported native devices and tools without claiming universal coverage.

**Exit evidence:** Representative supported-language/format build and edit evidence.

### HMP-AO-05 — Visual development and creation modules

**Prerequisites for completion:** `HMP-AO-02`.

- [ ] `HMP-AO-05.01` — Reconcile original no-code/low-code, visual and manual engineering scope.
- [ ] `HMP-AO-05.02` — Review block/graph editor, design and project templates, import/export contracts.
- [ ] `HMP-AO-05.03` — Test accessibility, serialization, reversible changes and offline behavior.
- [ ] `HMP-AO-05.04` — Verify licensing for media, designs and integrations; no copied proprietary UI/assets.

**Exit evidence:** Working approved visual creation slice, roundtrip and accessibility tests.

### HMP-AO-06 — Shared interface integrations

**Prerequisites for completion:** `HMP-AO-03`, `HMP-ABC-04`, `HMP-HM-05`.

- [ ] `HMP-AO-06.01` — Use existing versioned Bridge and Comm interfaces for reviewed results and status.
- [ ] `HMP-AO-06.02` — Reconcile Hive Mind authoritative identifiers and model-neutral handoff.
- [ ] `HMP-AO-06.03` — Verify Ergo/Genesis integration contracts using synthetic/approved fixtures.
- [ ] `HMP-AO-06.04` — Demonstrate read-only progress and approval state with no unintended outbound actions.

**Exit evidence:** Exact-contract integration and rollback evidence.

### HMP-AO-07 — Core engineering workspace qualification

**Prerequisites for completion:** `HMP-AO-04`, `HMP-AO-05`, `HMP-AO-06`, `HMP-AB-07`.

- [ ] `HMP-AO-07.01` — Build and test an approved local project through the existing user-facing harness.
- [ ] `HMP-AO-07.02` — Verify reports, file changes and recovery independently; preserve review gates.
- [ ] `HMP-AO-07.03` — Run applicable desktop/browser smoke tests and access controls.
- [ ] `HMP-AO-07.04` — Verify status/acceptance display without claiming release completion.

**Exit evidence:** Independent-reviewed local engineering workspace scenario with exact build and platform evidence.

### HMP-AO-08 — Complete broader engineering environment scope

**Prerequisites for completion:** `HMP-AO-07`.

- [ ] `HMP-AO-08.01` — Reconcile remaining UI, extensions, creative, scientific, research and second-brain requirements.
- [ ] `HMP-AO-08.02` — Qualify required cross-device layouts, packages and offline workflows.
- [ ] `HMP-AO-08.03` — Complete privacy-preserving decentralised status/data interfaces where applicable.
- [ ] `HMP-AO-08.04` — Resolve migration lineage, documentation, performance and install/restore defects.

**Exit evidence:** Mapped and independently assessable full scope with unsupported/deferred items recorded explicitly.

### HMP-AO-09 — Release readiness

**Prerequisites for completion:** `HMP-AO-08`, `HMP-P06`.

- [ ] `HMP-AO-09.01` — Verify full supported product packages, versioning and accessibility.
- [ ] `HMP-AO-09.02` — Review migration/retirement approvals and documentation.
- [ ] `HMP-AO-09.03` — Complete independent acceptance and owner release decision.

**Exit evidence:** Accepted exact-release package and migration/recovery evidence.

## 5. Ergynth (8 milestones; 31 sub-work items)

**Canonical repository:** [jayprophit/Ergynth](https://github.com/jayprophit/Ergynth) · ID 1512322770 · `main` · README blob `7b343eee7f6a154cc0c6e284fef7f0a5a07b41fe831f9e2d1362b444f33d016b`.

**Reconcile existing sources:** `requirements/registry.json`; `requirements/registry.lock.json`; `docs/CONTINUATION.md`; `docs/IDENTITY.md`. Registry directories and README excerpts were inspected, not every source requirement.

### HMP-ERG-01 — Product scope and existing stage reconciliation

**Prerequisites for completion:** `HMP-P00`, `HMP-P01`.

- [ ] `HMP-ERG-01.01` — Reconcile requirements registry, scope expansions, prior qualification stages and attestation history.
- [ ] `HMP-ERG-01.02` — Preserve original identity and licensing/provenance corrections; avoid recreating proprietary UI.
- [ ] `HMP-ERG-01.03` — Review stale branches, fixtures and current CI.
- [ ] `HMP-ERG-01.04` — Map workflow dependencies on the core.

**Exit evidence:** Reviewed requirement/stage baseline with original IDs and defects.

### HMP-ERG-02 — Original business workspace UI and API

**Prerequisites for completion:** `HMP-ERG-01`.

- [ ] `HMP-ERG-02.01` — Qualify original dashboard, roles, project views and accessible navigation.
- [ ] `HMP-ERG-02.02` — Verify local/demo versus configured backend distinctions.
- [ ] `HMP-ERG-02.03` — Repair missing schema, data loading, error and offline states.
- [ ] `HMP-ERG-02.04` — Test credential-free setup and privacy-preserving exports.

**Exit evidence:** Working original UI/backend slice with truthful configured/demo states.

### HMP-ERG-03 — Business and engineering review lifecycle

**Prerequisites for completion:** `HMP-ERG-02`, `HMP-HM-03`.

- [ ] `HMP-ERG-03.01` — Reconcile existing company/team, task, review, status and evidence models.
- [ ] `HMP-ERG-03.02` — Test task records, progress, approval and defect lifecycle with synthetic business data.
- [ ] `HMP-ERG-03.03` — Verify audit, budget/status transparency and recovery.
- [ ] `HMP-ERG-03.04` — Separate proposals from actual external business actions.

**Exit evidence:** Reviewable workflow and lifecycle fixtures; no unapproved external business operation.

### HMP-ERG-04 — Shared core integration

**Prerequisites for completion:** `HMP-ERG-03`, `HMP-AO-06`, `HMP-ABC-04`.

- [ ] `HMP-ERG-04.01` — Version and test approved status/handoff contracts with Hive Mind and Aetherius ONE.
- [ ] `HMP-ERG-04.02` — Reconcile existing Agent-Bridge interfaces and qualified integration evidence.
- [ ] `HMP-ERG-04.03` — Verify model-neutral report and independent acceptance import.
- [ ] `HMP-ERG-04.04` — Preserve approval and scope boundaries.

**Exit evidence:** Exact-version, non-mutating interoperability and reviewed local evidence.

### HMP-ERG-05 — Evidence, attestation and security gates

**Prerequisites for completion:** `HMP-ERG-04`.

- [ ] `HMP-ERG-05.01` — Reconcile attestation and existing stage-specific verification controls.
- [ ] `HMP-ERG-05.02` — Review revision binding, trust and negative tests without bypassing any protection.
- [ ] `HMP-ERG-05.03` — Verify offline backup, restore and failure reporting.
- [ ] `HMP-ERG-05.04` — Independently review core workflow and protected configuration handling.

**Exit evidence:** Verified evidence and reviewed operating constraints for the candidate.

### HMP-ERG-06 — Core workflow qualification

**Prerequisites for completion:** `HMP-ERG-05`, `HMP-HM-05`, `HMP-AO-07`.

- [ ] `HMP-ERG-06.01` — Run an approved local workflow using designated sample project and review roles.
- [ ] `HMP-ERG-06.02` — Verify history, evidence import, rejection and recovery.
- [ ] `HMP-ERG-06.03` — Reconcile actual stage acceptance counters and prior failures.
- [ ] `HMP-ERG-06.04` — Obtain independent reviewer evidence and owner approval gates.

**Exit evidence:** Reviewed core business/engineering workflow scenario; distinct implementation and acceptance.

### HMP-ERG-07 — Complete product operations scope

**Prerequisites for completion:** `HMP-ERG-06`.

- [ ] `HMP-ERG-07.01` — Map remaining business, resource, reports, integrations and accessibility requirements.
- [ ] `HMP-ERG-07.02` — Test local/optional service states without live payments or private data.
- [ ] `HMP-ERG-07.03` — Qualify supported desktop/mobile/web delivery and appropriate decentralised records.
- [ ] `HMP-ERG-07.04` — Review documentation, licensing, backups and operating limitations.

**Exit evidence:** All approved product requirements testable, with explicit disabled or pending external capabilities.

### HMP-ERG-08 — Release readiness

**Prerequisites for completion:** `HMP-ERG-07`, `HMP-P06`.

- [ ] `HMP-ERG-08.01` — Complete independent acceptance and security/UX regressions.
- [ ] `HMP-ERG-08.02` — Publish reviewed documentation and packages.
- [ ] `HMP-ERG-08.03` — Obtain owner approval before release, commercial integrations or spend.

**Exit evidence:** Exact-release acceptance and recovery evidence.

## 6. Genesis (10 milestones; 40 sub-work items)

**Canonical repository:** [jayprophit/Genesis](https://github.com/jayprophit/Genesis) · ID 1353874301 · `main` · README blob `4ce192aab7c243f8d289a43434f1336cfbc1d4b2`.

**Reconcile existing sources:** `registry/SCOPE_REGISTER.json`; `registry/CAPABILITY_REGISTRY.json`; `registry/requirements/`; `registry/models.json`; `docs/scope/COMPLETE_PRODUCT_SCOPE.md`; `TODO_AI_HANDOFF.md`. Registry directories and README excerpts were inspected, not every source requirement.

### HMP-GEN-01 — Canonical project and persistent organism scope

**Prerequisites for completion:** `HMP-P00`, `HMP-P01`, `HMP-P03`.

- [ ] `HMP-GEN-01.01` — Reconcile Genesis-Model absorption; preserve source archives, identity and history.
- [ ] `HMP-GEN-01.02` — Import canonical 102-section and low-bit handoff scope, capability registry and unresolved private sources.
- [ ] `HMP-GEN-01.03` — Define identity, memory, cognition, embodiment, model and governance ownership.
- [ ] `HMP-GEN-01.04` — Verify actual model/training artifacts and previous experimental results.

**Exit evidence:** Reviewed scope crosswalk and artifact/provenance inventory; no claims about missing source history.

### HMP-GEN-02 — Identity, memory and governance foundations

**Prerequisites for completion:** `HMP-GEN-01`.

- [ ] `HMP-GEN-02.01` — Reconcile existing one-Genesis-per-user identity, consent and persistent state design.
- [ ] `HMP-GEN-02.02` — Review protected memory, user controls, retention and recovery.
- [ ] `HMP-GEN-02.03` — Test local identity isolation, data export/restore and state integrity using fixtures.
- [ ] `HMP-GEN-02.04` — Evaluate digital-organism abstractions as software representations; label speculative biology as research.

**Exit evidence:** Verified local state and privacy evidence, explicit identity/governance boundaries.

### HMP-GEN-03 — Data, corpus and tokenizer preparation

**Prerequisites for completion:** `HMP-GEN-01`.

- [ ] `HMP-GEN-03.01` — Catalogue licensed/consented training and evaluation sources with provenance, retention and exclusions.
- [ ] `HMP-GEN-03.02` — Deduplicate and separate train/validation/test data; detect contamination.
- [ ] `HMP-GEN-03.03` — Validate tokenizer, dataset schema and reproducible corpus stats.
- [ ] `HMP-GEN-03.04` — Preserve prior corpus and tokenizer evidence as historical rather than overwriting.

**Exit evidence:** Versioned approved corpus manifest, fixed held-out evaluation set and tokenizer tests.

### HMP-GEN-04 — Compute and model architecture experiments

**Prerequisites for completion:** `HMP-GEN-03`, `HMP-P04`.

- [ ] `HMP-GEN-04.01` — Reconcile binary, low-bit, ternary and virtual-compute model research.
- [ ] `HMP-GEN-04.02` — Establish reproducible small CPU experiments with pinned configurations, seeds, checkpoints and resource measurements.
- [ ] `HMP-GEN-04.03` — Test numerical correctness and checkpoint loading; compare alternatives under equal budget.
- [ ] `HMP-GEN-04.04` — Keep unsupported hardware/quantum research as experimental, not native functionality.

**Exit evidence:** Reproducible baseline training smoke and measured resource/evaluation reports.

### HMP-GEN-05 — Training and evaluation progression

**Prerequisites for completion:** `HMP-GEN-04`.

- [ ] `HMP-GEN-05.01` — Run approved small-scale experiments within existing resources.
- [ ] `HMP-GEN-05.02` — Compare loss and task quality against fixed baselines; log failures and limits.
- [ ] `HMP-GEN-05.03` — Evaluate dataset contamination, calibration, safety and generalization.
- [ ] `HMP-GEN-05.04` — Decide scaling/fine-tuning steps from evidence; no unapproved compute expenditure.

**Exit evidence:** Versioned checkpoints and reproducible experiment reports, no invented performance or scale.

### HMP-GEN-06 — Model-neutral inference and memory interfaces

**Prerequisites for completion:** `HMP-GEN-02`, `HMP-GEN-04`, `HMP-AB-02`.

- [ ] `HMP-GEN-06.01` — Reconcile inference, retrieval, registry and local status APIs.
- [ ] `HMP-GEN-06.02` — Verify offline model loader, memory retrieval, safe fallback and user controls.
- [ ] `HMP-GEN-06.03` — Test compatible model swapping without losing approved identity or state.
- [ ] `HMP-GEN-06.04` — Qualify minimal original local interface; report capability and resource limitations.

**Exit evidence:** Versioned local inference and state continuity evidence.

### HMP-GEN-07 — World model and embodiment research

**Prerequisites for completion:** `HMP-GEN-02`, `HMP-GEN-06`.

- [ ] `HMP-GEN-07.01` — Reconcile world-model, sensory, simulation and digital organism requirements.
- [ ] `HMP-GEN-07.02` — Validate bounded simulated fixtures and user-controlled permissions.
- [ ] `HMP-GEN-07.03` — Review privacy/consent, physical hardware readiness and experimental assumptions.
- [ ] `HMP-GEN-07.04` — Keep real-world actuation and unqualified devices disabled pending separate review.

**Exit evidence:** Measured simulation and research evidence; no unsupported claim of physical or autonomous capability.

### HMP-GEN-08 — Native model comparative qualification

**Prerequisites for completion:** `HMP-GEN-05`, `HMP-GEN-06`, `HMP-P07`.

- [ ] `HMP-GEN-08.01` — Assess native model against approved alternatives using identical held-out tasks and resources.
- [ ] `HMP-GEN-08.02` — Verify model identity, tool-neutral responses, refusal/safety and failure recovery.
- [ ] `HMP-GEN-08.03` — Record quality, latency, memory, energy and reproducibility.
- [ ] `HMP-GEN-08.04` — Independent evaluator reviews results and suitability; preserve third-party fallback.

**Exit evidence:** Independent model assessment report with approval required for any replacement.

### HMP-GEN-09 — Complete Genesis product scope

**Prerequisites for completion:** `HMP-GEN-07`, `HMP-GEN-08`.

- [ ] `HMP-GEN-09.01` — Reconcile all remaining cognition, learning, identity, memory, research and interface requirements.
- [ ] `HMP-GEN-09.02` — Qualify approved persistence, retrieval/authorship, model registry and cross-device status functions.
- [ ] `HMP-GEN-09.03` — Test data protection, recovery, supported platforms and appropriate decentralised interoperability.
- [ ] `HMP-GEN-09.04` — Keep theoretical capabilities explicitly experimental; request scope decisions for untestable research.

**Exit evidence:** Canonical requirement evidence and reviewed capability classifications; no unsupported claims of consciousness or general intelligence.

### HMP-GEN-10 — Genesis release and substitution gate

**Prerequisites for completion:** `HMP-GEN-09`, `HMP-P06`, `HMP-P08`.

- [ ] `HMP-GEN-10.01` — Verify model artifact hashes, model/data documentation, licences and reproducibility.
- [ ] `HMP-GEN-10.02` — Complete independent product and model acceptance.
- [ ] `HMP-GEN-10.03` — Approve release, model defaults, privacy and rollback separately.
- [ ] `HMP-GEN-10.04` — Preserve native and alternative model paths as qualified.

**Exit evidence:** Owner-approved release and model integration decision, independent evidence and reproducible rollback.

## 7. Aetherius OS (10 milestones; 39 sub-work items)

**Canonical repository:** [jayprophit/Aetherius-OS](https://github.com/jayprophit/Aetherius-OS) · ID 1097191957 · `master` · README blob `63f1a74da7b369ab73f8ed67b5999890356b6ab4`.

**Reconcile existing sources:** `registry/programme.json`; `registry/SCOPE_REGISTER.json`; `registry/depgraph.json`; `registry/legacy-coverage.json`; `native/`; `kernel/`; `acceptance/`. Registry directories and README excerpts were inspected, not every source requirement.

### HMP-OS-01 — Native OS scope and consolidation baseline

**Prerequisites for completion:** `HMP-P00`, `HMP-P01`, `HMP-P03`.

- [ ] `HMP-OS-01.01` — Reconcile registry P0–P31 and current master scope, legacy coverage, native/kernel and acceptance tracks.
- [ ] `HMP-OS-01.02` — Map Universal-Bridge, Poietek and IDE-Workspace/Aetherius ONE ownership and authorised absorption; protect originals until reviewed.
- [ ] `HMP-OS-01.03` — Verify existing boot and package evidence against exact heads.
- [ ] `HMP-OS-01.04` — Classify targets as native OS, host app, VM/emulation, experimental or unsupported.

**Exit evidence:** Reviewed native/product scope, migration checks and baseline; Aetherius OS default branch master recorded.

### HMP-OS-02 — Binary kernel and firmware baseline

**Prerequisites for completion:** `HMP-OS-01`.

- [ ] `HMP-OS-02.01` — Reconcile bootloader, UEFI/firmware, kernel entry, exception, memory and scheduling scope.
- [ ] `HMP-OS-02.02` — Review current VM boot evidence and safely reproduce in approved emulation.
- [ ] `HMP-OS-02.03` — Verify basic diagnostics, reproducible image and recovery path.
- [ ] `HMP-OS-02.04` — Distinguish image build, firmware acceptance, kernel boot and native hardware qualification.

**Exit evidence:** Exact image and VM boot results with logs; physical hardware unverified unless independently tested.

### HMP-OS-03 — Core system services and security

**Prerequisites for completion:** `HMP-OS-02`.

- [ ] `HMP-OS-03.01` — Map filesystem, storage, IPC, process/resource management, network and driver abstractions.
- [ ] `HMP-OS-03.02` — Verify secure defaults, user identity, permission boundaries, updates, recovery and backup in controlled VM fixtures.
- [ ] `HMP-OS-03.03` — Review firewall, application isolation and settings requirements.
- [ ] `HMP-OS-03.04` — Test crash handling, offline operation and accessibility of recovery views.

**Exit evidence:** Core services and defensive regression evidence on supported substrate.

### HMP-OS-04 — Device and hardware abstraction

**Prerequisites for completion:** `HMP-OS-03`, `HMP-P04`.

- [ ] `HMP-OS-04.01` — Reconcile binary substrate platform support; map x86-64/ARM64/RISC-V and relevant devices.
- [ ] `HMP-OS-04.02` — Review supported drivers, input/output, sensors, displays, power and portability.
- [ ] `HMP-OS-04.03` — Qualify VM, desktop, tablet, phone and embedded profiles only where feasible.
- [ ] `HMP-OS-04.04` — Define physical-hardware test needs and preserve experimentally unsupported cases.

**Exit evidence:** Compatibility matrix with test environment per target; no blanket native claims.

### HMP-OS-05 — Ternary and quantum research boundaries

**Prerequisites for completion:** `HMP-OS-02`.

- [ ] `HMP-OS-05.01` — Review ternary and quantum design documents, simulation and current feature flags.
- [ ] `HMP-OS-05.02` — Validate arithmetic and interfaces on bounded reproducible simulations.
- [ ] `HMP-OS-05.03` — Compare theoretical and measured performance, resource needs and physical limitations.
- [ ] `HMP-OS-05.04` — Keep native hardware claims and unqualified experimental modules separately disabled.

**Exit evidence:** Research and simulation evidence, clearly labelled; owner decisions on release applicability.

### HMP-OS-06 — System shell and original core experience

**Prerequisites for completion:** `HMP-OS-03`.

- [ ] `HMP-OS-06.01` — Reconcile original desktop/shell, launcher, settings and cross-device navigation.
- [ ] `HMP-OS-06.02` — Implement/repair accessibility, localisation, touch/keyboard, multiuser and offline UI where approved.
- [ ] `HMP-OS-06.03` — Verify privacy controls including child/family policies, camera/mic consent and activity logging.
- [ ] `HMP-OS-06.04` — Test system update/restore interface, usability and crash recovery.

**Exit evidence:** Working original shell using qualified services with accessibility and privacy review.

### HMP-OS-07 — Ecosystem integration and application runtime

**Prerequisites for completion:** `HMP-OS-06`, `HMP-P07`.

- [ ] `HMP-OS-07.01` — Connect approved versioned Genesis, Aetherius ONE, Agent-Bridge, Comm and Hive Mind status/data interfaces.
- [ ] `HMP-OS-07.02` — Reconcile MAT, financial, supply chain, Ergynth and Passive tools as separately versioned optional modules.
- [ ] `HMP-OS-07.03` — Verify safe app packaging, content import/export and offline fallback.
- [ ] `HMP-OS-07.04` — Use scoped original app templates and avoid duplicating shared implementations.

**Exit evidence:** Reviewed representative local ecosystem workflow with dependency/version evidence; no forced live service use.

### HMP-OS-08 — Application and platform product scope

**Prerequisites for completion:** `HMP-OS-07`.

- [ ] `HMP-OS-08.01` — Group required productivity, creative/media, commerce, education, scientific, communications and developer apps by existing ownership.
- [ ] `HMP-OS-08.02` — Complete core app/service APIs, original interfaces and user workflows within approved requirements.
- [ ] `HMP-OS-08.03` — Test privacy-preserving decentralised storage/addressing only when applicable.
- [ ] `HMP-OS-08.04` — Qualify updates, migrations, accessibility, performance and support across declared devices.

**Exit evidence:** Each mandatory application/workflow mapped to qualified implementation or explicit owner-approved deferred scope.

### HMP-OS-09 — Integrated OS qualification

**Prerequisites for completion:** `HMP-OS-04`, `HMP-OS-05`, `HMP-OS-08`.

- [ ] `HMP-OS-09.01` — Run supported VM/kernel/service/shell integration suites.
- [ ] `HMP-OS-09.02` — Independently check native hardware when available; label emulation distinctly.
- [ ] `HMP-OS-09.03` — Verify installation, upgrade, backup/restore, energy and performance on supported profiles.
- [ ] `HMP-OS-09.04` — Review release risks and compatibility with stable ecosystem interfaces.

**Exit evidence:** Revision-bound evidence matrix for supported OS release; research claims separately classified.

### HMP-OS-10 — OS release readiness

**Prerequisites for completion:** `HMP-OS-09`, `HMP-P06`.

- [ ] `HMP-OS-10.01` — Resolve mandatory boot, service, package and user-facing defects.
- [ ] `HMP-OS-10.02` — Confirm licenses, predecessor absorption approval, hardware limitations and rollback.
- [ ] `HMP-OS-10.03` — Independently accept release scope and request owner approval.

**Exit evidence:** Verified install/recovery package, release decision and supported target matrix.

## 8. Materials Atlas Table Codex (9 milestones; 35 sub-work items)

**Canonical repository:** [jayprophit/Materials-Atlas-Table-Codex---MAT](https://github.com/jayprophit/Materials-Atlas-Table-Codex---MAT) · ID 1359598022 · `main` · README blob `ffb5a58778e941cce49665871539ad37a13f3e97`.

**Reconcile existing sources:** `registry/SCOPE_REGISTER.json`; `data/registries/sources.yaml`; `docs/03-methodology/`; `docs/09-production/01-Release-Readiness-Checklist.md`; `CHANGELOG.md`. Registry directories and README excerpts were inspected, not every source requirement.

### HMP-MAT-01 — Scientific scope and evidence inventory

**Prerequisites for completion:** `HMP-P00`.

- [ ] `HMP-MAT-01.01` — Reconcile 0000 origin state and 0001–0118 elements, canonical YAML/schema and book content.
- [ ] `HMP-MAT-01.02` — Review scope register, source registry and existing acceptance/benchmark evidence.
- [ ] `HMP-MAT-01.03` — Classify empirical facts, models, hypotheses, new proposed material states and unsupported claims.
- [ ] `HMP-MAT-01.04` — Identify missing source, copyright and data-license coverage.

**Exit evidence:** Reviewed corpus/source coverage and scientific evidence classifications.

### HMP-MAT-02 — Schema, provenance and data validation

**Prerequisites for completion:** `HMP-MAT-01`.

- [ ] `HMP-MAT-02.01` — Validate records, units, uncertainty, identifiers, citations and conversion rules.
- [ ] `HMP-MAT-02.02` — Repair inconsistent field values and schema/version migrations with source citations.
- [ ] `HMP-MAT-02.03` — Preserve conflicting source measurements and experimental context.
- [ ] `HMP-MAT-02.04` — Test deterministic index generation and data roundtrips.

**Exit evidence:** Reproducible canonical data validation with traceable sources and unresolved ambiguity register.

### HMP-MAT-03 — Element, material and transformation coverage

**Prerequisites for completion:** `HMP-MAT-02`.

- [ ] `HMP-MAT-03.01` — Reconcile all element records and required properties, states and transformations.
- [ ] `HMP-MAT-03.02` — Expand missing material families, compounds/composites and structure/property relationships from verified research.
- [ ] `HMP-MAT-03.03` — Record thermodynamic and kinetic limits, conditions and measurement uncertainty.
- [ ] `HMP-MAT-03.04` — Review experimentally unverified or speculative entries explicitly.

**Exit evidence:** Source-linked scientific coverage with per-field validation; hypotheses not represented as facts.

### HMP-MAT-04 — Codex book, reader and editorial pipeline

**Prerequisites for completion:** `HMP-MAT-02`.

- [ ] `HMP-MAT-04.01` — Qualify existing book and generated indexes, chapter navigation, search, print and offline support.
- [ ] `HMP-MAT-04.02` — Repair reader accessibility, keyboard/touch layout, citations and source links.
- [ ] `HMP-MAT-04.03` — Validate generated assets from canonical source; preserve prior editions.
- [ ] `HMP-MAT-04.04` — Review editorial content and scientific accuracy independently.

**Exit evidence:** Versioned reproducible reader/book build and quality checks.

### HMP-MAT-05 — Research studio and data management

**Prerequisites for completion:** `HMP-MAT-02`.

- [ ] `HMP-MAT-05.01` — Reconcile existing studio, authoring, review and import/export scope.
- [ ] `HMP-MAT-05.02` — Validate dataset queries, visualization and records editing in approved workflows.
- [ ] `HMP-MAT-05.03` — Test protections against corrupt inputs and preservation of original data.
- [ ] `HMP-MAT-05.04` — Implement appropriate local backend/API management where required.

**Exit evidence:** Working local reader/research data interface, validation and audit trail.

### HMP-MAT-06 — Scientific integration with Genesis and OS

**Prerequisites for completion:** `HMP-MAT-03`, `HMP-MAT-05`, `HMP-P03`.

- [ ] `HMP-MAT-06.01` — Define versioned read-only knowledge interface, source citations and units.
- [ ] `HMP-MAT-06.02` — Verify representative data retrieval by approved Genesis/Aetherius clients.
- [ ] `HMP-MAT-06.03` — Qualify offline data package and uncertainty communication.
- [ ] `HMP-MAT-06.04` — Keep protected or unreviewed source material out of public ledger projections; use hashes/metadata when appropriate.

**Exit evidence:** Source-bound read-only interoperability and versioned data package tests.

### HMP-MAT-07 — Cross-platform, research validation and release build

**Prerequisites for completion:** `HMP-MAT-03`, `HMP-MAT-04`, `HMP-MAT-05`, `HMP-P04`.

- [ ] `HMP-MAT-07.01` — Verify reader across supported browsers and desktop/mobile/tablet contexts.
- [ ] `HMP-MAT-07.02` — Review quantitative calculations, physical/chemical assumptions, provenance and benchmarks.
- [ ] `HMP-MAT-07.03` — Test package rebuild, import/export, backup and accessibility.
- [ ] `HMP-MAT-07.04` — Obtain independent subject-matter review for claims requiring expertise.

**Exit evidence:** Scientific and software evidence per exact release candidate; not every field automatically independently verified.

### HMP-MAT-08 — Complete MAT approved scope

**Prerequisites for completion:** `HMP-MAT-06`, `HMP-MAT-07`.

- [ ] `HMP-MAT-08.01` — Map remaining codex, research, visualization, data, reader and platform requirements.
- [ ] `HMP-MAT-08.02` — Address independently identified issues and missing evidence.
- [ ] `HMP-MAT-08.03` — Verify appropriate decentralised data provenance only where required.
- [ ] `HMP-MAT-08.04` — Record limitations and experimentation/owner decisions.

**Exit evidence:** Complete mapped mandatory scope and qualified core scientific workflows.

### HMP-MAT-09 — Release readiness

**Prerequisites for completion:** `HMP-MAT-08`, `HMP-P06`.

- [ ] `HMP-MAT-09.01` — Review publication licences, scientific citations, accessibility and reproducibility.
- [ ] `HMP-MAT-09.02` — Complete independent scientific/software acceptance and owner release decision.
- [ ] `HMP-MAT-09.03` — Preserve archival editions and correction policy.

**Exit evidence:** Reviewed published edition and exact-revision data/software release evidence.

## 9. 3D+ Blockchain (9 milestones; 35 sub-work items)

**Canonical repository:** [jayprophit/3D-Blockchain](https://github.com/jayprophit/3D-Blockchain) · ID 1517557486 · `main` · README blob `a3f4f2a3719c3ff6d8fbc9a9cd21c3917290ba39`.

**Reconcile existing sources:** `docs/ROADMAP.md`; `docs/architecture/`; `docs/specifications/`; `evidence/`. Registry directories and README excerpts were inspected, not every source requirement.

### HMP-BC-01 — 3D+ graph architecture and source reconciliation

**Prerequisites for completion:** `HMP-P00`.

- [ ] `HMP-BC-01.01` — Reconcile existing roadmap phases 0–18 and latest owner design: main canonical chain plus divergences/convergences, arbitrary edges and nested blocks.
- [ ] `HMP-BC-01.02` — Define graph semantics independent of physical angular labels or fixed XYZ ports.
- [ ] `HMP-BC-01.03` — Map domains, apps, services and content references; keep bulk content off-consensus.
- [ ] `HMP-BC-01.04` — Classify economic, production and research scope; preserve prototype evidence.

**Exit evidence:** Reviewed graph specification, constraints and scope; coordinate display is not consensus.

### HMP-BC-02 — Graph primitives and state correctness

**Prerequisites for completion:** `HMP-BC-01`.

- [ ] `HMP-BC-02.01` — Reconcile canonical graph/node encoding, parent/reference semantics and graph invariants.
- [ ] `HMP-BC-02.02` — Qualify deterministic state roots, graph traversal, forks/convergence and integer amount representation on synthetic data.
- [ ] `HMP-BC-02.03` — Test persistence, recovery, invalid cases and version migrations.
- [ ] `HMP-BC-02.04` — Preserve old prototypes and compare graph vs projected visualization.

**Exit evidence:** Deterministic local graph/state tests and migration proof.

### HMP-BC-03 — Identity, integrity and defensive test scope

**Prerequisites for completion:** `HMP-BC-02`.

- [ ] `HMP-BC-03.01` — Review existing cryptographic primitives and identity/permission contracts against accepted standards.
- [ ] `HMP-BC-03.02` — Verify tamper/replay rejection on local synthetic fixtures.
- [ ] `HMP-BC-03.03` — Review consent, privacy and off-chain data retention; no private material on immutable ledgers.
- [ ] `HMP-BC-03.04` — Obtain independent defensive security review before any network deployment.

**Exit evidence:** Local integrity and privacy qualification with standard-based validation; no production trust claim.

### HMP-BC-04 — Consensus and distributed simulation

**Prerequisites for completion:** `HMP-BC-03`.

- [ ] `HMP-BC-04.01` — Compare available prototype consensus interfaces and finality rules.
- [ ] `HMP-BC-04.02` — Simulate bounded local nodes, divergence/convergence, recovery and inconsistent data.
- [ ] `HMP-BC-04.03` — Measure correctness, throughput and resource costs using controlled datasets.
- [ ] `HMP-BC-04.04` — Record limitations, attack-resistance review needs and unsupported designs without deploying a network.

**Exit evidence:** Reproducible closed simulation, invariant tests and measured limitations.

### HMP-BC-05 — Domain addressing and content storage

**Prerequisites for completion:** `HMP-BC-02`.

- [ ] `HMP-BC-05.01` — Qualify unique site/domain/block identifiers, sub-block composition and independent content references.
- [ ] `HMP-BC-05.02` — Test content hash validation, version history, local storage recovery and offline resolution.
- [ ] `HMP-BC-05.03` — Design gateway as an optional reviewed local prototype; avoid automatic public publication.
- [ ] `HMP-BC-05.04` — Link privacy, ownership and content licensing rules.

**Exit evidence:** Local domain/app-block mock flow with deterministic addressing and content verification.

### HMP-BC-06 — Original explorer, APIs and integration contracts

**Prerequisites for completion:** `HMP-BC-04`, `HMP-BC-05`.

- [ ] `HMP-BC-06.01` — Reconcile existing explorer frontend, graph view, backend API and schemas.
- [ ] `HMP-BC-06.02` — Test arbitrary-degree graph rendering, nested nodes, search and accessible navigation.
- [ ] `HMP-BC-06.03` — Verify documented SDK/read-only status and data export interfaces.
- [ ] `HMP-BC-06.04` — Qualify small privacy-safe evidence links for portfolio projects without public publication.

**Exit evidence:** Working original explorer and local graph API; interoperability contract tests.

### HMP-BC-07 — Economy and interoperability research

**Prerequisites for completion:** `HMP-BC-04`.

- [ ] `HMP-BC-07.01` — Map token, mock settlement, DEX, referral and cross-chain requirements as separate scope.
- [ ] `HMP-BC-07.02` — Use offline/test fixtures and deterministic accounting; no real asset transfers or live wallets.
- [ ] `HMP-BC-07.03` — Evaluate governance, legal review needs, failure modes and independent safety criteria.
- [ ] `HMP-BC-07.04` — Keep speculative protocols/research separated from approved release scope.

**Exit evidence:** Simulation evidence, explicit legal/owner gates and no live economic execution.

### HMP-BC-08 — Integrated local platform qualification

**Prerequisites for completion:** `HMP-BC-06`, `HMP-BC-07`, `HMP-P04`.

- [ ] `HMP-BC-08.01` — Qualify the agreed local ledger, explorer, domain mapping and supported client workflows.
- [ ] `HMP-BC-08.02` — Test backup/restore, compatibility, graph invariants and resource scaling.
- [ ] `HMP-BC-08.03` — Review decentralised interoperability on permitted test environments only.
- [ ] `HMP-BC-08.04` — Obtain independent assurance before any production or public network proposal.

**Exit evidence:** Exact local release candidate and separate classifications for simulation, research and production readiness.

### HMP-BC-09 — Release readiness

**Prerequisites for completion:** `HMP-BC-08`, `HMP-P06`.

- [ ] `HMP-BC-09.01` — Close agreed prototype/release requirements and independent review findings.
- [ ] `HMP-BC-09.02` — Document not-yet-qualified networking, economy and deployment features.
- [ ] `HMP-BC-09.03` — Obtain owner decision for release scope; production requirements separately reviewed.

**Exit evidence:** Owner-accepted release scope, reproducibility and known limits; no claim of global internet migration.

## 10. Financial AI System (9 milestones; 35 sub-work items)

**Canonical repository:** [jayprophit/financial-system-build](https://github.com/jayprophit/financial-system-build) · ID 1516494291 · `main` · README blob `15a78a5cdff4a1ba4120b7065ebd0d3b589cdb9c`.

**Reconcile existing sources:** `registries/legacy-financial-requirements.json`; `knowledge/`; `schemas/`; `docs/`; `tests_app/`. Registry directories and README excerpts were inspected, not every source requirement.

### HMP-FIN-01 — Financial scope, requirements and baseline

**Prerequisites for completion:** `HMP-P00`.

- [ ] `HMP-FIN-01.01` — Reconcile FIN-0001–0005, current derived requirement corpus and evidence archives.
- [ ] `HMP-FIN-01.02` — Map ledger, data, capital, portfolio, risk, execution, learning and simulation requirements.
- [ ] `HMP-FIN-01.03` — Distinguish simulated data, paper trading and live actions.
- [ ] `HMP-FIN-01.04` — Review latest exact-head tests and external data/licensing limitations.

**Exit evidence:** Reviewed requirement and data baseline; explicit paper/live boundary.

### HMP-FIN-02 — Deterministic ledger and financial data

**Prerequisites for completion:** `HMP-FIN-01`.

- [ ] `HMP-FIN-02.01` — Qualify double-entry ledger, reconciliation, cash, currency and integer/decimal calculations.
- [ ] `HMP-FIN-02.02` — Test dataset provenance, timestamping, currencies, rounding, corporate actions where in scope.
- [ ] `HMP-FIN-02.03` — Verify account/report integrity and backup/restore.
- [ ] `HMP-FIN-02.04` — Preserve test environment without real customer or account data.

**Exit evidence:** Deterministic reconciliation and accounting test evidence.

### HMP-FIN-03 — Risk and approval policy enforcement

**Prerequisites for completion:** `HMP-FIN-02`.

- [ ] `HMP-FIN-03.01` — Review existing AI-proposes-only, deterministic policy and risk checks, emergency stop and promotion rules.
- [ ] `HMP-FIN-03.02` — Verify rejection, simulated loss/stress, missing-data and recovery tests.
- [ ] `HMP-FIN-03.03` — Keep live execution disabled; separate regulatory and owner decisions.
- [ ] `HMP-FIN-03.04` — Independently review policy and test assumptions.

**Exit evidence:** Reviewed risk and safety evidence, explicit simulated environment.

### HMP-FIN-04 — Research, analytics and simulation engines

**Prerequisites for completion:** `HMP-FIN-02`, `HMP-FIN-03`.

- [ ] `HMP-FIN-04.01` — Reconcile portfolio/asset, market data, research, analytics, strategies and risk simulation scope.
- [ ] `HMP-FIN-04.02` — Validate formulae and benchmark assumptions with fixed synthetic/approved historical datasets.
- [ ] `HMP-FIN-04.03` — Test costs, slippage, exposures and uncertainty in paper mode.
- [ ] `HMP-FIN-04.04` — Document model limits, no claims of returns and no personalised investment recommendations.

**Exit evidence:** Reproducible analytics and paper simulation evidence; no live trading.

### HMP-FIN-05 — Financial dashboard and services

**Prerequisites for completion:** `HMP-FIN-02`.

- [ ] `HMP-FIN-05.01` — Qualify original frontend, backend API, reporting, admin, accessibility and exports.
- [ ] `HMP-FIN-05.02` — Verify user roles, privacy, input validation, error handling and offline mode.
- [ ] `HMP-FIN-05.03` — Test charts, portfolio and audit data against ledger source.
- [ ] `HMP-FIN-05.04` — Document data licensing and safe local setup.

**Exit evidence:** Working local dashboard/backend and ledger-consistent reports.

### HMP-FIN-06 — Ecosystem contracts

**Prerequisites for completion:** `HMP-FIN-03`, `HMP-FIN-05`, `HMP-P03`.

- [ ] `HMP-FIN-06.01` — Reconcile existing integration handoff with Comm and Genesis reporting.
- [ ] `HMP-FIN-06.02` — Test read-only financial status and approved local data fixtures with Ergynth, Supply Chain and OS.
- [ ] `HMP-FIN-06.03` — Define optional privacy-preserving decentralised evidence references without financial/identity disclosure.
- [ ] `HMP-FIN-06.04` — Preserve live payment, exchange and wallet gates.

**Exit evidence:** Reviewed non-mutating integration and documented interfaces.

### HMP-FIN-07 — Independent financial software validation

**Prerequisites for completion:** `HMP-FIN-04`, `HMP-FIN-05`, `HMP-FIN-06`.

- [ ] `HMP-FIN-07.01` — Validate calculations and scenario results with independent domain review.
- [ ] `HMP-FIN-07.02` — Audit paper simulation, policy, privacy, security and backup/restore.
- [ ] `HMP-FIN-07.03` — Qualify supported desktop/mobile/browser builds, accessibility and exports.
- [ ] `HMP-FIN-07.04` — Reconcile current evidence and release limits.

**Exit evidence:** Independent software/calculation evidence at exact revision, paper-only qualified scope.

### HMP-FIN-08 — Complete approved platform scope

**Prerequisites for completion:** `HMP-FIN-07`.

- [ ] `HMP-FIN-08.01` — Map all remaining financial requirements to implemented, tested or formally deferred work.
- [ ] `HMP-FIN-08.02` — Close missing analytics, reports, accessibility and interfaces.
- [ ] `HMP-FIN-08.03` — Complete operational docs, evidence and platform compatibility.
- [ ] `HMP-FIN-08.04` — Keep live actions, financial service/regulatory approvals and external data providers separate.

**Exit evidence:** Qualified agreed non-live product scope with explicit external approvals pending where applicable.

### HMP-FIN-09 — Release readiness

**Prerequisites for completion:** `HMP-FIN-08`, `HMP-P06`.

- [ ] `HMP-FIN-09.01` — Obtain independent acceptance and owner approval of defined product scope.
- [ ] `HMP-FIN-09.02` — Validate packages, policies, privacy, compliance review and recovery.
- [ ] `HMP-FIN-09.03` — No live account, investment, payment or trade activation without separate approval.

**Exit evidence:** Accepted release of the defined offline/paper product; live readiness never inferred.

## 11. AI Supply Chain (9 milestones; 35 sub-work items)

**Canonical repository:** [jayprophit/ai-supply-chain](https://github.com/jayprophit/ai-supply-chain) · ID 1517567962 · `main` · README blob `5c2ed0d12bd9ef11697437a80e4c0d95f8044ba7`.

**Reconcile existing sources:** `docs/OWNER_DECISIONS.md`; `docs/PUBLIC_REPORT.md`; `backend/`; `frontend/`. Registry directories and README excerpts were inspected, not every source requirement.

### HMP-SC-01 — Supply chain scope, decisions and baseline

**Prerequisites for completion:** `HMP-P00`.

- [ ] `HMP-SC-01.01` — Reconcile public report, backend/frontend features and owner decisions OD-001 to OD-005.
- [ ] `HMP-SC-01.02` — Map current real requirements for commerce, labour/trades, construction, digital, transport, food and retail.
- [ ] `HMP-SC-01.03` — Verify test baseline, offline versus live state and service endpoints.
- [ ] `HMP-SC-01.04` — Obtain/record licensing and external deployment decisions without inferring sibling licences.

**Exit evidence:** Reviewed requirements and decisions register; new licence only by owner.

### HMP-SC-02 — Catalogue, procurement and inventory core

**Prerequisites for completion:** `HMP-SC-01`.

- [ ] `HMP-SC-02.01` — Qualify products/services, supplier, RFQ/quotes, scoring, awards and purchase records on synthetic data.
- [ ] `HMP-SC-02.02` — Verify stock, reorder, demand and landed-cost calculations.
- [ ] `HMP-SC-02.03` — Test workflow integrity, validation and auditability.
- [ ] `HMP-SC-02.04` — Review data schemas and migration/backup fixtures.

**Exit evidence:** End-to-end simulated procurement and inventory evidence.

### HMP-SC-03 — Fulfilment, returns and recommerce

**Prerequisites for completion:** `HMP-SC-02`.

- [ ] `HMP-SC-03.01` — Qualify order, fulfilment, shipment, receipts and returns workflows.
- [ ] `HMP-SC-03.02` — Verify stock transitions, quality checks, refunds recorded-not-paid and internal recommerce.
- [ ] `HMP-SC-03.03` — Test channels including cold-chain and services on approved fixtures.
- [ ] `HMP-SC-03.04` — Keep external marketplace publishing and payments disabled unless separately authorised.

**Exit evidence:** Synthetic lifecycle and inventory/reconciliation acceptance evidence.

### HMP-SC-04 — Logistics, twins and robotics simulation

**Prerequisites for completion:** `HMP-SC-02`.

- [ ] `HMP-SC-04.01` — Review routing, scheduling, fleet, disruption digital twin and performance models.
- [ ] `HMP-SC-04.02` — Validate constraints and results using simulated or permitted synthetic cases.
- [ ] `HMP-SC-04.03` — Verify user-visible exception handling and data quality.
- [ ] `HMP-SC-04.04` — Review physical fleet integration separately; no unapproved physical actuation.

**Exit evidence:** Measured simulation evidence and explicit real-world hardware limits.

### HMP-SC-05 — Full-stack workflows and experience

**Prerequisites for completion:** `HMP-SC-02`, `HMP-SC-03`.

- [ ] `HMP-SC-05.01` — Qualify accessible responsive frontend, API, demo/live parity and local setup.
- [ ] `HMP-SC-05.02` — Test user roles, errors, privacy, audit, invoice/export and reporting.
- [ ] `HMP-SC-05.03` — Repair stale generated offline pages and public report evidence.
- [ ] `HMP-SC-05.04` — Test supported browsers/devices and offline behaviour.

**Exit evidence:** Revision-bound original frontend/backend workflows and parity evidence.

### HMP-SC-06 — Cross-project interfaces

**Prerequisites for completion:** `HMP-SC-03`, `HMP-SC-05`, `HMP-P03`, `HMP-FIN-06`.

- [ ] `HMP-SC-06.01` — Test approved local status/data interfaces with Genesis, Comm, Ergynth and Financial AI System.
- [ ] `HMP-SC-06.02` — Reconcile commercial, marketplace and accounting records without duplicate data.
- [ ] `HMP-SC-06.03` — Qualify Nostr/ledger metadata only where safe and in scope.
- [ ] `HMP-SC-06.04` — Preserve external listings, provider, refund and payment decisions.

**Exit evidence:** Read-only/synthetic integration evidence, explicit external gates and disabled side effects.

### HMP-SC-07 — Operational qualification

**Prerequisites for completion:** `HMP-SC-04`, `HMP-SC-05`, `HMP-SC-06`.

- [ ] `HMP-SC-07.01` — Verify representative commerce types, policy rules and exception cases.
- [ ] `HMP-SC-07.02` — Run full unit, API and browser tests; inspect skipped and current-head evidence.
- [ ] `HMP-SC-07.03` — Validate backup/restore, privacy, security, accessibility, performance and versioning.
- [ ] `HMP-SC-07.04` — Review deployment readiness without publishing backend or credentials.

**Exit evidence:** Independent-reviewed exact-revision local candidate and supported platform evidence.

### HMP-SC-08 — Complete approved scope

**Prerequisites for completion:** `HMP-SC-07`.

- [ ] `HMP-SC-08.01` — Map remaining supply-chain features to requirements and evidence.
- [ ] `HMP-SC-08.02` — Resolve missing interfaces, documentation, quality and platform gaps.
- [ ] `HMP-SC-08.03` — Obtain necessary owner decisions on license and optional external services.
- [ ] `HMP-SC-08.04` — Clearly distinguish local deployment from hosted frontend/static demo.

**Exit evidence:** All mandatory approved local product scope accepted or explicit deferral under review.

### HMP-SC-09 — Release readiness

**Prerequisites for completion:** `HMP-SC-08`, `HMP-P06`.

- [ ] `HMP-SC-09.01` — Complete independent functionality and licensing review.
- [ ] `HMP-SC-09.02` — Verify packages, support and recovery.
- [ ] `HMP-SC-09.03` — Obtain owner approval before release, real listings or payments.

**Exit evidence:** Explicit owner release decision and exact candidate acceptance.

## 12. Passive Incomes (9 milestones; 36 sub-work items)

**Canonical repository:** [jayprophit/passive-incomes](https://github.com/jayprophit/passive-incomes) · ID 1515522054 · `main` · README blob `581aafee1f303b9608ad6ac0a9d1101f938d799e`.

**Reconcile existing sources:** `registry/opportunity-lifecycle.csv`; `registry/build-queue.csv`; `registry/quality-gates.csv`; `registry/BUILD_STATUS.md`; `registry/platform-stack-matrix.csv`; `factory/`. Registry directories and README excerpts were inspected, not every source requirement.

### HMP-PI-01 — Opportunity versus product reconciliation

**Prerequisites for completion:** `HMP-P00`.

- [ ] `HMP-PI-01.01` — Reconcile 882 opportunity records, existing lifecycle IDs, source requirements, build queue and quality gates.
- [ ] `HMP-PI-01.02` — Identify duplicate implementations and shared product families; preserve each approved requirement.
- [ ] `HMP-PI-01.03` — Classify ideas, specs, prototypes, beta, released, retired and unvalidated commercial claims separately.
- [ ] `HMP-PI-01.04` — Review current portfolio-validation CI gap and source documentation.

**Exit evidence:** Reviewed inventory, product-owner scope and source-level coverage; opportunity count is not product completion.

### HMP-PI-02 — Product factory and shared templates

**Prerequisites for completion:** `HMP-PI-01`.

- [ ] `HMP-PI-02.01` — Reconcile existing factory, reusable full-stack scaffolds, data schemas and product manifests.
- [ ] `HMP-PI-02.02` — Specify reusable format families, versioned templates and quality checklists.
- [ ] `HMP-PI-02.03` — Validate deterministic generation, licensing, originality and no duplicate outputs.
- [ ] `HMP-PI-02.04` — Define exact test and packaging per product type.

**Exit evidence:** Verified factory fixtures and reusable product family templates; no claims every product has been generated.

### HMP-PI-03 — Core product build waves

**Prerequisites for completion:** `HMP-PI-02`.

- [ ] `HMP-PI-03.01` — Prioritise existing prototypes needing minimal evidence and owner-selected requirements, without promising sales.
- [ ] `HMP-PI-03.02` — Qualify spreadsheets, documents, offline calculators, utilities, original web apps and templates per applicable product.
- [ ] `HMP-PI-03.03` — Complete missing functionality, readability, usability, native compatibility and repair known failures.
- [ ] `HMP-PI-03.04` — Preserve product-specific original assets and provenance.

**Exit evidence:** Reviewed per-product candidate artefacts, native/format tests and evidence; no catalogue-as-completion accounting.

### HMP-PI-04 — Creative, CAD and media product scope

**Prerequisites for completion:** `HMP-PI-02`.

- [ ] `HMP-PI-04.01` — Reconcile owner-requested original CAD, schematics, blueprints, games/visuals, media and plugins by existing scope.
- [ ] `HMP-PI-04.02` — Validate structural/native format imports, dimensions and resource licence/ownership.
- [ ] `HMP-PI-04.03` — Use original or appropriately licensed content, check interoperability and safety.
- [ ] `HMP-PI-04.04` — Map physical/regulated designs to specialist approval where necessary.

**Exit evidence:** Original assets and tested format compatibility, clear limitations and rights.

### HMP-PI-05 — Full-stack product platform and user workflow

**Prerequisites for completion:** `HMP-PI-02`.

- [ ] `HMP-PI-05.01` — Qualify OP-881/OP-882 and existing platform interfaces, original UX and local backend.
- [ ] `HMP-PI-05.02` — Verify product catalogue, search, download, controlled checkout rehearsal, customer data boundaries.
- [ ] `HMP-PI-05.03` — Test offline/online status and platform/device matrix using approved fixtures.
- [ ] `HMP-PI-05.04` — Repair product quality, accessibility, performance and release packaging gaps.

**Exit evidence:** Local full-stack and synthetic delivery evidence with no live payments or external listing.

### HMP-PI-06 — Commercial readiness and compliance gates

**Prerequisites for completion:** `HMP-PI-03`, `HMP-PI-05`.

- [ ] `HMP-PI-06.01` — Review product-specific licences, rights, disclaimers, refund/support and consumer requirements with appropriate review.
- [ ] `HMP-PI-06.02` — Validate pricing hypotheses and demand using evidence, not forecasts.
- [ ] `HMP-PI-06.03` — Prepare listings, product descriptions, templates and fulfilment checklists without publishing or taking payments unapproved.
- [ ] `HMP-PI-06.04` — Verify real external provider, tax/legal and owner release gates separately.

**Exit evidence:** Reviewed readiness checklist for each product; no sales or live release claimed from a prototype.

### HMP-PI-07 — Portfolio integration and native qualification

**Prerequisites for completion:** `HMP-PI-04`, `HMP-PI-05`, `HMP-PI-06`, `HMP-P04`.

- [ ] `HMP-PI-07.01` — Reconcile original product packaging and existing native LibreOffice, Blender, browser/device and spreadsheet tests.
- [ ] `HMP-PI-07.02` — Test approved data/status interoperability with Financial AI, Supply Chain, Ergynth and Hive Mind.
- [ ] `HMP-PI-07.03` — Qualify private/safe decentralised product manifest metadata where applicable.
- [ ] `HMP-PI-07.04` — Preserve previous failures, exact-head results, source rights and format-specific gaps.

**Exit evidence:** Per-product/platform evidence and no false equivalence of browser mock to native qualification.

### HMP-PI-08 — Complete all owner-approved products and shared scope

**Prerequisites for completion:** `HMP-PI-07`.

- [ ] `HMP-PI-08.01` — For each in-scope opportunity, reconcile the canonical ID to a real product or explicit owner-approved no-build disposition.
- [ ] `HMP-PI-08.02` — Split each required product into its own design, implementation, packaging, testing, rights and acceptance work packages.
- [ ] `HMP-PI-08.03` — Verify per-product reusable assets without duplicate counting.
- [ ] `HMP-PI-08.04` — Continue successive reviewed waves; do not count research ideas, prototypes, exclusions or forecasts as accepted release.

**Exit evidence:** Every mandatory approved product has its own acceptance evidence; remaining ideas and explicit exclusions tracked separately.

### HMP-PI-09 — Release readiness and staged launch

**Prerequisites for completion:** `HMP-PI-08`, `HMP-P06`.

- [ ] `HMP-PI-09.01` — Complete independent review of product artifacts, license, accessibility, native compatibility and user-facing claims.
- [ ] `HMP-PI-09.02` — Obtain owner approval for a defined release/launch, listings, terms or payments separately.
- [ ] `HMP-PI-09.03` — Confirm support, refunds/returns workflow and reproducible packages.
- [ ] `HMP-PI-09.04` — Preserve evidence of actual launch only when verified.

**Exit evidence:** Per-product owner-approved release evidence; sales and revenues remain unknown unless observed.

## Portfolio measurement and reconciliation

- **Independent acceptance completion:** 100 * independently_accepted_distinct_mandatory_requirements / agreed_in_scope_mandatory_distinct_requirements. Return unknown if denominator not fully reconciled. A completed milestone also needs applicable release gate where required. Show approved exclusions separately; no silent denominator removal.
- **Implementation:** 100 * unique implemented mandatory requirements / agreed mandatory requirements; do not mix with accepted.
- **Functional test coverage:** 100 * unique mandatory requirements with current revision-bound passing applicable functional evidence / agreed mandatory requirements; skipped/stale/mocked-only not counted unless mock is the actual approved criterion.
- **Historical backfill:** Verified distinct imported source items / known in-scope source items per source; unknown when source total unavailable.
- **Portfolio aggregation:** Aggregate by unique mandatory canonical requirements or separately owner-approved non-overlapping weights. Do not average repo percentages or count references, ideas, milestones, forks, examples, messages or passing CI as accepted requirements.

Track stage status and exact evidence separately from percentages. Report coverage unknown when a denominator is incomplete. Scope changes require owner-approved version identity and before/after counts; show deferrals and exclusions separately. A milestone count is not an automatic completion denominator. Accepted changes can reopen when evidence goes stale, contracts change or regressions occur. Maintain independent acceptance and actual release approvals as separate visible metrics.

**Work record fields:** `canonical_requirement_id`, `planning_milestone_id`, `repository`, `scope_version`, `owner_or_reviewer`, `base_revision`, `result_revision`, `acceptance_criteria`, `attempt_id`, `mode`, `toolchain_and_platform`, `outcome`, `evidence_reference`, `blocker_id`, `review_status`, `owner_approval`, `next_action`, `updated_at`.

**Attempt outcomes:** `pass`, `fail`, `blocked`, `skipped`, `cancelled`, `not_run`. Retain each material action, failure, retry and input revision; deduplicate exact replay, not legitimate reproduction.

## Evidence views and agent continuity

Use existing Hive Mind reviewed work and evidence registry; candidate roadmap is a planning crosswalk, not a replacement for canonical source IDs. Derived views: Obsidian vault; Graphify; Grafana; TODO/AGENTS handoff; GitHub issues/PRs/CI; Authorised mail summaries; Defensive security scan summaries; Model-neutral reviewed continuation. Only sanitised public-safe metadata may go to public repositories or decentralised records; keep secrets, private logs, data and security-sensitive material in authorised stores. No new credentials or public deployment from roadmap.

An approved handoff contains the current requirement and scope version, exact revision, previous attempts, failed routes, dependencies, unresolved decisions, test criteria, and next reviewed work. Changing models does not change permissions or approval requirements. Training-data reuse in Genesis is a separate consent, licence, provenance and evaluation decision.

## Start here — prior evidence and first review window

Initial review sequence: `HMP-P00` → `HMP-P01` → `HMP-P02` → `HMP-P03` → `HMP-AB-01` → `HMP-ABC-01` → `HMP-HM-01` → `HMP-HM-02` → `HMP-AO-01` → `HMP-ERG-01` → `HMP-GEN-01` → `HMP-GEN-03`. Reconcile each before assigning or claiming work, especially current failures and approval gates.

- **HMP-HM-06:** [qualification](https://github.com/jayprophit/hive-mind/actions/runs/53107991387) — Prior exact-head PR #9 logs: 13/13 audit tests, zero skipped; 109 repository and 4 federation tests ran successfully; Linux/Windows smoke succeeded; macOS opt-in skipped. Open draft; not independent acceptance.
- **HMP-HM-01:** [scope_conflict](https://github.com/jayprophit/hive-mind/pull/6) — Default README still contains historical retirement direction; candidate orchestration handoff supersedes it. Reconcile scope and source references.
- **HMP-AB-01:** [defect](https://github.com/jayprophit/Agent-Bridge/issues/44) — Prior review identified main Windows state-file replacement permission error and skipped follow-on suite; no verified fix yet.
- **HMP-ABC-01:** [merge_conflict](https://github.com/jayprophit/agent-bridge-comm/pull/68) — Prior exact-head qualification passed; current-base compatibility blocked.
- **HMP-AB-03:** [pilot](https://github.com/jayprophit/Agent-Bridge/pull/43) — Crabbox implementation mocked; live provider not qualified.
- **HMP-PI-01:** [qualification_gap](https://github.com/jayprophit/passive-incomes/actions) — Earlier exact-head workflow lookup returned no runs; do not claim failure or current release acceptance.

### Refreshed PR metadata (2027-01-01)

| Repository / PR | Head | Reported runs | Mergeability |
|---|---|---|---|
| [hive-mind #6](https://github.com/jayprophit/hive-mind/pull/6) | `1148287f6446703c5701a307bcd4207e82081254` | [verify-repo 53101764823](https://github.com/jayprophit/hive-mind/actions/runs/53101764823) — success | open; mergeable reported; not merged |
| [hive-mind #7](https://github.com/jayprophit/hive-mind/pull/7) | `fcd1917ac9eeb29c96b8c900d92b7528845d0ffa` | [verify-repo 53104067646](https://github.com/jayprophit/hive-mind/actions/runs/53104067646) — success | open; mergeable reported; not merged |
| [hive-mind #8](https://github.com/jayprophit/hive-mind/pull/8) | `ff0268bd0eb6ecae8acaf059777f1d431468a7b7` | [verify-repo 53107141016](https://github.com/jayprophit/hive-mind/actions/runs/53107141016) — success | open; mergeable reported; not merged |
| [hive-mind #9](https://github.com/jayprophit/hive-mind/pull/9) | `5cb977ecb3f2f0d13812ca6cae62c4f6362c916c` | [verify-repo 53107991387](https://github.com/jayprophit/hive-mind/actions/runs/53107991387) — success | open; mergeable reported; not merged |
| [Agent-Bridge #40](https://github.com/jayprophit/Agent-Bridge/pull/40) | `ce601cf9d9538d7c549cc0a214a11b86fa4cfc9d` | [ci 52940807423](https://github.com/jayprophit/Agent-Bridge/actions/runs/52940807423) — success | open; mergeable reported; not merged |
| [Agent-Bridge #43](https://github.com/jayprophit/Agent-Bridge/pull/43) | `58ae70eb9aceb364c4ae7df1a8aa6103eefac746` | [engineering-bridge-qualify 53061683829](https://github.com/jayprophit/Agent-Bridge/actions/runs/53061683829) — success; [Comm transport qualification 53061683858](https://github.com/jayprophit/Agent-Bridge/actions/runs/53061683858) — success; [Main local scoped qualification 53061683845](https://github.com/jayprophit/Agent-Bridge/actions/runs/53061683845) — success; [Scoped canonical audit criteria qualification 53061683749](https://github.com/jayprophit/Agent-Bridge/actions/runs/53061683749) — success; [ci 53061683856](https://github.com/jayprophit/Agent-Bridge/actions/runs/53061683856) — success | open; mergeable reported; not merged |
| [agent-bridge-comm #68](https://github.com/jayprophit/agent-bridge-comm/pull/68) | `284ad769d09bbfa5d71d8af22aa565840030af3c` | [Comm live qualification 52625202150](https://github.com/jayprophit/agent-bridge-comm/actions/runs/52625202150) — success | open; not mergeable reported; not merged |

## Limitations and validation

- Plan based on current repository metadata, README excerpts, registry paths, prior verified CI and owner decisions; existing source leaf requirements not exhaustively parsed. Subwork is a detailed baseline, not a verified exhaustive list or canonical requirement count.
- New HMP IDs are provisional grouping IDs; map existing permanent source IDs before assigning work. Older PF, B, P and other stage IDs remain valid as source references.
- 12 active projects verified, wider 605 inventory previously reported but not independently recounted in this turn. Treat additional authorised projects as classification/reconciliation items, not included in completion denominator without owner scope.
- No native platform, build, release, independent acceptance or actual completion percentage asserted by this roadmap. No live finance, marketplace, device actuation, unrestricted external execution or unauthorised data transfer.

Validation: 121 unique planning milestone IDs; 487 unique sub-work IDs; all dependency references resolve; directed graph acyclic. Structural validation does not establish scope completeness, production readiness or any independent acceptance.
