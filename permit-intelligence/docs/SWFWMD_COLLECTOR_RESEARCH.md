# SWFWMD collector research — what a second-district collector would need

**Research only. No collection was performed.** No permit data was
fetched, no endpoint was probed, and no account was created. Sources
are the district's public information pages and public notices as
returned by web search on **2026-12-13** (access date for every
citation below), plus the SJRWMD collector's verified shape as the
comparison baseline. Every claim is labeled **[verified]** (stated on
a cited public page), **[inferred]** (reasoned from cited pages or
from the SJRWMD analog), or **[unverified]** (could not be confirmed
from public pages in this pass).

License note: any future SWFWMD-derived dataset inherits the same
**UNDECIDED** license status as the SJRWMD data product.

## Headline findings

1. **[verified] ERP moved to Appian on July 7, 2026.** The district's
   ERP page states: "Beginning July 7, 2026, the Southwest Florida
   Water Management District will transition Environmental Resource
   Permitting (ERP) to a new ePermitting system, Appian. All new ERP
   applications, permit modifications, and pre-application scheduling
   requests must be submitted through the new system."
   Source: <https://www.swfwmd.state.fl.us/business/epermitting/environmental-resource-permit>
   (accessed 2026-12-13). A third-party regulatory summary repeats
   the same date and scope and notes the change is administrative —
   ERP rules and review criteria unchanged:
   <https://www.reviveecosystems.com/news/regulatory-update-swfwmd-launches-new-appian-epermitting-system-on-july-7>
   (accessed 2026-12-13; secondary source, district page is primary).
2. **[verified] WMIS remains for Water Use and Well Construction.**
   Same district page: "Well Construction Permitting and Water Use
   Permitting will continue to use the legacy system, Water
   Management Information System (WMIS), at this time." So SWFWMD is
   a two-system district for the foreseeable transition period: ERP
   in Appian, WUP/WCP in WMIS. A collector scoped to ERP (our lane)
   targets Appian-era surfaces; anything touching water-use or well
   records is a separate WMIS build.
3. **[verified] The transition is not fully settled.** The ERP page
   still carries "Some paper forms are still required until the
   ePermitting transition is complete," and ERP eCompliance (online
   compliance submittals) is described as a login-based feature
   ("Simply log into your account…"). Both are signs of a portal
   still being finished, five months after cutover.
   Source: district ERP page above (accessed 2026-12-13).
4. **[verified] Public inspection route exists on paper.** District
   public notices (including a December 11, 2026 notice) direct the
   public to inspect applications at the Tampa office or "through
   the Application & Permit Search Tools function on the District's
   website at <www.watermatters.org/permits/>," with a 14-day comment
   window. Application numbers in current notices are plain integers
   (e.g. 1002861, received December 2, 2026; 932611 in a January 2026
   notice) — no permit/sequence pair of the SJRWMD kind.
   Sources: <https://www.noticeregistry.com/florida/notice/public-hearing-north-port-11752705>
   and <https://floridapublicnotices.com/notices/11486986>
   (both accessed 2026-12-13; notice republications — the district
   notice text is quoted, but treat the republishers as secondary).
   The same search-tools route is named in the district's permit
   application rule, Rule 40D-1.603, F.A.C.:
   <https://www.law.cornell.edu/regulations/florida/Fla-Admin-Code-Ann-R-40D-1-603>
   (accessed 2026-12-13).
5. **[verified] Public GIS layers exist, including an Appian-era ERP
   layer.** District ArcGIS REST services indexed publicly include
   `Appian/ERP_Review_Layers` (layers: Pre Application Boundaries,
   District Offices, Water Management Districts, Compliance Tracking,
   Environmental Resource Permits; display field `ERP_APPLICATION_ID`,
   polygon geometry, JSON/GeoJSON query formats) and an Open Data
   regulatory service ("Environmental Resource Permit Project
   Activity Areas and Total Land Areas," display field
   `ERP_PERMIT_NBR`, described as serving the district's Open Data
   Download application). These are service *descriptions* read from
   search-indexed public pages; no layer was queried and no data was
   downloaded in this research.
   Sources: <https://www25.swfwmd.state.fl.us/arcgiswmis/rest/services/Appian/ERP_Review_Layers/MapServer/layers>
   and <https://www25.swfwmd.state.fl.us/arcgis12/rest/services/OpenData/Regulatory_HU/FeatureServer/layers>
   (accessed 2026-12-13).
