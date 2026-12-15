# Multi-Domain Regulatory and Environmental Intelligence Architecture

**Status:** Proposed architecture; implementation is incremental and gated  
**Scope:** ZQM Observatory  
**Dependency:** Canonical regulatory graph and source-rights work in PRs #100–#102  
**Last updated:** 2026-12-15

## 1. Purpose

Extend the Authority → Source → Case → Record → Event model into a provenance-first system that compares regulatory intent with independently observed environmental and infrastructure conditions.

Evidence domains:

1. Regulatory and administrative records: permits, applications, inspections, decisions, enforcement, notices, and docket materials.
2. OSINT: public corporate filings, legal-entity identifiers, public notices, administrative dockets, and organizational records.
3. GEOINT / Earth observation: satellite and aerial imagery, elevation products, land-cover observations, and derived change indicators.
4. Public telemetry and infrastructure observations: hydrology, water quality, tides, weather, buoy observations, public AIS products, and public infrastructure licensing records.

The term SIGINT is not used for ordinary public telemetry. Observatory will not intercept private communications, collect non-public RF traffic, decode private communications, or expose sensitive operational frequencies. Public telemetry and licensed infrastructure registries have their own source-specific restrictions.

The architecture is federated and non-hierarchical. Overlapping authorities and evidence sources can relate to a matter without implying that one authority controls another or that co-location proves common identity.

## 2. Canonical graph and evidence model

The existing five core entities remain:

- **Authority** — a body with a defined mandate, program, and versioned geographic coverage.
- **Source** — a particular endpoint, catalog, publication, archive, or telemetry feed.
- **Case** — a regulatory or administrative matter within one authority's system.
- **Record** — a source-native artifact or separately typed derived observation.
- **Event** — a dated assertion or state transition associated with a record.

The relationship edge table connects records and cases only when evidence supports the relationship. Spatial co-occurrence is not identity.

### 2.1 Record classes

Use explicit record types:

- Regulatory: permit, application, inspection, decision, enforcement, public_notice, docket_filing.
- OSINT: corporate_entity, corporate_filing, ownership_assertion.
- GEOINT: remote_sensing_observation, land_cover_observation, elevation_observation.
- Telemetry: hydrologic_observation, water_quality_observation, coastal_observation, vessel_activity_observation, infrastructure_registry_observation.

A derived observation is not an agency action. It must never be rendered as a permit, violation, compliance determination, or agency finding.

### 2.2 Event semantics

Events describe what a source or Observatory observed, not what the system wishes were true.

Examples include public_notice_published, corporate_filing_recorded, imagery_acquired, spectral_change_candidate_detected, water_level_threshold_crossed, and vessel_position_observed.

Events carry observation time, retrieval time, source identity, processing version, and evidence references. A model-generated hypothesis is a separate assertion with its own provenance and confidence, never silently promoted to a source fact.

### 2.3 Relationship assertions

Recommended relationship types:

- explicit_cross_reference
- same_project_verified
- corporate_parent_assertion
- corporate_officer_or_agent_association
- sequential_dependency
- downstream_hydrologic_connection
- spatial_co_occurrence
- temporal_co_occurrence
- geoint_change_near_record

Every edge records assertion method, supporting evidence, confidence, reviewer/status, and validity interval where applicable. Probabilistic entity resolution creates candidate edges only. It does not merge cases or rewrite native identifiers. Spatial-only edges cannot be marked as verified identity.

## 3. Source domains and candidate systems

All sources below are discovery candidates until independently verified and reviewed. Inclusion here does not authorize access, collection, storage, transformation, publication, or commercial reuse.

### 3.1 OSINT

Candidate source families:

- Florida Division of Corporations (Sunbiz) public entity search and officially documented bulk products, if any.
- GLEIF public LEI data and API.
- SEC EDGAR submissions and company facts.
- Federal Register API and official agency public-notice feeds.
- Florida public-notice publishers and agency notice pages.
- Florida Division of Administrative Hearings and other official public docket systems.
- CourtListener and other court-data aggregators, subject to their own terms and upstream-source rights.

