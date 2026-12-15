# Permit collection and live-reference architecture

## Objective

Extend the Florida environmental and water-management proving ground from a PA crosswalk into a source-faithful, lifecycle-aware permit intelligence system. The first deliverable is a reliable live-reference and provenance layer; document-byte mirroring and automated acquisition remain disabled until each operation is authorized.

## Collection model

Keep these entities distinct:

- **Application**: submission, application number, received date, program, status and source.
- **Project / site / location**: agency-native project and site identifiers, names, geometry and location evidence. Do not treat a project polygon or applicant-supplied point as a legal parcel boundary.
- **Permit / authorization**: issued instrument, permit number, type, status, effective/issue/expiration dates, issuing authority and program.
- **Document**: agency document ID, title/type/date, source portal, official URL, access classification, content fingerprint only when byte access is authorized, and retrieval state.
- **Lifecycle event**: amendment, renewal, transfer, modification, extension, denial, withdrawal, expiration, suspension or termination. Events append to history; they do not overwrite the prior state.
- **Inspection / compliance / enforcement**: inspection, finding, corrective action, compliance status and enforcement action remain separate records linked to the relevant project/site/permit only when the source supports the relationship.
- **Exemption / self-certification / delegation**: represent independently from issued permits.

Store three layers separately: (1) immutable source observation and native identifiers, (2) normalized entity/event representation, and (3) derived intelligence or analyst interpretation. Every derived claim points back to one or more source observations.

## Live-reference contract

A live reference is an agency-resolving pointer, not a copied page pretending to be current. Each reference should carry:

- authority and source-system ID;
- source collection/layer ID where applicable;
- native record identifiers exactly as supplied;
- official portal/service URL and a typed link strategy;
- last checked timestamp, source-reported update timestamp if available, and reference health;
- retrieval mode (portal navigation, metadata lookup, authorized API request);
- access classification and per-operation rights state;
- source metadata fingerprint and observed schema version;
- explicit limitations and unresolved identity links.

Reference health values: `unverified`, `reachable`, `record_resolved`, `stale`, `not_found`, `blocked`, `source_error`, `retired`. A successful HTTP response alone does not mean the specific record was resolved. Never synthesize a detail URL from an identifier unless the source documents that URL pattern. When only a portal landing page is known, label it as a portal search reference and pass native identifiers as user-visible search terms; do not claim deep-link resolution.

## Florida DEP environmental/water proving ground

Treat these source slices as separate collections:

| Source | Record role | Current handling |
|---|---|---|
| DEP External Services FDEP_ERP layers 1 and 2 | Pending and currently permitted ERP | Official live reference; no bulk capture enabled |
| DEP OpenData ERP layers 0–7 | SPGP, issued, historic, PA, compliance/enforcement facilities, easements, inspection status and delegation areas | Separate adapters/contracts per layer; never union blindly |
| DEP MapDirect Program Support layer 19 | Statewide PA tracking | Candidate crosswalk input; no record acquisition authorized |
| DEP EDMS / OCULUS | Public records/document discovery by program and facility/site | Portal reference only; no document-byte mirror authorized |
| SJRWMD ERP FeatureServer | District ERP spatial reference | Metadata/reference only pending source-use review |
| SWFWMD WMIS | Consumptive-use permit search | Portal reference only; no documented API assumed |

The DEP ERP service description excludes DE, EE, ME and FD-07. The OpenData service has materially different record slices and date ranges. SPGP may represent joint DEP/USACE authorization. Do not infer that a missing row in one service means no authorization exists.

DEP public-records guidance describes EDMS as organized by program and facility/site and identifies the Information Portal as a search route by facility, site, address or document type. It does not document an unrestricted bulk-document API. Preserve the official portal URL and native lookup keys; do not scrape or bulk-download documents on the strength of public discoverability alone.

## Collection pipeline

