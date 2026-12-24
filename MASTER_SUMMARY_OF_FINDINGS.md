# Master Summary of Findings — ZQM Observatory Local Clone & Architecture

**Date:** 2026-12-15; refreshed 2026-12-16  
**Repository:** https://github.com/ZQM-Computing/zqm-observatory.git  
**Local path:** d:\zqm-computing\zqm-observatory
**Active branch:** developing/permit-intelligence (`fdfaf47`, pushed; contains the
WAL/retry sweep hardening `e265ce5` and `.gitignore` hardening `fdfaf47`)  
**main:** `0e4e32f` after squash merges #108, #113, #115, #109, #110, #114, #116, #117, and #121  
**Open PRs:** #118 (draft, head `a0e472c`), #133 (draft, complete trusted attestation verification, head `8c9bdc4`), #134 (draft, approved governance + roadmap reconciliation, head `f2366aa`) — exact-head checks queued; issue #119 fix `94ba810` on #118 branch, not in #133 (§20–§21); PR #116 merged 2026-12-16T03:06:18Z as `d6c7097`, #117 merged 2026-12-16T03:39:17Z as `b5a6547`, #121 merged 2026-12-16T03:58:35Z as `0e4e32f`  
**Scope:** All Observatory capability groups, including SIGINT (now in scope)

---

## 1. Executive Summary

