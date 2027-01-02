# Engineering read boundary

A node remains a standalone authority. Its optional `engineering.file_read`
handler is scoped to the operator-configured `--agent-bridge-root` and
`--agent-bridge-url`. A request may omit `root` or repeat the exact configured
root; a different root is refused without making an HTTP call. The file path
must be relative and may not contain parent traversal, an absolute POSIX path
or Windows drive/root syntax. This is an additional node-level boundary;
Agent-Bridge's own canonical-path, credential, and workspace checks remain
required. It is not proof that arbitrary local files, symbolic links, or
production deployments are safely accessible.

The bridge endpoint is explicit. Redirects are refused and ambient proxy
configuration is not inherited for this request, so a remote service cannot
redirect this node's bridge bearer credential to another origin. Use a trusted
configured endpoint and authenticated encrypted transport when leaving an
isolated local environment.

The local qualification starts a real node process and two isolated loopback
HTTP services with synthetic credentials. It demonstrates root overrides and
traversal never reach the configured service, redirects never reach the second
service, and a legitimate read still returns matching evidence while
standalone capability execution works. A separate integration fixture
qualifies a real pinned Agent-Bridge read-only service. No real credentials,
external provider calls or production operations are used.

This package does not introduce a central task authority and is independent
of durable claim and receipt snapshot changes in the held federation PRs.
