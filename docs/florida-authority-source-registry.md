# Florida authority and source registry

**Reviewed:** 2026-12-15  
**Status:** Initial inventory; not a complete statewide authority catalog and not a publication approval.

The machine-readable source of truth is [`config/florida-authority-source-registry.json`](../config/florida-authority-source-registry.json). Validate it offline with:

```bash
python scripts/validate_florida_authority_registry.py
python -m unittest discover -s tests -p 'test_florida_authority_registry.py' -v
```

## Scope

The long-term destination remains a mirror of public permits and authorizations across Florida authorities and sectors. The first proving ground is environmental and water-management permitting. This registry currently inventories DEP, all five water management districts, the three local delegation entries listed by DEP, and the USACE Jacksonville District as an initial federal authority candidate. It is a starting inventory, not proof that every authority, portal, program, record type, or historical period has been discovered.

Florida DEP states that ERP responsibilities are divided among DEP district offices, the five WMDs, and delegated local governments according to operating/delegation agreements. The source of authority is therefore program/activity-specific; a county or district boundary alone does not determine which agency issued a particular authorization. See [DEP's ERP coordination page](https://floridadep.gov/water/submerged-lands-environmental-resources-coordination/content/environmental-resource-permitting) and [local delegation register](https://floridadep.gov/water/submerged-lands-environmental-resources-coordination/content/erp-local-program-delegation).

## Initial authority inventory

| Authority | Initial program scope | Current registry assessment |
| --- | --- | --- |
| Florida DEP | ERP, State 404, submerged lands, water quality/wastewater, NPDES stormwater, and phased OSTDS permitting | Public search, EDMS/Nexus, Map Direct, Business Portal/PASS, NPDES permit lists, and OSTDS program systems identified; adapters and record parity not established. |
| NWFWMD | ERP, water use, water resources, flood protection, natural systems | Existing adapter verified against named permit/document-index records; metadata only. |
| SRWMD | Same regional program families | Existing adapter verified against named permit/document-index records; metadata only. |
| SJRWMD | Same regional program families | Existing deep vertical slice; document index metadata verified; document downloads are robots-disallowed. |
| SWFWMD | ERP, WUP, WCP | Official portal says ERP moved to Appian on 2026-07-07 while WUP/WCP remain on WMIS. Existing collector remains fail-closed pending separate source-access verification. |
| SFWMD | ERP, water use and related water-resource programs | Public ArcGIS ERP metadata verified; RegPermitting document/RAI surface remains login-walled in current collector evidence. |
| Broward County | Limited delegated ERP | Delegation is listed by DEP; exact source system, delegated activities and coverage remain to be inventoried. |
| Hillsborough County | Limited delegated ERP | Delegation is listed by DEP; exact source system, delegated activities and coverage remain to be inventoried. |
| Miami-Dade County | Narrow sovereign submerged-lands consent delegation | Not general ERP delegation; exact source system and scope require verification. |
| Florida DOH county health departments | OSTDS permitting and inspections outside counties transferred to DEP (Marion routed to DEP) | County health department records systems vary; county-level source inventory and historical coverage remain incomplete. |
| Florida county and municipal authorities | Local stormwater, drainage, floodplain development, and environmental approvals | Explicit inventory placeholder only; each county/municipality and program still needs enumeration. |
| USACE Jacksonville District | Applicable federal Section 404 / Section 10 regulatory authorizations | Florida jurisdiction is confirmed; permit-search and document systems remain unassessed. |

DEP's delegation register lists Broward ERP (effective 2001-07-19), Miami-Dade submerged-lands delegation (effective 1996-04-05), and Hillsborough ERP (effective 2012-02-09). These entries must not be generalized into county-wide environmental permit authority.

### Additional environmental permit programs

- **NPDES stormwater:** DEP identifies separate permit lists for construction, industrial, Phase I MS4, and Phase II MS4 facilities. MS4 operators include public entities such as counties and municipalities, but the NPDES coverage is issued through DEP's program; do not misclassify permittees as issuing authorities. The lists and their update cadence still require record-level verification. See [Find a Permit](https://floridadep.gov/water/stormwater/content/find-permit) and [MS4 program](https://floridadep.gov/water/stormwater/content/municipal-separate-storm-sewer-systems-ms4).
- **Onsite sewage treatment and disposal (OSTDS):** DEP and DOH describe a phased transfer of permitting and inspection operations. DEP's current FAQ lists the 16 Panhandle counties plus Marion as DEP-managed, although it labels the 17-name list as 16; the Marion County DOH page independently confirms DEP management. The statewide DOH summary still lists only the 16 Panhandle counties. Current routing assigns Marion to DEP while retaining the conflicting count/list wording as a source-quality issue. Historical record migration remains unverified. See [DOH OSTDS program](https://www.floridahealth.gov/licensing-regulations/regulated-facilities/onsite-sewage-septic/), [DEP current permitting FAQ](https://floridadep.gov/water/onsite-sewage/content/onsite-sewage-faq-permitting), [DEP program transfer](https://floridadep.gov/water/onsite-sewage/content/program-transfer), [DEP transition report](https://floridadep.gov/water/onsite-sewage/content/program-update-phase-i-transition), and [Marion County DOH septic page](https://marion.floridahealth.gov/programs-and-services/environmental-public-health/septic-systems/).
- **Volusia proving-ground candidate:** Florida DOH in Volusia County lists OSTDS permitting/inspection services and online permitting/processing, but the existence of a public searchable historical record/document index has not been verified. Treat it as a source-discovery target, not an integrated source. See [Volusia OSTDS information](https://volusia.floridahealth.gov/programs-services/environmental-public-health/ostds-septic-and-sewer-systems/).

## DEP public source surfaces

- [Water Permitting Portal](https://flwaterpermits.com/): DEP says it supports WMD ERP and consumptive-use/water-use permit searches; its displayed data dates back to 2007 and excludes exempt activities.
- [DEP EDMS / Information Portal](https://floridadep.gov/central/central/content/public-records): public records associated with permitted facilities and activities; program/facility search organization and record completeness need to be tested.
- [Map Direct / ERP search guidance](https://floridadep.gov/water/submerged-lands-environmental-resources-coordination/content/finding-erp-permit-dep-internet): DEP describes permit application/project and compliance information with document links.
- [FDEP ERP public ArcGIS feature layer](https://ca.dep.state.fl.us/arcgis/rest/services/External_Services/FDEP_ERP/MapServer/2): the public `Currently Permitted` layer exposes a query interface and metadata fields for permit/application identifiers, project/permittee, status, dates, location, and document links when available. The service description explicitly excludes permit types DE, EE, ME, and FD-07; it is a useful metadata-source candidate, not a complete ERP mirror. Record retrieval, parity, freshness, and operation-specific rights remain unverified.
- [Permit Application Subscription Service (PASS)](https://floridadep.gov/water/submerged-lands-environmental-resources-coordination/content/finding-erp-permit-dep-internet): future application notifications, not a complete historical mirror.

## OSTDS county assignment — reconciled with current agency pages

DEP's current permitting FAQ lists the 16 Panhandle counties plus Marion as DEP-managed, but labels the group as 16 counties while enumerating 17 names. DEP's transition report says Marion came online in July 2025. The statewide DOH summary still lists only the 16 Panhandle counties, while the Marion County DOH page confirms DEP manages Marion permitting. For current authority routing, treat Marion as transferred to DEP and retain the conflicting count/list wording as a documented source-quality issue. The remaining county health departments continue to handle counties not transferred to DEP. This resolves the Marion assignment for current routing; it does not establish the completeness or migration of historical records.

Sources: [DEP current permitting FAQ](https://floridadep.gov/water/onsite-sewage/content/onsite-sewage-faq-permitting), [DEP Phase I transition report](https://floridadep.gov/water/onsite-sewage/content/program-update-phase-i-transition), [DOH statewide summary](https://www.floridahealth.gov/licensing-regulations/regulated-facilities/onsite-sewage-septic/), and [Marion County DOH septic page](https://marion.floridahealth.gov/programs-and-services/environmental-public-health/septic-systems/).

## SJRWMD native source surfaces

- [SJRWMD public Permit Search](https://secure.sjrwmd.com/agws10/sjrprmt/default.aspx?grs=2-1): public search options include ERP, Consumptive Use, and Water Well Construction, with a `DOWNLOAD ALL` control. The portal disclaims suitability for other purposes and directs users to the Bureau of Regulatory Support for further documentation; obtain agency clarification before relying on exports or republishing derived data.
- [SJRWMD ERP public ArcGIS FeatureServer](https://services.arcgis.com/s8wtJX9suxFen6TA/ArcGIS/rest/services/Environmental_Resource_Permit_ERP/FeatureServer): a separate spatial source for ERP applications. Its metadata says applicant-supplied maps can vary in quality and that the FDEP 10/2 subset is refreshed nightly but only includes permits also processed through SJRWMD E-Reg. It is not a complete ERP denominator; record parity and rights remain unverified.

## SJRWMD ERP parity study — source schema and reconciliation design

### What the official interfaces expose

The SJRWMD public Permit Search presents ERP, Consumptive Use Permit, and Water Well Construction search categories, issue-date/status filters, and a "DOWNLOAD ALL" control. Its disclaimer says the District prepares and uses the information for its own purposes and that it may not be suitable for other purposes; further documentation is available from the Bureau of Regulatory Support. Treat the export as an agency-defined dataset requiring clarification, not as a blanket grant for reuse.

The SJRWMD ERP ArcGIS FeatureServer is a separate spatial/application representation. Its layer schema exposes, among other fields:

| Field | Intended comparison role | Current caution |
| --- | --- | --- |
| `CUR_PRMT_ID` | Candidate internal permit identity | Confirm semantics and stability with SJRWMD before relying on it. |
| `OFFCL_PRMT_ID` + `SEQ_NO` | Candidate official permit/sequence identity | Do not assume official permit number alone is unique. |
| `SITE_ID`, `SITE_NM` | Site-level grouping | Site and permit are different entities. |
| `FDEP_ID`, `DTL_APP_NO` | Cross-agency/application matching | Nulls, formatting, and uniqueness require measurement. |
| `PRMT_STAGE`, `PRMT_STTS`, `DISC_PRMT_STTS`, `PRMT_APP_PROC_STTS_CD` | Lifecycle/status reconciliation | Preserve each source field; do not collapse to one status without a documented mapping. |
| `RECV_DT`, `PRMT_DECISION_DT`, `PRMT_EXPIR_DT`, `EDIT_DATE` | Application, decision, expiration, source-edit chronology | Distinguish event date from source edit date. |
| `CMPLNC_STTS`, `RECEIVINGWB`, `IMPAIREDWB`, `PROJ_ACRES` | Compliance and environmental context | These are reported source attributes, not independent findings or causation. |
| geometry | Spatial comparison and environmental overlay | Applicant-supplied project maps can vary in quality; not a surveyed parcel/legal boundary. |

The service metadata reports no attachments. A separate CUP station lookup describes `CUR_PRMT_ID` as an internal foreign-key identity and `OFFCL_PRMT_ID` as non-unique without `SEQ_NO`; that semantics is documented for the CUP station context and must not be silently generalized to ERP without confirmation.

### Cross-district ERP schema discovery

The Suwannee River WMD publishes a separate public ERP FeatureServer from its SDE environment. Its schema contains many field names also present in SJRWMD's ERP layer: `CUR_PRMT_ID`, `OFFCL_PRMT_ID`, `SEQ_NO`, `SITE_ID`, `PRMT_STAGE`, `PRMT_STTS`, `CMPLNC_STTS`, `FDEP_ID`, and `DTL_APP_NO`. This creates a practical cross-district schema-comparison opportunity, but identical field names do not prove identical key semantics, controlled vocabularies, completeness, or shared record identity. Treat each district as its own issuing authority and preserve source-specific values until a field-level crosswalk is verified.

Sources: [SRWMD ERP FeatureServer](https://gis.srwmd.state.fl.us/arcgis/rest/services/RMGIS/RM_Permits_ERP/FeatureServer), [SRWMD layer metadata](https://gis.srwmd.state.fl.us/arcgis/rest/services/RMGIS/RM_Permits_ERP/FeatureServer/layers), [SJRWMD ERP layer metadata](https://services.arcgis.com/s8wtJX9suxFen6TA/ArcGIS/rest/services/Environmental_Resource_Permit_ERP/FeatureServer/0).

### DEP OpenData ERP layers — broader than the FWPP mirror

A second official DEP ArcGIS service, `OpenData/ERP/MapServer`, exposes three materially different layers:

| Layer | Published scope | Why it matters | Known boundary |
| --- | --- | --- | --- |
| 0 — ERP SPGP (2012-present) | ERP/Beaches and Coastal Systems projects eligible for State Programmatic General Permit | Joint state/federal authorization is represented in a statewide spatial layer. | Only SPGP-eligible projects; ineligible/denied projects require separate Corps applications. |
| 1 — ERP issued (2007-present) | DEP PA permits issued for ERP and Beaches and Coastal Systems | A historical issued-permit slice beyond a currently permitted-only view. | Excludes DE, EE, ME, FD-07; does not establish pending, exempt, denied, withdrawn, amendment, compliance or enforcement coverage. |
| 3 — ERP from PA | Statewide PA records filtered to ERP and Beaches and Coastal Systems programs | Application-processing dates/status and location fields can support lifecycle reconciliation. | Program-filtered PA layer; not all DEP programs or all permit lifecycle/document records. |

This materially changes the source plan: compare these three DEP layers with FWPP Pending/Currently Permitted, EDMS/Nexus, and WMD sources as separate representations of different lifecycle stages and scopes. Do not union them naively: overlapping records may represent the same application/project at different lifecycle stages, and SPGP projects may be jointly authorized by DEP and USACE. Preserve source-layer identity and cross-authority relationships.

The PA layer exposes APP_NO, SITE_ID, PROJ_NO, PP_PROJECT_ID, received/begin/due/end dates, inspection status, office/district, county and location fields. The issued-permit layer exposes permit/application IDs, permit status, action dates, and document-link metadata. A versioned field crosswalk is required before matching.

Source: [DEP OpenData ERP MapServer layers](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/layers).

### Reconciliation keys and rules

1. Preserve the native authority, source-system ID, layer/table ID, native object ID, native permit/application IDs, sequence number, site ID, and raw source values.
2. Candidate exact matches: agency + confirmed stable internal permit ID; otherwise agency + official permit ID + sequence number; then cross-agency FDEP ID or detailed application number only where both sides confirm semantics.
3. Candidate fuzzy matches (project/site name, applicant/owner, county, dates, acreage, geometry) are review aids only. They must never silently merge records.
4. Treat a permit, application, project/site, location, document, compliance inspection, enforcement action, and amendment as separate entities connected by explicit relationships.
5. Preserve status fields independently and map them to a derived lifecycle vocabulary only with a versioned mapping table and source-specific tests.
6. Geometry comparison must record CRS, source scale/precision, geometry type, area/overlap, and positional uncertainty. Never interpret overlap alone as identity.
7. Preserve raw source snapshots and retrieval timestamps. Changes in source attributes become dated observations/events, not destructive overwrites.

### Sample and parity protocol (not yet executed)

- Obtain written source-use clarification from SJRWMD for the Permit Search export and ask for the data dictionary, intended fields, update cadence, historical coverage, stable identifiers, and whether a public records request is the correct path for complete files.
- Define a reproducible sample by permit category, lifecycle status, year/issue-date band, county, and record/document availability. Include ERP applications with and without FDEP cross-reference, amendments/sequences, closed/expired permits, and records with compliance/waterbody attributes.
- Record the source-side query/filter, query date/time, pagination/row counts, extraction method, errors, and every omitted/blocked field.
- Compare native search results, ERP FeatureServer rows, existing prmtDocs metadata, and linked public DEP records only where identifiers establish a defensible relationship.
- Report exact-match rate, candidate-match rate, unmatched rows on each side, duplicate-key rate, null rate by field, status disagreement, date disagreement, geometry disagreement, document-link availability, and retrieval success. Denominators must be per source, query, program, and date window.
- Do not claim 1:1 parity from a convenience sample. Publish the sample design, limitations, and confidence statement alongside results.

### DEP lifecycle surfaces are separate

The DEP ERP ArcGIS service publishes both `Pending` (layer 1) and `Currently Permitted` (layer 2). They should be registered and measured separately. The parent service description excludes DE, EE, ME, and FD-07 from the public layers. DEP's public guidance separately describes applications under review, public file links, Water Permitting Portal searches, EDMS/Nexus documents, and PASS notifications. These are distinct discovery/document/notification surfaces, not evidence that one layer is a complete lifecycle mirror.

### Additional DEP ERP lifecycle and jurisdiction layers

A live metadata review of the DEP OpenData ERP MapServer identifies additional layers beyond the SPGP, issued-permit, and PA-application representations already registered:

| Layer | Source role | Validation boundary |
| --- | --- | --- |
| 4 — ERP compliance and enforcement facilities (ERPce) | Statewide subset of DEP's COMET facilities and activities | Not the complete COMET system or a complete enforcement-action register. Facilities are not permits or enforcement events. |
| 5 — ERP conservation easement points | Point coverage of regulatory conservation easements | DEP says to use this with a separate conservation-easement areas layer. Points are not legal easement boundaries or recorded instruments. |
| 6 — ERP site inspection status | Site-level status categories for inspection tracking | Not a complete inspection-event history, inspection reports, compliance determinations, or enforcement register. A status category alone does not prove a violation. |
| 7 — ERP delegation areas for Broward/SFWMD | Delegated-area geography and retained-project exceptions | DEP metadata says boundaries were compiled/published in 2016. Treat as dated jurisdiction context, not a current legal boundary without checking the operative agreement and amendments. |

A second DEP-hosted service, MapDirect Program Support, exposes two additional high-priority representations:

- **PA layer 19:** described as statewide Permit Application Tracking System coverage. This is broader in stated scope than OpenData/ERP layer 3, which is explicitly filtered to ERP and Beaches and Coastal Systems. They are distinct representations; do not treat one as a complete substitute for the other or union them without measured overlap and scope reconciliation. The PA schema includes project/site/party identifiers, application/permit number, program, received/action/issue/expiration/completion dates, party names, company, job title, and report links. The party fields require field-level privacy and rights review before any public rendering.
- **ERP conservation easement areas layer 16:** polygon features in the separate MapDirect Program Support service. This complements the OpenData/ERP points layer, but service lineage and record identity must remain separate until key semantics and parity are measured. Metadata exposes event/site/project references, acreage, record-book/page attributes, county, and geometry; it is not a substitute for recorded instruments or title review.
- **Managed Entities layer 18:** regulated-entity/environmental-interest context, not a permit register. Metadata exposes managed-entity/environmental-interest identifiers, coordinate verification fields, collector/verifier usernames and affiliations, and comments. Treat contributor/verifier fields and comments as privacy-sensitive until reviewed; do not expose them by default.

These MapDirect layers are metadata-observed only. No feature records were fetched. Source operation rights remain unknown, and coverage, freshness, and parity remain unmeasured.

These layers add separate lifecycle and jurisdictional evidence classes. They must not be collapsed into the permit table or used as permit-count denominators. Register and reconcile facilities, sites, applications, permits, easements, inspections, compliance events, enforcement actions, and delegation areas as separate entity types. Preserve source layer ID and metadata date. The four additional layers remain metadata-observed only: no feature records were fetched, no collection or redistribution rights are approved, and coverage/freshness/parity remain unmeasured.

Source: [DEP OpenData ERP MapServer layer metadata](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/layers).

### Environmental intelligence boundaries

Use permit attributes such as receiving/impaired waterbody, acreage, and geometry as source-reported facts. Join them to independently sourced wetlands, hydrography, flood, elevation, water-quality and land-cover datasets only through versioned spatial/temporal joins that retain source vintage, CRS, scale, overlap metric, and uncertainty. A spatial intersection indicates proximity/overlap under the chosen geometry and dataset; it does not prove a permit caused flooding, wetland loss, pollution, or ecological degradation.

## Environmental context catalogs

The registry separately tracks the Florida Geospatial Open Data Portal, DEP Geospatial Open Data, SFWMD GIS/open data, and SWFWMD open data. These are context datasets, not permit authorities. Initial themes are flood protection, elevation, hydrography, wetlands, land cover, water quality, environmental monitoring, and natural systems. Each dataset requires its own steward, item ID, vintage, spatial scale, license/terms, and intended-use review.

Useful official discovery sources:

- [Florida Geospatial Open Data Portal](https://geodata.floridagio.gov/)
- [Florida DEP Geospatial Open Data](https://geodata.dep.state.fl.us/)
- [SFWMD GIS and open data](https://www.sfwmd.gov/science-data/gis)
- [SWFWMD Geospatial Open Data](https://data-swfwmd.opendata.arcgis.com/)

### Priority environmental context datasets

These are contextual evidence layers, not permit authorities and not interchangeable with legal determinations.

| Dataset | Primary use in Observatory | Critical limitation to preserve |
| --- | --- | --- |
| FEMA National Flood Hazard Layer (NFHL) | Effective mapped flood hazard, FIRM panels, LOMRs | Effective regulatory mapping; not a complete model of rainfall/pluvial flooding, future climate, or every local drainage condition. Preserve effective study and LOMR dates. |
| USFWS National Wetlands Inventory (NWI) | Wetland/deepwater habitat screening and landscape context | FWS explicitly says NWI is not the presence, absence, or extent of wetlands regulated by federal, state, Tribal, or local law. Never present it as a jurisdictional delineation. |
| USGS 3D Hydrography Program (3DHP) | Streams, rivers, waterbodies, and elevation-derived hydrography | 3DHP is the current national program; legacy NHD remains available but is no longer maintained. 3DHP elevation-derived services are updated quarterly. Preserve product generation and vintage. |
| DEP Impaired Waters / Verified List / TMDL layers | Waterbody-parameter impairment, monitoring stations, restoration/TMDL context | The Verified List is specifically waters verified impaired and awaiting TMDL; it is not all waters failing standards. The 2024-2026 Final Verified/Delist Lists were adopted October 2, 2026 and announced October 7, 2026. |
| Florida Cooperative Land Cover v4.0 | Natural communities, habitat and land-cover context | Published June 2025; FWC leads ongoing updates. Ecological land-cover classification is not zoning, parcel land use approval, or a permit boundary. |

Join these datasets to permit records using versioned spatial and temporal methods. Store source item/service, layer ID, source vintage/effective date, retrieval date, CRS, scale/resolution, geometry method, overlap metric, and uncertainty. Keep observations distinct from regulatory status and causal claims.

Official sources: [FEMA NFHL](https://www.fema.gov/flood-maps/national-flood-hazard-layer), [USFWS NWI services](https://www.fws.gov/program/national-wetlands-inventory/web-mapping-services), [USGS 3DHP](https://www.usgs.gov/3d-hydrography-program/access-3dhp-data-products), [DEP 2024-2026 assessment lists](https://floridadep.gov/dear/watershed-assessment-section/content/biennial-assessment-2024-2026-final-verified-and-delist), [DEP impaired-waters services](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/IMPAIRED_WATERS/MapServer/layers), [Florida Cooperative Land Cover](https://www.fnai.org/services/coop-land-cover).

## Coverage-state model

Every source system carries independent dimensions:

- **Discovery:** discovered, verified, inventory incomplete, or not assessed.
- **Access:** observed public interface, metadata only, blocked, not tested, or unknown.
- **Integration:** integrated verified, partial, built dark, or not started.
- **Coverage:** partial, unknown, not assessed, or not applicable.
- **Parity:** sample metadata verified, not measured, or not applicable.
- **Documents:** metadata only, blocked, not tested, partial, or not assessed.
- **Freshness:** not measured, unknown, current as of a source date, stale, or not applicable. A successful historical test is not evidence of current freshness.
- **Rights:** independent operation decisions for automated capture, transformation, public display, raw redistribution, and derived redistribution.

The validator intentionally rejects any non-unknown source operation-rights decision in this initial inventory. Record-level/source-item rights must be assessed in the existing `config/source-rights.json` workflow before an operation is enabled. Public-record status and an accessible search portal do not automatically authorize automated capture or redistribution.

## Next work

1. Expand the authority and program inventory from current operating/delegation agreements and the full state/county/municipal authority set.
2. Identify exact portal/API/document systems and data stewards for each authority/program.
3. Reconcile SWFWMD's Appian ERP transition with the existing collector contract without enabling collection until access is verified.
4. Build source-specific record-type and date-range denominators; distinguish application, issued permit, amendment, inspection, compliance, enforcement, and document coverage.
5. Establish a record-level source-parity harness before making any completeness or mirror-fidelity claim.
6. Add local delegated and federal adapters only after their actual public interfaces and source terms are verified.

The registry validator is structural only. It does not contact source systems, prove legal rights, measure live coverage, establish environmental causation, or authorize publication.
