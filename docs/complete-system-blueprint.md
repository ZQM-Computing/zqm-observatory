# Observatory complete-system blueprint

**Status:** architecture and product blueprint; not a release authorization.  
**Prepared:** 2026-12-15  
**Scope:** ZQM Observatory, including the existing five-workspace spatial workbench and the Permit Intelligence implementation in `developing/permit-intelligence`.  
**Product direction:** a nationwide, source-first observatory for public records, permitting activity, spatial context, and evidence-backed intelligence.

This document separates verified code and dated evidence from proposed capabilities. A file, passing test, local service, public descriptive page, or staged export is not proof that a feature is deployed, continuously operating, complete, factually correct, or authorized for publication.

## 1. Executive product definition

ZQM Observatory should become a unified geospatial and public-record intelligence environment. It should let a person move from a place, parcel, project, permit, agency, document, event, or question to a traceable explanation of what the authoritative sources say, what changed, what is spatially related, what is unknown, and what action or further review may be warranted.

Permit Intelligence is a major domain capability within Observatory, not a separate product. Its job is to discover and track permitting records directly from issuing and maintaining authorities across:

- Local governments: municipalities, counties, parishes, boroughs, townships, and other legally constituted local units.
- Regional and special-purpose authorities: water management districts, air districts, watershed and flood authorities, ports, regional planning bodies, utilities, and similar entities.
- State and territorial authorities: environmental, natural-resource, transportation, building, land-use, water, and other permitting programs.
- Federal authorities: departments, agencies, bureaus, regulatory programs, and public dockets.
- Tribal authorities: a separately modeled jurisdiction class, respecting each authority's sovereignty, source terms, and applicable access rules.

The target is comprehensive discovery and sustained tracking within explicitly measured scopes. It is not a promise that every permit, attachment, historical event, or jurisdiction can be obtained automatically. An inaccessible, non-digitized, exempt, or unindexed record must remain a visible coverage limitation.

### Product promise

One place to understand the public record of a place or project, with the original source, retrieval time, evidence, spatial context, change history, and uncertainty always visible.

### Primary user groups

1. Residents, property owners, journalists, researchers, and community organizations who need to understand activity near a location.
2. Environmental, civil, engineering, planning, land-use, and infrastructure consultants who monitor permit files, application status, technical requests, and project changes.
3. Developers, utilities, infrastructure owners, and project teams who need to understand regulatory pathways, related approvals, constraints, and schedules.
4. Government and institutional analysts who need cross-agency discovery, source comparison, and auditable research.
5. Geospatial practitioners who need to prepare data, run spatial analysis, validate sources, and create reproducible outputs.

Different users require different permissions and views over a shared evidence model. Public agency records do not automatically become private customer data, and customer workspaces must not expose confidential uploads to other tenants.

## 2. System model: one evidence graph, multiple products

The system should be organized around linked, versioned evidence rather than a collection of disconnected dashboards.

```text
                 AUTHORITATIVE PUBLIC SOURCES
 Local | Regional | State | Tribal | Federal
 Portals | APIs | GIS | Dockets | Notices | Bulk files
                         |
                         v
              AUTHORITY & SOURCE REGISTRY
 Jurisdictions - Authorities - Programs - Systems - Terms
                         |
                         v
               COLLECTION CONTROL PLANE
 Discovery | Adapters | Schedules | Politeness | Run ledger
                         |
                         v
                EVIDENCE / RECORD PLANE
 Source records | Documents | Events | Versions | Provenance
                         |
             +-----------+------------+
             |                        |
             v                        v
      SPATIAL CONTEXT            INTELLIGENCE PIPELINE
 Parcels / boundaries          Classification / extraction
 Flood / wetlands              Entity & project resolution
 Watersheds / land use         RAI & condition reconciliation
 Infrastructure                Change / trend / signals
             |                        |
             +-----------+------------+
                         |
                         v
                UNIFIED OBSERVATORY API
 Search | Map | Record graph | Alerts | Reports | Exports
                         |
          +--------------+----------------+
          |              |                |
          v              v                v
      Public app    Professional work   Analyst tools
      and briefs    queues / monitoring  data prep / API
```text

The graph is not a simple jurisdiction tree. A property may lie inside a city, county, water district, watershed, flood zone, tribal interest area, and multiple state/federal program footprints. Agencies may share portals, vendors, or data models. A single project may have multiple application IDs, permits, revisions, and related authorizations. Model these relationships explicitly rather than assuming one authority or one permit number per project.

### Core object families

| Object | Purpose |
|---|---|
| Jurisdiction | Legal/administrative geography and its effective dates |
| Authority | Issuing, reviewing, maintaining, or enforcing organization |
| Program | Regulatory program administered by an authority |
| Source system | Portal, API, GIS service, docket, document repository, or feed |
| Source record | Exact source-native record with stable native identifiers |
| Permit / authorization | Cross-source Observatory concept linking one or more source records |
| Application / project | Project-level grouping, retaining distinct application and permit identities |
| Event | Application, receipt, completeness, review, RAI, response, decision, issuance, amendment, renewal, expiration, transfer, inspection, enforcement, withdrawal, or other source-stated event |
| Document | Source-native document or attachment metadata and, where permitted, original bytes |
| Party / entity | Applicant, permittee, agency, consultant, engineer, agent, contractor, landowner, or other explicitly evidenced role |
| Spatial feature | Source geometry, parcel, project boundary, watershed, wetland, flood zone, facility, or other mapped object |
| Derived claim | An Observatory interpretation linked to exact supporting source fields/documents |
| Collection run | Accounted attempt with timing, counts, failures, access decisions, and coverage effects |
| Review decision | Human rights, exemption, factual, quality, or publication review with reviewer and evidence |

A source record is not the same thing as a normalized permit. A project is not the same thing as a permit. A document is not the same thing as extracted text. A derived claim is not an agency statement. The UI and API must preserve these distinctions.

## 3. Audit of pre-existing Observatory workspaces

The current `main` branch contains a connected five-workspace browser application and an optional private Python service. It is an engineering prototype, not a live national data service. Starter Providence records are invented. The application is useful as the user-facing spatial workbench and should be integrated with Permit Intelligence rather than replaced.

### 3.1 MapExplain — question and explanation workspace

### Implemented now — 3.1

- Deterministic, project-aware question parsing over named project layers.
- Supported operations include showing a layer, within/beyond distance, nearest/farthest ranking, and counting points in polygon zones.
- Results are presented as map, records, calculation steps, source/method lineage, and exportable outputs.
- Saving an answer creates a derived project layer.
- Strict grammar rejects unsupported or compound questions rather than inventing intent.

### Current limits — 3.1

- This is not a general conversational AI system and does not call an LLM.
- Distances are straight-line haversine distances, not road, walking, hydrologic, or travel-time routes.
- Counts are point-in-polygon; MultiPolygon and some boundary semantics remain bounded.
- No live source catalog, arbitrary joins, arbitrary SQL, or public sharing.

### Complete-system direction — 3.1

- A natural-language interface over the unified record and spatial graph: “What permits have been applied for within two miles of this parcel since last year?”, “Which projects have new agency requests?”, “Show all authorizations affecting this watershed.”
- Every answer should expose query interpretation, selected sources, filters, date range, spatial predicate, CRS, joins, calculations, and excluded/inaccessible sources.
- Support structured follow-up, saved queries, comparison, alerts, and reproducible query plans.
- Keep deterministic query execution and explicit query plans beneath any AI interpretation. AI may translate a question into a typed plan; it must not silently execute arbitrary code or turn weak evidence into fact.

### 3.2 Data Prep — ingestion and interoperability

### Implemented now — 3.2

- Browser import for bounded CSV, GeoJSON, basic KML, and GPX.
- Schema/geometry preview, explicit normalization, ring closure, rejected-record handling, and browser EPSG:4326/3857 conversion.
- Private service conversion for Shapefile ZIP, GeoPackage, KML/KMZ, GPX, CRS conversion, and GEOS-based repair.
- Explicit source CRS, repair, and drop-invalid choices; diagnostics and conversion limits.
- GeoJSON/CSV and private GeoPackage exports.

### Current limits — 3.2

- Small file and feature budgets; no raster pipeline or broad ETL.
- Format conversion can flatten schemas, generate IDs, or omit styling.
- Unknown CRS is not guessed; conversion success does not prove source rights or factual validity.
- This is a user-driven preparation workspace, not the automated government-source ingestion engine.

### Complete-system direction — 3.2

