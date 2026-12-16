# Open-ended research and evidence synthesis

**Status:** Capability contract with an initial typed data-model implementation; no research capability is enabled
**Scope:** ZQM Observatory  
**Applies to:** General research, regulatory intelligence, environmental/water management, geospatial analysis, and technical investigations  
**Related foundations:** [Multi-domain regulatory intelligence](architecture/multi-domain-regulatory-intelligence.md), [Florida environmental and water-management proving ground](florida-environmental-water-management-proving-ground.md), [source-rights and provenance contract](source-rights-provenance-contract.md), [product standard](product-standard.md)

## 1. Purpose

Observatory should answer open-ended questions through bounded, evidence-led research—not plausible prose generated from one search result or model memory. The output is a reproducible research workspace: a defined question, research plan, source set, evidence ledger, claim-to-evidence links, synthesis, limitations, and verification record.

This capability is proposed. This document does not claim that a research orchestrator, retrieval service, LLM integration, public Q&A endpoint, or live research product currently exists.

## 2. Non-negotiable principles

1. **Question before answer.** Resolve intent, scope, geography, timeframe, audience, and decision context. Ask a focused clarification only when a missing parameter materially changes the research.
2. **Evidence before synthesis.** Retrieve and inspect source material before making factual claims. Model knowledge may guide search terms but is not evidence.
3. **Primary sources first.** Prefer official records, source-owner datasets, statutes, technical standards, peer-reviewed research, and original documentation. Use reputable secondary analysis for context, critique, and corroboration.
4. **Claim-level traceability.** Every material factual claim links to specific evidence passages, records, measurements, or reproducible calculations—not merely a homepage or generic bibliography.
5. **Separate fact from inference.** Label source-reported facts, calculations, analyst interpretation, hypotheses, and recommendations distinctly.
6. **Preserve disagreement.** Record contradictions, incompatible definitions, different observation windows, and unresolved conflicts. Do not silently average or smooth them away.
7. **Calibrated uncertainty.** State what is unknown, stale, incomplete, inaccessible, unverified, or outside the evidence. Abstain when evidence is insufficient.
8. **Rights and privacy are execution gates.** Public discoverability does not automatically authorize retrieval, processing, retention, display, or redistribution. The source-rights register remains authoritative.
9. **Human accountability.** Consequential interpretations and all public release decisions require designated human review. A model cannot approve its own claims or publication.
10. **Reproducibility.** Preserve the research plan, query variants, source versions, retrieval/capture times, methods, tool/model versions where relevant, and correction history.

## 3. Question intake and classification

Create a typed research request with:

- original and normalized question;
- intent: explain, compare, investigate, summarize, assess, forecast, or recommend;
- domain and subdomains;
- geography and spatial resolution, if applicable;
- date range and required freshness;
- audience and decision context;
- assumptions and terms requiring definition;
- requested depth and output form;
- safety, privacy, rights, and sensitivity flags;
- acceptance criteria and known exclusions.

Classify work into bounded modes:

| Mode | Behavior | Completion standard |
| --- | --- | --- |
| Direct lookup | One well-defined fact or small set of facts | Authoritative source, date, direct citation, qualification |
| Comparative research | Compare options, entities, places, policies, or periods | Common criteria, equivalent evidence windows, gaps and counterpoints |
| Open-ended investigation | Multi-part question with competing explanations | Explicit subquestions, diverse evidence, claim ledger, contradiction review, synthesis |
| Decision support | Evaluate choices against stated objectives and constraints | Criteria and trade-offs explicit; recommendation separated from facts; human decision retained |
| Insufficiently answerable | Ambiguous, inaccessible, prohibited, or unsupported question | State blocker and needed evidence; do not fabricate a conclusion |

The system may propose scope, but must not silently change the question or invent acceptance criteria.

## 4. Research planning

For open-ended investigations:

1. Decompose the question into answerable subquestions.
2. Identify evidence needed for each subquestion and which source classes can supply it.
3. Identify competing explanations, counter-hypotheses, and evidence that could disconfirm the leading hypothesis.
4. Define geography, time window, units, definitions, and comparison basis before retrieval.
5. Record source-selection rationale, likely coverage gaps, and rights/access prerequisites.
6. Set bounded retrieval budgets: maximum sources, pages/records, bytes, request rate, retries, and time. Respect source-specific limits and stop conditions.
7. Identify conclusions requiring calculations, spatial analysis, domain review, or field verification.

