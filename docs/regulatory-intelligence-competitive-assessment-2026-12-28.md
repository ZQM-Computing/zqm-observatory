# Regulatory Intelligence Competitive Assessment

**Assessment date:** 2026-12-28  
**Baseline:** main at dafa64f068b042f0bcb44439a9ea2de5ec1dfb9b  
**Scope:** ZQM Observatory's Florida permit-history, environmental intelligence, source-governance, and geospatial evidence capabilities.

This is a desk-based competitive and architecture assessment using the repository and publicly available vendor/agency material. It is not a live deployment test, legal opinion, customer interview, or validation of vendor performance claims. Vendor descriptions are self-published unless otherwise noted.

## Executive assessment

Observatory should not compete as another public permit map, permit application portal, or permit-compliance calendar. Those categories already have capable agency and commercial offerings.

The stronger product category is **independent, source-traceable regulatory activity intelligence**: a longitudinal evidence layer that reconciles public agency records, detects changes, preserves source versions, and connects those changes to geography and environmental context.

This positioning is narrower than all-purpose regulatory intelligence and more defensible than a generic AI permitting assistant.

## 1. Competitor and substitute landscape

| Category / product | Published capabilities | Competitive implication |
|---|---|---|
| Florida Water Permitting Portal / FWPP | Public permit search, map search, permit details and document links across participating water-management districts and DEP records | Direct substitute for basic permit discovery; Observatory must add history, reconciliation, and contextual analysis |
| FDEP ERP public GIS services | Published feature services for ERP locations, pending/currently permitted records, and issued ERP records | Direct authoritative source and distribution channel; use it as evidence, not a product to duplicate |
| District e-permitting portals | District-specific application/status search and permit information | District systems remain authoritative for their own records and operational status |
| Accela | Government permitting, licensing, inspections, and workflow software | Agency workflow platform; not a neutral cross-agency historical evidence layer |
| Clariti / Permitix | Government permitting modernization and cross-agency workflow coordination | Strong competition if Observatory expands into agency workflow or application processing |
| Permica | Federal permitting regulatory intelligence, regulatory change monitoring, project exposure, precedent mapping, and filing readiness | Closest conceptual competitor to a future federal regulatory-intelligence offering |
| Dakota Software | Environmental permit management, obligation extraction, permit repositories, regulatory tracking, and audit workflows | Competes in regulated-operator compliance management, not public-source discovery |
| Intelex / Evotix / Lupl | Centralized permits, obligations, reporting, renewals, monitoring, and compliance workflows | Established substitutes for facility/operator permit compliance; do not pursue this crowded workflow category first |
| QGIS / ArcGIS | General GIS, spatial querying, mapping, and geoprocessing | Baseline tools used by customers; Observatory must deliver maintained data, history, evidence, and workflow rather than another map UI |

### Public source realities

- FDEP's ERP layer describes records from the DEP Permit Application Tracking System, with exclusions for specified permit types and FD-07. Public-facing fields include application/permit number, project name, permittee, issue date, and document links when available.
- The statewide FDEP ERP open-data layer is described as issued ERP permits from 2007 to present. It is not a complete representation of every environmental authorization or every historical application state.
- FDEP's coastal permitting page documents map search by address, project, and permit number and a free Permit Application Subscription Service (PASS) that sends notifications for selected application types and geographic areas.
- SWFWMD's public service documentation states that one e-permitting map service is available only from 6 a.m. to 10 p.m. daily and that public use must not hinder agency service performance.
- The SRWMD ERP page provides permit status lookup through its interactive map, application number, or owner name.

### Consequence

An Observatory source record must carry explicit scope metadata: agency, district, source endpoint, layer, filter, record identifier, ordering field, field map, retrieval time, source-reported count, rights/terms status, and known exclusions. A source name such as Florida ERP is not sufficient evidence of complete statewide coverage.

## 2. Product differentiation