- Add a source connector catalog, repeatable import recipes, schema mapping, field-level lineage, validation profiles, and reusable transformation pipelines.
- Support larger vector/raster/point-cloud/imagery workflows through queued server-side jobs, with explicit resource limits and audit logs.
- Add source version comparison, geometry/attribute QA, topology checks, coordinate transformation provenance, and reversible transformation history.
- Permit Intelligence adapters should use the same validated ingestion and provenance contracts, but must not rely on browser uploads for unattended collection.

### 3.3 Field Collection — field observations and review

### Implemented now — 3.3

- Configurable reference fields and required flags.
- Conditional urgent follow-up rule.
- Manual/GPS point capture, device-reported accuracy, resized/re-encoded photos, IndexedDB persistence, and local review queue.
- Explicit review and manual sync behavior.

### Current limits — 3.3

- It is not a survey-grade field application, not a background sync service, and not a general-purpose mobile GIS.
- Device GPS accuracy is metadata, not a guarantee of positional accuracy.
- Project storage and sync are bounded; no live multiplayer editing.

### Complete-system direction — 3.3

- Add configurable field forms, attachments, observation types, offline basemaps where licensing permits, GPS track only when explicitly authorized, team assignments, and conflict-aware sync.
- For permits, use field observations as separately sourced evidence: site visit date, observer, method, location accuracy, photos, and review state. Never silently merge an observation into an agency record.
- Support inspection checklists and condition observations without implying they are official agency inspections.

### 3.4 Coverage Analysis — demand, supply, and gap analysis

### Implemented now — 3.4

- Point-based demand/supply analysis, radii, demand weights, configurable scoring weights, ranked results, saved supply scenarios, and transparent formula.
- Results preserve full records and input-layer lineage.

### Current limits — 3.4

- Bounded spatial model, not a general optimization engine.
- Overlapping zones may count a point more than once; network accessibility and service areas are not inferred.
- Example use is service coverage, not regulatory coverage.

### Complete-system direction — 3.4

- Generalize to permit-source coverage: authority/program coverage, date-range coverage, document completeness, retrieval freshness, geometry availability, and source access state.
- Add service-area/network analysis only with real network data and a named routing method.
- Add coverage-gap dashboards to identify unmonitored authorities, missing permit classes, stale source feeds, missing documents, and incomplete historic windows.
- Preserve the distinction between a geographic gap and an absence of permits.

### 3.5 Map Workspace — editing, review, and collaboration

### Implemented now — 3.5

- Layer visibility/color, attribute text filters, point/line/polygon drawing, attribute edits, review notes, deletion with local restoration, CSV/GeoJSON exports.
- Feature-specific drafts and shared project map.
- Local history, recovery copies, portable project bundles, and optional private shared-project sync with revision-aware conflict review.

### Current limits — 3.5

- Local project model and 2,000-feature / 30-layer / 8 MB project budgets.
- No full cartographic authoring, enterprise role model, or real-time collaboration.
- User-drawn geometry is not authoritative source geometry.

### Complete-system direction — 3.5

- Make this the common map canvas for permits, applications, parcels, agency jurisdictions, documents with mapped footprints, environmental layers, infrastructure, and field observations.
- Add saved map views, temporal comparison, source/authority overlays, selection cross-highlighting, layer groups, map annotations, print layouts, and reproducible map exports.
- Distinguish source geometry, derived geometry, user markup, and illustrative geometry with unmistakable styling and metadata.

### 3.6 Shared project model and private service

### Implemented now — 3.6 Shared project model and private service

- Shared layer/project model, source descriptors, operation history, IndexedDB persistence, recovery copies, project validation, export/import, and manual push/pull.
- Optional private Python service provides bearer-token-authenticated project storage and vector prep/export; Origin checks, bounded payloads, compare-and-swap revisions, idempotent operations, and conflict handling are implemented and tested.
- Tokens are memory-only in the browser; service binds to loopback by default.

### Current limits — 3.6 Shared project model and private service

- The service is not a national data API, not a multi-tenant SaaS identity system, and not a public-facing source gateway.
- The current project sync contract is not a replacement for immutable source-record storage or a relational permit/evidence graph.

### Complete-system direction — 3.6 Shared project model and private service

- Keep the workspace project model for user-owned analysis and draft work.
- Introduce a separate authoritative Observatory data API backed by a production-grade evidence store.
- Connect projects to public Observatory records through references, not copied and mutable duplicates.
- Add user identity, tenant isolation, role-based access, quotas, retention, audit trails, and secure file handling before commercial multi-user deployment.

## 4. Audit of Permit Intelligence feature sets

The following describes the implementation found on `developing/permit-intelligence` and its dated inventory. It is not evidence that all code is integrated into `main`, that all collectors are enabled, or that all features are currently deployed. The inventory snapshot dated 2026-12-14 reported 258 passing tests; subsequent changes and actual service state require fresh validation.

### 4.1 Source collection and district adapters

### Implemented — 4.1 Source collection and district adapters

- Shared SJRWMD collector with robots checks, identifying user agent, per-host pacing/crawl-delay, bounded retry behavior, provenance timestamps, fixture replay, and monitor-run failure accounting.
- District adapter interface in `districts.py` and collectors for the five Florida water management districts.
- SJRWMD, SRWMD, and NWFWMD public document-index metadata collection through distinct district namespaces on the shared platform.
- NWFWMD project detail enrichment and receipt-notice discovery.
- SFWMD public ArcGIS ERP application/permit metadata collection.
- SWFWMD collector code is fail-closed / built dark pending source access and robots verification.
- Namespaced district permit identifiers and watchlist-based targeted monitoring.

### Actual limits — 4.1 Source collection and district adapters

- SJRWMD live metadata was verified against three explicitly named sequences (80, 23, and 97 document-index rows on 2026-12-13). That is not district-wide coverage.
- SRWMD and NWFWMD adapter behavior was live-verified for selected records, but the dated inventory reported zero corresponding permits loaded into the primary dashboard database.
- SFWMD document/RAI surfaces were login/bot-walled to the automated path; public ArcGIS metadata is not a substitute for document-level permit files.
- SWFWMD access was not verified; its collector remains disabled/fail-closed.
- SJRWMD/SRWMD/NWFWMD document download paths were disallowed by observed robots rules; the implementation is metadata-only for those paths.
- Live title-only rows are often `unknown` classification. Full-text RAI extraction cannot be claimed from metadata-only records.
- The current watchlist is not a jurisdiction inventory, and permit sequences are not safely enumerable merely because a portal exposes a search interface.

### Complete-system direction — 4.1 Source collection and district adapters

- A national source registry and authority/program catalog, not one collector per state hardcoded into a monolith.
- Adapter plugins implement a stable contract: discovery, targeted query, pagination, native-ID mapping, record retrieval, document enumeration, permitted document retrieval, incremental sync, source health, rights evidence, and parity report.
- Support APIs, GIS feature services, bulk datasets, public portals, notices, public dockets, and manually reviewed sources as distinct collection methods.
- Every adapter must declare source identity, allowed operations, request limits, schedule policy, expected fields, stable keys, pagination semantics, retention limits, and known blind spots.
- Add cross-source record resolution without erasing each agency's native identity.
- Make source health and coverage visible at national, state, jurisdiction, program, permit-type, and record/document levels.

### 4.2 Full permit-history inventory and document-index history

### Implemented code — 4.2 Full permit-history inventory and document-index history

- `history.py` introduces a separate SQLite history store, ArcGIS layer metadata/count/page client, paginated feature retrieval, page checkpoints, source/record deduplication, attribute hashes, geometry storage, backfill run accounting, coverage reports, and a document-index queue.
- Geometry is preserved at full detail as returned by the source; display simplification is a separate rendering concern.
- A separate inventory store prevents broad backfill from contaminating the smaller demo/monitor dashboard database.

### Current limits / verification required — 4.2 Full permit-history inventory and document-index history

- The module documentation refers to `docs/FULL_HISTORY.md`, which was not present in the inspected branch tree. That missing reference must be resolved.
- The source registry is populated through explicit registrations; code presence alone does not establish that the intended source catalog is loaded, all five districts were successfully backfilled, or historical records are complete.
- An ArcGIS current-inventory layer is not a historical status-event feed and not a document index. Backfill provides the source's currently exposed feature set, not necessarily the complete history of every permit ever issued.
- The history store and document queue require their own operational status, run receipts, retention policy, and reconciliation against the source totals.

### Complete-system direction — 4.2 Full permit-history inventory and document-index history

- Treat inventory snapshots, source event feeds, permit-file document indexes, and agency notices as separate evidence streams.
- Keep each backfill resumable, bounded, and independently auditable; record source totals and query scope, offsets, returned counts, rejects, and source changes.
- Add historical status reconstruction only when source evidence supports it. Do not synthesize past statuses from a current-state GIS layer.
- Expose date coverage and historical completeness by source/program, not a blanket “full history” label.

