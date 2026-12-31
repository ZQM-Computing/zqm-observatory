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

The approved first-product direction is one bounded, dated environmental intelligence brief using Volusia County as the initial proving ground. The exact question, watershed/geography, observation window, audience, and source set remain to be defined through product intake. The brief must be aggregated, source-backed, explicit about uncertainty and field-verification gaps, and traceable to its sources, retrieval dates, and methods.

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

## Related documents

- [Scope](scope.md): what the Observatory covers, and where it starts.
- [Methods](methods.md): the verification standard.
- [Florida environmental evidence matrix](../config/florida-environmental-evidence-matrix.json): machine-readable Florida source coverage, exclusions, lineage, rights state, QA status, and next validation; see its [schema](../schemas/florida-environmental-evidence-matrix.schema.json) and [validator](../scripts/validate_florida_environmental_evidence_matrix.py).
- [Development resource catalog](development-resource-catalog.md): dated source, standards, research, and document-processing references; discovery only, not source authorization.
- [Open-ended research and evidence synthesis](open-ended-research-synthesis.md): proposed question-planning, evidence, synthesis, and evaluation contract.
- [Data sources](data-sources.md): the public source categories.

## Checkpoint — 2026-12-16

Baseline: main at `09bf660d` (PR #134, approved governance and fleet
inventory). This checkpoint replaces the earlier same-day checkpoint
sections, which cited a superseded baseline. Counts and statuses below
describe merged main unless a pull request is named; draft-branch work
is not merged progress.

### Stage status

- **Stage 0 — repository and direction:** complete.
- **Stage 1 — documentation and standards:** in progress. The docs
  tree, contributing standard, source-rights register, discovery
  inventory (36 Florida evidence-matrix rows; 50 catalog entries; 62
  rights records; 26 authorities), governance direction, and fleet
  inventory are on main. Implementation has also landed ahead of the
  documentation gate: Permit Intelligence connected to the private
  Observatory API (#114), collector source-authorization revalidation
  (#109), PostGIS schema repair (#110), Permit Intelligence regression
  suite in product-validation CI (#113), and the open-ended research
  synthesis contract (#115). Code on main is not a released product and
  does not close the Stage 1 gate by itself.
- **Stage 2 — first data product:** not started on main. No source is
  approved for collection or publication, no product has passed the
  [first-product release gate](first-product-release-gate.md), the data
  directory holds no product, and DATA-LICENSE correctly does not yet
  exist. Draft PR #135 begins Volusia brief intake and proposes one
  narrow, conditional USGS monitoring-location count-reconciliation
  rights decision; until it merges, that decision is not in effect.
- **Stage 3 — recurring products:** not started; depends on a verified
  Stage 2 product.

### Internal system note

Permit Intelligence also runs as an internal system outside this
repository's release process, with a five-district Florida
permit-history inventory held internally and a public Observatory page
that presents the work as in development. The full internal inventory
is not released and no bulk dataset is published; the public page
serves only a limited static snapshot (dated 2026-12-14, three permit
features in the audited snapshot, per
`docs/service-deployment-inventory.md`), and those snapshot assets
carry `UNDECIDED` licensing. That internal system is evidence of
implementation progress; it is not a Stage 2 product, does not satisfy
the release gate, and grants no source or publication rights.

### Stage 1 gate checklist

- [x] Docs tree, contributing standard, and repository hygiene checks.
- [x] Discovery inventory and source-rights register exist; all matrix
  sources remain blocked pending operation-specific rights decisions.
- [x] Governance direction and preliminary fleet inventory recorded
  (#134); Wally identity/runtime self-audit and approved logical
  binding recorded (#139, #141).
- [ ] Governance activation: registry/tally/history implementation
  exists, but voting is not activated. Remaining: individual
  participant approvals sufficient for quorum, independent security
  review, recovery testing, and a trust-root provisioning decision
  (see [governance activation](governance-activation.md)).
- [ ] Source-specific rights decisions for the first product's exact
  sources and operations (see issue #18; draft PR #135 proposes the
  first narrow decision).
- [ ] Full verification-standard review against [methods](methods.md).
- [ ] Research synthesis implementation and evaluation (draft PR #137
  is the first typed-model slice; synthetic fixtures only).
- [ ] Complete Python regression evidence on an exact head, recorded
  with the run it came from.
- [ ] Independent security review, including the complete-history
  attestation gap (issue #119; draft PR #133) and typed connector
  controls (issue #120; draft PR #118). Both drafts need rebase onto
  current main and coordinated review; neither is mergeable as-is.
  PR #118's expanded inventory counts (58 matrix rows, 72 catalog
  entries, 84 rights records, 27 authorities) are branch-only and are
  not merged-main counts.

### Open work at this checkpoint

- Ready: PR #139 (Wally self-audit record). Dependabot PRs #122–#132
  are based on a superseded main and need rebase and individual review
  for major bumps.
- Draft: #135 Volusia brief intake, #136 estate review findings,
  #137 typed research workspace model, #138 offline local permit
  document analysis. Draft test and CI claims are recorded in each PR
  body and are not independently verified by this checkpoint.
- Issues: #119 (P0 signed release history), #120 (typed connectors),
  #91 (Permit Intelligence integration planning), #18 (Volusia GIS
  reuse terms).

Production trust-root provisioning, external source collection beyond
an approved operation-specific decision, public data release, and
deployment remain outside this checkpoint's approval.
