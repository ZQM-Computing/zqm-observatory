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
- **Stage 1 — documentation and standards:** in progress. The source inventory and evidence matrix are expanding, but the verification standard, source-rights reviews, and research contract implementation/evaluation gates are not all complete. PR #116 merged 2026-12-16; PR #117 (Pinellas source inventory) merged the same day (head `5f86fa7`, exact-head Prose and Product validation successful). PR #118 (cryptographic trust and external connectors) is this branch. The cryptographic review identified a mismatch between the anchor contract and checkpoint tools: the issuer/verifier do not independently validate every referenced attestation's bytes and signature. External transparency anchoring and production connectors are not deployed. The documentation gate still requires review of the complete verification standard, source-rights decisions, research contract implementation/evaluation, and exact-head Python regression evidence.
- **Stage 2 — first data product:** not started. No source has been approved for collection/publication and no first dated product has passed the release gate.
- **Stage 3 — recurring products:** not started; depends on a verified Stage 2 product.

Current inventory after the merged PR #117 baseline plus this branch's additions: 39 Florida evidence-matrix rows, 53 source-catalog entries, 65 rights-register records and 27 authority records. These are discovery counts, not proof of complete statewide source or record coverage. All source operations remain blocked pending operation-specific rights decisions.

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

## Research and roadmap checkpoint — 2026-12-15

- PR #116 merged to main. Exact-head Product validation and Prose workflows succeeded. This confirms those CI workflows only; it does not establish that the Python test suite was executed or that source access is authorized.
- Current discovery inventory as of 2026-12-16: 36 Florida matrix rows, 50 source-catalog entries, 62 rights records, 26 authority records. The DEP district-office jurisdiction reference records the 2026-11-01 boundary change; Pinellas is assigned to Southwest District and Volusia to Central District. All matrix sources remain blocked pending operation-specific rights review.
- Added Pinellas County as a distinct local authority, with separate Accela public permit/records, Enterprise GIS, water-quality dashboard and watershed evidence sources. Added USF Water Institute as the presenter/operator authority for the multi-provider Tampa Bay Water Atlas.
- Documented SWFWMD's 2026-07-07 Appian ERP cutover, continuing WMIS WUP/WCP workflows, legacy ERP search uncertainty, and DEP shared Water Permitting Portal's 2007 start and exempt-project omission.
- Stage 0: complete.
- Stage 1: in progress. PR #117 is merged. Remaining work includes source-specific rights decisions, full verification-standard review, research synthesis implementation/evaluation, Python test execution, exact-head CI and measured coverage gaps.
- Stage 2: not started. No source has been approved for collection/publication and no first dated product has passed the release gate.
- Stage 3: not started; depends on Stage 2.

## Research checkpoint — 2026-12-16

- New source discovery documents the SWFWMD Appian ERP cutover and WMIS program split, DEP shared Water Permitting Portal's 2007 coverage start and exemption omission, Pinellas County's surface-water monitoring programs, and retirement of the standalone Pinellas Water Atlas in favor of the Tampa Bay Water Atlas.
- Merged main inventory after PR #117: 36 matrix rows, 50 source-catalog entries, 62 rights records, 26 authority records. PR #118 branch inventory after USGS and NOAA Data/Metadata additions: 39 matrix rows, 53 catalog entries, 65 rights records, 27 authorities; counts are branch-local until PR #118 merges. This is discovery inventory, not complete coverage.
- All 36 matrix source rows remain blocked pending operation-specific rights review.
- Stage 0 complete; Stage 1 in progress; Stage 2 not started; Stage 3 not started.
- No data collection, feature download, transformation, public publication or deployment authorized or performed.


### NOAA CO-OPS Derived Product API — 2026-12-16

- NOAA's service overview distinguishes Data Retrieval, Metadata and Derived Product APIs; the Derived Product API adds event, extreme-water-level, sea-level-trend and high-tide-flooding products.
- PR #118 branch registers DPAPI separately in the catalog, rights register and evidence matrix. Its source rights remain blocked.
- The CO-OPS GIS Data Portal is identified but not yet inventoried at service/layer level.
- No live API request, station inventory or data retrieval was performed.


