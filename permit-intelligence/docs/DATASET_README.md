# Dataset README — ZQM Permit Intelligence permit/RAI data product

Status: **pre-release, not published.** This README and its companion
machine-readable record (`docs/dataset-metadata.json`) describe the
dataset as it exists locally on 2026-12-13. Nothing here has been
released, and the license is **UNDECIDED** (see below) — do not reuse
the data as if a license had been granted.

ZQM is Alex Zelenski's portfolio pen name, not a registered LLC or
other entity. Nothing in this dataset is legal or engineering advice.

## Title

ZQM Permit Intelligence — Florida Environmental Resource Permit (ERP)
and Request for Additional Information (RAI) records dataset
(SJRWMD pilot; demo seed + live metadata index).

## Description

A structured, provenance-carrying record of ERP permitting activity:
permits and their sequences, the documents in each permit file
(classified, with confidence), the individual RAI items an agency
asked for, reconciliation verdicts on the responses that claim to
answer them, the consultant/party graph around each project with
uncertainty flags, evidence claims with a verify/correct/retire
lifecycle, change events between observations, and collection-health
records. The design principle throughout: uncertainty and failure are
first-class data, never smoothed away. Fee receipts never count as
substantive RAI responses; relationships below 0.7 confidence are
flagged uncertain; a failed collection run is recorded as a failure,
not as "no activity."

Two strata exist today, and they must not be conflated:

1. **Demo seed (labeled demo, `is_demo = 1`).** SJRWMD permit 15570
   (Surge / Graham Woods, Alachua County), sequences 92 / 97 / 104,
   built from bounded public-record text excerpts. This stratum
   carries the full-text products: document classification, the 20
   extracted sequence-92 RAI items (all standing as
   `unresolved_gap`, fee receipt reconciling `fee_only` × 20), graph,
   claims, and illustrative demo geo polygons. Demo geometry is not
   surveyed and demo claims must not be cited externally.
2. **Live metadata index (verified 2026-12-13).** Document-index rows
   for the same three sequences collected from the district's public
   `prmtDocs` metadata endpoint: 80 (seq 92) / 23 (seq 97) / 97
   (seq 104) rows, matching the December 2026 public portal corpus
   index exactly. Metadata only — see Sources.

## Sources, retrieval method, robots posture

| Source | URL / endpoint | Retrieval method | Robots posture |
| --- | --- | --- | --- |
| SJRWMD e-Permitting document index (`prmtDocs`) | `https://permitting.sjrwmd.com/restapi/api/custom/search/prmtDocs/0/{permit_no}/{sequence}/0/0` | Polite HTTPS GET per explicitly named permit sequence; identifying user-agent; ≥2 s per-host pacing (crawl-delay honored when larger); bounded retries on transient drops, never on HTTP errors | robots.txt (fetched 2026-12-13) allows `/restapi/`; disallows `/apps`, `/nwapps`, `/srapps`. **Document files live under `/apps` and are never fetched.** |
| Demo fixture excerpts | Local `data/fixtures/` (bounded excerpts + `manifest.json`) | Offline ingest of text already lawfully in hand from the public record | n/a (no fetching) |
| Recorded live responses | Local `data/fixtures_live/` (prmtDocs JSON + robots.txt copy, recorded 2026-12-13) | Replay of the verified live responses for offline tests | n/a (no fetching) |

Explicitly **not** used: the SJRWMD project-search endpoint
(`regProjSrch`) that could enumerate sequences — it dropped
connections on polite attempts on 2026-12-13, so sequences are named
explicitly from public records and never guessed or enumerated. No
authenticated, paywalled, or access-controlled source is used; no
credentials are involved. A second district (SWFWMD) is researched in
`docs/SWFWMD_COLLECTOR_RESEARCH.md` — research only, no collection.

**Metadata-only collection, stated plainly:** live rows carry index
metadata (district document ID, document type, title/comments, dates,
size) and a SHA-256 fingerprint *of that metadata*. They do not carry
document bodies or extracted text. Classification of live rows rests
on index titles/comments. Full-text RAI extraction on newly appearing
documents awaits a permitted full-text source (agency permission,
public-records delivery, or customer-supplied files).

## Coverage

- **Spatial:** One permit in Alachua County, Florida (SJRWMD
  jurisdiction) across three sequences. The schema is agency-generic
  (`agency`, `permit_no`, `sequence`) and the pattern is built to
  travel to other Florida water management districts, but no other
  geography is in the data today. Demo geo polygons are illustrative.
