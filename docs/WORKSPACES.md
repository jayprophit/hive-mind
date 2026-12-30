# Hive Mind workspaces (19-view plan)

Status labels are explicit. `available` / `partial` views are read-only and backed
by real API endpoints; `contract_only` and `planned` views are **not** claimed as
functional. Write controls require authenticated write APIs and threat model.

See `GET /api/workspaces` (`hive.workspaces/v1`).

| Workspace | Status | Endpoint |
|---|---|---|
| Mission Control | available | `/` |
| Hive Network | partial | `/api/collective` |
| Agent Organisation | partial | `/api/collective` |
| Collective Reasoning | partial | `/api/collective` |
| Collective Memory | partial | `/api/collective` |
| Research Laboratory | partial | `/api/research` |
| Inspiration Atlas | available | `/api/atlas` |
| Innovation Centre | partial | `/api/research` |
| Task Management | partial | `/api/research` |
| Compute Mesh | partial | `/api/mesh` |
| Resource Telemetry | partial | `/api/mesh` |
| Integration Centre | partial | `/api/bridge` |
| Communications | contract_only | `/api/bridge` |
| Governance | partial | `/api/governance` |
| Budget Management | partial | `/api/governance` |
| Independent Verification | planned | — |
| Benchmark Laboratory | partial | `/api/benchmark` |
| Evidence and Audit | partial | `/api/governance` |
| System Settings | partial | `/api/health` |

iOS-compatible in-process transport: `hive_app/transports.py` (`InProcessBus`),
`GET /api/transport`. Native iOS HTTP serving is **not** claimed.
