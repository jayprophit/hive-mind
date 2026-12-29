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

## Canonical task and receipt snapshots

The claim captures a detached, strict JSON value before any handler or transport
dispatch. The dispatch receives that captured value, and transport adapters get a
separate copy so they cannot rewrite the payload against which response evidence
is validated. Non-JSON values, duplicate object keys on the HTTP or persisted
state boundary, and nonfinite numbers are rejected rather than coerced. Returned
results are detached before storage and completion evidence is calculated over
the exact captured result (including a JSON null result). A replay checks receipt
identity and output evidence again; mismatched or incomplete receipts require
reconciliation rather than returning possibly stale output.

A capability missing **before** handler invocation is a definitive refusal.
Once invoked, even a handler-raised federation error or an invalid result may
follow a performed effect. The claim then records `reconciliation_required`, not
`failed` or `completed`, and is never automatically replayed. A transport response
with contradictory state or altered evidence is treated the same way.

A delegated task binds the peer ID, target project, registered endpoint, and
credential digest. Re-registering a peer with changed routing or trust material
does not grant access to old cached results or trigger re-execution. Older
outbound delegated receipts lacking the full binding cannot be automatically
rebound, even if the task ID is unchanged; reconcile these with the actual
system of record. This is not distributed exactly-once delivery or production
transport authentication.

Qualification: local strict snapshot and alias/race regressions, cache tamper
refusal, handler error and invalid-result ambiguity, mutated transport payload,
changed peer binding, completed null output, actual loopback HTTP duplicate key
and nonfinite JSON rejection, independent process federation, and pinned
Agent-Bridge read-only integration. Windows and macOS native checks still rely
on hosted runners. The repository graphify CLI was unavailable in the local
qualification environment; graph artifacts were not rewritten or represented as
current.
