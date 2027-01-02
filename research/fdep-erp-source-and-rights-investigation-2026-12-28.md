# FDEP ERP source and rights investigation

**Research date:** 2026-12-28  
**Scope:** DEP OpenData ERP MapServer child layers 0–7; DEP/FWPP ERP publication service; Map Direct / PA discovery; source-rights register and source-specific QA readiness.  
**Method:** public documentation and service metadata only. No feature query, object-ID enumeration, attachment access, bulk download, authenticated session, or live record collection was performed.

## Executive finding

The DEP OpenData ERP MapServer is an eight-layer service, not a homogeneous permit table. Its child layers represent different legal and operational objects: eligible SPGP projects, a current published permit layer, historic multipoint sites, PA application records, a compliance/enforcement facilities subset, conservation-easement event points, inspection workflow status, and a Broward delegation boundary representation.

These objects must not be collapsed into a single permit lifecycle or treated as a complete statewide permit universe. The current source-rights register correctly blocks the layer 1 and layer 3 records, but it does not yet contain distinct rights records for layers 0, 2, 4, 5, 6, and 7 or the separate conservation-easement Areas companion. That is a rights-register granularity gap, not permission to reuse another layer's approval.

**No DEP record-level collection or publication is authorized.** All source-specific rights decisions remain BLOCKED_PENDING_REVIEW.

## 1. Official service inventory

Service root: <https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer>

The service root enumerates child layer IDs 0–7 and advertises JSON, GeoJSON and PBF query formats, a maximum record count of 1,000, and a service spatial reference reported as WKID 102967 / latest WKID 6439. Those are interface facts, not evidence of collection permission or completeness.

| Layer | Record class and geometry | Key metadata / semantics | QA disposition |
| --- | --- | --- | --- |
| 0 | SPGP-eligible ERP / Beaches projects; Point | Statewide PA subset eligible for State Programmatic General Permit. DEP and USACE statuses are separate (DEP_SPGP_STATUS, COE_SPGP_STATUS). Denied/ineligible SPGP projects require separate Corps applications. | Separate profile required. Preserve two agencies' statuses; do not infer federal authorization from DEP status. |
| 1 | Published ERP / Beaches permits, 2007+; Point | Display field PERMIT_ID; fields include APPLICATION_ID, PERMIT_STATUS, AGENCY_ACTION, AGENCY_ACTION_DATE, DEFINED_STATUS, project/applicant/location fields and document link. Description excludes permit types DE, EE, ME and FD-07. Renderer also exposes Issued and Pending status combinations, so do not treat the label “issued permits” as proof every feature is issued. | Metadata-only profile added. Identifier uniqueness, status domains, completeness, and date coverage remain unverified. |
| 2 | Historic ERP records; Multipoint | Legacy fields include PATS_DATA_ID, applicant, agent, project, application type/subtype, STATUS_DATE, coordinate components, address, phone and OBJECTID. Multipoint is not a project boundary. | Separate historic profile required. Do not treat OBJECTID or PATS_DATA_ID as a stable business key until verified. Privacy review required before any record handling. |
| 3 | ERP and Beaches PA application records; Point | Statewide PA program subset for PROGRAM ERP or BS. Fields include APP_NO, SITE_ID, project/site/applicant/company, permit type/subtype, PROGRAM, received date, agency action and county/office. | Separate application profile required. APP_NO is a candidate natural key, not verified unique. Do not mix applications with issued permits. |
| 4 | ERP Compliance & Enforcement facilities subset; Point | Official metadata identifies a State 404 Program subset of COMET, limited to M4/S4 program codes. Fields include site ID, ownership type, name/user, timestamp, address, county, coordinates, waterbody/basin, appraisal, determination date, details and related attributes. | Block profile pending source-version reconciliation and privacy review. Treat enforcement/compliance as a distinct facility/activity model, not permit lifecycle states. |
| 5 | ERP regulatory conservation-easement event points; Point | EVENTKEY, FEATKEY, SITE_ID, PROJ_NO, ENTRYDATE, ENTRYUSER, ENTRYMETH, REC_DATE, BOOKNO, PAGENO, acreage and county fields. DEP explicitly says use with ERP Conservation Easements (Areas). Its item information states the layer is not comprehensive, excludes proprietary easements, has no established percentage of the total, and is not appropriate for legal/cadastral use. | Companion discovered as Map Direct Program_Support layer 16. Still blocked: point layer is explicitly a tiny, non-comprehensive subset; do not use as the easement universe. |
| 6 | ERP site inspection workflow status; Point | Status values are Overdue, Due (next 14 days), Pending (after next 14 days), Completed (last six months). Fields include application number, received/begin/due/end dates, processor user ID, site ID, site address, county and office. | Separate workflow profile required. Do not map Overdue to violation, noncompliance, or enforcement action. Processor user ID and address require minimization review. |
| 7 | ERP delegation area representation; Polygon | Description identifies Broward County delegation under SFWMD/DEP agreement, retained DEP/SFWMD areas and exceptions. Metadata says boundaries were compiled/published in 2016; copyright attribution is SFWMD Geospatial Services. Fields include GLOBALID, PERMIT_AGE, NOTE, SHAPE.LEN, SHAPE.AREA. | Separate jurisdiction-reference profile required. Geometry must be checked topologically and against the operative agreement; 2016 vintage is not a current legal determination. |

