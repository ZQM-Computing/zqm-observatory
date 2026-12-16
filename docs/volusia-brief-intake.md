# Volusia environmental intelligence brief — product intake

**Status:** Intake in progress; direction approved in the 2026-12-16 human
review session (Reviews 13–17, recorded in
`docs/human-review-and-pr-readiness.md`). This document does not approve
collection, publication, or deployment.

## Approved direction (Reviews 13–17)

- One bounded, dated, source-backed brief with three linked themes:
  surface-water quality/impairments (primary), permitted discharge and
  compliance context, and wetland/floodplain development-pressure context.
- Layered audiences: public summary in front, decision-maker/technical
  evidence body behind it.
- Broader corroborating source set, relevance-gated, with independent
  corroboration rules and the unchanged acceptance bar (release gate,
  methods standard, source-specific rights checks, privacy review,
  independent factual/method review, exact-head validation).

## Review 19 — Geography: all Volusia watersheds, comparative design

**Decision (2026-12-16):** supersedes the single-watershed recommendation.

The brief covers **all Volusia County watersheds** for larger comparative
analysis within the county. The county is the extent; HUC sub-basins are
the unit of comparison. Every theme (impairment, discharge/compliance,
land pressure) is reported per sub-basin against the same evidence base
and the same trailing-five-year window, so basins can be compared
like-for-like. County-wide rollups may summarize, never replace, the
per-basin findings.

### Candidate sub-basins (HUC-8, from USGS NWIS Volusia FIPS 12127 inventory)

Station counts verified 2026-12-16 against the public NWIS site index
(read-only discovery; no operational collection approved by this check).

| HUC-8 | Sub-basin | Sites (all) | Active stream gauges |
| --- | --- | --- | --- |
| 03080101 | Upper St. Johns (incl. Blue Spring, Lake Ashby area, Deep Creek/Osteen) | 86 | St. Johns River at Astor (spring site also active) |
| 03080103 | Volusia lakes (DeLand area: Winona, Hires) | 17 | none identified as active stream |
| 03080201 | Coastal Halifax tributaries (Tomoka River, Spruce Creek) | 37 (21 stream) | Tomoka River nr Holly Hill; Spruce Creek nr Samsula |
| 03080202 | Turnbull Creek / Oak Hill coastal | 5 | none identified as active stream |

Only 4 of 154 inventoried Volusia sites are active. Comparative claims
must therefore carry per-basin evidence-density labels; basins without
active gauges rely on historical records, permit/compliance evidence,
and geospatial layers, with the gap stated rather than interpolated.

### Consequences

- Comparison across basins replaces single-basin depth: the brief answers
  "which Volusia waters show which impairment/discharge/pressure
  patterns," not "what is happening in one creek."
- Intake cost grows (every basin needs the same rights-reviewed evidence
  spine); trend claims stay limited to basins with active/dense records.
- Review 14's single-watershed preference is amended, not violated: its
  underlying rationale (hydrologic units for defensible joins, no
  unqualified county generalization) is preserved per-basin.

## Review 20 — Time window: five complete water years

**Decision (2026-12-16):** the observation window is the five complete
water years **2021-10-01 through 2026-09-30**, common to all sub-basins
and all three themes.

- Partial WY2027 data (2026-10-01 onward) is excluded from trend
  denominators and any windowed statistics; it may appear only as
  clearly labelled post-window context, never blended into the window.
- A source whose defensible record ends or begins mid-window truncates
  that evidence thread; gaps are disclosed per basin. The window is
  never extended per-source to compensate.
- Pre-window material (before 2021-10-01) enters only as dated context,
  labelled as such (Review 15).
- The publication date is stamped separately at evidence freeze and
  never silently moved; changing the window itself requires a new
  recorded decision.

## Review 21 — Rights-review queue: all themes in parallel

**Decision (2026-12-16):** the spine and the corroborating families
enter per-operation rights review **simultaneously**. The human accepts
the longer intake (Reviews 17, 12). Queueing for review grants nothing:
each operation clears individually, and intake advances per cleared
operation, never per source.

