# Future-proofing checklist

Derived from the cross-domain scan in [`INSPIRATION-ATLAS.md`](INSPIRATION-ATLAS.md).
The goal is to stay portable, verifiable, reversible and useful as models, tools
and platforms change around Hive Mind.

## Principles already implemented

| Principle | Current evidence |
|---|---|
| Local-first, offline-capable | stdlib-only scripts, SQLite knowledge base, explicit cloud fallback |
| Config in repo, state on machine | `core/stack.yaml`, `.gitignore` runtime state rules, portable bootstrap |
| Provenance and fixity | REA evidence hashes, manifests, source references in atlas entries |
| Explicit epistemic labels | `hive.atlas/v1` legend + status filters + tests/benchmark |
| Least privilege | localhost-only API, read-only SQLite (`mode=ro`), no mutation routes |
| Security headers / safe rendering | `nosniff`, `no-store`, self-only CSP, escaped dashboard text |
| Human authority gates | federation permission refusal, documented owner approval boundaries |
| Federation without central authority | independent nodes, trust tokens, duplicate prevention, idempotent tasks |
| Reproducible verification | `scripts/benchmark_build.py` 18 checks, 10-area scorecard, `--check` gate |
| Cross-platform intent | Windows/Linux CI smoke, opt-in macOS job, POSIX-safe scripts |
| Decision/learning memory | `docs/`, `obsidian-vault/`, active TODO/handoff notes, benchmark reports |

## Next improvements (prioritised)

### P1 — Do next
1. **Schema versioning + migrations** for any future write-enabled API; keep
   `/api/v1` aliases and never silently break `hive.atlas/v1`.
2. **Threat model + write-path design** before adding any mutating endpoint
   (CSRF/auth/local origin checks, request size limits, append-only audit log).
3. **Export/import contract** for knowledge DB + atlas JSON (checksum manifest,
   dry-run restore, conflict reporting) to keep data portable.
4. **Cross-OS qualification evidence** attached to releases: Ubuntu + Windows
   smoke, opt-in macOS; publish exact commit + run link in release notes.

### P2 — Strengthen
5. **Signed atlas updates** (content hash + optional signature) so mirrors can
   verify provenance offline.
6. **Federation transport adapters** behind capability gates (HTTP now; tests
   required for each new transport; no default open relay).
7. **Provider-neutral runtime adapters** with explicit fallback policy and
   offline-first defaults.
8. **Dependency-free visual regression runner** for the dashboard (snapshot
   text/DOM contract; browser screenshots only as optional CI job).

### P3 — Explore
9. **Patent/FTO watchlist** kept as signals only, reviewed periodically; never
   claimed as legal clearance.
10. **Long-term archive export** aligned with OAIS concepts (manifests, fixity,
    retention notes, restore drills).
11. **Graded autonomy matrix** per capability (`observe → advise → act with
    approval → act`) with tests per level.
12. **Localisation/accessibility pass** on the dashboard (keyboard traversal,
    contrast, aria labels; no external fonts/assets).

## Non-goals / guardrails

- No unverified claims or conspiracy content presented as fact; contested
  entries stay labelled and filtered.
- No copy of copyrighted works; only short attributed lessons and references.
- No claim of external security audit or production certification; the 5/5
  scorecard is an automated repository-readiness rubric.
- No synthetic feedback: new state must come from actual runs/evidence.
