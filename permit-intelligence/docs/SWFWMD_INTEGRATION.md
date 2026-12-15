# SWFWMD integration — verdict: PARTIAL (collector built dark, fail-closed; live verification blocked)

**Date:** 2026-12-13 (all citations accessed 2026-12-13).
**District:** Southwest Florida Water Management District (SWFWMD).
**License:** any SWFWMD-derived data product is **UNDECIDED**, same as
the SJRWMD data product. Nothing here is legal or engineering advice.

## Verdict

**Partial.** A polite, robots-first, fail-closed collector for the one
public machine-readable surface identified (the district's Open Data
ArcGIS REST ERP layer) is built and unit-tested
(`src/permit_intel/collector_swfwmd.py`, `tests/test_swfwmd.py`), but it
is **not live-verified** and will refuse to run until two external
gates clear:

1. **Environment egress:** the build VM's egress proxy refused CONNECT
   tunnels to every `*.swfwmd.state.fl.us` host tried, so no request
   ever reached the district and **robots.txt posture is unverified**.
   This is an environment limit, not a district block (the SJRWMD host
   answered normally from the same environment — see receipts).
2. **Document surface:** `www.watermatters.org` (the public
   Application & Permit Search Tools host named in current notices)
   returned HTTP 403 to the collector's identifying user-agent.
   Treated as bot-walled: reported, never circumvented. No public
   document/RAI metadata surface is therefore available to collect,
   so SWFWMD document and RAI monitoring is **blocked**, honestly.

A blocked surface documented is the outcome; no login, credential,
user-agent spoofing, or workaround was used or is proposed.

## Requests made (count)

Direct polite requests with identifying UA
`ZQM-Permit-Intelligence/0.1 (public permit monitoring; contact: zqmcomputing@gmail.com)`,
spaced ≥2.5 s: **5 total, 4 SWFWMD-directed.**

| # | Request | Outcome |
| --- | --- | --- |
| 1 | `GET https://www.swfwmd.state.fl.us/robots.txt` | `URLError: <urlopen error Tunnel connection failed: 403 Forbidden>` — egress proxy refused CONNECT; request never reached the district |
| 2 | `GET https://www25.swfwmd.state.fl.us/robots.txt` | same tunnel refusal |
| 3 | `GET https://www.watermatters.org/robots.txt` | **HTTP 403** (tunnel established, so origin/WAF response [inferred]); stop, not retried |
| 4 | `GET https://www38.swfwmd.state.fl.us/robots.txt` | same tunnel refusal as #1 |
| 5 | `GET https://permitting.sjrwmd.com/robots.txt` (egress diagnostic only) | HTTP 200, body identical to the recorded SJRWMD robots (`Disallow: /apps`, `/nwapps`, `/srapps`) — proves direct egress works for allowlisted hosts |

Research otherwise used the web-search index only (11 search queries;
5 page-fetch attempts to district hosts, all failed at the tool layer
with `destination_unavailable`/timeout, consistent with the prior
research doc). No permit data was downloaded; no account was created;
nothing was sent to the district.

## Robots outcome (verbatim)

No robots.txt body was obtained for any SWFWMD host. Verbatim errors
are in the table above. Posture per host:

- `www.swfwmd.state.fl.us`, `www25.swfwmd.state.fl.us`,
  `www38.swfwmd.state.fl.us`: **UNVERIFIED** (egress-blocked).
  The collector treats unverifiable robots as fail-closed: it raises
  and records a failed `monitor_runs` row rather than fetching blind.
- `www.watermatters.org`: HTTP 403 on robots.txt itself. Under the
  house collector rules (401/403 on robots.txt = disallow-all), the
  whole host is off-limits to automated collection until that changes.

## Surfaces researched

### 1. Application & Permit Search Tools — `www.watermatters.org/permits/`

- **[verified]** Current public notices direct the public to inspect
  applications "through the 'Application & Permit Search Tools'
  function on the District's website at <www.watermatters.org/permits/>"
  with a 14-day comment window. Examples: Application No. 941389
  ("7 Brew Largo", received September 28, 2026; notice November 13,
  2026) — <https://legals.businessobserverfl.com/news/2026/nov/13/26-05259n/>;
  Application Number 1002324 (Cecil Webb Shooting Complex, received
  October 28, 2026; notice December 11, 2026) —
  <https://legals.businessobserverfl.com/news/2026/dec/11/26-01542t/>
  (notice republications; district notice text quoted, treat
  republishers as secondary).
