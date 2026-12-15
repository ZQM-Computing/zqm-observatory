# ZQM Permit Intelligence — build contract (2026-12-13)

All workstreams code against this contract. Python 3.12, stdlib only
(no pip installs). Package `permit_intel` under `src/`; run with
`PYTHONPATH=src`. Tests: `python3 -m unittest discover -s tests -v`
from project root. DB: SQLite file, default `data/permit_intel.db`
(env `PERMIT_INTEL_DB` overrides). PostGIS-ready design documented,
SQLite is the local engine.

Hard rules: no reference to Alex's former firm anywhere (the string
must not appear in code/docs/data); ZQM is a portfolio pen name, not
an LLC/entity; demo data labeled demo; extraction confidence honest;
fee receipts NEVER classify as substantive responses; uncertain
relationships flagged, never asserted; monitoring failures visible.
Nothing sent/posted/published. Public sources only, robots respected,
rate-limited, provenance (source + retrieved_at) on every record.

## Schema (WS1 owns db.py; others use these tables as-is)

- permits(id TEXT PK -- persistent, e.g. 'SJRWMD-15570-92', agency,
  permit_no, sequence, title, applicant_name, status, county,
  lat REAL, lon REAL, source_url, first_seen, last_seen, is_demo INT)
- status_events(id PK, permit_id FK, old_status, new_status,
  observed_at, source_document_id, note)
- documents(id PK, permit_id FK, title, doc_type, source_url,
  source_document_id, local_path, reference_mode TEXT NOT NULL DEFAULT 'unknown',
  sha256, retrieved_at, published_at, text TEXT,
  classification TEXT, classification_confidence REAL, is_demo INT)
  -- classification in: rai_letter, substantive_response,
  -- partial_response, fee_receipt, extension_request,
  -- administrative, permit_issued, tsr, plans, other, unknown
  -- reference_mode in: live_direct | local_copy | unknown

## Reference modes (live direct vs local copy)

`reference_mode` is a truth claim about how a document record references
its source, not a storage hint:

- `live_direct`: a live reference to the source. It requires a
  `source_url` or `source_document_id` and **no** stored `text` or
  `local_path`. The record carries metadata (title, type, dates, source)
  and a fingerprint of that canonical metadata; the full body is not
  assumed available locally.
- `local_copy`: a specific local copy exists. It requires `text` or
  `local_path`, even when a source URL is also recorded. A fetched-and-
  saved document is a local copy, not a live reference.
- `unknown`: neither a source locator nor local content is recorded.
  It is never silently treated as live and is counted separately.

`add_document` infers the mode from those rules and rejects an explicit
mode that the evidence cannot support (live without a locator, or local
copy without content/path). `_migrate_documents` adds the columns to
pre-existing databases and backfills each row from the same rules.
`reference_health()` reports per-mode counts and anomalies; a
`live_direct` row without a locator or a `local_copy` row without
content/path is an anomaly, not a silent pass.

Provenance reports and the dashboard expose the split as
`live_direct` / `local_copy` / `unknown` document counts. Metadata-only
live rows are fingerprinted from their canonical metadata so distinct
source records cannot share the empty-content hash. Absence of a local
copy is not a claim that the document does not exist; it means the
Observatory holds a live reference, not a saved copy.

- change_events(id PK, permit_id FK, document_id FK, kind
  -- new_document|revised_document|status_change|condition_change,
  detail, detected_at, old_sha256, new_sha256)
- rai_items(id PK, permit_id FK, document_id FK -- source RAI doc,
  item_no TEXT, text, discipline, deliverable, deadline,
  status -- open|responded|partially_responded|resolved|unresolved_gap,
  confidence REAL)
- reconciliations(id PK, rai_item_id FK, document_id FK -- response doc,
  verdict -- addresses|partially_addresses|does_not_address|fee_only,
  rationale, confidence REAL, verified_by, verified_at)
- entities(id PK, name, kind -- firm|person|agency|landowner|contractor,
  normalized_name UNIQUE)