### Exact-head implementation checkpoint — 2026-12-16

- PR #117 is merged to main at `b5a6547aff20b278aa73c6fccbc6c82b65a02824`.
- PR #118 is synchronized with main and remains draft/open/unmerged; GitHub reports it mergeable. Consult the live PR for the current head SHA and exact-head check state.
- Exact-head Product validation run `49720653462` and Prose run `49720653423` are queued. Product validation runs `python -m unittest discover -s tests -v` plus source-rights and registry validators. No pass is claimed until completed.
- PR #118 branch inventory after NOAA, USGS and FDEP MapDirect expansion: 58 matrix rows, 72 catalog entries, 84 rights records, 27 authorities. Cross-register reference inspection found zero missing links; all 58 matrix rows remain blocked.
- P0 crypto remains open under Issue #119: history-wide attestation, manifest and trusted-key verification must be integrated before checkpoint issuance or acceptance.
- External connector implementation remains open under Issue #120. NOAA CO-OPS Data Retrieval, Metadata and Derived Product APIs are distinct blocked sources. Nine additional CO-OPS GIS/model source families are now registered, including Stations, Products, OFS coverage, high-tide-flooding hosted layers, ERMA WMS, PORTS, NWLON coverage/gaps, tidal zoning and THREDDS/OPeNDAP. Preliminary/no-QA-QC service warnings and stale NWLON/tidal-zone vintages are documented.
- Stage 0 complete; Stage 1 in progress; Stage 2 not started; Stage 3 not started. No source collection, public release, key creation, transparency submission or deployment is authorized by this roadmap update.


### NOAA CO-OPS GIS inventory expansion — 2026-12-16

- Official GIS portal and linked ArcGIS metadata reviewed. Stations FeatureServer has ten layers; Products FeatureServer has eight; OFS coverage has one polygon layer. Five hosted high-tide-flooding layers, ERMA WMS, PORTS, NWLON coverage/gaps, tidal zoning and OFS THREDDS/OPeNDAP were also inventoried as distinct source families.
- Stations, Products and OFS GIS services explicitly label data preliminary/not NOS QA/QC-approved. Stations and Products update on weekdays around 15:00 UTC, are not time-enabled and have MaxRecordCount 2000. Products uses -99999.99 for missing/null. ERMA WMS refresh is 15 minutes, not six minutes. NWLON shapefile vintage is June 2023; tidal zoning is March 2025.
- Nine new source, rights and evidence-matrix records were added. All remain blocked pending operation-specific review. No live queries or downloads.
- Branch inventory: 49 matrix rows, 63 catalog entries, 75 rights records, 27 authorities. This remains a discovery inventory, not completeness evidence.


### USGS water-quality, flood-impact and imagery expansion — 2026-12-16

- Reviewed USGS OGC API v1 collection catalog and official documentation for Water Samples, Water Quality Portal WQX3, Water Data Statistics, Real-Time Flood Impacts and NIMS. Registered five distinct source families, rights records and Florida evidence-matrix rows on PR #118.
- WQP has multi-provider lineage and differing NWIS/WQX refresh cadence; WQX3 is beta. RTFI locations are surveyed infrastructure thresholds and explicitly provisional. Water Data Statistics is beta and has documented statistical limitations. NIMS v0 is supported but legacy and exposes image listings with bounded limits.
- All five new sources remain blocked pending operation-specific rights/privacy review. No API key, query, sample, RTFI location, camera or image was retrieved.
- PR #118 branch inventory: 58 matrix rows, 72 catalog entries, 84 rights records, 27 authorities; all 58 matrix rows remain blocked. The 84-record rights register currently has 82 BLOCKED_PENDING_REVIEW, one REJECTED (Volusia trail features), and one APPROVED_WITH_CONDITIONS (snapshot-history public display only; no capture, transformation, spatial join or redistribution). All 72 catalog sources remain collection-disabled. This is discovery inventory, not a completeness denominator.


