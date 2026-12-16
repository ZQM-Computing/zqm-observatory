# Volusia brief — rights review pass 1 extension: discharge, land-pressure, corroboration

**Status:** Research/documentation only (2026-12-16). No operation is
approved by this document. Companion to `volusia-rights-review-spine.md`
(same verdict key: `clearable` / `conditional` / `unknown` / `blocked`).
All sources remain `BLOCKED_PENDING_REVIEW` / `unapproved` until
per-operation clearance decisions are recorded. Registry state verified
on PR #118 branch (`a0e472c`): every source below is `unapproved`;
matrix rows `blocked_pending_review`.

## A. Discharge / compliance theme

### A1. `fdep-npdes-permit-lists` + `fdep-erp-permit-search` (FDEP portals)

Evidence: FDEP Find-a-Permit page (fetched 2026-12-16) lists NPDES
stormwater permit lists (CGP/MSGP/MS4) with the note *"Permits issued
populate these systems one date after issuance date"*; ERP search is a
landing-page-only portal in the catalog. **No data-reuse terms were
present on the fetched page** (footer carries © 2026 Florida DEP and a
translation disclaimer only).

| Operation | Verdict | Basis |
| --- | --- | --- |
| query | conditional | public portal discovery; one-day populate lag noted |
| download | unknown | no download terms fetched |
| retain / transform | unknown | no terms found |
| spatial join | unknown | no terms found |
| display | unknown | no terms found |
| redistribute / commercial | unknown | no terms found |

Open: FDEP GIS Open Data general terms (shared with spine §4); whether
permit-list artefacts are downloadable files vs portal views.

### A2. `sjrwmd-erp-mapserver` (SJRWMD EPermit_ERP MapServer)

Evidence: live service directory (fetched 2026-12-16):
`permitting.sjrwmd.com/arcgis02/rest/services/SJRWMD/EPermit_ERP/MapServer`
— layers ERP Boundaries / Pending / Currently Permitted; Supported
Operations: Export Map, Identify, Query; MaxRecordCount 2000.
**Copyright Text is empty and no use-limitation text is present.**

| Operation | Verdict | Basis |
| --- | --- | --- |
| query | conditional | public REST Query advertised; paginate at 2000 |
| download | conditional | Query/Export advertised |
| retain / transform / spatial join | unknown | no terms on service page |
| display | conditional | map export advertised; no attribution text given to carry |
| redistribute / commercial | unknown | no terms found |

Open: SJRWMD data-use policy (district GIS portal returned HTTP 403 to
the fetcher — terms must be obtained via its public pages or records
request); layer semantics for Pending vs Currently Permitted.

### A3. `volusia-connect-live-permits` (Volusia County)

Evidence: county Permit Center page (fetched 2026-12-16) — application/
inspection workflow content; footer *"All Rights Reserved © 2026
Volusia County"*; **no GIS/permit-data reuse terms on the fetched page**.
Catalog status: `landing_page_only`.

| Operation | Verdict | Basis |
| --- | --- | --- |
| query | unknown | no public data API identified; workflow portal only |
| download / retain / transform / join / display | unknown | no terms found |
| redistribute / commercial | unknown | rights-reserved footer counsels caution until terms obtained |

Open: county GIS data terms page; whether permit artefacts are public
records downloadable in bulk; Connect Live API existence (not assumed).

## B. Land-pressure theme

### B1. `sjrwmd-hydrology` + `sjrwmd-gis-data` (SJRWMD portals)

Evidence: cataloged `landing_page_only` / public portal; district GIS
portal `ra.sjrwmd.com/data/gis/` returned HTTP 403 to the fetcher in
pass 1. No terms extracted.

| Operation | Verdict | Basis |
| --- | --- | --- |
| query | unknown | portal access confirmed in catalog; terms unobtained |
| download / retain / transform / display | unknown | no terms found |
| redistribute / commercial | unknown | no terms found |

Open: SJRWMD data policy (same blocker as A2); hydrologic-data product
list vs ERP layers overlap.

### B2. `fdep-gis-open-data` (FDEP GIS portal)

Evidence: cataloged `landing_page_only`; terms page not yet fetched
(shared open item with spine §4/A1).