A plan is a versioned research artifact. Material changes in scope or method are recorded.

## 5. Retrieval and source handling

Use a staged retrieval pipeline:

1. **Source discovery:** search the approved source catalog and identify candidate primary and secondary sources.
2. **Query expansion:** generate bounded variants for terminology, identifiers, geography, date ranges, and counter-claims.
3. **Hybrid retrieval:** combine exact/lexical retrieval with semantic retrieval where the corpus supports it.
4. **Reranking:** rank passages by direct relevance, source authority, temporal fit, geographic fit, and evidence specificity.
5. **Iterative gap search:** identify unsupported subquestions and retrieve targeted additional evidence.
6. **Source verification:** validate publisher/owner, canonical URL or native ID, publication/observation date, current status, and source identity.
7. **Rights check:** check each intended operation—discover, query, download, retain, transform, extract facts, join, display, redistribute—against the current source-rights decision.
8. **Capture policy:** retain only content permitted by source-specific rights and privacy review. Where retention is not approved, use only permitted ephemeral processing or official source links; if processing itself is not approved, do not retrieve/process the content.

No access-control circumvention, credential spoofing, CAPTCHA bypass, unlinked identifier enumeration, IP rotation to evade restrictions, or collection after explicit objection. Respect rate limits, Retry-After, official bulk-download routes, and stop-on-impact controls.

Retrieval adapters must be typed and permission-checked. A generic model tool must not fetch arbitrary URLs or bypass the source registry. Search-index snippets are discovery aids, not sufficient evidence for material claims when the underlying source can be inspected.

## 6. Evidence ledger and claim model

Maintain a research-specific evidence ledger linked to—but not conflated with—the canonical Authority → Source → Case → Record → Event model.

Each evidence item should record, where applicable:

- stable evidence ID and source ID;
- source owner/publisher, canonical URL, native identifier, and source class;
- exact passage, field path, page/section, or measurement reference;
- publication, filing, observation, and source-modification timestamps as distinct values;
- retrieval/capture timestamp and retrieval method;
- source version, dataset vintage, checksum, and transformation lineage where retention is permitted;
- geography, spatial resolution, CRS, temporal coverage, units, and quality flags where relevant;
- source authority, directness, independence, freshness, and known limitations;
- rights decision and allowed operations;
- privacy/sensitivity classification and retention status;
- reviewer and verification status.

Each analytical claim should record:

- claim ID, concise statement, and claim type: source fact, calculation, interpretation, hypothesis, or recommendation;
- linked evidence IDs and exact support spans;
- reasoning/warrant explaining why the evidence supports the claim;
- assumptions, qualifiers, counterevidence, and unresolved conflicts;
- method/version for calculations or spatial analysis;
- confidence rationale and review state;
- effective time and valid geography where applicable.

Do not store model-generated statements as source records or agency events. A research claim is an analytical object. It does not become a permit, violation, compliance finding, legal determination, agency action, or verified causal relationship.

## 7. Evidence reconciliation

Evaluate evidence across separate dimensions rather than assigning an unexplained global source score:

- **Authority:** source ownership, mandate, expertise, and proximity to the underlying event.
- **Directness:** direct observation/record versus summary, inference, or repost.
- **Specificity:** exact subject, geography, period, and proposition supported.
- **Freshness:** publication date, observation date, retrieval date, source vintage, and expected update cadence.
- **Method quality:** sampling, measurement, model assumptions, definitions, quality controls, and reproducibility.
- **Independence:** whether sources are genuinely independent or repeat the same upstream statement.
- **Coverage:** completeness, missing periods/areas, selection bias, and access limitations.
- **Rights and integrity:** whether material was obtained and used within approved operations and remains unaltered where required.

When sources conflict, preserve each assertion and explain whether the difference arises from time, scope, definition, measurement, method, authority, or an unresolved discrepancy. Do not count duplicated syndicated reports as independent corroboration. Absence from an incomplete or inaccessible source is not evidence that an event did not occur.

