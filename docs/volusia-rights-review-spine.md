# Volusia brief — per-operation rights review, spine sources (pass 1)

**Status:** Research/documentation only (2026-12-16). No operation is
approved by this document. Clearance requires a separate recorded
decision per source × operation after the open evidence items below
close. All five sources remain `BLOCKED_PENDING_REVIEW` / `unapproved`
in the registries until then.

**Scope:** spine candidates from Review 21 — `usgs-water-data-apis`,
`water-quality-portal-wqx3-api`, `usgs-water-samples-api`,
`fdep-wms-monitoring`, `epa-echo-web-services`. Registry state verified
2026-12-16: on `main` only ECHO + FDEP WMS exist (catalog `unapproved`,
matrix `blocked_pending_review`); the three USGS/WQP entries exist only
on the PR #118 branch (`a0e472c`). This pass reviews the #118-branch
inventory, which Review 11 approved directionally.

**Verdict key:** `clearable` = official terms on record support the
operation pending the standard clearance decision; `conditional` =
official terms support it only within stated limits (keys, rate limits,
attribution); `unknown` = no explicit term found yet — must resolve
before clearance; `blocked` = explicit prohibition found (none found in
pass 1). Public access or an advertised API operation is not, by itself,
rights evidence.

## 1. `usgs-water-data-apis` (api.waterdata.usgs.gov, OGC API v1)