The local clone was fetched and pruned, and local `main` was fast-forwarded to `origin/main` `0f208fd` (PR #107, merged 2026-12-15T16:53:58Z). GitHub has 40 remote heads and the clone has 40 remote-tracking refs. The active branch `developing/permit-intelligence` is at local HEAD, ahead 13 (`359c3db`, `182e96f`, `b981dce`, `96bb7d2`, `e11a7f4`, `dbcfdad`, `75738fe`, `7495f36`, `73d55b6`, `7240db3`, `9724897`, `ca24dfe`, plus this refresh) and not pushed; its remote is still `36611f6`. Only `main` and `developing/permit-intelligence` exist as local branches; the other 38 remote branches are available as remote-tracking refs but not checked out. No stashes exist.

However, the repository is not a production system. It is a Stage 0 / working prototype containing eight tracked capability areas with highly uneven implementation maturity:

| Capability group | Maturity | Bottom line |
|---|---|---|
| GEOINT (geospatial) | Pilot — working spatial workbench | Five workspaces exist locally; not a deployed service |
| OSINT (permit/document records) | Pilot — 5 Florida district metadata adapters | Metadata-only for most districts; document bodies blocked by robots |
| SIGINT (public signals/change) | Stub only | Documented in scope; `fetch_procurement_opportunities()` raises `NotImplementedError`; no live collectors |
| Product domains | Documentation only | Place/safety/situational/operational awareness described, no products |
| Geospatial pipeline | CI integration only | QGIS/GeoParquet/PostGIS validations run in CI; no production service |
| Data-product lifecycle | Governance defined, no product | Source-rights register + release gates exist; root `data/` contains only README.md and a 0-byte permit_history.db, and no Permit Intelligence data product is published |
| Release integrity | Scripts exist, unused | Attestation/checkpoint scripts present; nothing signed yet |
| Public dashboard | Live externally, license undecided | `zqmlabs.com/observatory` serves 934,281 bytes of UNDECIDED data |

**Key risk:** Treating CI integrations, stubs, documentation, or an externally hosted public snapshot as interchangeable with production capability. A working CI integration is not a production geospatial service; a publicly accessible snapshot is not an approved open dataset.


## 2. Local Clone vs. GitHub Upstream

### Sync status

- `git fetch --all --prune` completed successfully. GitHub has 40 remote heads;
  the clone has 40 remote-tracking refs, with no missing heads after the fetch.
- Local branches are only `main` and `developing/permit-intelligence`. The
  other 38 remote branches are available as remote-tracking refs but are not
  checked out locally.
- `origin/main` is `0f208fd` ("Document snapshot history scope and record
  source rights" / PR #107), merged 2026-12-15T16:53:58Z (10 files, 252
  insertions, 8 deletions). Local `main` was fast-forwarded to it during this
  review.
- `origin/developing/permit-intelligence` is `36611f6`. The active local
  branch is local HEAD, ahead 13 (`359c3db`, `182e96f`, `b981dce`, `96bb7d2`,
  `e11a7f4`, `dbcfdad`, `75738fe`, `7495f36`, `73d55b6`, `7240db3`,
  `9724897`, `ca24dfe`) plus local edits, and not pushed.
- `main` is 0 commits behind `origin/main` and 0 ahead after the fast-forward.
- `developing/permit-intelligence` is 0 commits behind but 13 ahead of
  `origin/developing/permit-intelligence`.
- `main` and the active branch differ by PR #104's 100-file publication, PR
  #105's 42-file backfill, PR #106's 1-file regression test, PR #107's
  10-file snapshot-history update, and the 12 active-only commits; they are
  not the same line.
- No stashes exist. The working tree has 19 untracked paths: 2 log-ish
  (`.tmp-logs/`, `permit-intelligence/logs/`) and 17 non-log, plus local
  edits to this summary. Non-log paths:
  `authorities/`, `config/planned-sources.yaml`,
  `config/source-rights.json.bak`, `data/permit_history.db`,
  `docs/canonical-architecture-service-contracts.md`,
  `docs/exposure-classification-2026-12-15.md`,
  `docs/florida-permit-intelligence.md`,
  `docs/integrated-milestone-implementation-plan.md`,
  `docs/product-requirements-specification.md`, `observatory_adapter/`,
  `permit-intelligence/data/permit_history.db`,
  `permit-intelligence/src/data/`,
  `permit-intelligence/src/permit_intel/doc_index_sweep.py`,
  `permit-intelligence/src/permit_intel/repair_swfwmd.py`,
  `requirements-manifest.txt`, `scripts/generate_source_registry.py`, and
  `sources/`.

### Open PRs relevant to this clone

No open PRs remain among #89/#90/#92/#93/#104-#107. Current GitHub state:

| PR | State | Head | Size | Merge / close |
|---|---|---|---|---|
| #89 | CLOSED | `fix/prose-security-markdownlint` (`851b9ff`) | +4/-1, 1 file | closed 15:35:58Z |
| #90 | CLOSED (draft) | `audit/permit-source-access-mirror-contract-2026-12-15` (`59b1bbc`) | +442/-2, 7 files | closed 15:36:00Z |
| #92 | CLOSED (draft) | `feat/permit-record-document-provenance-2026-12-15` (`ea9d881`) | +1,253/0, 7 files | closed 15:36:02Z |
| #93 | CLOSED (draft) | `docs/observatory-complete-system-blueprint-2026-12-15` (`af80976`) | +3,519/-92, 28 files | closed 15:36:04Z |
| #104 | MERGED | `af80976` | +49,192/-2, 100 files | merge `93fae33`, 15:21:30Z |
| #105 | MERGED | `cf73da96` | +13,028/-35, 42 files | merge `c4aa4d0`, 15:34:49Z |
| #106 | MERGED | `d538634` | +11/0, 1 file | merge `019853f`, 16:14:19Z |
| #107 | MERGED | `b573516` | +252/-8, 10 files | merge `0f208fd`, 16:53:58Z |

PR #92 was stacked on #90; both closed unmerged. PR #93 was
documentation-only against the Permit Intelligence branch and closed
superseded; #104 merged the same blueprint. None of #89/#90/#92/#93 is open.

### PR #93 blueprint

- Base: `developing/permit-intelligence`.
- Files: 28 files, +3,519/-92, including `README.md`, `docs/complete-system-blueprint.md`, and `docs/service-deployment-inventory.md`.
- Status: CLOSED as superseded; the blueprint and service inventory are byte-identical to `origin/main` (diff exit 0). No rebase is needed.
- Local ref: `origin/docs/observatory-complete-system-blueprint-2026-12-15`. The old `origin/pr/93-blueprint` ref was deleted by fetch and is not current.

### Untracked files in working tree

- Working tree: 19 untracked paths (2 log-ish, 17 non-log), 2 modified
  (this summary and `permit-intelligence/src/permit_intel/history.py`).
- `docs/exposure-classification-2026-12-15.md` — 346-line source-by-source
  exposure classification, not committed and not part of PR #93.
- `docs/canonical-architecture-service-contracts.md` — 11,839-byte draft of
  canonical data/API/adapter/identity/workspace/spatial/evidence contracts.
- `docs/integrated-milestone-implementation-plan.md` — 11,060-byte draft of
  the six-stage Florida integrated-vertical-slice plan across
  `zqm-observatory`, `zqmlabs-site`, and `zqm-labs`.
- `docs/product-requirements-specification.md` — 8,503-byte draft of product
  requirements, user classes, domains, and acceptance criteria.
- `docs/florida-permit-intelligence.md` — 22,033-byte Florida Permit
  Intelligence adaptive direction.
- The 17 non-log paths are: `authorities/`,
  `config/planned-sources.yaml`,
  `config/source-rights.json.bak`,
  `data/permit_history.db`,
  `permit-intelligence/data/permit_history.db`,
  `permit-intelligence/src/data/`,
  `permit-intelligence/src/permit_intel/doc_index_sweep.py`,
  `permit-intelligence/src/permit_intel/repair_swfwmd.py`,
  `requirements-manifest.txt`,
  `scripts/generate_source_registry.py`,
  `sources/`, plus the four `observatory_adapter/*.py` modules and the
  four `docs/*.md` drafts listed above.
  The 2 log-ish paths are `.tmp-logs/` and `permit-intelligence/logs/`.



## 3. Repository Inventory by Capability Group

### 3.1 GEOINT — Geospatial Intelligence (pilot)

**Location:** `apps/map-explain/`, `permit-intelligence/src/permit_intel/geo.py`

**Implemented:**
- Five integrated workspaces: MapExplain, Data Prep, Field Collection, Coverage Analysis, Map Workspace
- React/TypeScript frontend (Node.js 22.12+, npm), Rolldown + Lightning CSS build
- IndexedDB persistence, local recovery copies, portable JSON project bundles, optional private sync
- Geo overlay layers: parcel, wetland, flood_zone, watershed, land_use (demo/synthetic geometry)
- Private Python service (`services/observatory/`) for vector conversion + revision-aware shared projects (SQLite, port 8789, bearer token auth)
- CI: map-explain build/test, QGIS dataset QA, GeoParquet/DuckDB, PostGIS, PostGIS RLS handoffs

**Not implemented:**
- No deployed PostGIS/GeoServer stack; no hosted map tiles; no live public service
- CI integrations validate interfaces only — not production services

### 3.2 OSINT — Open-Source Intelligence (pilot, Florida only)

**Location:** `permit-intelligence/src/permit_intel/` (collector, db, classify, rai, evidence, graph, etc.)

**Implemented:**
- Five Florida WMD adapters: SJRWMD, SRWMD, NWFWMD, SFWMD, SWFWMD
- Polite collection contract: robots check, rate limit, identifying user-agent, provenance on every record, failures as monitor runs
- Document classification (heuristic): RAI letter, substantive response, partial response, fee receipt, extension, administrative, permit issuance, TSR, plans, other, unknown
- Fee-receipt gate: fee receipt cannot be treated as substantive response
- RAI extraction, reconciliation (`addresses`/`partially_addresses`/`does_not_address`/`fee_only`)
- Consultant/party graph with confidence scoring (<0.7 = uncertain)
- Evidence claim lifecycle (extracted/verified/corrected/retired)
- Dated Observatory snapshots (2026-12-14 baseline): snapshot.json, STAC catalog, intel digest, change feed, GeoJSON layers
- Source-rights register: `config/source-rights.json` — origin/main has 40 entries (38 `BLOCKED_PENDING_REVIEW`, 1 `REJECTED`, 1 `APPROVED_WITH_CONDITIONS`); the active branch has 7 entries (6 `BLOCKED_PENDING_REVIEW`, 1 `REJECTED`).
- Full permit-history backfill: `history.py` with SHA-256 attr hashes, resumable pagination, coverage reports, document-index queue

**Not implemented / limits:**
- Metadata-only for most districts; document bodies not fetched where robots disallow (SJRWMD /apps, /nwapps, /srapps)
- SFWMD documents login-walled; SWFWMD no verified document surface
- Live metadata index: 3 SJRWMD permits, ~200 live rows; 10 demo documents
- No full-text extraction from live agency document files
- `docs/FULL_HISTORY.md` referenced by `history.py` is missing


### 3.3 SIGINT — Signals Intelligence (STUB — now in scope)

**Location:** `permit-intelligence/src/permit_intel/opportunities.py`, `db.py`, `docs/scope.md`

**Implemented:**
- `opportunities` table: title, source, source_url, posted_at, due_at, description, related_permit_id, score, score_rationale, is_demo
- `seed_demo_opportunities()` — 5 labeled demo procurement-style opportunities
- `score_opportunity()` — heuristic keyword/timing/detail/related-permit scoring (0-100)
- `monitor_runs` table: source, started/finished, status (ok/failed/partial), error, docs seen/new/changed
- Change detection infrastructure in `history.py` (reusable for SIGINT)

**Not implemented:**
- `fetch_procurement_opportunities(source, since)` — **raises `NotImplementedError`**; explicitly NOT YET LIVE
- No Florida Vendor Bid System collector, no agency procurement page adapter, no WMD solicitation listing adapter
- No page-change monitor for agency websites or procurement portals
- No hiring-post watcher
- No press-release monitor
- No SIGINT source entries in `config/source-rights.json`
- No coverage states applied to SIGINT sources
- No SIGINT-specific privacy enforcement (institutions/projects/places only, not people)

### 3.4 Product Domains (documentation only)

**Location:** `docs/scope.md`, `docs/methods.md`, `docs/roadmap.md`

**Documented:** Place awareness, safety awareness, situational awareness, operational awareness, family life, geospatial engineering.

**Implemented:** None. `data/` directory is intentionally empty — no verified data product has been published.

### 3.5 Geospatial Processing & QA Pipeline (CI integration only)

**Location:** `.github/workflows/`, `scripts/`, `services/observatory/`

**Implemented:**
- QGIS dataset QA handoff (workflow + script + test)
- GeoParquet/DuckDB Spatial handoff (workflow + script + test)
- Disposable PostGIS handoff + RLS cookbook handoff (workflows + scripts + SQL fixtures)
- `services/observatory/prep.py` — Shapefile, GeoPackage, KML, GPX, CSV, GeoJSON conversion with limits (4 MB, 2,000 features, 40,000 coordinates)
- `requirements.txt`: geopandas, shapely, pyproj, pyogrio; `requirements.lock.txt` pinned

**Not implemented:** No production PostGIS/GeoServer service; no hosted geospatial processing; CI validations are not a pipeline.


### 3.6 Governed Data-Product Lifecycle (governance defined, no product)

**Location:** `config/source-rights.json`, `docs/methods.md`, `docs/first-product-release-gate.md`, `docs/product-standard.md`, `docs/release-history-anchor-contract.md`, `scripts/validate_*.py`, `tests/`

**Implemented:**
- Source-rights register with `true`/`false`/`null` decisions, validator, per-use permission map
- Methods standard: verify before claim, aggregates only, field verification, dated products
- First-product release gate checklist
- Product bundle standard + templates (`method.md`, `product.json`, `sources.json`)
- Validation scripts: source rights, products, release evidence, history checkpoints, synthetic provenance
- Release integrity: `sign_release_attestation.py`, `verify_release_evidence.py`, `create_history_checkpoint.py`, `verify_history_checkpoint.py`, `requirements-security.txt` (cryptography)
- Anchor contract: writer locking, per-node trust roots, independent checkpoints, fail-closed release

**Not implemented:** No data product has passed the gate. `data/` is empty. No signed attestations or checkpoints exist against a real product.

### 3.7 Release Integrity Infrastructure (scripts exist, unused)

**Location:** `scripts/`, `docs/release-history-anchor-contract.md`

**Implemented:** Signing, verification, checkpoint creation, hash-linked history contracts.

**Not implemented:** Nothing has been signed or checkpointed against an actual release. Ed25519-specific verification needs confirmation.

### 3.8 Public Static Map Dashboard (live externally, license undecided)

**Location:** `https://zqmlabs.com/observatory/` (external to this repo); source data in `permit-intelligence/data/observatory/`

**Status:**
- Live page loads 4 static data files: districts.geojson (914,587 bytes), permits.geojson (8,043), permit-points.geojson (3,840), summary.json (7,811) — total 934,281 bytes
- All files marked `license: UNDECIDED` with "do not redistribute as open data" note
- Page claims "no bulk data published" while serving all four files — **publication-gate failure**
- Coverage copy inconsistent (page says 3 permits/210 docs; snapshot has 6/233; "1 pending" vs `partial-blocked`; "210 change events" vs zero change counts)
- Synthetic overlay layers have `live: true` envelope while features say `demo: true`

---

## 4. Critical Findings Requiring Remediation

From `docs/exposure-classification-2026-12-15.md` (untracked):

| # | Finding | Severity | Required action |
|---|---|---|---|
| 1 | Public page serves license-UNDECIDED data while denying bulk publication | High | Remove data endpoints or obtain license decision + update page copy |
| 2 | Demo fixtures contain individual-level records (27 email / 17 phone / 19 address regex hits; 1 private citizen redacted) | High | Move demo excerpts/manifest to private working storage |
| 3 | Demo provenance incomplete (no per-document URL, retrieval timestamp, SHA-256 in manifest) | Medium | Add provenance join table keyed by `source_document_id` |
| 4 | Synthetic layers say `live: true` while features say `demo: true` | Medium | Fix envelope or split demo/live layers |
| 5 | Page coverage/status copy inconsistent with snapshot | Medium | Update copy to render from summary |
| 6 | No credentials/tokens/private keys found (verified negative) | Informational | Maintain private-data rules |

---

## 5. Architecture Gaps & Risks

### 5.1 SIGINT is the widest implementation gap

SIGINT is documented in `docs/scope.md` as a first-class discipline but has **no live collectors**. The `opportunities.py` module is explicitly a stub — it seeds demo data and rejects live collection. Before nationwide expansion, SIGINT needs:
- Live procurement collector (replace `NotImplementedError`)
- Page-change, hiring-post, and press-release monitors
- SIGINT source entries in the authority registry
- Coverage states applied to SIGINT sources
- Privacy enforcement (institutions/projects/places only, not people)

### 5.2 Verified implementation vs. proposed capability is not clearly separated

PR #93's blueprint mixes verified code (5 Florida adapters, classification engine, dashboard, workspace frontend, CI handoffs) with proposed capabilities (nationwide registry, adapter framework, coverage states, SIGINT collection). Future documentation must mark each subsystem as:
- **Verified code** — present and tested
- **Documentation only** — described, not built (SIGINT discipline, product domains)
- **CI-only** — workflow validation, not production service (QGIS/GeoParquet/PostGIS)
- **Governance-defined, unexercised** — source rights, release gates, publication gates (nothing has passed them)

### 5.3 No data product has been published

Despite complete governance machinery (source-rights register, release gates, validation scripts, attestation/checkpoint infrastructure), the root `data/` directory contains only README.md and a 0-byte permit_history.db, and no product has passed the gate. `permit-intelligence/data` contains the demo and 2026-12-14 snapshot working data. Before 2026-12-15 it had not been published; PR #104 then merged a 100-file snapshot and the Florida registry to `origin/main`. The merged snapshot manifest still records `license: UNDECIDED` and says not to redistribute as open data, so this is a source-control publication requiring a rights decision, not an approved open-data release or a deployment. The first product must pass Stage 2 gates before `DATA-LICENSE` and publication can occur.

### 5.4 Missing `docs/FULL_HISTORY.md`

`history.py` references `docs/FULL_HISTORY.md` for per-source backfill receipts; the file does not exist in the inspected tree.


## 6. Recommended Next Steps

### Phase A — Stabilization & truth verification (immediate, no new collectors)

1. **Decide on `docs/exposure-classification-2026-12-15.md`** — commit as review record or move to private storage per its own next-actions.
2. **Remediate the six classification findings** — public page UNDECIDED data, demo fixture PII, synthetic `live` flags, incomplete demo provenance, page copy inconsistencies.
3. **Resolve missing `docs/FULL_HISTORY.md`** referenced by `history.py`.
4. **Establish canonical data models** — authority, source, permit, event, document, evidence. SIGINT needs its own source model (procurement posting, page change, hiring post, press release) distinct from permit records.
5. **Local `main` is fast-forwarded** to `0f208fd` (`origin/main`, PR #107)
   during this review. No further fast-forward is needed for `main`.

### Phase B — SIGINT implementation (new, since SIGINT is in scope)

1. **Implement `fetch_procurement_opportunities()`** — live, polite collector for at least one public procurement source (Florida Vendor Bid System, agency procurement page, WMD solicitation listing). Must respect robots.txt, rate limits, identifying user-agent, and stamp provenance.
2. **Add SIGINT source types to authority registry** — procurement feed, public page, hiring board, press release docket — with coverage states (`not_discovered`…`failed`).
3. **Build page-change monitoring** — detect changes to public agency pages, with fingerprinting reusing `history.py` patterns.
4. **Apply SIGINT privacy rules** — institutions/projects/places only; filter or redact personal data.
5. **Pilot one SIGINT source** — one local/regional authority's procurement or page-change feed; verify source-to-Observatory parity; document gaps.

### Phase C — National expansion (after Phase A & B)

1. Build national authority/registry with GEOINT + OSINT + SIGINT source classes (local, regional, state, federal, tribal as separate jurisdiction classes).
2. Inventory official source systems and access methods per authority across all three disciplines.
3. Build reusable adapter framework covering permits, procurement, page changes, hiring, press releases.
4. Pilot at least one authority from each tier (local, regional, state, federal).
5. Verify source-to-Observatory record and document parity.
6. Expand systematically, exposing gaps via coverage states rather than concealing them.

---

## 7. Immediate Actionable Items (can start now)

- **Checkout PR #93 blueprint locally:** `git fetch origin docs/observatory-complete-system-blueprint-2026-12-15 && git show origin/docs/observatory-complete-system-blueprint-2026-12-15:docs/complete-system-blueprint.md`
- **Create Phase A branch:** `git checkout -b phase-a-stabilization` from `developing/permit-intelligence`
- **Commit or remove** the untracked exposure-classification file
- **Draft SIGINT source model** alongside existing permit model
- `main` is current at `0f208fd` (PR #107); the active branch is ahead 13 and not pushed.

---

## 8. Architectural Principle to Hold

> **SIGINT is about institutions, projects, and places — not people.**

Procurement postings about a project: in scope.  
Hiring posts for a firm working on permits: in scope (institutional).  
Press releases about agency actions: in scope.  
Individual names, emails, phones, addresses of private citizens: **out of scope** — same as GEOINT/OSINT.

---

## 9. Latest Local Work — Document Reference Modes (2026-12-15)

Commit `359c3db` on local `developing/permit-intelligence` was ahead 1 at that point, not pushed. Current local HEAD is `7240db3` plus this summary refresh, ahead 13 and not pushed.

- Added `documents.source_document_id` and `documents.reference_mode`
  (`live_direct` / `local_copy` / `unknown`).
- `add_document` infers the mode from source locator vs text/local path,
  rejects explicit claims the evidence cannot support, and fingerprints
  metadata-only live rows from canonical metadata so distinct records do
  not share the empty-content hash.
- `init_db`/`_migrate_documents` adds/backfills columns on existing and
  minimal legacy schemas; explicit values are preserved.
- Per-mode counts exposed in `provenance`, `geo.permit_provenance`,
  `publish._inventory`, reports, and the dashboard; reports/dashboard
  render a `Reference` column. `reference_health()` flags
  `live_direct` without a locator and `local_copy` without content/path.
- Added `tests/test_reference_modes.py` (7 tests) covering live/local/
  unknown, rejection, migration, reporting, and legacy inventory/geo
  compatibility. At commit `359c3db`, full suite: 279 tests, 4.111s, OK.
- Docs: `CONTRACT.md`, `README.md`,
  `docs/reference-modes-2026-12-15.md`.

Limits: no source fetching, adapter activation, deployment, or publication;
`reference_health()` is a consistency check, not a rights/availability
check. A local copy can still be stale or incomplete.

---

## 10. Latest Local Work — Harvest and Monitor Ingest (2026-12-15)

Commits `359c3db` and `182e96f` are on local
`developing/permit-intelligence`; HEAD is local (ahead 13, not pushed; current HEAD `29f2d20`).

- Added `permit_intel.harvest.run_harvest()`: walks every enabled
  watchlist entry, fetches through the existing collectors, ingests
  permits/documents, and records a durable `monitor_runs` row per entry.
- `_ingest_records()` uses content hashes to count `docs_new`,
  `docs_changed`, and `docs_unchanged`; `permits_touched` uses table
  size before/after rather than max IDs. Counts are change events, not
  row deltas.
- The run loop refreshes the collector's baseline run with post-ingest
  counts, records failed entries (`harvest:<agency>`, `status=failed`)
  instead of dropping them, and refreshes with an error when ingest
  fails.
- `cli.py` exposes `permit_intel harvest` with `--db`, `--watchlist`,
  `--live`, and `--fixtures`. Offline mode defaults to
  `data/fixtures` (SJRWMD only); `--live` is still not exercised.
- Added `tests/test_harvest.py` (1 test): first run collects 10 documents,
  second run reports 0 new / 10 unchanged, and an unsupported SFWMD
  entry is recorded as a failed monitor row while SJRWMD still succeeds.
  Full suite at commit `182e96f`: 280 tests, 4.133s, OK.
- Uncommitted working-tree edit: `permit_intel.history.run_doc_index_batch()` now
  processes pending sequences first, then failed sequences with
  `attempts < MAX_ATTEMPTS` (constant `MAX_ATTEMPTS = 3`), so a transient
  server error is retried before staying failed. This edit is not in
  commit `182e96f`.

Limits: offline fixtures only; live collection, adapter activation,
deployment, and publication are not performed. `harvest` is a local
monitor/ingest loop, not a production scheduler.

- `docs/exposure-classification-2026-12-15.md` (346 lines) — present locally, not committed, not part of PR #93. Contains PII/remediation findings for demo fixtures, synthetic layer `live` flag bugs, and public page license-undecided violations.
- `MASTER_SUMMARY_OF_FINDINGS.md` — about 510 lines in working tree (478 at
  commit `73d55b6`); edited during this verification.

### Test status

- Permit Intelligence suite on `developing/permit-intelligence`
  (commit `182e96f`): **280 tests, 4.133s, OK**. At prior HEAD
  `73d55b6`, the full suite on `origin/main` (`0f208fd`) is **14 failed,
  520 passed, 33 skipped, 70 subtests**; all 14 failures are environmental:
  7 symlink/permission, 6 `ModuleNotFoundError: geopandas`, 1 HTTP 503. The
  33 skips are optional cryptography.
- No live agency systems were contacted by the tests; the suite is offline.
- PR #93 has no CI checks; PRs #90/#92/#89 have green relevant checks.
- PR #93 is now CLOSED as superseded; its blueprint and service inventory
  are byte-identical to `origin/main`.

## 11. Repository Status Update — 2026-12-15 15:25Z (superseded by §12)

This section records the state at 15:25Z; §12 supersedes the PR #93 and
`origin/main` facts in this section.

- PR #94 ("feat: establish Florida authority and source coverage registry")
  merged at 2026-12-15T09:10:45Z as squash commit `bbbedd0` (5 files,
  1,935 insertions). It is in `origin/main`.
- PR #104 ("publish: complete Observatory system to main") merged at
  2026-12-15T15:21:30Z as `93fae33` (100 files, 49,192 insertions, 2
  deletions). It added the permit-intelligence working set, the complete
  system blueprint, and the Florida registry to main. The PR describes
  itself as a source-control publication, not a production deployment.
- PR #105 ("sync: backfill PR #103 content missing from publish #104")
  merged at 2026-12-15T15:34:49Z as `c4aa4d0` (42 files, 13,028
  insertions, 35 deletions). It backfilled PR #103 content missing from
  PR #104, corrected the NWFWMD source evidence URL from
  `https://www.nwfwm.com/` to `https://nwfwater.com/`, and expanded the
  registry. At that point `origin/main` was `c4aa4d0`; PR #106 and then
  PR #107 advanced it.
- The NWFWMD authority evidence still uses `https://www.nwfwater.com/`;
  the source uses `https://nwfwater.com/` (no `www`). That is consistent
  with the official domain but not byte-identical. A regression test was
  added locally as `d538634` on worktree branch
  `fix/nwfwater-registry-regression`, asserting both URLs contain
  `nwfwater.com` and neither contains `nwfwm.com`. The test is not pushed.
- `a9a79b8` (validator hardening + URL + tests) is based on old PR head
  `d283f7d`; it is not in main. Its URL half was superseded by PR #105,
  and its validator hardening is also present in PR #105, so no separate
  PR is needed for it.
- PR #93 is CLOSED as superseded; its blueprint and service inventory are
  byte-identical to `origin/main` (diff exit 0). No rebase is needed.
- Local `developing/permit-intelligence` HEAD is local (ahead 13, not
  pushed); local `main` has been fast-forwarded to `0f208fd` and the
  summary was committed at `7240db3` plus this refresh. §12 supersedes
  the `c4aa4d0`, `93fae33`, and `019853f` facts above.
- Critical follow-ups: (a) complete: PR #106 is merged and the validator
  hardening is in PR #105; (b) resolve the rights status of the
  UNDECIDED-licensed snapshot data still included in public main (see §12);
  (c) push the local development branch only with approval; (d) this review
  performed no live record collection, adapter activation, production
  deployment, or public data publication.

## 12. Live Reference Verification and Data-Publication Gap — 2026-12-15 16:10Z

- Live metadata reference verified with
  `scripts/live_source_reference.py --output ... --strict`:
  4 sources OK, 0 errors, 0 aggregate counts; no feature records,
  attachments, or documents requested. DEP contributed three layers
  (mapdirect PA, ERP PA, issued permits 2007-present) and SJRWMD one;
  metadata field counts: DEP 40/39/33, SJRWMD 45; party/personal-data
  review fields 6/1/2/7; location-precision review fields 4/10/12/0.
  This is direct source metadata, not a local copy.
- PR #106 ("Add NWFWMD official-domain regression test") merged at
  2026-12-15T16:14:19Z as `019853f`; PR #107 then advanced `origin/main`
  to `0f208fd`. The test asserts that both the nwfwmd authority and the
  nwfwmd-prmtdocs source carry an nwfwater.com URL and neither still
  contains nwfwm.com. The targeted registry suite was 27/27 on main; CI
  (product-structure, markdownlint, link check, CodeRabbit) was green and
  the PR was mergeable CLEAN.
- Florida registry on `origin/main`: 12 authorities, 35 source systems,
  9 context sources; coverage 5 not_assessed / 7 partial / 23 unknown;
  integration 3 integrated_verified / 1 partial / 1 built_dark / 30
  not_started; 0 approved source operations; no statewide completeness
  claim. Validator returns `valid: true`, no errors.
- Full suite on the c4aa4d0 worktree with `d538634`: 278 tests, 4 skipped,
  8 errors. All 8 are symlink-specific Windows tests (symlink creation
  denied, WinError 1314), unrelated to the added regression test. PR
  #105 CI at 15:34:52Z was green.
- Data-publication gap: at the 16:10Z check,
  `permit-intelligence/data/observatory/snapshots/manifest.json` still said
  `license: UNDECIDED` and "do not redistribute as open data", while the
  snapshot was present in public `origin/main`, and `config/source-rights.json`
  had 39 entries with no entry for the snapshot or `permit-intelligence/data`.
  PR #107 added a 40th entry, `zqm-observatory-snapshot-history`
  (`APPROVED_WITH_CONDITIONS`), limited to platform-development-history
  documentation; `public_consumption: false`, `redistribution_allowed: false`,
  and no license grant. The residual issue is therefore scoped, not cleared:
  the snapshot is documented as internal development history, not approved
  open data. Any later public-data use requires a separate license/redistribution
  decision. No change was made to the snapshot in this step.
- No live collection, adapter activation, production deployment, or public
  data publication was performed.

## 13. Snapshot History Rights Record — 2026-12-15

- PR #107 ("Document snapshot history scope and record source rights") merged at 2026-12-15 as `0f208fd`; `origin/main` is now `0f208fd`.
- Added `docs/snapshot-history-publication-2026-12-15.md`, recording the owner decision: snapshots are not for public consumption but may be made available for documenting the history of development of the platform.
- Updated the root and dated snapshot manifests, snapshot records, STAC catalogs, change feeds, and intel digests with `publication_scope: platform-development-history-documentation-only`, `public_consumption: false`, `redistribution_allowed: false`, `documentation_use: true`, and a revised license note retaining `license: UNDECIDED`.
- Added `zqm-observatory-snapshot-history` (`APPROVED_WITH_CONDITIONS`) to `config/source-rights.json`: documentation display permitted; raw/derived redistribution, automated capture, transformation, and spatial join prohibited; no license granted.
- Extended `tests/test_validate_source_rights.py` so the single documented-only exception is explicit and fail-closed.
- Verification on `origin/main`: `validate_source_rights.py` passes with 40 source decisions; `validate_florida_authority_registry.py` passes; targeted source-rights suite 19/19; PR #107 CI green (product-structure, markdownlint, link check, CodeRabbit) and mergeable CLEAN.
- Still `UNDECIDED` as a license: this record is a documentation scope, not a license grant and not a public-data publication. No live collection, adapter activation, deployment, or public data publication was performed.

## 14. Refresh — 2026-12-16: merge train, PR #116, sweep, and corpus validation

### 14.1 Merged work now on `main`

Six pull requests were squash-merged to `main` in this order, advancing it to
`3947f62`: #108 (`711c172`), #113 (`470c324`), #115 (`3005f19`), #109
(`11ce3ad`), #110 (`161f599`), and #114 (`3947f62`). The permit-intelligence
sweep hardening is on `developing/permit-intelligence` at `fdfaf47` (pushed):
WAL + `busy_timeout=30000` in `connect_history()`, retry up to
`MAX_ATTEMPTS=3`, sweep/repair drivers, `.gitignore` hardening for live
DB/WAL/logs, and a read-only `scripts/health_check.py`.

Roadmap tracking on `main` remains stages-not-dates: Stage 0 complete; Stage 1
in progress; Stage 2 (first data product) not started; Stage 3 (recurring
products) not started. PR #116's draft roadmap section uses the same statuses
and correctly does not advance Stage 1 before its documentation/CI gate passes.

### 14.2 PR #116 state and registry normalization

PR #116 merged 2026-12-16T03:06:18Z (squash `d6c7097`, now `main`). Final head
was `7bcf8dc`: Product validation + Prose green, `mergeable_state=clean`,
head re-verified unchanged immediately before marking ready and merging.
One late blocker was fixed pre-merge: CI markdownlint (newer bundle) flagged
MD060 compact-style spacing on the line-902 table separator
`|---|---|---|---|` → `| --- | --- | --- | --- |` (local cli2@0.17.2 does not flag
it; Prose external-link errors are advisory/pre-existing, Link check job green). The branch was integrated with current
`main` by merge commit `723e47b` (union resolution keeping both the #115
synthesis links and #116 catalog links in `README.md`/`docs/roadmap.md`).

Subsequent author commits added Hillsborough EPC and Broward ENVIROS/delegated
ERP material. The schema-normalization pattern already established for #116
was applied again, preserving authored semantics in notes:

- Hillsborough EPC catalog entry: `official_source_documented` →
  `official_source_page_found`; `portal_landing_page` → `landing_page_only`;
  `source_count` corrected to the actual array length.
- Hillsborough EPC rights entry: jurisdiction `level`
  `county_delegated_authority` → schema-valid `county` (delegation remains in
  the source notes/claims).
- Broward/Hillsborough fed-registry authorities: `inventory_state`
  `partially_verified` → validator-valid `discovered` (partial-verification
  caveat appended to notes).
- Broward ENVIROS catalog entry: `portal_landing_page` → `landing_page_only`,
  with the limited-portal/no-API caveat preserved in notes.

Validated on the fixed #116 tree: authority-source catalog OK (42 sources,
24 authorities, 54 rights entries), Florida evidence matrix OK (28 rows),
source-rights register valid (54 decisions), both authority-registry
validators OK, 29/29 catalog+matrix tests pass, and markdownlint 0 errors on
`README.md`, `docs/roadmap.md`, and `docs/development-resource-catalog.md`.
Live service metadata previously verified against catalog claims includes
SWFWMD RegulationLayers (WKID 2882, `maxRecordCount` 10000, pagination),
SWFWMD Permits/MapServer (7 layers), SFWMD ERP (`maxRecordCount` 2000), FDEP
ERP MapServer (8 layers), and EPA ATTAINS. SFWMD documents remain
login-walled (metadata only); SWFWMD has no verified document surface — neither
was queued or circumvented.

### 14.3 Document-index sweep health

The detached Florida WMD document-index sweep remains the sole runner (PID
74368 at last check; do not launch duplicates). `health_check.py` reported
`HEALTH: OK` with SJRWMD in progress, zero failed rows in the sampled batches,
and the `document_index` growing. Stdout is block-buffered, so DB counts and
`health_check.py` — not the log tail — are ground truth. Completion still
requires a per-district done/failed/exhausted and distinct-document audit; the
sweep had not completed at last check.

### 14.4 CI finding: self-hosted runner timeout, not a #114 regression

Post-merge `main` run `49703053238` ("Observatory workspace validation",
`3947f62`) failed in step 10 with a single error:
`test_unicode_projects_use_utf8_size_and_round_trip_over_http` hit the test's
5-second `urlopen` timeout against the local test server. The runner is
self-hosted (`/opt/actions-runner/...`), consistent with contention rather than
a code change in the PUT path; #114's PR CI passed Observatory validation on
its own head. Locally on the merged tree, the permit API tests pass (19) and
the 7 failures in `test_service.py` are the pre-existing missing-`geopandas`
environment issue. The failed jobs were rerun and attempt 2 completed / success; no code
change was made for this timeout. If it recurs, the durable fix is a longer
test-client timeout or reduced runner contention — not a product change.

### 14.5 Local corpus (`developing/permit-intelligence` worktree)

The uncommitted corpus remains uncommitted pending direction; it was revalidated
rather than merged blindly: Python AST parse OK for `observatory_adapter/*` and
`scripts/generate_source_registry.py`; YAML parses for
`config/planned-sources.yaml`, `authorities/registry.yaml`, and all eight
`sources/inventory/*.yaml`; `observatory_adapter` self-test exits 0;
`generate_source_registry.py --check` reports `check ok: 8 sources, 4
authorities`; markdownlint reports 0 errors on the five corpus docs. One real
defect was repaired: `docs/integrated-milestone-implementation-plan.md`
contained 18 isolated Windows-1252 `0x97` bytes (invalid UTF-8) — now valid
UTF-8 — plus mislabeled per-stage subheadings (all stages said “Stage 3”), a
missing Stage 6 row in the execution table, and a stray trailing table
fragment; all corrected and lint-clean.

### 14.6 Next gated actions

1. PR #116: DONE — merged (see §14.2). Post-merge: confirm `main` Product
   validation + Prose green on `d6c7097`; clean up stale worktree/branches.
   Remaining schema-normalization watch: watch for new non-enum values
   (`endpoint_status`, `discovery_status`, `jurisdiction.level`,
   `inventory_state`) in future registry commits — validators now catch them.
2. Sweep: poll `health_check.py` only; on completion audit per-district
   done/failed/exhausted and distinct document IDs before claiming coverage.
3. Corpus: commit the refreshed findings + repaired milestone plan + validated
   registry files only when directed; reconcile the
   `developing/permit-intelligence` vs `main` add/add divergence separately
   (it does not block `main`-based PRs).
4. Retained blockers: SFWMD login wall, SWFWMD unverified document surface,
   Cloudflare sole Super-Admin 2FA disabled, dead `gh-mcp` Cloudflare token,
   ZQM-Labs OAuth-restriction decision (Composio depends on it), and two high
   Dependabot alerts on the default branch.

## 15. Research refresh — 2026-12-16: live endpoint verification, sweep audit, security items

### 15.1 Roadmap progress tracker (as of 2026-12-16)

> **Corrected 2026-12-23.** This tracker was current on 2026-12-16. Since then: #134 merged as `09bf660`; local `main` is 1 behind `origin/main`; `config/source-rights.json` has 7 `BLOCKED_PENDING_REVIEW` entries, not 52/54; and there are 18 open PRs (7 drafts, 11 clean, 3 conflicting, 0 behind), not “No open PRs.” Section 22 is the current-status authority; the rows below retain the 2026-12-16 evidence.

| Stage | Status | Evidence / gate state |
|---|---|---|
| Stage 0 — repository and direction | **Complete** | Repo, license, README, scope/principles in place |
| Stage 1 — documentation and standards | **In progress** | Docs tree + catalog (42 sources) + matrix (28 rows) + rights register (54 decisions) merged via #116; prose/product CI green on `main`. Open gate items: source-rights reviews still 52/54 `BLOCKED_PENDING_REVIEW`; research-contract implementation/evaluation not yet built; one stale roadmap line on `main` still says "#116 checks queued" (superseded by merge `d6c7097`) |
| Stage 2 — first data product | **Not started** | No source approved for collection/publication; `data/` holds no product; `DATA-LICENSE` correctly absent |
| Stage 3 — recurring products | **Not started** | Depends on Stage 2 |

No open PRs. Open issues: #91 (selective Permit Intelligence integration
plan) and #18 (Volusia reuse-terms blocker). Stage 1 must not be marked
complete until the rights reviews and research-contract gates close.

### 15.2 Live endpoint verification vs catalog claims (metadata only)

Method: `?f=json` service-root documents only — no feature queries, downloads,
or collection. Claim-vs-observed results:

- **Verified consistent:** FEMA NFHL (32 layers, maxRecordCount 2000);
  FDOH FLWMI Wastewater (1 layer, WKID 102100); SJRWMD EPermit ERP (3 layers:
  ERP Boundaries/Pending/Currently Permitted — matches catalog);
  SRWMD EPermit ERP (3 layers, same shape — matches); NWFWMD EPermit ERP
  (2 layers, both "Currently Permitted" — matches catalog's "point locator
  only" note); SFWMD ERP portal service (3 layers, matches); FDEP WMS
  monitoring MapServer (7 layers, WKID 102967 — catalog says layer IDs need
  separate review; consistent).
- **User-supplied candidates now runtime-reachable:** Volusia CountywideZoning
  MapServer returns 3 layers (Parcels, Industrial-only, Countywide Zoning;
  WKID 2881; maxRecordCount 1000) — endpoint exists, but rights/sensitivity
  review still required before any posture change. FDEP OGC API Records
  candidate URL resolves to the live "Geospatial Open Data Search API" landing
  page (HTML app shell).
- **Anomaly — SWFWMD (document, do not silently edit):** both
  `Permits/RegulationLayers` and `Permits/Permits` MapServer roots now return
  HTTP 200 with body `{"status":"error","messages":["Could not access any
  server machines. Please contact your system administrator."]}` on two spaced
  attempts. Catalog entries carry `claims_verification_status:
  official_metadata_verified` from earlier inspection (RegulationLayers L1
  WKID 2882/maxRecordCount 10000; Permits 7 layers). The dated claim may have
  been accurate when made; current availability is degraded. Recommendation:
  re-verify before relying on SWFWMD services; add an availability caveat at
  next registry touch rather than rewriting verification history.
- **Anomaly — FWC Open_Data directory:** host directory returns server error
  500 (`Cannot invoke SymmetricCrypto.encrypt...`) — candidate stays
  `user_supplied_candidate_not_verified`; no change.
- **Portal claims confirmed verbatim:** Broward ENVIROS live page carries the
  exact limited-information disclaimer the catalog quotes ("The information
  available in ENVIROS is limited… may not include information that exists",
  criteria-dependent suppression examples, post-2019-03-31 complaints routed
  to the call center); no API/bulk offered — `landing_page_only` correct.
  Hillsborough EPC portal is a JS app shell (567-byte HTML) — reachable, not
  headlessly readable; catalog already treats it as discovery-only.
- **Documentation surfaces confirmed:** EPA ECHO Web Services official page
  (GET/REST-like services, XML/JSON/JSONP; bulk via Data Downloads; no key
  stated on the page) and USFWS IPaC Location API docs (OpenAPI 1.1.1;
  **warns an API key will eventually be required** — record as forward caveat).
- **Data nit:** two SWFWMD catalog notes contain mojibake `06:00â€“22:00`
  (en-dash mis-decoded); cosmetic, fix opportunistically at next registry touch.

### 15.3 Sweep audit (DB ground truth)

`health_check.py`: `HEALTH: OK`, sole runner PID 74368, 0 failed.
`doc_index_queue`: SJRWMD done 7,701 / pending 101,585; NWFWMD pending 15,599;
SRWMD pending 15,473; SFWMD and SWFWMD absent from the queue (correct — login
wall / no verified document surface). `document_index`: 245,234 rows,
242,915 distinct `doc_id` (all SJRWMD so far). Completion still requires the
per-district done/failed/exhausted audit once queues drain.

### 15.4 Security / dependency items

- **Dependabot (repo's own surface):** 2 open high alerts, both
  `geopandas==1.1.1` (< 1.1.2, fix available) in
  `services/observatory/requirements.txt` and `requirements.lock.txt`. One-line
  bump in two files; needs a PR to `main` (not yet opened).
- **Corpus link integrity:** the six local corpus docs contain zero relative
  markdown links (file references are code spans), so no broken-link class
  exists locally; historical sections of this summary retain dated `0f208fd`
  references by design (§14/§15 supersede them).

### 15.5 Next gated actions

1. Open a small `main` PR bumping `geopandas` 1.1.1 → 1.1.2 in both
   observatory requirements files (closes alerts #1/#2) — CI re-run required.
2. Fix the stale roadmap line on `main` ("#116 checks queued") at next docs touch.
3. Re-verify SWFWMD services before any reliance; record availability caveat.
4. Continue sweep polling (no duplicates); audit on completion.
5. Retained: Cloudflare 2FA, dead `gh-mcp` token, ZQM-Labs OAuth decision,
   corpus commit direction, issue #91/#18 progression.

## 16. Crypto reverse-analysis, connection resolution, and roadmap update — 2026-12-16

### 16.1 Standards extracted (normative, verified against live specs)

- **HTML Standard §4.12.1 (script element):** `type="importmap"` means the script is an import map, containing JSON that will be used to control module specifier resolution; inline import-map contents must conform with the import map authoring requirements; "External import maps and speculation rules are not currently supported" (WICG/import-maps#235); processing registers the map before the module script runs. MDN practical constraint: import maps must appear before any module that depends on them is loaded, and browsers maintain a single merged global import map.
- **Subresource Integrity (W3C WD, 20 March 2026):** the valid SRI hash algorithm token set is the ordered set `« "sha256", "sha384", "sha512" »`, "with stronger algorithms appearing later in the set" (§2/§3.2.2 Priority: "SHA-256 is weaker than SHA-384, which is in turn weaker than SHA-512. No other hashing algorithms are currently supported"). Verification is strongest-metadata matching (§3.3.2 parse → §3.3.3 strongest → §3.3.4 do bytes match). "Validation using unsupported hash functions acts like no integrity value was provided" — a downgrade token silently degrades protection rather than failing closed.
- **Fetch Standard §3.3.3/§3.3.5 (CORS):** `Access-Control-Allow-Origin` returns the literal `Origin` (can be `null`) or `*`; `Access-Control-Allow-Credentials` gates sharing when credentials mode is `"include"`, and the worked table is explicit: "If credentials mode is `include`, then `Access-Control-Allow-Origin` cannot be `*`"; `true` is byte-case-sensitive (`True` fails); `Access-Control-Expose-Headers`/`-Allow-Methods`/`-Allow-Headers` may use `*` only without credentials.

**CROSS-REF-NOTE:** live normative sources — [HTML Standard §4.12.1](https://html.spec.whatwg.org/multipage/scripting.html) · [SRI WD §§2, 3.2.2, 3.3.2–3.3.4](https://www.w3.org/TR/SRI/) · [Fetch §3.3.3/§3.3.5](https://fetch.spec.whatwg.org/#http-cors-protocol) · [MDN importmap](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/script/type/importmap) (load-order constraint).

### 16.2 Repository crypto ledger (as inspected on `main` `d6c7097` / #116 tree)

| Surface | Finding |
|---|---|
| GitHub Actions pins | **All SHA-pinned; zero tag refs.** 8 unique action refs across 7 workflows: `actions/checkout@11d5960…`, `setup-node@49933ea…`, `setup-python@a26af69…`/`@ece7cb0…`, `upload-artifact@ea165f8…`, `DavidAnson/markdownlint-cli2-action@21c1be1… # v24.2.0`, `lycheeverse/lychee-action@e747777… # v2`. Workflows on `main` are byte-identical to the merged #116 head `7bcf8dc` (empty diff). This is the supply-chain anchor that silently supersedes markdownlint version drift (§14.2 MD060 incident: the pinned action bundles a newer markdownlint than local cli2@0.17.2). |
| npm dependency integrity | `apps/map-explain/package-lock.json` (lockfileVersion 3) carries per-package `"integrity": "sha512-…"` for all 49 `resolved` entries — install-time SRI is enforced by npm. `package.json` pins exact versions (react/react-dom 19.3.0, lucide-react 0.510.0, typescript 5.9.3, rolldown 1.2.19, lightningcss 1.32.0, engines node >=22.12.0). |
| Browser subresource integrity | **Absent by design, not by omission:** `index.html` loads one same-origin module under CSP `default-src 'self'; script-src 'self'; … connect-src 'self' ws: wss:` — no CDN, no `integrity=`, no importmap, no `crossorigin` anywhere in the 238-file tree (grep: zero hits for `importmap`, `integrity=`, `crossorigin`, `pgcrypto`, `wrangler`, `zqm-subdomain-router`). SRI becomes relevant only if a cross-origin subresource or hosted import map is introduced; §16.1 is the prerequisite for that change, not a current defect. |
| Build-time hashing | `apps/map-explain/scripts/build.mjs:17-18` uses `createHash("sha256")…digest("hex").slice(0, 16)` for `[hash]` asset names and the service-worker cache version — cache-busting, not integrity enforcement. Truncation to 64 bits is fine for cache keys but must not be cited as SRI-grade verification. |
| Service auth (crypto-adjacent) | `services/observatory/server.py` requires `OBSERVATORY_TOKEN` ≥ 32 chars at startup (fail-closed), compares with `hmac.compare_digest` (constant-time), never logs tokens/paths. Sound pattern; token rotation/entropy remains an operator responsibility (documented nowhere in-repo). |
| Release attestation | `scripts/sign_release_attestation.py` + `verify_release_evidence.py` implement Ed25519 over canonical JSON (sorted keys, compact separators, `allow_nan=False`), key fingerprint `ed25519-sha256:<hex>`, strict 15-field payload, timezone-aware timestamps, fail-closed verification; `create_history_checkpoint.py` signs hash-linked checkpoints with an explicit "separately controlled anchor trust domain" caveat. **Present but unused** — nothing signed against a real product (§3.7). Crypto dep is optional/range-pinned (`cryptography>=44.0.0,<47.0.0` in `requirements-security.txt`, fail-closed import guard) — weaker than the repo's exact-pin discipline elsewhere; exact-pin once signing is exercised. |
| Python dependency pinning | `services/observatory/requirements.txt` + `requirements.lock.txt` both pin `geopandas==1.1.1` (still on `main`; fix to 1.1.2 is **not** in PR #117). No `.github/dependabot.yml` exists — why the 2 high alerts (§15.4) have no auto-PR. Adding dependabot (pip + github-actions) is the durable fix alongside the bump. |

### 16.3 Connection ledger (connector-safe; no secrets printed)

| Connector | State | Evidence |
|---|---|---|
| Composio Gmail | **Active** | `ca_P8m1Sm_KWP07`, account `zqmcomputing@gmail.com` |
| Composio Stripe | **Active** | `ca_DK8CsZE3dONK`, business "Zqmlabs", acct `acct_1URlAiJ6LtqetTqk` |
| Composio Bitbucket | **Active** | `ca_OGlGHHXKkiEn`, user `zqmcomputing`, account active |
| Stripe MCP (`zqm-stripe-mcp`) | **Live** | `stripe_status` OK, `livemode: true`, $0 available/pending — matches the thin public checkout surface; no action required |
| Cloudflare via `zqm-cf-mcp` | **Live** | `cf_status` OK — 1 account (`95f9d4d4…`), 1 zone. This is the working CF path. |
| Cloudflare via `gh-mcp` token | **Dead (resolved as split-brain)** | `list_workers` → `401 Authentication error (10000)`. The `gh-mcp` CF token is revoked/expired; `zqm-cf-mcp` is authoritative for zones/DNS/Workers/KV/R2/tunnels. `gh-mcp` CF-dependent actions (`deploy_worker`, `add_route`, tunnel status) will keep failing until the token is re-issued — do not treat those failures as Cloudflare outages. Pair the re-issue with enabling sole Super-Admin 2FA (§14.6): same incident class. |
| pgcrypto (Type A) | **Not applicable to this repo** | Zero `pgcrypto` hits in the 238-file tree; the observatory service uses SQLite + bearer-token auth. pgcrypto stays a PostGIS-handoff concern if/when production Postgres is stood up (Stage 2+); nothing to resolve now. |

### 16.4 Roadmap tracker update (Stage gates unchanged; PR #117 tracked)

| Stage | Status | Delta this cycle |
|---|---|---|
| Stage 0 — repository and direction | **Complete** | Unchanged |
| Stage 1 — documentation and standards | **In progress** | #116 merged (`d6c7097`); **PR #117** "docs: add Pinellas County local environmental sources" (7 files, +1890/-7) extends catalog/matrix/rights registries — **Product validation run `49709339674` (head `5f5c210`; 297 tests, 9 failures + 1 error) FAILED; rerun `49709897881` on `670c5b1` narrowed to exactly 4 failures** (`test_catalog_resolves…`, `test_fdep_district…`, `test_pinellas_water_quality…`, `test_swfwmd_appian…`) — the `level` cascade (b) cleared as predicted. Failure atlas, all one class (authored semantics vs validator/test expectations — the #116 pattern): (a) catalog `endpoint_status` `portal_landing_page` ×2 (sources 42 pinellas-county-access-portal, 43 pinellas-county-enterprise-gis-open-data) + `landing_page_with_embedded_map` (source 44 fdep-district-office-jurisdictions) — validator allows only `landing_page_only`/`documented_or_visible_endpoint_not_runtime_tested`/`user_supplied_candidate_not_verified`/`endpoint_runtime_tested` (`scripts/validate_authority_source_catalog.py:81-84`); map finer meaning to `landing_page_only` + `notes`. (b) rights[61] `tampa-bay-water-atlas` `jurisdiction.level` invalid at `5f5c210` — cascaded into 5 test failures + 1 error (`test_current_register…`, `test_internal_only…` ×3 grants, `test_unreviewed_blocked…`, `test_report_makes_no_collection_or_rights_claim` in `test_audit_source_metadata`); author fix `670c5b1` ("use supported jurisdiction level") is on the branch head — current value `other` **is** in the validator set (`validate_source_rights.py:172-174`), so those 6 should clear on rerun. (c) Three self-inflicted needle mismatches in the PR's own new tests: FDEP-district test asserts `"not a WMD"` in lowercased exclusions (always-fail: needle is mixed-case, haystack is `.lower()`-ed — matrix text reads "not a wmd jurisdiction boundary…"); Appian test asserts `"WUP and WCP remain in WMIS"` but matrix says "WUP and WCP remain in legacy WMIS"; Pinellas dashboard test asserts `"1991"` but the matrix text contains no 1991. Fix needles to authored text (or vice versa) — do not weaken the semantic guards. Note the PR head moved during review (`5f5c210` → `670c5b1`); re-verify exact head before any merge decision. Stale roadmap line on `main` ("Exact-head … checks for PR #116 are queued", `docs/roadmap.md:64`) — #117 edits roadmap, fold fix there. Stage 1 still **incomplete**: rights reviews blocked, research-contract implementation/evaluation unbuilt. |
| Stage 2 — first data product | **Not started** | Unchanged. `geopandas 1.1.1→1.1.2` bump still open (not in #117) — the only dependency-security item on the Stage-2 runway. |
| Stage 3 — recurring products | **Not started** | Unchanged |

Open items carried forward: issues #91/#18; SWFWMD availability caveat + mojibake fix at next registry touch (#117's registry files are the likely touch point — keep caveats in notes, do not rewrite dated `official_metadata_verified` claims); sweep polling (sole runner PID 74368, `HEALTH: OK`, SJRWMD still draining); corpus commit pending direction; stale worktree cleanup (`D:\wt-pr108`–`wt-pr116`).

### 16.5 Crypto/connection recommendations (gated, in order)

1. **PR #117:** Product validation at `670c5b1` = 4 failures (rerun `49709897881`; atlas in §16.4). Remaining known blockers: 3 invalid `endpoint_status` values + 3 needle mismatches. Wait for Product validation + Prose green on the exact head, then apply the §14.6-1 enum-normalization watch. Do not merge on an unverified head — the branch is actively moving.
2. **geopandas bump PR** (separate, small): `1.1.1→1.1.2` in `services/observatory/requirements.txt` + `requirements.lock.txt`, plus add `.github/dependabot.yml` (pip + github-actions, weekly) so alerts auto-open PRs. Awaiting CI green.
3. **Cloudflare token hygiene:** re-issue the `gh-mcp` CF token (or retire that surface in favor of `zqm-cf-mcp`) and enable Super-Admin 2FA — pair these (§14.6-4).
4. **If/when a CDN or hosted module graph appears:** adopt SRI per §16.1 (sha384+ metadata, strongest-match aware; credentialed fetches must echo a literal origin — never `*`), keep import maps inline and before any module load, and exact-pin `cryptography` before first real attestation. Not needed while CSP stays `'self'`-only.
5. **Sweep:** poll `health_check.py` only; on completion audit per-district done/failed/exhausted + distinct `doc_id`s (§15.3) before claiming coverage.

## 17. Crypto deepening, Cloudflare connection resolution, #117 convergence, new issues — 2026-12-16

### 17.1 Service transport/auth deep dive (`services/observatory/server.py`, full read)

- **Transport:** plain HTTP (`http.server.ThreadingHTTPServer`, `server.py:16,316`) with
  **no TLS termination in-repo** — by documented design: default bind `127.0.0.1`
  (`server.py:321`), README: "Keep the default loopback bind for local review… not an
  Internet-facing production gateway" (`services/observatory/README.md:89-93`). The bearer
  token therefore transits in cleartext on loopback only; any remote bind without a TLS
  terminator (reverse proxy/Tunnel) would expose it. Permit-Intelligence routes hard-require
  a loopback bind when enabled (`server.py:175-181`, fails closed otherwise) — the correct
  pattern; the general API lacks the equivalent guard when `--host` is overridden.
- **Auth check (sound):** `hmac.compare_digest(supplied.encode(), ("Bearer " + token).encode())`
  (`server.py:238`) — constant-time, no early-exit leak; token length ≥32 enforced at both
  startup (`server.py:326-327`) and `make_server` (`server.py:182-183`); `log_message` is a
  no-op (no tokens/paths logged, `server.py:188-189`); error paths scrub native-driver
  exceptions that could leak server paths (`server.py:297-299`).
- **Origin guard (defense-in-depth, not CSRF-complete):** `/api/*` rejects a mismatched or
  non-http(s) `Origin` header (`server.py:240-243`) — good, but requests with **no** `Origin`
  header pass (non-browser clients); acceptable for a loopback bearer-token service, not a
  substitute for the token. **No `Access-Control-*` headers are emitted** — the API is
  same-origin only by construction (consistent with §16.1's credentialed-CORS analysis:
  no wildcard exposure to get wrong).
- **Idempotency digest (integrity, not auth):** `Store.put` keys operations by
  `sha256(canonical([expected, document]))` (`server.py:146`) with a `BEGIN IMMEDIATE`
  transaction — replay of an operation ID with different content is rejected. Crypto use is
  integrity-only; no signing key material exists in the service.
- **Browser-side crypto:** zero `crypto.subtle`/`SubtleCrypto`/`getRandomValues` hits in
  `apps/map-explain/src` (grep across tree) — the frontend does no client-side crypto; all
  hashing is build-time (`build.mjs`, §16.2) or Python-side (`hashlib.sha256` digests for
  evidence/manifests, `observatory_contract` 64-hex validation).

**CROSS-REF-NOTE:** code — `services/observatory/server.py:175-183, 188-189, 236-243, 297-299, 321-327` · `services/observatory/README.md:89-93`.

### 17.2 Cloudflare connection resolution (authoritative path = `zqm-cf-mcp`)

All reads via `zqm-cf-mcp` (the live path per §16.3; `gh-mcp` CF token remains dead — 401/10000):

- **Zone:** `zqmlabs.com` (`00c2d16b…`, status active, Free plan), NS `erin/henrik.ns.cloudflare.com`,
  single account `95f9d4d4…` — matches §16.3.
- **Workers (4) + routes:** `chief-webhook` → `alerts.zqmlabs.com/*`; `zqm-execution-cockpit-private`
  → `cockpit.zqmlabs.com/*`; `zqm-subdomain-router` → `api.zqmlabs.com/*` (deployed from wrangler,
  compat 2026-10-19); `zqm-waitlist` → `zqmlabs.com/api/waitlist*`. All `request_limit_fail_open: false`.
- **DNS (sampled):** `api`/`analytics` CNAME → Cloudflare Tunnel (`…cfargotunnel.com`); `cockpit` A
  `192.0.2.1` proxied with comment "Private Access-controlled Worker preview; reserved non-routable
  fallback. No production origin."; `alerts` CNAME → apex; most hostnames CNAME → `*.pages.dev`;
  apex CNAME → `zqmlabs-site.pages.dev`; DMARC `p=reject` + SPF `v=spf1 -all` present and strict.
- **Evaluator's note:** the `gh-mcp` failure class (§16.3) would have hidden all of this — the
  connection is **resolved** operationally (live path inventoried above); the remediation remains
  token re-issue/retirement + Super-Admin 2FA (§16.5-3), unchanged.

### 17.3 PR #117 convergence + SWFWMD availability

- **#117 failure count by head:** `5f5c210` → 9F+1E (run `49709339674`); `670c5b1` → 4F (run
  `49709897881`); **`022f0f7` → 1F** (run `49710171156`, 297 tests): only
  `test_fdep_district_assignment_is_not_erp_or_wmd_authority` remains — line 97 asserts
  `"not a WMD"` (mixed case) against `".join(known_exclusions).lower()"`, an always-fail needle
  (matrix text: "not a wmd jurisdiction boundary…"). Author commits `138dfe5` (endpoint_status
  normalized — sources 42-49 now `landing_page_only`) and `022f0f7` (Appian/1991 needles + coverage
  field) landed during this review. One-line fix: lowercase the needle (and check the sister
  assertions for the same bug class). **Do not merge until Product validation + Prose green on the
  exact head.**
- **SWFWMD anomaly escalates:** `gis.swfwmd.state.fl.us` now fails DNS resolution entirely
  (`getaddrinfo failed`, Errno 11001; `www.swfwmd.state.fl.us` still resolves) — worse than the
  §15.2 HTTP-200 error-body state. Dated `official_metadata_verified` claims stay untouched (§15.2
  rule); re-verify before any reliance; availability caveat at next registry touch.

### 17.4 New issues #119/#120 (opened 2026-12-16T03:25Z) + roadmap

- **#119 (P0)** "verify complete signed release history before checkpoint issuance or acceptance":
  `release_history.load_entries` validates chain/hashes but not referenced attestation files;
  `verify` does existence+SHA-256; `sign_release_attestation.verify` is single-key/single-manifest;
  `create_history_checkpoint` calls `load_entries`, not the hash-aware verifier. Directly gates any
  real attestation — pairs with §16.2's "present but unused" finding. Priority: resolve before first
  signed product.
- **#120** "Implement typed external resource connectors behind source and rights registries" —
  contract at `docs/external-resource-connector-contract.md`; no arbitrary-URL fetcher, no control-plane
  bypass (mirrors §16.5-4's precondition for CDN/hosted graphs).
- **Roadmap:** Stage 0 complete; Stage 1 in progress (#117 at 1 failure; stale "#116 checks queued"
  line still on `main` `docs/roadmap.md:64`); Stage 2/3 not started; `geopandas 1.1.1→1.1.2` +
  dependabot still open. Issues #91/#18 carried.
- **Sweep:** `HEALTH: OK`, sole runner PID 74368, done 7,928 / pending 132,430 / failed 0 (SJRWMD
  draining; DB is ground truth, stdout buffered).
- **Composio:** gmail/stripe/bitbucket re-verified ACTIVE (same connected accounts; no change).

## 18. #119 verified in code, edge TLS posture, PR #118 — 2026-12-16

### 18.1 Issue #119 confirmed by direct code inspection (both directions)

Full reads of `scripts/release_history.py` (275 lines) and `scripts/create_history_checkpoint.py`:

- **`load_entries` (`release_history.py:52-105`)** validates: strict JSON (duplicate-key
  rejection), exact 5-field schema, sequence numbering, chain linkage (`previous_entry_sha256`
  = genesis `0×64` → head), entry-hash recomputation over canonical JSON, attestation filename
  safety (basename only, no separators, `:33-41`), attestation-hash format + uniqueness. It
  **never opens, stats, or hashes any referenced attestation file**.
- **The hash-aware path exists only in the CLI `verify` branch** (`release_history.py:241-264`):
  per entry it resolves the attestation inside the attestation dir, rejects symlinks/escapes,
  and compares SHA-256 bytes. It is not importable as a function — checkpoint tooling cannot
  reuse it without refactor.
- **Issuance side:** `create_history_checkpoint.create_checkpoint` calls
  `load_entries` (`:52`) and signs `sequence` + head `entry_sha256` — so a checkpoint can be
  issued over a history whose attestation files are missing, swapped, or never signed, as long
  as the JSONL chain is internally consistent.
- **Acceptance side (new):** `scripts/verify_history_checkpoint.py:162` also calls
  `load_entries` — the verifier inherits the same blind spot. The gap is symmetric:
  neither issuance nor acceptance binds the checkpoint to attestation bytes or Ed25519
  signatures. `sign_release_attestation.verify` (`:99`) remains single-attestation/
  single-key/single-manifest; there is **no integrated history-wide verification path**.
- **Sound parts to preserve:** symlink rejection on history/lock/attestation paths,
  inter-process lock with persistent sidecar fd (POSIX `flock` + Windows `msvcrt`, `:188-225`),
  atomic append via temp-file + `fsync` + `os.replace` (`:158-164`), canonical JSON
  (sorted keys, compact separators, `allow_nan=False`, trailing LF — explicitly **not**
  RFC 8785 JCS; existing signatures/hashes must not be silently migrated).

**Verdict:** #119 is accurate and correctly P0-rated. Fix shape: extract the CLI verify loop
into an importable `verify_entries(entries, attestation_dir)` and call it from both
`create_history_checkpoint` and `verify_history_checkpoint` before trusting the head hash;
optionally layer per-attestation Ed25519 verification behind a configured trust root
(#120/#118 contract). No real attestation exists yet (§16.2), so the fix can land before any
production signature — the cheap moment to close it.

### 18.2 PR #118 + edge TLS posture + #117 status

- **PR #118** "docs: audit cryptographic trust and define external resource connectors"
  (branch `docs/crypto-trust-and-external-connectors-20261216`, head `5eaa7dc`, 10 files,
  +1281/−6, mergeable, checks pending at review time): adds
  `docs/cryptographic-trust-and-transparency-review.md` + `docs/external-resource-connector-contract.md`,
  registers the modern USGS Water Data API as a blocked discovery source (branch baseline
  29 matrix / 43 catalog / 55 rights / 24 authorities), documents Sigstore Rekor + TUF as
  **candidates, not deployed**, and independently reaches the same #119 conclusion
  ("no integrated history-wide trust-key verification path"). Cross-validates §16.2/§17.4.
  Its `docs/roadmap.md` edit targets `main` — coordinate with #117's roadmap commit to avoid
  a textual collision on merge order.
- **#117:** head `5f86fa7` (author added lint/roadmap-normalization commits `b093fac`,
  `5f86fa7` after the needle fix); **all three checks pass on exact head `5f86fa7`** (Link ✓ 42s,
  markdownlint ✓ 7s, product-structure ✓ 17s — runs `49711133657`/`49711133611`), mergeable —
  the §17 merge gate is satisfied pending operator merge decision. The stale roadmap line is
  also fixed on this branch (`docs/roadmap.md:64` now records "#116 has merged…"), resolving
  the §16.4 carry-over without a separate edit.
- **Cloudflare edge TLS (zone `zqmlabs.com`, via `zqm-cf-mcp`):** `ssl: strict`
  (full-strict origin validation), `min_tls_version: 1.2`, `tls_1_3: on`,
  `always_use_https: on`, `automatic_https_rewrites: on`, HSTS
  `max-age=31536000, includeSubDomains, preload, nosniff` enabled, `ech: on`, `pq_keyex: on`,
  `ciphers: []` (Cloudflare defaults). Posture is strong; the residual `waf: off` at zone
  level (Free plan) is noted, not a finding. This closes the transport-crypto question left
  open in §17.1 for the **edge**; the loopback service (§17.1) remains HTTP-by-design.
- **Dependabot:** the same 2 high `geopandas` alerts persist (alerts #1/#2; `requirements.txt`
  + `requirements.lock.txt`). No PR, no `dependabot.yml` — unchanged from §16.5.
- **SWFWMD:** `gis.swfwmd.state.fl.us` DNS still failing (Errno 11001); `www.` resolves.
  No change from §17.3.
- **Connections:** Composio gmail/stripe/bitbucket ACTIVE (unchanged accounts); Stripe MCP
  `livemode: true`, $0; Cloudflare via `zqm-cf-mcp` live. `gh-mcp` CF token still the dead
  surface (§16.3) — retire or re-issue.
- **Sweep:** `HEALTH: OK`, sole runner PID 74368.

## 19. Merge-ready #117, moving #118, sweep progress — 2026-12-16

### 19.1 PR states (exact-head verification)

- **#117** (Pinellas, branch `docs/pinellas-local-source-inventory-20261215`): head unchanged
  `5f86fa7`; Link ✓ / markdownlint ✓ / product-structure ✓; `mergeable=true`,
  `mergeStateStatus=CLEAN`. **Merge-ready** — no further author commits, no conflicts with
  `main` (`d6c7097`). Merge decision sits with the operator.
- **#118** (crypto-trust + connectors, branch
  `docs/crypto-trust-and-external-connectors-20261216`): head moved `5eaa7dc → 0910ba6` during
  this review — author added EPA ECHO connector scoping/research commits (`9c04ae8`, `15de0a8`,
  `8156631`, `a6a8f40`) and `0910ba6` "record exact-head PR 117 validation success"
  (cross-references #117's green without depending on it). 10 files, still docs/tests/config
  only; checks **pending** on `0910ba6` (runs `49711357784`/`49711357658`); mergeable.
  **Merge order note:** #117 and #118 both edit `docs/roadmap.md` and the shared registries
  (different baseline counts: #117 → 36/50/62/26, #118 → 29/43/55/24). Whichever merges
  second will need a counts/roadmap reconciliation against the new `main` — expect a trivial
  rebase, not a semantic conflict. Recommend #117 first (CLEAN, earlier), then #118 rebased.
- **`main` unchanged:** `d6c7097` (PR #116 squash). No direct pushes since.

### 19.2 Sweep + external state

- **Sweep:** `HEALTH: OK`, sole runner PID 74368. Queue (`doc_index_queue` in
  `data/permit_history.db`): SJRWMD done 8,144 / pending 101,142; NWFWMD pending 15,599;
  SRWMD pending 15,473; **failed 0**; `document_index` 260,703 rows (up from 245,234 at §16).
  Progress since §17 poll: done 7,928 → 8,144 (+216). Stdout log lags ~17 min (buffered);
  DB is ground truth.
- **SWFWMD:** `gis.swfwmd.state.fl.us` DNS still failing (Errno 11001); `www.` resolves
  (`185.178.196.3`); control host `gis.sjrwmd.com` resolves — failure is district-host-specific,
  not local DNS. Dated claims untouched per §15.2 rule.
- **Connections:** Composio gmail/stripe/bitbucket ACTIVE (unchanged); Stripe MCP
  `livemode: true`, $0; Cloudflare via `zqm-cf-mcp` live (zone active). `gh-mcp` CF token
  still dead (§16.3) — retire-or-reissue remains open; Super-Admin 2FA still open.
- **Dependabot:** alerts #1/#2 (`geopandas`, high, both manifests) still open; no PR, no
  `dependabot.yml`. Unchanged since §16.5 — now the longest-standing open security item
  alongside #119.
- **Issues:** #119 (P0, §18.1), #120, #91, #18 — all open, no state change this cycle.

### 19.3 Roadmap reconciliation

- **Stage 0:** complete. **Stage 1:** in progress — #117 merge-ready (its roadmap edit already
  fixes the stale #116 line on-branch, §18.2); #118 pending checks; source-rights still
  `BLOCKED_PENDING_REVIEW` for the bulk of records (52/54-style gates per §16.4 — #117/#118 add
  new blocked records, they do not clear gates). **Stage 2/3:** not started; no source approved
  for collection/publication, no dated product passed the release gate.
- **Sequencing recommendation (unchanged in substance):** merge #117 → rebase+merge #118 →
  land `geopandas` bump + `dependabot.yml` → implement #119's `verify_entries` extraction →
  then Stage 1 exit review. Cloudflare token/2FA hygiene pairs with the `zqm-cf-mcp` surface.

## 20. Sequence executed: #117 + #121 merged, #119 fix on #118, sweep restarted — 2026-12-16

### 20.1 Merges landed

- **PR #117 merged** 2026-12-16T03:39:17Z, squash `b5a6547`. It was a draft despite green
  checks; marked ready, then merged at exact head `5f86fa7` (Link ✓ / markdownlint ✓ /
  product-structure ✓, `mergeState=CLEAN`).
- **PR #121 merged** 2026-12-16T03:58:35Z, squash `0e4e32f` — `geopandas` 1.1.1→1.1.2 in
  `services/observatory/requirements.txt` + `requirements.lock.txt`, plus new
  `.github/dependabot.yml` (weekly pip ×2 + github-actions; npm deferred). This closes the
  alert-without-PR gap behind Dependabot alerts #1/#2 (§16.5, §18.2). All 4 checks green on
  head `4fa7e7c`. Dependabot immediately opened its own PRs on the new config (visible in the
  run queue from 03:59Z) — the mechanism works.
- **`main` tip** is therefore `0e4e32f` (post-#117 baseline was `b5a6547`). Stage gates
  unchanged: source-rights still blocked; #117/#121 do not clear any Stage 1 gate.

### 20.2 PR #118 integration (union-merge + #119 fix), then author took over

- Merged `origin/main` (`b5a6547`) into the #118 branch in worktree `D:\wt-pr118` and resolved
  all 7 conflicts by intent: registry union by id (catalog 53, matrix 39, rights 65,
  authorities 27 — author has since extended these), `epa-echo-web-services` record taken from
  #118 (resolved `echo.epa.gov` host group), test conflict kept both the USGS-migration test
  and the Pinellas test family, `docs/development-resource-catalog.md` sections ordered
  21–23 (Pinellas/DEP/Appian) → 24–29 (crypto/connectors), roadmap counts reconciled.
  `source_count` corrected to 53. One authored wording fix: NOAA metadata record class
  "Sensor inventory" → "Sensors inventory and station notices" so the branch's own contract
  test (`assertIn "sensors"`) passes; the failure was pre-existing on the branch, before the
  merge. Validators green; suite 262 passed with the 7 pre-existing local symlink-privilege
  failures (reproduced on clean `main`).
- **Issue #119 fixed on-branch** (commit `94ba810`, preserved through every subsequent author
  push — verified ancestor at each poll): extracted the CLI-only attestation-hash check from
  `release_history.main` into importable `verify_entries(entries, attestation_dir)`, wired into
  both `create_history_checkpoint.create_checkpoint` (refuse to sign a head with missing /
  swapped / symlinked attestation bytes) and `verify_history_checkpoint.verify_checkpoint`
  (reject acceptance behind a valid chain+signature; covers `verify_and_update_state`
  high-water persistence). `load_entries` itself unchanged. Added 4 regression tests (swapped
  bytes + missing file on both sides); targeted suite 20 passed / 1 pre-existing
  symlink-privilege failure (`test_state_file_rejects_symlink`, reproduced pre-fix). Safe
  because no real attestation exists yet (§16.2) — nothing to migrate.
- **Author then took the branch over** and is still actively expanding it: NOAA CO-OPS GIS
  families, USGS connector families, FDEP MapDirect inventory, then crypto-review deepening
  (SCITT, NIST IR 8547 PQC migration, OGC EDR maturity). Commits every ~1–6 min; head moved
  `412ab4c → 6c31629 → 7ca32a8 → d85d72c → 4c5531c → a9a9b43 → 8c4a190 → 558cf9e → a0e472c`
  during this session. #119 (`94ba810`) remains an ancestor and its files are byte-intact.
  The author also merged `main` (`dcc4c69`), so #118 is current with `0e4e32f`.
- **CI is the bottleneck, not code:** the single self-hosted runner
  (`zqm-linux-zqm-observatory`, online/busy) carries the whole queue — 79–102 runs queued
  through this session, much of it Dependabot's newly-enabled PRs ×3 ecosystems, plus every
  superseded #118 head (each push spawns fresh Prose + Product runs that queue behind older
  ones). #118's exact-head checks have therefore never completed; every new push supersedes
  them. **Merge deliberately not forced** over a moving draft head with no green exact-head
  evidence — same verify-before-mutate rule that governed #116/#117. Next operator action:
  when the author stops pushing, wait for the 3 checks on the final head, race-guard
  (re-fetch head), `gh pr ready`, squash-merge, then close #119 with the `94ba810` evidence.

### 20.3 Sweep runner died and was restarted (new finding)

- At 04:22Z `health_check.py` reported `NOT RUNNING` / `HEALTH: ATTENTION`; confirmed real:
  PID 74368 gone, no `doc_index` python process, DB frozen (SJRWMD done 8,791, index
  282,729 rows). The runner had died silently — stdout is block-buffered to `logs/doc_sweep.log`
  (mtime 23:03 −0500), so the log tail (last flushed batch 500 @ remaining 101,041) did not
  show the death. No traceback from the final death is on disk; the visible
  `sqlite3.OperationalError: database is locked` traceback in the log is from the earlier
  2026-12-15 crash that the WAL + `busy_timeout=30000` hardening (`connect_history`,
  `history.py:130-131`) already addressed — `run_doc_index_batch` per-sequence commits
  (`history.py:601`) were not the failure this time. Cause of the 04:2xZ exit is undetermined
  (no Application-log Python crash event captured); treat as unexplained termination, possibly
  host/session related.
- **Restarted safely** 04:28Z after verifying zero runners (no duplicate risk):
  `PYTHONPATH=src nohup python -u -m permit_intel.doc_index_sweep >> logs/doc_sweep.log 2>&1 &`
  from `permit-intelligence/` (same launch shape as README's `PYTHONPATH=src`; `-u` so the log
  is no longer blind). New sole runner PID 69276; `HEALTH: OK` within 20 s (done 8,798);
  by 04:44Z done 9,157, index 295,981 rows. `seed_doc_queue` made the restart resume exactly
  where the queue stood (SJRWMD "queued 0 new sequences"); failed rows remain 0.
- **Residual risk:** the sweep is still a bare detached process — if it dies again, only
  polling `health_check.py` notices. A watchdog (scheduled task / service wrapper) remains the
  durable fix; not implemented this cycle. Also note the first `nohup` restart attempt in the
  log history failed with `ModuleNotFoundError: permit_intel` — always launch with
  `PYTHONPATH=src` from the `permit-intelligence` directory.
- **SWFWMD:** unchanged this cycle (`gis.swfwmd.state.fl.us` still expected down per §19.2;
  not re-probed). **Connections:** unchanged (§19.2). **Issues:** #119 now fixed on the #118
  branch pending its merge; #120, #91, #18 still open.

### 20.4 Roadmap state after this sequence

- **Stage 0:** complete. **Stage 1:** in progress — #117 and #121 merged; #118 (with the #119
  fix) pending author quiescence + exact-head CI; source-rights bulk still
  `BLOCKED_PENDING_REVIEW`; research-contract implementation/evaluation still unbuilt.
  **Stage 2/3:** not started. Next: merge #118 when stable → close #119 → Stage 1 exit review.
  Sweep continues detached until the three queued districts drain (~131k sequences remain).

## 21. Approved governance recorded (PR #134); independent review of #118/#133 — 2026-12-16

### 21.1 What exists now (verified 05:05Z)

- **PR #134** (draft, head `f2366aa`, branch
  `governance/approved-human-decisions-roadmap-2026-12-16`) already implements the
  documentation package required by the approved governance direction:
  `docs/approved-working-governance-direction.md` (the 8 decisions: independent trust-root
  governance, controlled-overlap rotation, fail-closed verification, deferred production
  provisioning, all six connector families phased, risk-tiered research autonomy,
  tiered source-backed evidence, bounded Volusia environmental brief as first deliverable)
  and `docs/human-review-and-pr-readiness.md` (checklists for #133 and #118).
  Re-verified independently this cycle: the stale "PR #117 ... remains unmerged" line is
  fixed, main vs branch inventory counts are correctly separated (main at `0e4e32f`:
  matrix 36 / catalog 50 / rights 62 / authorities 26; #118 branch: 58 / 72 / 84 / 27 —
  all confirmed by direct JSON reads), the README Stage 0 (application) vs roadmap Stage 1
  (repository) scopes are now distinguished, and the authorization boundaries are explicit.
  **Not merged** — review preparation only, per instruction.
- **PR #118** still draft at `a0e472c` (author stable since 04:53Z); 3 checks queued on the
  single self-hosted runner behind ~100 Dependabot/other runs. Issue **#119 fix `94ba810`
  is an ancestor of `a0e472c`** (verified).
- **PR #133** (draft, head `8c9bdc4`, based on current main `0e4e32f`, 75 commits):
  `scripts/verify_release_history_trust.py` (537 lines) + trusted-attester registry contract
  and schema, full-history Ed25519 verification, key validity/revocation, manifest/evidence
  integrity, no-follow reads, concurrent-change detection, anchor/attestation key separation,
  fail-closed checkpoint creation **and** acceptance. Supersedes functionally the #119
  `verify_entries` fix — notably **`94ba810` is NOT an ancestor of #133**, so if #133 lands
  first, #119's test additions need reconciliation, not blind cherry-pick.
- **Sweep:** progressing (SJRWMD done 9,670, index 319,686 rows, failed 0, WAL ok).

### 21.2 Local test evidence (isolated worktrees, exact heads)

- **PR #133** (`D:\zqm-computing\wt-pr133`): `test_verify_release_history_trust` +
  `test_create_history_checkpoint` + `test_verify_history_checkpoint` →
  **42 passed, 4 skipped, 4 failed**. One failure is the known Windows symlink-privilege
  issue (`test_state_file_rejects_symlink`, WinError 1314; reproduced on clean main
  throughout §20). The other three are **test/code error-string drift, not fail-open bugs**:
  the verifier correctly rejects, but assertions match stale substrings —
  `test_manifest_path_traversal_fails_closed` expects `"manifest_file is unsafe"` (code now
  emits `"manifest_file or attestation filename is unsafe or reserved"`);
  `test_missing_attestation_directory_fails_closed` expects `"directory cannot be opened
  safely"` (code: `"attestation/evidence directory cannot be inspected safely: ..."`);
  `test_checkpoint_ahead_of_history_fails` expects `"ahead of local history"` (code:
  `"checkpoint is ahead of fully verified local history..."`). **Consequence:** two of the
  three will also fail on Linux CI until the assertions are updated — a concrete,
  small, author-fixable blocker for #133's exact-head green.
- **PR #134** (`D:\zqm-computing\wt-gov134`): markdownlint (local cli2 0.17.2) reports
  16 errors, **all in #134's own new files** (16/16 in approved/human-review/roadmap;
  pre-existing main docs are clean under this version): MD022/MD032 in
  `human-review-and-pr-readiness.md`, MD032 in `approved-working-governance-direction.md`,
  MD012 (double blank) in `roadmap.md:96`. Fixable mechanically; the CI markdownlint action
  bundles a newer ruleset (§20), so exact-head CI may surface more (MD060/MD012 class).

### 21.3 Review disposition as of 2026-12-16 (superseded 2026-12-23)

> **Corrected 2026-12-23.** The “nothing merged” disposition is the 2026-12-16 review state. #134 was merged as `09bf660` on 2026-12-16; that merge is current. #118 and #133 remain drafts; their overlap and the 3 drifted test assertions remain open. Section 22 is the current-status authority.

- **#134:** content verified accurate against the approved decisions and live GitHub/JSON
  ground truth. Remaining before it could be proposed for merge: fix the 16 lint errors,
  wait for exact-head CI (currently queued), human sign-off. No production trust-root,
  collection, or deployment is authorized by it — its own text says so.
- **#133:** direction is right and the implementation is substantially complete
  (complete-history gate, trusted registry, separation of anchor vs attestation keys,
  no-follow/streamed evidence). Blocking items before merge-readiness: (1) fix the 3
  drifted test assertions; (2) exact-head CI green on the self-hosted runner queue;
  (3) independent security review of registry governance, validity/revocation semantics,
  and recovery/quorum (per #134's checklist — the independent trust authority is **not yet
  designated**); (4) reconcile with #118's #119 fix (`94ba810`) and its
  `release_history.py` changes — #133 modifies `release_history.py` +2/−2 and rewires both
  checkpoints, so #118 and #133 cannot both land without a deliberate reconciliation pass.
- **#118:** still queued behind CI backlog; its inventory counts (58/72/84/27) are
  internally consistent as branch data but must not be reported as main inventory (#134 now
  states this correctly). Connector/source-rights review per #134 checklist remains open;
  all 58 matrix rows remain blocked pending operation-specific review.
- **Sequencing (unchanged in substance):** fix #134 lint → merge #134 (docs governance) →
  author fixes #133 test drift → exact-head CI → independent security review →
  reconcile #118/#133 overlap → merge in dependency order → close #119 with evidence.
  Production trust-root provisioning stays deferred and separately approved.

## 22. 2026-12-23 status addendum — current status authority

This addendum supersedes the 2026-12-16 status lines in sections 14–21 for operational decisions. The historical lines remain for traceability.

- `origin/main` is `09bf660` — the merge of PR #134. Local `main` is `0e4e32f`, 1 commit behind.
- Active branch `developing/permit-intelligence` is `fdfaf47`, equal to `origin/developing/permit-intelligence` (0/0).
- 15 local heads and 59 remote heads.
- Working tree before commit: 4 modified docs (this addendum, the review report, the integrated plan, and `docs/roadmap.md`), 11 untracked paths; 1 stash (`WIP on pr-116`).
- 18 open PRs: 7 drafts, 11 clean, 3 conflicting, 0 behind.
- `config/source-rights.json`: 7 `BLOCKED_PENDING_REVIEW` entries, not the 52/54 quoted in 15.1.
- #134 is merged, not draft. The #118/#133 overlap, the 3 drifted test assertions, and the CI queue remain open; #118/#133 are still drafts.
- Stage 1 is in progress. Stage 2/3 are not started.
- Review: `docs/active-plans-review-2026-12-23.md`.

**Post-push 2026-12-23:** Pushed `9029353` to `origin/developing/permit-intelligence` and utility `d2cec95` to `origin/feature/utility-master-buildout`. `origin/main` advanced to `dafa64f` (merges #139-#141), superseding the `09bf660` ref above. This addendum is current as of that push.

**End of master summary.** This document is a living draft. Section 22 is the 2026-12-23 current-status authority; it supersedes the 2026-12-16 status lines above. Update it after Phase A remediation and before beginning Phase B SIGINT implementation.