| Operation | Verdict | Basis |
| --- | --- | --- |
| query / download | unknown | endpoint(s) per dataset unconfirmed in pass 1 |
| retain / transform / display / redistribute / commercial | unknown | no terms fetched |

Open: FDEP GIS Open Data terms + per-dataset service inventory
(GeoPDF/ArcGIS REST/OGC API Records per the #118-era catalog notes).

### B3. `usfws-nwi` (National Wetlands Inventory)

Evidence: USFWS data-download page (fetched 2026-12-16): seamless
wetlands data downloadable **by HUC8 watershed or by state** (GeoPackage/
FileGeodatabase/Shapefile), refreshed biannually in October and May;
page directs users to read the **Disclaimer, Data Limitations,
Exclusions, and Precautions, and the Wetlands Geodatabase User Caution**
before use. Explicit public-domain/redistribution wording was not on
the fetched page itself (terms live on the linked Disclaimer page).

| Operation | Verdict | Basis |
| --- | --- | --- |
| query | conditional | HUC8/state downloads designed for GIS analysis; use Mapper/WMS notions per page |
| download | conditional | published download path (HUC8 fits Review 19 basins directly); heed Oct/May refresh + metadata dates |
| retain | conditional | retain with metadata/disclaimer cautions attached |
| transform | conditional | GIS analysis is the stated download purpose; carry limitations into derivatives |
| display | conditional | must carry preliminary-data limitations; not a jurisdictional determination |
| redistribute | unknown | confirm on Disclaimer page before clearance |
| commercial use | unknown | same |

Open: NWI Disclaimer + Data Limitations pages (jurisdictional-use
prohibition scope); metadata vintage per HUC8 fetch at clearance time.

## C. Corroboration theme

### C1. NOAA CO-OPS APIs (`noaa-coops-data-api`, metadata, derived-product)

Evidence: CO-OPS Data Retrieval API docs (fetched 2026-12-16): public
retrieval of observations/predictions; **per-request length limits by
interval** (e.g. 6-min ≤ 1 month, hourly ≤ 1 year, daily means ≤ 10
years; verified water-level data lag ~1 month); **throttling** section
advises sleep/spacing between calls and downloading only what's needed.
Explicit reuse/license wording was not on the fetched dev page.

| Operation | Verdict | Basis |
| --- | --- | --- |
| query | conditional | documented public API; observe length limits + throttling best practice |
| download | conditional | same; plan windowed pulls (≤1yr hourly, ≤10yr daily) |
| retain | unknown | no retention terms fetched |
| transform | unknown | same |
| display | unknown | same |
| redistribute | unknown | same |
| commercial use | unknown | same |

Open: CO-OPS/NOAA data-policy page (federal public-domain norms likely
but must be evidenced, not assumed); derived-product vs raw distinctions;
station coverage for Volusia-adjacent gauges at clearance time.

### C2. STAC catalogs (no single catalog source in registry)

Evidence: the #118 catalog carries **no standalone STAC source row** —
STAC appears only as an interface pattern (USGS Water Data OGC API
family) and in the roadmap. Pass-1 fetch of the STAC spec repo failed
(HTTP 404 on the guessed URL); spec-level licensing mechanics
(item/collection `license` field, SPDX identifiers, asset-level rights)
therefore remain **unverified in this pass**. Governing principle from
Packet A stands regardless: a STAC catalog grants no rights by itself;
each item/collection and asset needs its own license check.

| Operation | Verdict | Basis |
| --- | --- | --- |
| query (catalog metadata) | unknown | no specific Volusia-relevant STAC catalog yet named in intake |
| download / retain / transform / display (assets) | unknown | per-item license review required; no catalog selected |
| redistribute / commercial | unknown | same |

Open: nominate specific STAC catalogs/collections relevant to Volusia
land-pressure/water themes; verify spec licensing mechanics from the
canonical STAC site; per-asset license extraction tooling.

## Extension summary

- **No theme produced a `clearable` verdict.** Strongest conditionals:
  SJRWMD EPermit_ERP Query/Export (A2), USFWS NWI HUC8 downloads (B3,
  disclaimer-conditioned), NOAA CO-OPS documented API (C1,
  limits/throttling-conditioned).
- **Weakest evidence:** SJRWMD portals (403), Volusia County (no API or
  terms), FDEP portal-level sources (terms page unfetched), STAC (no
  catalog nominated yet).
- **No explicit prohibitions found** anywhere in this extension either;
  unknowns remain evidence gaps. Pass-2 pulls now span both documents:
  SJRWMD data policy, FDEP GIS terms, NWI Disclaimer, CO-OPS data
  policy, WQP data-use policy, ECHO per-service terms, USGS
  samples/citation confirmation.
- **No clearance decisions taken.**

## Pass 2 addendum (2026-12-16)

Research-only fetches; no data queries. Review 22 holds all clearances.

- **SJRWMD (A2/B1):** district GIS portal still returns HTTP 403 to the
  fetcher; data-use policy remains unobtained. Verdicts unchanged —
  this is the single largest evidence blocker for the discharge theme.
- **FDEP portals (A1/B2):** GIS program page confirms a public Open
  Data Portal (search/analyze/download publicly available DEP GIS
  data) but carries no reuse terms text. Verdicts unchanged; the
  portal's own terms page is the pass-3 target.
- **USFWS NWI (B3):** guessed Disclaimer URL 404'd; the download page's
  linked Disclaimer/Data-Limitations pages remain unfetched. Verdicts
  unchanged (conditional set stands; redistribute/commercial unknown).
- **NOAA CO-OPS (C1):** guessed about/policy URL 404'd; no federal
  reuse statement yet evidenced from CO-OPS' own pages. Verdicts
  unchanged (query/download conditional on documented limits/throttling).
- **STAC (C2):** unchanged — no catalog nominated; spec mechanics still
  unverified from canonical sources.

## Pass 3 addendum (2026-12-16)

Followed actual linked targets resolved from fetched pages.

### B3 USFWS NWI — disclaimer fetched (upgrades)

The download page's actual disclaimer link
(`/page/wetlands-geodatabase-disclaimer`) was fetched. Key text:
NWI data use a biological definition and *"may not be consistent with
wetland boundaries established according to the federal regulatory
definition of wetlands under the Clean Water Act"*; mapping does not
account for post-mapping landscape change; mapper data *"should not be
interpreted as representing the presence, absence, or extent of
wetlands that may be covered under one or more federal, state, Tribal,
or local laws"*; users are directed to USACE for compliance.

**Updated verdicts:** query/download/retain/transform/display remain
`conditional`, now with the disclaimer conditions evidenced;
**redistribute/commercial remain `unknown`** (the disclaimer contains
no redistribution sentence). Brief display must carry the
preliminary/non-jurisdictional limitation verbatim in substance.

### C1 NOAA CO-OPS — data policy closed (major upgrade)

The CO-OPS Disclaimers page (linked from the site header, fetched
2026-12-16) states under "Use of Data and Products":

> *"The information on government servers are in the public domain,
> unless specifically annotated otherwise, and may be used freely by
> the public... NOS requests that attribution be given whenever NOS
> material is reproduced and re-disseminated."*

It also warns raw data are preliminary, *"released for limited public
use as preliminary data to be used only with appropriate caution,"*
and that modified content must not be presented as official material;
data provided "as is" with warranty/liability disclaimers.

**Updated verdicts:** query `conditional` (documented length limits +
throttling guidance from pass 1); download/retain/transform/display/
redistribute `clearable` (public-domain statement + attribution
request); commercial use `clearable-pending` (no commercial restriction
stated; "used freely by the public" — confirm at clearance). Raw-data
caution condition applies to preliminary products.
Per Review 22, **no clearance is recorded yet** — this upgrades the
evidence position only.

## Pass 3b addendum (2026-12-16) — SJRWMD alternate access

- Both alternate district pages (`sjrwmd.com/data/hydrologic/` and
  `sjrwmd.com/data/gis/`) return HTTP 403 to the fetcher, same as the
  `ra.sjrwmd.com` portal in pass 1. No circumvention attempted (no
  login/paywall bypass; fetcher-only access).
- **SJRWMD data-use policy remains the largest single evidence gap**
  for the discharge theme (A2/B1). Lawful closure paths (scheduled
  work): district public-records/data request, or terms obtained
  through a human browser session and recorded with provenance.
- Verdicts unchanged across A2/B1.
