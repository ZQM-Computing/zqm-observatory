# Observatory development resource catalog

**Status:** Research catalog and engineering recommendations; discovery only  
**Reviewed:** 2026-12-15  
**Scope:** Florida environmental/regulatory intelligence, national hydrology and Earth observation, open-ended research, evidence processing, and interoperability  
**Important:** Inclusion here does not approve collection, retention, transformation, joining, display, redistribution, or commercial use. The source-rights register remains authoritative for each source and operation.

## Executive summary

The most useful resources fall into five groups:

1. Florida's state and water-management-district source systems for permits, geospatial context, and local datasets.
2. National hydrology, water-quality, wetlands, coastal, and Earth-observation APIs for independent environmental context.
3. Scholarly metadata and document-processing tools for open-ended research.
4. Geospatial and catalog standards that make source discovery and data exchange interoperable.
5. Research and AI evaluation methods that test evidence support and logical quality, rather than fluency alone.

This is a resource-discovery layer. It does not imply that any source adapter, research engine, or production data pipeline is implemented.

## 1. Florida permitting and geospatial sources

### 1.1 Statewide geospatial discovery

**Florida Geospatial Open Data Portal**  
<https://geodata.floridagio.gov/>

- Central discovery portal for Florida agency and partner geospatial datasets.
- Offers downloadable formats including CSV, KML, Shapefile, GeoJSON, and File Geodatabases.
- Links to datasets from all five water management districts.
- The portal currently lists 2026 Department of Revenue statewide parcel polygon and centroid data, with more than 10.9 million features across Florida's 67 counties.

**Use:** Make this a discovery index and candidate source registry input. Store each dataset's source identity, metadata URL, native service, publisher, vintage, update statement, and rights terms rather than treating the portal itself as the underlying source.

**Parcel privacy warning:** The statewide parcel metadata describes the GIS polygons as joined with real-property-roll Name–Address–Legal data. Do not ingest or publish owner names, mailing/residential addresses, or other natural-person attributes as a default parcel enrichment. Geometry and parcel identifiers still require field-level source, privacy, and purpose review; parcel proximity does not establish ownership, project identity, or environmental impact.

### 1.2 Water management district GIS portals

These district resources are valuable because the Florida permitting and environmental landscape is distributed across state, district, and delegated local authorities.

