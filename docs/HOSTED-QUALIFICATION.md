# Hosted qualification evidence (reported by Kai verification)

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

Distinction: hosted HTTP success does not qualify native iOS HTTP serving;
iOS continues to use `InProcessBus` or remote transport.
