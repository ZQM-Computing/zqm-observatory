# Research Evidence Integration Contract

**Status:** design contract only. The shared research discovery workspace is maintained in the Utility Master repository under research/. Observatory does not import that package, share its database, or execute its searches as part of permit collection.

## Purpose

Observatory may consume reviewed research artifacts to guide engineering priorities and validation design. Scholarly records are not permit records, regulatory observations, authority determinations, or permission to collect external data.

## Accepted artifact types

1. Research profile: versioned questions, scope, inclusion/exclusion criteria, and exact search strategies.
2. Evidence record: OpenAlex work ID, DOI, title, year, abstract metadata, topics/keywords, retrieval timestamp, query membership, screening state, and reviewer rationale.
3. Gap synthesis: gap ID/type, supporting evidence IDs, contradictory evidence, confidence, priority, limitations, and proposed falsification test.
4. Engineering proposal: mapped Observatory capability, repository paths, acceptance criteria, independent validation data, risk, and human decision.

The canonical evidence schema and methodology protocol are maintained in Utility Master's research workspace. Exported artifacts must carry schema version and provenance. If the schema version is unknown or required provenance is missing, Observatory must reject or quarantine the artifact rather than silently coerce it.

## Boundary rules

- OpenAlex metadata is discovery metadata, not primary regulatory evidence.
- An abstract-only record cannot support a claim about unreported full-text methods or limitations.
- Citation counts are descriptive and must not be used as methodological quality scores.
- A literature gap does not establish a source-coverage gap in Florida or any other jurisdiction.
- A research artifact cannot authorize scraping, API use, document download, data licensing, or public release.
- Research findings cannot create permit events, change tombstone state, or alter source trust.
- Inferred engineering recommendations remain separate from observed facts.
- All accepted recommendations require human review before entering an implementation plan.

## Observatory-specific translation

Use research evidence to evaluate:
- source scope, completeness, availability, freshness, and observation bias;
- distinctions between observed source changes and inferred regulatory events;
- bitemporal validity and capture-run lineage;
- reversible cross-agency identity resolution and match calibration;
- environmental monitoring compatibility and spatial/temporal representativeness;
- cumulative-effects methods and limits on causal inference;
- reproducibility of claims from immutable record, layer, and method versions.

## Validation gate

Before accepting a proposed capability:
1. Identify the gap and all supporting/contradictory evidence IDs.
2. Inspect the actual full text for any claim beyond the abstract.
3. Map the claim to current Observatory code and test coverage.
4. Define an independent reference dataset or known-answer case.
5. Define false-positive/false-negative behavior and failure conditions.
6. Preserve source-rights, security, privacy, and release gates.
7. Record reviewer decision and outcome.

## Source of truth

Research code, profiles, methodology, and evidence schema:
https://github.com/ZQM-Computing/zqm-utility-master/tree/main/research

The linked location may be on a draft branch until the research PR is reviewed and merged. This document does not imply that the research system is released or that an integration is active.