1. **Discover**: refresh source metadata and authority/source inventory. Record source URL, owner, service/layer, fields, pagination limits, query capabilities, attachments, declared update cadence and terms.
2. **Preflight**: require a source-specific rights decision for automated capture, transformation, public display, raw redistribution and derived redistribution. Fail closed if any required operation is unknown or denied.
3. **Acquire**: only an approved adapter may query. Record exact query/filter digest, request window, page tokens/offsets, page count, returned count, errors, retry history, source metadata fingerprint and retrieval time. Respect rate limits and source terms.
4. **Validate completeness**: compare advertised count where available, pages requested/received, transfer-limit flags, IDs, duplicate counts, null rates and extraction window. A manifest supplied by the collector is evidence of what the collector did, not independent proof of agency-side completeness.
5. **Preserve**: store the raw authorized source observation in restricted immutable storage; hash it; never put raw exports, private manifests or credentials in Git or public CI artifacts.
6. **Normalize**: map to typed entities without dropping source fields or native IDs. Unknown values remain unknown; preserve original date strings and timezone semantics alongside normalized dates.
7. **Reconcile**: exact, documented identifier mappings may create verified links. Candidate overlaps, name/address/geometry similarity and fuzzy matches remain review-only. Do not use personal names, phone, email or address as cross-system identity keys.
8. **Resolve references**: verify portal/service reachability and record resolution independently. Retain official links when a deep link cannot be verified.
9. **Publish**: generate public views only after access, display and redistribution gates pass. Separate public, internal, customer and project data. Do not expose restricted documents or sensitive personal details.
10. **Monitor**: compare source metadata and approved record observations; append change events; surface stale, unavailable, changed-schema and unresolved-source states.

## Operational controls

- Default all source operations to unknown and all acquisition switches to false.
- No adapter may perform network I/O unless its source contract is explicitly enabled by an approved policy.
- Keep source registry metadata, live-reference resolver, authorized collector, normalization, reconciliation and publication as separate modules.
- Per-source circuit breaker, bounded retries, rate limiting, timeout, user-agent identification and request audit log.
- Idempotent ingestion keyed by source system + native record ID + source version/observation time; do not overwrite history.
- No silent record deletion: source disappearance becomes a tombstone/availability observation pending confirmation.
- Distinguish source update time, retrieval time, normalization time and publication time.
- Record source coverage denominators only when the authority defines a measurable universe; registry counts are not coverage.
- Provide record-level provenance, source links, uncertainty, conflict and missing-document states in the adaptive workspace.

## Acceptance tests before live collection

1. Schema validates separate entity types and append-only lifecycle events.
2. Every displayed fact has a source observation or is explicitly marked analyst-derived.
3. Unknown/denied rights block acquisition and publication.
4. A portal-only source never claims document download or record-level resolution.
5. Pagination interruption, transfer-limit flag, stale metadata, schema drift and partial response all fail completeness checks.
6. Candidate joins cannot become verified links without an explicit mapping rule and review evidence.
7. Source disappearance never hard-deletes a prior record.
8. Public response excludes restricted document bytes and unapproved personal data.
9. CI uses synthetic fixtures only and makes zero network requests.

## Evidence and source references

- DEP public records / EDMS description: https://floridadep.gov/central/central/content/public-records
- DEP guidance for locating ERP permits and PA/Map Direct/EDMS: https://floridadep.gov/water/submerged-lands-environmental-resources-coordination/content/finding-erp-permit-dep-internet
- DEP External Services ERP MapServer: https://ca.dep.state.fl.us/arcgis/rest/services/External_Services/FDEP_ERP/MapServer
- DEP OpenData ERP MapServer: https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer
- DEP MapDirect PA layer 19: https://ca.dep.state.fl.us/arcgis/rest/services/Map_Direct/Program_Support/MapServer/19
- SJRWMD ERP FeatureServer: https://services.arcgis.com/s8wtJX9suxFen6TA/ArcGIS/rest/services/Environmental_Resource_Permit_ERP/FeatureServer/0
- SWFWMD WMIS WUP search: https://www18.swfwmd.state.fl.us/Search/Search/SearchWupSimple.aspx

This document and catalog are design/metadata artifacts. They do not authorize acquisition, automated monitoring, document copying, public display or redistribution. No live permit records are embedded.