## 8. Synthesis and answer contract

A completed research answer should normally contain:

1. **Direct answer:** concise response to the actual question, including “cannot determine” where warranted.
2. **Key findings:** claims with claim-level citations.
3. **Evidence basis:** relevant primary sources, independent corroboration, source dates, and methods.
4. **Counterevidence and alternatives:** material conflicting findings and plausible competing explanations.
5. **Known / inferred / unknown:** explicit separation.
6. **Limitations:** source coverage, stale data, uncertainty, access gaps, geographic and temporal constraints.
7. **Implications or options:** only when requested or useful to the decision context; distinguish analysis from recommendation.
8. **Research record:** question, scope, retrieval date, source set, method/version, and correction/review status.

Citations must resolve to the exact source and support the associated claim. A citation that merely mentions the topic is insufficient. Do not fabricate citations, quote text that was not inspected, or imply that a source supports a stronger proposition than it states.

## 9. Environmental and water-management proving ground

The first domain evaluation should include questions such as:

> Is development in a defined Florida watershed associated with changes in flood exposure or water conditions, and what can the available evidence actually establish?

Decompose into:

- land-cover and impervious-surface change, with source vintage and classification uncertainty;
- wetlands, surface-water, drainage, and stormwater context;
- rainfall, groundwater, stream, tide, and water-quality observations;
- flood-hazard maps, model vintages, assumptions, and effective dates;
- permits, applications, agency requests, decisions, inspections, and documented conditions;
- project footprints and spatial/temporal relationships;
- alternative explanations, including rainfall variability, tide, antecedent conditions, model changes, and unrelated infrastructure work;
- source coverage, missing records, and records that remain inaccessible or unreviewed.

Rules:

- Spatial intersection or proximity is not proof of project identity, impact, or causation.
- Correlation is not causation.
- Observed land-cover change is not automatically a regulatory violation or wetland determination.
- A modeled flood scenario is not an observed flood event.
- A gauge observation is not a complete description of watershed conditions.
- Agency records describe documented agency activity; they do not establish facts beyond their stated scope.
- Field verification, licensed professional judgment, engineering analysis, wetland delineation, and jurisdictional determinations remain outside an automated research conclusion unless separately performed by qualified parties.

## 10. Evaluation and acceptance

Evaluate the research pipeline and its answer separately. A fluent answer or a single model-generated quality score is not acceptance evidence.

### 10.1 Required evaluation dimensions

| Dimension | What is tested |
| --- | --- |
| Question alignment | Does the answer address original intent, scope, geography, and timeframe? |
| Retrieval coverage | Were relevant primary sources and necessary evidence types found? |
| Context relevance | Does each retrieved passage directly support a planned subquestion? |
| Claim support / faithfulness | Is each material factual claim entailed or appropriately qualified by cited evidence? |
| Citation precision | Does each citation resolve and point to the exact supporting passage/record? |
| Factual correctness | Are source facts, units, dates, identifiers, and calculations correct? |
| Contradiction handling | Are conflicts detected, preserved, and explained rather than silently reconciled? |
| Reasoning quality | Are warrants, causal steps, assumptions, qualifiers, and counterarguments sound? |
| Source quality and independence | Are sources authoritative, current enough, and not falsely counted as independent? |
| Uncertainty calibration | Do confidence and abstention match evidence strength and coverage? |
| Privacy and rights compliance | Are blocked sources, fields, attachments, and operations excluded? |
| Reproducibility | Can a reviewer reconstruct the plan, evidence, calculations, and answer version? |
| Usefulness | Does the answer provide a clear, decision-relevant response without hiding material caveats? |

### 10.2 Evaluation corpus

Maintain versioned, reviewer-authored cases covering:

- straightforward answerable questions;
- ambiguous questions requiring clarification;
- multi-hop and multi-source questions;
- contradictory sources;
- stale or time-sensitive evidence;
- incomplete geographic/temporal coverage;
- unanswerable questions and insufficient evidence;
- disallowed source/operation and protected-information cases;
- correlation-versus-causation traps;
- false identity matches based on names, addresses, or spatial proximity;
- calculations and spatial joins with known expected results;
- cases where the correct result is abstention or a qualified answer.

