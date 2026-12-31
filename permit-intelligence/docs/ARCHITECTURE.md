# ZQM Permit Intelligence — Architecture

Design notes for the demo build (2026-12-13) and the path to a hosted
product. Python 3.12; application logic uses the standard library, with
`pypdf` available for local PDF text intake. SQLite is the local engine,
with a PostGIS-ready schema.

ZQM is Alex Zelenski's portfolio pen name, not a registered entity. Demo
data is labeled demo throughout. Nothing in this document is a claim that
the live collector has been verified against a production agency source —
that verification is a known gap (see the end).

## System diagram

```text
                        ┌─────────────────────────────────────────────┐
                        │              COLLECTION                     │
  Agency public   ────► │  collector.py  (robots check, rate limit,   │
  permit portals        │  identifying UA, provenance, retries)       │
  (public sources       │        │  records ok/failed/partial         │
   only)                │        ▼                                    │
  Demo fixtures   ────► │  ingest.py ──► db.py (upserts, SHA-256      │
  data/fixtures/        │                 fingerprints, change events)│
                        └──────────────────┬──────────────────────────┘
                                           ▼
                        ┌─────────────────────────────────────────────┐
                        │        STORE  (SQLite now / PostGIS later)  │
                        │  permits · status_events · documents ·      │
                        │  change_events · rai_items ·                │
                        │  reconciliations · entities · relationships │
                        │  evidence_claims · monitor_runs ·           │
                        │  geo_features · opportunities               │
                        └───────┬───────────────┬──────────────┬──────┘
                                ▼               ▼              ▼
                        ┌──────────────┐ ┌────────────┐ ┌──────────────┐
                        │  RAI ENGINE  │ │ GRAPH /    │ │ GEO /        │
                        │  classify.py │ │ EVIDENCE   │ │ OPPORTUNITY  │
                        │  rai.py      │ │ graph.py   │ │ geo.py       │
                        │              │ │ evidence.py│ │ opportunities│
                        └──────┬───────┘ └─────┬──────┘ └──────┬───────┘
                               └───────────────┼───────────────┘
                                               ▼
                        ┌─────────────────────────────────────────────┐
                        │  DELIVERY                                   │
                        │  reports.py   evidence report md/html/json  │
                        │  dashboard.py stdlib HTTP, inline CSS/JS,   │
                        │               inline SVG map, JSON API      │
                        │  cli.py       init/seed/ingest/monitor/     │
                        │               serve/report                  │
                        └─────────────────────────────────────────────┘
```text

Module ownership follows `CONTRACT.md`: WS1 core/collector/CLI, WS2 RAI
engine, WS3 graph/evidence/reports/geo/opportunities, WS4 dashboard/docs.
Workstreams code against the contract schema and APIs, not each other's
internals; the dashboard reads the schema directly (read-only) and lazily
imports `permit_intel.reports` for export with a graceful fallback summary
if that module is absent.

## Schema

Canonical definitions live in `CONTRACT.md`; `db.init_db` creates them.
Summary:

| Table | Purpose | Key fields / notes |
| --- | --- | --- |
| `permits` | Persistent permit identity | `id` TEXT PK (e.g. `SJRWMD-15570-92`), agency, permit_no, sequence, title, applicant, status, county, lat/lon, `source_url`, first/last seen, `is_demo` |
| `status_events` | Status history | old → new status, `observed_at`, source document, note |
| `documents` | Every document seen | title, doc_type, source_url, local_path, `sha256`, retrieved/published dates, extracted `text`, `classification` + confidence, `is_demo` |
| `change_events` | What changed between checks | kind: `new_document` / `revised_document` / `status_change` / `condition_change`, old/new SHA-256 |
| `rai_items` | Numbered RAI questions | item_no, text, discipline, deliverable, deadline, status (`open`/`responded`/`partially_responded`/`resolved`/`unresolved_gap`), confidence |
| `reconciliations` | Item ↔ response verdicts | verdict: `addresses` / `partially_addresses` / `does_not_address` / `fee_only`, rationale, confidence, verified_by/at |
| `entities` | Firms, people, agencies, landowners, contractors | name, kind, `normalized_name` UNIQUE |
| `relationships` | Party graph edges | role (applicant, fee_payer, engineer, environmental_consultant, agent, landowner, contractor, agency, unknown), confidence, `uncertain`, evidence document |
| `evidence_claims` | Cited assertions | claim, source document, retrieved_at, confidence, status (`extracted`/`verified`/`corrected`/`retired`), correction note |
| `monitor_runs` | Collection health | source, started/finished, status (`ok`/`failed`/`partial`), error, docs seen/new/changed |
| `geo_features` | Overlay layers | layer (parcel/wetland/flood_zone/watershed/land_use), name, `attributes_json`, `geometry_json`, source |
| `opportunities` | Procurement radar | title, source, due_at, related permit, score + rationale, `is_demo` |