6. **[unverified] robots.txt posture.** Fetching the district's
   public robots.txt was attempted through the available fetch tool
   on 2026-12-13 and failed at the tool layer (destination
   unavailable), so **no robots claim is made here**. Before any
   collector work, robots.txt must be read for each host in play
   (district web host, any Appian host, any ArcGIS host — they may
   differ) and the posture recorded, exactly as was done for SJRWMD
   (`/restapi/` allowed, `/apps` disallowed). Do not assume the
   SJRWMD posture transfers.

## What a collector would need

### Identity model first

- **[inferred]** SJRWMD identity is `permit_no + sequence`
  (`15570-92`), with a per-sequence document index keyed by
  `regDocId`. SWFWMD notices and GIS layers point to a different
  shape: a single **application ID** (integer, e.g. 1002861;
  `ERP_APPLICATION_ID` in the Appian review layer) and a separate
  **permit number** (`ERP_PERMIT_NBR` in the open-data layer), with
  the legacy eCompliance guide describing search by project name,
  permit + revision number, ERP application ID, permittee, O&M
  entity, and engineer/consultant. A SWFWMD collector therefore needs
  an identity crosswalk (application ID ↔ permit number ↔ revision)
  that SJRWMD never required, and the internal permit ID would be
  e.g. `SWFWMD-APP-1002861` until the permit-number relationship is
  confirmed from public records.
  Legacy search fields source (2016 guide, pre-Appian — field list
  may not survive the transition):
  <https://www.swfwmd.state.fl.us/sites/default/files/medias/documents/ERP_eCompliance%20Users%20Guide.pdf>
  (accessed 2026-12-13).
- **[inferred]** Modifications: SJRWMD expresses them as new
  sequences of one permit; SWFWMD's Appian flow treats "permit
  modifications" as new submissions through the new system, which
  suggests modification = new application record linked to an
  existing permit. The sequence-timeline analytics built for SJRWMD
  would need a link model, not a sequence list, to generalize.

### A public, robots-allowed metadata surface — the gating unknown

The SJRWMD collector works because a robots-allowed JSON metadata
index exists. For SWFWMD, **[unverified]** whether any equivalent
exists: the Application & Permit Search Tools are named in notices,
but whether they are a public (no-login) search, what they return
(document index? status only? PDFs?), and what robots.txt says about
them could not be confirmed from public info pages in this pass, and
probing was out of scope. Appian applications are typically
authenticated, session-based UIs **[inferred — platform
characteristic, not district-verified]**; if public search sits
behind the Appian login, there is no polite metadata collector to
build, and the honest routes become (a) the public GIS/open-data
layers for permit geography + status-ish attributes, (b) public
notices as a discovery feed, and (c) public-records requests for
document files — a different product shape with different freshness.
**First task of any SWFWMD build is therefore a verification spike,
not code:** read robots.txt per host, read the public search-tools
landing pages, and establish which of (a)/(b)/(c) is real. Budget
below assumes that spike succeeds in finding a public metadata
surface; if it doesn't, the build stops at the spike.

### Data-model differences vs SJRWMD prmtDocs (expected)

