# Hosted qualification evidence (reported by Kai verification)

## P1f hosted success (Kai verified)

- Commit `cc248e71daea7d6cb8053e8fcca44df3b6325cc2`: verify-repo workflow run **52901243626** completed success. Individual job logs not re-inspected by Pi at this revision; new P1g commit requires fresh hosted run.


## P1e hosted success (Kai verified)

- Commit `87c319cb52ae9df7efd40ea9d94dee80a6f8fe1c`: verify-repo workflow run **52854850225 (#159)** completed success. Job step-level logs were not individually retrieved by Pi at this revision; new commit adds further tests requiring fresh hosted run.

## P1f additional tests (pending hosted)

- Durable nonce-store concurrency/restart, evidence-gated budget reconciliation, durable lease fencing and a hosted independent-process single-winner lease claim test.


## P1d failure and remediation lineage

- `8384ff95…` workflow **52850515129 failed** on `test_hm_f028_interrupted_process_reservation_recovery` (`5.0 != 2.0`) in primary, Ubuntu and Windows jobs. Root cause: incorrect test expectation (outstanding reservations correctly summed to 5 after 2 + 3 allocations).
- Kai remediation commit **`afafb7bd4bd2ac894fa487ad0f1b96a0f47759ba`** corrected and strengthened the test; production ledger unchanged.
- Hosted result retrieved for `afafb7bd…`: workflow **52853864840 (run #154) success**.

## P1e additional qualification tests (pending hosted)

- Added separate abrupt process-termination test (`child.kill()` after durable reservation) verifying capacity remains constrained and release restores capacity.
- Added signed request binding tests (worker/tenant/operation/task/payload digest/policy version/nonce/expiry).


## P1c hosted confirmation (Kai independently retrieved)

Commit `f9131d43fe7281dbab0415f8ee9c5fc926661526`, workflow **52846559890 success**:
- primary verification job `163593265956` — success
- Ubuntu cross-OS job `163593266239` — success
- Windows cross-OS job `163593266575` — success
- macOS optional job `163593268556` — skipped
- repository/federation tests, benchmark/scorecard, Ubuntu and Windows multi-process budget qualification all passed.

## Earlier hosted records

This file records hosted GitHub Actions results supplied for the exact commits.
Local iOS test runs are not equivalent to these hosted results; hosted success
is regression evidence, not independent defect closure or live collective
intelligence qualification.

| Commit | Workflow run | Result |
|---|---|---|
| `3c083967d6bca48b4bc94c98e0282f9dab8c6a68` | `52795166499` | Success |
| `2b19de46a0b190755960d8f57b19116ac9dc6979` | `52807735415` | Success |

Reported hosted verification for `2b19de46…`:
- verification job `163461303134`, Linux `163461302735`, Windows `163461303120`, macOS `163461305475` (skipped — opt-in).
- repository tests **57/57**, federation tests **4/4**, benchmark **21/21 checks**, **50/50 fixture rubric**.
- Linux smoke passed, Windows smoke passed, macOS opt-in skipped, hosted live HTTP server test passed.
- benchmark artifact `18266912415`, size 1,315 bytes, reported SHA-256 `e3cdd180c80aedb400f9ea4639a0bc0cd739eb8e2ef0ba2dbc17e88041d47986`.
- benchmark duration reported 1,955.1 ms.

Note: this revision adds a hosted-runner-only genuine independent-process budget
test (`tests/test_p1_hosted.py`), skipped on iOS where subprocess is unavailable.
It executes on hosted Linux/Windows CI; until its hosted result is observed this
increment is not hosted-qualified.

## Reported P1b hosted result (Kai)

- Commit `d251076baf57da3cb87b93712a25fb6426b0e5cb`, workflow `52842073496` success,
  verification job `163577995037`.
- Repository tests **67/67**, federation **4/4**, benchmark **21/21 / 50/50** fixture,
  Linux + Windows smoke passed, macOS opt-in skipped, benchmark duration 1,470 ms.
- `test_hm_f017_f028_real_independent_processes_share_budget ... ok` passed in the
  primary verification job. Windows job was cross-platform smoke only; full
  multi-process suite on Windows was not previously established.
- This revision adds a `cross-platform-smoke` matrix step that runs
  `tests/test_p1_hosted.py` on both Ubuntu and Windows runners; its hosted result
  remains pending.

Distinction: hosted HTTP success does not qualify native iOS HTTP serving;
iOS continues to use `InProcessBus` or remote transport.
