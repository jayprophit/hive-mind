# Portfolio baseline and audit gate repair — 2027-01-01

Snapshot ID: `PORTFOLIO-BASELINE-20270101-02`

Source: authenticated GitHub repository, default branch and exact-head workflow metadata; this is a point-in-time observation, not local checkout verification or independent acceptance. The 12 active repository names were reconciled to the earlier portfolio handoff and stable GitHub repository IDs. The larger portfolio catalogue and historical backfill remain separate.

## Active repository baseline

| Repository (GitHub ID) | Default branch | Exact returned revision | Push workflow observations at revision |
|---|---|---|---|
| [Agent-Bridge](https://github.com/jayprophit/Agent-Bridge) (1366437060) | main | `a9bd6ae1e0a2af7a55d043b245b65653b93c924f` | [ci 53060778726](https://github.com/jayprophit/Agent-Bridge/actions/runs/53060778726) — failure; [ci 52950004974](https://github.com/jayprophit/Agent-Bridge/actions/runs/52950004974) — success; [Scoped canonical audit criteria qualification 52950005029](https://github.com/jayprophit/Agent-Bridge/actions/runs/52950005029) — success |
| [agent-bridge-comm](https://github.com/jayprophit/agent-bridge-comm) (1514629920) | main | `d28641fd5ed0bddc33c8d29375aa3eaff61c1485` | [Comm live qualification 53105912468](https://github.com/jayprophit/agent-bridge-comm/actions/runs/53105912468) — success |
| [hive-mind](https://github.com/jayprophit/hive-mind) (1454420236) | main | `ad68e038940c13b5f992acd754169af21027c7b1` | [verify-repo 52920070497](https://github.com/jayprophit/hive-mind/actions/runs/52920070497) — success |
| [Aetherius_One](https://github.com/jayprophit/Aetherius_One) (1503436834) | main | `9b6bc1fa5ddc5a8e8a36386a88dd463306b3b515fa5c69b8163bbd46b2142a18` | [evidence-dependencies 52920235440](https://github.com/jayprophit/Aetherius_One/actions/runs/52920235440) — success; [independent-acceptance-checks 52920235451](https://github.com/jayprophit/Aetherius_One/actions/runs/52920235451) — success; [validate 52920235452](https://github.com/jayprophit/Aetherius_One/actions/runs/52920235452) — success |
| [Ergynth](https://github.com/jayprophit/Ergynth) (1512322770) | main | `6c3c50ebf3fb6b06f514cbaf2063faca118e3bb1b0b873584d556c277ec247db` | [ci 52919032694](https://github.com/jayprophit/Ergynth/actions/runs/52919032694) — success; [stage96-qualification 52919032829](https://github.com/jayprophit/Ergynth/actions/runs/52919032829) — success; [stage95-qualification 52919032688](https://github.com/jayprophit/Ergynth/actions/runs/52919032688) — success; [pages 52919032734](https://github.com/jayprophit/Ergynth/actions/runs/52919032734) — success; [e2e-backend 52919032654](https://github.com/jayprophit/Ergynth/actions/runs/52919032654) — success; [stage97-profiles 52919032741](https://github.com/jayprophit/Ergynth/actions/runs/52919032741) — success; [quality 52919032802](https://github.com/jayprophit/Ergynth/actions/runs/52919032802) — success |
| [Genesis](https://github.com/jayprophit/Genesis) (1353874301) | main | `b7377c0745f489186612573710ee1ead83aec9dd` | [Historical handoff integrity 53105779422](https://github.com/jayprophit/Genesis/actions/runs/53105779422) — success |
| [Aetherius-OS](https://github.com/jayprophit/Aetherius-OS) (1097191957) | master | `7ce26a07868b8f1e67eb471d16c12c54b0d5df70` | [Deploy web app (GitHub Pages) 52940839014](https://github.com/jayprophit/Aetherius-OS/actions/runs/52940839014) — success; [Aetherius native kernel boot qualification 52940839021](https://github.com/jayprophit/Aetherius-OS/actions/runs/52940839021) — success; [Aetherius Apps 52940839005](https://github.com/jayprophit/Aetherius-OS/actions/runs/52940839005) — success; [Aetherius OS 52940838916](https://github.com/jayprophit/Aetherius-OS/actions/runs/52940838916) — success |
| [Materials-Atlas-Table-Codex---MAT](https://github.com/jayprophit/Materials-Atlas-Table-Codex---MAT) (1359598022) | main | `276fac5674637ac78969d2ea196add49f18711c1` | [MAT reader offline qualification 52922404551](https://github.com/jayprophit/Materials-Atlas-Table-Codex---MAT/actions/runs/52922404551) — success; [validate 52922404568](https://github.com/jayprophit/Materials-Atlas-Table-Codex---MAT/actions/runs/52922404568) — success |
| [financial-system-build](https://github.com/jayprophit/financial-system-build) (1516494291) | main | `498c22d8317aaed31f2f52e094b33376be8161fd` | [ci 53105409385](https://github.com/jayprophit/financial-system-build/actions/runs/53105409385) — success |
| [passive-incomes](https://github.com/jayprophit/passive-incomes) (1515522054) | main | `5c8632fc2b0fb2c04c6a439dff5f0876e8bc6da7` | No exact-head push runs returned |
| [3D-Blockchain](https://github.com/jayprophit/3D-Blockchain) (1517557486) | main | `7e66ab0d285d52df65ba88dcaac80176ea1d71bf` | [ci 52799772708](https://github.com/jayprophit/3D-Blockchain/actions/runs/52799772708) — success |
| [ai-supply-chain](https://github.com/jayprophit/ai-supply-chain) (1517567962) | main | `72f670c6949cb6830855721925c016b1fbe6be2d` | [CI 52797057655](https://github.com/jayprophit/ai-supply-chain/actions/runs/52797057655) — success |

Aetherius ONE and Ergynth have 64-character revision values returned by the API; retain them as reported instead of truncating. Aetherius OS defaults to `master`, not `main`. Snapshot: 12/12 repository and default-branch identities verified; 24 reported push-run successes, 1 failure, 1 repository with no exact-head push run. Different runs at the same head are preserved rather than treating a previous success as a replacement for a failure. Empty run listings are unknown qualification, not failed tests. Historical data is not yet imported.

## Hive Mind PR #8 — qualification-evidence gap

Provisional finding ID: `hive-mind:ci:53107141016:portfolio-audit-skipped` (reconcile with canonical defect IDs).

- [PR #8](https://github.com/jayprophit/hive-mind/pull/8), exact head `ff0268bd0eb6ecae8acaf059777f1d431468a7b7`.
- [verify-repo run 53107141016](https://github.com/jayprophit/hive-mind/actions/runs/53107141016) concluded success. Linux and Windows smoke jobs passed; macOS opt-in job skipped.
- [Verify job 164452758712](https://github.com/jayprophit/hive-mind/actions/runs/53107141016/job/164452758712): log shows 109 repository tests reported, 13 skipped, and 4 federation tests run successfully. All 13 portfolio audit cases were skipped with the reason `optional jsonschema qualification dependency missing`.
- Repair candidate adds explicit hosted-only `jsonschema==4.26.0` installation and strict focused gate before the ordinary suite. Gate requires discovery of at least the existing 13 tests, all discovered tests run, successful result and zero skips. Existing full suite, smoke jobs and privileges unchanged.
- Local scoped reproduction in a separate temporary execution workspace (Python 3.12.16, jsonschema 4.26.0; exact PR #8 test, auditor, schema and fixture retrieved via GitHub): 13/13 passed, 0 skipped. A negative control using Python `-S` hid site packages and produced 13 skips and gate exit 1. Workflow YAML and dependency step ordering validated. This is not a test of GitHub's Python 3.13 environment or the Codespace in this batch.
- Candidate hosted qualification and independent review remain pending at note creation; retain original skipped result after a later pass.

## Other priority PR observations

| Candidate | Exact head | Reported workflow result | Merge status at retrieval |
|---|---|---|---|
| [hive-mind #6](https://github.com/jayprophit/hive-mind/pull/6) | `1148287f6446703c5701a307bcd4207e82081254` | [verify-repo 53101764823](https://github.com/jayprophit/hive-mind/actions/runs/53101764823) — success | open; mergeable reported; not merged |
| [hive-mind #7](https://github.com/jayprophit/hive-mind/pull/7) | `fcd1917ac9eeb29c96b8c900d92b7528845d0ffa` | [verify-repo 53104067646](https://github.com/jayprophit/hive-mind/actions/runs/53104067646) — success | open; mergeable reported; not merged |
| [hive-mind #8](https://github.com/jayprophit/hive-mind/pull/8) | `ff0268bd0eb6ecae8acaf059777f1d431468a7b7` | [verify-repo 53107141016](https://github.com/jayprophit/hive-mind/actions/runs/53107141016) — success | open; mergeable reported; not merged |
| [Agent-Bridge #40](https://github.com/jayprophit/Agent-Bridge/pull/40) | `ce601cf9d9538d7c549cc0a214a11b86fa4cfc9d` | [ci 52940807423](https://github.com/jayprophit/Agent-Bridge/actions/runs/52940807423) — success | open; mergeable reported; not merged |
| [Agent-Bridge #43](https://github.com/jayprophit/Agent-Bridge/pull/43) | `58ae70eb9aceb364c4ae7df1a8aa6103eefac746` | [engineering-bridge-qualify 53061683829](https://github.com/jayprophit/Agent-Bridge/actions/runs/53061683829) — success; [Comm transport qualification 53061683858](https://github.com/jayprophit/Agent-Bridge/actions/runs/53061683858) — success; [Main local scoped qualification 53061683845](https://github.com/jayprophit/Agent-Bridge/actions/runs/53061683845) — success; [Scoped canonical audit criteria qualification 53061683749](https://github.com/jayprophit/Agent-Bridge/actions/runs/53061683749) — success; [ci 53061683856](https://github.com/jayprophit/Agent-Bridge/actions/runs/53061683856) — success | open; mergeable reported; not merged |
| [agent-bridge-comm #68](https://github.com/jayprophit/agent-bridge-comm/pull/68) | `284ad769d09bbfa5d71d8af22aa565840030af3c` | [Comm live qualification 52625202150](https://github.com/jayprophit/agent-bridge-comm/actions/runs/52625202150) — success | open; not mergeable reported; not merged |

## Additional unresolved items

- Agent-Bridge main: [fast gate job 164304987137](https://github.com/jayprophit/Agent-Bridge/actions/runs/53060778726/job/164304987137) reported 1 failed, 2787 passed, 142 skipped, 55 deselected. Failing test: `tests/test_capability_proxy.py::CapabilityProxyTests::test_two_independent_processes_share_single_dispatch_claim`. The subsequent full suite was skipped. Prior exact-head successes do not close this result; independent diagnosis and reviewed remediation required. No dispatch or access-control changes made by this batch.
- Agent-Bridge-Comm #68: not mergeable; prior Codespace analysis recovered shallow history and located conflicts. Current main has a successful run; historical PR qualification does not settle current-base compatibility.
- Passive Incomes: exact-head all-event Actions query also returned zero runs; qualification unknown. Reconcile trigger policy and existing evidence before claiming a defect or running additional workflows.
- Genesis and all other repositories: historical/partial workflow evidence is not proof of entire application, native platform or release qualification.
- Graphify executable was unavailable in prior Codespace check and remains unqualified. Automatic Obsidian, Grafana, TODO and communications projections, wider catalogue reconciliation and independent acceptance remain pending.

## Completion and handoff

This repair and evidence snapshot are distinct from a full portfolio build; no default branches merged and no paid resources requested. Preserve original evidence, resolve provisional identities against canonical records and review candidate CI at its final revision. Continue scoped maintenance of existing repositories, without bypassing gates or enabling unqualified execution.
