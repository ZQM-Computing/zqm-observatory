# Florida Permit Intelligence: environmental and water-management proving ground

**Decision date:** 2026-12-15  
**Status:** approved product direction; implementation and publication remain subject to repository, source-access, privacy, QA, and release gates.  
**Parent product:** ZQM Observatory. Permit Intelligence is a shared Observatory capability, not a separate application.

## 1. Scope decision

The long-term Florida Permit Mirror covers public permits and authorizations issued or maintained by all relevant local, county, regional, special-district, state, tribal, and federal authorities operating in Florida, across sectors.

The first proving ground is deliberately narrower: **environmental and water-management permitting and the public evidence needed to understand its relationship to flooding and environmental change.** This is the first domain to stabilize, validate, and demonstrate; it does not narrow the statewide product commitment.

The initial implementation should reuse the existing five Florida water-management-district adapters and extend the source registry to Florida DEP and applicable delegated/local programs. A source is not considered integrated merely because its portal is listed: each system needs observed access, record-level provenance, measured coverage, source parity, and operation-specific publication decisions.

## 2. Initial regulatory source scope

Prioritize these record families, preserving each issuer's native identifiers and status vocabulary:

1. **Environmental Resource Permits (ERP):** surface-water management, stormwater systems, construction-related runoff, dredge/fill, wetlands, and other surface-water alterations.
2. **Consumptive / Water Use Permits:** groundwater and surface-water withdrawals, quantities, permitted uses, duration, conditions, renewals, and compliance records where public.
3. **Well Construction Permits:** well locations, construction records, status, and related public documents.
4. **State 404 and related wetland / surface-water authorizations:** retain the issuing authority and federal/state program relationship explicitly.
5. **Water-quality and wastewater authorizations:** relevant DEP permits, certifications, facility records, monitoring and compliance documents where public.
6. **Local and delegated environmental approvals:** stormwater/drainage, floodplain development, wetlands, septic/environmental health, land alteration, and related approvals where the authority has jurisdiction.

For each source, inventory applications, issued permits, amendments, renewals, transfers, denials, withdrawals, expirations, inspections, compliance/enforcement records, notices, supporting documents, and event history where the source makes them available. Do not imply that all categories exist in every portal.

### Initial authority sequence

- Florida's five water management districts: NWFWMD, SRWMD, SJRWMD, SFWMD, and SWFWMD.
- Florida DEP programs and shared permitting/document systems.
- Delegated and local authorities that issue or maintain relevant environmental, drainage, stormwater, floodplain, septic, and land-development records.
- Federal and other authorities are included in the statewide destination; add them after the Florida state/local pilot has a repeatable authority and adapter contract.

Use the existing SJRWMD work as the first deep vertical slice because it has the most developed collector evidence. Keep the other four districts in the pilot matrix from the beginning so differences in portals, access, record models, and completeness are visible rather than hidden.

## 3. Environmental and flood-awareness context

Permit records must be connected to dated, sourced spatial and environmental context. Start with these themes:

- **Flooding and drainage:** mapped flood hazard, elevation, rainfall and hydrologic observations, watershed boundaries, drainage infrastructure, stormwater systems, and relevant flood-protection projects.
- **Wetlands and surface waters:** wetlands, watersheds, lakes, rivers, estuaries, springs, coastal and submerged resources, and mapped project footprints.
- **Water quality:** impaired waters, monitoring observations, assessment units, TMDLs, Basin Management Action Plans, restoration projects, and documented pollutant indicators.
- **Water quantity:** permitted withdrawals, aquifer and groundwater context, well records, recharge areas, and water-management constraints.
- **Land and habitat change:** land cover, conservation lands, ecological resources, and dated imagery/change evidence where reliable.
- **Cumulative context:** multiple permits, applications, projects, and changes within a watershed, sub-basin, coastal area, or other defined geography.

Candidate authoritative spatial/data catalogs include the Florida Geospatial Open Data Portal, Florida DEP geospatial and Watershed Information Network resources, and each water management district's GIS/open-data services. Record the publisher, dataset version, observation date, scale/resolution, intended use, limitations, and license/terms for every layer. A map overlay is contextual evidence, not proof that a permit caused flooding, pollution, habitat loss, or another outcome.

## 4. Public-awareness experience

The first public-facing use case should let a resident, journalist, researcher, community organization, or professional ask:

- What environmental or water-management permits are proposed, active, changed, or recently decided in this area?
- Which watersheds, wetlands, surface waters, flood-prone areas, or monitored water bodies intersect or are near the project?
- What does the permit actually authorize, and what conditions, agency requests, responses, inspections, or compliance records are documented?
- What changed since the last source check?
- Which relevant authorities or source records have not yet been checked?
- What can the evidence support, and what remains unknown?

Compose the answer as a shared workspace: map, permit/application records, source documents, timeline, environmental layers, relationships, change history, and a reproducible evidence-backed briefing. Users can refine geography, time range, permit type, source set, and display panels. Avoid separate disconnected apps for each environmental topic.

Public explainers should make primary records easier to find and understand without turning the Observatory into an advocacy engine. Present source facts, derived analysis, uncertainty, and user interpretation as distinct layers. Do not assign an opaque environmental-harm or flood-risk score in the first proving ground.

