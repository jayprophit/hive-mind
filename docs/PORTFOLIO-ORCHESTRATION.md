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

## Integration qualification gates

1. Review current Hive Mind collective and governance functionality; retain existing controls. Reconcile the open PRs against their current base without overwriting others' work.
2. Review Agent-Bridge's and Agent-Bridge-Comm's current interfaces and exact-head qualification. Preserve capability checks, authorization, isolation, message integrity and acknowledgements.
3. Demonstrate an owner-reviewed, non-mutating status handoff from Projects Pi chat to Hive Mind and back through the approved interface using a synthetic work record. Verify the record and its provenance; keep live job dispatch disabled until separately approved and qualified.
4. Verify a local full-stack health/status build on the shared environment using existing repository tests. Report frontend/backend, platform and decentralized support as separate evidence categories.
5. Only claim that Hive Mind is the active portfolio orchestrator once this handoff and its independent review are complete. Until then, Projects Pi remains the interim coordinator.

## Portfolio priorities and constraints

Primary sequence: Agent-Bridge and Agent-Bridge-Comm, Hive Mind, Aetherius ONE, Ergynth, Genesis. Work on other active repositories when dependency work is needed; preserve separate evidence and ownership. Use isolated feature branches and worktrees, reviewed changes, and explicit release approval. Never treat the shared Codespace as authorization to use unrelated repos, services or credentials. No additional paid resources; confirm remaining allowance before any billable operation. Preserve existing work, licences, independent acceptance and genuine security gates, and keep heavy builds within the shared resource capacity.

Cross-platform qualification must distinguish native tests, emulated tests, cross-compilation, mocks and unsupported targets. No single Linux Codespace demonstrates every OS or device.