| District | Verified resource | Useful details and limitations |
| --- | --- | --- |
| St. Johns River (SJRWMD) | [GIS development program](https://www.sjrwmd.com/data/gis/) and [ArcGIS Hub/Open Data](https://data-floridaswater.opendata.arcgis.com/) | The district documents subset queries and Shapefile/KML/File Geodatabase exports. Common vector datasets including CUP and WWCR are available through the Open Data site. Some historical elevation downloads remain separate; much district-funded elevation covers district property rather than all urban areas. The district describes data as dynamic and does not commit to updating all pages/data. |
| Southwest Florida (SWFWMD) | [Geospatial Open Data Portal](https://data-swfwmd.opendata.arcgis.com/) | Its portal specifically points to a Regulatory ZIP download application for permit data and a county ZIP download application for land use/land cover. This is a high-value candidate for comparing a district-provided bulk artifact with record-level permit systems. |
| South Florida (SFWMD) | [GIS and geospatial resources](https://www.sfwmd.gov/science-data/gis) and [Geospatial Open Data Portal](https://geodata.sfwmd.gov/) | Public spatial datasets, web apps, Story Maps, and Quick Maps are linked from the district page. The district says its open-data site is for viewing and downloading publicly available spatial datasets and that sign-in is not required. Check each layer's own vintage and limitations. |
| Northwest Florida (NWFWMD) | [GIS Data Directory](https://nwfwater.com/data-publications/gis-mapping/gis-data-directory/) | The directory links to a public Open Data site and describes data as-is. The directory page says the linked site was updated in September 2020; re-check each dataset's actual metadata and update history rather than treating that page date as the data vintage. |
| Suwannee River (SRWMD) | [GIS Data](https://www.srwmd.org/154/GIS-Data) | Provides district-wide shapefile downloads with metadata documentation. Its page states that data may be in Florida State Plane North, US feet, using HPGN (83/90) or NAD83 depending on dataset. Preserve native CRS and transform explicitly; do not assume every district layer has the same datum. |

**Use:** Build one district adapter contract, then keep five district-specific source profiles. Do not assume the five districts expose the same schema, service protocol, permit classes, update cadence, completeness, or reuse terms. Add a source-coverage matrix with separate states for discovered, metadata-reviewed, rights-reviewed, technically accessible, collected, reconciled, and publishable.

### 1.3 Florida DEP permitting and records

**Finding an ERP Permit on the DEP Internet Site**  
<https://floridadep.gov/water/submerged-lands-environmental-resources-coordination/content/finding-erp-permit-dep-internet>

The DEP page describes several distinct routes:

- Water permitting portal for permit/application searches.
- Map Direct for department-issued permit and verified exemption/self-certification geospatial records.
- Permitting Application (PA) search for applications under review, filtered by DEP office and receipt date.
- Nexus/EDMS for records and document retrieval.
- PASS (Permit Application Subscription Service) for email alerts filtered by permit types and geography (county or radius from a selected point).

**Critical coverage limitation:** DEP states that the water permitting portal's data dates back only to 2007 and excludes projects exempt from permitting requirements. A negative search must not be presented as evidence that there was no historical or exempt activity.

**PASS:** <https://pass.dep.state.fl.us/>  
The described service is a user-configured email notification workflow, not a verified public machine API. Treat it as a potential human-operated monitoring aid until an official automation interface and its terms are documented. Do not automate account access or email collection without a separate authorization and privacy review.

**DEP public records and EDMS**  
<https://floridadep.gov/central/central/content/public-records>

DEP describes EDMS as a public records portal organized by DEP program and facility; searches may require a facility/site name or facility identifier. DEP states that public records may be readily available through its online resources and that staff time and other costs may apply to extensive requests. Its page identifies more than 30 minutes of staff time as extensive use for purposes of potential charges.

**Use:** Preserve the agency's native identifiers and official document route. If records are not discoverable in the portals, use the agency's published public-records process rather than sequential ID guessing or unlinked document enumeration. Record request dates, responses, denials, fees, and known gaps.

### 1.4 Federal regulatory and water-quality resources

**USACE Regulatory and Section 408 Publicly Available Data**  
<https://permits.ops.usace.army.mil/orm-public/>

The USACE public interface exposes multiple categories, including final/pending Individual Permits, NEPA Environmental Assessments/Environmental Impact Statements, approved jurisdictional determinations, Section 408, and other program data. The page reported its content current as of 2026-12-13 during this review.

**USACE Regulatory Request System — Public Notices**  
<https://rrs.usace.army.mil/rrs/public-notices>

Supports public-notice discovery by ORM/DA number, district, keyword, project/applicant, and map/location. A public notice is a stage-specific regulatory artifact, not proof of permit issuance or final project approval. USACE's publicly available records are not a substitute for a complete inventory of all district case systems, authorizations, and historical files.

#### EPA ECHO web services and downloads

- [Web services](https://echo.epa.gov/tools/web-services)
- [Data downloads](https://echo.epa.gov/tools/data-downloads)

ECHO provides query-oriented REST-like services and separate large-volume downloads. Relevant resources include Facility Registry Service, NPDES facility/permit data, Discharge Monitoring Report data, facility spatial association data, compliance screening, noncompliance reports, and enforcement information. Data refresh schedules differ by dataset; the downloads page reports weekly refreshes for recent DMR datasets and less frequent refreshes for older vintages.

**Use:** Use query endpoints for bounded lookups and official bulk downloads for larger scoped analysis. Keep facility, permit, discharge measurement, noncompliance, and enforcement records as distinct concepts. A compliance indicator is not automatically an adjudicated violation or a finding about a nearby project.

#### EPA ATTAINS

- [ATTAINS data access](https://www.epa.gov/waterdata/attains)
- [Public-data access guide (version 2026-05-08)](https://www.epa.gov/system/files/documents/2026-05/attains_how_to_access_web_services_2026-05-08.pdf)
- [How's My Waterway data overview](https://mywaterway.epa.gov/data)

ATTAINS provides state/tribal assessment information, impaired waters, TMDLs, plans, actions, and assessment-unit information through REST-style JSON web services and geospatial services. The 2026 access guide documents an API-key process for public service access; verify current key requirements and limits when an adapter is built. Assessment records reflect agency submissions and assessment cycles; they are not continuous sensor feeds.

**Use:** High-priority evidence for the water-quality and restoration context of the Florida proving ground. Keep assessment unit, use, parameter, assessment cycle, impairment, TMDL, plan, and action semantics intact.

## 2. National hydrology, water, coastal, and Earth-observation sources

### 2.1 USGS Water Data APIs — migration priority

- [USGS Water Data APIs](https://api.waterdata.usgs.gov/)
- [Developer documentation](https://api.water.usgs.gov/docs/)
- [NLDI Core API guide](https://api.water.usgs.gov/docs/nldi/)
- [Water Data API v1 announcement](https://waterdata.usgs.gov/blog/api-v1-release/)
- [WaterServices retirement notice](https://waterdata.usgs.gov/blog/api-waterservices-decom/)
- [Python and R dataRetrieval packages](https://www.usgs.gov/tools/usgs-water-data-apis)

The modernized USGS APIs provide continuous values, daily values, monitoring-location metadata, time-series metadata, hydrologic network services, and water-quality access. Current documentation also describes:

- NLDI network navigation, feature discovery, and basin delineation.
- OGC API – Processes for geoprocessing such as raindrop trace and split catchments.
- Hydrologic Fabric feature and tile services.
- STAC and OGC API access for relevant gridded data.
- Water Quality Portal APIs for publicly available discrete samples from USGS, EPA, and more than 400 other agencies.

**Time-sensitive migration:** USGS announced Water Data API v1 on 2026-09-04. Legacy WaterServices APIs are scheduled for decommissioning in Q1 2027. Inventory and migrate any code that calls waterservices.usgs.gov, the legacy readNWIS() methods, or the legacy Python nwis module. Test the newest dataretrieval packages against the modern API; do not assume an older script is compatible simply because the package name is unchanged.

**NLDI application:** Use network-connected upstream/downstream navigation and basin delineation for candidate hydrologic context. It is not proof of project impact or agency jurisdiction. The current NLDI graph is based on NHDPlusV2; record network version and limitations with every result.

### 2.2 USGS 3D Hydrography Program (3DHP)

- [3DHP data products](https://www.usgs.gov/3d-hydrography-program/access-3dhp-data-products)
- [3DHP program](https://www.usgs.gov/3dhp)
- [2026 downloadable data catalog record](https://data.usgs.gov/datacatalog/data/USGS%3A4e10157a-e4fd-41bf-aff0-6c537d7efbdf)

USGS is transitioning national hydrography products toward elevation-derived 3DHP. Its data-products page describes web services receiving new Elevation-Derived Hydrography content quarterly and an annual downloadable product. Existing services may still contain legacy NHD-derived areas while EDH coverage expands.

**Limitations:** 3DHP is an evolving national hydrographic data product, not a site-specific regulatory determination. The USGS catalog specifically warns that data may not reflect current surface conditions and is not intended for site-specific regulatory determinations.

**Use:** Implement a version-aware hydrography source profile and keep geometry, flow network, source vintage, acquisition lineage, and completeness state. Do not silently mix old NHD/NHDPlus and new 3DHP features as though they were one uniform vintage.

### 2.3 NOAA coastal and land-cover resources

- [NOAA CO-OPS web services](https://www.co-ops.nos.noaa.gov/web_services_info.html)
- [NOAA Digital Coast data catalog](https://coast.noaa.gov/digitalcoast/data/home.html)
- [Data Access Viewer](https://coast.noaa.gov/digitalcoast/tools/dav.html)
- [C-CAP Regional Land Cover](https://coast.noaa.gov/digitalcoast/data/ccapregional.html)
- [C-CAP High-Resolution Land Cover](https://coast.noaa.gov/digitalcoast/data/ccaphighres.html)

CO-OPS APIs offer station observations, predictions, metadata, datums, water levels, and derived products. Digital Coast catalogs elevation, lidar, imagery, land cover, shoreline, coastal water, habitat, and hazard datasets; its Data Access Viewer supports user-defined geographic downloads with selectable formats, projections, and datums.

C-CAP's regional 30 m time series lists data through 2021 and five-year updates. NOAA also provides higher-resolution coastal land-cover products (about 1 m in covered areas), but coverage and vintage vary.

**Use:** Combine coastal water-level/tide observations and elevation/land-cover context only after checking station datum, observation interval, quality flags, sensor gaps, acquisition dates, and dataset vintage. A land-cover product several years old is not a current construction observation.

### 2.4 National Wetlands Inventory

- [NWI data downloads](https://www.fws.gov/program/national-wetlands-inventory/data-download)
- [NWI web mapping services](https://www.fws.gov/program/national-wetlands-inventory/web-mapping-services)

USFWS offers download and OGC-compatible web-map access. Its NWI data pages describe continuing improvement and biannual data updates (May and October).

**Use:** A strong wetlands-context layer and source for discovery/visualization. Preserve map-unit codes and metadata; show the published date and update vintage. NWI is not a jurisdictional wetland delineation, a field determination, or a substitute for agency-specific wetland data.

### 2.5 Copernicus Sentinel STAC

- [Copernicus Data Space STAC API documentation](https://documentation.dataspace.copernicus.eu/APIs/STAC.html)
- [Current STAC endpoint](https://stac.dataspace.copernicus.eu/v1/)
- [Copernicus API overview](https://dataspace.copernicus.eu/analyse/apis)

The documented STAC endpoint is based on STAC 1.1.0 and exposes Sentinel-1, Sentinel-2, Sentinel-3, and other collections. The documentation says the legacy endpoint catalogue.dataspace.copernicus.eu/stac has been deprecated since 2025-11-17. The catalog currently has a limited collection set and may continue to evolve.

**Use:** Query items by AOI/time and collection; store catalog, collection, item, asset, acquisition time, processing baseline, cloud/quality properties, CRS, license, and checksums. Verify asset access and per-asset license before download, processing, retention, or redistribution. Do not treat nominal revisit as proof of usable imagery.

### 2.6 FEMA National Risk Index — aggregated contextual layer

[FEMA National Risk Index technical documentation, 2025 release v1.20](https://www.fema.gov/sites/default/files/documents/fema_national-risk-index_technical-documentation.pdf)

The 2025 documentation describes relative risk measures for 18 hazards at county/county-equivalent and Census tract scales across the United States and territories.

**Use:** Broad comparative hazard context for community briefs and prioritization. It is not parcel-level flood determination, an NFIP/FIRM flood-zone lookup, or a substitute for site-specific hazard analysis. Preserve component definitions and geography; never downscale an aggregated tract/county metric to an individual property as if it were observed at that parcel.

## 3. Scholarly discovery and document processing

### 3.1 Scholarly metadata APIs

**OpenAlex API** — <https://help.openalex.org/api/>

A free-to-start REST API with no key required for basic use. It describes a connected dataset of works, authors, sources, institutions, topics, and related entities. Useful for searching literature, citation context, identifying research communities, and discovering related works.

**Crossref REST API** — <https://www.crossref.org/documentation/retrieve-metadata/rest-api/>

Provides bibliographic metadata deposited by publishers and trusted sources, including identifiers, funding, license metadata, updates, and abstracts where deposited. No signup is required for the public API; Crossref recommends using the polite pool with a mailto parameter.

**Use:** Use OpenAlex and Crossref for discovery and bibliographic metadata, not as evidence that full text is open or licensed for ingestion. Verify DOI/identifier, publication version, retraction/correction status, publisher, access route, and article-level license before full-text retrieval or processing.

### 3.2 Local document extraction

| Tool | Best-fit role | Boundary |
| --- | --- | --- |
| [Docling](https://docling-project.github.io/docling/usage/supported_formats/) | Unified parsing of PDFs, office documents, HTML, spreadsheets, images, and other formats; exports structured text/JSON/Markdown and chunks; supports local execution and OCR integrations. | Layout/table/OCR extraction can be wrong; retain page/bounding-box references and validate extracted values against source pages. |
| [GROBID](https://grobid.readthedocs.io/en/latest/Introduction/) | Scholarly/technical PDFs: structured TEI, paper metadata, sections, references, citation contexts, and coordinates. | Specialized for scientific/technical publications, not a general permit-record parser. Validate reference resolution and extraction. |
| [Apache Tika](https://tika.apache.org/) | Broad document-format detection and metadata/text extraction across PDF, office, and many other formats. | Text extraction is not semantic understanding; OCR is a separate, opt-in capability. |

**Rights/privacy gate:** Parsing a document is still retrieval and processing. Do not treat local execution, ephemeral processing, or later file deletion as a source-rights exemption. Keep applicant-submitted plans, surveys, photos, engineering reports, and other third-party material out of model context unless each required operation has been approved. A restricted source may be linked through its official route without mirroring or extracting it.

## 4. Interoperability and provenance standards

| Standard | Recommended Observatory use |
| --- | --- |
| [STAC 1.1.0](https://www.ogc.org/standards/stac/) | Describe and discover spatiotemporal assets such as satellite scenes, aerial imagery, point clouds, elevation, derived raster products, and other assets. |
| [OGC API – Features](https://www.ogc.org/standards/ogcapi-features/) | Standardized API access to geospatial features; use native CRS metadata and explicit coordinate transformation behavior. |
| [OGC API – Records](https://ogcapi.ogc.org/records/) | Search and browse catalog records describing datasets, services, and related resources. A candidate interface for a future public or internal source catalog once authorization and implementation exist. |
| [GeoParquet 1.1.0](https://geoparquet.org/releases/v1.1.0/) | Columnar analytical exchange for large vector datasets. Preserve geometry encoding, PROJJSON CRS, bounding boxes, and per-file/column metadata. |
| [DCAT-US v3.0 implementation guide](https://resources.data.gov/resources/dcat-us-3-implementation/) | Catalog-level dataset/service discovery metadata. The guide explicitly says DCAT-US is not a replacement for detailed native geospatial metadata; reference ISO 19115/FGDC metadata rather than flattening it. |
| [W3C PROV-O](https://www.w3.org/TR/prov-o/) | Represent provenance relationships among entities, processing activities, and responsible agents. Useful for connecting captured source artifacts, transformations, derived claims, and human review. |

**Architecture recommendation:** Do not introduce another parallel geospatial store solely to adopt these standards. Use the standards at the boundaries of the existing PostGIS, DuckDB Spatial, STAC, file-bundle, and source-registry workflows. Keep canonical native records, normalized records, analytical claims, and published products distinct.

## 5. Research synthesis and evaluation

### 5.1 Research architectures and benchmarks

**OpenScholar — Nature, published 2026-02-04**  
<https://www.nature.com/articles/s41586-025-10072-4>

OpenScholar demonstrates literature retrieval at large scale using a domain-specific paper store, passage retrieval, reranking, citation-aware generation, and iterative retrieval/verification. The associated ScholarQABench comprises expert-written multi-domain research queries and long-form answers.

**Use:** Architecture and evaluation reference for literature-heavy questions. Reuse the staged retrieval, reranking, exact passage citation, and iterative evidence-gap logic. Do not assume Observatory needs a 45-million-paper corpus or that its dataset, models, or licenses are suitable for direct reuse.

**ReportLogic — ACL 2026**  
<https://aclanthology.org/2026.acl-long.384/>

ReportLogic evaluates report-level logical auditability through:

- Macro-Logic: task alignment and a coherent analytical arc.
- Expositional-Logic: necessary context and understandable progression.
- Structural-Logic: explicit claim–support relationships.

The paper warns that superficial features such as verbosity can mislead automated judges.

**Use:** Incorporate a human-review rubric for whether each major conclusion follows from its cited evidence, whether the report addresses the original question, and whether counterevidence/qualifiers appear in the right places.

### 5.2 Component-level RAG evaluation

- [RAGAS metric catalog](https://docs.ragas.io/en/latest/concepts/metrics/available_metrics/)
- [ARES paper (NAACL 2024)](https://aclanthology.org/2024.naacl-long.20/)

RAGAS provides metrics such as context precision/recall, response relevance, and faithfulness. ARES evaluates context relevance, answer faithfulness, and answer relevance, combining model-based judges with a smaller set of human annotations.

**Use:** Adopt these as component-level diagnostic measures, not as standalone acceptance gates. Observatory also needs custom checks for citation-span correctness, source rights, dated coverage, contradictory claims, causal inference, spatial semantics, sensitive-field leakage, and appropriate abstention.

### 5.3 Risk-management reference

[NIST AI RMF Generative AI Profile (NIST AI 600-1)](https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence)

NIST identifies confabulation as a material generative-AI risk, especially in open-ended long-form responses and contexts requiring specialized expertise.

**Use:** Tie future model-assisted research to documented context, provenance, intended use, limitations, validation, human review, and incident/correction processes. Do not allow model-written claims to become source records, agency events, or publication approvals.

## 6. Prioritized development recommendations

### P0 — protect continuity and complete the source inventory

1. Inventory all existing references to legacy USGS WaterServices, waterservices.usgs.gov, legacy Python dataretrieval.nwis, and R readNWIS() code. Plan migration to the modern Water Data API v1 before Q1 2027.
2. Add the five water-management districts as separate authorities/source profiles. Begin by reconciling the already-developed SJRWMD work and examining SWFWMD's regulatory ZIP workflow; keep the other three district interfaces represented with explicit coverage states.
3. Expand the source matrix for DEP PA/Map Direct, EDMS/Nexus, PASS, USACE ORM/RRS, EPA ECHO, and ATTAINS. For each, document which record classes are actually searchable, historical windows, event semantics, access method, pagination, export options, terms, and known exclusions.
4. Keep the source-rights register fail-closed. A portal, API, downloadable file, or public notice is a discovery lead, not automatic authorization.

### P1 — build the environmental evidence foundation

1. Add USGS NLDI basin/network evidence, modern USGS water observations, and Water Quality Portal samples to the candidate source matrix.
2. Add ATTAINS assessments/TMDLs, ECHO/NPDES, NWI, NOAA CO-OPS, NOAA C-CAP/Digital Coast, and 3DHP as separate source families with independent vintage and completeness metadata.
3. Design source-specific reconciliation reports that distinguish source inventory, records observed, update window, missing periods, and inaccessible or exempt record classes.
4. Keep spatial/temporal coincidence separate from verified project relationships and causal impact.

### P1 — strengthen research capability

1. Add OpenAlex and Crossref as scholarly-metadata discovery adapters after rate/terms review.
2. Compare Docling, GROBID, and Tika against a small, rights-cleared test corpus of technical documents; select per-document class rather than installing all three as a runtime stack.
3. Build evaluation fixtures around real failure classes: stale sources, conflicting observations, wrong citations, incomplete coverage, false project matching, causal overclaiming, and correct abstention.
4. Use RAGAS/ARES metrics for retrieval and answer grounding, plus ReportLogic-style human evaluation for report coherence and support logic.

### P1 — align data interoperability

1. Use DCAT-US v3 for catalog-level descriptions where appropriate, referencing full native ISO 19115/FGDC metadata rather than replacing it.
2. Use STAC for imagery/asset discovery and GeoParquet for columnar analytical exchange.
3. Use OGC API – Features/Records as future service contracts only where an actual service is justified and authorized.
4. Map provenance events to PROV-O concepts so source entities, capture/processing activities, and responsible agents can be audited.

### P2 — product and public-awareness applications

- Build watershed briefs that combine permits, upstream/downstream connectivity, rainfall/stream/tide measurements, wetlands, impaired waters, elevation, and dated land-cover/imagery.
- Show maps, native source records, analytical claims, evidence passages, contradictions, and missing source coverage together.
- Publish only separately approved derivative products; keep private research workspaces and source attachments private by default.

## 7. Resource onboarding record

Before adding any resource to the operational source catalog, capture:

- responsible authority/publisher and source owner;
- stable service/catalog URL and native identifiers;
- data dictionary and schema/version;
- access method and authentication requirements;
- publication/observation timestamps and update cadence;
- geography, scale/resolution, CRS, units, and known coverage;
- terms/license, attribution, and operation-specific rights;
- privacy/sensitive data and attachment classes;
- rate limits, request pacing, bulk download rules, and stop conditions;
- test fixtures and record-level comparison method;
- owner/reviewer, review date, approval expiry, and next review trigger.

Unknown values stay unknown. A source remains blocked for operations not expressly approved in the rights register. A successful API call, available download, or passing adapter test does not establish completeness, accuracy, or publication rights.

## 8. Cross-document relationships

- [Open-ended research and evidence synthesis PR #115](https://github.com/ZQM-Computing/zqm-observatory/pull/115) — proposed question planning, evidence ledger, claim support, synthesis, and evaluation contract.
- [Multi-domain regulatory and environmental intelligence architecture](architecture/multi-domain-regulatory-intelligence.md) — canonical graph and source-domain architecture.
- [Florida environmental and water-management proving ground](florida-environmental-water-management-proving-ground.md) — domain-specific questions and milestones.
- [Source rights and provenance contract](source-rights-provenance-contract.md) — authoritative rights/operation control.
- [Florida authority and regulatory model](florida-authority-registry-and-regulatory-model.md) — authority inventory and regulatory semantics.
- [Roadmap](roadmap.md) — stage gates and product sequence.

## Source review notes

This document is a dated research index, not a completeness claim. Resource pages, APIs, terms, and data vintages change. Re-check the underlying source and its current metadata when onboarding or running a collection. The strongest sources in the document are official state, district, federal, standards-body, and publisher documentation; academic papers and open-source project documents are used for design/evaluation references, not as authority for source access rights.
