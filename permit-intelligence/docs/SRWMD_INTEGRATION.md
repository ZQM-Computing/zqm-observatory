# SRWMD integration — Suwannee River Water Management District

**Verdict: integrated-verified (metadata-only).** SRWMD e-permitting
runs on the same platform as SJRWMD, hosted at
`permitting.sjrwmd.com`, with a district API namespace
(`restapi-sr/`) whose document-metadata index is public, no-login,
and robots-allowed. `src/permit_intel/collector_srwmd.py` collects
it with the SJRWMD politeness machinery inherited unchanged.
Document *downloads* live under `/srapps`, which robots.txt
disallows, so collection is metadata-only — the same posture as
SJRWMD (`/apps`).

Access date for every citation and live fetch below: **2026-12-13**
(ET; 2026-12-14 UTC). Claims are labeled **[verified]** (observed
live or stated on a cited public page), **[inferred]** (reasoned
from cited evidence), or **[unverified]**.

License note: any SRWMD-derived dataset inherits the project's
**UNDECIDED** license status. Nothing here was sent, posted, or
published; no account was created; no login wall was approached.

## How SRWMD permitting surfaces work

- **[verified]** The district website is a CivicPlus site at
  `www.mysuwanneeriver.com`. Its ERP page says: "Click here and use
  the search button at the top of the page to check permit
  application status using the interactive map, application number,
  or owner name. Click ePermit to apply now online," and "The
  E-permitting site will require you to create an account" to
  submit. Issued ERPs "may be viewed in the E-permitting system"
  or on the Florida Water Permits website.
  <https://www.mysuwanneeriver.com/91/Environmental-Resource-Permit>
  (fetched live 2026-12-13, HTTP 200). Outbound links extracted
  from that page: ePermit →
  `https://permitting.sjrwmd.com/srep/#/ep`; legacy E-Permitting →
  `https://permitting.sjrwmd.com/srepermitting/jsp/start.jsp`;
  Florida Water Permits → `http://floridawaterpermits.com`;
  Florida's Permitting Portal → `http://flwaterpermits.com/`.
