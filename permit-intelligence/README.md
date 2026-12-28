# ZQM Permit Intelligence

Permit and RAI (Request for Additional Information) monitoring for
environmental consulting firms: track permits, see every document classified
(RAI letter vs. substantive response vs. **fee receipt**), reconcile each RAI
item against the responses that claim to answer it, map the consultant graph
around a project, and export an evidence-backed report where every claim
cites its source document.

> **Status: working demo, honestly labeled.** The seeded dataset is demo
> data built around a real public permit record (below). Document
> classification and RAI extraction are heuristic and confidence-scored, not
> magic. The live agency collector is implemented behind a polite-fetch
> interface and was **verified against the live SJRWMD document index on
> 2026-12-13** (permit 15570 seq 92/97/104: 80/23/97 document rows,
> matching the Dec 2026 corpus index exactly). Document downloads are
> robots-disallowed at the district, so live collection is metadata-index
> only; treat monitor-health banners as the source of truth for whether
> monitoring actually ran.
>
> ZQM is Alex Zelenski's portfolio pen name, not a registered LLC or other
> entity. Nothing here is legal or engineering advice.

## Why this exists

Environmental and civil firms lose time and credibility to permit-record
archaeology: Which RAI items are still open? Did that "response" actually
answer item 4, or was it just a fee receipt? Who is the engineer of record
on the competing project down the road, and how sure are we? ZQM Permit
Intelligence turns a permit file into a tracked, cited, confidence-scored
record — and it is deliberately blunt about uncertainty: fee receipts never
count as substantive responses, low-confidence relationships are flagged
"uncertain — verify," and a failed monitoring run is shown as a failure,
never as "no activity."

## Quickstart

Requirements: Python 3.12, standard library only. No pip installs.

```bash
cd zqm-permit-intelligence

# 1. Create the SQLite database (default data/permit_intel.db;
#    override with the PERMIT_INTEL_DB environment variable)
PYTHONPATH=src python3 -m permit_intel.cli init

# 2. Seed the demo dataset (Surge 15570 sequences 92 / 97 / 104)
PYTHONPATH=src python3 -m permit_intel.cli seed

# 3. Analyze: classify documents, extract + reconcile RAI items,
#    build the consultant graph, populate evidence claims.
#    (Without this step the demo has documents but no RAI items.)
PYTHONPATH=src python3 -m permit_intel.cli analyze

# 4. Serve the dashboard
PYTHONPATH=src python3 -m permit_intel.cli serve
#    …or run the dashboard module directly:
PYTHONPATH=src python3 -m permit_intel.dashboard \
    --db data/permit_intel.db --host 127.0.0.1 --port 8765
```text

Then open <http://127.0.0.1:8765/>.

Other CLI verbs: `ingest`, `monitor`, `report` (see
`PYTHONPATH=src python3 -m permit_intel.cli --help`).

## Inventory snapshot reconciliation

After at least two completed ArcGIS inventory backfills, compare the latest
count-complete capture with its preceding eligible capture:

```bash
PYTHONPATH=permit-intelligence/src python3 scripts/reconcile_permit_inventory.py \
  --db data/permit_history.db --source <source-key>
```

The report compares per-run source record IDs and attribute-plus-geometry hashes, exposing
new, changed, and previously observed IDs absent from the latest capture.
It refuses to compare partial/failed runs or legacy runs without per-run ID
membership. An absent ID is reported as **unobserved**, never automatically
tombstoned or labeled deleted. ArcGIS count and paginated reads are not an
atomic snapshot, so even a count-complete comparison is evidence of observed
differences, not proof of deletion.

Run the tests:

```bashbash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```text

If the database is missing or empty, the dashboard does not crash — it
shows a "run seed" message and reports monitoring status as **unknown**
(not "no activity").

## Demo walkthrough — Surge 15570, sequences 92 / 97 / 104

The demo seed is built from the public record of SJRWMD permit 15570
(the Surge / Graham Woods matter in Alachua County), sequences **92, 97,
and 104**, labeled `demo data` everywhere they appear. It is a bounded,
excerpt-based fixture set, not a wholesale copy of any working files.

