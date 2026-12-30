# Active research and innovation workflow (WP-HM-002)

`hive_app/research.py` turns the Inspiration Atlas from a static catalogue into
a bounded, testable research pipeline (`hive.research.pipeline/v1`).

## Stages

`discover → ingest → evaluate → connect → generate → prioritise → develop → verify → learn → distribute`

| Stage | Implementation |
|---|---|
| Discover | Curated atlas signals (132 signals / 42 domains) + future discovery adapters |
| Ingest | Required-field validation, epistemic-status validation, ID + source-ref dedup, record SHA-256 |
| Evaluate | Evidence weights by epistemic status; confidence label; quarantines contested/debunked claims |
| Connect | Cross-domain token-overlap relation discovery across atlas entries |
| Generate | Proposals with `proposal_id` / `requirement_id`, `origin_signal`, `origin_source_ref`, `origin_epistemic_status`, `is_verified_discovery: false` |
| Prioritise | Evidence × domain-environment priority score |
| Develop | Bounded experiment plan, success criteria, risks, human-approval requirement |
| Verify | `record_verification` records pass/fail + evidence reference; failures preserved |
| Learn | Learning record retains failures and provenance; only evidence-backed verified results become verified discoveries |
| Distribute | Versioned JSON API/export; proposals are labelled unverified suggestions |

## Evidence rules

- Every proposal references its originating signal and source reference.
- Research suggestions are separated from verified discoveries.
- Contested/debunked entries are never used to generate engineering proposals.
- Fiction/speculation/hypothesis require falsifiable experiments before claims.
- Results preserve failures and corrections.

## API

- `GET /api/research?limit=5` (alias `/api/v1/research`) — pipeline summary + proposals
- `GET /api/atlas/search?...` — research corpus search with provenance labels
- `GET /api/export` — portable `hive.export/v1` bundle (stack, knowledge stats, atlas metadata, protocol)

## Tests

`tests/test_collective.py::ResearchPipelineTests` covers ingest validation/dedup,
traceability, unverified status, experiment plans, failure preservation and
verification transitions.