- **[verified, legacy]** The district has stated that through
  ePermitting "application and permit searches can be completed
  without registering for an account by using the permit or
  application number, project name, county or date range" —
  <https://www.swfwmd.state.fl.us/blog/watermatters-magazine/50/epermitting-provides-fast-access-online-permitting>
  (pre-Appian description; whether the no-registration search survived
  the Appian transition is **[unverified]**).
- **[verified]** Automated access from here is blocked (403 above).
  What the search returns today (status only vs. document index vs.
  PDFs), and whether Appian-era applications appear in it, is
  **[unverified]** — determining that needs a human browser session or
  district permission, not a workaround.

### 2. Appian ERP ePermitting (from July 7, 2026)

- **[verified]** "Beginning July 7, 2026, the Southwest Florida Water
  Management District will transition Environmental Resource
  Permitting (ERP) to a new ePermitting system, Appian. All new ERP
  applications, permit modifications, and pre-application scheduling
  requests must be submitted through the new system. Well
  Construction Permitting and Water Use Permitting will continue to
  use the legacy system, Water Management Information System (WMIS),
  at this time." —
  <https://www.swfwmd.state.fl.us/business/epermitting/environmental-resource-permit>
- **[verified]** Same page: "Some paper forms are still required
  until the ePermitting transition is complete"; ERP eCompliance is
  login-based ("Simply log into your account…").
- **[unverified]** The Appian host/URL itself was not identified from
  public pages in this pass (no `appiancloud` or district Appian URL
  surfaced in search). Appian applications are typically
  authenticated session UIs **[inferred — platform characteristic]**;
  no public Appian metadata surface is claimed.

### 3. WMIS public record pages — `www38.swfwmd.state.fl.us`

- **[verified]** WMIS record pages are indexed publicly, e.g.
  `https://www38.swfwmd.state.fl.us/Support/WUP/WupSimple.aspx?st=12131&rev=6`
  ("Water Use Permit: 12131.006", tabs General Info / Withdrawals /
  Use / Fees / Documents / Map / Noticing) and an ERP entry URL
  pattern `http://www38.swfwmd.state.fl.us/ERP/ERP/Entry/ERP.aspx?id=937634&UniquePageID=…`
  quoted in district correspondence.
- **[verified]** Public screenshots of the WMIS ERP record show tabs
  General, Tracking, Location, Map, Fee, Condition Tracking,
  Construction, **Documents**, Noticing, plus the disclaimer that not
  all file-of-record information is displayed online (draft/exempt
  material withheld; redacted versions via service office). So a
  documents tab exists in WMIS **[verified existence]**; its
  no-login accessibility, URL pattern for the documents view, and
  robots posture are **[unverified]** (host egress-blocked here).
- **[verified]** RAI correspondence exists in this system: a district
  RAI email for ERP Application ID 886395 directs recipients to a
  "Documents" tab for the letter and to the ERP Portal login to
  respond electronically (district email quoted in a public DEP
  document, accessed 2026-12-13).

### 4. Public ArcGIS REST — Open Data Regulatory_HU (the buildable surface)

- **[verified]** `https://www25.swfwmd.state.fl.us/arcgis12/rest/services/OpenData/Regulatory_HU/FeatureServer/layers`
  — Layer 0 "Environmental Resource Permit Project Activity Areas and
  Total Land Areas" (polygon, display field `ERP_PERMIT_NBR`,
  MaxRecordCount 15000, query formats JSON/GeoJSON, spatial reference
  2882 / Florida West state-plane feet), Layer 1 Water Use Permit
  Boundaries, Layer 2 permitted WUP withdrawal points. Layer 0
  description: "This service is for the Open Data Download
  application for the Southwest Florida Water Management District."
  Copyright text: Southwest Florida Water Management District.
- **[verified]** Layer 0 fields include `OBJECTID`,
  `ERP_APPLICATION_ID` (integer), `ERP_PERMIT_NBR` (integer),
  `ERP_REVISION_NBR` (integer), `PERMITTEE_NAME`, `PROJECT_NAME`,
  `PERMIT_DEPARTMENT_NAME`, `ERP_PERMIT_TYPE_DESC`, `LETTER_MOD_FLG`,
  `ERP_STATUS_DESC`, `ERP_ACTIVITY_DESC`, `ERP_DELETE_REASON_DESC`,
  `LAST_UPDATE_DT`, `GIS_UPDATE_DT` (dates), `INSP_ENG_AD_NAME`.
  (Field list from the published layer schema; a few field names were
  only partially visible in indexed snippets and are **[inferred]**
  in full form: `ERP_DELETE_REASON_DESC`, `INSP_ENG_AD_NAME`.)