Controls:

- Do not assume an SFTP or bulk feed is publicly available, complete, current, or licensed for bulk reuse until official documentation and access conditions are verified.
- Keep corporate entities separate from natural persons. Do not build people-search profiles or infer beneficial ownership from registered-agent, officer, or mailing-address coincidences.
- Do not ingest residential addresses of natural persons into public products. Apply source-specific privacy review and minimization before internal retention as well.
- Use stable registry-native identifiers, such as document numbers or LEIs, when legitimately available. EIN/FEI values are sensitive identifiers and are not generally publishable crosswalk keys.
- Ownership/control edges require explicit filing evidence and effective dates. Registered agent, officer, mailing address, and shared service-provider relationships are not proof of ownership.
- Public notice feeds are early-warning signals, not proof that an application was accepted, a permit issued, or a project proceeded.

### 3.2 GEOINT and Earth observation

Candidate source families:

- Copernicus Sentinel-1 and Sentinel-2 through official or documented STAC catalogs.
- Landsat through USGS/NASA distribution.
- USDA NAIP, subject to acquisition availability, licensing, and vintage.
- NOAA C-CAP and coastal products.
- USGS 3DEP elevation products and NOAA coastal/topobathymetric elevation products.
- Authoritative wetlands, hydrography, land-cover, and watershed datasets.

Processing stack candidates:

- pystac-client, odc-stac, stackstac, xarray, rioxarray, GDAL, Rasterio.
- HyRiver components (pynhd, py3dep, pygeohydro, dataretrieval), after verifying current maintenance, API behavior, and licenses.
- WhiteboxTools and other documented terrain/hydrology algorithms.
- DuckDB Spatial / PostGIS for indexing and spatial analysis.

Every observation records catalog, collection, item and asset identifiers; asset-level license/rights and attribution; acquisition time; processing baseline; platform/sensor; bands/polarization; native CRS; affine transform; resolution; nodata and quality masks; exact area of analysis; algorithm/configuration version; and input/output checksums where practical.

Change detection must compare suitable seasons, sensor modes, resolutions, and quality masks. It must account for cloud/shadow, tide, water level, phenology, agricultural cycles, construction staging, sensor geometry, and classification error. Sentinel-1 and Sentinel-2 observations are not interchangeable; nominal revisit intervals do not guarantee usable coverage.

A derived change is labeled candidate/anomaly, not violation. It requires analyst review and corroborating evidence before escalation. Observatory does not make legal wetland delineations, jurisdictional determinations, engineering certifications, or enforcement findings.

### 3.3 Public telemetry and infrastructure observations

Candidate source families:

- USGS NWIS instantaneous values and groundwater observations.
- Water management district real-time telemetry, where officially documented.
- NOAA CO-OPS, NDBC, and other public oceanographic/weather observations.
- NOAA MarineCadastre AIS historical products, subject to data vintage and license.
- FCC ULS and Antenna Structure Registration public records.
- OpenSky or other aircraft datasets only after reviewing access terms, redistribution restrictions, privacy implications, and coverage limitations.

Controls:

- Model sensor identity, station metadata, units, datum, sampling interval, quality flags, calibration, and missingness.
- Preserve time zones and convert to UTC without discarding source-reported timestamps.
- Do not infer a permit violation from a nearby gauge, vessel track, aircraft track, or threshold exceedance.
- AIS and ADS-B coverage is incomplete and may be delayed, filtered, or unavailable. Absence of a track is not evidence of absence of activity.
- Public FCC licensing records do not authorize disclosure of sensitive network topology or operational details. Never publish sensitive frequencies, inferred SCADA topology, or security-relevant facility relationships.
- Do not collect private RF communications or attempt to identify private individuals from telemetry.

## 4. Rights, privacy, and source onboarding

The source-rights registry remains authoritative. Every source starts unapproved and remains blocked until a documented, source-specific review authorizes each intended operation.

Evaluate separately:

- discovery and metadata retrieval;
- automated capture;
- raw internal storage and retention;
- normalization and transformation;
- spatial joins and cross-source linkage;
- ephemeral document/fact extraction;
- public metadata display;
- public geometry/data distribution;
- raw attachment redistribution;
- derived-data redistribution;
- commercial use.

A public endpoint does not imply blanket permission for every operation. A public-record designation does not eliminate third-party copyright, privacy exemptions, contractual terms, database rights, or sensitive-location risks. No blanket CC BY 4.0 license is assigned to aggregated Observatory data unless the rights basis is documented for each component and output.

### 4.1 Privacy and sensitive data

- Apply data minimization before retention, not only before export.
- Keep source-native restricted attributes in controlled storage only when retention is authorized and necessary.
- Separate public projections from raw/internal records.
- Review protected-person data, shielded parcels, home addresses, sensitive species locations, cultural resources, critical infrastructure, and mosaic/re-identification risk.
- Do not publish exact sensitive species or cultural-resource locations by default.
- Do not create public beneficial-ownership assertions about natural persons absent a specific lawful, reviewed basis.
- Treat critical-infrastructure exclusion geometries as restricted controls, not public map layers.

### 4.2 Document processing

Ephemeral processing is not an automatic copyright or privacy exemption. Before extracting facts from a document, the source's rights assessment must authorize retrieval and the intended processing. Use isolated temporary storage, disable outbound model calls, avoid training on source documents, retain only permitted extracted facts and provenance, and securely remove temporary binaries. If processing rights are unknown, link to the official source rather than fetching or extracting the document.

### 4.3 Operational stewardship

- One in-flight request per host unless source-specific review explicitly permits otherwise.
- Honor documented rate limits, Retry-After, availability windows, and agency stop signals.
- Prefer official bulk products over repeated portal queries.
- Use caching, conditional requests, incremental updates, and bounded pages.
- Do not bypass authentication, CAPTCHA, access controls, blocks, or unlinked-ID protections.
- A server availability window or pagination behavior is not verified until checked against current official metadata/documentation.

## 5. Processing architecture

1. **Discovery registry** — catalog authorities, source candidates, program coverage, endpoints, and discovery evidence.
2. **Rights gate** — evaluate the source and specific operation; default deny.
3. **Acquisition adapter** — source-specific client with bounded requests, caching, retries, and stop conditions.
4. **Immutable evidence envelope** — source identifiers, request parameters (excluding secrets), retrieval timestamp, source timestamp, response hash, license/terms evidence, and acquisition software version.
5. **Quarantine and validation** — schema checks, CRS checks, duplicate detection, privacy classification, and data-quality checks.
6. **Canonicalization** — create Case/Record/Event objects without overwriting native identifiers or source-native values.
7. **Derived analysis** — entity resolution, watershed tracing, remote-sensing change detection, telemetry thresholds, and spatial/temporal correlation.
8. **Human review** — resolve candidate assertions and approve sensitive/public outputs.
9. **Publication** — generate only rights-cleared public projections with lineage, caveats, and source attribution.

Each stage must be independently replayable from retained authorized evidence. A failed rights check must block the operation before network retrieval or data persistence.

## 6. Storage and delivery

- PostgreSQL/PostGIS is the authoritative operational store for canonical entities, relationships, and versioned vector geometries.
- DuckDB is the reproducible analytical engine for local/embedded analysis and GeoParquet processing.
- GeoParquet is a distribution format only for outputs whose rights and privacy review permits distribution.
- STAC catalogs describe raster/vector assets with item/asset-level provenance and licensing.
- H3 may be used as a derived spatial index for aggregation and query acceleration; it is not a replacement for source geometry or authoritative boundaries.
- Graph traversal may initially use relational recursive queries or DuckDB graph extensions. Add a separate graph database only when measured workload justifies operational complexity.
- Public browser experiences query approved projections and never expose raw restricted source tables.

Do not add TimescaleDB, KùzuDB, Sedona, Marquez, DVC, or other infrastructure solely because it appears in a reference architecture. Adopt components only after a measured requirement, license review, maintenance review, and operating-cost assessment.

## 7. Florida proving-ground sequence

