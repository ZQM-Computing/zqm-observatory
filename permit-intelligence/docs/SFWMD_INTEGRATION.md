# SFWMD integration — South Florida Water Management District

**Verdict: partial.** Public ERP application/permit **metadata** is
integrated and live-verified through the district's public ArcGIS
REST service (`src/permit_intel/collector_sfwmd.py`). The permit-file
**document** surface (RegPermitting search, attachments, RAI
correspondence) is login/bot-walled for polite automated fetch and
was **not** collected and **not** circumvented; the block is
documented below with the permitted paths that could open it.

Research and live verification: evening of **2026-12-13 ET**
(2026-12-14 UTC; timestamps below are UTC). Every claim is labeled
**[verified]** (observed on a cited public page or in a live
response this session), **[inferred]** (reasoned from cited pages),
or **[unverified]** (not confirmed in this pass).

License note: any SFWMD-derived dataset inherits the same
**UNDECIDED** license status as the SJRWMD data product. The GIS
service carries district copyright text (quoted below); no license
for redistribution is asserted.

## The district's surfaces

### 1. RegPermitting — permit-file search and documents [blocked for automation]

- **[verified]** The district's Permits page describes RegPermitting
  as the online platform for submittal of permit applications,
  additional information, compliance information and payments for
  the Environmental Resource, Water Use, Well Construction and
  Everglades Works of the District programs, and states it "also
  enables anyone to research the status of permit applications and
  view permit file documents," with registered users able to
  subscribe to notifications. (District page text as retained by a
  secondary mirror, published 2026-09-07, accessed 2026-12-13:
  <https://digest.law/real-estate-law/land-use-and-zoning-law/water-rights/riparian-rights/critiques-and-systemic-deficiencies/sources/permits/>
  — mirror is secondary; the same "anyone … research … view permit
  file documents" claim is consistent with district notices below.)
- **[verified]** Current district notices direct the public to
  obtain applications and "future additional application documents"
  by "clicking on Application/Permit Search on the RegPermitting
  page" at <www.sfwmd.gov>, or by written/electronic request to the
  Regulation Division (<regpermitting@sfwmd.gov>; Regulatory Records
  Management Section, 561-682-6911, <permits@sfwmd.gov> in agency-action
  notices). Sources (accessed 2026-12-13):
  <https://floridapublicnotices.com/notices/11513805> and
  <https://floridapublicnotices.com/notices/11752409> (notice
  republications; district notice text quoted, republishers
  secondary).
- **[verified]** The district's own search instructions describe a
  "Search Records" tab: search by application number, permit
  number, or project name (partial search, minimum 3 characters);
  results capped at 500 rows on screen, with an Advanced Search
  Excel download for larger sets; opening a record shows an
  overview of expandable sections, and an "All Attachments" section
  listing the record's files sorted by create date. Source:
  "RegPermitting Basic Search" instructions PDF, fetched live
  2026-12-14 from
  <https://www.sfwmd.gov/sites/default/files/documents/Basic%20Search_Final.pdf>
  (linked from <https://www.sfwmd.gov/documents-by-tag/permitting%20regulation?sort_by=created&sort_order=ASC&op=Apply&page=1>,
  fetched same session). Companion instruction PDFs for advanced
  application/permit search, enforcement records, and other records
  (notices of receipt, intended agency action, well completion
  reports) are listed on the same page **[verified listing;
  contents not fetched]**.
- **[verified — the block]** A plain polite fetch of
  <https://www.sfwmd.gov/regpermitting> (identifying user-agent
  `ZQM-Permit-Intelligence/0.1`, 2026-12-14T04:43:07Z) redirected
  to `https://apps.sfwmd.gov/prweb/PRAuth/app/default/…` (Pega
  platform) and returned a **login page**: `<title>Login Page</title>`,
  a CAPTCHA stylesheet (`py-CAPTCHA-div.css`, captcha image
  activity `Code-Security.pyGenerateCaptcha`), the message "Error
  occurred during loading of dashboard. Please select application
  to load," and a "Login with Regulation" link. Direct fetches of
  `https://apps.sfwmd.gov/robots.txt` (two spaced attempts) and of
  the legacy `https://my.sfwmd.gov/robots.txt` (one attempt) all
  failed with `RemoteDisconnected: Remote end closed connection
  without response`. No login was attempted, no CAPTCHA was
  touched, no header spoofing or other workaround was tried. Under
  the collection rules this surface is **stopped**: whether a human
  with a browser can search without an account **[unverified]** —
  the district says "anyone" can, but the automated path lands on a
  login wall, and that is the operative fact for a collector.