- relationships(id PK, permit_id FK, entity_id FK, role
  -- applicant|fee_payer|engineer|environmental_consultant|agent|
  -- landowner|contractor|agency|unknown,
  confidence REAL, uncertain INT, evidence_document_id FK, note)
- evidence_claims(id PK, permit_id FK, claim, source_document_id FK,
  retrieved_at, confidence REAL, status -- extracted|verified|corrected|retired,
  correction_note, verified_by, verified_at)
- monitor_runs(id PK, source, started_at, finished_at,
  status -- ok|failed|partial, error, docs_seen INT, docs_new INT,
  docs_changed INT)
- geo_features(id PK, permit_id FK, layer -- parcel|wetland|flood_zone|
  watershed|land_use, name, attributes_json, geometry_json, source)
- opportunities(id PK, title, source, source_url, posted_at, due_at,
  description, related_permit_id, score REAL, score_rationale, is_demo INT)

## Module APIs (file ownership — do not edit other WS files)

WS1 core: src/permit_intel/db.py
  connect(path=None)->sqlite3.Connection (row_factory set, FK on)
  init_db(conn)  -- create tables if not exists
  upsert_permit(conn, **fields)->id  (records status_event on change)
  add_document(conn, **fields)->id  (sha256 fingerprint; if same
    permit+title with different sha -> change_event revised_document;
    if new -> change_event new_document)
  record_monitor_run(conn, **fields)->id
  permit_history(conn, permit_id)->dict (permit, status_events,
    documents, change_events)
WS1 also: ingest.py (ingest_fixture_dir(conn, dir)->stats dict;
  seed_demo(conn)->stats -- seeds Surge 15570 seq 92/97/104 demo
  permits + documents from data/fixtures/), collector.py
  (SJRWMDCollector: polite fetch w/ robots check + rate limit +
  user-agent; fetch_permit_index(permit_no) returns records or raises
  CollectorError; failures recorded via record_monitor_run; works
  against fixtures when offline via fixture_dir param),
  changes.py (detect_changes(conn, permit_id, incoming_docs)->list),
  cli.py (python -m permit_intel.cli {init,seed,ingest,monitor,serve,
  report} -- serve/report may delegate to WS4/WS3 modules if present,
  else print clear message), __main__.py, __init__.py.
  data/fixtures/: build from ~/workspace/documents/surge-deep/
  (copy a bounded set of .txt excerpts + write manifest.json with
  permit/doc metadata; label demo; do NOT copy memos wholesale).
  tests/test_core.py

WS2 RAI engine: src/permit_intel/classify.py
  classify_document(title, text)->(classification, confidence, reasons list)
    -- fee receipt detection must be conservative: receipt/payment/
    fee language + no substantive technical content => fee_receipt,
    even if title says "response". Test this hard.
  src/permit_intel/rai.py
  extract_rai_items(document_id, permit_id, text)->list[dict]
    (numbered items, discipline keyword mapping, deliverable,
    deadline date parsing, confidence per item)
  store_rai_items(conn, items)->ids
  reconcile(conn, permit_id)->list[dict]  (match response docs to
    open items by keyword/discipline overlap; fee_receipt docs get
    verdict fee_only and NEVER move item status to responded;
    update rai_items.status; write reconciliations rows)
  tests/test_rai.py (incl. fee-receipt-never-substantive test,
  extraction test on fixture RAI text, reconciliation test)