Invariants enforced across modules:

- **Fee receipts are never substantive.** Classification is conservative
  (receipt/payment/fee language with no substantive technical content ⇒
  `fee_receipt`, even if the title says "response"), reconciliation of a
  fee receipt can only produce `fee_only`, and a fee receipt never moves
  an RAI item to `responded`.
- **Uncertainty is explicit.** Relationship confidence < 0.7 ⇒
  `uncertain=1`; uncertain edges are flagged in UI and reports, never
  asserted.
- **Monitoring failures are visible.** Every collection attempt writes a
  `monitor_runs` row, including failures with the error. "No runs" renders
  as *monitoring status unknown*, never as "no activity."
- **Provenance everywhere.** Source URL/document and `retrieved_at` travel
  with permits, documents, and claims; demo rows carry `is_demo=1`.

### PostGIS migration notes

The SQLite schema is deliberately portable:

- `geometry_json` (GeoJSON text) → `geometry(MultiPolygon, 4326)` column
  with a GiST index; keep the original GeoJSON in a `geometry_source_json`
  JSONB column for audit. Dashboard SVG rendering already parses GeoJSON
  Polygon/MultiPolygon/Feature shapes, so the delivery layer is unchanged.
- `attributes_json` → `JSONB` with a GIN index if attribute filtering
  becomes a query pattern.
- TEXT timestamps (ISO-8601) → `timestamptz`; TEXT ids stay TEXT
  (persistent, human-meaningful permit ids are a feature).
- Add FK constraints + indexes that SQLite leaves implicit:
  `documents(permit_id, sha256)`, `rai_items(permit_id, status)`,
  `relationships(permit_id, entity_id)`, `monitor_runs(source, started_at)`.
- Full-text search over `documents.text` via `tsvector` (GIN) replaces
  `LIKE` search; `pg_trgm` for fuzzy entity-name matching before
  `normalized_name` upserts.
- Overlay queries (parcel ∩ wetland ∩ flood zone) become `ST_Intersects` /
  `ST_Area` server-side instead of attribute-derived risk flags; the
  `overlay_summary` interface (below) already returns layer-grouped
  features + flags, so callers don't change.
- Multi-tenancy columns (`org_id`) are additive; see Security/tenancy.

## Ingestion & collection method + politeness

Two ingestion paths feed the same store:

1. **Fixture/demo ingestion** (`ingest.ingest_fixture_dir`,
   `ingest.seed_demo`): bounded text excerpts + `manifest.json` under
   `data/fixtures/`, labeled demo. This is what the demo runs on.
2. **Live collection** (`collector.SJRWMDCollector`): polite fetching of
   the SJRWMD e-Permitting document index,
   `GET permitting.sjrwmd.com/restapi/api/custom/search/prmtDocs/0/
   {permit_no}/{seq}/0/0` — **verified live 2026-12-13** for permit
   15570 seq 92/97/104 (80/23/97 rows, exact match to the Dec 2026
   corpus index; RAI letter 8629801 dated 2025-09-17; fee receipt
   8817752; no TSR row for any of the three). The district robots.txt
   disallows `/apps`, so document downloads are not fetched: live
   documents carry index metadata + a SHA-256 metadata fingerprint,
   and title-based classification (fee gate included). Sequences are
   explicit (`--sequences`); the regProjSrch enumeration endpoint
   dropped connections on polite attempts 2026-12-13 and is not used.
   Transient connection drops get bounded retries; HTTP errors are
   never retried. Offline, it runs against fixtures via a
   `fixture_dir` parameter; failures raise `CollectorError` and are
   recorded via `record_monitor_run`.

