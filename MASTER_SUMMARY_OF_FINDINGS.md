# Master Summary of Findings — ZQM Observatory Local Clone & Architecture

**Date:** 2026-12-15  
**Repository:** https://github.com/ZQM-Computing/zqm-observatory.git  
**Local path:** d:\zqm-computing\zqm-observatory  
**Active branch:** developing/permit-intelligence (local HEAD, ahead 13, not pushed);  
**main:** 0f208fd (PR #107, merged 2026-12-15T16:53:58Z)  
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
  branch is local HEAD, ahead 12 (`359c3db`, `182e96f`, `b981dce`, `96bb7d2`,
  `e11a7f4`, `dbcfdad`, `75738fe`, `7495f36`, `73d55b6`, `7240db3`,
  `9724897`, `ca24dfe`) and not pushed.
- `main` is 0 commits behind `origin/main` and 0 ahead after the fast-forward.
- `developing/permit-intelligence` is 0 commits behind but 13 ahead of
  `origin/developing/permit-intelligence`.
- `main` and the active branch differ by PR #104's 100-file publication, PR
  #105's 42-file backfill, PR #106's 1-file regression test, PR #107's
  10-file snapshot-history update, and the 12 active-only commits; they are
  not the same line.
- No stashes exist. The working tree has 98 untracked files: 71 log-ish and
  27 non-log, plus local edits to this summary. Non-log untracked paths:
  `authorities/registry.yaml`, `config/planned-sources.yaml`,
  `config/source-rights.json.bak`, `data/permit_history.db`,
  `docs/canonical-architecture-service-contracts.md`,
  `docs/exposure-classification-2026-12-15.md`,
  `docs/florida-permit-intelligence.md`,
  `docs/integrated-milestone-implementation-plan.md`,
  `docs/product-requirements-specification.md`,
  `observatory_adapter/__init__.py`, `observatory_adapter/__main__.py`,
  `observatory_adapter/self_test.py`, `observatory_adapter/sjrwmd_arcgis.py`,
  `permit-intelligence/data/permit_history.db`,
  `permit-intelligence/src/data/permit_intel.db`,
  `permit-intelligence/src/permit_intel/doc_index_sweep.py`,
  `permit-intelligence/src/permit_intel/repair_swfwmd.py`,
  `requirements-manifest.txt`, `scripts/generate_source_registry.py`, and
  the eight `sources/inventory/*.yaml` files.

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

- Working tree: 98 untracked files (71 log-ish, 27 non-log), 1 modified
  (this summary).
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
- The other 21 non-log paths are: `authorities/registry.yaml`,
  `config/planned-sources.yaml`, `config/source-rights.json.bak`,
  `data/permit_history.db`,
  `permit-intelligence/data/permit_history.db`,
  `permit-intelligence/src/data/permit_intel.db`,
  `permit-intelligence/src/permit_intel/doc_index_sweep.py`,
  `permit-intelligence/src/permit_intel/repair_swfwmd.py`,
  `requirements-manifest.txt`, `scripts/generate_source_registry.py`,
  four `observatory_adapter/*.py` modules, and eight `sources/inventory/*.yaml` files.
  The 71 log-ish paths are `.tmp-logs/*` and `permit-intelligence/logs/*`.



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
- `main` is current at `0f208fd` (PR #107); the active branch is ahead 12 and not pushed.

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
`developing/permit-intelligence`; HEAD is local (ahead 12, not pushed; current HEAD `ca24dfe`).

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

**End of master summary.** This document should be treated as a living draft; update it after Phase A remediation and before beginning Phase B SIGINT implementation.