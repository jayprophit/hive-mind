# Hive Mind CLI and unified preflight

`scripts/hive.py` connects management commands to existing Hive Mind modules.
Commands are read-only except for explicit scan output files.

| Command | Purpose |
|---|---|
| `hive inventory` | OS, CPU architecture, tool presence and storage inventory |
| `hive doctor --profile core` | Dependency profile and storage reserve check |
| `hive plan --profile core` | Dry-run dependency install/verify plan; executes nothing |
| `hive preflight --profile core` | Unified install/cloud/worker/resource decision |
| `hive workers` | Lists public worker registry records |
| `hive scan` | Bounded repository file/test/doc scan |
| `hive status` | Service, stack and knowledge status with inventory fallback |
| `hive evidence` | Evidence file sizes, SHA-256 hashes and JSON validity |

Use `--json` after any subcommand for machine-readable output.

Preflight is fail-closed. It checks OS/architecture, dependency profile,
storage, requested memory/CPU, cloud registry validity, authenticated active
worker availability when required, owner authorisation when required, and
zero-expenditure limits. Both the estimate and requested ceiling must be zero.
Preflight reports readiness only. Request-supplied proof cannot authenticate
an owner. Required authorisation fails closed and execution stays disabled
pending independent verification and task-bound reservations.

WorkerRegistry uses SQLite WAL on local storage. Use a separate database
per trust boundary. The CLI reads `data/workers.sqlite3` by default, or use
`workers --registry PATH` and `preflight --workers-registry PATH`.
Legacy JSON cannot be loaded as SQLite. Preserve the old file and reconcile
revocations before any authorised re-enrolment. There is no automatic import.
Keep databases and sidecars private and outside version control. Supply only
non-sensitive inventory metadata. The library stores token fingerprints.
Each successful mutation writes a worker_events row in the same transaction.
A heartbeat activates a registered worker. Draining workers stay unavailable,
suspension blocks heartbeats, and revoked IDs cannot be resumed. Resumption
from draining or suspended requires admin transition to registered and a fresh
heartbeat. Event rows provide local history without independent attestation.

Scan reports relative traversal errors and returns a nonzero exit code for
incomplete results. Gap hints and unmatched Python filename stems are
heuristics for review. They provide no proof of implementation or coverage.