1. **Home (`/`)** — Search the tracked permits. The monitor-health banner
   at the top tells you whether the last collection run succeeded, failed,
   or has never run. A failed run is red and named; silence is never
   dressed up as "no activity."
2. **Open sequence 92** — The permit page shows:
   - **Status timeline** — every observed status change, with dates, plus
     document change events (new / revised documents detected by SHA-256
     fingerprint).
   - **Documents** — each document carries a classification badge
     (`rai_letter`, `substantive_response`, `partial_response`,
     `fee_receipt`, `tsr`, `plans`, …) with a confidence score. Fee
     receipts are highlighted with a dashed amber badge: *"Fee receipt —
     not a substantive response."*
   - **RAI items & reconciliation** — numbered RAI items with discipline,
     deliverable, and deadline, each with reconciliation verdicts against
     response documents: `addresses`, `partially_addresses`,
     `does_not_address`, or `fee_only`. A fee receipt can only ever produce
     `fee_only`; it never moves an item to "responded."
   - **Consultant & party graph** — applicant, engineer, environmental
     consultant, agent, fee payer, landowner… with confidence scores.
     Anything under 70% confidence is flagged **uncertain — verify** and is
     never asserted as fact.
   - **Geo overlay** — parcel / wetland / flood-zone / watershed features
     with a schematic inline SVG map rendered from stored polygons (no
     external map tiles). Demo geometry is illustrative, not surveyed.
   - **Evidence claims** — extracted claims with confidence, status
     (extracted / verified / corrected / retired), and provenance
     (source document + retrieved date). Corrections and retirements stay
     visible; nothing is silently deleted.
3. **Compare 97 and 104** — Sequence 104 is the useful control: a permit
   file where the expected artifacts (mitigation scoring, liner, agency
   coordination) are present. The contrast with 92 is the product story:
   the system shows *what is missing* as plainly as what is present.
4. **Export a report** — From any permit page, download the evidence report
   as Markdown, HTML, or JSON (`/permit/<id>/report?fmt=md|html|json`).
   Every RAI item cites its source document; demo permits carry a demo
   banner; monitor health is included so a reader knows how fresh the
   record is.
5. **API** — `GET /api/permits?q=`, `GET /api/permit/<id>`, and
   `GET /api/monitor` return the same data as JSON for integration.

## Architecture summary

Python 3.12 standard library only; SQLite locally, schema designed to
migrate to PostGIS (see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)).

| Layer | Module(s) | Responsibility |
| --- | --- | --- |
| Core store | `db.py`, `ingest.py`, `changes.py` | Schema, upserts, SHA-256 document fingerprinting, change detection, status history |
| Collection | `collector.py` | Polite agency fetching: robots check, rate limit, identifying user-agent, provenance on every record, failures recorded as monitor runs |
| RAI engine | `classify.py`, `rai.py` | Document classification (fee-receipt-conservative), RAI item extraction, response reconciliation |
| Graph / evidence / geo | `graph.py`, `evidence.py`, `geo.py`, `opportunities.py` | Consultant graph with uncertainty flags, claim lifecycle, geo overlay summary, opportunity radar |
| Reports | `reports.py` | Evidence-backed md/html/json export |
| Dashboard | `dashboard.py` | Stdlib HTTP server, inline CSS/JS, no CDN or map tiles, read-only queries |
| Observatory | `observatory.py` | Open-layer outputs: GeoJSON layers, STAC-ready catalog, dated intel digest (see [docs/OBSERVATORY.md](docs/OBSERVATORY.md)) |

This product is the **ZQM Observatory's regulatory-records line**
(OSINT) with a GEOINT overlay, and its first real data product
candidate. The Observatory outputs above are the open layer; the
dashboard/monitoring workflow is the commercial layer (Alex
Zelenski individually under the ZQM portfolio pen name, not an
entity). Data licensing and the open/commercial boundary are a
pending owner decision — see `docs/OBSERVATORY.md`.

## Acceptance-criteria mapping

