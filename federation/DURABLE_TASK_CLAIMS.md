# Local and federated task claims

Each Hive Mind node remains standalone and owns its own task state. It reserves
a task identity before invoking a local handler or delegating to another node.
The reservation and completed result are persisted under a cross-process lock
with an atomic file replacement and file fsync (directory fsync on POSIX).
The lock is not held across handler execution or network I/O.

Exact replays use the original task ID, capability, canonical payload and
caller identity. For authenticated remote requests the identity includes the
credential-derived digest and source/target node and project. Changing any
binding is an idempotency conflict. Historical records without complete identity
binding require reconciliation: no cached response is disclosed and no replay
is allowed. Use high-entropy scoped credentials. The raw incoming credential
is not included in a task record.

An interrupted/running reservation returns `reconciliation_required` instead
of re-executing. A remote transport failure may conceal a performed effect,
so it also returns `reconciliation_required`. A new ID is not a safe way to
bypass this state. Authority for resolving external effects remains with the
system that performed them; these receipts do not confer independent acceptance
or proof of distributed exactly-once execution.

For persisted nodes preserve the state file, adjacent initialization marker
and lock sidecar. Missing/corrupt initialized state fails closed. Use the
same canonical local filesystem path for concurrent processes. In-memory nodes
still support standalone operation but are not durable across process loss.

Qualification runs actual process exit after a flushed external file effect,
conflicting caller/payload, concurrent threads and independent processes sharing
one ledger, missing state, two independent nodes over HTTP, and actual bounded
read through a pinned Agent-Bridge service. Remote node trust, distributed
storage, and external-effect reconciliation are distinct production gates.