Evidence: the [current OGC API v1 landing page](https://api.waterdata.usgs.gov/ogcapi/v1/)
(fetched 2026-12-16) states *"Data provided by this service is US
Government work in the public domain. If you use our data in a
publication, please cite your usage"* and that an API key is required
*"to access higher rate limits and make more calls per hour"*.

| Operation | Verdict | Basis |
| --- | --- | --- |
| query | conditional | public-domain statement; obtain API key for sustained/bulk use |
| download | clearable | same |
| retain raw | clearable | same; keep provenance + citation metadata |
| transform | clearable | same |
| spatial join / derive facts | clearable | same; preserve the distinction between source facts and analysis |
| display | clearable | same, with citation |
| redistribute raw | clearable | same, with citation |
| redistribute derived | clearable | cite the source and identify transformed content as derived |
| commercial use | clearable | current API v1 page links CC0; confirm the selected record has no contrary source-specific annotation |

Open item: legacy NWIS services vs modern API coverage differences for
pre-2021 context data. The citation-template page and current API
version were verified in pass 3c; rate limits are observable through
the response headers described in pass 3b, with no static per-endpoint
values published.

**Scoped human decision (2026-12-16):** the separate
`usgs-ogc-volusia-count-reconciliation` register entry conditionally
authorized one bounded count-reconciliation operation against this
collection. It did not clear the broader USGS source family, legacy NWIS,
Samples, WQP, raw retention, publication, redistribution, or any other
operation beyond this count-reconciliation query. Only an aggregate
result was reported privately; no response or new aggregate result was
added to the repository.

## 2. `usgs-water-samples-api` (api.waterdata.usgs.gov/samples-data)

Evidence: cataloged on #118 as `official_endpoint_confirmed`,
`documented_service`; no separate terms page fetched in pass 1. Same
USGS platform family as §1.

| Operation | Verdict | Basis |
| --- | --- | --- |
| query/download/retain/transform/display/redistribute | unknown | shared platform does not establish service-specific terms; verify the Samples API terms before clearance |

Open items: fetch samples-data landing/docs; confirm public-domain +
key/rate terms identical to §1.

## 3. `water-quality-portal-wqx3-api` (WQP / WQX 3.0)

Evidence: WQP Web Services Guide (fetched 2026-12-16) — programmatic
access to NWIS + WQX (STORET) data via form-equivalent web services;
beta WQX 3.0 profiles; status page with 10-minute test queries; OGC
WMS/WFS site services up to 250,000 sites. **No explicit reuse/redistribution
terms were present on the fetched guide pages** — data are a federation
of contributing organizations (USGS NWIS + EPA WQX + state/tribal
providers), so rights may vary by provider record.

| Operation | Verdict | Basis |
| --- | --- | --- |
| query | unknown | public web services establish access capability, not query rights; no reuse terms found |
| download | unknown | per-provider terms not yet extracted |
| retain | unknown | same |
| transform | unknown | same |
| display | unknown | attribution fields and a portal-citation instruction do not establish display rights; provider terms remain unresolved |
| redistribute | unknown | same; bulk redistribution of federated records needs provider-term check |
| commercial use | unknown | same |

Open items: (a) locate WQP data-use/attribution policy page; (b) determine
whether rights attach per contributing organization; (c) beta-status
risk for WQX 3.0 vs legacy 2.2 endpoints.

## 4. `fdep-wms-monitoring` (FDEP OpenData/WMS ArcGIS REST)

Evidence: live service directory (fetched 2026-12-16):
`ags.dep.state.fl.us/arcgis/rest/services/OpenData/WMS/MapServer`,
Subject: *"contains publicly available data published by the Watershed
Monitoring Section"*; Copyright Text: *"FDEP, DEAR, WMS"*; layers incl.
Status Network Locations, Lakes Resource 2017/2018, Flowing Waters
Resource, Temporal Variability Network stations; Supported Operations:
Export Map, Identify, Query; MaxRecordCount 2000. **No explicit reuse
license/disclaimer text was present on the fetched service page.**

| Operation | Verdict | Basis |
| --- | --- | --- |
| query | unknown | public REST service and advertised Query operation establish capability, not query rights |
| download | unknown | Query/Export availability does not establish download or reuse rights |
| retain | unknown | no retention terms on page |
| transform | unknown | same |
| display | unknown | map export and copyright text do not establish display permission |
| redistribute | unknown | no redistribution statement found |
| commercial use | unknown | same |

Open items: (a) FDEP GIS Open Data general terms/disclaimer page;
(b) Florida public-records vs license distinction for derived products;
(c) layer-level attribution/caveats (2017/2018 resource layers are dated).

## 5. `epa-echo-web-services` (ECHO REST)

Evidence: ECHO Web Services page (fetched 2026-12-16): public
query-only REST-like GET services in XML/JSON/JSONP supporting the
ECHO website; large-volume downloads directed to ECHO Data Downloads;
separate ECHO Map Services. Explicit API-key/rate-limit/reuse terms
were **not** present on the fetched page (help URL 404 in pass 1).

| Operation | Verdict | Basis |
| --- | --- | --- |
| query | unknown | public services establish access capability, not query rights; service terms unextracted |
| download | unknown | bulk-download guidance identifies a channel, not reuse permission |
| retain | unknown | no retention terms fetched |
| transform | unknown | same |
| display | unknown | same |
| redistribute | unknown | same |
| commercial use | unknown | same |

Open items: (a) ECHO API documentation set (per-service docs linked from
the hub page) for key/rate/reuse terms; (b) ECHO data disclaimer text;
(c) whether discharge-theme queries should prefer ECHO Download
artefacts over live services for reproducibility.

## Pass-1 summary

- **Strongest position:** USGS Water Data APIs — explicit public-domain
  statement on the service's own landing page; remaining work is
  limits/citation confirmation at clearance.
- **Blocked ≠ prohibited:** nothing in pass 1 found an explicit
  prohibition; every `unknown` is an evidence gap, not a finding of
  restriction. Unknowns must close before the corresponding operation
  can be recorded as cleared.
- **Next evidence pulls (pass 2):** USGS samples-data docs + citation
  templates; WQP data-use policy; ECHO per-service docs + downloads
  terms; FDEP GIS Open Data terms page. All research-only fetches of
  public documentation pages; no data collection queries.
- **No clearance decisions taken.** These assessments feed the recorded
  per-operation clearance decisions required by Reviews 17/21.

## Pass 2 addendum (2026-12-16)

Research-only fetches; no data queries. Review 22 holds all clearances
until these items close.

### USGS Water Data APIs — citation/limits items (§1 open items a/b)

- The hub page `api.waterdata.usgs.gov` (fetched 2026-12-16) confirms
  service families (Continuous, Daily, Monitoring Locations, Time
  Series Metadata, OGC-compliant APIs, Water Quality Services incl.
  WQP + USGS Samples API links, Statistics, RTFI, NIMS) and a
  "Get an API Key" nav item, but **no numeric anonymous/keyed rate
  limits and no citation-template text were present on the fetched hub
  page**. The OGC landing page (pass 1) still carries the strongest
  evidence: public-domain statement + citation request + key-for-higher-
  limits sentence.
- **Updated verdicts:** download/retain/transform/display/redistribute
  remain `clearable` (unchanged); query remains `conditional`.
  Open items (a) limits numerics and (b) citation-template target stay
  **open** — guessed citation URL 404'd; must follow the actual linked
  template from the OGC page at clearance time. Per Review 22, no
  clearance is recorded until they close.

### USGS Samples API (§2)

- Hub page confirms a distinct "USGS Samples API" providing "direct API
  access to USGS discrete water quality observations," linked in the
  Water Quality Services section. The guessed `samples-data/` URL
  404'd; the service's own landing/docs (and its public-domain/key
  statement) must be fetched via the hub link in pass 3.
- **Verdict unchanged:** `unknown` for all operations pending its
  own terms page.

### WQP / WQX 3.0 (§3)

- User Guide (fetched 2026-12-16) includes a *"Cite the Water Quality
  Portal"* section (attribution expectation exists) and a material
  currency caveat: **WQX 2.2 profiles do not contain USGS data added
  after 2024-03-11; newer USGS data lives in WQX 3.0 profiles** — endpoint
  choice affects evidence completeness for the 2021–2026 window.
- **Updated verdicts:** query and display remain `unknown`. The guide's
  citation instruction is an attribution requirement, not evidence of
  reuse permission; download/retain/transform/redistribute/commercial
  also remain `unknown` (per-provider variation for 400+ contributing
  organizations still unextracted).

### ECHO (§5)

- Pass-2 pull of ECHO help/per-service terms **not completed** in this
  pass (hub help URL 404 in pass 1; per-service doc links identified
  but not yet fetched). Verdicts unchanged; item carries to pass 3.

### Pass 3 addendum (2026-12-16)

Followed actual linked targets from fetched pages (no guessed URLs).

- **USGS Samples API (§2):** hub link resolves to
  `api.waterdata.usgs.gov/samples-data/docs`, which is a Swagger UI
  shell — no terms text extractable from it. The service's OpenAPI
  definition/info block is the remaining pass-3b target.
  **Verdict unchanged:** unknown, pending its own terms evidence.
- **USGS citation/limits (§1):** the OGC page's outgoing links did not
  surface a citation-template or numeric-limits page via extraction;
  items (a)/(b) remain **open**. Review 22 hold therefore still binds
  USGS clearance. No verdict changes.
- **ECHO (§5):** per-service documentation URL resolved from the hub
  (`/tools/web-services/facility-search-water`), but the fetched
  extraction returned navigation/footer text only — key/rate/reuse
  terms still unextracted. **Verdict unchanged**; pass 3b target is the
  service's "Getting Started"/parameters documentation content, not
  the page chrome.

### Pass 3b addendum (2026-12-16) — OpenAPI evidence; USGS items (a)/(b) disposition

Fetched the machine-readable OpenAPI definitions (the landing pages'
linked `service-desc` documents) and the linked API-keys doc.

- **OGC API license (machine-readable):** the OpenAPI `info.license`
  is `{name: "US Government work in the public domain", url:
  "https://creativecommons.org/publicdomain/zero/1.0/"}` — the
  public-domain basis is now evidenced in the service definition
  itself, not only in landing-page prose.
- **Item (a) rate limits — substantially closed:** the keys doc
  (linked from the OpenAPI security schemes) states keys are managed
  by api.data.gov, passed via `api_key` query param or `X-Api-Key`
  header; per-endpoint ceilings are runtime-observable via
  `X-RateLimit-Limit` / `X-RateLimit-Remaining` response headers
  (worked example: 1000); exceeding returns 429. Static published
  numbers do not exist to copy — the mechanism is the evidence.
  Query remains `conditional` (obtain key for sustained use).
- **Item (b) citation templates — still open:** no template text was
  obtained in pass 3/3b (the OGC landing page links templates; the
  target was not surfaced by extraction). This is now the **sole**
  blocker named by Review 22 for the USGS clearance decision.
- **Samples API:** its OpenAPI definition has **no license block and
  no securitySchemes**; description confirms read-only historical
  access via WQX-standard profiles and defers interpretation guidance
  to the WQP User Guide. Terms inheritance from §1 remains
  unverified → all operations stay `unknown` pending its own
  terms evidence.
- **ECHO (§5):** the facility-search-water page body is script-rendered;
  static extraction yields navigation/footer only ("Getting Started"
  content absent from HTML). Terms remain unextracted; pass 3c needs a
  rendered fetch. Verdicts unchanged.

**Review 22 status at pass 3b:** the hold stood while the citation
template and Samples/ECHO/SJRWMD evidence gaps remained open. Pass 3c
below closes the citation-template retrieval only; the recorded hold
does not itself authorize a query or other operation.

### FDEP WMS monitoring (§4)

- FDEP GIS program page (fetched 2026-12-16) advertises an Open Data
  Portal to *"search, analyze and download publicly available DEP GIS
  data"* and MapDirect public mapping. These are service capabilities,
  not terms granting query, download, or display rights. No
  reuse/redistribution terms text was present on the fetched page;
  verdicts remain `unknown`.

### Pass 3c addendum (2026-12-16) — USGS citation template located

Research-only documentation fetches; no data queries.

- The current [USGS OGC API v1 landing page](https://api.waterdata.usgs.gov/ogcapi/v1/)
  links to [citation templates](https://waterdata.usgs.gov/citation/)
  and the [API-key instructions](https://api.waterdata.usgs.gov/docs/ogcapi/keys/).
  The page states that the service data are U.S. Government work in the
  public domain, links to CC0, and recommends citation for publications.
  The API-key page says keys raise request limits, documents `429`
  responses, and exposes current limits in `X-RateLimit-Limit` and
  `X-RateLimit-Remaining` response headers.
- The citation page was rendered in a browser. It provides general
  Water Data for the Nation, specific-site, and API-service examples;
  it directs users to update the publication and access dates. The
  specific API example uses DOI `10.5066/F7P55KJN` and links to
the [current v1 OpenAPI documentation](https://api.waterdata.usgs.gov/ogcapi/v1/openapi).
- The citation-template retrieval item is closed. This completes the
  evidence package Review 22 said could be re-presented for a USGS
  Water Data per-operation decision. It does **not** make a clearance:
  no query or collection is authorized until a separate human decision
  is recorded. The Samples API, WQP, ECHO, and SJRWMD items remain open.

**Prepared for human disposition (not adopted):** the evidence supports
the operation verdicts in §1 for records covered by the USGS API's
public-domain statement, subject to API-key/rate-limit conditions and
the citation guidance above. Check publisher/agency metadata and any
record-specific rights annotation before applying this assessment to
individual records. Until a human decision is recorded in the canonical
rights register, all operations remain blocked and unapproved.

### Pass 3d addendum (2026-12-16) — Samples, WQP, FDEP, and ECHO documentation

Research-only fetches of official documentation and portal metadata; no
dataset query or collection was performed.

- **USGS Samples API (§2):** the [Samples API OpenAPI
  document](https://api.waterdata.usgs.gov/samples-data/openapi.json)
  confirms a read-only interface for historical data following WQX
  standards and points to the [WQP User
  Guide](https://waterqualitydata.us/portal_userguide/). Its OpenAPI
  `info` object has no license block, and the document has no
  `securitySchemes`. This confirms documentation gaps; it does not
  transfer the OGC API v1 terms to Samples. Every operation remains
  `unknown`.
- **WQP (§3):** the [Web Services
  Guide](https://waterqualitydata.epa.gov/webservices_documentation/)
  documents public REST-style access and the
  [User Guide](https://waterqualitydata.us/portal_userguide/) describes
  underlying NWIS and WQX sources. These pages explain access and data
  structure, not blanket reuse or redistribution rights. Source
  providers and record-level terms remain unresolved; every operation
  remains `unknown`.
- **FDEP WMS (§4):** the [FDEP Geospatial Open Data
  portal](https://geodata.dep.state.fl.us/) application metadata includes
  `licenseInfo: CC-BY-SA`, but no version or linked license text was
  present, and its scope over individual services is not established.
  The [MapDirect disclaimer](https://ca.dep.state.fl.us/mapdirect/v7.260309/disclaimer.htm)
  is a warranty/liability disclaimer, not a reuse grant. Per-service
  terms remain unresolved; every operation remains `unknown`.
- **EPA ECHO (§5):** the [Web Services
  page](https://echo.epa.gov/tools/web-services) describes public,
  query-only REST-like services and directs large-volume retrieval to
  [ECHO Data Downloads](https://echo.epa.gov/tools/data-downloads).
  The [water facility service page](https://echo.epa.gov/tools/web-services/facility-search-water)
  extraction exposed only its page title, not substantive terms.
  Interface descriptions do not establish reuse rights; every
  operation remains `unknown`.

Review 22's hold remains in force. These documentation findings do not
authorize queries, downloads, retention, transformation, display, or
redistribution, and do not resolve record-specific exceptions.
