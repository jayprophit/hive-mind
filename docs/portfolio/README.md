# Portfolio roadmap and source index — 2027-01-01

This is a reviewed-source inventory **candidate**, not an execution queue or release acceptance. Projects is the portfolio-wide Pi conversation, not a GitHub repository. Hive Mind is the intended permanent coordinator.

- [Master roadmap](master-roadmap.md): shared prerequisites, milestone ordering, sub-work, dependencies, exit criteria, and proposed acceptance gates.
- [Machine-readable roadmap](master-roadmap.json): all original HMP IDs preserved, status unassessed.
- [Source index](index.json): exact repository revisions, per-repository counts and provisional milestone-to-source groups.
- [Work/evidence contract](../PORTFOLIO-ORCHESTRATION.md): record actual results and blockers separately, avoid duplicate implementation.

## Repository-by-repository coverage

| Project ID | Pinned repository | Milestones / sub-work | Read files | Source observations | Distinct kind/ID | Source map |
|---|---|---:|---:|---:|---:|---|
| AB | [Agent-Bridge](https://github.com/jayprophit/Agent-Bridge/tree/a9bd6ae1e0a2af7a55d043b245b65653b93c924f) | 9 / 36 | 6 | 489 | 489 | [JSON](source-maps/AB.json) |
| ABC | [agent-bridge-comm](https://github.com/jayprophit/agent-bridge-comm/tree/d28641fd5ed0bddc33c8d29375aa3eaff61c1485) | 9 / 34 | 6 | 64 | 64 | [JSON](source-maps/ABC.json) |
| HM | [hive-mind](https://github.com/jayprophit/hive-mind/tree/ad68e038940c13b5f992acd754169af21027c7b1) | 9 / 36 | 5 | 192 | 192 | [JSON](source-maps/HM.json) |
| AO | [Aetherius_One](https://github.com/jayprophit/Aetherius_One/tree/9b6bc1fa5ddc5a8e8a36386a88dd463306b3b515fa5c69b8163bbd46b2142a18) | 9 / 35 | 8 | 1311 | 1311 | [JSON](source-maps/AO.json) |
| ERG | [Ergynth](https://github.com/jayprophit/Ergynth/tree/6c3c50ebf3fb6b06f514cbaf2063faca118e3bb1b0b873584d556c277ec247db) | 8 / 31 | 5 | 978 | 978 | [JSON](source-maps/ERG.json) |
| GEN | [Genesis](https://github.com/jayprophit/Genesis/tree/b7377c0745f489186612573710ee1ead83aec9dd) | 10 / 40 | 16 | 258 | 258 | [JSON](source-maps/GEN.json) |
| OS | [Aetherius-OS](https://github.com/jayprophit/Aetherius-OS/tree/7ce26a07868b8f1e67eb471d16c12c54b0d5df70) | 10 / 39 | 9 | 1070 | 1070 | [JSON](source-maps/OS.json) |
| MAT | [Materials-Atlas-Table-Codex---MAT](https://github.com/jayprophit/Materials-Atlas-Table-Codex---MAT/tree/276fac5674637ac78969d2ea196add49f18711c1) | 9 / 35 | 10 | 611 | 611 | [JSON](source-maps/MAT.json) |
| BC | [3D-Blockchain](https://github.com/jayprophit/3D-Blockchain/tree/7e66ab0d285d52df65ba88dcaac80176ea1d71bf) | 9 / 35 | 5 | 19 | 19 | [JSON](source-maps/BC.json) |
| FIN | [financial-system-build](https://github.com/jayprophit/financial-system-build/tree/498c22d8317aaed31f2f52e094b33376be8161fd) | 9 / 35 | 6 | 439 | 222 | [JSON](source-maps/FIN.json) |
| SC | [ai-supply-chain](https://github.com/jayprophit/ai-supply-chain/tree/72f670c6949cb6830855721925c016b1fbe6be2d) | 9 / 35 | 4 | 25 | 25 | [JSON](source-maps/SC.json) |
| PI | [passive-incomes](https://github.com/jayprophit/passive-incomes/tree/5c8632fc2b0fb2c04c6a439dff5f0876e8bc6da7) | 9 / 36 | 6 | 2662 | 898 | [JSON](source-maps/PI.json) |

Totals: **12 active projects, 121 milestones, 487 planned sub-work items, 86 source files, 8118 source observations and 6137 distinct repository/kind/ID keys**. The 1981 repeated keys are retained observations, not new work. Shared PORT prerequisites account for the difference between project rows and roadmap totals.

Counts mix requirements, historical records, source citations, programme phases, blockers, opportunities, inventory entries and other evidence. They are **not a completed-work denominator**. In particular: the 601 Aetherius ONE repository references are inventory, the 882 Passive Incomes opportunity IDs are not 882 finished or owner-approved products, and the 960 Aetherius OS historical records need current ownership and evidence reconciliation.

## Safe continuation for any authorised worker

1. Start with the existing approved work record or source ID; check the current repository revision, open work/PRs, existing scope and approval status before making changes.
2. Read the relevant source-map row. Its locator is a JSON pointer (zero-based arrays), or a 1-based source line. Source indices are zero-based into that file's source manifest. The manifest pins both Git revision and blob identity. Reported source status/owner is an observation, not verified present status. A numbered table row is source-local, not a newly assigned canonical ID.
3. Review original requirements, acceptance criteria and dependencies. Map the exact source item to the existing HMP milestone/sub-work; hypothesis groups are **not validated atomic equivalence**. Do not create a duplicate issue merely because another view has a different ID.
4. Record any genuine discrepancy, blocker or approval requirement in the reviewed common work/evidence record. Preserve earlier attempts, failures, skipped/cancelled runs and independent verification. Separate manual planning from actual reported and independently accepted work.
5. Use a dedicated candidate branch with the repository's documented test process. Do not merge, expand permissions, deploy, or incur additional cost without the corresponding approval. This index gives no new authority.

## Remaining scope

- Exact atomic crosswalk and acceptance: unassessed. Validate equivalence, cross-repo ownership, evidence provenance and dependencies with repository maintainers.
- Historic commits, issue/PR discussions, all CI outcomes, communication records, and additional referenced repositories have not been exhaustively imported.
- MAT's multi-megabyte TODO and completion matrix are discovered, not exhaustively reconciled. Supply Chain's public report and decisions do not substitute for a complete leaf-requirement register. See each map's coverage_gaps and directory_inventory for the other retained boundaries.
- The HMP master roadmap is the preserved planning baseline; newer source observations are separate. Preserve earlier IDs and history; do not silently change completion metrics.
- Obsidian has a linked snapshot. Graphify, dashboard, TODO and mail projections remain separate qualification work. No live service, worker provisioning, execution, independent qualification, or 100% build claim is implied.

## Validation

Run the repository's normal CI and the local read-only structural validator `python scripts/validate_portfolio_source_map.py`. It checks project/milestone identities, dependency cycles, source references, counts, and acceptance boundaries. It cannot validate factual source content, independence or actual deployment; refresh source evidence separately.