Official metadata references:

- Root and all child layer list: <https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer>
- Layer 0: <https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/0>
- Layer 1: <https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/1>
- Layer 2: <https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/2>
- Layer 3: <https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/3>
- Layer 4: <https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/4>
- Layer 5: <https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/5>
- Layer 6: <https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/6>
- Layer 7: <https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/7>

## 2. Cross-layer interpretation risks

### 2.1 The current published layer is not the whole ERP universe

The layer 1 description expressly excludes DE, EE, ME and FD-07. The FWPP publication also has a 2007 start and omits exempt projects. A missing feature therefore cannot support “no permit”, “no activity”, or “no environmental review” conclusions.

The DEP layer is one producer's published subset. It is not a complete roll-up of all five WMDs, local delegated programs, exempt/self-certification pathways, historic files, or federal USACE actions.

### 2.2 PA applications are not issued permits

Layer 3 contains PA program records for ERP and Beaches and Coastal Systems. Its application number, program, action and date semantics must remain distinct from layer 1's permit number and publication/status fields. A single project may have multiple applications, modifications, permits, sites or actions. Do not deduplicate by project name or site name.

### 2.3 SPGP is a joint-program subset

Layer 0 includes only projects eligible for SPGP. DEP and Corps status fields represent separate authorities. Projects denied or ineligible for SPGP require a separate Corps application. A project may therefore have DEP ERP evidence without a corresponding SPGP authorization, and vice versa across distinct program stages.

### 2.4 Inspection scheduling is not enforcement

Layer 6's four categories describe inspection scheduling/completion windows. “Overdue” is not proof of a violation. A completed inspection is not proof of compliance. An inspection record should be modelled as a dated workflow event linked to a site/application, not as a permit status or enforcement case.

### 2.5 Easement point events are not legal boundaries

Layer 5 is explicitly a point layer intended to be used with an Areas companion. It carries event/feature keys and recording references. Do not use point geometry as an easement boundary, calculate protected area from it, or imply the Areas companion has been found or cleared.

### 2.6 Delegation is effective-dated legal authority

Layer 7 is a Broward-focused delegation representation with a 2016 publication vintage. The current DEP operating-agreements index lists a Broward County ERP Delegation Agreement effective 2001-05-22. The layer description references a 1998 agreement. The available 2001 agreement identifies excluded special districts, drainage districts, water control districts, community development districts, the Everglades Buffer Strip, Water Conservation Areas and Seminole Tribe lands, and it separately describes authority retained by DEP/SFWMD.

This is a version/authority reconciliation issue. The map should not be used to route permits or state jurisdiction as current law until the agreement, amendments, effective dates, exhibits and current district/local arrangements have been checked. The layer is not a statewide delegation map.

### 2.7 Conservation easement coverage is explicitly non-comprehensive

DEP's layer 5 item information is unusually explicit: no percentage of all permitted easements has been established; the layer is not comprehensive; it excludes proprietary easements created by the same program; it is not appropriate for legal/cadastral purposes; and it contains only a tiny portion of Florida conservation easements. This is stronger than a generic warning. The layer must never be used as a denominator, statewide easement inventory, parcel-protection clearance check, or proof that an easement does not exist.

