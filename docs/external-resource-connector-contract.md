# External resource connector contract

**Status:** Architecture contract and research findings; connector runtime not verified as deployed  
**Reviewed:** 2026-12-16  
**Scope:** Typed, rights-aware connections from Observatory to external public data systems, catalogs, APIs and transparency services

## 1. Purpose

Observatory needs repeatable connections to external resources without becoming an arbitrary-URL fetcher. Every connector must be tied to a registered source, a known protocol, a scoped set of operations, source-specific rights, bounded network behavior, and reproducible provenance.

The source catalog is a discovery inventory. A listed URL is not proof that a connector exists, that an endpoint is operational, or that any collection or redistribution operation is authorized.

## 2. Connector boundary

A connector is a typed adapter with an explicit contract:

- **Source binding:** immutable source ID, publisher/steward, canonical endpoint, host group, source version and applicable authority.
- **Protocol adapter:** OGC API Records, STAC API, OGC API Features, ArcGIS REST, documented agency REST API, bulk-download manifest, or a source-specific adapter.
- **Operation declaration:** discovery, metadata preflight, query, download, ephemeral processing, retention, transformation, spatial join, public display, raw redistribution and derived redistribution are distinct operations.
- **Rights binding:** current rights-register record and item/layer-level review. Unknown or unregistered permissions block the affected operation.
- **Network policy:** approved hostname, TLS verification, redirect policy, timeout, byte/record limits, concurrency, rate limit and Retry-After behavior.
- **Output contract:** source-native response preserved where permitted, validated metadata snapshot, normalized representation, provenance and explicit quality state.
- **Failure contract:** authentication required, forbidden, rate-limited, stale, schema-changed, unavailable, incomplete, malformed, rights-blocked or source-objection states are distinct.

A model, user-supplied URL, search result or connector response cannot add itself to the trusted source registry.

## 3. External protocol families

| Protocol/resource family | Appropriate use | Observatory adapter boundary |
|---|---|---|
| OGC API - Records | Search and discovery of geospatial metadata records and linked resources | Records discovery adapter; preserve record IDs, links, metadata fields, pagination and catalog provenance |
| STAC API | Discovery/query of spatiotemporal assets such as imagery, elevation, point clouds and derived raster/vector assets | STAC Catalog/Collection/Item/Asset adapter; preserve item and asset IDs, acquisition time, platform, processing baseline, asset roles, license and checksums |
| OGC API - Features | Query geospatial feature collections and individual features | Feature adapter; preserve collection and feature IDs, CRS, geometry, properties, pagination and source timestamps |
| ArcGIS REST | Discover services/layers/tables, inspect metadata and query supported layers | ArcGIS adapter; bind service URL and integer layer ID, validate response layer identity, preserve native object IDs and field metadata |
| Agency-specific REST APIs | Query source-owner systems such as EPA, USGS, NOAA and water-management districts | Dedicated adapter per documented API, with source-specific authentication, query, rate, coverage and version rules |
| Official bulk downloads | Obtain a publisher-provided archive or data package | Manifest/download adapter; verify URL, version, checksum, file size, archive paths and item-level rights before processing |

Standards and primary documentation:

- [OGC API - Records](https://ogcapi.ogc.org/records/)
- [OGC API - Features](https://www.ogc.org/standards/ogcapi-features/)
- [STAC standards](https://www.ogc.org/standards/stac/)
- [Esri ArcGIS REST layer query](https://developers.arcgis.com/rest/services-reference/enterprise/query-map-service-layer-/)
- [Esri ArcGIS metadata reference](https://developers.arcgis.com/rest/users-groups-and-items/metadata-reference/)

These standards define interfaces; they do not grant rights to use data exposed through them.

## 4. Source onboarding and operation gate

Before enabling a connector:

1. Resolve the exact publisher, steward, source ID, endpoint and item/layer identity.
2. Verify the endpoint documentation and protocol version. Do not infer an API from browser traffic or a visible portal control.
3. Capture metadata and terms evidence with retrieval time, source version, attribution and applicable legal notices.
4. Evaluate each operation independently in the source-rights register.
5. Define privacy, protected-person, sensitive-location, security and third-party copyright controls.
6. Define bounded request behavior and explicit stop conditions.
7. Create schema/identity validation and synthetic fixtures.
8. Run a metadata-only preflight; no feature records or files until the relevant operation is authorized.
9. Verify provenance and QA outputs before the source can support a product claim.
10. Recheck terms and endpoint behavior when the source version, API, publisher, intended use or output changes.

No source may be enabled by a broad portal-level permission when dataset, layer, attachment, or contributing-provider terms differ.

## 5. Network and credential security

All connectors must fail closed on unsafe endpoints and must not permit arbitrary outbound fetches.

- Use an explicit hostname allowlist derived from the registered source. Reject URL userinfo, non-HTTPS endpoints unless a documented exception is approved, and unexpected ports.
- Resolve DNS and reject loopback, private, link-local, multicast, reserved and metadata-service destinations. Revalidate after redirects and DNS changes to mitigate SSRF and DNS-rebinding risks.
- Disable redirects by default. If a source requires them, allow only a small bounded count and revalidate every destination against the same policy.
- Verify TLS certificates. Never disable certificate validation to make a source work.
- Set connect/read timeouts, maximum response bytes, maximum records, maximum pagination depth, maximum archive expansion, and a per-host request budget.
- Limit concurrency; honor Retry-After and source-specific rate limits; use exponential backoff with jitter only where retry is safe.
- Do not place API keys, tokens, passwords or signed query strings in logs, URLs committed to the repository, provenance records or public error messages.
- Use least-privilege credentials only when a documented source explicitly requires them and the user has authorized that connection. Do not automate interactive account creation or bypass access controls.
- Treat HTML, PDF, archive and API response bodies as untrusted input. Validate content type, size, encoding, archive paths and parser resource limits.
- Keep secrets out of CI artifacts, logs, fixtures and pull requests. Use synthetic credentials and mock endpoints in tests.

## 6. Provenance and normalized records

Each retrieval attempt should record:

- source ID, publisher, endpoint, adapter name/version and protocol version;
- item, collection, layer, record or asset native identifier;
- exact request method and non-secret query parameters;
- request and response timestamps, status, duration, pagination and retry information;
- source-reported publication/observation/update time separately from retrieval time;
- response content type, byte count, ETag/Last-Modified where provided, checksum and source version;
- rights decision and operations permitted at the time of retrieval;
- normalization code/version, schema version, CRS, units and transformation lineage;
- quality checks, rejected records, known gaps and failure state.

Preserve source-native data separately from normalized and derived representations. Never overwrite a source-native identifier with a generated Observatory ID. A normalized record must link back to its exact source artifact or permitted source reference.

## 7. Connector lifecycle and states

Recommended states:

- `DISCOVERED` — official source identified; endpoint not yet technically tested.
- `METADATA_VERIFIED` — protocol and metadata identity checked without feature collection.
- `RIGHTS_BLOCKED` — one or more intended operations remain unknown, denied or unreviewed.
- `READY_FOR_AUTHORIZED_PREFLIGHT` — metadata-only checks are permitted.
- `READY_FOR_COLLECTION` — exact collection operation is authorized and technical/privacy gates pass.
- `COLLECTING` — bounded operation executing under source-specific limits.
- `VALIDATED` — provenance, schema, identity, quality and coverage checks pass.
- `DEGRADED` — source stale, partial, unavailable, schema-changed or rate-limited.
- `SUSPENDED` — explicit objection, access denial, security concern or rights change.
- `RETIRED` — endpoint discontinued or replaced; retain historical lineage.

A successful HTTP response is not equivalent to a valid, complete, authorized dataset.

## 8. Florida proving-ground connector sequence

Recommended order, subject to rights review:

1. **Metadata/catalog discovery:** OGC API Records, STAC API, ArcGIS service/layer metadata and official dataset catalogs. Build identity, freshness and coverage inventory first.
2. **Low-risk public reference APIs:** USGS modern Water Data APIs (not legacy WaterServices/NWIS endpoints) and NOAA CO-OPS documentation and schema preflight, then selected metadata-only fixtures.
3. **Regulatory records:** EPA ECHO documented services, DEP/WMD portals and local authority systems, with program-specific lifecycle and cutover semantics.
4. **Earth observation:** STAC discovery for Sentinel, Landsat and elevation products; inspect each collection and asset license, quality metadata and vintage.
5. **Local monitoring and GIS:** Pinellas dashboard, Tampa Bay Water Atlas and Enterprise GIS dataset-level metadata, with partner-level rights.
6. **External trust service:** a separate security workstream for transparency checkpoints; never reuse a data-source connector to submit private release evidence.

Do not turn this sequence into a collection schedule. Every source remains subject to its own rights, access, privacy, quality and approval gates.

## 9. Required tests

- Unregistered source and unknown operation permission are blocked.
- Host allowlist, DNS resolution, private-address and redirect checks resist SSRF.
- TLS failure, timeout, 429/Retry-After, 5xx, partial pagination and oversized responses are handled safely.
- API-key and token values never appear in logs or artifacts.
- Schema drift, changed layer IDs, duplicate native IDs, changed CRS and stale source metadata are detected.
- Pagination is bounded and deterministic; retries do not duplicate records.
- Source-native payload, normalized output and derived output remain distinguishable.
- Every output links to source ID, native ID, retrieval time, source vintage, rights decision and transformation version.
- Rights revocation, source objection, or access denial suspends affected operations.
- Synthetic fixtures cover success, failure, stale, malformed, partial and conflicting-source cases.

## 10. Current implementation status

The repository has a source catalog, rights register, source metadata preflight, provenance and product-validation tooling. This review did not verify a production connector runtime for OGC API Records, STAC API, OGC API Features, ArcGIS REST, or the listed agency APIs. The protocol adapters above are architecture targets, not claimed live integrations.

No feature records, bulk archives, credentials, or private release evidence were sent to external services during this review.

## 11. Verified agency API transitions and request constraints

### USGS modern Water Data APIs

USGS's January 29, 2026 API overview documents modern machine-readable services for continuous sensor values, daily values, monitoring locations and time-series metadata. Its API documentation also lists OGC APIs, STAC endpoints, the USGS Samples API, Water Quality Portal APIs, statistics and gaging-station imagery services.

USGS states that the legacy WaterServices API family will be decommissioned in **Q1 2027**. Systems calling `waterservices.usgs.gov`, legacy NWIS interfaces, or the corresponding legacy R/Python dataRetrieval paths must migrate. The Observatory should not build a new adapter against the retiring endpoint family.

The Water Quality Portal exposes discrete observations contributed by USGS, EPA and more than 400 state, federal, tribal and local agencies. Preserve the actual contributing organization, program, method, result qualifiers and dataset lineage; do not label every observation as collected or quality-controlled by USGS.

Official references:

- [USGS Water Data APIs overview](https://www.usgs.gov/tools/usgs-water-data-apis)
- [USGS Water Data API documentation](https://api.waterdata.usgs.gov/docs/)
- [USGS WaterServices decommission notice](https://waterdata.usgs.gov/blog/api-waterservices-decom)

### NOAA CO-OPS

NOAA states that its data services moved to updated cloud-hosted URLs and publishes separate Data API, Metadata API and Derived Product API services. The documented per-request limits vary by product interval: six-minute data is limited to one month per request; hourly and high/low data to one year; monthly means to 200 years.

A connector must therefore use interval-aware request planning and preserve station metadata, datum, units, time zone, product type, preliminary/verified status and retrieval period. Do not treat preliminary observations, verified observations, predictions and derived products as interchangeable.

Official references:

- [NOAA CO-OPS web services](https://www.co-ops.nos.noaa.gov/web_services_info.html)
- [NOAA CO-OPS Data API documentation](https://api.tidesandcurrents.noaa.gov/api/dev/)

### EPA ECHO

EPA documents query-only GET/REST-like web services for facility and program searches, reports and compliance data. For large-volume requests EPA directs users to ECHO data downloads. The connector should use the documented program-specific search or official bulk route, not crawl the web interface or assume that one facility search covers every environmental program.

A source response is not itself an agency determination. Preserve the program, underlying data system, reporting period, permit identifiers, source timestamps and EPA's data-quality/limitation statements.

Official reference:

- [EPA ECHO web services](https://echo.epa.gov/tools/web-services)

These agency documentation pages establish interface families and selected lifecycle/limit facts. They do not grant permission for Observatory collection, retention, transformation or redistribution. The USGS source record is registered in the Florida matrix with all rights operations blocked pending review.

## 12. Concrete USGS migration contract and external trust integration boundaries — 2026-12-15

### USGS legacy-to-modern mapping

The updated USGS notice specifies final WaterServices decommissioning on **2027-02-22**. Intentional degradation began on **2026-11-16**. Announced further delays are 10 seconds per request on 2027-01-11, 30 seconds on 2027-01-25, and 60 seconds on 2027-02-01. Temporary redirects are scheduled for 2027-01-27 and 2027-02-15. Dates may be adjusted by USGS.

The official [migration guide](https://api.waterdata.usgs.gov/docs/ogcapi/migration/) maps:

- Latest automated measurements (`/nwis/iv/`) to `/ogcapi/v1/collections/latest-continuous`.
- Historical automated measurements (`/nwis/iv/`) to `/ogcapi/v1/collections/continuous`.
- Daily values (`/nwis/dv/`) to `/ogcapi/v1/collections/daily`.
- Field measurements to `/ogcapi/v1/collections/field-measurements`.

The USGS overview directs Python package users to the modern `waterdata` module and R users to `read_waterdata()`. Connector acceptance should use synthetic contract fixtures and the modern OpenAPI/OGC documentation; no new legacy endpoint dependency should be introduced.

### Connector conformance and acceptance sequence

1. **Discovery-only:** fetch and validate protocol landing page/OpenAPI/conformance metadata through a pinned host allowlist; no record queries.
2. **Synthetic adapter tests:** validate pagination, IDs, CRS, datetime parsing, units, qualifiers, malformed payloads, oversized pages, redirect behavior, DNS rebinding defenses and timeouts using local fixtures.
3. **Metadata-only source review:** only after operation-specific access approval; capture endpoint version, collection/layer metadata, terms, provider, coverage, temporal extent and update cadence.
4. **Bounded query:** only after rights and privacy review; enforce per-source request/record/byte/time limits and retain exact response hashes.
5. **Retention/transformation/display:** separately approved; never infer these permissions from public accessibility or API documentation.

### External trust integration boundaries

- Rekor is a software-supply-chain transparency log and can witness signed metadata, but it is not a trusted archive. Store the signed artifact and checkpoint independently; verify inclusion and consistency proofs; pin the log trust root out of band; operate or subscribe to an independent witness.
- Public append-only submission is irreversible. Do not submit raw Observatory data, case references, private repo names or sensitive source identifiers. Digest-only is not automatically private; equality and timing correlation remain possible.
- TUF can protect software and connector update metadata with threshold roles, versioning and expiry, but it does not replace the Observatory evidence graph or source-rights system.
- Keep the external log integration optional and separate from source connectors. A log outage or verification failure must not cause a silent downgrade to local-only release trust.

## 13. NOAA CO-OPS connector-specific semantics

Before implementation, the adapter must treat the CO-OPS request tuple as a typed key: station, product, begin/end or range, datum (mandatory for water-level products except Air Gap), units, timezone, interval, bin and format. Store this exact tuple with each response hash.

Respect product-specific request windows (1-minute: 4 days; 6-minute: 1 month; hourly/high-low: 1 year; daily means/max/min: 10 years; monthly means: 200 years). Current predictions and current bins have additional constraints. Use conservative request spacing; NOAA recommends sleeping between calls and may throttle heavy customers. Observatory's 10-second minimum interval is an internal default, not an asserted NOAA limit.

Do not combine preliminary and verified observations, observations and predictions, or observations and OFS model guidance into one undifferentiated series. Preserve datum, units, timezone semantics, verification status, station deployment/bins, and revision/correction context. No live station or observation query is authorized by this discovery record.

## 14. NOAA CO-OPS Metadata API is a separate connector

The CO-OPS Metadata API (`/mdapi/prod/`) must not be conflated with the Data Retrieval API (`/api/prod/datagetter`). It supplies station collections and per-station resources such as datums, superseded datums, sensors, installation/removal details, notices, benchmarks, flood thresholds, tide/current prediction offsets, bins and deployments. NOAA explicitly directs users to this Metadata API for datum metadata because the Data API's datums product is no longer available.

Station collection types include active water-level, historic water-level, meteorological, tide-prediction, current, historic-current and current-prediction station classes. Preserve station type and lifecycle dates; a station listing is not evidence of a complete time series or product availability. Treat benchmarks as reference metadata, not survey control for parcel boundaries.

Use bounded station lists and bounded resource expansion. The Observatory's proposed 10-second minimum interval is a conservative internal default, not a NOAA quota. No station list or datum endpoint has been queried.

## 15. EPA ECHO service-family adapter boundaries

EPA's official service index documents multiple distinct GET/query-only REST-like families (XML, JSON or JSONP): All Media Programs facility search, air, drinking water, hazardous waste, wastewater/stormwater/biosolids (ICIS-NPDES), enforcement case search/reports, corporate compliance screener, NPDES noncompliance reports, detailed facility reports, effluent charts and pollutant-loading tools.

Do not build one generic "EPA facility" connector that merges all these program semantics. Bind each adapter to its documented service, underlying EPA system, program, native facility/permit/case identifiers, query parameters and source refresh behavior. EPA directs large-volume access to official ECHO Data Downloads; use those instead of repeated API calls where appropriate.

Interpretation controls:

- All Media Programs search is a broad discovery service, not a complete register of all state-delegated permits.
- ICIS-NPDES DMR values are permittee-reported measurements; calculated exceedance is not automatically a final agency violation.
- Enforcement case records, noncompliance reports, compliance screener outputs and final agency actions are distinct.
- Corporate Compliance Screener results are not beneficial-ownership evidence.
- ECHO aggregates records from underlying EPA systems; preserve the actual system/program and reporting period.

No ECHO API call or bulk download was performed. Rights remain blocked pending endpoint- and operation-specific review.


## NOAA CO-OPS service-family separation

NOAA's official service overview identifies three distinct CO-OPS interfaces:

- **Data Retrieval API:** station observations and predictions.
- **Metadata API:** station catalog, lifecycle, datum, sensor, benchmark, flood-threshold and deployment metadata.
- **Derived Product API:** top-ten water levels, peak events, extreme levels, observed sea-level trends, and high-tide-flooding historical/projection products.

These must remain separate source IDs, rights records and connector adapters. The Derived Product API is not an alternate route to raw observations: preserve the derived/statistical/modelled semantics, event and station identifiers, datum, units, trend type, flood threshold and scenario metadata. NOAA's general service page describes interval-based request limits but this review did not establish a DPAPI-specific quota. The Observatory's internal throttle is not an NOAA quota.

The CO-OPS GIS Data Portal is another separately documented distribution surface; its service/layer inventory, source lineage and reuse rights remain unreviewed. No live API calls or GIS downloads were performed.

## 16. NOAA CO-OPS GIS and model-resource connector boundaries

The [official CO-OPS GIS Portal](https://tidesandcurrents.noaa.gov/gis-data-portal/) is not one interchangeable source. PR #118 registers separate source IDs and rights records for:

1. Stations FeatureServer (10 station layers).
2. Products FeatureServer (8 datum/benchmark/trend/extreme/prediction layers).
3. OFS model-coverage FeatureServer (coverage polygons only).
4. Five hosted high-tide-flooding ArcGIS layers.
5. ERMA latest-water-level WMS.
6. PORTS station/facility geospatial datasets.
7. NWLON coverage/gaps shapefiles.
8. CO-OPS tidal-zoning shapefile.
9. OFS THREDDS/OPeNDAP model-data landing service.

### Adapter semantics

- **Station FeatureServer:** locations and station classes are not observations or proof of sensor uptime. Preserve layer IDs 0–9 and station-native IDs.
- **Products FeatureServer:** derived products and station locations are not raw time-series measurements. Preserve datum/benchmark, trend, extreme, constituent and prediction types.
- **OFS coverage:** coverage geometry is not a forecast. Forecast data are a separate NetCDF/OPeNDAP resource with model, issue-cycle and valid-time semantics.
- **High-tide-flooding hosted layers:** keep annual observations, outlooks, monthly/daily likelihood and projections as distinct product classes. Record the individual ArcGIS item ID and item-level metadata. Scenario projections are not parcel determinations.
- **ERMA WMS:** map layer refresh is 15 minutes, although the underlying observations are delivered every six minutes. Never advertise WMS refresh as six-minute data.
- **PORTS:** station/facility locations do not substitute for PORTS observations. Portal counts are dated snapshots.
- **NWLON coverage/gaps:** the listed shapefile vintage is June 2023; freshness is a material limitation.
- **Tidal zoning:** discrete zones are constructed relative to tidal datum using time/range correctors. They are not property boundaries or parcel flood zones.

### Service quality and request controls

The linked Stations, Products and OFS ArcGIS service metadata explicitly says the raw GIS service data are preliminary and have not undergone NOS QA/QC. They are not time-enabled. The Stations and Products services report weekday updates around 15:00 UTC and `MaxRecordCount=2000`; the OFS coverage service reports daily updates. Products service value `-99999.99` denotes missing/null and must be normalized only with a retained raw value and explicit sentinel mapping. Preserve NOAA/NOS/CO-OPS attribution.

Use metadata-only discovery first. No feature requests, WMS GetCapabilities, hosted item query, shapefile download or THREDDS/OPeNDAP retrieval is authorized by source discovery. If separately approved, enforce concurrency 1, bounded pagination, response-size caps, cache validators, Retry-After, freshness checks and a stop condition for errors/latency. The 10-second Observatory interval is an internal conservative default, not an NOAA-published quota.

NOAA's portal states government-server content is public domain unless specifically annotated, prohibits modifying content and presenting it as official government material, and disclaims warranties. Record these terms as evidence; do not infer permission for every operation or ignore third-party item annotations. All nine NOAA GIS/model records remain `BLOCKED_PENDING_REVIEW`.

## 17. USGS water-data and imagery connector family boundaries

The modern [USGS OGC API v1](https://api.waterdata.usgs.gov/ogcapi/v1/) exposes separate collections for continuous/latest continuous, daily/latest daily, field/latest field measurements, channel measurements, peaks, monitoring locations, time-series/field metadata, revisions, methods and reference lists. These are related but not interchangeable. Preserve parameter/statistic codes, units, method intervals, approval status, time zones, native site IDs, coordinate datum/accuracy, revision metadata and source vintage.

Five additional services are registered independently:

- **Samples API:** USGS discrete field/lab observations. Use sample/activity identity and analytical method semantics; never append these as if they were continuous sensor readings.
- **Water Quality Portal WQX 3.0:** a multi-provider aggregator over NWIS and EPA WQX contributions. Preserve provider/organization, native site ID and WQP MonitoringLocationIdentifier. NWIS refreshes every 24 hours; WQX refreshes weekly Thursday evening. WQX3 is beta. Dataset-level rights are provider-specific; the portal is not a blanket license.
- **Water Data Statistics API:** beta derived statistics from approved daily values. Preserve sample_count, calculation definition, period-of-record and data revision. Statistics documentation warns no checks are made for incorrect/missing/negative values and that tidal/regulated/watershed changes can bias calculations.
- **Real-Time Flood Impacts API:** surveyed critical infrastructure/safety reference points associated with nearby streamgages. Data are explicitly preliminary/provisional and may be revised. Keep reference-point geometry/height, gage ID, gage height, threshold, active/inactive/flooding state and source timestamp distinct. Do not treat these as parcel flood polygons, final agency determinations or stand-alone safety decisions. Exact infrastructure locations require sensitive-location review.
- **NIMS API:** gaging-station camera metadata and image listings. v0 is supported but legacy; /listFiles defaults to 1,000 items and caps at 50,000. Use small limits/time windows and API-key guidance only after approval. No automated image mirroring or public image analysis without privacy/retention review.

USGS states API keys provide higher rate limits and documents the OGC water data as US Government work in the public domain with citation templates. That does not erase RTFI's provisional-data caveat or NIMS privacy risks. WQP contributor data remain a separate, heterogeneous rights problem.

All five new source IDs have separate blocked rights records. No API keys were requested, no live query was performed, and no sample, statistics, RTFI location, camera or image data were retrieved.

## 18. Florida DEP Geospatial Open Data and MapDirect connector boundaries

DEP identifies the Open Data Portal and MapDirect as separate resources. The Open Data Portal is a dataset discovery/download surface; MapDirect is a map application aggregating DEP and dozens of agency layers. MapDirect layer properties expose underlying ArcGIS REST and ArcGIS Online item links. Therefore, do not treat MapDirect service names or FDEP copyright text as proof that DEP is the original data owner or rights holder.

PR #118 registers four distinct MapServer services:

- **Boundaries:** mixed-vintage county/place/ZIP/PLSS/cadastral/flight-date layers. The parcel layer is Cadastral 2023 public view; not survey/legal parcel geometry.
- **Environment:** cleanup/STCM/ERP permit/state land/NHD/conservation layers. Some child-layer metadata includes site names, addresses and status.
- **ESSA Support:** species habitat, exclusion, seagrass, manatee and navigation layers. Treat precise ecological/sensitive locations as restricted until reviewed.
- **Program Support:** wetlands, SSURGO, CERP, retained waters, conservation easements, shoreline and program context. Exclude items explicitly marked removed; their presence in the service listing is not current availability.

All services declare native service WKID 102967/latestWkid 6439 and distinct service-level MaxRecordCount values (1,000; 1,000; 2,000; 4,000 respectively). Child layers can have different source CRS, fields, pagination and upstream ownership. Resolve and register each original provider endpoint before any data adapter is enabled.

FDEP's GIS disclaimer is a no-warranty/user-responsibility disclaimer, not a blanket reuse license. Every service and upstream item remains BLOCKED_PENDING_REVIEW. No feature query or download is authorized by this inventory.


## 19. Standards maturity and adapter compatibility matrix

Do not implement a single generic "OGC connector" against an unpinned set of capabilities. Pin protocol parts and versions; inspect the target service's conformance declaration and OpenAPI document; then test the actual provider's behavior.

| Family | Published baseline reviewed | Adapter implications |
|---|---|---|
| OGC API - Records | Part 1: Core 1.0.0 standard; Parts 2 and 3 remain drafts | Discovery/metadata first. Do not assume facets or write/harvest operations are standardized/stable. |
| OGC API - Features | Part 1: Core 1.0.1; Part 2: CRS by Reference 1.0.1; Part 3: Filtering 1.0.0 | Core GET access uses WGS 84 longitude/latitude. CRS-by-reference and filtering are separate conformance classes; negotiate/test explicitly. |
| STAC API | Community Standard 1.0.0; STAC Catalog/Item 1.1.0 | Separate API conformance, item/catalog schemas and extension maturity. Unknown extensions must be preserved or explicitly marked unsupported, not silently discarded. |
| OGC API - Environmental Data Retrieval | Part 1: Core 1.2 published 2026-09-08 | Add as a candidate protocol family for environmental query patterns; version-pin 1.2 and test each query pattern/collection. |

The standards do not grant rights to the underlying datasets. A conformant API can expose third-party, restricted, provisional or mixed-license data. Registry rights remain operation- and dataset-specific.

Official references:
- [OGC API - Records](https://ogcapi.ogc.org/records/)
- [OGC API - Features](https://ogcapi.ogc.org/features/)
- [OGC STAC standards](https://www.ogc.org/standards/stac/)
- [STAC API 1.0.0 standard](https://docs.ogc.org/cs/25-005/25-005.html)
- [OGC API - EDR 1.2 repository and release history](https://github.com/opengeospatial/ogcapi-environmental-data-retrieval)

## 20. SCITT implementation maturity — architecture is stable; API profile is not yet final

RFC 9943 is the published SCITT architecture. The SCITT Reference APIs (SCRAPI) remain an Internet-Draft, draft-ietf-scitt-scrapi-11, intended for Proposed Standard; as inspected 2026-12-15, it is in the RFC Editor queue/final review, with draft expiry 2026-12-28. The SCITT working group also lists evolving receipt profiles, including an MMR profile draft and a CCF profile under IESG evaluation. These are not interchangeable finalized service contracts.

**Decision:** document the future adapter as a version-pinned experimental integration only. Do not hard-code a provider-specific SCRAPI contract or submit any Observatory statement until the API RFC is published, a provider's conformance and trust policy are independently reviewed, receipt verification is implemented, and a data-minimization/privacy approval is granted. Pin the RFC/draft version and provider profile in any test fixture; monitor the Datatracker for changes.

References:
- [RFC 9943](https://www.rfc-editor.org/rfc/rfc9943)
- [SCITT working-group document status](https://datatracker.ietf.org/wg/scitt/documents/)
- [SCRAPI draft-11](https://datatracker.ietf.org/doc/html/draft-ietf-scitt-scrapi-11)