For every candidate, review query, download, raw retention,
transformation/derivation, spatial join where applicable, display,
redistribution of raw and derived material, and commercial use. Public
endpoint availability does not establish permission for any operation.

| Theme | Candidate sources (catalog IDs) | Operations to review per source |
| --- | --- | --- |
| Impairment / water quality | `usgs-water-data-apis`, `water-quality-portal-wqx3-api`, `fdep-wms-monitoring`, `usgs-water-samples-api` | query, download, retain raw, transform/derive, display, redistribute raw/derived, commercial use |
| Discharge / compliance | `epa-echo-web-services`, `fdep-npdes-permit-lists`, FDEP/SJRWMD ERP permit layers, `volusia-connect-live-permits` | query, download, retain raw, transform/derive, spatial join, display, redistribute raw/derived, commercial use |
| Land pressure | `sjrwmd-hydrology`, `sjrwmd-gis-data`, `fdep-gis-open-data`, `usfws-nwi` | query, download, retain raw, transform/derive, display, redistribute raw/derived, commercial use |
| Corroboration | `noaa-coops-data-api`, `noaa-coops-metadata-api`, `noaa-coops-derived-product-api`, STAC catalogs | query, download, retain raw, transform/derive, display, redistribute raw/derived, commercial use; STAC review includes item/collection/asset licenses |

Rules carried forward: relevance admits a source (Review 17); syndicated
copies never count as independent corroboration; every added source
names the claim(s) it corroborates or qualifies. All candidates remain
`BLOCKED_PENDING_REVIEW` / `unapproved` until their operations clear.

## Review 22 — Clearances held pending pass-2 evidence

**Decision (2026-12-16):** hold **all** per-operation clearances —
including the otherwise clearable USGS Water Data operations — until
pass 2 closes the citation-template and rate-limit open items (and the
other pass-2 evidence pulls below). A proposed clearance table for
`usgs-water-data-apis` was presented and deliberately not adopted yet.
Nothing is cleared, nothing is collected; every source remains
`BLOCKED_PENDING_REVIEW` / `unapproved`.

Pass-2 evidence pulls (research-only documentation fetches):

- USGS: citation templates; anonymous vs keyed rate limits;
  samples-data landing-page terms.
- WQP: data-use/attribution policy (federated-provider rights).
- ECHO: per-service documentation for key/rate/reuse terms.
- FDEP: GIS Open Data general terms page.
- SJRWMD: district data-use policy (portal 403'd in pass 1).
- USFWS NWI: Disclaimer + Data Limitations pages.
- NOAA CO-OPS: data-policy/reuse page.

Pass-2 verdicts will be appended to `volusia-rights-review-spine.md`
and `volusia-rights-review-themes.md`; clearances are re-presented only
after the relevant open items close.

### Documentation-only evidence follow-up (2026-12-16)

The rights-review documents now record later official-page fetches for
the USGS Samples API, WQP, FDEP GIS/MapDirect, ECHO, SJRWMD, and NWI.
These fetches found useful service, disclaimer, provenance, and data-
fitness details, but no blanket reuse authorization for the unresolved
operations. FDEP's portal-level `licenseInfo: CC-BY-SA` has no stated
version or established per-dataset scope and is not treated as
clearance. The SJRWMD hydrologic portal identifies mixed agency
provenance, so contributing-record rights remain relevant. Review 22's
hold remains unchanged; no dataset query, download, or collection was
performed by this follow-up.

## Still to fix in intake

- Reconcile the 154-site narrative with the HUC-8 row sum of 145; identify
  the nine unmatched sites and preserve the exact NWIS query/snapshot
  before using either count.
- Stamped publication date at evidence freeze.
- Named watershed set confirmation at HUC-12 granularity if sub-basin
  comparisons need finer units than HUC-8.
- Rights-review outcomes per operation (scheduled work; this intake
  queues the candidates, it does not perform the reviews).
