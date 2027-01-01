# Hive Mind CLI and unified preflight

`scripts/hive.py` connects management commands to existing Hive Mind modules.
All commands are read-only unless a future authorised installer path is added.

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
zero-expenditure limits. A positive cost or non-free cloud resource needs
explicit owner authorisation. `execute_allowed` is true only when the decision
is allow and authorisation is true.

Worker records are stored in `data/workers.json` (or `--registry`), use SHA-256
token fingerprints and never store raw worker tokens. Registration requires the
administrator token configured on `WorkerRegistry`; heartbeats require the
worker token and move the record to `active`. Revoked/suspended workers cannot
heartbeat.
