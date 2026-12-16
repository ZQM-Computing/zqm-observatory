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
- Provides a documented [Portal Search API](https://geodata.floridagio.gov/api/search/definition/) with catalog, collections, queryables, items, related/connected records, and aggregation routes. The published OpenAPI document exposes text query, bounding-box filtering, CQL-style filter expressions, and paginated item requests (maximum limit 100; start index begins at 1). The optional openData filter is described as selecting items shared to the Open Data group.
- The portal currently lists 2026 Department of Revenue statewide parcel polygon and centroid data, with more than 10.9 million features across Florida's 67 counties.

**Use:** Make this a discovery index and candidate source registry input. Store each dataset's source identity, metadata URL, native service, publisher, vintage, update statement, and rights terms rather than treating the portal itself as the underlying source. For scalable discovery, first query the portal's catalog/collections and record queryables, then resolve each result to its authoritative item and native service; do not treat an item listing, Open Data group membership, or search filter as proof of a redistribution license or a stable record API.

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

**Operational hydrology sources now verified for two districts:**

- **SJRWMD hydrologic program:** [Hydrologic conditions and data search](https://www.sjrwmd.com/data/hydrologic/). The district reports nearly 1,300 surface-water, groundwater, and precipitation stations plus approximately 200 additional partner-operated sites, with more than 14 million measurements processed annually. Its newer public search platform supports near-real-time conditions and hourly station updates. The district warns that observations are aggregated from multiple contributing agencies. Preserve the actual measurement provider, station owner/operator, validation status, and original source rather than attributing every observation to SJRWMD. This is a particularly relevant observation network for east-central Florida, but station count is not a completeness measure for any watershed.
- **SWFWMD Environmental Data Portal (EDP):** [EDP](https://www.swfwmd.state.fl.us/resources/data-maps/environmental-data-portal) offers advanced metadata retrieval, multi-station time-series retrieval, discrete water-quality retrieval, and a URL generator for reproducible queries. [Hydrologic Data](https://www.swfwmd.state.fl.us/resources/data-maps/hydrologic-data) identifies EDP as the district's official database for groundwater/surface-water levels, flows, water quality, rainfall, wind, temperature, station locations, and well construction details. Treat generated URLs and downloadable query results as source-specific interfaces; record query parameters, station/time-series identifiers, and retrieval timestamps.
- **SFWMD DBHYDRO Insights:** [DBHYDRO](https://www.sfwmd.gov/science-data/dbhydro) contains historical and current surface-water, groundwater, meteorological, hydrogeological, and water-quality information across the district's 16-county region. DBHYDRO Insights replaced the legacy DBHYDRO Browser in 2025 and provides map-driven discovery, downloadable tables/graphs, and provisional water-quality values. Keep provisional and quality-reviewed values distinguishable; do not treat the retired browser as the current interface.

**Implementation note:** A district portal's public UI, an official download, a documented API, and a web map service are different access methods. Do not reverse-engineer undocumented browser calls merely because a public UI can display the data. Prefer published API/user-guide contracts and request permission where the interface or terms are unclear.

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

**DEP ERP GIS service — additional record classes and query constraints**  
[OpenData/ERP MapServer](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer)

The public service describes separate layers for ERP standard/general permits (2007 onward), historic ERPs, State Programmatic General Permits (2012 onward), ERP permitting applications (ERPpa), and compliance/enforcement (ERPce). It supports JSON, GeoJSON, and PBF query formats and advertises a maximum of 1,000 records per response. The service's native spatial reference is WKID 102967 (Florida DEP Albers / meters). Do not assume the service's listed layer families have identical attributes, time coverage, or geometry semantics. Inspect every layer's fields, object-ID support, definition query, spatial reference, last-edit metadata, and pagination behavior before writing an adapter. Do not silently transform native coordinates or infer legal project boundaries from display geometry.

DEP's Water Permitting Portal also states that it excludes projects exempt from permitting requirements and dates only to 2007. Map Direct may expose verified exemptions/self-certifications and PA records beyond what the shared portal shows. Therefore, do not use one portal as a universal permit inventory; record system, permit class, issuing authority, lifecycle stage, and known exclusion for every result.

**Additional FWPP feature-layer exclusion:** DEP's [ERP feature service](https://ca.dep.state.fl.us/arcgis/rest/services/External_Services/FDEP_ERP/MapServer) states that its public portal layer contains ERP permit types from the DEP PA system **minus DE, EE, ME, and FD-07 types**. It also has a 1,000-record maximum and WKID 102967. This is a second, independent coverage exclusion beyond the portal's 2007 start date and omission of exempt projects. Treat the FWPP feature service as a display/search subset, not a complete export of DEP PA. Preserve the service's own layer ID and excluded permit-type list in source metadata.

**SPGP is not Florida's assumed State 404 Program:** the ERP MapServer's SPGP layer describes State Programmatic General Permit-eligible activities and records DEP/Corps status separately. Its description says only eligible activities are represented; activities denied or not eligible for SPGP require a separate USACE application. Do not conflate this layer or its SPGP label with the State 404 Program under Chapter 62-331, F.A.C.

**Storage Tank and Petroleum Contamination / Cleanup Monitoring (STCM)**  
[DEP Storage Tank and Petroleum Contamination/Cleanup page](https://floridadep.gov/waste/permitting-compliance-assistance/content/storage-tank-and-petroleum-contaminationcleanup)

DEP publishes facility/tank searches, discharge and cleanup status reports, county/district spreadsheets, and public-record routes. The page warns that the older Compliance & Enforcement Activity Summary should be used only for periods before 2006-06-30 because tracking transitioned to the FIRST application; older results are explicitly incomplete for part of FY 2005/2006. It also states that certain facility information was removed from public reports and must be requested through the records process. Some spreadsheets are periodically refreshed by staff rather than on a guaranteed schedule.

**Use:** Add STCM as a distinct contaminated-site / petroleum-release source family, not as an ERP permit layer. Join facility and discharge/task tables only on their documented facility and discharge IDs. Preserve cleanup status, discharge ID, program, reporting vintage, and the source's own status codes. Do not infer that a facility with a tank is contaminated, that a reported discharge is a confirmed plume, or that a cleanup status establishes current exposure. Do not attempt to reconstruct information DEP intentionally removed from public reports.

### 1.4 Federal regulatory and water-quality resources

**USACE Regulatory and Section 408 Publicly Available Data**  
<https://permits.ops.usace.army.mil/orm-public/>

The USACE public interface exposes multiple categories, including final/pending Individual Permits, NEPA Environmental Assessments/Environmental Impact Statements, approved jurisdictional determinations, Section 408, and other program data. The page reported its content current as of 2026-12-13 during this review. The public site also separates final and pending individual permits, emergency permits, NEPA reviews, approved jurisdictional determinations (AJDs), Section 408 permissions, and certain Deepwater Horizon and funding-agreement records. The site describes pending individual permits as applications determined federally complete but not yet authorized. NEPA records distinguish EAs from EISs and include milestone dates; AJD records include a project location and basis documents/maps. The interface is a JavaScript application; a documented, stable public API or bulk export was not established in this review.

**USACE Regulatory Request System — Public Notices**  
<https://rrs.usace.army.mil/rrs/public-notices>

Supports public-notice discovery by ORM/DA number, district, keyword, project/applicant, and map/location. A public notice is a stage-specific regulatory artifact, not proof of permit issuance or final project approval. USACE's publicly available records are not a substitute for a complete inventory of all district case systems, authorizations, and historical files. Model DA number, district, permit instrument, action/status, federal-completeness state, notice/publication dates, NEPA review type/milestones, AJD basis, and document availability as separate attributes. A pending federally complete application is not an authorization; an AJD is not a permit; a public notice is not a final decision. Do not scrape the interactive site or infer undocumented data endpoints. Use official RRS public notices and district contact/public-records processes for records not exposed in the public interface.

#### EPA ECHO web services and downloads

- [Web services](https://echo.epa.gov/tools/web-services)
- [Data downloads](https://echo.epa.gov/tools/data-downloads)

ECHO provides query-oriented REST-like services and separate large-volume downloads. Relevant resources include Facility Registry Service, NPDES facility/permit data, Discharge Monitoring Report data, facility spatial association data, compliance screening, noncompliance reports, and enforcement information. Data refresh schedules differ by dataset; the downloads page reports weekly refreshes for recent DMR datasets and less frequent refreshes for older vintages.

**Use:** Use query endpoints for bounded lookups and official bulk downloads for larger scoped analysis. Keep facility, permit, discharge measurement, noncompliance, and enforcement records as distinct concepts. A compliance indicator is not automatically an adjudicated violation or a finding about a nearby project. EPA's [ICIS-NPDES DMR summary](https://echo.epa.gov/tools/data-downloads/icis-npdes-dmr-summary) describes DMR rows as permit conditions/limits and actual pollutant values reported by the permittee, including whether reported values exceed limits. The downloadable annual CSVs are large; the ECHO downloads page currently lists FY2009 onward and says FY2023-present datasets are refreshed weekly, FY2010–2022 monthly, and FY2009 and earlier quarterly. ECHO also warns that data quality before November 2000 has not been assessed. DMR values are permittee-submitted monitoring data; they are not necessarily independently sampled or validated by EPA. Preserve reporting period, submission/revision status, pollutant/parameter code, units, limit basis, qualifiers, and data vintage. Distinguish a reported exceedance from an agency-confirmed violation or enforcement action.

#### EPA ATTAINS

- [ATTAINS data access](https://www.epa.gov/waterdata/attains)
- [Public-data access guide (version 2026-05-08)](https://www.epa.gov/system/files/documents/2026-05/attains_how_to_access_web_services_2026-05-08.pdf)
- [How's My Waterway data overview](https://mywaterway.epa.gov/data)

ATTAINS provides state/tribal assessment information, impaired waters, TMDLs, plans, actions, and assessment-unit information through REST-style JSON web services and geospatial services. The 2026 access guide documents an API-key process for public service access; verify current key requirements and limits when an adapter is built. Assessment records reflect agency submissions and assessment cycles; they are not continuous sensor feeds.

**Use:** High-priority evidence for the water-quality and restoration context of the Florida proving ground. Keep assessment unit, use, parameter, assessment cycle, impairment, TMDL, plan, and action semantics intact. EPA states that ATTAINS geospatial data are updated twice per state assessment cycle: once when a state submits its assessment and again after EPA takes final action. Its geospatial exports include state-submitted waterbody geometries and associations to NHDPlus catchments generated by EPA's Catchment Indexing Process. Keep the state-submitted geometry and EPA catchment association as distinct objects, including the georeferencing method and NHDPlus version. Do not interpret catchment indexing as a field-verified waterbody boundary. The ATTAINS archive has been retired; use current web services, geospatial services, Expert Query, or How's My Waterway rather than stale legacy ATTAINS endpoints.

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

**Time-sensitive migration:** USGS announced Water Data API v1 on 2026-09-04. The retirement notice for the older WaterServices endpoints (including waterservices.usgs.gov / NWIS web services) targets early 2027; inventory and migrate those legacy calls first. Do not confuse that retirement with the separate version transition for the modernized API hosted at api.waterdata.usgs.gov/ogcapi/: USGS says most v0 requests will be redirected to v1 in mid-2027, while the v0 time-series-metadata, field-measurements, and latest-field-measurements endpoints remain online until June 2027; CSV qualifier-format requests also have a separate transition. Inventory each endpoint and response format individually. Test the newest dataRetrieval packages against the modern API; do not assume an older script is compatible simply because the package name is unchanged.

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

**NOAA C-CAP Land Cover Atlas**  
<https://coast.noaa.gov/digitalcoast/tools/lca.html>

The Atlas provides coastal land-cover and land-cover-change summaries by county or watershed, with maps and downloadable/shareable reports. It is a useful discovery and communication layer for broad forest loss, development, and other land-cover transitions. It is not a parcel-level land-use permit history or proof that a particular project caused a change. Before quantitative use, inspect the underlying C-CAP product vintage, classification schema, change interval, spatial resolution, and accuracy assessment rather than relying on the Atlas display alone.

### 2.4 National Wetlands Inventory

- [NWI data downloads](https://www.fws.gov/program/national-wetlands-inventory/data-download)
- [NWI web mapping services](https://www.fws.gov/program/national-wetlands-inventory/web-mapping-services)

USFWS offers download and OGC-compatible web-map access. Its NWI data pages describe continuing improvement and biannual data updates (May and October).

**Use:** A strong wetlands-context layer and source for discovery/visualization. Preserve map-unit codes and metadata; show the published date and update vintage. NWI is not a jurisdictional wetland delineation, a field determination, or a substitute for agency-specific wetland data.

**Operational update and legal-use boundary:** FWS says NWI data are continuously improved and new data are added biannually, with updates reflected in the Wetlands Mapper and downloads in May and October. Download packages can include wetland polygons, project metadata with imagery dates, historic map information, and riparian polygons/metadata where available. FWS directs web display/query use to its Web Map Services and GIS analysis users to state- or HUC8-based downloads. The FGDC wetland classification standard is for inventory mapping; FWS explicitly says NWI products do not support legal, regulatory, or jurisdictional analyses and do not define the limits of any agency's jurisdiction.

**Integration recommendation:** Capture the NWI project metadata and imagery dates alongside polygons; do not only retain the geometry. Store Cowardin class, mapping project, source imagery date, publication/update date, and any historic/riparian layer lineage. A mapped wetland polygon is screening evidence, not a jurisdictional determination, field delineation, or substitute for a USACE/DEP permit decision. Absence of a polygon is not proof of absence of wetlands, particularly where mapping is old, incomplete, or unsuitable at site scale.

### 2.5 Copernicus Sentinel STAC

- [Copernicus Data Space STAC API documentation](https://documentation.dataspace.copernicus.eu/APIs/STAC.html)
- [Current STAC endpoint](https://stac.dataspace.copernicus.eu/v1/)
- [Copernicus API overview](https://dataspace.copernicus.eu/analyse/apis)

The documented STAC endpoint is based on STAC 1.1.0 and exposes Sentinel-1, Sentinel-2, Sentinel-3, and other collections. The documentation says the legacy endpoint catalogue.dataspace.copernicus.eu/stac has been deprecated since 2025-11-17. The catalog currently has a limited collection set and may continue to evolve.

**Use:** Query items by AOI/time and collection; store catalog, collection, item, asset, acquisition time, processing baseline, cloud/quality properties, CRS, license, and checksums. Verify asset access and per-asset license before download, processing, retention, or redistribution. Do not treat nominal revisit as proof of usable imagery.

### 2.7 Landsat Dynamic Surface Water Extent (DSWE)

**USGS Landsat Collection 2 Level-3 DSWE**  
<https://www.usgs.gov/landsat-missions/landsat-collection-2-level-3-dynamic-surface-water-extent-science-product>

DSWE provides six acquisition-based raster products describing surface-water presence/condition at Landsat pixel scale. Collection 2 covers Landsat 4–9 sensor periods (1982 onward, with mission-specific gaps) and uses Collection 2 Analysis Ready Data surface reflectance and QA_PIXEL cloud/cloud-shadow/snow information. The product is 30 m, Albers Equal Area, tiled to 5 km squares. Its outputs include diagnostic tests, interpreted water classes, masked interpretations, cloud/shadow/snow/terrain/land-cover masks, hillshade, and XML metadata. USGS identifies uses in hydrologic modeling, wetland science, flood mitigation/recovery, drought monitoring, and reservoir monitoring.

**Important caveats:** DSWE is an acquisition-based classification, not a continuous daily water record or a legal wetland/flood boundary. The USGS page identifies a known risk of erroneous non-water classification in some Landsat 8 Collection 2 surface-reflectance conditions near clouds or bright targets. It also applies terrain and land-cover masks to selected outputs. Do not treat masked/no-data pixels as dry land. Preserve sensor, acquisition date, product layer (DIAG/INTR/INTSM/INWAM/MASK/SHADE), QA flags, processing collection, and XML metadata. For change detection, compare compatible sensors/products and account for acquisition timing, cloud masks, vegetation, tide, rainfall, and seasonal hydrology.

**Integration recommendation:** Use DSWE as one retrospective surface-water observation stream to complement gauges, radar, FEMA effective maps, NOAA coastal scenarios, and local flood reports. Generate candidate change/anomaly polygons only after multi-date quality screening and human review. Do not label a single DSWE observation as a flood event or infer causality from co-occurrence with nearby construction.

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

## 9. Deeper source and standards review — 2026-12-15

This addendum records source-specific interfaces and interpretation traps identified in a second research pass. It is more specific than a portal list: it identifies where API versions, historical coverage, data semantics, and update vintages can produce false completeness or false conclusions.

### 9.1 Florida DEP water-quality observation history

**DEP Watershed Information Network (WIN)**  
<https://floridadep.gov/dear/watershed-information-network>

**WIN data standards and documentation**  
<https://floridadep.gov/dear/watershed-information-network/content/win-information>

**Florida STORET Public Access**  
<https://prodapps.dep.state.fl.us/>

DEP describes WIN as its centralized system for non-regulatory discrete water-quality data. WIN replaced Florida STORET in 2017; STORET remains as a legacy system. DEP identifies WIN Reports and STORET Public Access as the corresponding browse/download paths. WIN data are also reported to EPA's Water Quality Exchange (WQX). The [DEP Watershed Monitoring Section Data Management Protocol v11 (updated 2026-06-25)](https://floridadep.gov/sites/default/files/WMS-DataManagementSOP-v11.pdf) states that surface-water data collected before July 2017 are stored in Florida STORET and data collected from July 2017 forward are in WIN; it also describes groundwater history split across EPA STORET legacy (pre-2000), DEP-requested data (2000–2017), and WIN (July 2017 onward). The SOP distinguishes monthly uploads of newly released data into WIN from other internal data-refresh and extraction processes. Treat the historical windows and refresh mechanics as source-specific coverage facts to validate against native portals, not as a statewide completeness guarantee.

The WIN data model and quality controls are useful semantic references:

- Projects, surface-water and groundwater monitoring locations, activities, and results are distinct data classes.
- Published WIN records must pass minimum data-quality standards.
- Monitoring locations are visually verified in WIN when initially established.
- DEP publishes data-quality standards, example files, user instructions, and extraction guidance, including its WIN Advanced View and Extraction System.

**Integration recommendation:** Register WIN and Florida STORET as separate source profiles and preserve the 2017 system boundary. Do not treat WIN as a permit database: DEP characterizes it as non-regulatory discrete monitoring data. Preserve organization, project, station, activity, sample/result, parameter, analytical method, units, qualifiers, collection time, and QA status. A sample result, an assessment/impairment, a TMDL, a BMAP action, and a permit condition are different evidence types.

### 9.2 EPA Water Quality Portal profile/version trap

**WQP Web Services Guide**  
<https://waterqualitydata.epa.gov/webservices_documentation/>

**WQX 3.0 profile**  
<https://waterqualitydata.us/beta/>

The WQP provides programmatic access to Water Quality Exchange (WQX) and USGS water-quality information. Its documentation warns that the legacy WQX 2.2 interface does not contain USGS data added after 2024-03-11; the WQX 3.0 beta profile is identified as the path for more recent USGS data.

**Integration recommendation:** Record the WQP profile/API version and retrieval route in every capture. Test a common location/date query against WQX 2.2 and WQX 3.0 before deciding which profile is sufficiently complete. Avoid blindly unioning both profiles; deduplicate by source-native identifiers and preserve which profile returned each observation. A successful response from the older interface must not be presented as a complete water-quality inventory.

### 9.3 DEP BMAP, TMDL, springs, and restoration evidence

**DEP Basin Management Action Plans**  
<https://floridadep.gov/dear/water-quality-restoration/content/basin-management-action-plans-bmaps>

**DEP statewide BMAP ArcGIS service — layer directory**  
<https://cadev.dep.state.fl.us/arcgis/rest/services/OpenData/STATEWIDE_BMAP/MapServer/layers>

BMAPs combine pollutant-reduction strategies associated with TMDLs. DEP says BMAPs are adopted by Secretarial Order and legally enforceable, use adaptive management, and track implementation through projects and water-quality analysis. DEP publishes BMAP documents, meeting materials, maps of adopted and in-progress BMAPs, and restoration resources.

The ArcGIS layer directory includes:

- Statewide BMAP General Areas (polygon layer 0).
- Springs Priority Focus Areas (polygon layer 1), which DEP describes as areas delineated for impaired Outstanding Florida Springs based on groundwater travel time, hydrogeology, nutrient loads, and other factors. DEP states that these priority focus areas become effective when incorporated into a BMAP.

**Integration recommendation:** Model BMAPs, TMDLs, assessment units, implementation projects, progress reports, monitoring results, and priority focus areas as distinct linked objects with effective dates. A BMAP polygon is not a parcel boundary, permit boundary, or proof that an activity caused a water-quality condition. A project shown as planned, funded, or implemented must retain the source's actual status and date. The layer directory reports a 2,000-record maximum for feature queries; use pagination/object IDs and record-level reconciliation rather than assuming one response is complete. Review each layer's terms and rights independently.

### 9.4 Florida habitat and land-cover context

**FWC / FNAI Florida Cooperative Land Cover (CLC) v4.0**  
<https://myfwc.com/research/gis/wildlife/cooperative-land-cover/>

CLC v4.0 was published in November 2025 and is available as a statewide File Geodatabase feature class (about 1.4 GB) or 10 m raster (about 400 MB). FWC leads maintenance, with FNAI providing natural-community classification guidance. The dataset uses the Florida Land Cover Classification System and integrates multiple mapping inputs and expert review.

**Material limitation:** FWC says the map is for general informational and planning purposes, not legal, regulatory, or cadastral use. Because imagery and mapping resources are not temporally consistent statewide, the authors explicitly do not recommend comparing successive CLC versions to infer temporal land-cover change.

**Integration recommendation:** Use CLC v4.0 as land-cover/habitat context with its release, input vintages, classification definitions, and scale stated. Do not create a land-change time series by differencing successive CLC versions. Use sensor-consistent imagery/classification workflows for change detection and label CLC as contextual evidence, not a wetland delineation or regulatory land-use decision.

### 9.5 Florida Water Management Inventory — household infrastructure context

**Florida Department of Health FLWMI project**  
<https://www.floridahealth.gov/community-environmental-public-health/environmental-public-health/water-quality/drinking-water/flwmi/>

**Public ArcGIS service directory**  
<https://maps.floridahealth.gov/server/rest/services/FLWMI/FLWMI_Wastewater/MapServer>

The Department of Health describes FLWMI as a statewide synthesis of drinking-water source and household wastewater disposal method. Its public documentation says the inventory includes parcel polygons and service-address points with parcel IDs, physical addresses, wastewater method, drinking-water source, and related facility IDs. The public ArcGIS layer describes classifications as Known, Likely, and Somewhat Likely, based on evidence strength.

DOH states that the project does not collect personal information and strips it when received from partners. That statement does not remove the need to handle household infrastructure attributes carefully: parcel-level septic/sewer and private/public-well classification is granular residential infrastructure information.

**Integration recommendation:** Treat this as a restricted-use candidate, not automatic public enrichment. Before querying or retaining it, assess source terms, purpose, and privacy/security implications. Do not join the parcel layer to owner names, mailing addresses, or natural-person profiles. Do not expose parcel-level household well/septic classification in public Observatory views. Prefer watershed, census geography, or sufficiently large aggregation for public context, with small-cell suppression and clear uncertainty labels. Keep Known/Likely/Somewhat Likely as source confidence categories; do not rewrite them as verified fact.

### 9.6 Effective flood maps and Florida elevation inventory

**FEMA National Flood Hazard Layer (NFHL)**  
<https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer>

**FEMA Flood Map Service Center**  
<https://msc.fema.gov/portal/home>

**FEMA NFHL overview**  
<https://www.fema.gov/flood-maps/national-flood-hazard-layer>

NFHL is FEMA's current-effective flood-hazard geospatial database supporting the National Flood Insurance Program. FEMA describes effective data as continuously updated as effective maps and Letters of Map Change are delivered by communities; its published service description states coverage exceeds 90% of the U.S. population, not that it covers every location. Some map layers are scale-dependent. Effective layers are not a substitute for preliminary, pending, or locally adopted drainage information.

**Integration recommendation:** Store FIRM panel identifier, community, effective date, map revision/LOMC reference, flood-zone designation, BFE where present, source service version, and retrieval date. Reconcile relevant LOMAs/LOMRs and FIRM products for the defined geography before presenting a result. Show source coverage gaps and effective dates. A mapped flood zone is regulatory map context, not a parcel-specific insurance determination, guaranteed flood boundary, or complete estimate of actual flood risk.

**Florida Division of Emergency Management (FDEM) LiDAR and elevation resource page**  
<https://www.floridadisaster.org/gis/lidar>

FDEM directs users to the U.S. Interagency Elevation Inventory (USIEI), NOAA Digital Coast, and USGS EarthExplorer for the most current inventory of elevation data. The page documents a 2018–2019 statewide LiDAR project and older 2007–2009 coastal LiDAR distribution routes. It also identifies district data, including SWFWMD 5-foot DEMs, LAS, breaklines, and contours for much of its area and products for Pinellas, Hillsborough, Manatee, and Sarasota counties.

**US Interagency Elevation Inventory (USIEI)**  
<https://www.coast.noaa.gov/digitalcoast/data/inventory.html>

USIEI is an inventory, not the elevation dataset itself. NOAA says it covers public-domain topographic and bathymetric data from 1996 to present, is updated semiannually, and includes collection dates, point spacing, and vertical accuracy. It omits most private elevation datasets and provides discovery/access links.

**Integration recommendation:** Build an AOI-based elevation inventory before choosing a DEM. Record acquisition date, provider, point density/spacing, quality level, vertical accuracy, horizontal accuracy, bare-earth/first-return class, vertical datum/geoid, units, resolution, processing lineage, and coverage. Never mosaic DEMs with incompatible vertical datums or resolutions without explicit transformation and seam QA. A 5-foot DEM and a high-resolution lidar-derived surface do not have interchangeable accuracy. Surface elevations and ground elevations must be distinguished.

### 9.7 Rainfall, weather alerts, and historical storm events

**NOAA Atlas 15**  
<https://water.noaa.gov/about/atlas15>

NOAA describes Atlas 15 as the in-development national precipitation-frequency atlas intended to include nonstationary statistical methods and future trends. The current NOAA timeline page lists preliminary CONUS estimates for peer review no earlier than September 2026 and published CONUS estimates no earlier than September 2027. The live page still describes the peer-review release as a future milestone and does not itself establish that a CONUS review package has actually been released. As of this catalog review, do not treat a CONUS Atlas 15 estimate as a published standard. NOAA states that Atlas 14 remains the existing national standard and authoritative source until Atlas 15 is published. Atlas 15 Volume 1 is a current-climate estimate accounting for historical temporal changes; Volume 2 applies future climate-model adjustments.

**Integration recommendation:** Store Atlas 14 as the currently published standard where applicable. If Atlas 15 preliminary CONUS data are consumed, label them preliminary/peer-review and keep Volume 1 and Volume 2 scenarios distinct. Do not present a future-adjusted design rainfall estimate as an observed storm or a currently adopted local design criterion. Re-check NOAA's publication status before any engineering-facing use.

**NASA Global Precipitation Measurement (GPM) IMERG V07B**  
<https://gpm.nasa.gov/data/directory>

NASA's current directory lists IMERG V07B with global 0.1-degree (approximately 10 km) half-hourly precipitation estimates, data coverage back to January 1998, and minimum latency of about four hours for the Early product. Late and Final products incorporate additional data, with the Final run using monthly gauge information.

**Use:** Regional rainfall coverage and gap-filling context when local gauges are sparse or incomplete. Keep Early/Late/Final product type and processing version. A roughly 10 km satellite-grid estimate is not a substitute for a local gauge, radar-derived storm field, or calibrated basin rainfall analysis.

**National Weather Service API**  
<https://www.weather.gov/documentation/services-web-api>

The NWS API exposes forecasts, alerts, observations, and related weather data as open data. It is cache-oriented, expects an identifying User-Agent, and applies rate limits that are not publicly specified. The alerts service documentation recommends no more than one request every 30 seconds.

**Use:** Current weather warnings, forecasts, and station observations in situational-awareness workflows. Preserve issue/effective/expiration times and update/cancellation state. Alerts are official warning products, forecasts are predictions, and station observations are measurements; keep them separate. Respect cache headers and request pacing.

**NOAA NCEI Storm Events Database**  
<https://www.ncei.noaa.gov/access/storm-events-database/>

NCEI provides historical NWS Storm Data and bulk data access. The database page currently reports records from January 1950 through June 2026 and recommends bulk CSV or public cloud downloads for large queries.

**Use:** Historical storm-event discovery and contextual timelines, not a complete census of every local flood or rainfall event. Preserve event type, time interval, location method, narrative, damage estimates, source reporting, and publication vintage. Reporting thresholds, event categorization, location precision, and reporting latency can vary; absence from the database is not proof that an event did not occur.

### 9.8 USGS hydrologic network and API migration details

**NLDI Core API**  
<https://api.water.usgs.gov/docs/nldi/>

**USGS Water API migration guide**  
<https://api.waterdata.usgs.gov/docs/ogcapi/migration/>

NLDI links streamgages, water-quality stations, watershed outlets, and other registered feature sources to the NHDPlusV2 hydrologic network. It supports upstream/downstream navigation, basin delineation, feature discovery, and hydrolocation. Its documentation requires explicit distance parameters on navigation requests to avoid unconstrained resource-intensive queries.

**Important model boundary:** NLDI is indexed to NHDPlusV2. The newer 3DHP program is a separate evolving data product with Elevation-Derived Hydrography replacing legacy NHD data where available. Do not imply that NLDI's current network has automatically migrated to 3DHP or mix their network IDs without a documented crosswalk.

The modern Water Data API v1 migration has additional schema implications:

- v1 uses a date field for time where earlier versions returned date-time values.
- If the month/day of a field measurement is unknown, v1 uses placeholder values in the date and preserves null month/day fields; retain those precision flags rather than interpreting the placeholder as an observed calendar day.
- Use the time_of_day field where observation time is available.
- USGS says an API key is needed when making more than a few queries per hour.
- The migration guide maps legacy site, continuous, daily, peak, groundwater-level, and measurement requests to new collections. Some legacy data fields or visit-period information are not yet available through the replacement endpoints.

**Integration recommendation:** Before implementing a collector, write a migration fixture for each endpoint/collection family used. Test date precision, UTC handling, parameter codes, unit conversion, qualifier flags, geometry CRS, pagination, API-key behavior, and period-of-record differences. Keep source-observation time, retrieval time, and processing time distinct. Use NLDI's explicit upstream/downstream distance and basin parameters; capture network version with each result.

### 9.9 3D Hydrography Program version and coverage boundary

**USGS 3DHP products**  
<https://www.usgs.gov/3d-hydrography-program/access-3dhp-data-products>

USGS says new Elevation-Derived Hydrography (EDH) features/attributes are added to 3DHP web services quarterly, while downloadable products are updated early each fiscal year and remain citable by DOI. Where EDH has not yet been collected, 3DHP is supplemented with legacy NHD hydrography; EDH will replace those areas as collection continues.

**Integration recommendation:** Preserve 3DHP product vintage, EDH-versus-NHD source lineage, collection date, network version, and coverage state. Do not label all nationwide features as uniformly elevation-derived. Do not use 3DHP as a site-specific regulatory determination. For hydrologic network analysis, distinguish the NLDI/NHDPlusV2 network from the evolving 3DHP product until a source-supported network migration/crosswalk is available.

### 9.10 Sensor and observation interoperability update

**OGC SensorThings API 2.0**  
<https://www.ogc.org/standards/sensorthings/>

The OGC SensorThings API 2.0 standard document records publication on 2026-11-04; OGC's announcement followed on 2026-11-30. SensorThings provides a geospatially enabled model for heterogeneous IoT sensing devices, systems, and observations, using concepts aligned with Observations, Measurements and Samples (OMS / ISO 19156:2023). It complements OGC API – Features/Records and is relevant to future water-level, water-quality, weather, tide, and other station-based telemetry.

**Integration recommendation:** Use SensorThings/OMS as a semantic mapping reference for Thing, Sensor, ObservedProperty, Datastream, Observation, FeatureOfInterest, and unit/time semantics. Do not build a standalone SensorThings server until an actual producer/consumer integration justifies it. Existing source APIs may not implement SensorThings; normalize their observations into the canonical typed observation model and expose SensorThings only where it solves a real interoperability need.

### 9.11 Catalog interoperability update

**DCAT-US v3.0 implementation guide (version 1.1, September 9, 2026)**  
<https://resources.data.gov/resources/dcat-us-3-implementation/>

DCAT-US v3.0 adds structured support for dataset series and data services, in addition to catalogs, datasets, and distributions. The 2026 implementation guide supports federal data inventory and Data.gov metadata submissions. It specifically cautions that DCAT-US is a high-level discovery catalog and is not a replacement for detailed native ISO 19115-1/FGDC geospatial metadata. The guide is implementation guidance, not a new legal license or a grant of access.

**Integration recommendation:** Make the internal Source catalog compatible with DCAT-US concepts at the discovery boundary, especially source owner/publisher, contact, identifiers, landing page, distributions/services, spatial and temporal extent, update dates, version/series, and access/rights statements. Link to native full geospatial metadata rather than flattening CRS, lineage, quality, and acquisition detail into a few catalog fields. Keep accessRights, license, and useRestriction distinct; a catalog entry must be able to describe a restricted or withheld asset without making it public.

### 9.12 DEP impaired-waters assessment cycle — page freshness mismatch

**DEP Assessment Lists**  
<https://floridadep.gov/dear/watershed-assessment-section/content/assessment-lists>

**DEP Impaired Waters Listing Process / biennial schedule**  
<https://floridadep.gov/dear/watershed-assessment-section/content/impaired-waters-listing-process>

DEP now assesses all Florida basins together every two years under its Biennial Assessment, replacing the former rotating five-year basin cycle. The process page states that Cycle 2026 uses a verified assessment period of 2019-01-01 through 2026-06-30, with data extraction on 2026-07-01. Its schedule places draft lists in Year 1 (September), public comment and revisions in Year 2 (January–February), Secretarial Order adoption in May, and final list/map updates in June–August.

**Important live-page mismatch:** The separate Assessment Lists page still labels the 2022–2024 assessment (adopted 2024-08-16) as its most recent data, despite the process page already describing Cycle 2026–2028. Do not take the assessment-list landing-page freshness statement at face value. Verify whether draft Cycle 2026 lists are posted, and distinguish draft, adopted, EPA-submitted, and effective versions. Until the newer final package is visible, label the last adopted list and current in-progress cycle separately.

The Verified List is not the full set of waters that may fail standards: DEP separately maintains Verified, Delist, Study, and Study List Removals. The interactive Waters Not Attaining Standards (WNAS) map includes Verified List, Study List, and waters not meeting a TMDL in state rule. These are separate source categories and status semantics, not interchangeable flags.

**Integration recommendation:** Preserve assessment cycle, data extraction date, assessment period, list category, WBID, parameter, designated use, methodology/rule version, draft/adopted state, Secretarial Order date, and EPA submission/acceptance state. Model "study" as additional information required, not a verified impairment finding. Model delisting reason and effective date rather than overwriting prior history. A missing WBID from one list is not proof that a waterbody meets standards; source page, assessment cycle, and list type must be explicit.

### 9.13 National Water Prediction Service (NWPS) and experimental National Water Model APIs

**NWPS API index**  
<https://api.water.noaa.gov/about/api>

**NWPS v1 OpenAPI documentation**  
<https://api.water.noaa.gov/nwps/v1/docs/>

NOAA's operational NWPS Application API exposes official NWS streamflow forecasts, stream observations, National Water Model output, crest history, flood impacts, low-water history, flood category levels, and location metadata. The service page says it contains no historical data except crest and low-water history.

NOAA also exposes experimental services:

- HEFS API: ensemble forecasts for NWPS locations; NOAA labels the endpoint experimental and says it is not supported 24/7 or guaranteed stable.
- NWM API: streamflow output for about 3.2 million reaches; also explicitly experimental, not supported 24/7, and subject to change. NOAA states that NWM guidance is not an official forecast product. The API serves a limited rolling archive of runs and only a limited period for each configuration.

**Integration recommendation:** Use the operational NWPS Application API for current official gauge/forecast context. Keep observations, official NWS forecast, model guidance, ensemble probability, flood category/impact, and historical crest data as distinct types with issue/run times and valid times. Only add experimental HEFS/NWM APIs behind non-critical adapters with explicit experimental status, short retention assumptions, and version/availability monitoring. Do not present NWM output as an official NWS forecast or as observed streamflow.

### 9.14 USGS Flood Inundation Mapper — selected-gauge coverage

**USGS Flood Inundation Mapper**  
<https://apps.usgs.gov/fim/>

The USGS mapper provides libraries of modeled flood-inundation maps for selected streamgages, with map extents tied to water-surface elevations/streamflows and gauge metadata. Its disclaimer emphasizes uncertainty in the mapped boundary. Libraries vary by gauge and geography; this is not wall-to-wall nationwide or Florida coverage.

**Integration recommendation:** Treat each library as a gauge-specific modeled scenario collection. Preserve gauge ID, stage/discharge relation, modeled water-surface elevation, terrain/model vintage, map library date, vertical datum, depth-grid availability, uncertainty layer, and author/reviewer metadata. Do not interpret the boundary as an observed flood perimeter, a FEMA regulatory zone, or a parcel-level flood determination. Do not fill geographic gaps by extrapolating a nearby gauge's library.

### 9.15 NOAA coastal sea-level-rise and inundation data — Florida-specific assets

**NOAA Sea Level Rise Viewer and methods**  
<https://coast.noaa.gov/digitalcoast/tools/slr.html>

**Florida sea-level-rise vector downloads**  
<https://coast.noaa.gov/slrdata/Sea_Level_Rise_Vectors/FL/>

**Florida mapping-confidence rasters**  
<https://coast.noaa.gov/slrdata/Mapping_Confidence/FL/>

**Florida elevation DEM downloads**  
<https://coast.noaa.gov/slrdata/DEMs/FL/>

The NOAA viewer exposes potential coastal inundation, depth, connectivity, flood frequency, marsh migration, and mapping-confidence context. Florida vector downloads are organized by geographic group and provided in half-foot increments as GeoPackages. The Florida grouping specifically separates East 2 (Flagler, Lake, Marion, Putnam, Seminole, Volusia) and West 1 (Charlotte, DeSoto, Hillsborough, Manatee, Pasco, Pinellas, Sarasota), among other regions. Mapping-confidence rasters and DEMs are available separately, including cloud-optimized GeoTIFF DEMs with metadata about the lidar inputs.

**Critical limitation:** NOAA describes these products as screening/planning tools showing the scale of potential inundation, not its exact location. The mapping does not account for erosion, subsidence, or future construction; water levels are shown at highest high tides and exclude wind-driven tides. NOAA directs users to verify features through site visits and states that these maps are not for navigation, permitting, or other legal uses.

**Integration recommendation:** Treat the inundation vectors, low-lying disconnected areas, depth grids, base elevation, tidal surfaces, and confidence rasters as separate, related products. Keep scenario increments, tidal datum, DEM source/vintage, confidence class, coastal connectivity assumption, and method visible. A disconnected low area polygon is not necessarily ocean-connected flooding. Do not combine NOAA SLR screening with NFHL effective flood zones as if they were the same type of evidence; present scenario/planning context separately from current regulatory mapping and observed flood reports.

### 9.16 Groundwater network: NGWMN portal versus API scope

**National Ground-Water Monitoring Network (NGWMN) portal**  
<https://www.usgs.gov/apps/ngwmn/>

**NGWMN service guide**  
<https://www.usgs.gov/apps/ngwmn/web-services.jsp>

NGWMN compiles selected wells from participating federal, state, and local groundwater networks. The network's well-classification subnetworks include Background, Suspected Changes, and Documented Changes; monitoring categories include Trend, Surveillance, and Special Studies. These are NGWMN selection and monitoring-purpose semantics, not an Observatory classification of local impact. Its portal can expose well information, lithology/geology, construction, water levels, and water quality, and its provider data are refreshed nightly into a cached harmonized portal. The web services are materially narrower: USGS currently says direct services return basic site information and water levels; full site details, lithology, construction, and water-quality information require the portal.

**Integration recommendation:** Do not assume the web service exposes the same variables as the portal. Record the interface used and the fields actually delivered. Treat NGWMN as a selected network, not a complete inventory of Florida wells or aquifers. Reconcile provider, well identifiers, monitoring purpose, aquifer, screen interval, vertical datum, measurement method, measurement status, and data vintage. Well construction and lithology may be available through portal downloads or provider-specific routes, not necessarily through the programmatic web service.

### 9.17 Florida assessment and monitoring systems must remain separate

The Florida water-quality evidence stack now has several distinct layers:

- WIN/STORET: discrete water-quality monitoring and sample-result history.
- EPA WQP/WQX: combined public federal/state/partner measurement discovery, with profile/version caveats.
- DEP Watershed Assessment / 303(d): formal biennial assessment and listing process.
- TMDLs: pollutant-loading limits for listed waterbody/parameter combinations.
- BMAPs: adopted restoration strategies and tracked implementation.
- WMD/USGS/NGWMN stations: additional observation networks and groundwater context.

A water-quality sample is not an impairment determination; an impairment listing is not a new sample; a TMDL is not an observation; a BMAP implementation project is not evidence that a waterbody has attained standards. Link the records with dated evidence but never collapse them into a single "water quality status" field.

## 10. Additional engineering and evaluation recommendations

### 10.1 Build the source graph before broad collection

The repository already separates Authority, Source, Case, Record, Event, and evidence-weighted relationships. Use those entities as the durable source model. Add a distinct Observation type or typed Record subclasses for:

- discrete sample/result;
- continuous time-series observation;
- forecast or warning;
- remotely sensed acquisition/derived observation;
- land-cover classification;
- elevation surface/point-cloud product;
- hydrologic network feature;
- regulatory action or case event.

Do not coerce all of these into a generic permit or feature record. A source-native fact, a normalized observation, a model output, and an analyst claim must remain distinguishable.

### 10.2 Prioritize semantic source completeness over endpoint count

For each source, define the denominator before claiming coverage: authorities, programs, record classes, date windows, geographies, attachments, and update cycles. Track not-discovered, discovered, metadata-reviewed, rights-blocked, authorized-for-query, captured, reconciled, partial, stale, inaccessible, and publishable states independently. Do not collapse source availability into one percentage.

### 10.3 Use quality-specific tests for environmental data

- Time-series: UTC/local timezone, DST, temporal precision, interval, sample time, QC/approval status, units, parameter codes, qualifiers, censored values, method, and missingness.
- Hydrology: network version, flow direction, catchment mapping, basin area, snapping method/distance, diversions, and downstream connectivity.
- Flood/elevation: effective map date, LOMC, terrain source/date, vertical datum, vertical accuracy, resolution, and depth/velocity/extent model provenance.
- Wetlands/habitat: classification system, map vintage, source imagery, positional accuracy, survey/field basis, and non-jurisdictional status.
- Permits/BMAP: issuing authority, native case ID, legal instrument/program, lifecycle event, effective date, compliance status, and direct source citation.

### 10.4 Avoid a new component unless a concrete test justifies it

The current Python/TypeScript, PostGIS, DuckDB Spatial, GDAL, QGIS, and Cloudflare-oriented direction already supports most proposed workflows. Prefer:

- existing PostGIS and DuckDB Spatial for spatial joins, evidence-linked analytical queries, and QA;
- STAC clients for imagery catalog access;
- GeoParquet/COG for portable analytical artifacts;
- OGC-compatible metadata/API boundaries where a consumer needs them;
- local document processing only for source classes whose rights explicitly permit processing.

Do not add a hosted vector database, workflow SaaS, document SaaS, paid LLM API, or new persistent infrastructure merely because a paper or vendor demonstrates it. Benchmark against synthetic/rights-cleared fixtures and measure maintenance, memory/CPU, storage, and quality before selecting a new dependency.

### 10.5 Priority re-ranking after the deeper review

| Priority | Work item | Reason |
| --- | --- | --- |
| P0 | Inventory/migrate legacy USGS WaterServices / NWIS web-service calls | The older WaterServices retirement is an early-2027 priority; map each exact endpoint and response format. |
| P0 | Migrate modern Water Data API v0 clients to v1 and test the v0 transition separately | USGS says most v0 requests redirect mid-2027, while time-series-metadata and field-measurement endpoints have specific June 2027 timing and schema changes. |
| P0 | Test WQP 2.2 versus WQX 3.0 for recent USGS samples | The legacy profile omits USGS records added after 2024-03-11. |
| P1 | Add WIN + legacy STORET, BMAP/TMDL and springs context to the water-quality evidence matrix | DEP has separate monitoring, restoration, and regulatory records; each has distinct semantics. |
| P1 | Add DEP Biennial Assessment list versioning and reconcile the stale Assessment Lists landing page | Static list page still references 2022–2024 while the process schedule defines a 2026–2028 cycle; draft/adoption status must be explicit. |
| P1 | Add operational NWPS gauge/forecast observations as distinct forecast and measurement evidence | Official NWS forecasts and observations are separate from experimental NWM/HEFS model guidance. |
| P1 | Add NOAA Florida SLR vectors, confidence rasters, and lidar-backed DEM metadata as screening context | Useful for coastal planning, but the data exclude subsidence/erosion/future construction and are not permitting/flood-zone determinations. |
| P1 | Add NGWMN portal/service profiles and groundwater provenance limits | Portal content is richer than direct service outputs; selected network coverage is not a complete well inventory. |
| P1 | Add FEMA NFHL, FDEM/USIEI elevation inventory, and lidar-vintage assessment | Supports flood context, but effective date, LOMC, terrain vintage, and vertical datum must be visible. |
| P1 | Add NOAA Atlas 14 now and track Atlas 15 preliminary/publication separately | Atlas 14 remains current standard; Atlas 15 CONUS peer review and final publication have separate dates/status. |
| P1 | Add WMD/DEP/USGS station and network observations using a typed observation model | Avoids generic record semantics and preserves source-native time/quality fields. |
| P1 | Add FWC CLC v4 and DOH FLWMI only as reviewed context layers | CLC isn't a temporal comparison product; FLWMI is household infrastructure data at parcel granularity. |
| P1 | Add SensorThings 2.0 as a standards mapping reference | Current OGC standard for sensor/observation interoperability, without requiring a new service now. |
| P2 | Add NASA IMERG and NCEI Storm Events as complementary rainfall/history evidence | Useful where station coverage is sparse, with spatial/temporal resolution and reporting caveats. |
| P2 | Map Source metadata to DCAT-US v3 and native ISO 19115-1/FGDC metadata references | Improves long-term catalog interoperability and lineage without replacing native metadata. |

---

This catalog remains a discovery and design input. All newly identified sources remain unapproved unless an exact source/version/operation has a reviewed decision in the machine-readable source-rights register. Nothing in this addendum enables live requests or data acquisition.

## 11. Additional research expansion — 2026-12-15

### 11.1 Florida ERP and exemption visibility is a multi-system problem

The DEP ERP MapServer, shared Water Permitting Portal, Map Direct, DEP PA system, Nexus/EDMS, WMD-specific permit systems, and USACE ORM public site are not one unified permit register. Each covers different authorities, permit classes, lifecycle states, date ranges, and records. The shared DEP/WMD portal states that records begin in 2007 and exclude exempt projects; its ERP feature service separately excludes permit types DE, EE, ME, and FD-07. DEP's public ERP GIS service exposes distinct SPGP, current, historic, PA, compliance/enforcement, conservation-easement, inspection-status, and delegation-area layers; its query limit is 1,000 records per response and its native CRS is WKID 102967. The SPGP layer is not the same program as Florida's assumed Clean Water Act Section 404 program. USACE's public interface separately exposes federally complete pending Individual Permits, final decisions, NEPA reviews, AJDs, Section 408, and other program records.

**Architecture consequence:** Represent a regulatory authorization as a case with one or more native source records and events, not as a single universal "permit" row. The source registry needs a per-system inclusion/exclusion matrix for authority, permit class, geography, date coverage, exempt/verified-exempt status, application/authorization/compliance stage, attachment access, and last observed refresh. A query result is a source observation; a cross-system case match requires explicit identifiers or reviewed evidence. Never infer a missing permit from absence in one system.

### 11.2 Water-quality evidence is a chain, not one score

A defensible watershed narrative can combine:

1. Station/sample observations (WIN/STORET, WQP, WMD portals, USGS).
2. State and federal assessment records (DEP Biennial Assessment, EPA ATTAINS).
3. Regulatory and restoration instruments (TMDLs, BMAPs, NPDES permits, discharge monitoring, enforcement).
4. Hydrologic context (rainfall, flow, groundwater, tide, water-control operations).
5. Spatial/remote-sensing context (land cover, DSWE, wetlands inventory, elevation).

These layers answer different questions. A DMR value is generally reported by a permittee; a water-quality sample may be collected by a public agency, regulated entity, or partner; an impairment is a state assessment; a TMDL is a regulatory load allocation; a BMAP is an implementation plan. A change in one does not automatically establish a change in the others. The research answer should expose the chain and identify missing links rather than generate one opaque "water quality score."

### 11.3 Surface-water observations and wetland inventory need temporal QA

For retrospective flood/wetland analysis, combine satellite observations and field/agency sources without conflating them:

- Landsat DSWE: acquisition-based 30 m surface-water classification with masks and sensor/processing caveats.
- Sentinel-1 SAR: useful under cloud cover, but sensitive to acquisition geometry, vegetation, roughness, and urban scattering; classify candidates, not certain inundation.
- NWI: wetland inventory with project/imagery dates, biannual refresh, and explicit non-jurisdictional status.
- C-CAP: broad coastal land-cover change summaries; inspect product accuracy and epoch before quantitative trend analysis.
- Gauge and rain observations: preserve sample interval, provisional/approved state, and provider.
- FEMA NFHL and NOAA SLR: separate regulatory effective hazard and scenario/planning context.

**Minimum temporal evidence bundle:** image/acquisition timestamp, sensor, product/version, processing baseline, QA mask, tide stage where coastal, antecedent rainfall, gauge reference, land-cover context, positional accuracy, and analyst review. A water-like pixel, NWI polygon, or low-elevation area alone is not proof of a flood, wetland jurisdiction, drainage alteration, or permit violation.

### 11.4 Contamination and cleanup sources add a separate environmental pathway

DEP STCM reports and Petroleum Restoration Program downloads provide facility, storage-tank, discharge, cleanup-task, and program-status context. They are distinct from ERP and water-quality sources. The DEP page documents a historical transition in compliance/enforcement tracking around 2006 and states that some facility information was removed from public online reports. This makes STCM useful for historical environmental screening but unsuitable as a complete current contamination inventory without source-specific reconciliation and records requests.

**Minimum handling:** preserve facility ID and discharge ID separately; do not assume every tank facility has a release; do not interpret a discharge record as a mapped plume; distinguish cleanup program status from regulatory closure; do not reverse-engineer or reconstruct withheld facility information. Any public location display should be screened for protected information, positional accuracy, and potential harm.

### 11.5 Research synthesis must preserve evidence class and contradiction

When answering open-ended environmental questions, every claim should carry:

- Claim type: source fact, measurement, regulatory status, model output, spatial inference, analyst interpretation, or recommendation.
- Evidence class and native record identifiers.
- Source and capture timestamps, publication/vintage, and version.
- Geographic footprint and scale.
- Method, uncertainty, limitations, and rights status.
- Support/contradiction links to other claims.
- Review status and the exact citation/passage supporting it.

Contradictions are not automatically errors. They may arise from different time windows, definitions, data providers, station locations, assessment cycles, or model assumptions. The system should retain both assertions, explain the difference, and only resolve them when evidence supports resolution. An answer may conclude "not enough evidence" for causality even where it can establish spatial/temporal co-occurrence.

### 11.6 New priority sequence

| Priority | Work item | Acceptance evidence |
| --- | --- | --- |
| P0 | Build source-specific coverage matrix for DEP/WMD/USACE permitting | Explicit authority, class, lifecycle stage, historic range, exemption handling, documents, update date, and known gaps per system. |
| P0 | Validate DEP ERP MapServer layer schemas and pagination using read-only test fixtures | Captured layer metadata, field dictionaries, CRS tests, object-ID pagination, record-count reconciliation, and no live write operations. |
| P1 | Add SJRWMD, SWFWMD EDP, and SFWMD DBHYDRO station/time-series source profiles | Published query routes, station metadata, parameter/unit dictionaries, update semantics, provisional flags, and provider lineage. |
| P1 | Add USACE regulatory source profile and manual discovery workflow | Record types and lifecycle distinctions documented; no undocumented API or automated UI scraping. |
| P1 | Add EPA DMR and ATTAINS assessment versions | DMR self-reported/limit semantics, refresh schedule, pre-2000 data-quality caveat, ATTAINS state-submission/final-action versions. |
| P1 | Add NWI project metadata and DSWE retrospective water-observation adapters | Imagery/acquisition vintage, QA masks, spatial resolution, class semantics, and non-jurisdictional limitations retained. |
| P1 | Add DEP STCM contamination/cleanup source profile | Facility/discharge ID relationships, 2006 transition, withheld-field policy, and cleanup-status dictionary. |
| P2 | Add C-CAP change summary as broad regional context | Underlying product vintage, classification, spatial resolution, change epoch, and accuracy metadata reviewed. |

## 12. Regulatory status correction and additional source-level findings — 2026-12-15

### 12.1 Florida State 404 Program: do not model it as currently operational

**Current authority status must be treated as federal, not state.**

The DEP State 404 Program page still contains background language describing the program's 2020 assumption, but its update notice says a February 15, 2024 federal court order divested DEP of its authority and paused State 404 Program activity. The page's update is dated July 16, 2024 and is therefore not a sufficient current legal-status source by itself.

Subsequent authoritative developments materially change the historical picture:

- On March 27, 2026, the D.C. Circuit affirmed vacatur of EPA's approval of Florida's Section 404 assumption program in *Center for Biological Diversity v. Zeldin*, Nos. 24-5101, 24-5156, 24-5159. The official opinion is available through [GovInfo](https://www.govinfo.gov/app/details/USCOURTS-caDC-24-05101/USCOURTS-caDC-24-05101-0).
- The D.C. Circuit denied panel and en banc rehearing on October 7, 2026, as reported by Inside EPA. This is secondary reporting; obtain and retain the actual court orders from the appellate docket before treating the rehearing denial as a primary-source record.
- EPA's [State and Tribal Section 404 assumption page](https://www.epa.gov/cwa404g/tribal-and-state-section-404-assumption-efforts) says that the U.S. Army Corps of Engineers is currently the permitting authority for all discharges of dredged or fill material into waters of the United States in Florida.
- The [Northwest Florida Water Management District ERP page](https://nwfwater.com/Permits/Environmental-Resource-Permits/) independently states that the Corps processes all Florida Section 404 permit applications.

**Observatory modeling rule:** as of this review, classify Florida Section 404 permitting authority as **USACE / federal**. Keep DEP's historical State 404 Program records as a separate historical program/source class. Do not route current Section 404 applications to DEP or represent the old DEP State 404 service as evidence of active state issuance. Distinguish:

1. ERP authorization under Chapter 62-330, F.A.C.;
2. historical Florida State 404 authorizations issued during the state-assumption period;
3. current USACE Section 404 authorizations in Florida;
4. USACE retained waters and the Corps' jurisdictional determinations;
5. historical pending applications transferred between agencies.

The DEP page also contains older text describing program procedures and joint ERP/404 processing. Those procedural descriptions are historical unless independently confirmed against current law and agency guidance. A court decision does not itself establish the status of every previously issued permit; preserve the court's prospective treatment and each permit's issuing authority/date. This catalog is a technical research artifact, not legal advice.

**Legal monitoring:** record the appellate opinion, rehearing orders, any Supreme Court certiorari petition/docket, and any later legislative or agency action as separate dated legal events. The Supreme Court extension docket [25A1408](https://www.supremecourt.gov/docket/docketfiles/html/public/25A1408.html) granted Florida an extension to August 24, 2026 to file a certiorari petition; that extension docket alone does not prove whether a petition was filed or its disposition. Do not infer the Supreme Court's status from the extension order.

### 12.2 Distinguish DEP ERP, SPGP, State 404, and USACE Section 404 records

DEP's [OpenData/ERP MapServer](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer) exposes separate layers for:

- SPGP (2012 onward);
- ERP (2007 onward);
- historic ERP;
- ERP records from the PA system;
- ERP compliance/enforcement facilities;
- ERP conservation easement points;
- ERP site-inspection status;
- ERP delegation areas for selected districts.

The SPGP layer description says it contains statewide DEP PA projects eligible for the State Programmatic General Permit. When issued, that permit authorizes eligible work on behalf of both DEP and USACE. Activities that are ineligible or denied SPGP require a separate USACE application. The layer contains its own DEP and Corps status fields. This is not the same thing as Florida's now-vacated State 404 assumption program.

**Adapter requirement:** preserve the layer ID, source service, application number, permit type/subtype, permit/program status, DEP SPGP status, COE SPGP status, agency action/date, native geometry, CRS, and document-link field as distinct values. Do not infer an issued permit from SPGP eligibility, or federal authorization from a DEP-only status. Verify the official document and actual status before presenting a project as authorized.

### 12.3 DEP Watershed Monitoring Section GIS services require privacy-aware filtering

DEP's [OpenData/WMS MapServer](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/WMS/MapServer) lists public layers including Status Network Locations, private-well locations, flowing waters, lakes, temporal-variability network stations, and VISA project well locations. This is a useful discovery source for water-quality monitoring context, but layer inclusion in a public map service is not a blanket publication authorization for household-level enrichment.

**Default Observatory rule:** do not ingest or expose private household well locations as parcel-level public enrichment. Prioritize agency monitoring stations and public network observations. Any future use of well layers requires a distinct review of the exact layer's attributes, location precision, intended public purpose, privacy risks, source terms, and whether generalized or aggregated display is more appropriate. Do not infer household drinking-water quality, septic condition, exposure, or health risk from a nearby monitoring point.

### 12.4 New implementation priorities from this review

| Priority | Work item | Acceptance evidence |
| --- | --- | --- |
| P0 | Correct the Florida Section 404 authority registry | Current Section 404 authority points to USACE; DEP State 404 retained as historical; legal events and effective dates recorded. |
| P0 | Add ERP feature-service exclusion metadata | FWPP excluded types DE, EE, ME, FD-07 and 2007/exempt limitations represented in source coverage tests. |
| P1 | Separate ERP/SPGP/USACE Section 404 case classes | Crosswalk tests prevent SPGP eligibility, DEP ERP, and Section 404 authority from being conflated. |
| P1 | Review DEP WMS well-related layers | Private household well points excluded by default; agency monitoring networks reviewed separately. |
| P1 | Verify rehearing and Supreme Court proceedings from primary dockets | Court orders and docket events retained with filing dates and exact procedural status. |

## 13. Florida Environmental Evidence Matrix — initial source coverage baseline

The machine-readable [Florida Environmental Evidence Matrix](../config/florida-environmental-evidence-matrix.json) converts the source research into 24 explicit source-system records across DEP, all five WMDs, USACE, EPA, USFWS, NOAA Fisheries, NOAA Office for Coastal Management, FEMA, and USGS. It records authority, source family, native identifiers and CRS status, record classes, lifecycle semantics, known exclusions, privacy flags, provenance requirements, rights-register linkage, QA state, and next validation.

The matrix intentionally distinguishes:

- DEP ERP OpenData MapServer from the FWPP DEP feature layer and Map Direct/PA discovery;
- district regulatory permitting systems from district hydrologic observation portals;
- official documented services from candidate endpoints that have not been runtime validated;
- source-rights records (all still blocked) from source approval; every matrix row links to a dedicated rights-register record.

**Current baseline:** 24 source rows; all 24 resolve to dedicated authority-source catalog and source-rights register entries. All 24 remain `BLOCKED_PENDING_REVIEW`; no source is approved for collection, transformation, display, or redistribution. These counts describe this matrix only, not statewide source completeness.

Validation is implemented in [validate_florida_environmental_evidence_matrix.py](../scripts/validate_florida_environmental_evidence_matrix.py), with regression tests in [test_florida_environmental_evidence_matrix.py](../tests/test_florida_environmental_evidence_matrix.py) and a machine-readable [JSON Schema](../schemas/florida-environmental-evidence-matrix.schema.json).

**P0 next work:** verify DEP ERP layer metadata and pagination; resolve and validate the four district permit endpoint candidates; then add station-level hydrology source profiles and tests for provider, units, timestamps, and provisional/approved quality flags. All 24 matrix sources now have blocked rights records; metadata review must precede any authorized record retrieval.

**P1 expansion completed in this pass:** added separate source-catalog, rights-register, authority, and matrix entries for DEP STCM, EPA DMR and ATTAINS, USFWS NWI, Landsat Collection 2 DSWE, and NOAA C-CAP. All six remain blocked pending operation-specific rights review and technical validation. Their semantics remain explicit: DMR values are permittee-reported measurements, not automatic agency violation findings; ATTAINS assessment cycles and catchment indexing remain distinct; NWI is not a jurisdictional determination; DSWE is acquisition-based 30 m observation, not a continuous flood record; and C-CAP is regional land-cover context, not parcel-level causal evidence.

**Next P1:** add NOAA sea-level-rise planning products and the remaining source families documented in Sections 9–12 as separate source records, then technically validate each interface, vintage, coverage, and QA model before any collection decision. NOAA SLR products are planning/screening layers, not regulatory flood maps.

## Source review notes

This document is a dated research index, not a completeness claim. Resource pages, APIs, terms, and data vintages change. Re-check the underlying source and its current metadata when onboarding or running a collection. The strongest sources in the document are official state, district, federal, standards-body, and publisher documentation; academic papers and open-source project documents are used for design/evaluation references, not as authority for source access rights.

## 14. DEP ERP MapServer metadata validation — 2026-12-15

A read-only metadata review was completed against the official [DEP ERP MapServer root](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer?f=pjson) and child-layer metadata for [layer 0 (SPGP)](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/0?f=pjson), [layer 1 (issued ERP)](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/1?f=pjson), and [layer 3 (PA ERP/Beaches and Coastal Systems)](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/3?f=pjson). No feature query, record retrieval, attachment access, or collection was performed.

### Confirmed service structure

- The root service is ArcGIS Server 11.1 and lists eight child layers, IDs 0–7: SPGP, current ERP, historic ERP, PA ERP, compliance/enforcement facilities, conservation-easement points, site-inspection status, and ERP delegation areas.
- Geometry differs by layer: root metadata identifies layers 0, 1, 3, 4, 5, and 6 as points; layer 2 as multipoint; and layer 7 as polygon.
- The MapServer service/output spatial reference is WKID 102967 with latestWkid 6439. The inspected child-layer metadata reports sourceSpatialReference WKID 3086 for layers 0, 1, and 3. Do not flatten these into one “native CRS” field; preserve layer source CRS and service/output CRS separately and verify each child layer.
- The root service and inspected child layers advertise a 1,000-record maximum and advanced pagination support. This confirms advertised capability only; actual object-ID paging, stable ordering, count reconciliation, and refresh behavior remain untested.

### Program and record semantics

- Layer 0 is not a universal Section 404 register. It contains only projects eligible for the State Programmatic General Permit (SPGP); the description says the SPGP, when issued, authorizes eligible work on behalf of DEP and USACE. Denied or ineligible work requires a separate Corps application. Preserve DEP and Corps SPGP status separately.
- Layer 1 contains issued ERP permits from 2007 onward but explicitly excludes permit types DE, EE, ME, and FD-07. It is not a complete PA export or universal Florida permit register.
- Layer 3 is a PA system layer limited to the ERP and Beaches and Coastal Systems programs. It must not be conflated with layer 1's issued ERP scope.
- Historic, compliance/enforcement, conservation-easement, inspection-status, and delegation-area layers are distinct record classes. Their geometry and statuses must not be treated as a single permit lifecycle.

### Privacy and rights implications

The inspected field dictionaries include applicant/permittee names, company fields, site addresses, coordinate components, and document/report link fields in some layers. Metadata exposure is not publication authorization. Protected-person screening, data minimization, attachment/copyright review, and per-operation rights approval remain mandatory. The current source-rights record remains blocked.

### Remaining validation

The metadata review did not test feature retrieval, pagination, record counts, refresh cadence, full schemas for layers 2 and 4–7, or document access. Those remain blocked by the source-rights register and require separate authorization before any record-level test. The machine-readable matrix records the inspected layers, CRS distinction, advertised pagination ceiling, privacy flags, and outstanding checks.

## 15. DEP ERP child-layer review completed — 2026-12-15

The official [DEP ERP MapServer layer inventory](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/layers) was reviewed for child layers 0–7. This was metadata-only; no feature queries, record retrieval, or attachment access occurred.

- **Layer 2 — Historic ERP:** multipoint geometry; schema includes applicant, agent, project, county, status date, address, phone and coordinate components. It is not a legal boundary layer.
- **Layer 4 — ERP compliance/enforcement facilities:** a subset of DEP's Compliance and Enforcement Tracking System (COMET), not the full COMET universe. Fields include site/facility identity, ownership type, address, waterbody/basin, appraisal/details, determination date, and document/report references.
- **Layer 5 — Conservation easement points:** point coverage only. DEP's own description says it should be used with an ERP Conservation Easements (Areas) companion. That companion is not listed among this service's eight child layers and needs its own source and rights record.
- **Layer 6 — Site inspection status:** a scheduling/workflow layer with Overdue, Due, Pending and Completed categories. These are inspection timing states, not proof of a violation or noncompliance. Fields include processor user ID and site address.
- **Layer 7 — Delegation areas:** polygon description specifically identifies Broward County delegation, retained DEP/SFWMD areas and exceptions. The source says boundaries were compiled/published in 2016. It is not a statewide, current WMD jurisdiction register.

The source matrix now records these distinctions, field-level privacy concerns, and follow-up checks. All DEP rights decisions remain blocked.

## 16. Water management district ERP endpoints — metadata verification

Four district endpoint candidates were independently resolved to official ArcGIS REST roots and inspected at the layer-metadata level. No feature queries or record retrieval occurred.

| District | Verified endpoint | Confirmed layer structure | Metadata observations |
| --- | --- | --- | --- |
| SJRWMD | [EPermit ERP MapServer](https://permitting.sjrwmd.com/arcgis02/rest/services/SJRWMD/EPermit_ERP/MapServer) | Group 0; Pending 1; Currently Permitted 2 | EPSG:3857; max 2,000; pagination advertised. Applicant-supplied polygon boundaries have variable quality. Description includes a limited FDEP 10/2 subset, only when processed through SJRWMD E-Reg; describes nightly replacement from DEP FTP. |
| NWFWMD | [EPermit ERP MapServer](https://permitting.sjrwmd.com/arcgis02/rest/services/NWFWMD/EPermit_ERP/MapServer) | Currently Permitted group 2; child feature 0 | EPSG:3857; max 2,000; pagination advertised. The root inventory exposes a current-permitted point layer only; no pending/historic layer confirmed in this service. Point is a site locator, not a boundary. |
| SRWMD | [EPermit ERP MapServer](https://permitting.sjrwmd.com/arcgis02/rest/services/SRWMD/EPermit_ERP/MapServer) | Group 0; Pending 1; Currently Permitted 2 | EPSG:3857; max 2,000; pagination advertised. Polygon geometry and applicant/owner, permit IDs, status, waterbody and compliance attributes. Not survey-grade boundaries. |
| SWFWMD | [Permits/RegulationLayers MapServer](https://www25.swfwmd.state.fl.us/arcgis10/rest/services/Permits/RegulationLayers/MapServer) | ERP, mitigation, WUP withdrawals/irrigation/boundaries, WCP, active compliance, exemptions | EPSG:2882 feet; root max 10,000; ERP layer 1 is polygon with pagination advertised. Service states 06:00–22:00 daily, as-is use, and no Florida-registered Surveyor/Mapper certification. |

SJRWMD, NWFWMD and SRWMD share a REST host but their layer structures and schemas are not interchangeable. In particular, NWFWMD's root exposes a different point-based current-permitted layer and does not show a pending layer. Preserve each district's native permit IDs, status fields, geometry type, and lineage independently.

### Additional SWFWMD service discovered

A separate [SWFWMD Permits/Permits MapServer](https://www25.swfwmd.state.fl.us/arcgis10/rest/services/Permits/Permits/MapServer) exposes seven top-level permit categories: well construction, self-certification, exemptions, ERP, WUP applications, WUP issued, and conservation easements. The service states public use is allowed only when it does not hinder district business requirements; the district reserves the right to block use or remove the service without notice. It also states daily 06:00–22:00 availability and an as-is/non-surveyor-certified disclaimer. This service is tracked separately from RegulationLayers; overlap and lineage are not yet evaluated.

A second SFWMD ERP service, [RegulationFloridaPermitsERP](https://geoweb.sfwmd.gov/agsext1/rest/services/RegulationApplicationPermitsApp/RegulationFloridaPermitsERP/MapServer), contains Pending and Currently Permitted polygon layers, uses EPSG:3857, advertises a 2,000-record maximum, and states that its source data refresh daily beginning at 18:30. Its child schemas expose permit/application numbers, project name, permittee, issue date, status, and document link. It is documented as a distinct candidate source; overlap with other SFWMD services remains untested.

### Access and rights boundary

All endpoint verification was limited to official service-root and child-layer metadata. Pagination support and MaxRecordCount values are advertised capabilities, not evidence that a production collection process has been tested or authorized. Applicant names, owners, addresses, permit IDs, staff/reviewer identifiers, project descriptions, and document links require source-specific privacy and rights review. No collection, transformation, publication, or redistribution is authorized by these findings. The new SWFWMD combined service has its own blocked rights record; the four district matrix rows remain blocked as well.

## 17. SFWMD ERP portal source registered — 2026-12-15

The separate SFWMD [RegulationFloridaPermitsERP MapServer](https://geoweb.sfwmd.gov/agsext1/rest/services/RegulationApplicationPermitsApp/RegulationFloridaPermitsERP/MapServer) is now represented independently in the authority source catalog, rights register, and Florida environmental evidence matrix. It exposes a group layer with Pending and Currently Permitted polygon feature layers (IDs 1 and 2), EPSG:3857, MaxRecordCount 2,000, and advertised pagination. Its service description states that source data refresh daily beginning at 18:30. The child fields include application/permit number, project name, permittee, issue date, status, rule type and document link. Refresh completion/timezone, geometry lineage, historical coverage and overlap with other WMD services remain unverified. The rights record is blocked pending review.

The current evidence inventory now contains 26 Florida environmental matrix rows, 40 catalog sources, 52 rights records and 22 authority records. These are inventory counts, not completeness claims. Every matrix row remains blocked for source operations until the linked rights review approves the specific operation.

## 18. SWFWMD layer-level semantic review

Additional metadata inspection of SWFWMD's [RegulationLayers service](https://www25.swfwmd.state.fl.us/arcgis10/rest/services/Permits/RegulationLayers/MapServer) found important limitations beyond the root layer list:

- **ERP Mitigation Areas (layer 2):** polygon coverage is explicitly an approximation, created by heads-up digitizing aerial imagery with construction plans. It excludes ERP-required conservation easements. Do not treat these polygons as legal conservation-easement boundaries or complete mitigation accounting.
- **Well Construction Permits (layer 10):** point layer with permit/well identifiers, owner/contractor/license, well location address, coordinates, well depth/casing/static water level and update dates. Exact location and owner/contractor attributes require minimization and privacy review.
- **Active Compliance (layer 11):** point layer with compliance number and type description. Its limited schema is not a complete enforcement case history and does not establish a violation or adjudicated outcome.
- **Exemptions (layer 12):** polygon dataset can contain project activity areas, total land areas when project activity areas were unavailable, and exemptions. Polygon semantics vary by record; do not interpret every geometry as the same legal footprint.

Additional inspection of the separate [Permits/Permits service layer inventory](https://www25.swfwmd.state.fl.us/arcgis10/rest/services/Permits/Permits/MapServer/layers) confirmed Well Construction Permits (point), Self Certification Permits (polygon), and Exemptions (polygon) among seven top-level categories. Self-certification attributes include applicant/permittee, address, application number and environmental screening flags (wetlands, flood zone, OFW, hydric soils, impaired waterbodies, WUP/WCP indicators). The root maximum is 1,000; child-layer maxima differ. This service is not interchangeable with RegulationLayers or OpenData/Regulatory.

The matrix now records these distinctions and outstanding child-layer checks. No feature records were retrieved. All SWFWMD source-rights decisions remain blocked.

## 19. Florida ERP coverage and authority-routing model — 2026-12-15

### Do not treat the shared portal as a complete permit universe

DEP's current permit-discovery guidance describes several distinct discovery surfaces with different scopes:

- **Florida Water Permitting Portal (FWPP):** shared DEP/WMD search for ERP and Consumptive Use/Water Use permits. DEP states the portal data date back to 2007 and exclude projects exempt from permitting requirements. The DEP-specific ERP MapServer is a point layer shared into FWPP; its service description says the portal is maintained by SJRWMD and DEP layer updates must be provided to SJRWMD. Producer and portal operator must therefore be represented separately.
- **DEP Map Direct:** DEP describes a deeper GIS search for department-issued permits and verified exemptions/self-certifications, with document links to EDMS/Nexus. Do not transfer FWPP's 2007 cutoff or exempt-project exclusion to Map Direct without its own coverage test.
- **DEP PA search:** applications currently under DEP review, selected by DEP processing office and receipt-date range. It is not an issued-permit history.
- **Nexus/EDMS:** documentary archive for permits and public records. It is a document-discovery layer, not automatically a structured permit register.
- **PASS:** notification subscription for future DEP applications matching geographic/program criteria. Notifications are observations, not the authoritative case record.

A negative result in any one portal is not evidence that no permit, exempt activity, older authorization, or record held by another agency exists. Preserve portal/source scope and search method in every result.

### Authority routing is multidimensional

DEP states ERP processing is shared by six DEP district offices, five WMDs, and delegated local programs. Current operating agreements allocate activities between DEP and WMDs; DEP generally handles specified categories such as waste facilities, mining, power/utility lines, certain docks/dredging and seaward-of-CCCL systems, while WMDs handle other ERP applications. Local delegated programs identified in the 2024 Applicant's Handbook include Broward County and the Environmental Protection Commission of Hillsborough County.

The system must not route by county-to-WMD polygon alone. Keep separate, effective-dated dimensions for:

1. WMD geographic boundary;
2. DEP district-office boundary;
3. local delegated program boundary;
4. activity/program category and operating-agreement allocation;
5. retained DEP/WMD jurisdiction and agreement exceptions;
6. responsible agency and source system for the specific record.

DEP states its district-office boundaries changed effective November 1, 2026. This is a DEP administrative geography update, not evidence that WMD boundaries or ERP operating agreements changed. Version and date each geography and agreement separately.

### Delegated local records gap

The Hillsborough EPC Public Data Portal supports search by owner/project/business name, complaint/project ID, address/location, folio and data source. EPC warns that not all electronic records are online; some are paper-only or held by other government agencies. Its public-record process includes exemption review and may charge for extensive staff time/reproduction. The portal is therefore registered as a general local records-discovery source, not as a verified complete ERP register. No API, bulk export, or automated-access authorization was established.

Broward County is represented as a delegated ERP authority, but a current permit-search dataset endpoint was not validated in this review. DEP's 2016 Broward delegation polygon layer is not a substitute for the current agreement or retained-jurisdiction exceptions.

### Current inventory interpretation

The catalog now contains 41 sources, 24 authority records, 53 rights records and 27 Florida environmental matrix rows. These counts describe the current documented inventory only; they do not demonstrate statewide completeness, source currency, or record-level coverage. The newly added Hillsborough EPC source and all previously tracked sources remain blocked for collection and publication pending operation-specific rights review.

## 20. Broward delegated ERP and ENVIROS discovery; SWFWMD Appian cutover — 2026-12-15

### Broward County delegated program and public search

DEP's current local-program delegation index lists Broward ERP delegation as adopted and effective 2001-07-19. The underlying executed agreement is between DEP, SFWMD and Broward County; it delegates only a portion of the program. Its geographic scope excludes specified special taxing districts, independent drainage/water-control districts, community-development districts, the Everglades Buffer Strip, Water Conservation Areas and Seminole Tribe lands, with retained DEP/SFWMD responsibilities. The 2016 DEP delegation polygon is not a substitute for the agreement's detailed exclusions or current legal routing.

Broward's ENVIROS portal is a separate public search surface for environmental permits, licenses and regulatory enforcement. Its own disclaimer says the information is limited, results may not include all available records, and search fields vary by activity; missing optional fields can suppress results. It directs environmental complaint/emergency-notification inquiries received after 2019-03-31 to the county call center. No documented API or bulk export was established in this review.

**Architecture consequence:** represent ENVIROS as a limited discovery source, not a complete delegated ERP or enforcement register. Keep authority routing effective-dated and activity-specific; do not infer that every Broward ERP record is in ENVIROS or that every county location is within the delegated program. No record-level search, scraping, attachment retrieval or feature collection occurred.

Official references:

- [DEP ERP local-program delegation index](https://floridadep.gov/water/submerged-lands-environmental-resources-coordination/content/erp-local-program-delegation)
- [DEP Broward ERP Delegation Agreement](https://floridadep.gov/sites/default/files/BrowardCoDeleg_0.pdf)
- [Broward County ENVIROS](https://dpep.broward.org/Enviros/Default.aspx)
- [DEP operating agreements index](https://floridadep.gov/ogc/ogc/content/operating-agreements)

### SWFWMD ERP application-system cutover

SWFWMD's current ERP page states that new ERP applications, permit modifications and pre-application scheduling moved to the Appian ePermitting system beginning 2026-07-07. Well Construction Permitting and Water Use Permitting remain on the legacy WMIS system. Existing RegulationLayers, combined Permits MapServer, and other GIS sources must therefore be treated as separate discovery/visualization products until their post-cutover refresh, record lifecycle, historical coverage and Appian linkage are independently verified.

This is a material source-freshness risk: a GIS layer may remain publicly reachable while the agency's application workflow has moved to another platform. No Appian API, export, or public record endpoint was established by this review. Do not automate authenticated access or reverse-engineer browser calls.

Official reference: [SWFWMD Environmental Resource Permit and ePermitting transition](https://www.swfwmd.state.fl.us/business/epermitting/environmental-resource-permit).

### Inventory and rights state

The matrix now includes Broward ENVIROS as a distinct source. Current counts after this addition: 28 Florida matrix rows, 42 source-catalog entries, 54 rights-register records and 24 authority records. All matrix source operations remain blocked pending operation-specific review. These are discovery-inventory counts, not evidence of complete geographic, temporal or regulatory coverage.

## 21. Pinellas County local environmental and permitting source discovery — 2026-12-15

### Authority and program context

Pinellas County Environmental Management identifies water and navigation permitting, docks/dredge/fill regulatory programs, coastal management, watershed information and water-quality monitoring. The County's Stormwater & Vegetation Division identifies watershed management, surface-water quality and county floodplain management responsibilities. These are separate program responsibilities and should not be collapsed into a single permit class.

The County states that it and 23 municipalities operate under a single NPDES MS4 permit. This is a cooperative stormwater-permit relationship, not 24 independent county-issued NPDES permits. The statewide DEP NPDES permit list remains a distinct state source; the County program pages provide local implementation context, monitoring and outfall responsibilities.

### Public permit and record search

The Pinellas County Access Portal exposes public search/request categories for Environmental Service, Water/Nav, Dock/Dredge/Fill, Habitat, development review, site plans, surface-water assessment requests and related services. Unregistered visitors can access limited information; account login is required for account-associated information. A module-specific Development Review help page states that search results default to records created within the past two years unless the start date is changed. This limit must not be generalized to other Accela modules.

The County's public-records page describes exemption review, possible staff-time/reproduction charges and custodian routing; it identifies some records as held by separate agencies. Therefore, the Accela portal is registered as a multi-module local discovery surface, not a complete environmental or permitting register. No API, bulk export, record search, or automated retrieval was established in this review.

### County GIS open data

Pinellas County describes its Enterprise GIS Open Data portal as a self-service site to explore, download and connect to county-managed GIS data, including environment and hydrology categories. County pages describe near-real-time public access at the portal level. This is not a portal-wide freshness guarantee: update cadence, vintage, CRS, scale, geometry, lineage, item owner and reuse terms must be reviewed per dataset.

The GIS portal is not a permit case register and does not establish coverage of records held in Accela, municipal systems, DEP/WMD systems, or federal agency systems. Program pages do not prove that every monitoring, floodplain, coastal or stormwater program has a corresponding downloadable layer.

### Architecture implications

- Add Pinellas County as a local authority record, separate from SWFWMD and DEP.
- Represent Accela permitting/search and Enterprise GIS as separate source systems with separate rights records.
- Preserve module-level record scope and date behavior; do not use the Development Review two-year default as a portal-wide cutoff.
- Model the NPDES MS4 permit as one cooperative permit covering the County and 23 municipalities, with local implementation/outfall/monitoring observations distinct from permit issuance.
- Route public-record requests to the actual custodian; county portal absence is not evidence of no record.
- Do not treat portal-level near-real-time language as dataset-level freshness.

Official references:

- [Pinellas Environmental Management](https://pinellas.gov/department/environmental-management/)
- [Pinellas Regulatory Programs / NPDES and TMDL](https://pinellas.gov/regulatory-programs/)
- [Pinellas Stormwater & Vegetation](https://pinellas.gov/department/stormwater-vegetation/)
- [Pinellas County Access Portal](https://aca-prod.accela.com/Pinellas/Default.aspx)
- [Pinellas County Enterprise GIS Open Data](https://new-pinellas-egis.opendata.arcgis.com/)
- [Pinellas County public records](https://pinellas.gov/public-records/)

### Inventory update

The Florida evidence matrix now has 31 source rows, the source catalog 45 entries, the rights register 57 records and the authority registry 25 authorities. Both Pinellas sources remain `BLOCKED_PENDING_REVIEW`. Counts describe documented source discovery, not completeness or operational authorization.

## 22. DEP district-office boundaries: effective-dated administrative geography

DEP's current district page states that district-office boundaries changed effective **November 1, 2026**. Its current county assignment table places **Pinellas County in the Southwest District** and **Volusia County in the Central District**. The six district offices perform permit review, facility inspections, environmental-damage response, compliance assistance and enforcement.

This source is now registered separately as an administrative jurisdiction reference. Its map/page does not itself establish WMD jurisdiction, local delegated ERP boundaries, or which agency processes every ERP application. DEP's separate ERP operating agreements allocate activity classes between DEP and WMDs; the page says DEP generally reviews listed special categories and WMDs review other ERP applications. Routing therefore needs effective-dated DEP district assignment plus activity type, WMD geography, delegated-local scope and retained jurisdiction.

No downloadable district geometry, API, historical boundary series or machine-readable stable district IDs were established in this review. Do not digitize the embedded map as authoritative legal geometry without source and rights review.

Official references:

- [DEP District Offices and current county assignments](https://floridadep.gov/comm/comm/content/districts)
- [DEP ERP coordination and operating agreements](https://floridadep.gov/water/submerged-lands-environmental-resources-coordination/content/environmental-resource-permitting)

## 23. SWFWMD Appian cutover, DEP shared portal coverage, and Pinellas water-quality sources — 2026-12-16

### SWFWMD ERP migration: separate current and legacy systems

SWFWMD's official ePermitting page states that ERP applications, permit modifications and pre-application scheduling moved to Appian beginning **2026-07-07**. Water Use Permits (WUP) and Well Construction Permits (WCP) continue in the legacy Water Management Information System (WMIS). The ERP program page repeats this split. The legacy WMIS ERP search page remains publicly reachable and presents permit/application search fields and a download-all-search-results control.

This does **not** establish that legacy WMIS remains the complete historical ERP record, that Appian exposes an unauthenticated API, or that the export control authorizes automated or downstream reuse. Observatory now tracks Appian ERP and legacy WMIS as separate sources. The legacy source record explicitly distinguishes post-cutover ERP uncertainty from WUP/WCP continuing in WMIS.

Operational implications:

- Preserve the July 7, 2026 ERP cutover as an effective-dated source-system event.
- Keep ERP, WUP and WCP as distinct regulatory program types.
- Do not assume GIS permit layers reflect Appian case status or all newly submitted applications.
- Resolve cross-system records through native application/permit identifiers and documented transition evidence, not spatial coincidence.
- Do not automate portal login or use an export function until access and reuse rights are reviewed.

Official references:

- [SWFWMD ePermitting transition](https://www.swfwmd.state.fl.us/business/epermitting)
- [SWFWMD ERP program](https://www.swfwmd.state.fl.us/business/epermitting/environmental-resource-permit)
- [Legacy WMIS ERP search](https://www18.swfwmd.state.fl.us/Erp/Erp/Search/ErpSearch.aspx)

### DEP shared Water Permitting Portal: known statewide coverage gap

DEP documents the shared Water Permitting Portal as a search interface for WMD ERPs and Water Use Permits. DEP explicitly states its data dates back to **2007** and excludes projects exempt from permitting requirements. DEP separately points users to Map Direct for DEP-issued permits and verified exemptions/self-certifications, the PA system for applications currently under DEP review, and Nexus/EDMS for archival documents. DEP instructs users to identify the issuing agency and contact it for authoritative records.

This means the shared portal is a useful discovery index, not a statewide complete case register. Pre-2007 records, exempt projects, DEP-issued records, delegated local programs, and archival documents require distinct source paths and coverage statements. A negative result must never be rendered as proof that no permit or exempt activity exists.

Official references:

- [DEP finding an ERP permit](https://floridadep.gov/water/submerged-lands-environmental-resources-coordination/content/finding-erp-permit-dep-internet)
- [Shared Water Permitting Portal](https://flwaterpermits.com/)
- [DEP ERP operating agreements](https://floridadep.gov/water/submerged-lands-environmental-resources-coordination/content/environmental-resource-permitting)

### Pinellas County water-quality monitoring: source lineage and retirement correction

Pinellas County states that surface-water monitoring began in **1991**, covering creeks, lakes, bays and intracoastal waters. Its ambient program measures pH, dissolved oxygen, conductivity, salinity, temperature and nutrients, and submits data periodically to DEP for Clean Water Act assessments. The County separately describes benthic, biological, phytoplankton and seagrass monitoring. These are distinct methods and should not be flattened into one generic water-quality time series.

The County links a Water Quality dashboard and a Water Atlas. The linked legacy Pinellas Water Atlas now states that the standalone site was discontinued on **2025-10-01** and directs users to the Tampa Bay Water Atlas. The successor portal, presented by the USF Water Institute, states that 120 organizations supply data to the Tampa Bay Estuary Atlas and exposes data-download and mapping tools. This is a multi-provider data platform: each contributed dataset requires its own provenance, license, vintage, update cadence and QA review.

The County Shiny dashboard was linked from the official monitoring page, but its runtime/data schema was not accessible to this review. Do not claim that the dashboard's full record history extends to 1991 merely because the monitoring program began then. Likewise, do not assume all historical Pinellas Water Atlas data migrated to the regional successor.

Official references:

- [Pinellas County water-quality monitoring programs](https://pinellas.gov/programs/water-quality-monitoring-program)
- [Pinellas County watershed information](https://pinellas.gov/watershed-information/)
- [Pinellas Water Atlas closure notice](https://pinellas.wateratlas.usf.edu/atlas-closed/)
- [Tampa Bay Water Atlas](https://tampabay.wateratlas.usf.edu/)

### Inventory update — Pinellas sources

The Florida evidence matrix now has 36 rows, the source catalog 50 entries, the rights register 62 records and the authority registry 26 authorities. Five new source records were added: SWFWMD Appian ERP, SWFWMD legacy WMIS, DEP's shared Water Permitting Portal, Pinellas County's water-quality dashboard, and the Tampa Bay Water Atlas. All five are discovery-only and BLOCKED_PENDING_REVIEW. The USF Water Institute is registered separately as the operator/presenter of the multi-provider Water Atlas; contributing organizations remain dataset-level provenance.

## 24. Cryptographic transparency and external resource interoperability — 2026-12-16

### Cryptographic trust and external checkpoints

- [RFC 8785 — JSON Canonicalization Scheme](https://www.rfc-editor.org/rfc/rfc8785): interoperable canonical JSON for cryptographic hashing/signing. Observatory's current serializer is repository-specific and includes a final LF; do not label it JCS or migrate historical signatures without a versioned transition.
- [Sigstore Rekor overview](https://docs.sigstore.dev/logging/overview/): append-only transparency log with API, inclusion proofs and integrity monitoring. Candidate external witness for a digest-only/minimal checkpoint; not selected or connected.
- [Sigstore security model](https://docs.sigstore.dev/about/security/): signed tree heads, transparency monitoring and trust-root considerations.
- [Rekor specification](https://github.com/sigstore/architecture-docs/blob/main/rekor-spec.md): entry, inclusion proof, consistency proof, signed entry timestamp and checkpoint concepts.
- [The Update Framework specification](https://theupdateframework.github.io/specification/latest/): threshold-signed trust roots, role delegation, expiry and rollback/freeze protection. Candidate for distributing trust metadata; no TUF client or repository is deployed by this review.
- [SLSA provenance](https://slsa.dev/spec/v1.2/provenance): verifiable build provenance for software artifacts. Useful for Observatory's own connector/release software supply chain, not a replacement for source-data provenance or legal rights review.

### External geospatial resource protocols

- [OGC API - Records](https://ogcapi.ogc.org/records/): standardized discovery and query of metadata records and related resources.
- [OGC API - Features](https://www.ogc.org/standards/ogcapi-features/): standardized feature access; preserve collection/feature IDs and CRS semantics.
- [STAC standards](https://www.ogc.org/standards/stac/): catalog, collection, item and asset metadata for spatiotemporal imagery and other geospatial assets.
- [ArcGIS REST layer query](https://developers.arcgis.com/rest/services-reference/enterprise/query-map-service-layer-/) and [ArcGIS metadata reference](https://developers.arcgis.com/rest/users-groups-and-items/metadata-reference/): source-specific metadata and query operations; validate service/layer identity before any data request.

These are protocol and implementation references only. Standards do not grant source-data rights. Connector onboarding remains subject to exact source identity, per-operation rights, privacy, rate limits, network controls and provenance requirements. No live connector or external transparency submission was performed during this review.

## 25. Agency API migration and external-service limits — 2026-12-16

### USGS Water Data API modernization

- [USGS Water Data APIs](https://www.usgs.gov/tools/usgs-water-data-apis): official overview dated 2026-01-29 for continuous values, daily values, monitoring locations and time-series metadata.
- [USGS API documentation](https://api.waterdata.usgs.gov/docs/): documents OGC APIs, STAC, Water Quality APIs, Water Quality Portal APIs, statistics and gaging-station imagery endpoints.
- [USGS WaterServices decommission notice](https://waterdata.usgs.gov/blog/api-waterservices-decom): legacy WaterServices endpoints are scheduled for decommissioning in Q1 2027. New adapters should target the modern API family, not `waterservices.usgs.gov` or legacy NWIS paths.
- The Water Quality Portal includes data from USGS, EPA and 400+ state, federal, tribal and local agencies. Preserve provider-level lineage and do not attribute every record to USGS.

### NOAA CO-OPS

- [NOAA CO-OPS web services](https://www.co-ops.nos.noaa.gov/web_services_info.html): Data API, Metadata API and Derived Product API have moved to updated cloud-hosted service URLs. Per-request interval limits include one month for six-minute data, one year for hourly/high-low data, and up to 200 years for monthly means.
- [CO-OPS Data API documentation](https://api.tidesandcurrents.noaa.gov/api/dev/): document station ID, product, datum, interval, date/time and preliminary-versus-verified semantics before adapter implementation.

### EPA ECHO

- [EPA ECHO web services](https://echo.epa.gov/tools/web-services): documents query-only GET/REST-like services for program-specific facility searches and reports; EPA directs large-volume users to official ECHO data downloads. Keep program scope and underlying data system explicit.

The USGS Water Data API is now registered as a discovery-only source in the Florida catalog, rights register and evidence matrix. Its rights decision remains `BLOCKED_PENDING_REVIEW`; no API key was registered and no data endpoint was queried.

## 26. USGS migration schedule correction and cryptographic trust-domain findings — 2026-12-15

- [USGS decommissioning schedule update](https://waterdata.usgs.gov/blog/wdfn-waterservices-degradation/): final WaterServices decommissioning is scheduled for 2027-02-22; service degradation began 2026-11-16. Further delays and temporary redirects are scheduled before shutdown. Treat published dates as current operational guidance and recheck before any migration release.
- [USGS API migration guide](https://api.waterdata.usgs.gov/docs/ogcapi/migration/): maps latest continuous, historical continuous, daily values and field measurements to modern OGC API collections. Use the modern `waterdata` Python module or `read_waterdata()` R functions.
- [Rekor specification](https://github.com/sigstore/architecture-docs/blob/main/rekor-spec.md): transparency services are witnesses, not trusted storage. Trust log keys out of band; verify inclusion and consistency proofs; monitor split views with independent witnesses. The log's own public-key endpoint is informational.
- [RFC 8785 JCS](https://www.rfc-editor.org/rfc/rfc8785.html): requires I-JSON-compatible input and ECMAScript-compatible serialization; the existing Observatory serializer is not conformant and must remain version-frozen.
- [TUF specification](https://theupdateframework.github.io/specification/latest/): software update trust metadata with threshold roles, root rotation, rollback checks and expiry. Complementary to, not a replacement for, evidence attestation and transparency.

No USGS records were queried. No Rekor submission or TUF repository was created.

## 27. NOAA CO-OPS external observation API — 2026-12-15

- [NOAA CO-OPS Data API](https://api.tidesandcurrents.noaa.gov/api/dev): documented GET API for water-level, meteorological, currents, predictions and operational forecast products. Station IDs, product, dates, datum, units, timezone and interval are explicit parameters.
- Request windows vary by product interval: 1-minute observations up to 4 days; 6-minute up to one month; hourly/high-low up to one year; daily means/max/min up to ten years; monthly means up to 200 years. Current predictions have separate interval limits.
- Water-level requests require a datum except Air Gap. Local Standard Time (LST) is not daylight-adjusted; LST_LDT is daylight-adjusted. Prior-month water-level data are verified monthly. Preliminary and verified observations must remain distinct.
- NOAA advises spacing successive requests and downloading only what is needed; its services throttle heavy single-customer query volume. Observatory's proposed 10-second interval is an internal conservative default, not an NOAA published quota.
- Tide predictions and OFS model guidance are not observations. Station coverage and product availability require Florida station-by-station inventory.

The source, authority and rights record are registered in the Observatory branch. Rights remain `BLOCKED_PENDING_REVIEW`; no API call or station/data retrieval was performed.

## 28. NOAA CO-OPS Metadata API — separate station and datum catalog — 2026-12-15

- [CO-OPS Metadata API](https://api.tidesandcurrents.noaa.gov/mdapi/prod/): documents station collection and station-specific resources including datums, superseded datums, sensors, station details/removal dates, notices, benchmarks, flood thresholds, tide-prediction offsets, current bins and deployments.
- The API distinguishes active and historic station types and other product-specific station categories. A station's presence does not prove every sensor/product is available or that its record is continuous.
- NOAA's Data Retrieval API documentation explicitly directs users to the Metadata API for datum information because the former Data API datums product is no longer available.
- Metadata API and Data Retrieval API are now separate source records with separate blocked rights assessments and connector contracts.

No live metadata request or station inventory was performed.

## 29. EPA ECHO API families and connector scoping — 2026-12-15

- [EPA ECHO Web Services](https://echo.epa.gov/tools/web-services) documents public GET/query-only REST-like services returning XML, JSON or JSONP.
- Service families are program-specific: All Media Programs facility search; air; drinking water; hazardous waste; wastewater/stormwater/biosolids (ICIS-NPDES); enforcement cases; corporate compliance screener; NPDES noncompliance reports; detailed facility reports; effluent charts; and water pollutant loading tools.
- EPA directs large-volume retrieval to official ECHO Data Downloads. Do not use the web interface as a crawler or assume one service covers all program records.
- Preserve each returned record's underlying source system and program. DMR values are permittee-reported observations; noncompliance flags and calculated exceedances are not automatically final agency violation determinations. Corporate compliance screener results do not establish beneficial ownership or corporate control.

The ECHO catalog host group is now resolved to `echo.epa.gov`. Endpoint-specific rights and access decisions remain blocked; no API request or bulk download was performed.


## 30. NOAA CO-OPS Derived Product API — separate derived coastal products — 2026-12-16

- [NOAA CO-OPS service overview](https://www.co-ops.nos.noaa.gov/web_services_info.html) identifies three distinct interfaces: Data Retrieval API, Metadata API and Derived Product API. It also links a separate CO-OPS GIS Data Portal; its service/layer inventory and rights have not been inspected.
- [CO-OPS Derived Product API](https://api.tidesandcurrents.noaa.gov/dpapi/prod) documents top-ten water levels, peak water-level events and station peaks, extreme water levels, observed sea-level trends, and high-tide-flooding historical and decadal projection products.
- Register DPAPI separately from raw observations and station metadata. Preserve station/event IDs, product, datum, units, trend type, flood threshold, decade/scenario, event source and method. Do not flatten derived trends or scenario projections into observations.
- The general CO-OPS overview states request limits vary by interval, but this review did not establish DPAPI-specific request limits. The Observatory's 10-second internal interval remains a conservative internal default, not an NOAA quota.

The DPAPI is registered as a distinct source, rights record and Florida evidence-matrix row. Its decision remains `BLOCKED_PENDING_REVIEW`. No API request, station inventory or product retrieval was performed.

## 31. NOAA CO-OPS GIS portal — distinct coastal GIS services and products — 2026-12-16

Official index: [CO-OPS GIS Data Portal](https://tidesandcurrents.noaa.gov/gis-data-portal/). NOAA's [web-services overview](https://www.co-ops.nos.noaa.gov/web_services_info.html) distinguishes the Data Retrieval, Metadata and Derived Product APIs and separately lists the GIS distribution surface.

### ArcGIS REST services

- [CO-OPS Stations FeatureServer](https://mapservices.weather.noaa.gov/static/rest/services/NOS_Observations/CO_OPS_Stations/FeatureServer): ten layers (IDs 0–9) for active/historic water-level and current stations, meteorological stations, conductivity, water temperature, air gap, tsunami water levels and visibility.
- [CO-OPS Products FeatureServer](https://mapservices.weather.noaa.gov/static/rest/services/NOS_Observations/CO_OPS_Products/FeatureServer): eight layers (IDs 0–7) for datums, published benchmarks, benchmarks, extreme-water-level station locations, current predictions, water-level predictions, water-level constituents and sea-level trends.
- [CO-OPS OFS Models FeatureServer](https://mapservices.weather.noaa.gov/static/rest/services/NOS_Observations/CO_OPS_OFS_Models/FeatureServer): one OFS model-coverage polygon layer. This depicts coverage, not forecast values. NOAA describes separate operational nowcast/forecast guidance out to 48 hours for water levels, temperature, salinity and currents.

**Critical quality controls from the linked ArcGIS service metadata:**

- The Stations, Products and OFS GIS services state their raw data have not undergone NOS quality assurance/quality control and are preliminary; they must not be labelled verified/official observations.
- These services are not time-enabled. They are GIS layers/coverage products, not complete station time series.
- The Stations and Products services are updated on weekdays; the job runs around 14:45 UTC and completes around 15:00 UTC. NOAA suggests 15:15 UTC as a safe freshness bound. OFS coverage is described as updated once daily.
- Each service reports `MaxRecordCount: 2000`; actual pagination and query behavior require an approved, bounded metadata test before any feature retrieval.
- The Products service documents `-99999.99` as a missing/null sentinel. Preserve the raw value and a normalized null-reason mapping; never treat it as a numeric measurement.
- Native service spatial reference is EPSG:4326. Preserve native geometry/CRS and source attribution.
- Required attribution: `NOAA / NOS / CO-OPS`.

### Other CO-OPS GIS distribution surfaces

- **High Tide Flooding hosted layers:** Annual Flood Days (item `084f254b14ba449ca5f3f936911917f2`); Annual High Tide Flooding Outlook (`c6ae4c6718e44e549cfe8093b168bcfc`); Projected High Tide Flood Days through 2100 (`0accb694ceae4e49a2accfcf349e4467`); Monthly Max Flood Likelihood (`8815455ac165426a9f0e0ce8270a4562`); Daily Flood Likelihood (`fc1e0ff3e05b42178f939a37f72496fd`). Individual item metadata, schemas, vintages and rights remain unreviewed.
- **Latest water-level observations in ERMA:** NOAA describes underlying observations delivered every six minutes, while the ERMA map layer refreshes every 15 minutes (:00, :15, :30, :45). The WMS is a display surface, not a substitute for station-level verified observations.
- **PORTS:** portal lists PORTS Stations and PORTS Locations data. The page reports 43 active facilities and 361 active stations in a September 2026 snapshot; counts are dated metadata, not current invariants. The station shapefile link is `https://tidesandcurrents.noaa.gov/gis-data-portal/data/portsstation.zip`.
- **NWLON coverage and gaps:** official shapefiles are `https://tidesandcurrents.noaa.gov/gis-data-portal/data/NWLON_coverage.zip` and `https://tidesandcurrents.noaa.gov/gis-data-portal/data/NWLON_gaps.zip`. Portal vintage is June 2023; treat as potentially stale.
- **CO-OPS tidal zoning:** `https://tidesandcurrents.noaa.gov/gis-data-portal/data/CO-OPS_Regional_Zoning.zip`; discrete polygons use tidal datum and station-derived time/range correctors. Portal vintage is March 2025; not a parcel flood boundary or survey control.
- **OFS model data:** NOAA separately documents THREDDS/OPeNDAP access to NetCDF model data and subsets. Keep model grids and forecast cycles separate from the GIS model-coverage polygons.

### Rights, access and integration status

NOAA's portal states government-server information is public domain unless specifically annotated, says content must not be modified and then presented as official government material, and disclaims warranties. The linked GIS services request attribution. These statements are recorded as source evidence, not a blanket approval of Observatory capture, retention, transformation, display or redistribution. Item-level terms and third-party annotations still require review.

PR #118 now registers nine distinct NOAA GIS/model source families in the catalog, rights register and Florida evidence matrix. Each has its own `BLOCKED_PENDING_REVIEW` rights record. No ArcGIS query, WMS request, hosted-layer query, shapefile download, THREDDS browse or NetCDF retrieval was performed.

## 32. USGS Water Data API families — discrete samples, statistics, flood impacts and imagery — 2026-12-16

Official API index: [USGS Water Data APIs](https://api.waterdata.usgs.gov/). The current OGC API root is version 1: [OGC API v1](https://api.waterdata.usgs.gov/ogcapi/v1/). USGS says API keys increase request-rate limits; the service documentation states its water data are US Government work in the public domain and provides citation templates. No key was requested and no API query was made.

### Modern OGC Water Data API v1

The v1 collections catalog includes latest/continuous values, latest/daily values, latest/field measurements, field measurements, channel measurements, combined/field/time-series metadata, monitoring locations, annual peaks, time-series revisions and time-series methods. Reference lists define parameter/statistic/agency/site/method/coordinate codes and datums. Keep raw continuous observations, daily summaries, field visits, peaks and metadata distinct. Preserve approval status, time zone, units, parameter/statistic code, method intervals, revisions and coordinate accuracy.

USGS continuous observations may be delayed depending on station telemetry. Daily values can be statistical summaries of continuous data. Time-series methods can change over a record; revisions can alter approved historical data. A missing latest value is not evidence of no water condition or no station activity.

### New separately registered services

- **USGS Samples API:** direct API access to USGS discrete water-quality observations. Keep manual sample/laboratory results distinct from continuous sensors and daily values; preserve sample/activity ID, station, medium/fraction, characteristic/parameter, analytical method, units, detection limit, result qualifier and approval metadata.
- **Water Quality Portal WQX 3.0:** HTTPS REST services expose /wqx3/Station/search and /wqx3/Result/search, plus WMS/WFS site mapping. WQP aggregates USGS NWIS and EPA WQX, with data contributed by states, tribes, watershed groups, other federal agencies, volunteer groups, universities and 400+ organizations. The WQX 3.0 interface is beta. WQP FAQ says NWIS refreshes every 24 hours and WQX weekly on Thursday evening. Provider Site IDs are not harmonized; preserve provider ID, native Site ID and the unique WQP MonitoringLocationIdentifier. Evaluate rights at contributor/dataset level, not just portal level.
- **USGS Water Data Statistics API:** beta service for historical day-of-year, month-of-year, monthly and annual statistics. It uses approved daily values; provisional observations are excluded. Preserve statistic definition, period-of-record, sample_count and recalculation vintage. USGS warns that the calculations do not check incorrect, missing or negative values; tidal influence, regulated flows and watershed changes can skew results.
- **USGS Real-Time Flood Impacts API:** surveyed impact locations for roads, bridges, embankments, buildings and other features, associated with nearby streamgages. Endpoints expose active, inactive and currently flooding reference points, GeoJSON, county/state lookup and NWS-USGS crosswalks. The service explicitly labels the data preliminary/provisional and subject to revision. A surveyed impact height compared with gage height is not a parcel flood boundary or final safety determination. Treat precise infrastructure locations and thresholds as sensitive.
- **USGS NIMS API:** camera metadata and image-file listings for USGS gaging stations. Documented v0 endpoints include /cameras and /listFiles; v0 is supported but described as legacy. /listFiles defaults to 1,000 items and allows up to 50,000; API keys increase hourly rate limits. Use small limits and bounded time windows. Images may capture people, private property, vehicles or sensitive infrastructure; do not mirror image archives or publish imagery without privacy and retention review.

### Integration controls

- Water Samples and Water Quality Portal results are discrete sampling events, not continuous time series.
- WQP's provider/organization ID and source-native station identifier must be retained. A shared portal is not a uniform data license.
- Statistics are derived outputs, not raw observations or guaranteed unbiased climatology.
- RTFI reference points are infrastructure-specific surveyed thresholds and the source warns data are provisional; do not turn them into deterministic public asset-risk labels.
- NIMS images are sensitive media artifacts; metadata-only discovery precedes any image retrieval.
- USGS API keys are not created by this inventory. The proposed one-request-per-second, concurrency-one limit is an Observatory internal conservative control, not a published quota.

PR #118 registers five additional USGS source families with separate blocked rights records. No API call, WQP query, sample/statistics download, RTFI location inventory, camera listing or image retrieval was performed.

## 33. Florida DEP Geospatial Open Data and MapDirect — 2026-12-16

Official DEP GIS entry point: [FDEP GIS](https://floridadep.gov/otis/enterprise-application-services/gis). It identifies two separate surfaces: [DEP Geospatial Open Data Portal](https://geodata.dep.state.fl.us/) for searching/analyzing/downloading publicly available DEP GIS data, and [MapDirect](https://ca.dep.state.fl.us/mapdirect/) for viewing and sharing maps with DEP and dozens of agency layers.

MapDirect is a discovery/aggregation surface, not the canonical source for every layer. The 2022 MapDirect guide explains that each layer's Sources panel exposes the underlying ArcGIS Server REST endpoint and ArcGIS Online Layer Item; layer labels may differ from the original source names. Resolve those original endpoints and providers before integration.

### MapDirect REST service inventory

The official ArcGIS REST folder lists four MapServer services:

- [Boundaries](https://ca.dep.state.fl.us/arcgis/rest/services/Map_Direct/Boundaries/MapServer): administrative boundaries, water management districts, TIGER 2020 counties, TIGER 2010 places, ZIP areas, PLSS 2006, and a Cadastral 2023 Property Appraiser Parcels public-view layer. Service MaxRecordCount is 1,000; native service WKID 102967/latestWkid 6439. Parcel/administrative layers have distinct vintages and are not legal survey boundaries.
- [Environment](https://ca.dep.state.fl.us/arcgis/rest/services/Map_Direct/Environment/MapServer): DEP cleanup sites, storage tank contamination monitoring, existing ERP permits (including Rip Rap and NGP layers), state land/facilities, NHD, conservation lands and project locations. Service MaxRecordCount is 1,000; native service WKID 102967/latestWkid 6439. Some child-layer metadata exposes addresses, site names and status fields.
- [ESSA Support](https://ca.dep.state.fl.us/arcgis/rest/services/Map_Direct/ESSA_Support/MapServer): species critical habitat/ranges, exclusion zones, seagrass, manatee protection zones, federal channels and shipping lanes. Service MaxRecordCount is 2,000; native service WKID 102967/latestWkid 6439. Precise ecological and sensitive-location exposure requires review.
- [Program Support](https://ca.dep.state.fl.us/arcgis/rest/services/Map_Direct/Program_Support/MapServer): SSURGO, National Wetlands Inventory, CERP boundaries, ecoregions, port facilities, ERP conservation easements, retained waters, NOAA MHHW/shoreline and other program layers. Service MaxRecordCount is 4,000; native service WKID 102967/latestWkid 6439. The service lists legacy FEMA DFIRM/Q3 layers removed in 2018, NEEPP watersheds removed in 2019 and EPA permitted-dam layers removed in 2019; removed layers are not active data.

All four MapServers support JSON/GeoJSON/PBF, but root service limits do not establish child-layer query/pagination behavior. Inspect each child layer separately after approval. Preserve service/output CRS and child-layer sourceSpatialReference independently.

### Data limitations and rights

FDEP's [GIS Data Disclaimer](https://ca.dep.state.fl.us/AGO/AGOImages/OpenDataSite/FDEP%20Data%20Disclaimer.pdf) says DEP makes efforts to provide accurate/complete data but provides no warranty of accuracy or fitness for purpose and places responsibility/consequences of use on the user. This is a disclaimer, not a license or permission grant.

MapDirect service copyright text naming FDEP does not establish ownership or redistribution rights for each upstream agency layer. Preserve upstream source URL, ArcGIS item ID, provider, layer alias, native CRS, source vintage, attribution and terms. Do not assume the Open Data Portal's public availability creates one blanket license.

PR #118 registers the four MapDirect MapServers as separate source, rights and evidence-matrix entries. All remain BLOCKED_PENDING_REVIEW. No MapServer feature query, Open Data item download, or MapDirect record retrieval was performed.
