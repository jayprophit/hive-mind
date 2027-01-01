# Hive Mind multidisciplinary comparison — RESEARCH-007

Snapshot: 2027-01-01. Base: PR #16 at `c4bffb01966dd704c9f56da99721208eb2351125` (its own hosted CI succeeded, run 53136448829). This is an isolated candidate stacked on that research branch, not a merge, release or new operational integration.

## Findings and comparison scope

The existing Hive Mind atlas contains 132 entries in 42 domains before this batch. Existing research-intake seed IDs RI-0001–0010, provenance lineage, offline evidence review and portfolio roadmap candidates are already present or under review; do not duplicate them. The new work adds **37 public reference signals**, for **169 total**. All are labelled reference-only, linked to an existing seed ID, and held outside automatic proposal generation. No third-party implementation, patent claims, fictional text, audio, or artwork has been copied.

| Reference family | Documented external strengths | Hive Mind candidate comparison / limitation |
|---|---|---|
| Open-source framework documentation (LangGraph, AutoGen, CrewAI, Semantic Kernel, Orleans) | State checkpoints, bounded conversation, flow state, abstraction and interface documentation | Existing local review, history and provenance are useful; no comparable real-world recovery, throughput or provider qualification shown. |
| Commercial systems (GitHub Copilot, Microsoft Copilot Studio, Salesforce Agentforce, Anthropic) | Review interfaces, knowledge grounding and vendor-described control/evaluation patterns | Hive Mind already distinguishes proposals from review and acceptance; verified deployment, enterprise scale and superiority remain unknown. |
| Data/observability (OpenLineage, MLflow, OpenTelemetry, Ray, Kubernetes) | Published vocabularies and tools for state, evidence and measurement | Prior evidence ledger and candidate portfolio source map provide a foundation; cross-view integration, freshness and comparable metrics are still open. |
| Science and engineering literature (MAST, honeybee studies, Hearsay-II, Contract Net, multiagent debate, AgentBench) | Historical designs, experimental results and documented evaluation methods | Existing synthetic review and reasoning tests are not evidence of general intelligence, a universal performance advantage or independent reproduction. |
| Patents | Public bibliographic records for prior-art review | Review scope and legal status separately; publication is neither design permission nor proof of operational success. |
| Film, television, comics, animation, anime, books/audiobook | Ethical questions about agency, accountability, cognition and privacy | Reference only: no fictional system capabilities, assets, characters or dialogue adopted. |
| Historical institutions and disputed-narrative archives | Reviewed lessons, stable metadata, archival publication status | Preserve dated observations and distinguish incomplete source records from interpretation or proof. |

## Prioritised improvement candidates — review, not new canonical work

| Priority | Theme | Existing seed references | Proposed review |
|---|---|---|---|
| P2 | review record recovery | RI-0001, RI-0004 | Review completeness of persisted read-only research and review history, including interrupted records and conflicts. |
| P2 | bounded review | RI-0006 | Keep reference-only material separate from proposed engineering work and record explicit terminal review states. |
| P1 | review evidence separation | RI-0006, RI-0002 | Compare reviewer-facing status labels, with explicit proposed, observed, independently reviewed and unknown states. |
| P2 | collective reasoning evaluation | RI-0006 | Review a fixed, non-operational factual question set with known answers; report single-model and reviewed-answer accuracy plus disagreement. |
| P2 | knowledge origin freshness | RI-0005, RI-0002 | Preserve stable source identifiers, retrieved date, stated limitation and revision; compare stale versus current source display. |
| P1 | evidence lineage | RI-0005 | Compare non-sensitive reference fields across existing review and evidence contracts. |
| P2 | experiment comparability | RI-0003, RI-0006 | Draft an original reusable benchmark record template for deterministic, offline research tests with correction links. |
| P2 | state vs claim | RI-0006, RI-0005 | Compare reported status, last verified revision, missing data and stale evidence in a read-only view. |
| P3 | patent landscape | RI-0005, RI-0003 | Retain bibliographic pointers and a review-required note; assess legal status and claim applicability separately before designing anything related. |
| P3 | human agency | RI-0007 | Use original high-level design questions for consent, limits, and evaluation; not product requirements or implementation authority. |
| P3 | epistemic hygiene | RI-0008 | Retain distinctions between observed archival metadata, interpretation, counter-evidence and unresolved claims. |