| Aspect | SJRWMD (verified) | SWFWMD (expected) |
| --- | --- | --- |
| Identity | permit_no + sequence; doc rows keyed `regDocId` | application ID + permit number + revision **[inferred]** |
| Index surface | robots-allowed JSON (`/restapi/…/prmtDocs`) | unknown; Appian UI and/or GIS layers **[unverified]** |
| Document files | under robots-disallowed `/apps`, never fetched | unknown path/posture **[unverified]** |
| Doc-type vocabulary | district `docType` values (Correspondence, Notices, RAIs…, Final Documents…) | Appian task/document categories, unknown vocabulary **[inferred]** |
| Geography | none in index; demo polygons locally | real ERP polygons in public GIS layers **[verified existence]** |
| Era split | one system | ERP in Appian (Jul 2026+), WUP/WCP in WMIS, pre-Jul-2026 ERP history in legacy system **[verified split; history location inferred]** |

The era split deserves emphasis: **[inferred]** a permit applied for
before July 7, 2026 and modified after it may have its record split
across WMIS-era and Appian-era systems. Any "complete file" claim for
SWFWMD would need the same corpus-absence discipline as SJRWMD, per
era: "none in the Appian-era public index" is a different statement
from "none in the legacy record."

### Effort estimate (assumptions stated)

Assumptions: one developer-agent workstream; stdlib Python reusing
the existing schema, classifier, RAI engine, and politeness
machinery; ERP only (no WUP/WCP); metadata-only collection like
SJRWMD; no login, no credential use, robots respected.

- **Verification spike (robots + public-surface determination):**
  0.5–1 day. Gate: if no public metadata surface, stop and report.
- **Collector + parser + fixtures + tests** (if a JSON/HTML metadata
  surface exists): 2–4 days, dominated by identity crosswalk and
  doc-type vocabulary mapping, not fetching.
- **GIS layer ingest** (ERP polygons → `geo_features`, real geometry
  replacing demo polygons for this district): 1–2 days including
  spatial-reference handling (layers publish in Florida West
  state-plane / Web Mercator per service descriptions **[verified
  from indexed service pages]**).
- **Classifier/RAI tuning on SWFWMD document titles:** 0.5–1 day,
  plus the standing caveat that title-only classification is weaker
  than full-text.
- **Total: roughly 4–8 working days** to a SJRWMD-parity metadata
  collector, *if* the spike finds a surface. If the only routes are
  GIS + notices + records requests, estimate 2–3 days for a
  GIS/notices monitor with materially weaker RAI capability, and
  say so in the product.

### Risks

- **Portal churn during/after Appian transition [verified basis]:**
  paper forms still required "until the transition is complete" five
  months post-cutover; URLs, search behavior, and document
  categorization may keep moving through 2027. Mitigation: fixture-
  recorded responses, schema-drift detection on every run, failure
  visibility (`monitor_runs`) so churn reads as failure, not silence.
- **Login wall [inferred]:** if public search requires an Appian
  account, automated collection is off the table under our rules
  (no credentialed collection); fallback shapes above.
- **Split-era records [inferred]:** pre/post July 2026 history in
  different systems; completeness claims must be era-scoped.
- **Robots posture unknown [unverified]:** could disallow the very
  paths that matter, as SJRWMD disallows document files; the
  metadata-only outcome should be assumed until proven otherwise.
- **Vocabulary drift:** Appian workflow states (tasks, assignments)
  may leak into public status fields with meanings that don't map
  cleanly to `status_events`; mapping must be evidence-based per
  value, uncertain values flagged, never guessed.
- **GIS layer terms:** service descriptions carry district copyright
  text and, on some services, use restrictions/hours; read the
  specific service's terms before ingesting, and record them in the
  dataset metadata. (One indexed service states public use is
  allowed with district monitoring and as-is data; that statement is
  service-specific and must not be generalized.)

## Recommendation

Do not build yet. Run the half-day verification spike (robots.txt per
host + public search-tools determination) as its own approved task,
then decide with evidence. SWFWMD is the right second district
geographically and the GIS layers are a genuine asset SJRWMD lacks,
but the Appian transition makes this a new build against a settling
portal — schedule it after the SJRWMD schedule/digest loop is running
and the license decision is made, so the second district lands on a
proven operating rhythm rather than competing with it.
