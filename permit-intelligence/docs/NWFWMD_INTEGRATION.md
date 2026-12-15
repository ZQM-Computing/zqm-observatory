# NWFWMD integration — Northwest Florida Water Management District

**Verdict: integrated-verified** (metadata-only, same posture as SJRWMD).
Collector: `src/permit_intel/collector_nwfwmd.py`; tests:
`tests/test_nwfwmd.py` (15 tests); recorded fixtures:
`data/fixtures_live/nwfwmd_*.json`. All live work 2026-12-13 evening ET
(2026-12-14 UTC), public no-login surfaces only, identifying
user-agent `ZQM-Permit-Intelligence/0.1`, spaced requests.
**Total live requests: 20** (itemized below; includes 3 transient
disconnect retries — the permitting host drops connections
intermittently, as already documented for SJRWMD).

License for any derived data product: **UNDECIDED**.

## What NWFWMD publishes (research, with evidence labels)

- **ePermit portal (verified).** NWFWMD's permitting portal is the
  shared SJRWMD-hosted ePermit app at
  `https://permitting.sjrwmd.com/nwep/` (Angular SPA; title
  "ePermit"). The district site links it as "ERP Document Search",
  "Well Data Search", and "ePermit Log-on"
  (<https://nwfwater.com/permits/help/>, accessed 2026-12-13), and
  describes public training for "the new NWFWMD ePermit Portal"
  (<https://nwfwater.com/permits/agriculture/>, accessed 2026-12-13).
  Legacy surfaces also linked from nwfwater.com:
  `https://permitting.sjrwmd.com/nwepermitting/jsp/start.jsp`
  ("Permit Portal" / "E-Permitting Application"),
  `.../nwepermitting/jsp/Search.do?theAction=PermitNumSearch`
  ("E-Permitting Document Search"), and a staff login at
  `.../nwereg/faces/jsp/dashboard/login.jsf` (login-walled; not used).
  Receipt notices are linked as
  `https://permitting.sjrwmd.com/nwep/#/NWRcptNotices`.
- **API base (verified).** The app's public runtime config
  `https://permitting.sjrwmd.com/nwep/assets/config.json`
  (accessed 2026-12-13) states `DIST=nwfwmd` and
  `API_URL=https://permitting.sjrwmd.com/restapi-nw/`. The SJRWMD
  namespace `/restapi/` returns `[]` for NWFWMD project ids
  (verified for 333789-1) — district namespace matters.
- **Programs (verified).** ERP, water use (consumptive use), water
  well construction, dam safety, agricultural surface water, and
  minor forestry all route through ePermit per nwfwater.com permit
  pages (accessed 2026-12-13). The receipt-notices feed confirms
  live program mix (below).
- **GIS / open data (verified catalog; no permit layer found).**
  NWFWMD publishes an ArcGIS Hub open-data site,
  <https://nwfwmd-open-data-nwfwmd.hub.arcgis.com/> (linked as "Open
  Data Site" from <https://nwfwater.com/Data-Publications/GIS-Mapping/GIS-Data-Directory/>,
  accessed 2026-12-13 via search index). Its DCAT feed
  (`/api/feed/dcat-ap/2.0.1.json`, fetched 2026-12-13 after honoring
  the hub's crawl-delay) lists 29 datasets — basins, land use
  2010–2022, springs/springsheds, county/district boundaries, water
  supply planning regions, public water service areas, etc. **No
  permit/ERP/well layer is in that catalog.** A third-party snippet
  mentioned `geoservices.nwfwmd.state.fl.us` (unverified; not
  fetched). The ePermit config also names a GIS search tool at
  `https://secure.sjrwmd.com/agws10/nwprmt/` (unverified; not
  fetched — separate host, robots not checked).

## Robots + access posture (verbatim, fetched 2026-12-13)

`https://permitting.sjrwmd.com/robots.txt` (200):

```text
User-agent: *
Disallow: /apps
Disallow: /nwapps
Disallow: /srapps
```text

So `/restapi-nw/` and `/nwep/` are allowed; document **downloads**
(docUrl path `/nwapps/idcplg?...`) are robots-disallowed and are
**not fetched** — metadata-only collection, exactly as SJRWMD
(`/apps` there, `/nwapps` here).

`https://nwfwater.com/robots.txt` (200):

```text
User-agent: *
Disallow: /wp-admin/
Allow: /wp-admin/admin-ajax.php

Sitemap: https://nwfwater.com/wp-sitemap.xml
```text

`https://nwfwmd-open-data-nwfwmd.hub.arcgis.com/robots.txt` (200):
`Crawl-delay: 60` plus disallows for `/sites/`, `/admin/`,
`/sessions/`, `/groups/`, `/people/`, `/workspace/`. The single
DCAT fetch waited >60 s after the robots fetch.

No login wall, CAPTCHA, or bot wall was encountered on the surfaces
used. Nothing was circumvented.

## Endpoints used (all GET, public, no login)

Base: `https://permitting.sjrwmd.com`

| Endpoint | Returns | Verified |
| --- | --- | --- |
| `/restapi-nw/api/custom/search/prmtDocs/0/{offclId}/{seq}/0/0` | Document-metadata rows: `regDocId`, `docType`, `docName`, `docDt`/`uploadDt` epoch-ms, `docSize`, `webCmmnts`, `letterCmmnts`, `docDsc`, `docUrl` (`/nwapps/...`, not fetched), `fullAppNo`, `curId`, `offclId`, `seqNo`; `appNm` null | 333789-1 → 11 rows; 333293-1 → 11 rows |
| `/restapi-nw/api/custom/search/projectDtls/{curId}` | `projNm`, `applicantNm`, `ownerNm`, `prmtStts`, `fullAppNo`, `recvDt`, decision/clock dates | 333789 → title/applicant/status below |
| `/restapi-nw/api/custom/search/NWRcptNoticesList/` | Recent receipt notices: `projNm`, `applNm`, `cntyNm`, `recvDt`, `ruleTpAlias`, `fullAppNo`, `curId` | 216 rows, receipts 2026-11-30..2026-12-11 |

Receipt-notice program mix in the recorded 216 rows: Water Well
Construction 193, ERP Individual 14, ERP Permit
Determination/Exemption 7, WUP Individual (40A-2) < 1 mgd 2.
RAI correspondence, when it exists, appears in prmtDocs as document
rows (docType/comment fields), same as SJRWMD; neither verified
project had an RAI row yet (both recently received; one had a fee
receipt, one a withdrawal letter — see receipts below). Whether
RAI letters are labeled identically to SJRWMD's is **inferred**
(same app/platform), not yet verified on an NWFWMD RAI row.

Not exercised: the app's `projSrch` / `regProjSrch` POST search
(SJRWMD's `regProjSrch` dropped connections 2026-12-13), contractor
search, and all authenticated endpoints. Enumeration therefore =
explicit sequences + receipt-notice discovery, same limitation as
SJRWMD, stated in the collector.

## Identity crosswalk

- NWFWMD `fullAppNo` examples (verified): `IND-113-333789-1`,
  `IND-113-333293-1` (ERP Individual, county code 113 = Santa Rosa
  in both verified cases — county-code mapping itself inferred),
  `PDEX-113-334115-1`, `IND-073-334114-1` (Leon),
  `2E-005-294884-6` (water use). Pattern:
  `{type}-{countycode}-{offclId}-{sequence}`.
- Collector permit id: **`NWFWMD-{offclId}-{sequence}`**
  (e.g. `NWFWMD-333789-1`), agency `NWFWMD`, `permit_no`=offclId,
  `sequence`=seq — parallel to `SJRWMD-{permit_no}-{sequence}`.
  `fullAppNo` and `curId` ride in the record's `nwfwmd` crosswalk
  dict. **curId ≠ offclId in general** (receipt example: curId
  334122 vs offclId 294884 seq 6); projectDtls is addressed by
  curId, prmtDocs by offclId+seq (first path arg is curId, 0 =
  unspecified, per the app bundle's call sites).
- Older NWFWMD ERP numbers in public PDFs use other formats
  (e.g. `IND-131-7626-2`, plain `1514` from 2013 — search-index
  evidence, accessed 2026-12-13). Whether legacy numbers resolve
  through prmtDocs is **unverified**; the collector's tail-parse
  (`-{offclId}-{seq}`) handles the current format and rejects
  anything else per-row rather than guessing.
- Well permits also appear in a county-prefixed form in public
  documents (e.g. `MO-C-315838-1`, 2024, via a DEP-hosted copy —
  search-index evidence). Receipt notices give well applications
  numeric fullAppNo tails, which is what the collector keys on.

## Live verification receipts (2026-12-13)

Known projects were identified from public posts by a Santa Rosa
County civic group linking the NWFWMD ePermit portal (project
numbers, names, applicants, received dates), then reconciled
against the API:

1. **333789-1 "Mayburn Bridge Road Subdivision"** — public post:
   received 2026-11-18, applicant Walther Land Group, LLC, Santa
   Rosa County (Milton), status Review. API: prmtDocs 11 rows
   (10 Application dated 2026-11-18 + Correspondence
   "Pending Application Correspondence :: Fee Receipt",
   regDocId 1591772, 2026-12-04); projectDtls: projNm "Mayburn
   Bridge Road Subdivision", applicantNm/ownerNm "Walther Land
   Group, LLC", prmtStts "Pending", fullAppNo `IND-113-333789-1`,
   recvDt 2026-11-18. **Reconciles** (status wording differs:
   portal UI "Review" vs API "Pending" — recorded as-is).
   Fee-receipt row classifies `fee_receipt`, never substantive.
2. **333293-1 "Muir Estates"** — public post: received 2026-10-20,
   applicant Mullins LLC, status Pending. API: prmtDocs 11 rows
   (10 Application dated 2026-10-20 + Correspondence "Application
   Withdrawal - Request :: Main/Cover Letter", regDocId 1581914,
   2026-10-26); fullAppNo `IND-113-333293-1`. **Reconciles** on
   identity/dates; the withdrawal post-dates the public post.
3. **Collector end-to-end** (in-memory scratch DB, seeded DB
   untouched): `NWFWMDCollector.fetch_permit_index("333789",
   sequences=[1])` → 11 documents, 0 rejects, permit enriched
   title/applicant/status as above, monitor_runs row
   `source=nwfwmd:live, status=ok, docs_seen=11`. One transient
   disconnect was retried within the inherited bounded policy.
4. **Receipt notices**: 216 rows as above; neither verified
   project appears (both received before the 2026-11-30 window
   start) — consistent with a rolling ~2-week receipt window
   (window length inferred from one snapshot).

## Requests made (20 total, all spaced ≥2 s per host; hub >60 s)

1. robots.txt × 3 hosts (permitting.sjrwmd.com, nwfwater.com, hub)
2. `GET /nwep/` (portal landing)
3. `GET /restapi/.../prmtDocs/0/333789/1/0/0` (SJ namespace → `[]`)
4. `GET /restapi/.../prmtDocs/0/333293/1/0/0` (disconnect)
5. `GET nwfwater.com/permits/agriculture/`
6. `GET /nwep/main.*.js` (public app bundle; endpoint shapes)
7. `GET nwfwater.com/permits/help/`
8. `GET hub.../api/feed/dcat-ap/2.0.1.json`
9. `GET /nwep/assets/config.json` × 2 attempts (1 disconnect)
10. `GET /restapi-nw/.../prmtDocs/0/333789/1/0/0`
11. `GET /restapi-nw/.../prmtDocs/0/333293/1/0/0`
12. `GET /restapi-nw/.../NWRcptNoticesList/`
13. `GET /restapi-nw/.../projectDtls/333789`
14. Collector verification: robots.txt, prmtDocs 333789-1 × 2
    attempts (1 disconnect), projectDtls/333789

Web-search queries (search index, not district hosts) are not
counted above.

## Collector design notes

- `NWFWMDCollector` subclasses `SJRWMDCollector`, inheriting
  robots-before-fetch, identifying UA, per-host rate limiting with
  crawl-delay, bounded transient retries (never on HTTP errors),
  and monitor_runs recording (ok/partial/failed, rejects surfaced).
  Shared files (`collector.py`, `cli.py`, `db.py`,
  `config/watchlist.json`) were not edited; coordinator does
  unification (CLI/watchlist wiring is a follow-up).
- Parsers produce the SJRWMD record shape; per-row reject
  isolation; empty index = visible failure, never "no activity";
  enrichment identity-checked (offclId/seqNo mismatch raises);
  fixture-manifest mode refused rather than misread.
- Fixtures are recorded responses with fields trimmed (internal
  user ids dropped); receipt-notice fixture is first 15 of 216 rows.

## Gaps / unverified

- Full search enumeration (`projSrch` POST) not exercised; RAI-row
  labeling on NWFWMD inferred from the shared platform, not yet
  seen on a live NWFWMD RAI.
- Legacy permit-number formats (pre-ePermit ERP numbers, well
  `MO-C-...` form) not verified against prmtDocs.
- GIS permit layer: none in the Hub catalog; `secure.sjrwmd.com`
  GIS search tool and `geoservices.nwfwmd.state.fl.us` unverified
  (not fetched). No geometry is collected for NWFWMD permits yet;
  county is available from receipt notices only.
- Receipt-notice window length and completeness inferred from one
  snapshot; status vocabulary (`Pending`, etc.) not mapped to the
  internal taxonomy.
- Document text remains unavailable under robots (metadata-only);
  a permitted path to document content would be district
  permission or public-records request — not pursued here.
- License for derived data products: **UNDECIDED**.