Each theme also records the existing repository paths, observed limitation, comparison basis and bounded acceptance check in [the comparison register](../data/research-comparison-batch-007.json). Integrate with the portfolio source map candidate (PR #12) after its reviewed integration. Priorities are suggested, not owner-approved scope or dispatch authority.

## Implemented increment

An identified reference-only boundary gap was reproduced directly against the prior `hive_app/research.py`: a synthetic atlas entry with `review_disposition: reference_only` was accepted by both `generate_proposal()` and `pipeline_summary()`. The candidate now rejects direct conversion of all explicit review dispositions and excludes restricted entries from proposal origins and related-signal inputs; legacy fiction, patents and contested/debunked sources also remain excluded. This changes no live worker or execution authority. The 37 new sources remain visible via the existing atlas API/search. The reviewed seed itself stays unchanged.

Local focused test run: `python3 -m unittest discover -s tests -p 'test_research_reference_only.py' -v` → 8 tests passed, zero skipped. Source-level digest verification preserves the original 132 entry objects and declares a sorted-key, compact UTF-8 JSON entry-array digest convention; the previous opaque metadata digest is retained for history rather than represented as verified by this new convention. No whole-repository or independent qualification is implied by local focused results.

## Source bibliography

The source material was consulted through public web search results, abstracts, documentation and official/publisher metadata, not exhaustive full-text review of each item. No source licences, patent claim scope or commercial feature availability independently verified. Patent status and legal review remain open. Cultural concepts are original high-level interpretations, not reproduced works.

| Atlas ID | Source reference | Evidence class | Linked existing seed |
|---|---|---|---|
| technology-05 | [LangGraph checkpointed state](https://docs.langchain.com/oss/python/langgraph/persistence?trk=article-ssr-frontend-pulse_little-text-block) | open_source_documentation | RI-0001 |
| artificial_intelligence-05 | [AutoGen termination conditions](https://microsoft.github.io/autogen/dev/user-guide/agentchat-user-guide/tutorial/termination.html) | open_source_documentation | RI-0006 |
| technology-06 | [CrewAI flow state persistence](https://github.com/crewAIInc/crewAI/blob/main/docs/v1.11.1/en/concepts/flows.mdx) | open_source_documentation | RI-0001 |
| development-05 | [GitHub Copilot output review](https://docs.github.com/en/copilot/how-tos/copilot-on-github/use-copilot-agents/review-copilot-output?utm_campaign=ai_directory&utm_medium=referral&utm_source=learnetto.com) | commercial_documentation | RI-0006 |
| artificial_intelligence-06 | [Anthropic evaluator–optimizer pattern](https://claude.com/ja/resources/guides/building-effective-ai-agents/common-architecture-patterns) | commercial_documentation | RI-0006 |
| technology-07 | [Copilot Studio knowledge grounding](https://learn.microsoft.com/microsoft-copilot-studio/knowledge-copilot-studio) | commercial_documentation | RI-0005 |
| technology-08 | [Agentforce trust boundary](https://help.salesforce.com/s/articleView?id=copilot_trust.htm&language=en_US&type=5) | commercial_documentation | RI-0006 |
| development-06 | [n8n human review pattern](https://github.com/n8n-io/n8n-docs/blob/main/docs/build/integrate-ai/ai-examples/human-in-the-loop-for-tools.md) | source_available_documentation | RI-0006 |
| technology-09 | [OpenLineage run and dataset relationships](https://openlineage.io/docs/spec/facets/job-facets/) | open_standard_documentation | RI-0005 |
| research_methodology-05 | [MLflow experiment tracking](https://www.mlflow.org/docs/latest/ml/tracking) | open_source_documentation | RI-0003 |
| research-05 | [Why Do Multi-Agent LLM Systems Fail? (MAST)](https://arxiv.org/abs/2503.13657) | research_preprint | RI-0006 |
| biological_intelligence-04 | [Sensory coding of nest-site value in honeybee swarms](https://pubmed.ncbi.nlm.nih.gov/19011208/) | indexed_scientific_paper | RI-0006 |
| research-06 | [Hearsay-II blackboard retrospective](https://ijcai.org/proceedings/1977/0191.pdf#page=1) | conference_paper | RI-0005 |
| computer_science-04 | [Contract Net Protocol](https://reidgsmith.com/The_Contract_Net_Protocol_Dec-1980.pdf#page=1) | research_paper | RI-0002 |
| computer_science-05 | [Microsoft Orleans actor abstraction](https://dotnet.github.io/orleans/docs/overview/) | open_source_documentation | RI-0004 |
| engineering-04 | [Kubernetes declarative configuration](https://kubernetes.io/docs/concepts/index.html) | open_source_documentation | RI-0006 |
| technology-10 | [Ray dashboard observability](https://docs.ray.io/en/latest/ray-observability/getting-started.html) | open_source_documentation | RI-0006 |
| artificial_intelligence-07 | [Semantic Kernel orchestration concepts](https://learn.microsoft.com/en-us/semantic-kernel/frameworks/agent/agent-orchestration/) | open_source_documentation | RI-0002 |
| development-07 | [OpenAI Agents SDK tracing](https://openai.github.io/openai-agents-python/tracing/?from=20421) | open_source_documentation | RI-0005 |
| patents-04 | [US6690914B2 — Multi-agent collaborative architecture](https://patents.google.com/patent/US6690914B2/en) | patent_record | RI-0005 |
| patents-05 | [US8229775 — enterprise process provenance](https://patents.google.com/patent/US8229775) | patent_record | RI-0005 |
| patents-06 | [US11928234B2 — collaborative computation confidentiality and verifiability](https://patents.google.com/patent/US11928234B2/en) | patent_record | RI-0003 |
| intellectual_property-05 | [EPO Espacenet patent landscape search](https://www.epo.org/en/searching-for-patents/technical/espacenet) | official_patent_search_guidance | RI-0005 |
| books-05 | [The Culture series — Minds](https://www.foliosociety.com/uk/the-culture-series) | fiction_reference | RI-0007 |
| books-06 | [The Moon Is a Harsh Mistress — audiobook/novel](https://www.penguinrandomhouse.com/books/589269/the-moon-is-a-harsh-mistress-by-robert-a-heinlein/9780440001362/) | fiction_reference | RI-0007 |
| anime-04 | [PSYCHO-PASS](https://www.crunchyroll.com/series/GR75253JY/G8DhK78D7) | fiction_reference | RI-0007 |
| animation-03 | [WALL-E](https://www.pixar.com/wall-e/) | fiction_reference | RI-0007 |
| tv-04 | [Severance](https://www.apple.com/tv-pr/originals/severance/) | fiction_reference | RI-0007 |
| comics-03 | [Artificial intelligence characters in Marvel comics](https://share.marvel.com/comics/discover/2500/every-major-ai-in-the-marvel-universe) | fiction_reference | RI-0007 |
| film-05 | [Ex Machina](https://a24films.com/films/ex-machina) | fiction_reference | RI-0007 |
| history-05 | [ARPANET archival history](https://www.computerhistory.org/tdih/November/21/) | historical_archive | RI-0002 |
| engineering-05 | [NASA Lessons Learned Information System](https://llis.nasa.gov/) | official_public_repository | RI-0003 |
| technology-11 | [Library of Congress Linked Data Service](https://www.loc.gov/apis/additional-apis/linked-data-service/) | public_institution_documentation | RI-0005 |
| conspiracy_studies-04 | [National Archives — JFK records release catalogue](https://www.archives.gov/research/jfk/release-2025) | official_archival_catalogue | RI-0008 |
| research-07 | [Improving Factuality and Reasoning through Multiagent Debate](https://arxiv.org/abs/2305.14325) | research_preprint | RI-0006 |
| research-08 | [AgentBench evaluation methodology](https://arxiv.org/abs/2308.03688) | research_preprint | RI-0006 |
| development-08 | [OpenTelemetry signals](https://opentelemetry.io/docs/concepts/signals/) | open_standard_documentation | RI-0005 |

## Boundaries

- The atlas is an index for research, not an authoritative requirement list, training corpus or a model fine-tuning run.
- Source labels describe the kind of source; they do not certify correct claims or factual truth. Vendor documentation is not an independent benchmark. Research results are scoped to their stated experiments.
- No live providers, automated collection, remote telemetry, paid resources, external worker dispatch or new authority added. Source rights and applicability must be reviewed before broader use.
- Graphify was unavailable in this local scratch environment; its existing graph was not regenerated. Reconcile after qualified graph tooling is available.