The first implementation remains Florida environmental and water-management intelligence, with Volusia County / New Smyrna Beach as the local proving ground and SJRWMD/FDEP as the initial regional/state scope.

### Milestone A — canonical graph and source governance

- Complete PR #100–#102 review and dependency validation.
- Execute DDL in disposable PostGIS and test migrations, constraints, indexes, rollback, and clean initialization.
- Verify JSON Schema, Pydantic models, SQL constraints, and source-rights validator express the same rules.
- Keep all newly discovered sources blocked pending review.

### Milestone B — one vertical slice using an already-reviewed source

- Select one source only after confirming its exact operation permissions.
- Acquire only a small, bounded, documented sample if authorized.
- Preserve source-native payload/geometry and provenance.
- Demonstrate Case/Record/Event mapping and replay.
- Do not use candidate endpoints in PR #102 as if they were approved.

### Milestone C — downstream hydrology and telemetry

- Add authoritative HUC/watershed and hydrography layers with source vintages.
- Trace upstream/downstream connectivity with network topology, not simple Euclidean proximity.
- Add a small number of verified gauge series and unit/quality tests.
- Represent relationships as hydrologic context, not proof of permit impact.

### Milestone D — remote-sensing change candidates

- Start with a single, rights-cleared STAC collection and one reproducible change method.
- Establish baseline/seasonal controls, quality masks, minimum mapping unit, and false-positive evaluation.
- Compare against known reference areas and analyst-reviewed examples.
- Publish only reviewed outputs with uncertainty and limitations.

### Milestone E — OSINT crosswalks and notices

- Begin with corporate registry identifiers and public notice sources whose terms and access methods are verified.
- Keep natural-person data out of public entity resolution.
- Add candidate edges with explicit filing references; require human review for ownership/control claims.

### Milestone F — expand statewide and nationally

- Add remaining WMDs, state agencies, federal agencies, counties, and municipalities only through the same authority/source/rights workflow.
- Measure coverage by agency, program, record class, time period, and known exclusions.
- Do not describe the result as a complete mirror without a defensible completeness inventory.

## 8. Acceptance criteria

A domain adapter is not production-ready until:

1. Authority and source identity are documented and versioned.
2. Source endpoint and protocol are verified from official documentation or metadata.
3. Rights are approved for each operation the adapter performs.
4. Privacy and sensitive-location controls are tested.
5. Rate limits, availability windows, pagination, retries, and stop conditions are documented and tested.
6. Source-native identifiers, attributes, geometry, CRS, and timestamps are preserved where authorized.
7. Canonical mapping is deterministic and schema-validated.
8. Provenance and lineage are sufficient to reproduce each output.
9. False-positive, missing-data, and source-coverage limitations are documented.
10. Public output is generated from a reviewed projection, not directly from raw acquisition tables.
11. Tests include malformed responses, schema drift, duplicate/revised records, deletion/withdrawal handling, and rights revocation.
12. No production deployment or recurring acquisition is enabled without explicit release approval.

## 9. Explicit non-goals

- No private communications interception or covert collection.
- No automated declaration of legal violations or permit noncompliance.
- No automatic merging of cases based solely on location, shared agent, or fuzzy similarity.
- No blanket assertion that all public records are freely redistributable.
- No blanket CC BY 4.0 license over third-party data.
- No unauthorized access, CAPTCHA bypass, credential creation, hidden-record enumeration, or rate-limit evasion.
- No public exposure of protected personal data, sensitive species locations, or critical-infrastructure security details.
- No new recurring infrastructure expense without approval.

## 10. Relationship to the ZQM ecosystem

- **ZQM Computing** supplies reproducible execution, geospatial infrastructure, and operational tooling.
- **ZQM Labs** prototypes and validates reusable algorithms, tests, and agent workflows.
- **ZQM Observatory** applies reviewed components to source-governed regulatory and environmental evidence.

The three projects remain distinct. Observatory may consume published, versioned components from Computing and Labs, but production behavior must be pinned to reviewed versions with explicit dependency and release evidence.
