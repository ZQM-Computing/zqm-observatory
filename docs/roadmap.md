# Roadmap

Stages, not dates. No stage is promised for a calendar day; a stage is done
when its gate is met and verified.

## Stage 0: repository and direction

Done. The repository exists with its license and README: scope, focus,
principles, and the shape of what it ships. The fleet stack (PostGIS,
GeoServer, orchestration, collection, and intelligence tooling) is being
installed node by node. Nothing here is a live service yet.

## Stage 1: documentation and standards

This stage. A real docs tree (scope, methods, data sources, roadmap), a
contributing standard, a data directory that honestly states it holds no
products yet, and repository hygiene (prose checks) so new content is
checked on every change.

Gate: the docs describe a standard a product can actually be judged
against, and the repository contains no claim it cannot support.
The [development resource catalog](development-resource-catalog.md) provides a dated, researched index of candidate data systems, technical standards, document tools, and evaluation references. Listing a source is not permission to collect or publish it; source onboarding remains governed by the source-rights register.
The proposed [open-ended research and evidence synthesis contract](open-ended-research-synthesis.md) extends this standard to multi-source questions: planning, claim-level evidence, contradiction handling, calibrated uncertainty, and evaluation. It remains a specification until a separately tested implementation passes its gates.

## Stage 2: first data product

Use the [first-product release gate](first-product-release-gate.md) as the working checklist from question selection through rights review, QA, privacy review, bundle validation, and publication approval.

The first dated, sourced, verified product lands in the data directory.
The most likely shape is a community brief or a family guide for one
Volusia County community: aggregated, field-verified where place
conditions matter, with its source, retrieval date, and method inside the
product.

Gate: the product passes every item of the verification standard in
[methods](methods.md). At this stage, and not before, the DATA-LICENSE
file lands with the product: data products are licensed CC BY 4.0, with
attribution to their stated sources, and upstream source licenses still
apply to their own data. The README already states this forward intent;
the file is the backing that arrives with the first product itself.

## Stage 3: recurring products

If Stage 2 holds up, the shape widens: a dated weekly intel digest,
community briefs for more communities, living map layers, and a STAC
imagery catalog, as described in the README's list of what the Observatory
ships. Each new product passes the same verification standard; the
standard does not loosen because a first product landed.

Gate: every product stays dated, sourced, verified, and aggregated, and
corrections stay public and dated, as described in [methods](methods.md).

## What is deliberately not on this roadmap

No product is planned that needs individual-level data, private data, or
paywalled data. No product is planned that cannot state its source,
retrieval date, and method. If a proposed product cannot meet the
standard, the roadmap does not bend for it; the proposal waits or is
declined. See [Contributing](../CONTRIBUTING.md).

## Current stage tracking — 2026-12-16

- **Stage 0 — repository and direction:** complete as documented.
- **Stage 1 — documentation and standards:** in progress. The source inventory and evidence matrix are expanding, but the verification standard, source-rights reviews, and research contract implementation/evaluation gates are not all complete. PR #116 has been superseded by subsequent work. PR #117 (Pinellas source inventory) remains open and draft; exact-head Prose and Product validation both passed on `5f86fa716583b229b8eea193361f1994e69db21e`. Human review and explicit merge approval remain outstanding. PR #118 (cryptographic trust and external connectors) is a separate draft PR; its latest exact-head Prose and Product workflows are queued. The cryptographic review identified a mismatch between the anchor contract and checkpoint tools: the issuer/verifier do not independently validate every referenced attestation's bytes and signature. External transparency anchoring and production connectors are not deployed.
- **Stage 2 — first data product:** not started. No source has been approved for collection/publication and no first dated product has passed the release gate.
- **Stage 3 — recurring products:** not started; depends on a verified Stage 2 product.

Current branch inventory as of 2026-12-15: 31 Florida evidence-matrix rows, 45 source-catalog entries, 57 rights-register records and 25 authority records. These are discovery counts, not proof of complete statewide source or record coverage. All source operations remain blocked pending operation-specific rights decisions. PR #117's separate unmerged branch reports 36 matrix rows, 50 catalog entries, 62 rights records and 26 authorities; do not represent those branch-only additions as merged.

## Related documents