### 4.3 Document classification and document intelligence

### Implemented — 4.3 Document classification and document intelligence

- Heuristic classifier for RAI letters, substantive responses, partial responses, fee receipts, extension requests, administrative items, permit issuance, technical staff reports, plans, other, and unknown.
- Classifier returns confidence and human-readable reasons.
- Defensive fee gate: a fee receipt cannot be treated as a substantive response; body text is checked again during reconciliation.
- Document fingerprints detect new and revised entries.

### Current limits — 4.3 Document classification and document intelligence

- Classification is transparent keyword/structure logic, not a trained model; confidence is a judgment band, not a calibrated probability.
- Live metadata-only records may be classified from titles/comments only, and most such rows remain unknown.
- The current model does not yet provide a complete regulatory document ontology or robust cross-agency document-type mapping.

### Complete-system direction — 4.3 Document classification and document intelligence

- Expand to a versioned document ontology: application, completeness letter, public notice, RAI/request, response package, fee receipt, technical staff report, agency technical memo, permit/authorization, conditions, plans, exhibits, inspection, compliance, enforcement, modification, renewal, transfer, closure, and supporting correspondence.
- Store classification model/rule version, exact input fields, reasons, confidence band, review state, and correction history.
- Support human triage queues and active-learning feedback; keep original agency labels beside Observatory categories.
- Distinguish a file's existence, metadata availability, permitted download, stored original bytes, extracted text, and successful analysis as separate states.

### 4.4 RAI extraction, reconciliation, aging, and deadlines

### Implemented — 4.4 RAI extraction, reconciliation, aging, and deadlines

- RAI item extraction from numbered, bulleted, or explicit request sentences.
- Discipline classification for stormwater, wetlands/environmental, water quality/nutrients, geotechnical/karst, species/wildlife, floodplain, operations/maintenance, legal/administrative, and general.
- Deliverable phrase extraction and date/deadline parsing.
- Reconciliation of each RAI item against candidate response documents with verdicts: addresses, partially addresses, does not address, fee only.
- Item status does not become resolved until agency/human acceptance; fee receipts never close items.
- Analytics for aging, deadline reports, overdue items, extraction-quality reporting, and RAI timeline rendering.

### Current limits — 4.4 RAI extraction, reconciliation, aging, and deadlines

- RAI extraction and matching are heuristic, not LLM or human review.
- One discipline is stored; multi-discipline evidence is discarded.
- Generic keywords, negation, restarted numbering, cross-references, and deliverable regex defects can misclassify or create stray items.
- Deadlines may be absent or unanchored; aging may use retrieval date if no source date is available and must state that basis.
- The dated inventory showed 20 RAI items, all demo; 0 deadlines populated and no verified live RAI extraction. Do not describe this as demonstrated live RAI monitoring.

### Complete-system direction — 4.4 RAI extraction, reconciliation, aging, and deadlines

- Create a jurisdiction-neutral regulatory-request model, with RAI as one subtype; also track notices of deficiency, completeness requests, technical comments, public comments, information requests, and response deadlines.
- Preserve each source request as an immutable document/event; extract atomic obligations with exact passage/page/section anchors, responsible discipline, requested deliverable, deadline, and source wording.
- Reconcile responses at obligation level, not just document-to-document; support multiple response documents, partial packages, superseded versions, agency acceptance/rejection, and reopened issues.
- Use AI-assisted extraction only with source quotes, structured outputs, model/version disclosure, confidence calibration, deterministic validation, and human review for material status changes.
- Separate “response submitted,” “agency acknowledged,” “agency accepted,” and “requirement resolved.” These are not synonyms.
- Add workload, aging, deadline, and response-cycle analytics with transparent date basis and missing-data warnings.

### 4.5 Party, consultant, and project graph

### Implemented — 4.5 Party, consultant, and project graph

- Entity normalization and typed entities (firms, people, agencies, landowners, contractors).
- Relationship roles include applicant, fee payer, engineer, environmental consultant, agent, landowner, contractor, agency, and unknown.
- Text extraction proposes relationships; confidence below 0.7 is automatically uncertain.
- Sequence analytics can enrich graph from local fixture text.

### Current limits — 4.5 Party, consultant, and project graph

- Name normalization is simple; it does not resolve legal entities, subsidiaries, aliases, people, or conflicting records robustly.
- Relationship extraction is text-pattern based; weak edges are uncertain and should not be treated as fact.
- The Observatory public digest was designed to aggregate rather than publish individual-level profiles.

### Complete-system direction — 4.5 Party, consultant, and project graph

- Resolve organizations and agencies with source-backed identifiers, legal names, aliases, addresses, registration IDs, and time-bounded affiliations.
- Model role as a relationship with valid time, source evidence, confidence, and review state.
- Link project participants across permits and jurisdictions without conflating similarly named parties.
- Provide project/agency/consultant relationship views for professional workflows, while applying purpose limitation, privacy review, and role-based visibility. Do not create unsupported personal dossiers.

### 4.6 Evidence claims and human verification

### Implemented — 4.6 Evidence claims and human verification

- Claims tied to permit and source document, with retrieval date, confidence, and lifecycle states: extracted, verified, corrected, retired.
- Corrections and retirements remain visible; claims are not silently deleted.
- Reports expose provenance and confidence.

### Current limits — 4.6 Evidence claims and human verification

- Dated inventory showed 10 claims, all extracted; no verified/corrected/retired claims at that snapshot.
- Existing claim schema does not yet fully implement field-level citations and immutable source-version links.
- A confidence score is not evidence and is not a probability unless calibrated.

### Complete-system direction — 4.6 Evidence claims and human verification

- Every material claim cites exact record ID, source field, document ID, page/section/text span, source version, retrieval time, and method/model version.
- Add review assignments, reviewer identity, decision rationale, corrections, supersession, and appeal/reopen flow.
- Preserve both the source's exact statement and the Observatory's interpretation.
- Reports must show what is source-stated, machine-extracted, analyst-inferred, human-verified, disputed, or superseded.

### 4.7 Geospatial enrichment and site-map export

### Implemented — 4.7 Geospatial enrichment and site-map export

- Demo overlay generation for parcels, wetlands, flood zones, watersheds, and land use.
- Real-source interface placeholders for FEMA NFHL, USFWS NWI, county parcels, USGS watershed boundaries, and PostGIS overlays.
- Permit GeoJSON layer, district/permit geometry export, permit centroid points, and coverage summary.
- Site-map fetcher and ArcGIS source readers with robots/pacing controls and full-detail geometry policy.
- District boundaries and selected permit geometry were wired to public GIS sources in the dated implementation.

### Current limits — 4.7 Geospatial enrichment and site-map export

- Demo polygons are illustrative, not real parcel/wetland/flood data.
- Coordinates are not invented or silently geocoded.
- Permit geometry is source-specific and incomplete; a GIS boundary is not necessarily a surveyed project footprint or parcel boundary.
- The dated inventory and site-map docs identify geometry gaps for SRWMD, NWFWMD, and SWFWMD permits.
- Full-detail storage can be large; the map renderer must manage display performance without degrading the stored source geometry.

### Complete-system direction — 4.7 Geospatial enrichment and site-map export

- Spatially link permits to parcels, project boundaries, jurisdiction boundaries, wetlands, flood zones, watersheds, land use, protected resources, transportation, utilities, infrastructure, and imagery.
- Every overlay has source/date/scale/accuracy/CRS/rights and fit-for-purpose semantics.
- Add spatial predicates and intersection measurements with documented geodesic/planar method, units, and uncertainty.
- Provide map-first discovery, parcel/project dossiers, nearby permit timelines, watershed/cumulative context, and spatial change detection.
- Never equate proximity or intersection with a legal determination, environmental impact, permit requirement, or hazard conclusion.

### 4.8 Sequence timelines, status signals, and change detection

### Implemented — 4.8 Sequence timelines, status signals, and change detection

- Sequence-level timelines across permit sequences.
- Status signals are labeled stated or inferred with evidence IDs and rationale.
- Document change detection by fingerprint; status and condition change event types are modeled.
- Change feed compares snapshots and distinguishes baseline from subsequent change.

### Current limits — 4.8 Sequence timelines, status signals, and change detection

- The primary document change comparison uses title/fingerprint logic; title changes, duplicate titles, and source-specific IDs need stronger stable-key semantics.
- Historical backfill of current GIS inventories does not itself reconstruct historical event sequences.
- Snapshot diffs only compare observed snapshots; missed collection windows remain gaps.
- Inferred signals are not agency status.

### Complete-system direction — 4.8 Sequence timelines, status signals, and change detection