- **[inferred]** RegPermitting replaced the older ePermitting
  system for submittals; a 2024 district email signature states
  "ePermitting remains available for Records Search and Electronic
  Noticing only" (accessed 2026-12-13 via
  <https://prodenv.dep.state.fl.us/DepStaging/api/dms/23.1513741.1>).
  Older district material said ePermitting search needed no account
  (<https://sfwmd.gov/sites/default/files/documents/spl_epermitting.pdf>,
  accessed 2026-12-13; undated brochure). Neither statement was
  live-verified against a working search surface this session.

**Permitted paths to documents/RAI, if ever needed:** (a) agency
permission — ask the Regulation Division / RegPermitting hotline
(561-682-2281, <regpermitting@sfwmd.gov>, per the Permits page) for a
sanctioned automated-access or bulk-data route; (b) public-records
delivery — written/electronic request to the Regulation Division
as the notices themselves describe (<permits@sfwmd.gov> /
561-682-6911); (c) customer-supplied files. Until one of those
exists, SFWMD RAI intelligence is **not** available to this
product, and no completeness claim about SFWMD document files may
be made.

### 2. Public ArcGIS REST — ERP application metadata [integrated, verified]

- **[verified]** Service:
  `https://geoweb.sfwmd.gov/agsext1/rest/services/Regulation_ApplicationPermits/EnvironmentalResourceApplications_RegPermitting/MapServer`
  (also published as FeatureServer; metadata read from both shapes
  this session). Service description, fetched live 2026-12-14:
  "This service contains SFWMD regulatory environmental resource
  permit (ERP) application boundaries with attribution from the
  Regulation Permitting system. Boundaries and attribution are
  updated through automated processes that run during business
  hours. Attribution is synced with records in the Regulation
  Permitting system each night after business hours." Capabilities
  `Query,Extract`, maxRecordCount 2000, supported query formats
  JSON/geoJSON/PBF. Copyright text: "SFWMD Geospatial Services:
  SFWMD shares regulatory responsibilities for managing and
  protecting regional water resources with the Florida Department
  of Environmental Protection and other state and local
  governments. Geospatial Services manages and maintains
  geospatial products and data related to the Regulation business
  function. Regulation provides oversight over these products."
- **[verified]** Layers 0–16 split ERP applications by type and
  state (Pending/Resolved × Aquaculture, Dredge and Fill, ERP
  CA/EXEM/GP/IND/VAR, Formal/Informal Wetland Determination,
  Mitigation Bank, Submerged Land), plus layer 14 "Pending
  Environmental Resource Applications (All Types)", layer 15
  "Resolved … (All Types)", and layer 16 "All Environmental
  Resource Applications" (polygon geometry, spatial reference
  wkid 2881). The collector queries **layer 16** so one targeted
  query covers pending and resolved alike.
- **[verified]** Layer 16 fields include `APP_NO`, `PERMIT_NO`,
  `APP_PERMIT_NO` ("App_Permit Unique Combination"),
  `PROJECT_NAME`, `MostRecentApp`, `AppType`/`AppTypeDesc`,
  `PermitFamily`, `PermitSubFamilyDesc`, `PermitType`,
  `ApplicantName`, `ApplicantCompanyName`, `AppStatus`,
  `PermitStatus`, `LandUse`, `ProjectAcres`, `PermitAcres`,
  `AppReceivedDate`, `AppFinalActionDate`, `LegalCompDate`,
  `IssueDate`, `PermitExpirationDate`, applicant address fields,
  and `Link` ("Florida Permitting Link" — in both verified records
  its value was the generic `https://www.sfwmd.gov/regpermitting`,
  not a per-record deep link). There is **no county field** and
  **no document/attachment field**.
- **[verified]** Query mechanics: GET query requests dropped the
  connection four times (2026-12-14, ~10 s each; metadata GETs on
  the same host succeeded). The identical query as a form-encoded
  **POST** — the standard ArcGIS query operation, same public
  no-login data, same identifying user-agent — succeeded three
  times (0.5–4.4 s). The collector therefore POSTs. This is not a
  workaround for any access control; if POST starts failing, runs
  record `failed` visibly. An ordered "latest 3" query against
  the pending layer (layer 14, `orderByFields=AppReceivedDate
  DESC`) also dropped the connection: **no enumeration** is
  offered or attempted — watchlist permit/application numbers are
  named explicitly, exactly as SJRWMD sequences are.
