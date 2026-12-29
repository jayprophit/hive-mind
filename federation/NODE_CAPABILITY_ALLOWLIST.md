# Node process authorization

The `--capabilities` option defines the node's active capability allowlist.
It governs discovery, health and both HTTP execution surfaces (`/local` and
`/task`); possessing a valid node token does not grant access to disabled
capabilities. Wiring an Agent-Bridge URL alone must not grant file-read access.

If an advertised capability has no installed handler, the process fails startup
instead of reporting a ready node that cannot execute it. Installed handlers
outside the allowlist are removed before the HTTP server starts. This is an
operator-controlled local-node policy, not a central authority or new transport.

Run the qualification from this repository:

```sh
AGENT_BRIDGE_DIR=/path/to/exact/merged/agent-bridge python federation/qualify_node_capabilities.py
```

The test requires Agent-Bridge commit
`503f22c4012adf014d58f566452f08bc0137f4dd` (merged PR #20), tree
`54cead0754c55b6dbac9fa22ff132c0b2738669c`. It starts actual loopback Hive
processes and the actual Agent-Bridge service in a temporary fixture workspace.
The report covers hidden local and federated handlers, unknown startup
capabilities, matching discovery and health, valid local/federated arithmetic,
and real Agent-Bridge reads that are permitted only when enabled. It does not
claim qualification of remote deployment, external providers, TLS or production
effects. No production data or external services are called.