- **[verified]** Sibling district REST services publish public-use
  terms: "public use of the service is allowed to improve external
  parties' access to District information… as long as it does not
  hinder the performance of the service… The District will monitor
  the service and reserves the right to block its use or remove it
  without notice… data are being provided on an 'as is' basis", and
  "only available from 6 A.M. to 10 P.M. daily" (e.g.
  `https://www25.swfwmd.state.fl.us/arcgis10/rest/services/Permits/WcpWell524ViewerPermits/MapServer`,
  `.../Permits/ICR_FDEP_areas/MapServer`). Whether those exact terms
  and hours attach to Regulatory_HU is **[unverified]** — read the
  service page itself before first live run; the collector already
  defaults to a 5 s minimum interval and operators should schedule
  06:00–22:00 America/New_York as prudence.
- **[verified]** Appian-era review layers also exist:
  `https://www25.swfwmd.state.fl.us/arcgiswmis/rest/services/Appian/ERP_Review_Layers/MapServer`
  with layers incl. Pre Application Boundaries (0), Compliance
  Tracking (3), Environmental Resource Permits (4), Exemptions (5).
  These read as internal review support **[inferred]**; the Open Data
  service is the public-facing one and is what the collector targets.
  Do not collect from review layers without a terms basis.

### What metadata is public without login (summary)

| Metadata | Search Tools | WMIS pages | Regulatory_HU layer |
| --- | --- | --- | --- |
| Application ID | yes [verified, legacy] | yes [verified] | yes [verified] |
| Permit number / revision | yes [verified, legacy] | yes [verified] | yes [verified] |
| Applicant / permittee | [unverified] | yes [verified] | `PERMITTEE_NAME` [verified] |
| Project name / status | [unverified] | yes [verified] | `PROJECT_NAME`, `ERP_STATUS_DESC` [verified] |
| Documents / RAI letters | [unverified] | Documents tab exists [verified]; no-login access [unverified] | **no** |
| Geometry | [unverified] | Map tab [verified] | polygons [verified] |
| Automated access today | **403 bot-wall** | egress-blocked, robots unverified | egress-blocked, robots unverified |

## Identity crosswalk

SWFWMD identity is **application-first**, unlike SJRWMD's
permit+sequence:

- **ERP application ID**: plain integer (941389; 1002324; 900116).
  Exists before any permit number is assigned.
- **Permit number + revision**: `ERP_PERMIT_NBR` + `ERP_REVISION_NBR`;
  display form `48707.000` (permit 48707, revision 0) and a
  department-prefixed form `42-48707-0` seen on the WMIS screen
  (prefix meaning **[unverified]**; not constructed by the collector).
- Public example tying them together **[verified]**: "ERP Permit:
  48707.000 (App: 900116)", department BROOKSVILLE, status Approved,
  project "Betz Farm Street", permittee Bravo Land Group, LLC,
  application received 8/2/2024, issued 8/25/2025 (public screenshot
  summary, accessed 2026-12-13).
- Internal ID: **`SWFWMD-APP-<application_id>`** (stable across the
  pre-permit period); `permit_no`/`sequence` columns carry
  permit number/revision when present. Modifications are new
  Appian submissions **[verified]** and likely new application IDs
  linked to an existing permit **[inferred]** — a link model, not
  SJRWMD sequences.

## What was built

- `src/permit_intel/collector_swfwmd.py` — `SWFWMDCollector`
  (subclasses `SJRWMDCollector`, reusing robots-first fail-closed
  fetch, identifying UA, per-host rate limiting honoring crawl-delay,
  `monitor_runs` ok/partial/failed recording) +
  `parse_regulatory_hu_query` producing the SJRWMD record shape
  (`permit`/`documents`/`rejects`/`source`/`retrieved_at`/`is_demo`)
  plus `geo_features` and an `attributes` crosswalk. `documents` is
  always `[]` — the layer states none and none are invented.
  Application IDs are validated as plain integers before query
  interpolation; empty results and ArcGIS error payloads raise
  visibly; per-feature rejects are isolated and accounted.
  Default `min_interval` 5 s. Fixture mode deliberately raises (no
  recorded response exists to replay).
