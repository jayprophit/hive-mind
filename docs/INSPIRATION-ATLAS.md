# Hive Mind Inspiration Atlas

A curated cross-domain signal base for improving, enhancing and future-proofing
Hive Mind. It is **not** a pile of copied content: each entry is a short,
attributed design lesson mapped to a concrete Hive Mind capability, with an
explicit epistemic label.

- Data: [`data/inspiration-atlas.json`](../data/inspiration-atlas.json) — schema `hive.atlas/v1`
- Size: **169 signals across 42 domains**
- API: `GET /api/atlas`, `/api/atlas/stats`, `/api/atlas/search?q=&domain=&status=&limit=`
- Dashboard: “Inspiration atlas” card on `http://127.0.0.1:8787`
- Tests: `tests/test_atlas.py`

## Domains and coverage

The table below describes the original domain families; the research-007 comparison adds 37 reference-only signals without creating new canonical work IDs. See [the comparison report](RESEARCH-COMPARISON-BATCH-007.md) and [machine-readable register](../data/research-comparison-batch-007.json) for the full increment.

| Domain | Signals | What it contributes |
|---|---:|---|
| Film | 5 | predictive risk dashboards, simulation before automation, agent memory boundaries, authority limits |
| TV series | 4 | sandboxing, oversight separation, perfect-recall privacy |
| Books | 6 | relevance/provenance, uncertainty in long-horizon models, federated consent, shared-state integrity |
| Comics | 3 | surveillance accountability, information abundance and distortion |
| Games | 4 | staged onboarding/tests, throughput observability, persistent knowledge, model assumptions |
| Anime | 4 | portable identity, identity layers/consent, causal side-effect discipline |
| Animation | 3 | multi-dimensional memory, offline fallback and human override |
| Art | 3 | deterministic seeds, algorithmic attribution, declarative score/instructions |
| History | 5 | mirrored archives, registries, declarative machinery, incident runbooks |
| Patents | 6 | explicit confirmation/idempotency, graph ranking, patent-landscape watchlist |
| Science | 4 | feedback loops, system leverage points, normal accidents, bounded rationality |
| Technology | 11 | associative trails, human-computer symbiosis, local-first data, durable SQLite |
| Theories & frameworks | 3 | digital preservation (OAIS), Bayesian uncertainty, constraint bottlenecks |
| Conspiracy studies | 4 | epistemic hygiene, incomplete/redacted archives, disinformation provenance |
| Research | 8 | Memex trails, augmenting intellect, causal ordering, linked information spaces |
| Development | 8 | short feedback loops, delivery metrics, secure SDLC, decision records |
| Futures | 3 | defensive/verifiable acceleration, graded autonomy, sovereign portable data |

### WP-HM-001 expansion families (25 added domains)

Natural sciences: physics, chemistry, biology, astronomy, geology · Mathematics ·
Computer science · Artificial intelligence · Neuroscience · Biological intelligence ·
Engineering · Emerging computing · Materials science · Medicine · Sustainability ·
Agriculture · Philosophy · Religious and historical texts · Unconventional research ·
Economics · Sociology · Linguistics · Manufacturing · Research methodology ·
Intellectual property.

Epistemic legend expanded with: established scientific evidence, reproduced
experimental finding, documented observation, historical record, interpretation,
theoretical model, hypothesis, speculation, contested claim, debunked claim,
fictional inspiration (original statuses preserved).

## Epistemic labels

Every entry carries one of: `fiction`, `documented_history`, `patent_public_record`,
`peer_reviewed_science`, `research_paper`, `engineering_practice`,
`standard_or_framework`, `contested_or_debunked`.

Rules enforced by tests and benchmark:

1. No entry may have an empty title, source reference, lesson or Hive Mind application.
2. IDs must be unique; every domain must have at least one entry.
3. Conspiracy-studies entries may only be `contested_or_debunked` or
   `documented_history`; they exist as **epistemic-hygiene case studies**, never
   as assertions of fact or amplification.
4. Patent entries are public-record design signals only; legal status/scope needs
   professional freedom-to-operate review.
5. Fiction is a design provocation, never evidence.

## What was actually implemented from the scan

- **Provenance-first atlas API + dashboard card** so future contributors can add
  cross-domain signals without losing source attribution.
- **Epistemic-status filtering** (`status=contested_or_debunked`, etc.) and
  domain filtering to keep contested material quarantined and labelled.
- **Read-only SQLite knowledge service** extended with atlas search; future
  domains do not require schema migrations.
- **Future-proofing docs** (`docs/FUTURE-PROOFING.md`) and benchmark/test gates
  covering atlas coverage and API behaviour.

## Reference-only intake boundary (RESEARCH-007)

The original 132 entry objects are preserved. The 37 new entries include a source URL, retrieval date, evidence class, limitations, rights note, existing research seed ID and explicit `review_disposition: reference_only`. They remain searchable via the atlas, but cannot generate proposals or become related-signal inputs in the legacy research workflow. Fiction, contested/debunked claims and patent public records are also excluded from direct proposal generation. Explicit dispositions are fail-closed; a separate reviewed intake is required for any future engineering decision. A high epistemic weight does not confer authority or verify a claim.