| # | Criterion (build contract) | Where it lives | How to verify |
| --- | --- | --- | --- |
| 1 | Persistent permit records with status history | `permits`, `status_events`, `change_events`; dashboard timeline | Seed, open a permit, read the timeline |
| 2 | Document classification; fee receipts never substantive | `classify.py` (conservative fee detection), dashboard fee badge | `tests/test_rai.py` fee-receipt tests; fee row on permit page |
| 3 | RAI items extracted and reconciled with verdicts | `rai.py` extract + reconcile; `fee_only` verdict | Permit page RAI table; `tests/test_rai.py` |
| 4 | Consultant graph; uncertain relationships flagged | `graph.py` (<0.7 confidence ⇒ `uncertain=1`), dashboard graph table | Permit page graph section |
| 5 | Geo overlay summary + map | `geo.py`, `geo_features`, inline SVG in dashboard | Permit page geo section |
| 6 | Evidence claims with provenance/confidence; monitoring failures visible | `evidence.py`, `monitor_runs`, dashboard banner + `/api/monitor` | Claims table; failed-run banner; `tests/test_dashboard.py` |
| 7 | Evidence-backed report export + demo dashboard | `reports.py`, `/permit/<id>/report?fmt=…` | Download md/html/json from a permit page |

## Honest status & known gaps

- **Demo data.** Seeded permits/documents are labeled demo; geo polygons
  are illustrative. Do not cite demo geometry or demo claims externally.
- **Heuristic extraction.** Classification, RAI parsing, reconciliation,
  and relationship extraction are keyword/pattern-based with confidence
  scores. The architecture documents where LLM-assisted extraction slots
  in behind the same interfaces; it is not in this build.
- **Live collector: index verified, documents not downloadable.**
  Verified 2026-12-13 against
  `permitting.sjrwmd.com/restapi/.../prmtDocs` (robots-checked,
  rate-limited, identifying user-agent). The district's robots.txt
  disallows `/apps`, so document files are not fetched — live records
  carry index metadata, classification from index titles, and a
  metadata fingerprint; full-text extraction still runs on
  fixture/demo text. Sequences must be named explicitly
  (`monitor --live --sequences 92,97,104`); the project-search
  endpoint that could enumerate them dropped connections on polite
  attempts and is not used. Freshness claims rest on the
  monitor-health banner, not on assumption.