- Add event sourcing from source-native event IDs and dated observations.
- Maintain both source-effective time and Observatory-observed time.
- Detect new, revised, withdrawn, corrected, superseded, and removed-from-index documents without interpreting disappearance as deletion unless source semantics support it.
- Add source-to-source reconciliation and contradiction detection.
- Provide “what changed since my last visit?” and “what changed near this parcel?” with exact before/after evidence.

### 4.9 Opportunity radar and procurement signals

### Implemented — 4.9 Opportunity radar and procurement signals

- Demo opportunity records and keyword/timing score with written rationale.
- Stub interface for procurement opportunity retrieval.

### Current limits — 4.9 Opportunity radar and procurement signals

- No live procurement connector; sample rows are demo.
- Score is not validated probability, bid fit, or business recommendation.

### Complete-system direction — 4.9 Opportunity radar and procurement signals

- Track public procurement solicitations, consultant selections, notices of intent, public meeting agendas, public project plans, and source-published contracting signals.
- Link opportunities to geography, permit programs, projects, agencies, deadlines, and explicit source evidence.
- Separate procurement records from permits; relate them only when the evidence supports a link.
- Provide saved filters, due-date reminders, qualification checklists, and explainable relevance scoring. Do not auto-contact prospects.

### 4.10 Observatory products, snapshots, STAC, and digest

### Implemented — 4.10 Observatory products, snapshots, STAC, and digest

- GeoJSON layer exports, STAC-ready Catalog/Items, dated intelligence digest, machine-readable and Markdown change feeds, snapshot manifests, and repeatable local publishing.
- Snapshot history is versioned; same-day republishing creates a new revision rather than overwriting.
- Collection failures are included in product provenance and do not become “no change.”
- Open aggregate layer is separated in design from commercial monitoring/reconciliation workflows.

### Current limits — 4.10 Observatory products, snapshots, STAC, and digest

- “Publish” in this implementation means writing local files; it does not deploy or publish to the web.
- License status was UNDECIDED in the dated product snapshot.
- STAC-ready does not mean a live STAC API/catalog service.
- Snapshot outputs and bulk datasets were not approved for public redistribution.

### Complete-system direction — 4.10 Observatory products, snapshots, STAC, and digest

- Build a product registry and versioned data contracts for each public output.
- Publish only reviewed, rights-cleared projections through the approved production publisher.
- Provide OGC API Features/tiles and STAC only after actual services, authentication, caching, versioning, and operational monitoring exist.
- Public digest should focus on institutional/project/place activity and aggregates; professional/private dashboards can expose authorized record-level workflows.
- Every release should carry source manifest, coverage scope, QA, method, privacy review, rights decision, correction path, and signed release evidence.

### 4.11 Dashboard, API, reports, CLI, and operations

### Implemented — 4.11 Dashboard, API, reports, CLI, and operations

- Standard-library local/tailnet dashboard with permit search/list, permit detail, monitor health, document classification, RAI reconciliation, graph, geo overlay, and claims.
- JSON endpoints for permit search/detail and monitor status.
- Markdown/HTML/JSON evidence report export.
- CLI verbs for init, seed, ingest, monitor, serve, report, analyze, publish, export, and history backfill/status/document-index queue operations.
- Watchlist-driven monitoring and scheduling/CIO registration proposals.

### Current limits — 4.11 Dashboard, API, reports, CLI, and operations

- The local dashboard was designed as a single-user internal tool; the inventory explicitly says no app-level auth. It must not be exposed as a public or multi-tenant service in this form.
- The daily monitor schedule and CIO registration proposals are separate operational decisions; documentation alone does not prove a scheduled run.
- The dated inventory recorded a monitor definition but did not have a confirmed scheduled-run receipt at the time of that audit.
- A command or test does not prove a live service, successful scheduled execution, or public deployment.

### Complete-system direction — 4.11 Dashboard, API, reports, CLI, and operations

- Move the dashboard into the main Observatory app as a first-class Permit Intelligence section.
- Replace direct SQLite/dashboard coupling with a versioned authenticated API.
- Add user/tenant access control, saved searches, subscriptions, alert rules, review queues, export jobs, audit logs, and operational health.
- Keep collector infrastructure private; expose only reviewed projections through a dedicated boundary.
- Add run-level metrics: sources due, attempted, succeeded, partial, failed, records new/changed, docs discovered/retrieved, rejected rows, rate-limit events, schema drift, and stale coverage.

## 5. Unified application: complete user experience

The five existing workspaces should remain available as general-purpose spatial work tools. Permit Intelligence becomes a domain module in the same shell, sharing map, project, source, and analysis primitives.

### Primary navigation proposal

1. **Overview** — watchlist activity, recently changed records, source health, coverage gaps, saved alerts, and work queue.
2. **Permit Search** — universal search by permit/application/native ID, project, address, parcel, authority, applicant/organization, program, status, event, document, and map extent.
3. **Permit / Project Dossier** — canonical identity, all linked source records, agencies, application/permit numbers, event timeline, document list, spatial footprint, parties, conditions, RAI obligations, source coverage, and export.
4. **Map & Spatial Explorer** — multi-layer national map, jurisdiction overlays, permit clusters, parcel selection, temporal filters, geometry provenance, spatial queries.
5. **Documents & Obligations** — document viewer/index, classification review, extracted passages, RAI/technical request items, response reconciliation, deadlines, acceptance states.
6. **Agency & Program Directory** — authority profiles, programs, source systems, source status, access methods, known gaps, and jurisdiction footprint.
7. **Monitoring & Alerts** — saved queries, new/revised records, status events, RAI/deadline changes, source failures, stale feeds, and coverage changes.
8. **Relationships & Signals** — project/organization/agency links, public procurement signals, public notices, and evidence-backed connections.
9. **Analysis & Workspaces** — MapExplain, Data Prep, Field Collection, Coverage Analysis, Map Workspace, report builder, and reusable analysis recipes.
10. **Reports & Exports** — evidence-backed dossiers, permit comparisons, source coverage reports, map packages, CSV/GeoJSON/GeoPackage/JSON, and release-ready public products.
11. **Sources & Methods** — source registry, collection methods, rights and exemption decisions, data dictionary, QA status, model/rule versions, corrections, and change log.
12. **Administration** — tenants, users, roles, source schedules, adapter health, retention, quotas, audit, and release controls.

### Key user journeys

### A. Search an address or parcel — Key user journeys

- Resolve the location to authoritative parcel(s) only where a permitted parcel source exists.
- Identify intersecting jurisdiction boundaries and relevant authority/program footprints.
- Search linked permit sources within the parcel and configurable buffers.
- Show all source results, including partial, inaccessible, and not-yet-integrated sources.
- Distinguish a permit boundary, parcel boundary, applicant-provided location map, and approximate geocoded location.
- Present source record IDs, status, last checked, documents, events, and spatial relationship method.

### B. Follow a permit — Key user journeys

- Subscribe to a source-native permit/application identity or linked project.
- Monitor source record and document index.
- Detect status/document/condition changes.
- Show the exact source evidence and before/after values.
- Notify only on configured, meaningful changes; include collection health so silence is never interpreted as no activity.

### C. Understand an RAI or technical request — Key user journeys

- Open the original request document and source passage.
- View extracted obligations with discipline, deliverable, date basis, deadline, and confidence.
- Match response documents to individual obligations.
- Show fee receipts, partial responses, unsupported matches, and missing evidence distinctly.
- Record human review and agency acceptance without overwriting the source record.

### D. Understand a place — Key user journeys

- Select a parcel, watershed, project area, or map location.
- See nearby and intersecting permits, related agencies, regulatory programs, public notices, and changes over time.
- Overlay flood, wetland, land-use, conservation, transportation, infrastructure, and other relevant layers with date and accuracy context.
- State clearly when data is missing, stale, blocked, or not authoritative for the question.

### E. Research an authority — Key user journeys

- Inspect its jurisdiction, programs, permit taxonomy, source portals, data endpoints, public notice channels, and coverage history.
- See exactly what Observatory has collected, what it has not, and why.
- Review adapter version, recent run results, schema drift, terms/robots evidence, and source contacts for lawful access questions.

### F. Produce an auditable report — Key user journeys

- Define scope, time range, authorities, query, and spatial method.
- Include source records and source excerpts, retrieval dates, missing-source disclosure, and derived claim labels.
- Export reproducible tables/maps with limitations and correction references.
- Require human approval for any public-facing release.

## 6. National coverage architecture

### 6.1 Authority and jurisdiction discovery