| Capability | Existing substitutes | Observatory's defensible target |
|---|---|---|
| Search by permit number/name/location | Agency portals, GIS services | Unified discovery while linking users back to authoritative sources |
| Current permit map | Agency GIS, ArcGIS, QGIS | Avoid competing on map rendering alone |
| Cross-agency normalization | Fragmented agency systems; some emerging government platforms | Canonical source/agency/permit/record/event model with explicit unresolved identity |
| Historical record changes | Agency-specific histories and document systems vary | Immutable source-record versions, change events, capture-run lineage, and confidence |
| Regulatory correspondence / RAI tracking | Agency document portals, manual consultant tracking | Metadata-only document index where permitted; explicit access and extraction limits |
| Environmental context | General GIS and environmental data portals | Spatially link regulatory activity to flood, wetland, habitat, water, land-use, and infrastructure evidence with dated sources |
| Source coverage and freshness | Often opaque to end users | Publish observed counts, last successful retrieval, source scope, completeness, gaps, and failure history |
| Claims and reports | Consultant reports and dashboards | Every material claim linked to source record/version and spatial/time evidence |
| Notifications | PASS and vendor subscriptions | Cross-source change notifications with deduplication, provenance, and user-defined areas of interest |

The core moat is not a language model or a dashboard. It is a maintained, testable evidence graph with reliable source history and honest coverage semantics.

## 3. Product boundary and positioning

**Recommended positioning:** Independent environmental and permitting activity intelligence, built from traceable public records and geospatial evidence.

Initial customer jobs to test:

1. Identify newly received or changed environmental permit activity within a defined area.
2. Understand the history of a permit/project across agency sources.
3. Detect likely project overlap or proximity to flood, wetland, habitat, water-resource, and infrastructure constraints.
4. Prepare a sourced monitoring brief for a consultant, local government, land-use analyst, or infrastructure planner.
5. Explain what is known, what changed, and what remains unavailable.

Do not claim complete statewide or all-agency coverage unless every source and exclusion is measured; that absence means a permit expired, was revoked, or was terminated; that point geometry is the project boundary or full impact area; that spatial overlap proves ownership, jurisdiction, permit applicability, or legal encumbrance; that document-index metadata means the underlying document was retrieved or read; or that a model-generated classification is an agency determination or legal conclusion.

## 4. Architecture and codebase implications

The current domain model—Authority → Source → Case → Record → Event—fits this market opportunity, but evidence semantics should be more explicit.

### Recommended additions

**A. Capture-run lineage on every version**

Each immutable record version should point to the collection run that observed it, including run ID, source scope hash, retrieval time, source-reported count, and completion status. This answers which exact collection produced a version without relying on timestamps or inferred ordering.

**B. Distinguish source observation from inferred event**

Store raw observations separately from derived events. A status field changing from pending to issued is a source-observed change; “permit was issued” is a normalized interpretation. Retain raw before/after values and the mapping-rule version.

**C. Make identity resolution explicit**

Cross-agency matches should have match method, evidence, confidence, reviewer state, and reversibility. Permit number alone is not globally unique. Applicant/project-name similarity or proximity should never silently merge records.

**D. Track source availability and coverage as first-class records**

A source's operational state should be distinct from its record inventory. Store robots decision, endpoint health, request limits, last successful run, count, count drift, pagination semantics, and known exclusions. An inaccessible source is unavailable, not zero records.

**E. Preserve document access boundaries**

A metadata-only document index must remain distinct from a retrieved document. Record access method, robots decision, URL, HTTP status, content hash if actually downloaded, and why no document bytes exist. Do not retry or bypass robots restrictions.

**F. Make spatial evidence temporally qualified**

Each geometry should have source, capture time, effective date if known, geometry role (point, parcel, boundary, generalized footprint), CRS, positional limitations, and relationship type. Proximity is not jurisdiction; intersection is not legal applicability.