WS3 graph/evidence/reports/geo/opportunity:
  src/permit_intel/graph.py
    upsert_entity(conn, name, kind)->id
    add_relationship(conn, permit_id, entity_name, kind, role,
      confidence, evidence_document_id=None, note='')->id
      (confidence < 0.7 => uncertain=1 automatically)
    extract_relationships(conn, permit_id)->list (scan documents'
      text for role patterns: applicant/engineer/agent/fee payer;
      low-confidence patterns flagged uncertain)
    project_graph(conn, permit_id)->dict {nodes, edges} JSON-ready
  src/permit_intel/evidence.py
    add_claim(conn, ...), verify_claim(conn, id, by), correct_claim,
    retire_claim, claims_for_permit(conn, permit_id)
  src/permit_intel/reports.py
    export_report(conn, permit_id, fmt='md'|'html'|'json')->str
      evidence-backed: every RAI item cites source document id/title,
      status history, graph w/ uncertain flags, claims w/ confidence,
      monitor health; demo banner if is_demo
  src/permit_intel/geo.py
    seed_demo_geo(conn, permit_id) (demo parcel/wetland/flood/
      watershed features, labeled demo, geometry_json polygons)
    overlay_summary(conn, permit_id)->dict (features by layer +
      risk flags derived from attributes; honest 'demo data' note)
    -- interface documented for real PostGIS/FEMA/NWI sources
  src/permit_intel/opportunities.py
    seed_demo_opportunities(conn), list_opportunities(conn),
    score_opportunity(...) with rationale; procurement interface stub
    clearly marked
  tests/test_graph_reports.py

WS4 dashboard + docs:
  src/permit_intel/dashboard.py
    make_server(conn_path, host, port)->http.server.ThreadingHTTPServer
    Routes: / (search + permit list + monitor health banner showing
      failed runs visibly), /permit/<id> (status timeline, documents
      w/ classifications, RAI items + reconciliation verdicts,
      graph table w/ uncertain flags, geo overlay summary + inline
      SVG map from geometry_json, evidence claims),
      /api/permits?q=, /api/permit/<id>, /api/monitor,
      /permit/<id>/report?fmt=md|html|json (download)
    Stdlib only, inline CSS/JS, no external CDN (no map tiles).
    Must handle empty DB gracefully.
  README.md (run instructions, architecture summary, demo walkthrough,
    acceptance criteria mapping), docs/ARCHITECTURE.md (incl.
    PostGIS-ready schema notes, B/C module interfaces, collection
    method + politeness, known gaps), docs/PILOT_ONE_PAGER.md
    (pricing hypotheses labeled unvalidated, NOT sent),
    tests/test_dashboard.py (spin server on ephemeral port, seed
    minimal rows directly via sqlite, curl-equivalent urllib checks)

Integration (coordinator): run full suite, seed demo, run RAI
extraction+reconcile+graph+geo on seed, serve dashboard, curl
routes, verify acceptance criteria 1-7, write final report.

## Phase 2 (2026-12-13, Alex: continue into the Observatory)
File ownership: WS-A publish.py+tests/test_publish.py; WS-B
rai_analytics.py+tests/test_rai_analytics.py+docs/RAI_TAXONOMY.md;
WS-C permit_analytics.py+config/watchlist.json+
tests/test_permit_analytics.py; WS-D docs only (observatory-drafts/,
DATASET_README.md, dataset-metadata.json, CIO_PIPELINE_PROPOSAL.md,
cio-pipeline-spec.*, SWFWMD_COLLECTOR_RESEARCH.md,
SCHEDULING_DESIGN.md). Coordinator owns cli.py, dashboard.py,
README.md, docs/ARCHITECTURE.md, docs/OBSERVATORY.md integration.
Nobody edits another WS's files; import across modules read-only.
License stamped UNDECIDED everywhere. Live collection: SJRWMD
prmtDocs metadata only, robots-checked, rate-limited, small counts;
SWFWMD research only, NO collection. Surge truth must not regress:
20 RAI items, all unresolved_gap, fee_only x20.
Key APIs: permit_analytics.load_watchlist(path=None)->list[dict]
({agency,permit_no,sequences:[str],label}); publish.run_publish(
conn, watchlist, out_dir, live=False, now=None)->dict summary;
rai_analytics.rai_aging(conn, permit_id=None, as_of=None)->dict,
render_rai_timeline(conn, permit_id)->str (HTML fragment);
permit_analytics.sequence_timeline(conn, permit_no)->list[dict],
status_signals(conn, permit_id)->list[dict] (inference labeled,
confidence, evidence doc ids).
