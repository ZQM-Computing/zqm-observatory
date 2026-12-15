# Observatory integration — ZQM Permit Intelligence

ZQM Permit Intelligence is built as a **ZQM Observatory data product**
with a commercial layer on top, not as a standalone silo.

The Observatory turns public data into mapped, verifiable intelligence
— GEOINT (land, water, infrastructure) and OSINT (entities, records,
signals) fused. Permit Intelligence is its **regulatory-records line**
(OSINT: permit applications, RAI correspondence, consultant roles,
procurement signals) with the geospatial overlay as its **GEOINT
line** (parcels, wetlands, flood zones, watersheds around each
permit). Volusia County is the Observatory's proving ground; the demo
seed here is an Alachua County ERP record set, and the pattern is
built to travel to any Florida water management district, Volusia
included.

The Observatory is at Stage 0: scope/methods/data-sources/roadmap
docs exist, `data/` is honestly empty, and no live service or
released data product exists yet. **Permit Intelligence is the first
real data product candidate** — the first pipeline that produces a
dated, sourced, mapped dataset rather than a plan for one.

## Where it sits in the intelligence cycle

Direction → Collection → Processing → Analysis → Dissemination →
Feedback → Governance.

- **Direction.** Questions come from two directions: Observatory
  questions ("what is being permitted near this watershed, and what
  did the agency ask for?") and customer questions ("which of my
  projects has an open RAI, and what exactly is outstanding?"). Both
  are the same underlying record.
- **Collection.** Public agency sources only, passive, polite:
  robots.txt honored before every fetch, identifying user-agent,
  per-host rate limits, provenance (source + retrieval date) on every
  record. Collection follows the CIO officer's patterns and charter;
  a blocked or failed source is recorded as a failed monitor run,
  never silently read as "no activity."
- **Processing.** Document fingerprinting and change detection,
  classification (RAI letter / substantive response / partial / fee
  receipt / extension / administrative), RAI item extraction with
  discipline, deliverable, and deadline, consultant-role extraction
  with uncertain relationships flagged rather than asserted.
- **Analysis.** RAI-to-response reconciliation (fee receipts can
  never close an item; only agency/human acceptance resolves one),
  geospatial overlay risk flags, consultant/project graph,
  opportunity scoring with stated rationale.
- **Dissemination.** Two channels from one database (see boundary
  below): Observatory products — GeoJSON living layers
  (OGC/tiles-ready), a STAC-catalog-ready metadata document, a dated
  intel digest — and the commercial dashboard, alerts, and
  evidence-backed reports.
- **Feedback.** Human verification and corrections are first-class
  records (claims verified/corrected/retired, never deleted);
  extraction confidence and reasons are stored so errors are findable
  and feed back into the extractors.
- **Governance.** Verify-before-claim: source, retrieval date, and
  method travel with every product. Aggregates, never individuals:
  the digest reports counts and public permit records; person-level
  detail is not an Observatory output.

## What it feeds the Observatory

- Permit/RAI map layers (`observatory.export_geojson_layers`):
  permit points with status and open-RAI counts, plus parcel /
  wetland / flood / watershed layers as they become real.
- STAC-ready catalog (`observatory.stac_catalog`): one Item per
  permit, source documents as assets with classification, retrieval
  date, and SHA-256 fingerprint.
- Dated intel digest (`observatory.intel_digest`): coverage,
  open-RAI load by discipline, record changes, collection health —
  including failures.
- Consultant graph and change alerts as structured records
  (commercial dashboard first; open aggregates by decision below).

## What it consumes from the Observatory

- Module B overlay layers: parcels, wetlands (NWI), flood zones
  (FEMA NFHL), watersheds (HUC), land use — the Observatory's GEOINT
  stack (PostGIS/GeoServer) is the intended serving path; the demo
  polygons in `geo.py` are labeled placeholders with the real-source
  interface documented.
- Shared collection plumbing and provenance conventions (CIO
  patterns), so Observatory pipelines and Permit Intelligence
  collectors are one discipline, not two.

## Open vs commercial boundary — DECISION FOR ALEX

Kept cleanly separated in code so the choice stays open:

- **Open layer** (`observatory.py` + drafts in
  `docs/observatory-drafts/`): public-records-derived facts,
  aggregates, layers, catalog, digest, methods.
- **Commercial layer** (dashboard, reconciliation workflow, alerts,
  report export, support): Alex Zelenski individually under the ZQM
  portfolio pen name (not an LLC/entity).

**Explicit open decision, not made here:** licensing of the
public-records-derived data. A CC BY 4.0 DATA-LICENSE was planned to
land *with* the first Observatory data product. If this is that
product, Alex decides what the open dataset contains (e.g. permit
index + status history + aggregates) versus what stays commercial
(extracted RAI items, reconciliation, graph, monitoring) — public
records themselves aren't copyrightable in the same way a curated,
extracted, verified dataset is, and giving away the extraction layer
would give away the SaaS wedge. The STAC catalog currently stamps
license as UNDECIDED until that call is made.

Nothing in `docs/observatory-drafts/` has been published; those are
ready-to-review drafts for the public Observatory repo, pending
Alex's approval.

## Phase 2 status (2026-12-14)

The publishing loop is live locally: `cli publish --live` produced
the first dated snapshot (`data/observatory/snapshots/2026-12-14/`,
baseline) from the verified SJRWMD metadata index — 200 documents
seen (seq 92/97/104), change feed + manifest history in place,
license still UNDECIDED on every product. The three drafts in
`docs/observatory-drafts/` are finalized to publishable quality and
remain unpublished; dataset README + metadata record are in
`docs/DATASET_README.md` / `docs/dataset-metadata.json`. Publishing
any of it to the public Observatory repo, and the licensing
boundary, remain Alex's decisions.

## Phase 3 status (2026-12-13) — all five districts

Permit Intelligence now integrates every Florida water management
district behind one adapter interface, with per-district status
stated honestly: SJRWMD, SRWMD, and NWFWMD integrated-verified
(metadata-only; downloads robots-disallowed), SFWMD partial (public
ArcGIS metadata; documents/RAI login-walled and not collected),
SWFWMD partial-blocked (collector built dark; robots unverified,
watchlist entry disabled and skipped loudly). Blocked surfaces are
documented, never circumvented, and absence of documents for a
district means "not collected", never "no activity". License
remains UNDECIDED on every product.
