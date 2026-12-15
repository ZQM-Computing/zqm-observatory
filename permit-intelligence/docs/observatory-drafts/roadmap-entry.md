# Roadmap entry — first data product

<!-- DRAFT for the ZQM Observatory docs (roadmap) — NOT PUBLISHED.
     Approval-ready draft, 2026-12-13. Pending Alex's approval; do not
     publish, post, or copy into a public repo without it. -->

## Roadmap entry — first data product: permit intelligence

- **Stage 0 (current):** Scope, methods, and data-sources docs; no
  live public service and no released data product yet.
- **First data product candidate — Permit Intelligence:** the
  regulatory-records line (permit/RAI records intelligence) with a
  geospatial overlay, built locally end-to-end: ingestion with
  provenance, document change detection, RAI extraction and
  reconciliation, consultant graph with uncertainty flags,
  evidence/audit trail, dashboard, and Observatory outputs (GeoJSON
  layers, STAC-ready catalog, dated digest with collection health).
  The demo seed is SJRWMD permit 15570, sequences 92 / 97 / 104,
  labeled demo; its 20 sequence-92 RAI items stand as
  `unresolved_gap` with the fee receipt reconciling `fee_only` × 20 —
  the record as read, caveats attached.
- **Done since the last draft:** the live SJRWMD document index
  (`/restapi/…/prmtDocs`) was verified on 2026-12-13 for permit 15570
  sequences 92 / 97 / 104 (80 / 23 / 97 rows, exact match to the
  December 2026 public portal corpus index). robots.txt allows
  `/restapi/` and disallows `/apps`, so document files are never
  fetched and live collection is metadata-index only.
- **Before any release:** (1) a permitted full-text source for
  document bodies (agency permission, public-records delivery, or
  customer-supplied files) — index metadata alone cannot support
  full-text RAI extraction on new records; (2) the licensing decision
  — **currently UNDECIDED**: the planned CC BY 4.0 DATA-LICENSE was to
  land with the first data product, and where the open dataset ends
  versus a commercial layer (dashboard, monitoring, support) is an
  explicit owner decision, not assumed here; (3) replace demo overlay
  polygons with real parcel/wetland/watershed layers via the
  Observatory GEOINT stack; (4) publish the methods and data-sources
  entries with the product, dated and sourced — these drafts are
  approval-ready, not published.
- **Then, in order:** scheduled collection with visible health
  reporting (designed, not enabled without approval); a second
  district as the generality test — Southwest Florida is the
  researched candidate, and its ERP program moved to a new Appian
  ePermitting system on July 7, 2026, so a collector there is a new
  build against a settling portal, not a copy of the SJRWMD one;
  Volusia County coverage as the proving ground.