- **[verified]** Water-use permitting uses the same E-permitting
  login ("log-in to E-permitting and create a username and
  password"); issued water-use permits are viewable in
  E-permitting or on the Florida Water Permits website.
  <https://www.mysuwanneeriver.com/89/Water-Use-Permit>
  (search-indexed copy read 2026-12-13).
- **[verified]** FDEP ERP forms have long listed SRWMD's online
  submittal address as
  `https://permitting.sjrwmd.com/srepermitting/jsp/start.jsp`
  (alongside NWFWMD's `nwepermitting` on the same host) — SRWMD
  and NWFWMD e-permitting are hosted on SJRWMD's platform.
  Form 62-330.050(1) copies via
  <https://prodenv.dep.state.fl.us/DepStaging/api/dms/23.1520848.1>
  (read 2026-12-13).
- **[verified]** The current ePermit app (`/srep/`, Angular SPA,
  title "ePermit") loads a public runtime config at
  `/srep/assets/config.json` naming
  `API_URL = https://permitting.sjrwmd.com/restapi-sr/`,
  `DIST = srwmd`, `GIS_SEARCH_TOOL_URL =
  https://secure.sjrwmd.com/agws10/srprmt/`, and report/upload
  locations under `/srreports/`, `/srapp/`, `/srwlsshare/`
  (config fetched live 2026-12-13, HTTP 200, after two transient
  connection drops — the host drops connections intermittently,
  as already documented for SJRWMD). The app bundle
  (`/srep/main.f40bc0d0e3527a0d.js`, fetched once) constructs
  `api/custom/search/prmtDocs/{a}/{b}/{c}/{d}/{e}` exactly as the
  SJRWMD collector's verified endpoint, plus `regProjSrch` /
  `projSrch` project search. ERP, water-use (CUP), and
  well-construction (WWC) modules all appear in the config/bundle,
  i.e. one system for all three programs **[verified as surfaces;
  only ERP document metadata was collected]**.
- **[verified]** District public notices are a discovery surface:
  a "Notice of Receipt of Application(s)" page lists applications
  received in the preceding 30 days, and newspaper notices give
  full application numbers (e.g. ERP-075-255794-1, Levy County,
  received Sep 24, published Oct 9, 2026).
  <https://dgfc4k3gho5kh.cloudfront.net/09/11709009.pdf> and
  <https://www.cedarkeybeacon.com/levy-county/four-levy-county-permit-applications-now-under-district-review/>
  (both read 2026-12-13; secondary republications of district
  notices). The notice page's own URL was not fetched
  **[unverified]**.
- **[verified existence / unverified robots]** SRWMD publishes
  ArcGIS REST services at `gis.srwmd.state.fl.us` (e.g.
  `LMGIS/LM_Rivers_Buffer_200ft`, `RMGIS/RM_NFSEG_Fl_Wells` —
  service descriptions read via search index 2026-12-13:
  <http://gis.srwmd.state.fl.us/arcgis/rest/services/LMGIS/LM_Rivers_Buffer_200ft/MapServer>).
  No permit-specific GIS layer was confirmed, and robots.txt for
  that host could not be fetched from this VM (egress proxy tunnel
  403 on both attempts — an infrastructure block, not a district
  response), so **no GIS collection is claimed or attempted**.

## Endpoints

| Surface | URL | Posture |
| --- | --- | --- |
| District ERP page | `https://www.mysuwanneeriver.com/91/Environmental-Resource-Permit` | public; robots-allowed; Crawl-delay 10 |
| ePermit app | `https://permitting.sjrwmd.com/srep/#/ep` | public shell; account required to apply/submit |
| App runtime config | `https://permitting.sjrwmd.com/srep/assets/config.json` | public; names `restapi-sr/` API base |
| **Document metadata index** | `GET https://permitting.sjrwmd.com/restapi-sr/api/custom/search/prmtDocs/0/{offclId}/{seqNo}/0/0` | **public, no login, robots-allowed — collected** |
| Document downloads | `https://permitting.sjrwmd.com/srapps/idcplg?...dDocName=EREG_{regDocId}` | **robots-disallowed — never fetched** |
| Project search | `POST .../restapi-sr/api/custom/search/regProjSrch` (and `projSrch`) | in app bundle; **not tested** (SJRWMD twin dropped connections 2026-12-13); enumeration unverified |
| GIS REST | `gis.srwmd.state.fl.us/arcgis/rest/services/...` | existence verified via index; robots unverified (egress block); not collected |

### Collision hazard (verified, load-bearing)

The SJRWMD namespace `/restapi/` contains *different* applications
under the same numeric ids. `GET /restapi/api/custom/search/
prmtDocs/0/247081/1/0/0` returned a 2026 well-construction file
(`fullAppNo: "247081-1"`, WWC Permit Form, Water Well Completion
Report) — not SRWMD's ERP-007-247081-1. Same for 255794. A
collector that guessed the SJRWMD endpoint for SRWMD ids would
silently ingest another district's file. Defenses in
`collector_srwmd.py`: only `/restapi-sr/` is ever queried, and
every row's `fullAppNo` must match SRWMD
`{type}-{county3}-{offclId}-{seqNo}` form for the requested
application or the row is rejected and counted.

## Robots outcome (verbatim)

`https://permitting.sjrwmd.com/robots.txt` (HTTP 200, 2026-12-13;
identical to the recorded SJRWMD fixture
`data/fixtures_live/robots_permits.txt`):

```text
User-agent: *
Disallow: /apps
Disallow: /nwapps
Disallow: /srapps
```text

So `/restapi-sr/`, `/srep/` are allowed; document downloads under
`/srapps` are disallowed and were not fetched.

`https://www.mysuwanneeriver.com/robots.txt` (HTTP 200,
2026-12-13; full text recorded at
`data/fixtures_live/srwmd_robots_mysuwanneeriver.txt`): for
`User-agent: *` it disallows admin/search/map paths (`/admin`,
`/Search`, `/map.aspx`, `/publiclogin.aspx`, etc.) and sets
**`Crawl-delay: 10`**; `/91/...` and `/DocumentCenter/...` are
allowed. A named block disallows a list of AI/SEO crawlers
(GPTBot, ClaudeBot, CCBot, AhrefsBot, …); our identifying
user-agent is not among them and we do not impersonate any listed
agent. This collector does not fetch that host; any future
notice-page collector must use `min_interval >= 10` there.

`https://gis.srwmd.state.fl.us/robots.txt`: **unverified** — both
attempts failed at this VM's egress proxy (`Tunnel connection
failed: 403 Forbidden`) before reaching the district. No claim
made; no GIS fetching until robots can be read.

## Identity crosswalk

- **[verified]** SRWMD application numbers are
  `{type}-{county3}-{offclId}-{seqNo}`: `ERP-007-247081-1`
  (ERP, Bradford County 007), `ERP-075-255794-1` (ERP, Levy
  County 075), `ERP-001-210182-3` (Alachua 001), `2-007-220177-3`
  (water-use, Bradford). County codes match Florida's alphabetical
  odd-number county codes **[inferred from the four examples]**.
  Notices sometimes cite the short form `255908-1`.
- Schema mapping: internal id `SRWMD-{fullAppNo}` (e.g.
  `SRWMD-ERP-007-247081-1`), `agency = SRWMD`,
  `permit_no = {type}-{county3}-{offclId}` (e.g.
  `ERP-007-247081`), `sequence = {seqNo}`. The endpoint is keyed
  by the numeric `offclId` + `seqNo` only; type/county are
  recovered from, and validated against, each row's `fullAppNo`.
- The index states document metadata only (regDocId, docType,
  webCmmnts label, docDt/uploadDt, docSize, docUrl); `appNm` is
  null in verified responses, so title/applicant/status are
  omitted, not invented — same as SJRWMD. The app bundle's search
  model carries `projNm`/`applNm`/`appStts` fields, so public
  search likely returns title/applicant/status **[inferred;
  unverified live — project-search POST not tested]**.
- RAI correspondence is visible in the index: docType
  `RAIs, RAI Responses and Timeframe Correspondence` with labels
  `RAI :: Main/Cover Letter`, `RAI Response - Partial :: Plans`,
  `RAI Response Extension - Granted :: Main/Cover Letter`, etc.
  **[verified]**. Document bodies remain behind the
  robots-disallowed download path.

## Live verification receipts (2026-12-13 ET)

All direct requests used user-agent
`ZQM-Permit-Intelligence/0.1 (public permit monitoring; contact:
zqmcomputing@gmail.com)`, spaced ≥3 s apart (≥11 s before the
mysuwanneeriver.com page fetch, honoring its Crawl-delay: 10 once
known). **Total direct requests: 19**, including failures/retries:

1. `mysuwanneeriver.com/robots.txt` — connection dropped (retry below)
2. `permitting.sjrwmd.com/robots.txt` — connection dropped (retry below)
3. `gis.srwmd.state.fl.us/robots.txt` — egress tunnel 403
4. `mysuwanneeriver.com/robots.txt` — 200 (recorded)
5. `permitting.sjrwmd.com/robots.txt` — 200 (verbatim above)
6. `mysuwanneeriver.com/91/Environmental-Resource-Permit` — 200; ePermit links extracted
7. `/restapi/.../prmtDocs/0/255794/1/0/0` (SJRWMD namespace hypothesis) — 200, 4 rows, **wrong district's WWC file** (collision evidence)
8. `/restapi/.../prmtDocs/0/247081/1/0/0` — 200, 9 rows, **wrong district's WWC file** (collision confirmed)
9. `/srep/` — connection dropped (retry below)
10. `/srep/` — 200 (app shell)
11. `/srep/main.f40bc0d0e3527a0d.js` — 200 (endpoint construction + config-loader read)
12–13. `/srep/assets/config.json` — connection dropped ×2 (bounded retries)
12. `/srep/assets/config.json` — 200 (`API_URL = .../restapi-sr/`)
13. `/restapi-sr/.../prmtDocs/0/247081/1/0/0` — 200, **76 rows**, all `fullAppNo = ERP-007-247081-1`
14. `/restapi-sr/.../prmtDocs/0/255794/1/0/0` — 200, **11 rows**, all `fullAppNo = ERP-075-255794-1`
15. `gis.srwmd.state.fl.us/robots.txt` retry — egress tunnel 403 again; stopped
18–19. Collector verification run (scratch DB): robots 200 +
    `/restapi-sr/.../prmtDocs/0/255794/1/0/0` 200 via
    `SRWMDCollector.fetch_permit_index("ERP-075-255794-1")` →
    11 documents, 0 rejects, `monitor_runs` row
    `source=srwmd:live, status=ok, docs_seen=11`; regDocId set
    identical to the recorded fixture.

Reconciliation against public sources:

- **ERP-007-247081-1** (Cypress Run Boat Ramp): application rows
  2023-09-27; RAI cover letter regDocId 399839 dated 2023-10-27;
  fee receipts from 2023-10-16; RAI-response extension granted
  regDocId 406950 dated **2024-01-16**, matching the district's
  public RAI-extension letter of Jan 16, 2024 for this permit
  (<https://prodenv.dep.state.fl.us/DepStaging/api/dms/45.107175.1>,
  read 2026-12-13). Title-only classification: RAI →
  `rai_letter`, fee receipt → `fee_receipt` (fee gate holds),
  extension → `extension_request`.
- **ERP-075-255794-1** (Levy County): application rows
  **2026-09-24**, matching the public notice's Sep 24 receipt
  date (the notice republication's "2025" year appears to be an
  error; the index and the Oct 9, 2026 publication agree on
  2026); RAI cover letter regDocId 530150 dated 2026-10-13.

Fixtures (fields trimmed to parser inputs, provenance recorded):
`data/fixtures_live/srwmd_prmtdocs_247081_1.json` (76 rows),
`data/fixtures_live/srwmd_prmtdocs_255794_1.json` (11 rows),
`data/fixtures_live/srwmd_robots_mysuwanneeriver.txt`.
Tests: `tests/test_srwmd.py` (14 tests: identity parsing, recorded
counts/identity, RAI/fee/extension classification, provenance,
wrong-namespace rejection, injected-opener live path incl.
namespace assertion and `/srapps` robots block, empty-index
failure visibility).

## Gaps / not claimed

- **Sequence/application enumeration unverified.** The verified
  endpoint is per-application-per-sequence; sequences must be
  named explicitly (full reference or `sequences=[...]`). The
  project-search POST (`regProjSrch`/`projSrch`) exists in the
  public app bundle but was not tested — the SJRWMD twin dropped
  connections on polite attempts, and guessing a payload was out
  of scope. Title/applicant/status therefore remain uncollected.
- **Document bodies not collected** (`/srapps` robots-disallowed).
  RAI item extraction needs text; metadata-only monitoring
  detects new RAI/response/fee documents and dates, like SJRWMD.
- **Water-use / well-construction / WOD types**: same platform and
  identity form observed (`2-007-220177-3` in a board packet
  summary; WWC/CUP modules in config), but only ERP indexes were
  verified live. Other type prefixes should be verified per type
  before claiming coverage; rows with unexpected `fullAppNo`
  forms are rejected visibly rather than guessed at.
- **GIS layers**: existence verified, robots unverified (egress
  block), no permit layer confirmed, nothing collected.
- **Notice-of-receipt page**: discovery surface verified via
  republications; the page itself not fetched (Crawl-delay 10
  applies when it is).
- Coordinator unification still needed: CLI/watchlist wiring for
  `SRWMDCollector` (this workstream deliberately did not edit
  `cli.py`, `collector.py`, `db.py`, or `config/watchlist.json`).