The Areas companion has now been located in a different service: Map Direct / Program_Support, layer 16, “ERP Conservation Easements (areas)” (Polygon). It exposes EVENTKEY, FEATKEY, SITE_ID, PROJ_NO, recorded-book/page attributes, and area/length fields. It is a distinct source endpoint and service item, so it requires its own rights record and separate lineage. Finding the companion does not remove the points layer's explicit completeness limitation.

Companion endpoint: <https://ca.dep.state.fl.us/arcgis/rest/services/Map_Direct/Program_Support/MapServer/16>

### 2.8 Compliance/enforcement metadata carries explicit quality warnings

The State 404 Program Compliance Facilities metadata describes a COMET subset for State 404 facilities/activities and says the layer was limited to M4/S4 program codes. It documents a daily pull from the regulatory database, but also states that the data are work in progress and may contain missing features, overlaps, erroneous feature statuses, and attribute errors. The metadata's displayed date is not the data refresh timestamp. Therefore “daily” is a documented process claim, not independently verified freshness, and this layer needs completeness, status, duplicate, and geometry QA before analytical use.

Its fields include site ID, ownership type, name, username, timestamp, address, county, coordinates, waterbody/basin, appraisal, method, determination date, and details. Username, address and details require privacy/minimization review.

Metadata: <https://www.arcgis.com/sharing/rest/content/items/ba68352ac4924bf480e73eb2f3148344/info/metadata/metadata.xml?format=default&output=html>

## 3. Separate DEP/FWPP/PA discovery surfaces

The following should remain separate source systems in the Observatory:

1. **DEP OpenData ERP MapServer** — eight thematic child layers, described above.
2. **DEP ERP layer shared into Florida Water Permitting Portal** — DEP describes this as a public-facing layer shared with the WMD portal; SJRWMD maintains FWPP and DEP provides updates. It excludes DE, EE, ME and FD-07. DEP says FWPP history begins in 2007 and exempt projects are omitted.
3. **DEP PA / Map Direct** — application and permit discovery, including current DEP review and verified exemption/self-certification pathways where exposed. This is not equivalent to the published FWPP layer.
4. **DEP Nexus / EDMS** — document/file repository reached from permit and Map Direct records. Document availability, attachment rights and protected information need a separate review.
5. **PASS notifications** — notifications are not a permit record system or evidence of a complete permit history.
6. **WMD source systems** — independently authoritative district datasets must retain their own identifiers, update cadence, rights and program scope. Do not count a shared FWPP copy and its source WMD record as two independent permits.

DEP's official discovery guidance: <https://floridadep.gov/water/submerged-lands-environmental-resources-coordination/content/finding-erp-permit-dep-internet>

## 4. Rights-register audit

The authoritative register is config/source-rights.json; its policy states unknown permission is not permission, null means not established, and false means not granted for the intended use.

Existing relevant entries:

- fdep-open-data-erp-issued-permits-layer — layer 1; BLOCKED_PENDING_REVIEW; terms URL/evidence absent; all intended-use permissions null; legal review not performed.
- fdep-open-data-erp-pa-layer — layer 3; same blocked/null state.
- fdep-mapdirect-pa-statewide-layer — Map Direct layer 19; blocked, metadata review only.
- fdep-erp-permit-search and fdep-gis-open-data — discovery-level records, not blanket rights for every child layer.

Missing layer-specific rights entries:

- Layer 0 SPGP (includes a distinct USACE program relationship).
- Layer 2 historic ERP multipoint.
- Layer 4 COMET-derived compliance/enforcement subset.
- Layer 5 easement event points and the now-identified Map Direct Program_Support layer 16 Areas companion.
- Layer 6 inspection workflow status.
- Layer 7 Broward delegation boundary, including SFWMD attribution and agreement evidence.

The parent MapServer record must not be interpreted as permission for all child layers. Each record class should receive its own rights review, especially where the publisher, rights holder, sensitivity, document links or intended use differs. The easement Areas companion is a different MapServer and requires its own rights record; it is not covered by the layer 5 entry.

### Terms and public-record distinction

DEP's published GIS disclaimer describes the data as a public service, disclaims accuracy/fitness warranties and allocates responsibility to users. The ArcGIS item information for layer 1 has a blank licenseInfo field. Neither a disclaimer nor an empty license field grants a redistribution license or commercial reuse right.