Politeness and provenance rules (non-negotiable, in code and in policy):

- **Public sources only.** No authenticated, paywalled, or
  access-controlled records; no credential use.
- **robots.txt respected** — checked before fetching a host; disallowed
  paths are not fetched.
- **Rate-limited** — conservative request pacing per host, no parallel
  hammering; back off on 429/5xx rather than retry-storming.
- **Identifying user-agent** naming the tool and a contact path, so an
  agency webmaster can reach a human.
- **Provenance on every record** — source URL + `retrieved_at` stored with
  permits/documents/claims; SHA-256 fingerprints make revisions detectable
  (`revised_document` change events) instead of silently overwriting.
- **Failures recorded, not swallowed** — a failed or partial run writes a
  `monitor_runs` row with the error, and the dashboard banner surfaces it.
  A monitoring gap must look like a gap.

## RAI engine design

Pipeline: `classify_document(title, text)` → `extract_rai_items(...)` →
`store_rai_items(...)` → `reconcile(conn, permit_id)`.

- **Classification** (`classify.py`) returns
  `(classification, confidence, reasons)`. The reasons list matters: a
  human (or a future reviewer UI) can see *why* a document was called a
  fee receipt. Fee detection is intentionally asymmetric — the cost of
  calling a receipt a substantive response (a firm believes an RAI item
  is answered when it is not) dwarfs the cost of the reverse error.
- **Extraction** (`rai.extract_rai_items`) parses numbered items, maps
  discipline by keyword (wetlands, stormwater, listed species, …),
  infers the deliverable and deadline date where stated, and scores
  confidence per item. Items cite their source document id.
- **Reconciliation** (`rai.reconcile`) matches response documents to open
  items by keyword/discipline overlap, writes `reconciliations` rows with
  verdict + rationale + confidence, and updates item status. Fee receipts
  short-circuit to `fee_only`. `unresolved_gap` exists so "nobody has
  answered this and the record shows it" is a first-class state.

### Where LLM extraction slots in

The heuristic engine is the floor, not the ceiling. LLM-assisted
extraction plugs in behind the **same function signatures**:

- `classify_document` — an LLM classifier can replace/augment keyword
  scoring, but must keep the conservative fee-receipt rule as a
  post-check (deterministic guardrail over model output) and must return
  reasons + calibrated confidence.
- `extract_rai_items` — LLM structured extraction for items whose
  numbering/discipline/deadline the parser scores low-confidence; output
  is validated against the same dict schema before `store_rai_items`.
