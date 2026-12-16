# Volusia brief — rights review pass 1 extension: discharge, land-pressure, corroboration

**Status:** Research/documentation only (2026-12-16). No operation is
approved by this document. Companion to `volusia-rights-review-spine.md`
(same verdict key: `clearable` / `conditional` / `unknown` / `blocked`).
All sources remain `BLOCKED_PENDING_REVIEW` / `unapproved` until
per-operation clearance decisions are recorded. Registry state verified
on PR #118 branch (`a0e472c`): every source below is `unapproved`;
matrix rows `blocked_pending_review`.

Verdicts assess rights evidence, not interface capability. A public
portal, API operation, or downloadable file does not by itself authorize
querying, reuse, or redistribution; without terms that support an
operation, its verdict remains `unknown`.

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
| query | unknown | portal availability and its one-day populate lag do not establish query rights |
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
| query | unknown | REST Query availability and pagination limit do not establish query rights |
| download | unknown | Query/Export availability does not establish download or reuse rights |
| retain / transform / spatial join | unknown | no terms on service page |
| display | unknown | map export availability is not a display license |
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
before use. See the [official download page](https://www.fws.gov/program/national-wetlands-inventory/data-download)
and [linked disclaimer](https://www.fws.gov/page/wetlands-geodatabase-disclaimer).
Explicit reuse or redistribution wording was not found on either page.

| Operation | Verdict | Basis |
| --- | --- | --- |
| query | unknown | public download and map interfaces do not establish query rights |
| download | unknown | a published download path does not itself grant download or reuse rights |
| retain | unknown | no reuse terms fetched |
| transform | unknown | GIS purpose and data limitations do not grant transformation rights |
| display | unknown | disclaimer conditions describe data fitness, not display permission |
| redistribute | unknown | confirm on Disclaimer page before clearance |
| commercial use | unknown | same |

Open: determine whether a separate NWI reuse policy governs
redistribution or commercial use; record metadata vintage per HUC8 at
clearance time.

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

Open: confirm whether terms vary between raw and derived products and
whether endpoint-specific exceptions apply; verify station coverage for
Volusia-adjacent gauges at clearance time.

### C2. STAC catalogs (no single catalog source in registry)

Evidence: the #118 catalog carries **no standalone STAC source row** —
STAC appears only as an interface pattern (USGS Water Data OGC API
family) and in the roadmap. Pass-1 fetch of the STAC spec repo failed
(HTTP 404 on the guessed URL). The [canonical STAC site](https://stacspec.org/en/about/stac-spec/)
links to the [Collection](https://github.com/radiantearth/stac-spec/blob/master/collection-spec/collection-spec.md),
[Item](https://github.com/radiantearth/stac-spec/blob/master/item-spec/item-spec.md),
and [Asset](https://github.com/radiantearth/stac-spec/blob/master/commons/assets.md)
specifications.

| Operation | Verdict | Basis |
| --- | --- | --- |
| query (catalog metadata) | unknown | no specific Volusia-relevant STAC catalog yet named in intake |
| download / retain / transform / display (assets) | unknown | per-item license review required; no catalog selected |
| redistribute / commercial | unknown | same |

Open: nominate a specific STAC catalog/collection relevant to Volusia
themes, then inspect its license links, item metadata, applicable
extensions, and asset-level terms. No per-asset tooling is justified
until a candidate catalog is selected.

## Pass-1 extension summary (historical snapshot)

- No theme produced a `clearable` verdict in pass 1. The pass-1
  conditionals for SJRWMD, USFWS NWI, and NOAA CO-OPS described
  interface availability or data-use cautions rather than rights terms;
  they are corrected above or superseded by the pass-3 evidence below.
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
The verdicts below record the pass-2 state and are superseded where
pass 3 or pass 3b adds evidence.

- **SJRWMD (A2/B1):** district GIS portal still returns HTTP 403 to the
  fetcher; data-use policy remains unobtained. Verdicts unchanged —
  this is the single largest evidence blocker for the discharge theme.
- **FDEP portals (A1/B2):** GIS program page confirms a public Open
  Data Portal (search/analyze/download publicly available DEP GIS
  data) but carries no reuse terms text. Verdicts unchanged; the
  portal's own terms page is the pass-3 target.
- **USFWS NWI (B3):** guessed Disclaimer URL 404'd; the download page's
  linked Disclaimer/Data-Limitations pages remain unfetched. Verdicts
  at that point still reflected the pass-1 conditional set; pass 3 later
  reassessed all rights operations as `unknown`.
- **NOAA CO-OPS (C1):** guessed about/policy URL 404'd; no federal
  reuse statement yet evidenced from CO-OPS' own pages. At that point,
  query/download remained conditional on documented limits/throttling;
  pass 3 later added the data-policy evidence.
- **STAC (C2):** unchanged — no catalog nominated; spec mechanics still
  unverified from canonical sources.

## Pass 3 addendum (2026-12-16)

Followed actual linked targets resolved from fetched pages.

### B3 USFWS NWI — disclaimer fetched (upgrades)

The download page's actual [disclaimer link](https://www.fws.gov/page/wetlands-geodatabase-disclaimer)
was fetched. The official [download page](https://www.fws.gov/program/national-wetlands-inventory/data-download)
directs GIS analysis users to downloads by HUC-8 or state and directs
users to read the disclaimer and data-limitations pages. Key disclaimer
text:
NWI data use a biological definition and *"may not be consistent with
wetland boundaries established according to the federal regulatory
definition of wetlands under the Clean Water Act"*; mapping does not
account for post-mapping landscape change; mapper data *"should not be
interpreted as representing the presence, absence, or extent of
wetlands that may be covered under one or more federal, state, Tribal,
or local laws"*; users are directed to USACE for compliance.

The disclaimer establishes data-fitness and jurisdictional-use
limitations, not permission to use or redistribute the data. The
download page establishes interface availability, not rights.
**Updated rights verdicts:** query, download, retain, transform, display,
redistribute, and commercial use remain `unknown` pending explicit
reuse terms. Any later authorized display must carry the
preliminary/non-jurisdictional limitation in substance.

### C1 NOAA CO-OPS — data policy closed (major upgrade)

The [CO-OPS Disclaimers page](https://tidesandcurrents.noaa.gov/disclaimers.html)
(linked from the site header and fetched 2026-12-16) states under "Use
of Data and Products":

> *"The information on government servers are in the public domain,
> unless specifically annotated otherwise, and may be used freely by
> the public... NOS requests that attribution be given whenever NOS
> material is reproduced and re-disseminated."*

It also warns raw data are preliminary, *"released for limited public
use as preliminary data to be used only with appropriate caution,"*
and that modified content must not be presented as official material;
data provided "as is" with warranty/liability disclaimers.

**Updated verdicts:** query `conditional` (public-domain statement,
subject to documented length limits and throttling guidance);
download/retain/transform/display/redistribute `clearable`
(public-domain statement + attribution request); commercial use
`conditional` (the statement says material may be used freely by the
public, but commercial scope and endpoint-specific exceptions must be
confirmed at clearance). Raw-data caution applies to preliminary
products.
Per Review 22, **no clearance is recorded yet** — this upgrades the
evidence position only.

## Status after pass 3 (before pass 3b)

- **FDEP permit portals, SJRWMD services, Volusia County, and the
  SJRWMD/FDEP land-pressure portals:** rights verdicts remain `unknown`
  for every operation. Public access and advertised service functions
  are not reuse terms.
- **USFWS NWI:** rights verdicts remain `unknown` for every operation.
  The fetched disclaimer supplies data-fitness limits, not reuse rights.
- **NOAA CO-OPS:** query is `conditional`; download, retain, transform,
  display, and redistribute are `clearable` based on the public-domain
  statement and attribution request; commercial use is `conditional`
  pending confirmation at clearance.
- **STAC:** rights verdicts remain `unknown`; no relevant catalog or
  asset has been selected.
- No operation has been cleared. The source pages and retrieval records
  must be linked or retained so reviewers can independently verify the
  cited terms before any clearance decision.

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

## Status after pass 3b (before pass 3c)

- **FDEP permit portals, SJRWMD services, Volusia County, and the
  SJRWMD/FDEP land-pressure portals:** all operation rights verdicts
  remain `unknown`; service availability is not permission.
- **USFWS NWI:** all operation rights verdicts remain `unknown`; the
  disclaimer states data-fitness limits, not reuse rights.
- **NOAA CO-OPS:** query is `conditional`; download, retain, transform,
  display, and redistribute are `clearable`; commercial use is
  `conditional` pending exact-scope confirmation.
- **STAC:** all operation rights verdicts remain `unknown`; no relevant
  catalog or asset has been selected.
- No operation has been cleared. Link or retain the exact source pages
  and retrieval records before presenting any operation for clearance.

## Pass 3c addendum (2026-12-16) — STAC license mechanics

Research-only specification review; no catalog or asset was queried.
The [canonical STAC specification overview](https://stacspec.org/en/about/stac-spec/)
links to the current Collection, Item, and Asset specifications.

- A STAC Collection requires a `license` field. It may use an SPDX
  identifier or expression, or `other`; the spec says that `other`
  without a linked license text grants no explicit rights and treats the
  Collection as private. Collection licensing is the preferred place
  for rights applying to a Collection and its children.
- Core STAC Items link to their Collection for collection-level context;
  the core Item and Asset field definitions do not provide a required
  asset-specific license field. Providers may add fields or extensions,
  which must be reviewed when present.
- These are metadata conventions, not a license for any third-party
  catalog or asset. No Volusia-relevant catalog has been nominated;
  every STAC operation remains `unknown` and blocked.

## Current status after pass 3c

- **STAC:** core license mechanics are verified from the official
  specification, but no relevant catalog or asset has been selected;
  all operation rights verdicts remain `unknown`.
- **NWI and NOAA CO-OPS:** the [NWI download/disclaimer pages](https://www.fws.gov/program/national-wetlands-inventory/data-download)
  and [CO-OPS data-use disclaimer](https://tidesandcurrents.noaa.gov/disclaimers.html)
  are now directly linked above. Their existing per-operation verdicts
  are unchanged; no clearance is recorded.
- FDEP permit portals, SJRWMD services, Volusia County, and the
  SJRWMD/FDEP land-pressure portals remain `unknown` pending terms.
- No source operation is cleared. Source-specific terms and retrieval
  evidence must still be reviewed before any operation is presented for
  clearance.

## Pass 3d addendum (2026-12-16) — agency terms and mixed provenance

Research-only fetches of official documentation and portal metadata; no
dataset query or collection was performed.

### SJRWMD GIS and hydrologic portals (A2/B1)

The official [GIS development program page](https://ra.sjrwmd.com/data/gis/)
is now fetchable. It directs users to the
[SJRWMD ArcGIS Hub](https://data-floridaswater.opendata.arcgis.com/)
for public geospatial content and describes subset-query and export
formats. Its general website disclaimer addresses changing content,
accuracy, warranties, and liability, but does not grant reuse or
redistribution rights. The earlier pass-3b fetch failures remain a
historical record; this later retrieval used no access circumvention.

The [hydrologic data page](https://www.sjrwmd.com/data/hydrologic/)
states that the District operates nearly 1,300 monitoring stations and
processes data from approximately 200 additional sites collected by
federal, state, local, other-district, and USGS sources. Its disclaimer
likewise addresses liability, not permission. This mixed provenance
means a District portal or interface cannot be treated as a blanket
license for every contributing record.

**Updated evidence, unchanged verdicts:** the pages confirm public
interfaces and publish general disclaimers, but not per-operation
permission. All A2/B1 operations remain `unknown`; review rights at the
dataset/record level and obtain terms for third-party contributions.

### FDEP GIS portal and MapDirect (A1/B2)

The [FDEP Geospatial Open Data portal](https://geodata.dep.state.fl.us/)
HTML metadata for the portal application contains `licenseInfo:
CC-BY-SA`. It provides no license version or linked text in that
metadata, and it does not establish that the portal application's
license value applies to every dataset or service. Treat it as a lead
for dataset-level review, not blanket permission.

The official [MapDirect disclaimer](https://ca.dep.state.fl.us/mapdirect/v7.260309/disclaimer.htm)
disclaims warranties and responsibility for accuracy, completeness,
usefulness, and infringement of privately owned rights. It is not an
affirmative reuse grant. The
[FDEP ERP permit guidance](https://floridadep.gov/water/submerged-lands-environmental-resources-coordination/content/finding-erp-permit-dep-internet)
describes MapDirect and other permit-search interfaces, but does not
state data reuse terms.

**Updated evidence, unchanged verdicts:** all A1/B2 operations remain
`unknown`. Confirm the meaning and scope of any portal-level
`licenseInfo`, and inspect the license/terms attached to each selected
dataset before any operation is proposed for clearance.

### USFWS NWI data limitations (B3)

The official [NWI data limitations, exclusions, and precautions
page](https://www.fws.gov/page/wetlands-data-limitations-exclusions-and-precautions)
describes the inventory as reconnaissance-level mapping based on
imagery, notes that boundaries/classifications can differ from current
conditions, and warns that NWI data do not establish regulatory
wetland presence, absence, or extent. This is data-fitness guidance,
not reuse permission; all B3 operation verdicts remain `unknown`.

No new clearance decisions were made. Public access, generic
disclaimers, and ambiguous portal-level metadata do not authorize any
source operation.