- **Single-user local demo.** No authentication, tenancy, billing, or
  alerting yet; the SaaS security/tenancy design is documented in
  [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
- **Pricing is unvalidated.** See
  [docs/PILOT_ONE_PAGER.md](docs/PILOT_ONE_PAGER.md) — a draft, not sent,
  with pricing labeled as hypotheses.

## Repository layout

```text
CONTRACT.md                  build contract (schema, module APIs, ownership)
src/permit_intel/            package (run with PYTHONPATH=src)
data/fixtures/               demo fixture excerpts + manifest.json
data/fixtures_live/          recorded live prmtDocs responses (2026-12-13)
data/permit_intel.db         local SQLite DB (created by init/seed)
docs/ARCHITECTURE.md         system design, PostGIS notes, known gaps
docs/PILOT_ONE_PAGER.md      pilot offer draft (NOT sent)
tests/                       unittest suite
```text

## Phase 2 — Observatory publishing loop (2026-12-13/14)

One command runs the watchlist monitor and regenerates dated
Observatory snapshots with a change feed:

```bash
PYTHONPATH=src python3 -m permit_intel.cli publish --live   # live WMD metadata (all watchlist districts)
PYTHONPATH=src python3 -m permit_intel.cli publish          # offline regeneration (stated on products)
```text

Watchlist: `config/watchlist.json` (sequences named explicitly;
sequence enumeration is unverified). Snapshots land in
`data/observatory/snapshots/<date>/` (layers, STAC catalog, intel
digest, change-feed.json/.md, snapshot.json) with history in
`snapshots/manifest.json`; every product carries source, retrieval
date, method, and license **UNDECIDED** (open/commercial boundary is
Alex's pending decision). First live snapshot: 2026-12-14 baseline,
200 index documents seen across seq 92/97/104, RAI truth intact
(20 items, all `unresolved_gap`, `fee_only` x20).

New modules: `publish.py` (pipeline), `rai_analytics.py` (aging,
deadlines/overdue, timeline, extraction quality),
`permit_analytics.py` (watchlist, sequence timeline, status signals
stated-vs-inferred, graph enrichment from local excerpts). Dashboard
permit pages now render the RAI timeline, status signals, and
sequence timeline. Docs: [docs/RAI_TAXONOMY.md](docs/RAI_TAXONOMY.md),
[docs/DATASET_README.md](docs/DATASET_README.md),
[docs/CIO_PIPELINE_PROPOSAL.md](docs/CIO_PIPELINE_PROPOSAL.md)
(proposal only), [docs/SWFWMD_COLLECTOR_RESEARCH.md](docs/SWFWMD_COLLECTOR_RESEARCH.md)
(research only, no collection),
[docs/SCHEDULING_DESIGN.md](docs/SCHEDULING_DESIGN.md) (design only,
not enabled — note an enabled daily 08:15 ET monitor-only cron
already exists; the design proposes amending it, Alex's call).
Suite: 187 tests (2026-12-13 audit fixes: provenance-derived demo/live labeling, fee-gate carve-outs, parser per-row rejects, snapshot versioning, evidence claims populated by analyze; acceptance harness runs on a scratch DB only).

## Phase 3 — All five WMDs (2026-12-13)

Deep integration with every Florida water management district
permitting database, behind one adapter interface
(`src/permit_intel/districts.py`): robots before fetch, identifying
user-agent, per-host rate limiting, provenance on every record,
per-row reject isolation, failures recorded and visible. Permit IDs
are namespaced by district; watchlist, publish, dashboard, and
Observatory products work across districts with no code forks.
Per-district status, evidence-dated 2026-12-13:

| District | Status | Surface | Documents/RAI |
| --- | --- | --- | --- |
| SJRWMD | integrated-verified | prmtDocs metadata index | metadata only (downloads robots-disallowed) |
| SRWMD | integrated-verified | `/restapi-sr/` prmtDocs index (shared platform) | metadata only |
| NWFWMD | integrated-verified | `/restapi-nw/` prmtDocs + projectDtls | metadata only |
| SFWMD | partial | public ArcGIS ERP metadata (nightly sync) | blocked: RegPermitting login-walled |
| SWFWMD | partial-blocked | collector built dark, fail-closed | blocked: robots unverified (egress), search 403 |

Details and receipts: [docs/SRWMD_INTEGRATION.md](docs/SRWMD_INTEGRATION.md),
[docs/NWFWMD_INTEGRATION.md](docs/NWFWMD_INTEGRATION.md),
[docs/SFWMD_INTEGRATION.md](docs/SFWMD_INTEGRATION.md),
[docs/SWFWMD_INTEGRATION.md](docs/SWFWMD_INTEGRATION.md).
The SWFWMD watchlist entry ships `enabled: false` and is skipped
loudly until robots/egress verification; a blocked district is
documented, never circumvented. Absence of documents/RAI for
SFWMD/SWFWMD means "not collected", never "no RAI activity".
License for district-derived data products: **UNDECIDED**.
Suite: 247 tests.

## ArcGIS inventory event projection

The GIS inventory history store and Permit Intelligence store remain separate.
Project a **complete** captured source run into versioned permit events:

```bash
PYTHONPATH=permit-intelligence/src python3 scripts/project_permit_inventory.py \
  --history-db data/permit_history.db \
  --permit-db permit-intelligence/data/permit_intel.db \
  --source sjrwmd-erp-boundaries
```

The projection records direct agency observations separately from inferred
snapshot changes. Records absent from a later capture are labeled
`not_observed_in_complete_capture`; they are not deleted or automatically
tombstoned. A verified-deletion event requires a human verifier, rationale,
and evidence reference. See
[docs/INVENTORY_EVENT_PROJECTION.md](docs/INVENTORY_EVENT_PROJECTION.md).