**G. Claims should be reproducible**

A published claim should bind to record IDs, version IDs, event IDs, spatial layer versions, analytical method/version, thresholds, and report build. Corrections should supersede, not overwrite, prior claims.

## 5. Highest-priority engineering backlog

### P0 — Evidence integrity

1. Finish PR #148 record-version history and PR #149 safe tombstone reconciliation only after exact-head validation.
2. Add explicit collection-run foreign-key lineage to every record-version row.
3. Make document-index processing atomic per permit/sequence: a failed row must not leave partial document rows while the queue reports failure.
4. Add tests for source count drift, malformed responses, duplicate IDs, interrupted pages, retry idempotency, and lifecycle-event ordering.
5. Separate complete source scan, record reconciled, and source freshness acceptable as distinct statuses.

### P1 — Coverage and identity

1. Create a source registry contract with scope, rights, operating limits, exclusions, and verification date.
2. Add an explicit unavailable source state distinct from empty, failed, and complete.
3. Implement cross-agency candidate matching as reviewable suggestions, not automatic merges.
4. Add per-source completeness and freshness scoring with explainable components.
5. Track field-level mapping versions and source schema drift.

### P2 — Environmental intelligence

1. Build one Volusia-area environmental activity brief using real, rights-reviewed source data.
2. Link records to dated flood, wetland, water-resource, habitat, and land-use context.
3. Add event timelines and map overlays with explicit geometry roles.
4. Add RAI/document-index coverage and source-access disclaimers to the brief.
5. Validate a sample of generated claims against primary records and independent reviewer judgment.

### P3 — Productization

1. Provide an analyst workflow for saved areas, monitored sources, change review, and export.
2. Publish a coverage page that exposes source limits and freshness.
3. Add configurable notifications only after source change detection and deduplication are validated.
4. Keep public access and optional identity consistent with the current open-access direction.
5. Keep integration with Utility Master artifact-based and optional.

## 6. Research references

- [Permica — federal permitting regulatory intelligence](https://permica.ai/)
- [Permica — risk model and project exposure](https://permica.ai/risk-model)
- [Permitix — federal permitting platform](https://permitix.ai/)
- [Accela — government permitting and licensing](https://www.accela.com/)
- [Dakota Software — environmental permit management](https://dakotasoft.com/permit-management-software/)
- [Intelex — permit management](https://www.intelex.com/products/applications/permits-management-software/)
- [Evotix — environmental permit management](https://www.evotix.com/solutions/esg-and-sustainability/environmental-permit-management)
- [Lupl — environmental permit management](https://www.lupl.com/solutions/environmental-permit-management/)
- [FDEP — Environmental Resource Permits (2007-present)](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/1)
- [FDEP — public ERP service metadata](https://ca.dep.state.fl.us/arcgis/rest/services/External_Services/FDEP_ERP/MapServer)
- [FDEP — BIPP permits and PASS notifications](https://floridadep.gov/rcp/beaches-inlets-ports/content/bipp-permits-jcps-and-erps)
- [SWFWMD — e-permitting ERP service](https://www25.swfwmd.state.fl.us/arcgis11/rest/services/prjFLPermitPortal/EPermitERP/MapServer)
- [SRWMD — Environmental Resource Permit](https://www.srwmd.org/91/Environmental-Resource-Permit)

## 7. Limitations and decision

This assessment is based on public vendor and agency descriptions, not hands-on trials or customer references. Product capabilities, pricing, coverage, and service availability may differ from marketing descriptions and can change. No vendor has been benchmarked head-to-head. Agency service metadata describes published data and endpoint terms, not a guarantee of completeness or uninterrupted access.

**Decision:** keep Observatory focused on independent public-record history, provenance, source coverage, and environmental context. Treat agency portals as authoritative source interfaces, commercial compliance products as adjacent workflow systems, and federal permitting-intelligence platforms as the closest strategic competitors.
