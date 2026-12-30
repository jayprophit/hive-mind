# Write-path threat model (HM-F022)

## Current boundary

- All Hive Mind HTTP API write endpoints are disabled: non-GET/HEAD requests
  return `405 method_not_allowed` with `Allow: GET, HEAD`. There are no mutating
  routes to bypass governance.
- The service reads SQLite in read-only mode; exports are sanitised.
- Local state mutations in modules are bounded library calls, not remote write APIs.

## Required controls before any authenticated write path is enabled

1. **Authenticated actor identity** — token-backed hashed identity (`IdentityStore`),
   no self-declared authority; credential rotation/revocation lifecycle.
2. **Authorisation** — role/capability grant check at the service boundary
   (`PolicyEngine.guarded_call`), tenant scope, least privilege.
3. **Input validation** — strict schema, size limits, type checks, path traversal
   refusal, no automatic execution of imported files or untrusted research text.
4. **CSRF/origin/local-only protections** — same-origin or non-browser token auth,
   `Content-Type` enforcement, no permissive CORS.
5. **Resource limits** — transactional budgets, quotas, rate limits, body size caps.
6. **Audit evidence** — append-only audit records with actor, action, target, decision.
7. **Tenant isolation** — storage/query/export/federation boundaries tested end-to-end.
8. **Consequential actions** — explicit human approval gates and emergency revocation.
9. **Threat tests** — unauth, wrong tenant, forged token, replay, concurrent budget,
   oversized body, injection-like content, and fail-closed tests in CI.

Status: **write paths disabled; model ready, authenticated write interfaces not qualified.**