- **[unverified — not probed]** Sibling public services exist for
  other programs (search-indexed 2026-12-13, not fetched):
  Consumptive Use Permit
  (<https://geoweb.sfwmd.gov/agsext1/rest/services/Regulation_ApplicationPermits/Consumptive_Use_Permit/MapServer>),
  Works of the District, well construction, and a "Florida's Water
  Permitting Portal" link on the district Permits page. Their
  fields/status vocabularies are a separate verification pass;
  this integration is **ERP only**.

## Identity crosswalk

- **[verified]** Application numbers are `YYMMDD-<serial>`:
  260326-62786 (received 2026-03-31 per GIS; the date prefix is
  close to but not identical with the received date), 240102-41833,
  and older short serials such as 181228-2 / 180713-10 (2019
  district letter, accessed 2026-12-13:
  <https://wildbluecdd.net/_assets/documents/news/retaining-wall-damage/23675-2019-01-17-environmental-resource-permit-minor-modification-retaining-walls.pdf>).
  **[inferred]** The prefix is the application creation date; do
  not use it as the received date — the layer states that.
- **[verified]** Permit numbers are `<2-digit prefix>-<serial>-P`:
  49-116453-P, 48-110135-P, 36-05075-P, 50-113247-P, 56-112458-P.
  **[inferred, not asserted in data]** The prefix appears to be a
  county code (49 = Osceola, 48 = Orange in the two verified
  records); no district source confirming the mapping was read, so
  the collector does **not** populate `county`.
- **[verified]** One permit accumulates many applications (new,
  modification, renewal — `AppType`, `MostRecentApp` fields), the
  analog of SJRWMD sequences. Internal id:
  `SFWMD-<PERMIT_NO>-<APP_NO>`, `permit_no=<PERMIT_NO>`,
  `sequence=<APP_NO>`. A pending application with no permit number
  yet: `SFWMD-APP-<APP_NO>`. Namespacing keeps SFWMD ids disjoint
  from `SJRWMD-<permit>-<sequence>` in the shared schema.
- Status: `status = "<AppStatus> / <PermitStatus>"` (e.g.
  "Resolved-Completed / Approved"), with both components also
  carried separately. **[unverified]** Pending-state vocabulary
  (no pending record was live-fetched; the ordered pending query
  dropped and enumeration is out of scope) — values are stored
  verbatim, never mapped by guess.

## What is public without login — summary

| Metadata | RegPermitting (district-stated) | GIS layer 16 (live-verified) |
| --- | --- | --- |
| Project title | yes [district-stated] | yes, `PROJECT_NAME` |
| Applicant | yes [district-stated] | yes, `ApplicantName` |
| Application/permit status | yes [district-stated] | yes, `AppStatus`/`PermitStatus` |
| Dates, acres, land use, type | [unverified] | yes |
| Document index / attachments | yes, "All Attachments" [district instructions] | **no** |
| RAI letters / responses | in attachments [inferred] | **no** |
| Automated access | login/bot wall [verified block] | public, robots-unrestricted [verified] |

## Robots outcome (verbatim)

`https://www.sfwmd.gov/robots.txt` → HTTP 200, 2027 bytes,
2026-12-14T04:42:54Z. Drupal-default file; `/regpermitting` and
`/documents-by-tag/…` are not disallowed; site search `/search/`
and user paths are. No crawl-delay. Full text:

```text
#
# robots.txt
#
# This file is to prevent the crawling and indexing of certain parts
# of your site by web crawlers and spiders run by sites like Yahoo!
# and Google. By telling these "robots" where not to go on your site,
# you save bandwidth and server resources.
#
# This file will be ignored unless it is at the root of your host:
# Used:    http://example.com/robots.txt
# Ignored: http://example.com/site/robots.txt
#
# For more information about the robots.txt standard, see:
# http://www.robotstxt.org/robotstxt.html

User-agent: *
# CSS, JS, Images
Allow: /core/*.css$
Allow: /core/*.css?
Allow: /core/*.js$
Allow: /core/*.js?
Allow: /core/*.gif
Allow: /core/*.jpg
Allow: /core/*.jpeg
Allow: /core/*.png
Allow: /core/*.svg
Allow: /profiles/*.css$
Allow: /profiles/*.css?
Allow: /profiles/*.js$
Allow: /profiles/*.js?
Allow: /profiles/*.gif
Allow: /profiles/*.jpg
Allow: /profiles/*.jpeg
Allow: /profiles/*.png
Allow: /profiles/*.svg
# Directories
Disallow: /core/
Disallow: /profiles/
# Files
Disallow: /README.md
Disallow: /composer/Metapackage/README.txt
Disallow: /composer/Plugin/ProjectMessage/README.md
Disallow: /composer/Plugin/Scaffold/README.md
Disallow: /composer/Plugin/VendorHardening/README.txt
Disallow: /composer/Template/README.txt
Disallow: /modules/README.txt
Disallow: /sites/README.txt
Disallow: /themes/README.txt
Disallow: /web.config
# Paths (clean URLs)
Disallow: /admin/
Disallow: /comment/reply/
Disallow: /filter/tips
Disallow: /node/add/
Disallow: /search/
Disallow: /user/register
Disallow: /user/password
Disallow: /user/login
Disallow: /user/logout
Disallow: /media/oembed
Disallow: /*/media/oembed
# Paths (no clean URLs)
Disallow: /index.php/admin/
Disallow: /index.php/comment/reply/
Disallow: /index.php/filter/tips
Disallow: /index.php/node/add/
Disallow: /index.php/search/
Disallow: /index.php/user/password
Disallow: /index.php/user/register
Disallow: /index.php/user/login
Disallow: /index.php/user/logout
Disallow: /index.php/media/oembed
Disallow: /index.php/*/media/oembed
```

`https://geoweb.sfwmd.gov/robots.txt` → **HTTP 404** (IIS error
page, `<title>404 - File or directory not found.</title>`, 1245
bytes, 2026-12-14T04:42:58Z; body recorded as
`data/fixtures_live/sfwmd_robots_geoweb_404.html`). No robots.txt
means no path is disallowed; the collector still checks robots
before every run and would honor a future file.

`https://apps.sfwmd.gov/robots.txt` → connection dropped without
response, twice (2026-12-14T04:43:19Z and 04:43:46Z).
`https://my.sfwmd.gov/robots.txt` → connection dropped, once
(04:43:02Z). Politeness rules for those hosts cannot be verified,
so nothing further was fetched from them — the one apps.sfwmd.gov
response in hand arrived via the <www.sfwmd.gov/regpermitting>
redirect, which the fetch followed automatically.

## Requests made (count)

**20 fetches initiated** (21 HTTP requests counting the
/regpermitting redirect hop), all with user-agent
`ZQM-Permit-Intelligence/0.1 (public permit monitoring; contact:
zqmcomputing@gmail.com)`, spaced ≥3 s:

| # | Fetch | Outcome |
| --- | --- | --- |
| 1 | <www.sfwmd.gov/robots.txt> | 200 |
| 2 | geoweb.sfwmd.gov/robots.txt | 404 (no restrictions) |
| 3 | my.sfwmd.gov/robots.txt | connection dropped |
| 4 | <www.sfwmd.gov/regpermitting> | redirect to apps.sfwmd.gov Pega login page |
| 5 | apps.sfwmd.gov/robots.txt | connection dropped |
| 6 | <www.sfwmd.gov/documents-by-tag/…> | 200 (instruction-PDF links) |
| 7 | <www.sfwmd.gov> …/Basic Search_Final.pdf | 200 |
| 8 | apps.sfwmd.gov/robots.txt (retry) | connection dropped |
| 9 | geoweb …/FeatureServer?f=json | 200 (service metadata, layers 0–16) |
| 10 | geoweb …/FeatureServer/16?f=json | 200 (field list) |
| 11–14 | geoweb …/query GET ×4 | connection dropped ×4 |
| 15 | geoweb …/MapServer/16/query POST (49-116453-P, trimmed) | 200, 1 feature |
| 16 | same POST, full fields + centroid request | 200, 1 feature (no centroid returned) |
| 17 | geoweb …/MapServer/14/query POST (pending, ordered latest-3) | connection dropped |
| 18 | geoweb …/MapServer/16/query POST (48-110135-P, full) | 200, 1 feature |
| 19–20 | collector live run: robots.txt + POST query (49-116453-P) | 200 / 200, 1 record, monitor `ok` |

## Collector

`src/permit_intel/collector_sfwmd.py` — `SFWMDCollector` subclasses
`SJRWMDCollector` (robots-before-fetch, identifying UA, per-host
rate limiting honoring crawl-delay, bounded transient retries,
HTTP errors never retried, failures recorded in `monitor_runs`).
`fetch_permit(permit_no=…)` / `fetch_permit(application_no=…)`
(exactly one; identifier whitelist-validated before interpolation
into the where clause); `fetch_permit_index(permit_no)` alias for
coordinator unification. `parse_sfwmd_query(payload, source_url,
retrieved_at)` returns `{"records", "rejects",
"exceeded_transfer_limit"}`; each record has the
`parse_prmtdocs_index` shape, with per-feature reject isolation
(`len(records) + len(rejects) == len(features)`), empty/error
payloads raising `CollectorError`. The single document entry per
record is a labeled metadata snapshot (`doc_type=
"metadata_snapshot"`, classification pinned `other`, SHA-256 of
canonical attributes) so status/attribute changes surface as
`revised_document` events; it is explicitly not a district
document. Applicant street address/postal code are not requested.
Geometry is not requested (metadata-only); `county`/`lat`/`lon`
are omitted rather than invented.

Recorded fixtures (fields trimmed):
`data/fixtures_live/sfwmd_49-116453-P.json`,
`data/fixtures_live/sfwmd_48-110135-P.json`,
`data/fixtures_live/sfwmd_robots_geoweb_404.html`.
Tests: `tests/test_sfwmd.py` (11 tests: recorded-parse
reconciliation ×2, snapshot labeling, pending-without-permit
identity, reject isolation/bad shapes, injected-opener collector
incl. robots-404 posture, robots-disallow block, 403-no-retry,
identifier validation, empty-is-failure, schema ingest).

## Live verification receipts

1. **49-116453-P / 260326-62786** — public notice (accessed
   2026-12-13, <https://floridapublicnotices.com/notices/11752409>):
   issued 2026-12-04, Osceola County Board of County
   Commissioners, 43.32 acres transportation, "Cross Prairie
   Parkway Extension from the C-31 Canal to Nolte," Osceola County.
   GIS record (2026-12-14): `PROJECT_NAME` identical,
   `ApplicantName` identical, `ProjectAcres` 43.32, `LandUse`
   Transportation, `IssueDate` 2026-12-04, `AppStatus`
   Resolved-Completed, `PermitStatus` Approved,
   `AppReceivedDate` 2026-03-31, `PermitExpirationDate`
   2031-12-04, city Kissimmee. **Exact reconciliation.**
   Collector live run into a scratch DB: 1 record, id
   `SFWMD-49-116453-P-260326-62786`, monitor run `sfwmd:live` /
   `ok` / docs_seen 1.
2. **48-110135-P / 240102-41833** — public notice (accessed
   2026-12-13, <https://legals.businessobserverfl.com/news/2024/jun/06/24-01844w/>):
   issued 2024-05-07, Hamlin Retail Partners North, LLC, 2.50
   acres commercial, "Hamlin NWC Lot 1 Outback," Winter Garden.
   GIS record: applicant identical, `ProjectAcres` 2.5, `LandUse`
   Commercial, `IssueDate` 2024-05-07, `PROJECT_NAME` "Hamlin Nwc
   Lot 1 Outback" (case differs), city Winter Garden. **Exact
   reconciliation modulo project-name casing.**

## Gaps and honest limits

- **No documents, no RAI.** RegPermitting attachments (RAI
  letters, responses, staff reports, permits) are not collected;
  SFWMD records in this product are metadata/status only. Any
  "no RAI" reading of an SFWMD record would be false — the correct
  statement is "documents not collected; district search is
  login/bot-walled for automation."
- **ERP only.** Consumptive use, well construction, Works of the
  District, ROW, and enforcement records live in other services/
  searches, unverified here.
- **Freshness** is the district's nightly attribution sync
  (service description), not real-time; status changes can lag a
  business day. **[verified as stated; lag not measured]**
- **Pending vocabulary unverified** live; stored verbatim.
- **No county, no coordinates** in the record (no county field;
  geometry/centroid not fetched). Polygon geometry is available
  from the same layer if a future geo workstream wants it, under
  the same politeness rules.
- **GET-query disconnects unexplained** (server/WAF behavior
  inferred, not confirmed); POST is the verified path and failures
  stay visible in `monitor_runs`.
- **Florida's Water Permitting Portal** (linked from the district
  Permits page) was not probed; it may offer a public cross-district
  view worth a separate polite pass.
- Coordinator unification still needed: CLI/watchlist wiring for
  `SFWMDCollector` (not edited here, per workstream boundaries).