### Florida DEP MapDirect source-family inventory — 2026-12-16

- Reviewed FDEP GIS portal, MapDirect app, MapDirect REST folder and four MapServer service roots: Boundaries, Environment, ESSA Support and Program Support.
- MapDirect is a discovery/aggregation surface. Layer details link to upstream ArcGIS REST endpoints and ArcGIS Online items; many layers are sourced from other agencies. FDEP service copyright text is not a blanket rights grant.
- Documented service-level MaxRecordCount values 1,000/1,000/2,000/4,000 and native service WKID 102967/latestWkid 6439. Captured mixed vintages, removed legacy layers, sensitive ecological layers and child-layer source/CRS review requirements.
- FDEP GIS disclaimer provides no warranty and places responsibility on users; it is not a license. Four new source/right/matrix records remain blocked. No MapServer feature query or dataset download performed.
- PR #118 branch inventory: 58 matrix rows, 72 catalog entries, 84 rights records, 27 authorities; all 58 matrix rows remain blocked.


### Cross-PR P0 trust implementation status — 2026-12-16

- PR #133 (draft/open) implements the complete-history verifier, trusted-attester registry and checkpoint integration. Latest inspected head: c1811ddfdd6e06e38ffd7ff2db3cf31a11691a9b. Exact-head Product validation run 49720817968 and Prose run 49720817873 are queued; no test pass is claimed. No test pass is claimed.
- PR #133 remains separate from this source-inventory PR. Production key custody, external checkpoint anchoring, restore/rotation exercises and human security review remain uncompleted.



### External-resource connector standards and status — 2026-12-15

- Pinned OGC API - Records Part 1 Core 1.0.0; Parts 2 and 3 remain drafts.
- Pinned OGC API - Features Parts 1/2 corrigenda 1.0.1 and Part 3 Filtering 1.0.0. CRS and filtering are separate conformance classes; do not assume all services implement them.
- Pinned STAC API Community Standard 1.0.0 and STAC Catalog/Item 1.1.0. Preserve unknown extensions and identify unsupported conformance explicitly.
- Added OGC API - Environmental Data Retrieval (EDR) Part 1 Core 1.2, published 2026-09-08, as a candidate environmental-query protocol.
- SCITT RFC 9943 is the published architecture, but SCRAPI draft-11 remains an Internet-Draft in RFC Editor final review and expires 2026-12-28. Treat provider APIs as experimental until the reference API is published and provider trust policy is audited.
- PR #118 head: f7d5267a111e24c259568f13528e1eb5db3243d5 (94 ahead, 0 behind). Exact-head Product validation run 49721655753 and Prose run 49721655666 are queued; no pass claimed.
- Inventory: 58 Florida evidence rows, 72 catalog sources, 84 rights records, 27 authorities. All 58 rows remain blocked; all 72 catalog entries remain collection-disabled. No live source requests or data retrieval.




### Current verified connector execution checkpoint — 2026-12-15

- PR #118 head: 4856240f04425e43e29b4bec94e9788cfc829a41; open/draft/unmerged; 94 commits ahead and 0 behind its base; GitHub reports mergeable.
- No workflow runs were returned for this exact head. Earlier queued workflow runs belong to earlier commits and do not validate it.
- Repository tree inspection found no connector runtime/client implementation files. Current work is source inventory, rights registry, protocol contracts and synthetic configuration tests—not a functioning network connector.
- Issue #120 remains open. Next safe implementation increment: a no-network synthetic adapter contract test harness, then a metadata-only OGC Records or STAC client with strict registered-source ID, host, redirect, byte/time/page and operation-rights checks. No live request until the exact source operation is approved.
- Inventory remains 58 matrix rows, 72 catalog entries, 84 rights records and 27 authorities. All 58 matrix rows remain blocked; all catalog sources remain collection-disabled.
- No source queries, data retrieval, API keys, transparency registration, merge or deployment.

