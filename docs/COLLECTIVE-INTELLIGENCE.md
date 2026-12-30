# Hive Mind collective intelligence architecture

Hive Mind coordinates collective intelligence. It does **not** duplicate:
- **Agent-Bridge** execution authority (tools, approvals, sandboxed execution),
- **Agent-Bridge Comm** communication authority (durable message queue),
- **Genesis** native model/cognition architecture.

## Layers (`hive_app/collective.py`, `hive.collective/v1`)

| Layer | Mechanisms |
|---|---|
| Collective memory | working, episodic, semantic, procedural, collective; versioning, correction, retention, permission-controlled sharing (memory update ≠ model fine-tuning) |
| Collective reasoning | independent proposals, critique, evidence comparison, contradiction detection, hypothesis competition, weighted consensus, disagreement preservation, confidence, synthesis |
| Collective learning | feedback/verification records, failure preservation, experience sharing, evaluation |
| Collective perception | distributed information gathering (future adapters) |
| Collective planning | task decomposition, dependencies, priority scheduling, workload balancing, checkpoints |
| Collective creativity | cross-domain synthesis via the Inspiration Atlas and research workflow |
| Collective execution | delegation to registered nodes; governed by Agent-Bridge |
| Collective verification | critique, contradiction detection, independent review requirement |
| Coordination & governance | roles, capability grants, approval gates, budgets, revocation, audit |

## Implemented bounded mechanisms

- **`AgentRegistry`** — identities, roles, capabilities, availability, discovery, dynamic team assembly, hierarchy metadata, uncovered-capability reporting.
- **`TaskBoard`** — decomposition, dependencies, priority scheduling, cycle/block reporting, worker capacity + workload balancing.
- **`MemoryStore`** — five memory types, versioning, corrections, deletion, retention cap, export; explicitly records `model_finetune_performed: False`.
- **`collective_reason`** — evidence/weight synthesis; returns `consensus_is_proof: False`, preserves minority claims and contested items, requires independent review.
- **`critique` / `detect_contradictions`** — flags missing evidence/overconfidence; preserves opposing claims.
- **`reasoning_benchmark`** — deterministic fixture comparing individual vs collective accuracy; collective 1.0 vs individual 0.667 on fixture, labelled mechanism check only.
- **`collective_status`** — read-only API summary (`GET /api/collective`, `/api/v1/collective`).

## Authority and safety boundaries

- Consensus is not proof; minority/contradictory evidence is retained.
- Agent-Bridge executes; Hive Mind only coordinates/delegates.
- Collective memory updates do not claim model fine-tuning.
- Untrusted research/messages cannot grant capabilities; see `docs/RESEARCH-WORKFLOW.md` and governance policy.
- No claim of multi-process distributed computing from in-process tests; federation tests remain the process-level evidence.