Florida public-record availability under Chapter 119 is a separate question from copyright, licensing, privacy exemptions, bulk capture, retention, attachment mirroring and commercial redistribution. The rights register correctly keeps those decisions separate.

Evidence:

- DEP GIS data disclaimer: <https://ca.dep.state.fl.us/AGO/AGOImages/OpenDataSite/FDEP%20Data%20Disclaimer.pdf>
- DEP public-record requests guidance: <https://floridadep.gov/south/sd-outreach/content/public-record-requests>
- DEP operating agreements index: <https://floridadep.gov/ogc/ogc/content/operating-agreements>
- Broward County ERP Delegation Agreement: <https://floridadep.gov/sites/default/files/BrowardCoDeleg_0.pdf>

## 5. Source-specific QA profile added

config/source-data-quality/fdep-erp-layer-1.metadata-profile.json records only facts supported by the current published layer metadata:

- Expected property names from the published layer schema.
- Point geometry type.
- AGENCY_ACTION_DATE as a date-typed source field.
- No declared unique business identifier, value domain, geographic extent, temporal coverage window or cadence.

The profile intentionally leaves identifier_fields and required_properties empty. Although PERMIT_ID is the display field, uniqueness and non-null guarantees have not been tested. The layer's service/output CRS is not CRS84; no geographic extent is encoded into the CRS84-only assessor profile. A GeoJSON export must be explicitly transformed/verified as CRS84 before this profile is used.

This is a metadata conformance profile, not a validated record profile. It must not be run against live records until collection is authorized. The profile does not imply any right to capture, retain, transform or publish the source.

## 6. QA readiness by layer

| Layer | Metadata profile possible now? | Record-level QA blocked by |
| --- | --- | --- |
| 0 SPGP | Partial structural profile possible after full field inventory | Separate agency status domains, unique key, privacy, and USACE rights |
| 1 2007+ published layer | Yes; metadata-only profile added | Rights, actual uniqueness/null rates, full status semantics, completeness and update lag |
| 2 Historic | Partial structural profile after complete field/CRS review | Key semantics, legacy coordinate datum handling, privacy, temporal meaning |
| 3 PA applications | Partial structural profile after full field inventory | Application identity, repeated application/site relations, status/action domains, rights |
| 4 Compliance/enforcement | Partial structural profile possible | State 404/M4/S4 subset semantics, COMET lineage, work-in-progress error caveats, sensitive fields and rights |
| 5 Easement points | Partial structural profile possible | Explicitly non-comprehensive; proprietary easements excluded; event-to-area relation, legal recording identity, privacy and rights |
| 6 Inspection status | Partial structural profile possible | Workflow date semantics, status cadence, processor ID minimization, non-violation semantics, rights |
| 7 Delegation polygons | Partial structural profile possible | Operative agreement and amendments, jurisdiction exceptions, geometry topology, rights |

## 7. Research priorities

1. Add six missing child-layer rights records and a separate blocked record for the now-identified Map Direct Program_Support layer 16 Areas companion.
2. Obtain full metadata, native CRS/sourceSpatialReference and coded-value domains for layers 0, 2, 4, 5, 6 and 7.
3. Reconcile Broward layer 7 against the 2001 agreement, subsequent amendments and the current DEP operating-agreements index; confirm whether the 2016 geometry is still operationally authoritative.
4. Obtain a steward response defining rights for automated capture, internal retention, transformation/spatial joins, public display, raw/derived redistribution, commercial use and attachments.
5. After explicit rights authorization only, validate object-ID paging/count reconciliation, identifier uniqueness, null rates, schema drift and refresh lag using bounded, documented captures.
6. Keep completeness denominators specific to each record class and include known exclusions. Do not use layer 1 as the denominator for all ERP activity.

## Source references

- [DEP OpenData ERP root](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer)
- [DEP published ERP 2007+ layer and schema](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/1)
- [DEP SPGP layer](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/0)
- [DEP historic ERP layer](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/2)
- [DEP PA ERP layer](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/3)
- [DEP compliance/enforcement layer](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/4)
- [DEP easement event points](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/5)
- [DEP inspection status layer](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/6)
- [DEP Broward delegation layer](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/7)