Build a national authority registry before scaling collectors. The U.S. Census Bureau distinguishes legal/administrative government units from statistical geographies; its hierarchy and codes are useful reference material, but they do not describe every regulatory service area or special-purpose authority. Observatory must therefore combine government-unit references with agency-maintained jurisdiction maps, program footprints, and source-specific authority relationships.

The authority registry should include:
- Stable Observatory ID and source-native IDs.
- Official name, acronym, aliases, authority type, government level, parent/related entities.
- Legal/administrative jurisdiction geometry and effective dates, where published.
- Program list, permit types, statutory/regulatory references where sourced, and delegated/partner relationships.
- Official web domain, source portals, APIs, GIS services, bulk files, dockets, notices, and records-request instructions.
- Access classification, robots posture, terms/license evidence, permitted operations, and review date.
- Adapter owner/version, collection cadence, last success, source freshness, and coverage scope.

Do not infer jurisdiction solely from a Census county/city boundary. Regulatory districts, tribal lands, special districts, watersheds, and overlapping program footprints require their own identities and geometries.

### 6.2 Source registry and access policy

A source is a specific endpoint or dataset, not just an agency homepage. Each source record should declare:
- Publisher and authoritative owner.
- Exact URL/service/layer/API and source-native identifiers.
- Retrieval method: API, ArcGIS/OGC, bulk download, public portal, public docket, notice feed, or manual review.
- Authentication requirement and observed access behavior.
- Robots result by host/path and check date.
- Rate limits, crawl-delay, pagination, query caps, date retention, and service windows.
- Terms/license and separate permissions for automated capture, transformation, public display, raw redistribution, and derived redistribution.
- Privacy/exemption review state.
- Source schema, field mappings, stable key, modification semantics, and known limitations.

Never bypass authentication, CAPTCHA, robots disallow, rate limits, or access restrictions. A manual public-records request, agency permission, or customer-provided file is a separate, documented acquisition route—not a workaround to automated access restrictions.

### 6.3 Adapter contract

Every source adapter should implement a consistent interface, while retaining source-specific behavior:

- `discover(scope)`: find source-native records only through documented/allowed discovery.
- `query(scope, cursor)`: retrieve a bounded page and return next cursor, totals, and query scope.
- `get_record(native_id)`: retrieve the exact source record.
- `list_documents(native_id)`: enumerate source-native document metadata.
- `get_document(native_document_id)`: retrieve bytes only when permitted.
- `get_events(native_id)`: retrieve source-native event/history feed where available.
- `normalize(record)`: map to common fields while retaining raw payload and source labels.
- `health()`: verify source state without implying record completeness.
- `parity(scope)`: compare observed source IDs/counts/dates/fields to Observatory.
- `checkpoint()`: save resumable progress and exact query window.

Adapter output must include source ID, authority/program IDs, native record ID, native document ID, source URL, retrieved time, source update time where available, response status, query parameters/scope, completeness, access outcome, raw payload reference/hash, and adapter version.

### 6.4 Collection strategy

Use source-specific schedules and polite incremental collection. Prefer event feeds and modified-since APIs when documented; otherwise use bounded index polling, source change indicators, and periodic parity audits. Backfills must be separate from incremental monitoring. A source's advertised count, query result count, and Observatory indexed count should be compared where the service provides them.

Collection outcomes are not binary. Record complete-for-scope, partial, metadata-only, inaccessible, stale, not-checked, failed, and disabled separately. Do not silently delete an Observatory record because it disappears from a search result; investigate retention, source corrections, access changes, and pagination behavior first.

### 6.5 Coverage measurement

Measure coverage across dimensions:
- Jurisdiction and authority.
- Program and permit class.
- Record status and event type.
- Date range and historical depth.
- Record fields and source-native identifiers.
- Document metadata and document bytes/text.
- Spatial geometry availability and quality.
- Source freshness and run reliability.

“Complete” must always be qualified by a declared scope and parity evidence. A national coverage dashboard should show unknown/unmapped authorities as gaps, not as zero permits.

## 7. Canonical data and event architecture

### 7.1 Preserve source truth

Store original agency payloads immutably or in versioned content-addressed storage, subject to source rights and retention policy. Normalized fields are projections, never replacements. Keep the exact source label and value alongside normalized value and mapping version.

### 7.2 Identity and crosswalk

Permit numbers are not globally unique. Use a compound source identity:
`(authority_id, source_system_id, native_record_id, native_revision_id)`.
Documents use source-native document IDs where available; fallback identity must be explicit and collision-safe. Crosswalks link applications, permits, project IDs, revisions, parcels, and other authority records with evidence and confidence. Do not assume sequence numbers or application IDs mean the same thing across districts.

### 7.3 Events and time

Represent source events as append-only observations with:
- Event type and exact source-native status/label.
- Source effective date/time, if provided.
- Observatory observation/retrieval timestamp.
- Source record/document reference.
- Previous and new values where observed.
- Event extraction method and review status.

This supports bitemporal analysis: what the agency says happened, and when Observatory learned about it. Never infer a historical event solely from a current-state field.

### 7.4 Document lifecycle

Track document discovery, metadata retrieval, bytes retrieval, text extraction, classification, analysis, and publication eligibility independently. Store original byte hashes only when bytes are actually retained. Metadata hashes must not be labeled as document-file hashes. Extracted text must retain page/section offsets and never masquerade as the original document.

### 7.5 Derived intelligence

Every derived item stores:
- Exact supporting source record/document and field/page/section anchors.
- Extraction method, model/rule version, and timestamp.
- Confidence semantics and known limitations.
- Human review status and reviewer decision.
- Supersession/correction links.
- Publication eligibility and rights decision.

The system must be able to reproduce why a claim exists and retract or correct it without erasing its history.

## 8. Security, privacy, rights, and operational boundaries

- Publicly available government contact fields are not automatically leaks; verify source publication, exemptions, redactions, and source-specific terms.
- Do not enrich records with private contact data or private-account information.
- Do not collect individual movement tracks or identifiable children's data.
- Apply record/field/document-specific privacy and exemption review where required.
- Treat source terms, copyright, database rights, public-record rules, and redistribution permission as distinct questions.
- Keep Node 3, private databases, logs, service configuration, tailnet, and internal dashboards private.
- Expose only reviewed, minimized projections through a dedicated authenticated API.
- Separate public anonymous content from authenticated customer workspaces and internal operations.
- Add tenant isolation, RBAC, encryption in transit/at rest, secret management, retention/deletion policies, audit logs, abuse controls, rate limits, and incident response before multi-user SaaS.
- Maintain one approved production publisher, explicit release gates, signed evidence, and rollback verification.
- CI tests must use synthetic fixtures; live source checks must be separately authorized, rate-limited, logged, and never silently run in untrusted CI.

## 9. Product and service architecture proposal

A practical target stack consistent with existing work:

- **Frontend:** retain the current TypeScript/React Observatory shell and five workspaces; add Permit Intelligence navigation and dossiers.
- **Public edge:** Cloudflare for static application delivery, routing, caching, and a dedicated authenticated API boundary. Do not repurpose the existing games gateway.
- **Collection plane:** private workers/services with adapter-specific schedules and isolated source credentials only if an authority explicitly requires them. Keep collector network egress controlled and auditable.
- **Operational state:** source registry, collection runs, checkpoints, review queues, and adapter health.
- **Evidence store:** relational store with PostGIS for records, relationships, events, source metadata, and spatial queries; immutable object storage for permitted raw documents and snapshots.
- **Search:** indexed metadata/full text only where rights and document access allow; retain source filters and coverage caveats.
- **Analysis:** Python pipelines for extraction, classification, geospatial QA, and reproducible analytics; TypeScript API/UI contracts.
- **Data delivery:** versioned JSON/GeoJSON/CSV/GeoPackage and, later, OGC API Features/tiles and STAC services where justified.
- **Monitoring:** source-level health, queue depth, lag, retries, data drift, parity, storage, API performance, and release health.

The existing SQLite collectors and private sync service are valuable prototypes and test beds. They should not be exposed directly as the final multi-tenant system.

## 10. Delivery sequence and acceptance gates

