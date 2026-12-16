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

## Current stage tracking — 2026-12-15

- **Stage 0 — repository and direction:** complete as documented.
- **Stage 1 — documentation and standards:** in progress. The source inventory and evidence matrix are expanding, but the verification standard, source-rights reviews, and research contract implementation/evaluation gates are not all complete. PR #116 has merged; exact-head Product validation and Prose workflows completed successfully. The documentation gate still requires review of the complete verification standard, source-rights decisions, research contract implementation/evaluation, and execution evidence for the Python regression suite.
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

## Research and roadmap checkpoint — 2026-12-15

- PR #116 merged to main. Exact-head Product validation and Prose workflows succeeded. This confirms those CI workflows only; it does not establish that the Python test suite was executed or that source access is authorized.
- Current discovery inventory as of 2026-12-16: 36 Florida matrix rows, 50 source-catalog entries, 62 rights records, 26 authority records. The DEP district-office jurisdiction reference records the 2026-11-01 boundary change; Pinellas is assigned to Southwest District and Volusia to Central District. All matrix sources remain blocked pending operation-specific rights review.
- Added Pinellas County as a distinct local authority, with separate Accela public permit/records, Enterprise GIS, water-quality dashboard and watershed evidence sources. Added USF Water Institute as the presenter/operator authority for the multi-provider Tampa Bay Water Atlas.
- Documented SWFWMD's 2026-07-07 Appian ERP cutover, continuing WMIS WUP/WCP workflows, legacy ERP search uncertainty, and DEP shared Water Permitting Portal's 2007 start and exempt-project omission.
- Stage 0: complete.
- Stage 1: in progress. PR #117 extends the catalog and matrix but remains unmerged. Remaining work includes source-specific rights decisions, full verification-standard review, research synthesis implementation/evaluation, Python test execution, exact-head CI and measured coverage gaps.
- Stage 2: not started. No source has been approved for collection/publication and no first dated product has passed the release gate.
- Stage 3: not started; depends on Stage 2.

## Research checkpoint — 2026-12-16

- New source discovery documents the SWFWMD Appian ERP cutover and WMIS program split, DEP shared Water Permitting Portal's 2007 coverage start and exemption omission, Pinellas County's surface-water monitoring programs, and retirement of the standalone Pinellas Water Atlas in favor of the Tampa Bay Water Atlas.
- Inventory at PR #117 branch head: 36 matrix rows, 50 source-catalog entries, 62 rights records, 26 authority records. This is discovery inventory, not complete coverage.
- All 36 matrix source rows remain blocked pending operation-specific rights review.
- Stage 0 complete; Stage 1 in progress; Stage 2 not started; Stage 3 not started.
- No data collection, feature download, transformation, public publication or deployment authorized or performed.


### P0 cryptographic trust implementation candidate — 2026-12-16

- PR #133 adds an offline complete-history verifier and makes checkpoint creation/acceptance depend on it. The verifier applies an out-of-band trusted-attester registry, key fingerprint, issuer/type/history scope, validity/revocation checks, signature verification, manifest verification and evidence artifact verification to every history entry.
- The checkpoint key is required to be distinct from all release-attestation keys. Existing version-1 canonical JSON signatures are preserved.
- Synthetic adversarial tests cover untrusted/revoked/expired keys, path/symlink/tampering, malformed registry data, multi-entry history and checkpoint key-role reuse. Exact-head CI remains pending; no Python test pass is claimed.
- PR #133 remains draft/open/unmerged. No production trust roots, keys, checkpoint or external anchoring service are provisioned.
- PR #118 external-resource inventory remains a separate draft. Its latest inspected head records 58 Florida matrix rows, 72 catalog entries, 84 rights records and 27 authorities; all 58 matrix rows remain blocked. These are inventory counts, not completeness measures.


### Exact-head checkpoint — 2026-12-15

- PR #133 current head: c1811ddfdd6e06e38ffd7ff2db3cf31a11691a9b. Product validation run 49720817968 and Prose run 49720817873 are queued. No test or CI pass is claimed.
- PR #118 current inspected head: c3ed53e0560fd87d66a9d7022690cf8d59bf7a8a. Product validation run 49720653462 and Prose run 49720653423 are queued.
- Both branches are draft/open/unmerged and synchronized with main at their last comparison. No production key, checkpoint, source query, external transparency submission, merge or deployment has occurred.



### P0 crypto review — standards and residual boundary update (2026-12-15)

- NIST IR 8547 (October 2026) explicitly includes EdDSA among quantum-vulnerable signature families: generally deprecated after 2030 and disallowed under NIST standards/guidelines after 2035. Federal high-value/high-impact systems have earlier signature migration deadline 2031-12-31. These federal milestones are planning references, not a direct Observatory compliance mandate.
- Ed25519 v1 remains a historical verification profile. New-signature migration should be planned before the 2030 deprecation boundary; ML-DSA (FIPS 204) and SLH-DSA (FIPS 205) are the leading evaluation candidates. Stateful LMS/XMSS require stricter one-time-key state management.
- SCITT RFC 9943 is a published architecture; SCRAPI reference API draft-11 remains an Internet-Draft in RFC Editor final review, not a final API standard. No provider-specific adapter should be committed to as stable yet.
- Checkpoint creation/acceptance invoke complete-history verification. Residual path-based checkpoint/key/state reads and state-lock race/reparse-point protections remain pre-production hardening items.
- PR #133 head: 0a114c8b2dedfd765b482f9432b8aeb5400feafc (73 ahead, 0 behind). Exact-head Product validation run 49721648350 and Prose run 49721648424 are queued; no pass claimed.




### Current verified execution checkpoint — 2026-12-15

- PR #133 head: 9a3df9ffd129e435909a103aba31e8eb31fc889a; open/draft/unmerged; 73 commits ahead and 0 behind its base; GitHub reports mergeable.
- No workflow runs were returned for this exact head. Earlier queued workflow runs belong to earlier commits and do not validate it.
- Implementation files are present: complete-history verifier, checkpoint issuer/acceptor integration, trusted-attester schema and focused tests. Tests have not been executed in this environment; do not infer pass status from file presence.
- Remaining P0 gates: full Python suite and exact-head CI; independent review of registry/key filesystem permissions and trust bootstrap; checkpoint/key/state no-follow and reparse-point hardening; state rollback/restore exercise; independent anchor and key custody; human security sign-off.
- PR #118 remains separate and unmerged. No production trust roots, keys, checkpoints, public transparency receipts or deployments.