- **Temporal:** Index document dates in the verified live rows run
  2025-08-18 → 2026-10-28 (seq 92), 2025-10-17 → 2026-08-06 (seq 97),
  and 2026-01-30 → 2026-08-14 (seq 104), as recorded 2026-12-13.
  Observation history (first/last seen, status and change events)
  begins with this build; there is no backfilled monitoring history.
- **Absence phrasing:** corpus-absence claims are phrased against the
  corpus read — e.g. no technical staff report row for sequences
  92/97/104 in the December 2026 public portal corpus — never as
  "none exists."

## Schema summary

Canonical definitions: `CONTRACT.md`; store: SQLite locally
(PostGIS-ready design in `docs/ARCHITECTURE.md`).

| Table | Contents |
| --- | --- |
| `permits` | Persistent permit identity (`SJRWMD-15570-92` style), agency, permit_no, sequence, title, applicant, status, county, lat/lon, source_url, first/last seen, `is_demo` |
| `status_events` | Status history (old → new, observed_at, source document, note) |
| `documents` | Every document/index row seen: title, doc_type, source_url, sha256 fingerprint, retrieved/published dates, text (demo stratum), classification + confidence, `is_demo` |
| `change_events` | New/revised document, status/condition change, with old/new SHA-256 |
| `rai_items` | Numbered RAI questions: item_no, text, discipline, deliverable, deadline, status (`open`/`responded`/`partially_responded`/`resolved`/`unresolved_gap`), confidence |
| `reconciliations` | Item ↔ response verdicts (`addresses`/`partially_addresses`/`does_not_address`/`fee_only`), rationale, confidence, verified_by/at |
| `entities`, `relationships` | Party graph: firms/people/agencies; role edges with confidence and `uncertain` flag (< 0.7) |
| `evidence_claims` | Cited assertions: claim, source document, retrieved_at, confidence, status (`extracted`/`verified`/`corrected`/`retired`), correction note |
| `monitor_runs` | Collection health: source, started/finished, status (`ok`/`failed`/`partial`), error, docs seen/new/changed |
| `geo_features` | Overlay layers (parcel/wetland/flood_zone/watershed/land_use), attributes + GeoJSON geometry, source — demo polygons today |
| `opportunities` | Procurement radar rows with score rationale — demo seed/stub today |

Document classification vocabulary: `rai_letter`,
`substantive_response`, `partial_response`, `fee_receipt`,
`extension_request`, `administrative`, `permit_issued`, `tsr`,
`plans`, `other`, `unknown`.

**Confidence semantics:** extraction/classification confidence is a
heuristic **judgment band** (how cleanly a record matched the
extractor's patterns), not a measured probability. Accuracy on unseen
agency formats is unmeasured.

## Provenance fields

Every record is traceable: `source_url` and `retrieved_at` on
permits/documents/claims; `sha256` fingerprint on documents (text
hash in the demo stratum, metadata hash for live rows — the stratum
is distinguishable via `is_demo` and the presence of text);
`source_document_id` / `evidence_document_id` citations on RAI items,
status events, relationships, and claims; `monitor_runs` rows for
every collection attempt including failures; `verified_by` /
`verified_at` on human-verified reconciliations and claims.
Corrections annotate (`correction_note`); retired claims stay
visible as retired.

## Update cadence (proposed, not a commitment)

Proposed: daily metadata-index check of watchlisted sequences with a
dated digest and snapshot (design in `docs/SCHEDULING_DESIGN.md`;
enabling is an owner decision). Until a schedule is approved and
running, freshness claims rest on the `monitor_runs` record, not on
this README.

## License — UNDECIDED

**Pending owner decision.** A CC BY 4.0 DATA-LICENSE was planned to
land with the first Observatory data product. Whether this dataset is
that product, and where an open dataset (e.g. permit index, status
history, aggregates) ends versus a commercial layer (extracted RAI
items, reconciliation, graph, monitoring workflow, dashboard,
support) begins, has not been decided. The underlying agency records
are Florida public records; the curated extraction/verification layer
is the product. Until the decision is made, this dataset is
pre-release and unlicensed for reuse.

## Caveats (travel with the data)

- Demo seed is labeled demo; do not cite demo geometry, claims, or
  counts as live monitoring.
- Live collection is metadata-only; document files are never fetched
  (robots-disallowed path).
- Heuristic extraction; confidence is judgment, not probability.
- Corpus absence ≠ nonexistence: "none in the December 2026 public
  portal corpus" is the strongest supported phrasing.
- Single permit / single district today; generality is designed, not
  yet demonstrated.
- Monitoring gaps look like gaps: check `monitor_runs` before
  reading silence as inactivity.