### Phase A — stabilize and establish truth
1. Review source-access and record/document provenance PRs (#90 and #92); do not merge without review.
2. Reconcile all feature documentation with actual branch contents and test results.
3. Resolve missing documentation references, especially the `docs/FULL_HISTORY.md` reference from `history.py`.
4. Reproduce the current test suite from a clean environment and establish separate mainline and Permit Intelligence baselines.
5. Audit source registrations, history backfill runs, database schemas, and operational schedule receipts.
6. Complete record/document provenance and source-specific rights/exemption contracts.

**Gate:** every implemented feature has a status, evidence, known limitations, owner, and test/verification route.

### Phase B — canonical model and authority registry
1. Define authority/jurisdiction/program/source identifiers and crosswalks.
2. Define canonical permit, project, event, document, party, geometry, and evidence schemas.
3. Seed a national authority/source registry from authoritative government-unit and agency catalogs, with explicit discovery status.
4. Add source adapter interface contracts and offline fixture harness.
5. Add coverage matrix and source parity reporting.

**Gate:** a local, regional, state, and federal pilot can be represented without special-case schema changes.

### Phase C — pilot adapter set
1. Reconcile the existing Florida WMD adapters and history collectors.
2. Select one local building/planning/environmental portal, one regional/special authority, one state program, and one federal program.
3. For each, document source access, terms, robots, pagination, stable IDs, fields, event semantics, document access, and source parity.
4. Test adapter failure, partial results, stale sources, schema drift, pagination, and resumed backfills.

**Gate:** reproducible source parity and honest coverage for each pilot; no unsupported completeness claims.

### Phase D — unify Permit Intelligence in the application
1. Implement Permit Search, Permit Dossier, document/obligation review, agency directory, monitoring, and source coverage views.
2. Connect the existing MapExplain and Map Workspace to the same record graph and source-aware layers.
3. Add saved searches, subscriptions, alert rules, review queues, and evidence-backed reports.
4. Keep the existing five workspaces intact while making shared source/record references available.

**Gate:** an end-to-end user can discover a record, inspect source evidence, see spatial context, track changes, and export a reproducible report.

### Phase E — expand coverage and production hardening
1. Expand source discovery state by state and program by program using coverage gaps to prioritize.
2. Add national backfill, incremental collection, parity audits, and source-health SLOs.
3. Harden multi-tenant API, authentication, access control, retention, observability, and abuse protection.
4. Establish release, correction, rollback, and customer-support processes.
5. Publish only source-cleared and owner-approved products.

**Gate:** operational reliability, legal/source review, security, user acceptance, and rollback evidence all pass.

## 11. Priority backlog

| Priority | Work item | Why it comes first |
|---|---|---|
| P0 | Feature-by-feature verification and docs reconciliation | Prevents designing around imagined or stale capabilities |
| P0 | Canonical authority/source/record/document/event schemas | All national adapters and product surfaces depend on this |
| P0 | Source registry and coverage matrix | Makes unknown and inaccessible sources measurable |
| P0 | Record/document rights, exemption, provenance gates | Prevents unsupported capture or publication |
| P1 | Adapter contract + fixture harness | Enables safe reuse across hundreds of heterogeneous systems |
| P1 | Florida WMD reconciliation and source parity | Validates existing work before expanding geography |
| P1 | One local + one state + one federal pilot | Proves model generality beyond regional water districts |
| P1 | Unified Permit Search and dossier UI | Turns the existing engine into a coherent product |
| P1 | Event/change and source-health pipeline | Delivers the ongoing tracking value |
| P2 | RAI/obligation extraction and human review | Adds differentiated document intelligence once source text is available |
| P2 | Project/party relationship resolution | Enables cross-record context without unsupported assertions |
| P2 | Spatial overlays and analysis integration | Connects permitting to place-based Observatory capabilities |
| P2 | Alerts, reports, exports, opportunity signals | Completes user workflows after data integrity is established |
| P3 | Nationwide expansion, advanced AI, OGC/STAC services | Scale only after adapters, evidence, and operations are proven |

## 12. Decisions and unresolved questions

These are product/engineering decisions to settle during design review, not assumptions to encode prematurely:

1. Which user experience is primary for the first release: public place/permit discovery, professional permit monitoring, or both with a clear public/professional boundary?
2. What record-level data is public by default, and what requires authentication or customer ownership?
3. Which source-derived outputs may be redistributed, and under what source-specific license/terms?
4. How long are original source payloads, document bytes, extracted text, and historical snapshots retained?
5. What are the initial state/program priorities after the Florida pilot?
6. Which live source checks may run from the private collector environment, and what approvals are required?
7. What service-level freshness targets are realistic by source type and update cadence?
8. What is the minimum human-review requirement for AI-derived obligations, entity links, risk signals, and public claims?

## 13. Source references and design evidence

The following public references support the national coverage model and illustrate that permitting data is distributed across authority-specific systems. They are examples, not a complete source inventory:

- U.S. Census Bureau, [Geographic Levels](https://www.census.gov/programs-surveys/economic-census/guidance-geographies/levels.html) — counties, states, and geographic entities; the Census hierarchy is a reference, not a complete regulatory jurisdiction model.
- U.S. Census Bureau, [Legal/Administrative and Statistical Geographic Entities](https://www.census.gov/programs-surveys/geography/about/training/legal-and-geographic-entities.html) — legal government units and statistical areas are distinct.
- U.S. EPA, [Permit Hub](https://permitsearch.epa.gov/oms-permit-hub/) — demonstrates a federal environmental permitting discovery surface that includes EPA and partner state, local, and tribal permitting programs.
- U.S. Army Corps of Engineers, [Regulatory and Section 408 Publicly Available Data](https://permits.ops.usace.army.mil/orm-public) — demonstrates public lists of issued/denied individual permits and pending applications determined federally complete.

### Repository evidence examined

- Current `main`: root README, `docs/scope.md`, `docs/roadmap.md`, `docs/product-standard.md`, `docs/observatory-workspaces-build.md`, `apps/map-explain/README.md`, `apps/map-explain/QA.md`, workspace React components/model/store/API, and private service README.
- `developing/permit-intelligence`: Permit Intelligence README and CONTRACT, architecture and Observatory integration docs, dated feature inventory, RAI taxonomy, district integration research, source/site-map and scheduling docs, and the collection, history, analytics, graph, evidence, geometry, reporting, publishing, dashboard, and CLI modules.
- The dated Permit Intelligence feature inventory is an audit snapshot from 2026-12-14, not a current runtime check. Its counts and statuses are reported as dated evidence only.

---

**Non-goal:** this blueprint does not authorize live collection expansion, records requests, publication, outreach, merges, deployments, or changes to private infrastructure. Those require their own explicit operational and approval gates.


## 14. Wider Observatory mission and pre-existing service capabilities

The system-level scope is broader than permitting. The repository's mission defines three intelligence disciplines—GEOINT, OSINT, and public-source SIGINT—and applies them to safety context, situational awareness, operational awareness, security awareness, and family/community use. These are not five additional independent applications. They are product lenses over shared source, spatial, temporal, evidence, and publishing services.

### 14.1 GEOINT — place, environment, infrastructure, and observation

### Existing scope and source categories — 14.1

- Topography, surface water, land cover, Earth-observation imagery, coastal and weather observations.
- Administrative boundaries and aggregate demographic context.
- Community-mapped roads, paths, parks, facilities, and points of interest.
- State/local public data such as parks, trails, public facilities, transit stops/routes, and infrastructure.
- District/permit boundaries and permit project geometries in the Observatory snapshot.
- Existing browser map basemaps: OpenStreetMap raster tiles and USGS/USDA National Map orthoimagery; MapLibre provides the static snapshot map.

### Existing engineering capabilities — 14.1

- Vector import, normalization, validation, repair, reprojection, and GeoPackage export in the five-workspace app and private service.
- Map styling, filtering, drawing, editing, point/line/polygon features, source lineage, project export, and local recovery.
- Synthetic CI handoffs for read-only QGIS dataset QA, GeoParquet metadata/geometry checks with DuckDB Spatial aggregates, and GeoJSON-to-disposable-PostGIS validation.
- Existing source research and item-level rights/semantics audit for Volusia parks, trails, transit, and related layers.

### Not yet a general live GEOINT platform — 14.1

- No evidence in this repository establishes a production PostGIS system of record, GeoServer deployment, OGC API, tile service, imagery catalog service, or national raster/COG processing service.
- QGIS, GDAL, GeoPandas, GeoParquet, DuckDB, and PostGIS are not one deployed ETL runtime. Some are pinned synthetic CI handoffs; others are candidate integration patterns.
- The Volusia trail and public recreation work is still source/rights/semantic/field-verification research. A layer's presence does not establish access, opening hours, safety, accessibility, current service, or route continuity.

### Complete-system functions — 14.1

- Place dossiers: select an address, parcel, project, watershed, facility, or map area and see its authoritative geographies, source layers, public records, temporal observations, and data gaps.
- Environmental context: elevation, hydrology, flood, wetlands, land cover, coastal change, conservation, and infrastructure overlays with scale, vintage, CRS, resolution, and uncertainty visible.
- Network context: routing and service-area analysis only when a valid network dataset and permitted routing semantics exist; straight-line distance must never be presented as a traversable route.
- Change intelligence: compare dated imagery/layers and source versions, distinguishing observed change from classification or analyst inference.
- Community context: aggregate services, recreation, access, and facility information with field verification and time-bounded status.

### 14.2 OSINT — public records and institutional/entity context

### Existing scope — 14.2

- Public records, official registrations/filings, agency records, organizations, domains, and source-verifiable institutional facts.
- Permit Intelligence already implements a constrained entity/party graph for applicant, engineer, environmental consultant, agent, landowner, contractor, and agency roles.

### Complete-system functions — 14.2

- Institutional dossiers built from public source records: agency, company, project, facility, public procurement, regulatory authorization, and published organizational relationships.
- Entity resolution using official identifiers and source-backed aliases; preserve ambiguity between similarly named organizations.
- Evidence graph with claim-level source links, retrieval date, source version, exact field/document passage, method, and confidence semantics.
- Cross-domain search: find which public records, permits, notices, procurement events, and spatial features refer to the same project or authority.
- Corrections, conflicting-source display, historical validity, and confidence review.

### Hard boundaries — 14.2

- Public-source OSINT does not mean unrestricted profiling. The current scope explicitly excludes private/credentialed/paywalled sources, private enrichment, individual tracking, and personal/child-identifying outputs.
- Entity relationship extraction must remain evidence-backed and purpose-limited. Low-confidence name matches are candidate links, not established relationships.
- Publicly displayed contact details remain subject to the source's publication context, exemptions, privacy review, and applicable rights; do not add private enrichment.

### 14.3 Public-source SIGINT — institutional activity and change

The Observatory scope defines SIGINT as systematic observation of publicly visible institutional and place-based change—not interception of private communications. Candidate signal types include public procurement feeds, hiring posts, press releases, public posts, public page changes, notices, and public-record updates.

### Existing implementation — 14.3

- Permit document fingerprinting and source-index change events.
- Snapshot-to-snapshot change feeds and dated digest generation.
- Demo-only opportunity radar with keyword/timing scoring and rationale.
- Source collection health and failure accounting in Permit Intelligence.

### Not implemented as a general signal platform — 14.3

- The opportunity radar has no live procurement connector in the audited Permit Intelligence branch.
- No general public-web change-monitoring fleet, signal ontology, source-wide subscription engine, or validated institutional signal scoring service was established by the inspected code.
- No private-account, credentialed, or behind-login monitoring is permitted.

### Complete-system functions — 14.3

- Source subscriptions for public procurement, notices, agency agendas, official releases, hiring pages, and public project updates.
- Signal normalization into event types with publisher, source URL, observed time, source effective time, affected institution/project/place, and supporting evidence.
- Temporal correlation across permits, procurement, public notices, planning documents, and spatial change—showing candidate relationships and confidence, not asserting causation.
- Explainable prioritization: relevance to a saved place/project/program, novelty, urgency, source reliability, and time sensitivity.
- User-configured alerts and digest delivery, with quieting, deduplication, expiry, and correction controls.

### 14.4 Safety, situational, operational, and family/community awareness

These are product lenses identified in `docs/scope.md`, not verified deployed feature modules.

| Product lens | Intended questions | Required evidence and controls |
|---|---|---|
| Safety context | What known hazards, closures, conditions, or constraints affect this place or route? | Authoritative, dated hazard/closure sources; clear distinction between hazard presence and individual safety; no unsupported safe/unsafe verdict |
| Situational awareness | What is changing around this place now? | Current source timestamps, observed events, update cadence, stale/failed source disclosure |
| Operational awareness | What public systems, facilities, services, and infrastructure are recorded as operating or changing? | Owner/operator source, status semantics, effective time, field verification where real-world availability matters |
| Security awareness | What public institutional or infrastructure signals merit attention? | Public-only institutional signals, corroboration, source confidence, no private surveillance or individual tracking |
| Family/community awareness | Which public places, amenities, programs, and activities are documented and suitable for a stated use? | Verified access, hours, entrances, route continuity, amenities, accessibility, date and observation method; do not infer suitability from map presence |

Potential product surfaces include place briefings, community profiles, public-facility status maps, hazard/context explainers, infrastructure change briefs, and family-oriented public-space guides. These should be released as separately scoped, dated data products with their own source and verification gates—not as unqualified all-purpose safety scores.

### 14.5 Product lifecycle and governance services

The main repository already specifies a product lifecycle that should be treated as a core Observatory service:

1. **Direction:** define the decision question, geography, audience, product owner, and shelf life.
2. **Collection:** identify exact public source items and permitted operations; passive-only third-party collection.
3. **Processing:** preserve raw inputs, normalized intermediates, transformation history, software versions, CRS, and hashes.
4. **Analysis:** validate schema, geometry, temporal scope, joins, assumptions, and meaning; separate source facts from derived values.
5. **Dissemination:** package each dated product with `product.json`, `sources.json`, `method.md`, and declared assets.
6. **Feedback:** accept corrections and new evidence with dated provenance.
7. **Governance:** review, approve, revise, retire, and preserve the history of claims and releases.

The current product validator checks bundle structure, paths, JSON integrity, dates, source references, symlinks, declared assets, and review flags. The source-rights validator checks that declared permissions have evidence and explicit per-use decisions. Neither proves legal interpretation, factual accuracy, privacy safety, or scientific validity; those remain human gates.

### Product status model recommended across Observatory — 14.5 Product lifecycle and governance services

- `research_candidate`: source/question identified; no ingestion or use approval implied.
- `access_review_required`: exact endpoint and access terms need review.
- `rights_review_required`: intended operations are not yet evidenced.
- `internal_only`: restricted internal analysis under a recorded decision.
- `draft`: reproducible working product, not approved.
- `review_required`: automated checks complete; human review pending.
- `approved_with_conditions`: release only within recorded restrictions.
- `published`: exact approved artifact/version is publicly available.
- `corrected`: a later version supersedes a prior published claim/artifact.
- `retired`: no longer current; preserve the historical record and reason.

Keep access permission, rights permission, privacy approval, factual QA, and publication approval as separate axes. A source can be accessible but not redistributable; an artifact can pass tests but fail privacy review; a product can be internally useful but not public.

### 14.6 Release integrity, signed attestations, and history checkpoints

The repository contains a substantial release-integrity subsystem beyond ordinary CI:

- Deterministic product build and comparison tooling.
- Baseline registry and change-review rules.
- Release evidence bundle construction and verification.
- Ed25519 signed release attestations.
- Hash-linked append-only release-history records.
- Signed checkpoint creation and verification, trusted public-key fingerprints, monotonic sequence/high-water state, freshness checks, concurrency locking, and fail-closed rollback handling.

These are implemented as repository tools and regression tests. They are not equivalent to a deployed independent trust service. The release-history contract explicitly states that an independently administered anchor/checkpoint service, separate trust domain, external state/delivery, and clean-host recovery are not established merely by local signing/verifier scripts. A locally signed checkpoint stored beside a writable history is not an independent anchor.

### Complete-system function — 14.6 Release integrity, signed attestations, and history checkpoints

Every public product and production release should have a verifiable chain:
`source manifest → collection/build run → transformations → QA/privacy/rights reviews → exact artifact hashes → reviewer approvals → signed release attestation → independently anchored history checkpoint → publication receipt → correction/rollback record`.

The verifier should be runnable by a separate clean environment with pinned trust roots. Missing, stale, regressed, or unverifiable evidence must block release acceptance. Trust-root rotation and independent anchor administration remain controlled, human-approved operations.

### 14.7 Geospatial interoperability and external repository services

The Observatory's integration work is an interoperability layer, not just a list of cookbook references.

| Integration | Existing proof in repository | Proper complete-system role |
|---|---|---|
| QGIS Resources | Pinned, read-only dataset QA CLI executed against synthetic fixtures in CI | Desktop/analyst inspection and pre-ingest QA report |
| GDAL / OGR | Documented candidate tooling and service dependencies for vector conversion | Format decoding, metadata inspection, reprojection, raster/vector conversion |
| GeoPandas / Shapely / PyProj | Private vector prep implementation and candidate cookbook QA patterns | Python spatial normalization, geometry validation, joins and measurements |
| GeoParquet | Pinned synthetic conversion and metadata validation | Columnar exchange format for large vector datasets with CRS/geometry metadata |
| DuckDB Spatial | Pinned synthetic spatial query and aggregate QA handoff | Reproducible analytical scans and aggregate computation over files |
| PostGIS | Disposable PostGIS CI handoff; row-level-security pattern executed and checked | Candidate durable spatial database and multi-tenant row isolation, after production design |
| pgRouting | Candidate repository integration | Network routing only after valid graph/network semantics and access rights |
| Rasterio / COG / STAC | Documented candidate branch in integration map | Raster processing, cloud-optimized imagery assets, and spatiotemporal cataloging |
| OGC API / GeoServer | Research/candidate integration references | Interoperable feature/tile services only after actual API/service deployment and security design |

The CI handoffs prove declared synthetic file/database contracts and pinned upstream examples. They do not prove a shared production database, national data lake, deployed GeoServer, OGC endpoint, or live imagery pipeline. Every production handoff must preserve source and output hashes, tool versions, CRS, schema, query/transform method, validation report, and rights scope.

### 14.8 Public dashboard and publication surface

The canonical Labs website repository contains a public Observatory page and static assets under `static/observatory/`. The inspected page describes a December 14, 2026 snapshot, and `app.js` loads four same-origin static files: district boundaries, permit polygons, derived permit points, and a summary JSON. MapLibre uses external OpenStreetMap raster tiles and USGS/USDA National Map imagery.

This is a real static presentation artifact in the website source, distinct from the private collector dashboard and the local five-workspace application. Its functionality includes:
- District integration-status choropleth and permit project polygons/centroid markers.
- Toggleable district, boundary, and point layers.
- Streets/aerial basemap switch, navigation/fullscreen, fit-to-permits and fit-to-Florida controls.
- Summary counts and snapshot date from `summary.json`.
- Permit/district popups with source, geometry, and provenance notes.
- Table fallback when the map library is unavailable.

### Limits and release controls — 14.8 Public dashboard and publication surface

- It is a dated static snapshot, not a live feed or query API.
- It contains only three permit features in the cited snapshot, all SJRWMD; the district layer covers the five Florida water management districts.
- The snapshot explicitly includes mixed demo/live provenance for one record and demo RAI metrics; the UI must preserve those labels.
- The snapshot's license is `UNDECIDED`; no open-data license or bulk redistribution permission is granted.
- External basemap requests are runtime dependencies; attribution and availability must be tested.
- The page's presence in the website source does not by itself prove the currently deployed artifact matches the repository head. Production artifact parity must be checked through the approved publisher and release evidence.

### Complete-system direction — 14.8 Public dashboard and publication surface

The public surface should be a read-only, minimized projection of reviewed product versions. It should expose source/date/coverage/freshness/limitations and correction history; never query private collector databases or expose internal dashboard endpoints. A future dynamic search API requires a separate security and authorization design, not a direct route to the Node 3 or private service.

### 14.9 Existing service and deployment boundaries

The current Observatory components are separate deployment classes:

1. **Browser workspace:** static TypeScript/React app; core workflows run locally in the browser.
2. **Optional private Python service:** loopback-bound by default at port 8789, bearer-token protected, SQLite-backed, same-origin API for project sync, vector preparation and GeoPackage export. It is not the public data API.
3. **Permit Intelligence collector/analysis:** separate private collection and SQLite workflows, local dashboard, CLI, snapshots, and internal reports; not publicly exposed as a multi-tenant service.
4. **Public site dashboard:** static Hugo-published page and JSON/GeoJSON snapshot assets; no dynamic Observatory API is established by the inspected code.
5. **CI integration services:** ephemeral PostGIS, QGIS/GDAL, GeoParquet/DuckDB environments and pinned repository handoffs; they are test infrastructure, not persistent customer services.
6. **Release-integrity tooling:** local/CI evidence generation, signatures and checkpoint verification; external independent anchor service remains unverified.

The main Observatory scope and roadmap documents contain older Stage 0 / “nothing is live” language, while the separate Labs site repository contains a public static dashboard and dated data snapshot. This is a documentation/status discrepancy, not a reason to assume either a full live service or no public artifact. Reconcile the wording against the exact production artifact and publisher receipt before describing operational status.

### 14.10 Unified service catalog and shared platform contracts

The complete Observatory should expose shared platform capabilities once, then reuse them across all domains:

- **Identity & authority service:** jurisdiction, organization, program, agency, and source-system registry.
- **Source governance service:** source terms, access policy, rights decisions, privacy/exemption review, and permitted operations.
- **Collection service:** adapter execution, scheduling, backfill, checkpoints, rate limits, run ledger, health, and parity.
- **Evidence service:** immutable/versioned records, documents, event observations, provenance, claims, and corrections.
- **Spatial service:** feature/coverage stores, CRS registry, spatial predicates, geocoding only from approved sources, geometry QA, and map-ready projections.
- **Entity/project graph service:** source-backed entity resolution and time-bounded relationships.
- **Intelligence service:** classification, extraction, change detection, signal correlation, scoring, and human review.
- **Search/query service:** text, identifier, spatial, temporal, and graph queries with explicit query plans and coverage disclosures.
- **Monitoring service:** saved searches, subscriptions, alerts, digest generation, and source-health notifications.
- **Product/release service:** reproducible build, bundle validation, rights/privacy/QA reviews, signed evidence, release history, publication receipt, correction, and rollback.
- **Workspace service:** projects, user layers, field observations, drafts, sync, conflict resolution, exports, and tenant boundaries.
- **Presentation/API service:** public static products, authenticated professional workspaces, documented machine-readable APIs, and controlled export jobs.

Do not implement these as separate microservices merely because they are listed separately. They are logical service contracts. Start with modular code and clear data/API boundaries; split deployment units only when scaling, isolation, or reliability justifies it.

### 14.11 Cross-domain product examples

These examples show how the existing domains combine without conflating evidence types:

- **Place briefing:** parcel/jurisdiction + permits + public notices + environmental overlays + public facility context + dated source-health disclosure.
- **Infrastructure watch:** mapped asset + issuing authority + permit/application lifecycle + procurement notices + imagery/source changes.
- **Community conditions brief:** aggregate demographics + public facilities + trails/transit + field-verified access/hours + source freshness.
- **Watershed project monitor:** watershed boundary + related projects/permits + agency documents + RAI obligations + change timeline.
- **Public program tracker:** authority/program directory + applications/decisions + public agenda/notices + procurement and funding signals.
- **Analyst workspace:** MapExplain query plan + Data Prep transformation + QGIS/GeoPandas QA + PostGIS/ DuckDB analysis + evidence-backed report and signed release bundle.

No single combined score should collapse safety, environmental, legal, access, operational, or source-confidence dimensions into an opaque verdict. Present each measurement with its own source, date, method, uncertainty, and intended use.

### 14.12 Additional stabilization findings and priority changes

The wider audit changes the stabilization checklist:

1. Reconcile the product mission across `docs/scope.md`, `docs/roadmap.md`, the README, and the public Observatory page. Remove obsolete “nothing live” statements only after production artifact parity is verified.
2. Create a complete service/deployment inventory with owner, repository, runtime, data store, network exposure, auth model, secrets, backup/restore, monitoring, and current operational evidence.
3. Distinguish public static dashboard, private local workbench service, Permit Intelligence collector/dashboard, ephemeral CI services, and release-integrity tools in architecture diagrams and threat models.
4. Add a unified product catalog for GEOINT, OSINT, SIGINT, permitting, place/community briefs, and imagery products; each product needs its own source, rights, privacy, QA, and publication status.
5. Promote the existing signed release-evidence chain into the common release gate, but do not claim independent tamper evidence until an external trust domain and recovery path are deployed and tested.
6. Turn the existing synthetic geospatial handoffs into versioned, reusable contracts before connecting live source records.
7. Audit public dashboard provenance and current production parity, including demo/live blending, snapshot date, external basemap dependency, and undecided license.
8. Preserve the current no-private-data/no-individual-tracking boundaries across every domain and prevent game telemetry or unrelated customer data from entering Observatory.

**Updated architecture conclusion:** Observatory is best understood as a source-governed geospatial intelligence platform with multiple domain products—not a permit scraper, not merely a map app, and not yet a deployed nationwide intelligence service. Its most valuable pre-existing work is the combination of spatial workspaces, public-source research discipline, geospatial QA handoffs, permit-document intelligence, product governance, and release-integrity tooling. The next design step is to unify these under shared service contracts and evidence lineage while keeping deployment and trust boundaries explicit.


## 15. Service and deployment inventory

The companion [service and deployment inventory](service-deployment-inventory.md) records the current repository ownership, Cloudflare Pages and Worker configuration, public static dashboard, local browser workbench, optional private Python service, Permit Intelligence runtime boundary, CI/release-integrity services, security gaps, and phased stabilization sequence. It distinguishes repository evidence, Cloudflare control-plane observations, documented-but-unverified controls, and proposed architecture. The inventory deliberately excludes private host identifiers, credentials, tunnel details, and unrelated Project Volusia data.
