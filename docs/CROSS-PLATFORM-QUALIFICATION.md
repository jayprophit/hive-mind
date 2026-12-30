# Cross-platform qualification and skipped-test investigation

## Current qualification evidence

- Local benchmark and tests run on iPadOS Python 3.14.7 (phone sandbox).
- CI `verify-repo` runs Ubuntu + Windows smoke on hosted runners; latest verified
  passing run recorded in Actions history.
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