- [Scope](scope.md): what the Observatory covers, and where it starts.
- [Methods](methods.md): the verification standard.
- [Florida environmental evidence matrix](../config/florida-environmental-evidence-matrix.json): machine-readable Florida source coverage, exclusions, lineage, rights state, QA status, and next validation; see its [schema](../schemas/florida-environmental-evidence-matrix.schema.json) and [validator](../scripts/validate_florida_environmental_evidence_matrix.py).
- [Development resource catalog](development-resource-catalog.md): dated source, standards, research, and document-processing references; discovery only, not source authorization.
- [Open-ended research and evidence synthesis](open-ended-research-synthesis.md): proposed question-planning, evidence, synthesis, and evaluation contract.
- [Data sources](data-sources.md): the public source categories.
- [Cryptographic trust and transparency review](cryptographic-trust-and-transparency-review.md): Ed25519 checkpoint tooling, history-validation gaps, canonicalization versioning, and external transparency options.
- [External resource connector contract](external-resource-connector-contract.md): typed protocol adapters, rights gates, network controls, provenance and connector acceptance tests.


## Additional roadmap workstreams — 2026-12-15

### Cryptographic trust and transparency

- Local SHA-256 history, Ed25519 attestation/checkpoint tools, and local high-water state exist.
- The checkpoint issuer and verifier currently call `load_entries`; that validates the chain structure but does not verify referenced attestation bytes, Ed25519 attestation signatures, or every evidence manifest. The standalone history CLI checks attestation-file hashes; the attestation CLI verifies one signature/manifest at a time. These checks are not yet integrated into a history-wide trusted-key verification path.
- The repository's canonical JSON serializer is a repository-specific format with a trailing LF; it is not RFC 8785 JCS. Existing history/signatures must not be silently reserialized.
- Next gate: reusable complete-history verifier, trusted-attester registry, versioned canonicalization/test vectors, and only then an external transparency service with independently verified inclusion/consistency proofs and separate trust roots.
- Status: **local tools present; end-to-end independent anchoring not implemented or deployed**.

### External resource connections

- The source catalog and rights register exist, and metadata preflight tooling is present.
- Typed production adapters for OGC API Records, STAC API, OGC API Features, ArcGIS REST and agency-specific services were not verified as deployed by this review. USGS modern Water Data APIs, NOAA CO-OPS Data Retrieval/Metadata APIs and EPA ECHO program-specific service families are registered or documented as discovery-only sources. WaterServices final decommissioning is scheduled for 2027-02-22; NOAA CO-OPS product, datum, timezone and request-window semantics are documented.
- Next gate: implement one adapter at a time behind source registry and per-operation rights checks; start with the modern USGS API migration contract and NOAA CO-OPS metadata/product semantics using synthetic fixtures; target the 2027-02-22 WaterServices shutdown, then add authorized query/collection only after source-specific approval.
- Status: **architecture documented; live connector coverage unverified**.

### Research capability

- Open-ended research and evidence synthesis remains a proposed capability contract, not a verified production orchestrator or Q&A service.
- Next gate: claim/evidence data model, retrieval adapter integration, citation verification, contradiction review, and evaluation corpus including conflicting and unanswerable questions.


### Updated critical path — 2026-12-15

- **P0 crypto:** build complete-history verifier and trusted-key policy before checkpoint creation/acceptance can claim end-to-end trust.
- **P1 USGS migration:** modern API contract and synthetic tests are immediate priority; WaterServices shutdown is scheduled for 2027-02-22 and degradation has already begun.
- **P1 connector foundation:** metadata-only protocol discovery, then synthetic adapter conformance, then separately authorized metadata/query operations.
- **P2 independent trust:** Rekor witness design and TUF software metadata are separate integrations; no live public submission or new infrastructure cost without approval.


### NOAA CO-OPS connector workstream — 2026-12-15

- Source and authority added to the discovery catalog, matrix and rights register.
- Rights remain blocked; no API request or station inventory performed.
- Next gate: metadata-only station/datum schema review, then synthetic product/time-window tests; only after access and rights approval may bounded station queries occur.


### NOAA Metadata API distinction — 2026-12-15

- CO-OPS Data Retrieval and Metadata APIs are separate registered sources with independent rights records.
- Datum metadata, station inventory, sensors, benchmarks and station lifecycle are handled by Metadata API; observations and predictions remain in Data Retrieval API.
- Next gate: synthetic metadata fixtures, bounded station-list/expansion tests, and separate rights approval before any station query.