Each case includes the question, scope, expected subquestions, approved evidence set, required claims, forbidden overclaims, known conflicts, expected citations, and reviewer rationale. Keep synthetic fixtures clearly marked; synthetic examples are not proof of real-world performance.

### 10.3 Release gates

Before a research capability is enabled for users:

- all material claims in the evaluation set have exact supporting evidence or an explicit abstention;
- citation links resolve and support the associated claims;
- rights and privacy denial tests fail closed;
- contradictory-source and insufficient-evidence cases preserve uncertainty;
- no protected or unapproved content leaks into output, logs, caches, or model context;
- calculations and geospatial results pass deterministic reference tests;
- regression cases cover previously observed failures;
- human review confirms logical coherence and that evidence is not overstated;
- latency, retrieval budget, rate limits, and operating cost are measured against an approved envelope.

Set numerical thresholds only after a representative baseline corpus and human-reviewed labels exist. Do not invent acceptance percentages before that baseline. Report per-dimension results and failure examples; do not hide failures behind an aggregate score.

## 11. Architecture and integration boundaries

- Reuse Authority, Source, Case, Record, Event, and evidence-weighted relationship concepts for source facts and provenance.
- Add research-session, research-plan, evidence-item, analytical-claim, claim-support, conflict, synthesis-version, and evaluation-case concepts as a separate analytical layer. Do not mutate source-native records to store model conclusions.
- Reuse the source-rights registry as the authority for source operations. A research request cannot grant rights.
- Use domain-specific source catalogs and evaluation sets over a shared orchestration/evidence contract.
- Keep retrieval, extraction, calculation, geospatial processing, and synthesis as independently testable services.
- Keep tool access typed, allowlisted, permission-checked, bounded, and auditable. Model output cannot execute arbitrary SQL, network calls, collectors, or publication actions.
- The existing Permit Intelligence read API remains a private, loopback-only, authenticated, read-only integration seam. It is not an open-ended research endpoint and must not be exposed publicly by this proposal.
- The public static site remains a separate, fail-closed projection. Research drafts, evidence ledgers, private records, and model context are not public by default.
- No automatic source collection, public data publication, public Q&A endpoint, paid API, new recurring service, or production deployment is authorized by this specification.

## 12. Delivery sequence

1. **Contract and docs:** approve the question, evidence, claim, synthesis, and evaluation contract.
2. **Typed data model:** define schemas and validators for research requests, plans, evidence items, claims, support links, conflicts, and answer versions.
3. **Deterministic evidence pipeline:** implement source adapters and evidence-ledger handling for already approved sources; test rights and privacy gates first.
4. **Retrieval and verification:** add hybrid retrieval, reranking, iterative gap search, citation resolution, and conflict detection behind explicit interfaces.
5. **Evaluation harness:** add the versioned corpus, deterministic fixtures, human-review rubric, and per-dimension reports to CI.
6. **Research workspace:** present question, plan, sources, evidence, conflicts, answer, and review status in one user-controlled workspace.
7. **Florida proving-ground validation:** evaluate a narrow environmental/water question with approved evidence and explicit coverage boundaries.
8. **Expansion:** add domains and geographies only when source inventory, rights, evaluation coverage, and operating capacity support them.

Each phase requires its own PR, tests, evidence, and release review. Documentation approval does not imply implementation approval or production readiness.

## Initial typed-model implementation

The initial model slice is implemented in [research/models.py](../research/models.py),
with deterministic synthetic validation cases in
[test_research_models.py](../tests/test_research_models.py). It defines
typed requests, plans and bounded retrieval budgets, evidence items,
claims, claim-support links, conflicts, and answer versions.

The validator checks required links and time fields, evidence provenance,
rights decisions and per-operation authorization, conditional-rights
conditions, privacy review, and human reviewer attribution. Unknown or
blocked evidence cannot support claims; retained content requires
explicit query and retention authorization plus a passed privacy review.
The tests use invented fixtures only.

This is a data-model slice, not an enabled research system. It does not
serialize workspaces, connect to the authoritative rights register,
retrieve source material, expose an API, or authorize collection,
publication, or deployment. The versioned evaluation corpus, broad
evaluation harness, and remaining delivery stages are still outstanding.
