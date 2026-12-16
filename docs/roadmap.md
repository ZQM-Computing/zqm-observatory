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

Use the [first-product release gate](first-product-release-gate.md) as the working checklist from question selection through rights review, QA, privacy review, bundle validation, independent review, and publication approval.

The approved first-product direction is one bounded, dated environmental intelligence brief using Volusia County as the initial proving ground. The draft intake in PR #135 selects all Volusia HUC-8 watersheds for comparison over five complete water years (2021-10-01 through 2026-09-30); it remains unmerged. The exact question, publication date, and source set remain to be finalized through product intake. The brief must be aggregated, source-backed, explicit about uncertainty and field-verification gaps, and traceable to its sources, retrieval dates, and methods.

This product direction does not authorize collection or publication. Every exact source and intended operation must first be approved in the source-rights register; all product-level QA, privacy, factual review, and release gates still apply.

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
- **Stage 1 — documentation and standards:** in progress. The source inventory and evidence matrix are expanding, but the verification standard, source-rights reviews, and research contract implementation/evaluation gates are not all complete. PRs #116 and #117 are merged to main. The latest main commit inspected is `09bf660` (PR #134). PR #135 remains an open draft; its GitHub page is authoritative for the current head and exact-head checks. Its Volusia intake records an all-watersheds HUC-8 comparison over five complete water years. On 2026-12-16, one bounded USGS OGC API v1 count-reconciliation operation was conditionally authorized and completed; its aggregate was reported privately and was not stored in the repository. No other source or operation is approved. Documentation-only pass-3d research adds evidence for Samples API, WQP, FDEP, ECHO, SJRWMD, and NWI without changing their rights verdicts. Next: recover the exact legacy NWIS query/snapshot only if a direct historical comparison remains necessary, and continue the research model/evaluation work on a separate branch using synthetic fixtures. Any follow-up query or public reporting requires a separate source-rights decision. Exact-head Product/Prose workflow results cited for earlier PRs do not establish that the full Python regression suite was executed or that source access is authorized. The documentation gate still requires review of the complete verification standard, source-rights decisions, research contract implementation/evaluation, and execution evidence for the Python regression suite.
- **Stage 2 — first data product:** not started. No source has been approved for collection/publication and no first dated product has passed the release gate.
- **Stage 3 — recurring products:** not started; depends on a verified Stage 2 product.

Current inventory is a discovery register only. The 36 matrix rows do not imply complete statewide source or record coverage. All source operations remain blocked pending operation-specific rights decisions.

## Related documents

- [Scope](scope.md): what the Observatory covers, and where it starts.
- [Methods](methods.md): the verification standard.
- [Florida environmental evidence matrix](../config/florida-environmental-evidence-matrix.json): machine-readable Florida source coverage, exclusions, lineage, rights state, QA status, and next validation; see its [schema](../schemas/florida-environmental-evidence-matrix.schema.json) and [validator](../scripts/validate_florida_environmental_evidence_matrix.py).
- [Development resource catalog](development-resource-catalog.md): dated source, standards, research, and document-processing references; discovery only, not source authorization.
- [Open-ended research and evidence synthesis](open-ended-research-synthesis.md): proposed question-planning, evidence, synthesis, and evaluation contract.
- [Data sources](data-sources.md): the public source categories.

## Research and roadmap checkpoint — 2026-12-16

- PRs #116 and #117 are merged to main. Historical exact-head Product/Prose validation results confirm only those workflows; they do not establish that the full Python test suite was executed or that source access is authorized.
- Current discovery inventory as of 2026-12-16: 36 Florida matrix rows, 50 source-catalog entries, 62 rights records, 26 authority records. The DEP district-office jurisdiction reference records the 2026-11-01 boundary change; Pinellas is assigned to Southwest District and Volusia to Central District. All matrix sources remain blocked pending operation-specific rights review.
- Added Pinellas County as a distinct local authority, with separate Accela public permit/records, Enterprise GIS, water-quality dashboard and watershed evidence sources. Added USF Water Institute as the presenter/operator authority for the multi-provider Tampa Bay Water Atlas.
- Documented SWFWMD's 2026-07-07 Appian ERP cutover, continuing WMIS WUP/WCP workflows, legacy ERP search uncertainty, and DEP shared Water Permitting Portal's 2007 start and exempt-project omission.
- Stage 0: complete.
- Stage 1: in progress. PR #117's source-inventory work is already included in main; it is not pending. Remaining work includes source-specific rights decisions, full verification-standard review, research synthesis implementation/evaluation, Python test execution, exact-head CI and measured coverage gaps.
- Stage 2: not started. No source has been approved for collection/publication and no first dated product has passed the release gate.
- Stage 3: not started; depends on Stage 2.

## Research checkpoint — 2026-12-16

- New source discovery documents the SWFWMD Appian ERP cutover and WMIS program split, DEP shared Water Permitting Portal's 2007 coverage start and exemption omission, Pinellas County's surface-water monitoring programs, and retirement of the standalone Pinellas Water Atlas in favor of the Tampa Bay Water Atlas.
- Inventory at PR #117 branch head: 36 matrix rows, 50 source-catalog entries, 62 rights records, 26 authority records. This is discovery inventory, not complete coverage.
- All 36 matrix source rows remain blocked pending operation-specific rights review.
- Stage 0 complete; Stage 1 in progress; Stage 2 not started; Stage 3 not started.
- No data collection, feature download, transformation, public publication or deployment authorized or performed.

## Approved governance and roadmap checkpoint — 2026-12-16

- The approved working decisions are recorded in [approved working governance direction](approved-working-governance-direction.md). They cover independent trust-root governance, controlled signing-key overlap, fail-closed verification, deferred production provisioning, all six connector families as staged priorities, risk-tiered research autonomy, tiered evidence, and an environmental intelligence brief as the first deliverable.
- The main-branch discovery inventory at baseline `0e4e32f` is 36 Florida evidence-matrix rows, 50 authority-source catalog entries, 62 source-rights records, and 26 authorities. These are discovery records, not complete coverage or source-operation approvals.
- PR #118 is a separate, open draft branch proposing expanded connector research and an inventory of 58 matrix rows, 72 catalog entries, 84 rights records, and 27 authorities. Those expanded counts are not merged-main counts. Its branch reports all 58 matrix rows blocked pending operation-specific review; verify exact-head validators and cross-register consistency before accepting that branch inventory.
- PR #133 is a separate, open draft implementing candidate offline complete-history attestation verification. Its exact-head checks were queued at review time; no pass or independent security approval is claimed.
- PR #118 and PR #133 require coordinated review because they touch adjacent trust, connector, source-rights, and roadmap concerns. See [human review and PR readiness](human-review-and-pr-readiness.md) for exact heads, checklists, and unresolved gates.
- Stage 0 remains complete. Stage 1 remains in progress: governance decisions are recorded and review preparation is documented, but implementation acceptance, independent security review, exact-head CI, complete Python regression evidence, and source-specific rights decisions remain open.
- Stage 2 remains not started. The environmental brief is the approved product direction only; no source is thereby approved, and no first product has passed the release gate.
- Stage 3 remains not started and depends on a verified Stage 2 product.
- Production trust-root provisioning, external source collection, public release, merge, and deployment remain outside this approval.