- `data/fixtures_live/swfwmd_regulatory_hu_900116.json` —
  **schema-derived fixture, NOT a recorded live response** (labeled
  as such in-file): field names from the published layer schema,
  identity values from the public 900116/48707.000 record above,
  synthetic placeholder geometry. Replace with a recorded response
  (fields trimmed) on the first permitted live run.
- `tests/test_swfwmd.py` — 11 tests: identity crosswalk/grouping,
  no-invented-documents, pre-permit applications, reject isolation,
  bad-shape/error-payload raises, query shape + monitor run,
  robots-disallow blocks before query, robots-403 = disallow-all,
  empty = failure, non-integer ID refused before any fetch.

Not touched (coordinator wiring): `collector.py`, `cli.py`, `db.py`,
`config/watchlist.json`, shared docs, seeded DB.

## Live verification receipts

**Node-3 egress attempt, 2026-12-14 ~00:02 ET (partial):**
`www25.swfwmd.state.fl.us` IS reachable from Node-3 (the VM egress
block does not apply there). `robots.txt` returned **HTTP 404** —
no robots restrictions on that host, so the Regulatory_HU query
path is allowed. The one-application query (900116) reached the
ArcGIS service, which returned a backend-unavailable payload:
`{"status":"error","messages":["Could not access any server
machines..."]}` — consistent with the sibling services' stated
06:00–22:00 America/New_York availability (attempt was ~midnight
ET). Recorded as
`data/fixtures_live/swfwmd_regulatory_hu_backend_error_2026-12-14.json`;
parser now recognizes this shape and fails visibly with a
service-window note. **Watchlist entry stays disabled** until a
successful in-hours verification run reconciles 900116 against the
public record below. Next step is a retry inside 06:00–22:00 ET
from Node-3 (or any egress that reaches www25).

**From the VM, live verification was not possible, and none is
claimed.**
Receipts for the block itself are the request table above. The
reconciliation target for the first permitted run is application
**900116**: the layer should state permit 48707 revision 0, project
"Betz Farm Street", permittee "Bravo Land Group, LLC", status
"Approved" (public WMIS record, above); any mismatch means the layer
vocabulary/freshness differs and must be documented before trusting
status values. A recent-application probe (e.g. 941389, received
2026-09-28) is the second check — it may legitimately have no GIS
polygon yet, which the collector reports as a visible failure, not
"no activity".

## What a permitted path requires (next steps, in order)

1. Egress allowlist (environment/coordinator action) for
   `www25.swfwmd.state.fl.us` — and, for research, `www.swfwmd.state.fl.us`
   and `www38.swfwmd.state.fl.us`. No district action needed for this.
2. Fetch `https://www25.swfwmd.state.fl.us/robots.txt` politely;
   proceed only if the Regulatory_HU query path is allowed. Record
   the body verbatim here and as a fixture.
3. Read the Regulatory_HU service page terms/hours directly; confirm
   the public-use basis for this specific service (sibling-service
   terms do not automatically transfer).
4. One-application verification run (900116), reconcile against the
   public record above, record the real response as the fixture
   (replacing the schema-derived one), tighten tests to recorded
   values. Then a recent-application probe (941389).
5. Coordinator wiring: CLI verb, watchlist shape (application IDs),
   ingest of `geo_features`, scheduling inside 06:00–22:00 ET.
6. Documents/RAI: determine the post-Appian public-inspection surface
   via a human browser session at `www.watermatters.org/permits/`
   (what is public without login, what host serves it, its robots
   posture). If it remains bot-walled or login-walled, the honest
   routes are district permission for automated access or
   public-records requests — a different product shape. **License
   UNDECIDED** for any resulting dataset.

## Gaps

- Robots posture for all `*.swfwmd.state.fl.us` hosts: unverified.
- Appian host and any public Appian surface: unidentified.
- Whether no-registration search survived Appian; what Search Tools
  return today; WMIS documents-tab no-login access: unverified.
- Regulatory_HU-specific terms/hours and field vocabulary values
  (status/type/activity enumerations): unverified until first run.
- Layer freshness vs. application receipt (GIS lag for new Appian
  applications) and pre/post-July-2026 era split in the layer:
  unverified. Completeness claims must be era- and surface-scoped:
  "none in the Regulatory_HU layer" ≠ "none exists".
- No document/RAI collection: RAI intelligence for SWFWMD is not
  possible on current evidence. **License UNDECIDED.**