## 5. Evidence and analysis rules

- Preserve the original agency record and native fields separately from normalized records and Observatory-derived claims.
- Every record/document needs a stable source identity, canonical source URL, native identifier, retrieval time, source modification time when supplied, retrieval outcome, hash where bytes are lawfully retained, and explicit completeness state.
- Every derived claim must cite the exact supporting record/document and fields, describe the method/version, and carry confidence and review status.
- Distinguish spatial intersection, proximity, temporal association, and demonstrated causal relationship. Never present one as another.
- Show contradictory evidence and source differences; do not silently reconcile or overwrite them.
- Distinguish “no records found” from “source not checked,” “inaccessible,” “metadata-only,” “stale,” “partial,” and “not digitized.”
- Keep public agency records, Observatory analysis, customer uploads, internal collection data, and field observations in separate data classes and permission boundaries.
- Field observations are independent evidence with observer, time, method, location accuracy, and review state; they are not official agency inspections.
- Apply access, robots, authentication, exemptions, privacy, terms, and operation-specific rights independently to capture, transformation, display, raw redistribution, and derived redistribution. When an original document cannot be mirrored, show its metadata and official source route where appropriate.

## 6. Proving-ground milestones and acceptance criteria

### P0 — source and authority inventory

- Register the five WMDs, DEP programs, and first delegated/local authorities.
- Inventory source systems, permit programs, record types, public interfaces, access methods, robots/authentication constraints, source terms, and known historical windows.
- Establish a source coverage matrix with explicit unknown and blocked states.

**Exit:** every pilot source has an owner, system identity, access assessment, intended collection operations, and documented limitations.

### P1 — canonical records and provenance

- Implement or verify canonical authority, program, source-system, permit/application, event, document, geometry, and collection-run relationships.
- Preserve native IDs and original values; keep normalized fields and derived claims separate.
- Validate record/document provenance and source-specific access decisions.

**Exit:** synthetic and approved pilot fixtures pass schema, provenance, identity, completeness, and fail-closed rights checks.

### P2 — one live vertical slice

- Start with a bounded SJRWMD ERP/CUP record set and its public index metadata; expand to documents only when the exact path and operation are permitted.
- Compare record IDs, status, dates, document indexes, and source fields against the official source at a recorded time.
- Add one dated watershed/flood/wetland/water-quality context package with source metadata and limitations.

**Exit:** reproducible source-to-Observatory parity report, source health/run evidence, explicit coverage denominator, and no unsupported publication claims.

### P3 — five-district and DEP expansion

- Extend the same adapter and evidence contracts across all five WMDs and selected DEP systems.
- Treat portal differences and access limitations as first-class source states.
- Add delegated/local sources after the state/district workflow is repeatable.

**Exit:** per-authority, program, record-type, date-window, and document-level coverage reporting; no district-wide completeness claims without measured denominators.

### P4 — public-awareness workspace

- Compose map, source records, documents, timelines, environmental context, change history, and evidence-backed briefing in one adaptive workspace.
- Add public browsing without mandatory identity; require identity only for saved workspaces, alerts, collaboration, and commercial features.
- Publish only reviewed projections after the release gates pass.

**Exit:** desktop/mobile acceptance, provenance visibility, accessible explanations, correction path, privacy/source-rights review, reproducible build, artifact parity, rollback evidence, and explicit release approval.

## 7. Measures of progress

Report measurable coverage, not vanity totals:

- Authorities and programs inventoried / in scope.
- Source systems assessed / verified / blocked / not yet checked.
- Permit classes and date ranges represented.
- Source records discovered, successfully retrieved, changed, and reconciled.
- Documents indexed, accessible, retrieved, and eligible for public display or redistribution.
- Record-level and document-level parity rates with denominators and retrieval timestamps.
- Freshness, successful-run rate, error classes, and unmonitored periods.
- Geometry availability and spatial-context dataset dates/resolution.
- Open gaps, conflicts, exemptions, and human-review backlog.

A successful test suite or one live permit proves only the tested path. It does not establish statewide completeness, legal rights, or environmental causation.

## 8. Official starting references

- Florida DEP — finding ERP permits and public application/document search: <https://floridadep.gov/water/submerged-lands-environmental-resources-coordination/content/finding-erp-permit-dep-internet>
- Florida DEP — Environmental Resource Permitting program and jurisdictional coordination: <https://floridadep.gov/water/submerged-lands-environmental-resources-coordination/content/environmental-resource-permitting>
- Florida DEP — public records and EDMS / Information Portal: <https://floridadep.gov/central/central/content/public-records>
- Florida Geospatial Open Data Portal: <https://geodata.floridagio.gov/>
- Florida DEP Watershed Services Program / water-quality GIS and WIN: <https://floridadep.gov/dear/watershed-services-program>
- South Florida WMD — permit programs and RegPermitting: <https://sfwmd.gov/doing-business-with-us/permits>
- Southwest Florida WMD — ePermitting and ERP/WUP/WCP program information: <https://www.swfwmd.state.fl.us/permits>

These references are starting points, not proof that a given endpoint permits automated collection or redistribution. Re-verify source behavior and terms before enabling each adapter or publication operation.
