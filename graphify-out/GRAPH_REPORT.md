# Graph Report - hive-mind-8ea6f0d3  (2027-01-01)

## Corpus Check
- 122 files · ~342,425 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: (none) 14, .db 1)

## Summary
- 1525 nodes · 2986 edges · 81 communities (70 shown, 11 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 270 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `8ea6f0d3`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- mcp
- office.py
- second_brain
- doctor.py
- services
- bootstrap.py
- build_index.py
- components
- coder/config.yaml
- decider/config.yaml
- designer/config.yaml
- finance/config.yaml
- hr/config.yaml
- marketer/config.yaml
- qa/config.yaml
- researcher/config.yaml
- reviewer/config.yaml
- supervisor/config.yaml
- windows/config.yaml
- writer/config.yaml
- model
- model
- model
- model
- model
- model
- model
- model
- model
- model
- model
- repair-windows-admin.ps1
- providers
- datasources
- agent-preflight.ps1
- CloudRegistryError
- steps
- hive.py
- crypto.py
- service.py
- sqlite3
- PolicyEngine
- worker_registry.py
- FederationNode
- time
- verify_request
- node_process.py
- DurableLeaseManager
- hive_app/research.py
- steps
- IdempotencyStore
- json
- steps
- MemoryStore
- argparse
- .test_mechanisms_bounded
- scripts/research.py
- rebrand_inventory.py
- query.py
- viz.py
- track_status.py
- visual_regression.py
- RepoIntegrityTests
- rea_evidence.py
- BridgeClient
- requirements
- governance.py
- HiveHandler
- mcp_servers
- stack.yaml
- ports
- roles
- InspirationAtlasTests
- app.js
- detect
- install
- models

## God Nodes (most connected - your core abstractions)
1. `dispatch()` - 37 edges
2. `FederationNode` - 24 edges
3. `unified_preflight()` - 24 edges
4. `main()` - 19 edges
5. `WorkerError` - 18 edges
6. `WorkerRegistry` - 17 edges
7. `DurableLeaseManager` - 17 edges
8. `DurableBudgetLedger` - 16 edges
9. `main()` - 16 edges
10. `Report` - 15 edges

## Surprising Connections (you probably didn't know these)
- `cmd_preflight()` --uses--> `CloudRegistryError`  [INFERRED]
  scripts/hive.py → core/cloud_resources.py
- `MultiProcessQualificationTests` --uses--> `DurableLeaseManager`  [INFERRED]
  tests/test_p1_hosted.py → hive_app/lease.py
- `cmd_preflight()` --uses--> `WorkerError`  [INFERRED]
  scripts/hive.py → core/worker_registry.py
- `cmd_workers()` --uses--> `WorkerError`  [INFERRED]
  scripts/hive.py → core/worker_registry.py
- `cmd_preflight()` --uses--> `WorkerRegistry`  [INFERRED]
  scripts/hive.py → core/worker_registry.py

## Import Cycles
- None detected.

## Communities (81 total, 11 thin omitted)

### Community 0 - "mcp"
Cohesion: 0.04
Nodes (48): command, enabled, environment, type, command, enabled, type, command (+40 more)

### Community 1 - "office.py"
Cohesion: 0.27
Nodes (9): as_sections(), as_table(), load(), main(), parse_markdown(), write_csv(), write_docx(), write_pptx() (+1 more)

### Community 2 - "second_brain"
Cohesion: 0.18
Nodes (11): enabled, note, enabled, note, demobase, graphify, second_brain, index (+3 more)

### Community 3 - "doctor.py"
Cohesion: 0.09
Nodes (30): concurrency, cancel-in-progress, group, name, on, pull_request, push, workflow_dispatch (+22 more)

### Community 4 - "services"
Cohesion: 0.06
Nodes (30): depends_on, environment, image, ports, environment, image, restart, volumes (+22 more)

### Community 5 - "bootstrap.py"
Cohesion: 0.12
Nodes (26): build_mcp_block(), config_root(), data_root(), find_bin(), head(), hermes_home(), home(), main() (+18 more)

### Community 6 - "build_index.py"
Cohesion: 0.18
Nodes (15): build(), find_headings(), first_title(), flatten_facts(), hard_wrap(), load_stack_facts(), main(), parse_activity() (+7 more)

### Community 7 - "components"
Cohesion: 0.25
Nodes (8): components, env, id, label, required, role, HERMES_HOME, OLLAMA_HOST

### Community 8 - "coder/config.yaml"
Cohesion: 0.12
Nodes (15): auxiliary, group_router, model, provider, memory, memory_enabled, search, model (+7 more)

### Community 9 - "decider/config.yaml"
Cohesion: 0.12
Nodes (15): auxiliary, group_router, model, provider, memory, memory_enabled, search, model (+7 more)

### Community 10 - "designer/config.yaml"
Cohesion: 0.12
Nodes (15): auxiliary, group_router, model, provider, memory, memory_enabled, search, model (+7 more)

### Community 11 - "finance/config.yaml"
Cohesion: 0.12
Nodes (15): auxiliary, group_router, model, provider, memory, memory_enabled, search, model (+7 more)

### Community 12 - "hr/config.yaml"
Cohesion: 0.12
Nodes (15): auxiliary, group_router, model, provider, memory, memory_enabled, search, model (+7 more)

### Community 13 - "marketer/config.yaml"
Cohesion: 0.12
Nodes (15): auxiliary, group_router, model, provider, memory, memory_enabled, search, model (+7 more)

### Community 14 - "qa/config.yaml"
Cohesion: 0.12
Nodes (15): auxiliary, group_router, model, provider, memory, memory_enabled, search, model (+7 more)

### Community 15 - "researcher/config.yaml"
Cohesion: 0.12
Nodes (15): auxiliary, group_router, model, provider, memory, memory_enabled, search, model (+7 more)

### Community 16 - "reviewer/config.yaml"
Cohesion: 0.12
Nodes (15): auxiliary, group_router, model, provider, memory, memory_enabled, search, model (+7 more)

### Community 17 - "supervisor/config.yaml"
Cohesion: 0.12
Nodes (15): auxiliary, group_router, model, provider, memory, memory_enabled, search, model (+7 more)

### Community 18 - "windows/config.yaml"
Cohesion: 0.12
Nodes (15): auxiliary, group_router, model, provider, memory, memory_enabled, search, model (+7 more)

### Community 19 - "writer/config.yaml"
Cohesion: 0.12
Nodes (15): auxiliary, group_router, model, provider, memory, memory_enabled, search, model (+7 more)

### Community 21 - "model"
Cohesion: 0.17
Nodes (11): auxiliary, group_router, model, provider, memory, search, model, base_url (+3 more)

### Community 22 - "model"
Cohesion: 0.17
Nodes (11): auxiliary, group_router, model, provider, memory, search, model, base_url (+3 more)

### Community 23 - "model"
Cohesion: 0.17
Nodes (11): auxiliary, group_router, model, provider, memory, search, model, base_url (+3 more)

### Community 24 - "model"
Cohesion: 0.17
Nodes (11): auxiliary, group_router, model, provider, memory, search, model, base_url (+3 more)

### Community 25 - "model"
Cohesion: 0.17
Nodes (11): auxiliary, group_router, model, provider, memory, search, model, base_url (+3 more)

### Community 26 - "model"
Cohesion: 0.17
Nodes (11): auxiliary, group_router, model, provider, memory, search, model, base_url (+3 more)

### Community 27 - "model"
Cohesion: 0.17
Nodes (11): auxiliary, group_router, model, provider, memory, search, model, base_url (+3 more)

### Community 28 - "model"
Cohesion: 0.17
Nodes (11): auxiliary, group_router, model, provider, memory, search, model, base_url (+3 more)

### Community 29 - "model"
Cohesion: 0.17
Nodes (11): auxiliary, group_router, model, provider, memory, search, model, base_url (+3 more)

### Community 30 - "model"
Cohesion: 0.17
Nodes (11): auxiliary, group_router, model, provider, memory, search, model, base_url (+3 more)

### Community 31 - "model"
Cohesion: 0.17
Nodes (11): auxiliary, group_router, model, provider, memory, search, model, base_url (+3 more)

### Community 33 - "providers"
Cohesion: 0.22
Nodes (8): apiVersion, path, providers, disableDeletion, name, options, type, updateIntervalSeconds

### Community 34 - "datasources"
Cohesion: 0.29
Nodes (6): apiVersion, datasources, access, name, type, url

### Community 39 - "CloudRegistryError"
Cohesion: 0.23
Nodes (4): CloudRegistryError, CloudResourceRegistry, CloudResourceTests, resource()

### Community 40 - "steps"
Cohesion: 0.08
Nodes (29): name, runs-on, steps, strategy, EXPECTED_ARCH, EXPECTED_OS, expected_arch, expected_os (+21 more)

### Community 41 - "hive.py"
Cohesion: 0.06
Nodes (37): doctor(), inventory(), missing_dependencies(), resource_preflight(), DependencyError, DependencyPlan, scan_repository(), available_memory_bytes() (+29 more)

### Community 42 - "crypto.py"
Cohesion: 0.06
Nodes (16): _add(), _digest(), generate_keypair(), _inv(), _mul(), _point_hex(), _point_unhex(), sign() (+8 more)

### Community 43 - "service.py"
Cohesion: 0.11
Nodes (21): collective_status(), mechanism_catalog(), mesh_status(), _atlas_counts(), atlas_search(), atlas_stats(), benchmark_summary(), _connect_ro() (+13 more)

### Community 44 - "sqlite3"
Cohesion: 0.13
Nodes (10): backup_sqlite(), get_security_epoch(), restore_sqlite(), set_security_epoch(), verify_sqlite(), DurableBudgetLedger, IdentityStore, MultiProcessQualificationTests (+2 more)

### Community 45 - "PolicyEngine"
Cohesion: 0.13
Nodes (6): TaskBoard, visit(), PolicyEngine, check_collective_governance(), GovernanceTests, DefectRemediationTests

### Community 46 - "worker_registry.py"
Cohesion: 0.16
Nodes (9): _fingerprint(), _inventory(), _public(), _text(), _timestamp(), WorkerError, WorkerRegistry, WorkerRegistryTests (+1 more)

### Community 47 - "FederationNode"
Cohesion: 0.07
Nodes (18): HttpTransport, NodeHTTPServer, do_GET(), do_POST(), _send(), FederationNode, main(), free_port() (+10 more)

### Community 48 - "time"
Cohesion: 0.11
Nodes (24): check_atlas(), check_bootstrap_dry_run(), check_doctor(), check_federation_feature_markers(), check_federation_tests(), check_fullstack(), check_gitignore_state(), check_json_files() (+16 more)

### Community 49 - "verify_request"
Cohesion: 0.13
Nodes (11): _cryptography_backend(), generate_keypair(), provider_info(), sign(), verify(), DurableNonceStore, verify_request(), CryptoProviderTests (+3 more)

### Community 51 - "DurableLeaseManager"
Cohesion: 0.24
Nodes (4): DurableLeaseManager, guarded_execute(), DurableLeaseTests, claim()

### Community 52 - "hive_app/research.py"
Cohesion: 0.13
Nodes (14): connect(), evaluate(), generate_proposal(), ingest(), load_atlas(), _norm(), pipeline_summary(), prioritise() (+6 more)

### Community 53 - "steps"
Cohesion: 0.09
Nodes (22): AGENT_BRIDGE_DIR, jobs, qualify, name, on, push, workflow_dispatch, permissions (+14 more)

### Community 54 - "IdempotencyStore"
Cohesion: 0.15
Nodes (4): IdempotencyStore, FencingGuardAndIdempotencyTests, _FakeConnection, TrustConnectionCleanupTests

### Community 55 - "json"
Cohesion: 0.17
Nodes (5): FederationError, _sha(), create_signed_request(), request_digest(), _signing_bytes()

### Community 56 - "steps"
Cohesion: 0.11
Nodes (17): runs-on, steps, jobs, federation, name, on, workflow_dispatch, permissions (+9 more)

### Community 57 - "MemoryStore"
Cohesion: 0.13
Nodes (5): MemoryStore, expected_calibration_error(), model_diversity(), provider_failover(), P1bInvestigationTests

### Community 58 - "argparse"
Cohesion: 0.21
Nodes (4): make_server(), serve(), main(), FullStackHttpTests

### Community 59 - ".test_mechanisms_bounded"
Cohesion: 0.05
Nodes (15): AgentRegistry, collective_reason(), critique(), detect_contradictions(), reasoning_benchmark(), ant_colony_route(), bayesian_update(), Blackboard (+7 more)

### Community 60 - "scripts/research.py"
Cohesion: 0.35
Nodes (9): emit(), fetch(), main(), readable_text(), search_hn(), search_marginalia(), search_wiki(), strip_tags() (+1 more)

### Community 61 - "rebrand_inventory.py"
Cohesion: 0.24
Nodes (3): main(), skipped(), walk()

### Community 62 - "query.py"
Cohesion: 0.28
Nodes (11): cmd_assets(), cmd_doc(), cmd_docs(), cmd_facts(), cmd_runs(), cmd_search(), cmd_sources(), cmd_stats() (+3 more)

### Community 63 - "viz.py"
Cohesion: 0.31
Nodes (11): esc(), html_wrap(), load_rows(), main(), mermaid_flowchart(), mermaid_mindmap(), walk(), series() (+3 more)

### Community 64 - "track_status.py"
Cohesion: 0.35
Nodes (6): connect(), load(), main(), rows(), sync(), write_note()

### Community 65 - "visual_regression.py"
Cohesion: 0.29
Nodes (4): capture(), main(), Quiet, similarity()

### Community 67 - "rea_evidence.py"
Cohesion: 0.36
Nodes (4): account(), classify(), main(), sha()

### Community 69 - "requirements"
Cohesion: 0.29
Nodes (7): requirements, cpu_cores_min, disk_gb_min, disk_gb_recommended, python, ram_gb_min, ram_gb_recommended

### Community 70 - "governance.py"
Cohesion: 0.20
Nodes (3): policy_summary(), sanitize_export(), transport_status()

### Community 72 - "mcp_servers"
Cohesion: 0.33
Nodes (6): mcp_servers, command, enabled, id, note, transport

### Community 73 - "stack.yaml"
Cohesion: 0.40
Nodes (4): description, name, schema, version

### Community 74 - "ports"
Cohesion: 0.40
Nodes (5): ports, grafana, lmstudio, ollama, openclaw

### Community 75 - "roles"
Cohesion: 0.40
Nodes (5): roles, delegates, id, model, platforms

### Community 77 - "app.js"
Cohesion: 0.70
Nodes (4): atlasSearch(), esc(), getJSON(), renderAtlas()

### Community 79 - "detect"
Cohesion: 0.50
Nodes (4): detect, command, http, mcp_probe

### Community 80 - "install"
Cohesion: 0.50
Nodes (4): install, linux, macos, windows

### Community 81 - "models"
Cohesion: 0.50
Nodes (4): models, name, note, size_gb

## Knowledge Gaps
- **11 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `unified_preflight()` connect `hive.py` to `CloudRegistryError`, `time`?**
  _High betweenness centrality (0.032) - this node is a cross-community bridge._
- **Should `mcp` be split into smaller, more focused modules?**
  _Cohesion score 0.04081632653061224 - nodes in this community are weakly interconnected._
- **Why does `jobs` connect `steps` to `doctor.py`?**
  _High betweenness centrality (0.026) - this node is a cross-community bridge._
- **Should `doctor.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09158186864014801 - nodes in this community are weakly interconnected._
- **Why does `DurableBudgetLedger` connect `sqlite3` to `pathlib`, `governance.py`?**
  _High betweenness centrality (0.024) - this node is a cross-community bridge._
- **Should `services` be split into smaller, more focused modules?**
  _Cohesion score 0.06451612903225806 - nodes in this community are weakly interconnected._
- **Should `bootstrap.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12051282051282051 - nodes in this community are weakly interconnected._