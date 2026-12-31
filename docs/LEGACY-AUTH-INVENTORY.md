# Legacy authentication inventory and migration status (P1f)

All authentication/authorisation paths found in Hive Mind at this revision:

| Path | Current mechanism | Status / migration |
|---|---|---|
| Worker signed challenge (`mesh.WorkerRegistry.issue_challenge/verify_challenge`) | P-256 prototype locally; provider RPC qualified on hosted if `cryptography` present | Preferred worker identity path; Ed25519 provider used by `trust`/`crypto_provider` on hosted |
| Worker signed dispatch/completion (`MeshScheduler.dispatch_signed/complete_signed`) | Asymmetric signed challenge; crypto workers reject legacy token | Required for crypto-identified workers; **no silent fallback** |
| Legacy worker token (`MeshScheduler.dispatch/complete` for workers without public_key) | SHA-256 token comparison | Bounded legacy compatibility only; migration target: require `public_key` and disable legacy registration |
| Control-plane policy identities (`governance.IdentityStore` / `PolicyEngine`) | Hashed bearer tokens stored in process | Local control-plane policy checks; migrate to shared trust issuer/local keypair; not yet federated |
| Signed request envelopes (`hive_app/trust.py`) | Asymmetric envelope binding actor/worker/tenant/operation/task/digest/policy/nonce/expiry | Preferred request contract; durable nonce store available (`DurableNonceStore`), required when `require_durable_nonce=True` |
| Agent-Bridge federation (`hive_app/bridge_integration.py`, federation node) | Bearer token for local Agent-Bridge HTTP workspace read; peer `trust_token` for localhost node delegation | Contract/adapter layer; not live cross-repository qualified; migrate to shared issuer contract |
| Bridge/Comm manifests | No independent auth engine; authority boundary documented | Reuse Agent-Bridge/Comm shared trust when qualified |
| FastAPI/HTTP write paths | None: non-GET returns 405 | Write paths intentionally disabled; threat model in `WRITE-PATH-THREAT-MODEL.md` |
| Service identity (`/api/health` etc.) | Read-only localhost; no auth required | Local-only; require auth on any remote/write deployment |

## Migration rules

1. New code must use `trust.create_signed_request` / `verify_request` with `DurableNonceStore` and expected bindings (worker, tenant, operation, task, policy_version).
2. Crypto-identified workers must never use legacy token dispatch; enforced in `mesh.WorkerRegistry.authenticate`.
3. No silent downgrade from `cryptography` Ed25519 to the pure-Python prototype: `crypto_provider.provider_info()` reports which is active; production qualification must assert the non-prototype provider.
4. Legacy token paths remain only for existing local tests/adapters and must be removed after consumers migrate.
5. Shared issuer/enrolment/key rotation/recovery contracts must be reconciled with Ergynth B163-002 and Aetherius ONE WP-AONE-TRUST-001 before declaring production identity qualification.
