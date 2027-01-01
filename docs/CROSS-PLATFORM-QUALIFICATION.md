# Cross-platform qualification and skipped-test investigation

## Current qualification evidence

- Local benchmark and tests run on iPadOS Python 3.14.7 (phone sandbox).
- CI `verify-repo` now runs native qualification on hosted runners for Linux x64,
  Linux ARM64, Windows x64, macOS Intel x64 and macOS Apple Silicon ARM64.
- Latest completed run: 53153969015 on head `5fe656900d45cf3f2ea90e7592756370d5b14e89`
  (PR #23, base `feature/dependency-registry`). All six jobs passed: `verify` and
  all five native platform jobs. Each native job asserts `platform.system()` and
  `platform.machine()` before running the full regression suites.
- Apple Silicon evidence from job 164599285546: runner image `macos-15-arm64`,
  `runner OS=Darwin arch=arm64`, `QUALIFICATION_SUMMARY tests=112 passed=112
  skipped=0 failures=0 errors=0`.
- Earlier completed run 53153482674 on head `1814b55c9beac88b34b0eb028da5c2d1b3daaa31`
  also passed all five native platform jobs, including macOS Intel x64
  (`macos-15-intel`, expected arch `x86_64`).
- Federation two-node HTTP and Agent-Bridge qualification workflows are separate
  dispatch jobs requiring real process/socket support.

## Skipped test: `FullStackHttpTests.test_live_http_server`

- **Where:** `tests/test_app.py`, skipped only when `sys.platform == "ios"`.
- **Why skipped:** the iOS Python sandbox in this environment cannot bind local
  TCP sockets (`socket.bind(('127.0.0.1', 0))` hangs / is unsupported). The
  limitation is confirmed at the socket API boundary before any application
  code runs; pure dispatch tests still execute all full-stack route logic.
- **Classification:** environment/platform sandbox limitation, not an
  implementation defect in the HTTP handler. Hosted Linux CI runs the live
  socket smoke test without the skip.
- **Not qualified yet:** iOS live-socket HTTP serving is *not* claimed. Desktop
  Windows/macOS/Linux remain the supported local-server targets; if iOS socket
  support becomes available, the skip can be removed and qualification added.

## Reproduce

```bash
python scripts/benchmark_build.py --check
python -m unittest discover -s tests -p 'test_*.py' -v
# hosted Linux/Windows:
python -m unittest discover -s tests -p 'test_app.py' -v
```