- `reconcile` — LLM entailment-style verdicts ("does this response
  address item 4?") with quoted evidence spans, still writing the same
  verdict vocabulary; `fee_only` remains deterministic.
- `graph.extract_relationships` / `evidence.add_claim` — LLM entity/role
  extraction with mandatory evidence-document citation and the <0.7
  uncertain rule unchanged.

Ground rules for any model in the loop: confidence is stored, never
hidden; every extracted assertion cites a source document; human
verification (`verified_by`/`verified_at`) is a separate, recorded step;
retired/corrected claims stay visible with their correction note.

## Module interfaces (A / B / C)

Working labels for the product surface; interfaces are the contract APIs.

- **Module A — RAI intelligence (the wedge).**
  `classify.classify_document(title, text)`,
  `rai.extract_rai_items(document_id, permit_id, text)`,
  `rai.store_rai_items(conn, items)`, `rai.reconcile(conn, permit_id)`.
  Answers: *what was asked, what answered it, what is still open?*
- **Module B — Consultant graph + evidence.**
  `graph.upsert_entity(conn, name, kind)`,
  `graph.add_relationship(conn, permit_id, entity_name, kind, role,
  confidence, evidence_document_id=None, note='')`,
  `graph.extract_relationships(conn, permit_id)`,
  `graph.project_graph(conn, permit_id) -> {nodes, edges}`;
  `evidence.add_claim / verify_claim / correct_claim / retire_claim /
  claims_for_permit`.
  Answers: *who is involved, in what role, how sure are we, and what is
  the cited basis for every claim?*
- **Module C — Geo overlay + opportunity radar.**
  `geo.seed_demo_geo(conn, permit_id)`,
  `geo.overlay_summary(conn, permit_id) -> {layers, risk flags, demo note}`
  (interface documented for real PostGIS / FEMA flood / NWI wetland
  sources; demo polygons in this build);
  `opportunities.seed_demo_opportunities / list_opportunities /
  score_opportunity` with rationale (procurement-source interface is a
  clearly marked stub).
  Answers: *what does this parcel touch, and what work is coming due?*

Delivery interfaces: `reports.export_report(conn, permit_id,
fmt='md'|'html'|'json')`; dashboard routes `/`, `/permit/<id>`,
`/api/permits?q=`, `/api/permit/<id>`, `/api/monitor`,
`/permit/<id>/report?fmt=…`. The dashboard is read-only against the DB
(read-only SQLite connections; viewing never creates a database file),
escapes all rendered data, sets a restrictive CSP, and uses no external
CDN, fonts, or map tiles.

## Security & tenancy notes (future SaaS)

This build is a single-user local demo: no auth, no tenancy, binds to
localhost by default. Before any hosted pilot:

- **Authentication & orgs:** account + organization model; every
  tenant-owned row gains `org_id`; authorization checked per request, and
  (on Postgres) row-level security as defense in depth. Shared public
  permit records vs. private watchlists/notes must be separate tables —
  the public record is common, a firm's annotations and alert rules are
  not.
- **Collector safety:** host allowlist for agency sources, SSRF guards
  (no private-IP resolution, redirect caps), response size limits,
  content-type checks before text extraction, and the politeness rules
  above enforced in code, not convention.
- **Data handling:** documents stored with SHA-256 + provenance; extracted
  text treated as untrusted (escaped on render — already done in the
  dashboard; keep it that way in any frontend). No customer data sent to
  an LLM provider without a data-processing agreement and an opt-out path
  to heuristic-only mode.
- **Audit:** claim verify/correct/retire and relationship edits are
  attributed (`verified_by`) and append-only in spirit — corrections
  annotate, they do not erase.
- **Secrets & billing:** environment/secret-manager only, never in repo;
  billing via a payment provider, no card data in-house.
- **Abuse/rate limits** on API + report export; per-org quotas on tracked
  permits and monitor frequency (which also keeps agency-source load
  polite at scale).

## Known gaps

1. **Live collection is index-only.** The prmtDocs metadata index is
   verified (2026-12-13, above), but document files sit under a
   robots-disallowed path and are not fetched, so live full-text
   RAI extraction awaits a permitted document source (agency
   permission, public-records delivery, or customer-supplied files).
   Sequence enumeration is likewise unverified (regProjSrch drops
   connections); sequences are named explicitly.
2. **Heuristic extraction** — classification/RAI/reconciliation/graph
   extraction are keyword/pattern-based. Confidence scores and reasons
   are stored so errors are findable, but accuracy on unseen agency
   formats is unmeasured. LLM slot-in points are designed, not built.
3. **Demo geo** — polygons are illustrative; no real parcel/FEMA/NWI
   overlay, no spatial queries yet (PostGIS path documented above).
4. **No alerting** — change events are recorded and shown, but email/
   webhook notification on new documents, status changes, or approaching
   RAI deadlines is not built.
5. **No auth/tenancy/billing** — see Security & tenancy; required before
   a paid hosted pilot.
6. **Opportunity radar is a stub + demo seed** — scoring rationale exists,
   real procurement-source ingestion does not.
7. **Single-agency shape** — schema is agency-generic (`agency`,
   `permit_no`, `sequence`), but only one agency's record shape is
   exercised by fixtures; a second agency is the real generality test.

## Observatory integration

Permit Intelligence is a ZQM Observatory data product — the
regulatory-records (OSINT) line with a GEOINT overlay — and the
Observatory's first real data product candidate (Stage 0 today:
docs exist, `data/` empty). Full treatment in `docs/OBSERVATORY.md`;
summary:

- **Cycle placement:** Direction (Observatory + customer questions
  over one record) → Collection (public sources, passive, polite,
  CIO patterns, failures recorded) → Processing (fingerprinting,
  classification, RAI extraction, role extraction with uncertainty
  flags) → Analysis (reconciliation, overlay risk, graph, scoring)
  → Dissemination (Observatory layers/catalog/digest + commercial
  dashboard/reports) → Feedback (human verification/corrections as
  records) → Governance (verify-before-claim; aggregates, never
  individuals).
- **Feeds the Observatory:** GeoJSON permit/RAI layers
  (OGC/tiles-ready), STAC-ready catalog with source/retrieval/
  method on every item, dated intel digest incl. collection health.
  Implemented in `src/permit_intel/observatory.py`.
- **Consumes from the Observatory:** module B overlay layers
  (parcel/wetland/flood/watershed) via the GEOINT stack
  (PostGIS/GeoServer); shared collection/provenance conventions.
- **Open vs commercial:** `observatory.py` + `docs/observatory-drafts/`
  are the open layer; dashboard/alerts/workflow/support are the
  commercial layer (Alex individually, ZQM pen name). Data licensing
  (planned CC BY 4.0 DATA-LICENSE with first data product) and the
  open/commercial dataset boundary are an explicit pending decision
  for Alex — the catalog stamps license UNDECIDED until then.

## Phase 2 additions (2026-12-13/14)

- **Publishing pipeline** (`publish.py`, CLI `publish [--live]`):
  watchlist (`config/watchlist.json`, sequences named explicitly)
  monitor pass, then dated snapshot under
  `data/observatory/snapshots/<date>/` — GeoJSON layers, STAC
  catalog, intel digest, change feed (document fingerprint +
  RAI-status diff vs previous snapshot; first snapshot is a labeled
  baseline), snapshot manifest + history manifest. Provenance
  (source/retrieval/method) and license UNDECIDED on every product;
  collection failures recorded in `monitor_runs` and stated on
  products, never silent; offline mode stated as offline.
- **RAI analytics** (`rai_analytics.py`): aging from source-letter
  date basis (published_at preferred, labeled), buckets, deadline/
  overdue tracking (missing deadline = absence of extraction, not
  absence of deadline), timeline fragment, extraction quality
  report; confidence is a heuristic judgment band. Taxonomy:
  docs/RAI_TAXONOMY.md. LLM slot-ins remain documented stubs
  (local Ollama reachable 2026-12-13, generation not exercised).
- **Permit analytics** (`permit_analytics.py`): sequence timeline
  from index data, status signals labeled stated vs inferred with
  evidence document ids (fee receipt after RAI explicitly not a
  response), graph enrichment from local excerpts only, idempotent,
  uncertain flagged.
- **CIO integration** is a proposal only
  (docs/CIO_PIPELINE_PROPOSAL.md + spec in CIO format); officer repos
  unmodified.
- **All five WMDs (Phase 3, 2026-12-13):** `districts.py` registry
  over per-district collectors (all subclassing the SJRWMD polite
  machinery), permit IDs namespaced by district, watchlist/publish/
  CLI/dashboard/Observatory shared with no code forks. Status:
  SJRWMD, SRWMD (`/restapi-sr/`), NWFWMD (`/restapi-nw/` +
  projectDtls) **integrated-verified**, metadata-only (document
  downloads robots-disallowed on the shared platform); SFWMD
  **partial** (public ArcGIS ERP metadata live-verified nightly-sync;
  RegPermitting document/RAI surface login-walled, not collected);
  SWFWMD **partial-blocked** (collector built dark/fail-closed,
  robots unverified — egress blocked and search host 403 on
  2026-12-13; watchlist entry disabled, skipped loudly). Identity
  crosswalks and receipts: docs/{SRWMD,NWFWMD,SFWMD,SWFWMD}_INTEGRATION.md.
  Namespace collision hazard: SRWMD/NWFWMD ids queried against the
  SJRWMD namespace return other districts' files — adapters pin
  their namespace and validate `fullAppNo` form.
- **Scheduling** design only (docs/SCHEDULING_DESIGN.md); an enabled
  daily 08:15 ET monitor-only cron already exists — amending it to
  publish is Alex's decision, not done here.
