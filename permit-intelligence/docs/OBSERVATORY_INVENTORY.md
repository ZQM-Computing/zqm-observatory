# Observatory / Permit Intelligence — full feature inventory

**Date:** 2026-12-14, checked ~08:00–08:05 ET (13:00 UTC). Directed by Alex
2026-12-14 08:00 ET: "inventory all Observatory features and make sure it's
all live." This is an inventory and verification pass only — site publishing
is a sibling workstream; nothing here was pushed, merged, or deployed.

ZQM is Alex Zelenski's portfolio pen name, not a registered LLC or other
entity. Data licensing for district-derived products is **UNDECIDED**
(pending owner decision on the open/commercial boundary); no bulk data is
published and no license is granted by this document. Nothing here is legal
or engineering advice. Demo data is labeled demo wherever it appears.

## Headline

- **Public page live:** `https://zqmlabs.com/observatory/` returned **200,
  19,447 B** at 13:00 UTC (curl `--resolve zqmlabs.com:443:104.21.71.253`),
  descriptive page with dated per-district status and licensing-undecided
  language; `/computing/` 200 and links to it. Published 2026-12-14 ~04:13 ET
  (site PR #201, monorepo PR #423 merged `07cb50be`; bookkeeping:
  `~/workspace/goals/zqm-permit-intelligence-build/hidden_files/observatory-publish/STATUS-2026-12-14.md`).
- **Map dashboard not yet public at check time:** `/observatory/app.js`,
  `/observatory/data/summary.json`, `permits.geojson`, `districts.geojson`,
  `permit-points.geojson` all **404** at 13:00 and again 13:01 UTC. The
  sibling publish workstream was still in flight; staged files exist locally
  (see Site-map export below). This is "pending," not a failure finding.
- **Node-3 dashboard live on tailnet only:** NSSM service
  `ZQM-PermitIntelligence` Running/Automatic; on-node `GET /` 200
  (12,224 B) and `GET /api/monitor` 200 (2,179 B) at ~13:01 UTC via
  `~/workspace/split-build/n3.sh`; host key fingerprint verified
  `SHA256:v2cpQuB7pfds87qkQN2E4onmby7MbtJXeiYNb6Wcio8`. Not publicly exposed,
  by design.
- **Tests:** `PYTHONPATH=src python3 -m unittest discover -s tests` →
  **258 tests, OK** (5.9 s), run 2026-12-14 ~08:00 ET. (pytest is not
  installed; unittest is the suite runner.)
- **Local DB state** (`data/permit_intel.db`): 3 permits (SJRWMD 15570
  seq 92/97/104), 210 documents (200 live-index + 10 demo), 20 RAI items
  (all demo, all `unresolved_gap`), 20 reconciliations (all `fee_only`),
  8 entities / 13 relationships (7 uncertain), 10 evidence claims
  (all `extracted`), 15 geo features (all demo), 4 demo opportunities,
  210 change events, 1 monitor run (see Monitor cron).
- **Snapshots:** latest `2026-12-14-2` generated 2026-12-14T04:41:11Z
  (offline regeneration); baseline `2026-12-14` 04:35:01Z was the live run
  (200 index documents). Fresh as of today; no snapshot newer than
  2026-12-14 exists yet.

## Inventory

Status key: **live-public** = on zqmlabs.com now · **live-tailnet** =
Node-3 only · **local** = built + verified, not published · **draft** =
written, unpublished · **partial/blocked** = honest limit stated ·
**proposal/design** = not implemented or not enabled.

| Feature | Status | Where live | Evidence |
| --- | --- | --- | --- |
| Public Observatory page | live-public (descriptive, no map yet) | zqmlabs.com/observatory/ | 200 / 19,447 B at 13:00 UTC 2026-12-14; dated district table, demo + licensing-undecided text; publish STATUS doc (above) |
| Map dashboard (MapLibre + GeoJSON) | pending — sibling publish in flight | staged locally only | app.js + 4 data files 404 at 13:00/13:01 UTC; staged in `hidden_files/observatory-map/work/site/`; audit `observatory-map/site-audit.md` (~07:00 ET) |
| SJRWMD collector | integrated-verified, metadata-only | local + daily monitor; described publicly | `src/permit_intel/collector.py`; live-verified 2026-12-13, seq 92/97/104 = 80/23/97 rows exact vs corpus; `/apps` downloads robots-disallowed, never fetched; `data/fixtures_live/prmtdocs_15570_*.json`; `tests/test_live_parser.py` |
| SRWMD collector | integrated-verified, metadata-only | local only; described publicly | `collector_srwmd.py`, `docs/SRWMD_INTEGRATION.md`, `tests/test_srwmd.py`; `/restapi-sr/` index verified 2026-12-13 (ERP-075-255794-1); 0 permits in DB (watchlist only) |
| NWFWMD collector | integrated-verified, metadata-only | local only; described publicly | `collector_nwfwmd.py`, `docs/NWFWMD_INTEGRATION.md`, `tests/test_nwfwmd.py` (15); prmtDocs + projectDtls verified 2026-12-13 (333789-1); 0 permits in DB |
| SFWMD collector | partial — metadata only, documents login-walled | local only; described publicly | `collector_sfwmd.py`, `docs/SFWMD_INTEGRATION.md`, `tests/test_sfwmd.py`; public ArcGIS ERP metadata verified 2026-12-13 (49-116453-P, geometry verified); RegPermitting documents/RAI blocked, not circumvented; 0 permits in DB |
| SWFWMD collector | partial-blocked — built dark, fail-closed | local only, disabled | `collector_swfwmd.py`, `docs/SWFWMD_INTEGRATION.md` + `SWFWMD_COLLECTOR_RESEARCH.md`, `tests/test_swfwmd.py`; robots unverified (egress), search 403; watchlist entry `enabled: false`, skipped loudly |
| District adapter interface | built | local | `districts.py` (`make_collector`, `district_status`, `validate_entry`, `fetch_entry`), `tests/test_districts.py`; namespaced permit IDs, one interface for all five |
| Document classification + fee gate | built, heuristic | local + tailnet dashboard; described publicly | `classify.py` (538 lines); DB: fee_receipt 4 (3 live + 1 demo), rai_letter 10, plans 16, unknown 166 (title-only live rows, honestly unclassified); fee receipt can only yield `fee_only`, never substantive |
| RAI extraction | built, heuristic, demo data only so far | local + tailnet | `rai.py`; 20 items, all demo, 6 disciplines (O&M 8, wetlands 5, stormwater 4, …); `docs/RAI_TAXONOMY.md`; LLM extraction is a stub (`rai_analytics.py:837`), not implemented |
| Reconciliation | built, heuristic | local + tailnet | `rai.py` reconcile; 20 verdicts, all `fee_only`; item "resolved" only on agency/human acceptance, never heuristic alone |
| RAI aging | built | local + tailnet + staged summary | `rai_analytics.rai_aging`; age 340–453 d, median 453 d, 19/20 over 365 d (as of 2026-12-14, demo items) |
| Deadlines / overdue | built, but no data | local | `rai_analytics.deadline_report`; 0/20 items carry a deadline in DB — feature works, input absent |
| Extraction-quality report | built | local | `rai_analytics.extraction_quality_report` + markdown render; confidence = judgment band, not measured probability |
| RAI timeline view | built | tailnet dashboard permit pages | `rai_analytics.render_rai_timeline`, wired via `dashboard._phase2_fragments` |
| Document change detection | built | local + tailnet | SHA-256 fingerprinting in `db.py`/`changes.py`; 210 change events (198 new, 12 revised) in DB; status history 3 events |
| Change feed | built | local (in snapshots) | `data/observatory/change-feed.json` + `.md`, regenerated per snapshot; latest 2026-12-14-2, 0 changes vs baseline; not published publicly |
| Consultant / party graph | built, uncertainty-flagged | local + tailnet | `graph.py` + `permit_analytics.enrich_graph_from_fixtures`; 8 entities, 13 relationships, 7 uncertain (<0.7 confidence, flagged "verify", never asserted) |
| Evidence / provenance claims | built | local + tailnet | `evidence.py`; 10 claims, all `extracted` (none verified/corrected/retired yet); lifecycle + provenance on every record |
| Geo overlay (dashboard) | built, demo geometry | tailnet | `geo.py`; 15 demo features (parcel/wetland/flood_zone/watershed/land_use × 3 permits), inline SVG, no external tiles; illustrative, not surveyed |
| GeoJSON living layers | built | local (in snapshots) | `observatory.export_geojson_layers`; `data/observatory/layers/` 6 files (permits + 5 layers), regenerated 2026-12-14 04:41 UTC; demo geometry inside — not for external citation |
| STAC catalog | built, STAC-ready | local (in snapshots) | `observatory.stac_catalog`; `data/observatory/stac-catalog.json`, Catalog 1.0.0, license UNDECIDED, 0 links (no published assets to link) |
| Intel digest | built | local (in snapshots) | `observatory.intel_digest`; `data/observatory/intel-digest.md` dated 2026-12-14 with coverage + collection health |
| Snapshots + publishing pipeline | built, run live once | local | `publish.py` (1,138 lines); `cli publish --live` / `publish` (offline, stated on products); `data/observatory/snapshots/{2026-12-14,2026-12-14-2}` + `manifest.json`; baseline live 04:35Z, latest offline 04:41Z 2026-12-14 |
| Site-map export | built, staged | local staging only | `site_map.py` + `scripts/export_site_map.py`, `docs/SITE_MAP.md`, `tests/test_site_map.py`; outputs in `hidden_files/observatory-map/` (districts/permit-points/permits GeoJSON + summary.json, generated 2026-12-14T12:35Z; real GIS boundaries from `data/map_sources/`, demo polygons excluded); public copies 404 pending sibling publish |
| Watchlist | built | local config | `config/watchlist.json`: 5 entries (SJRWMD 15570 ×3 seq; SRWMD, NWFWMD, SFWMD enabled; SWFWMD disabled); sequences named explicitly, enumeration unverified |
| Sequence timeline + status signals | built | tailnet dashboard | `permit_analytics.sequence_timeline` / `status_signals` (stated-vs-inferred labeled) |
| Opportunity radar | built, demo only | tailnet dashboard home | `opportunities.py`; 4 demo rows; procurement interface is a marked stub, no live source |
| Dashboard views | built | live-tailnet (Node-3) + local | `dashboard.py` (1,348 lines): `/` search + monitor-health banner, `/permit/<id>` timeline/documents/RAI/graph/geo/claims; empty-DB safe; no auth (single-user) |
| Dashboard APIs | built | live-tailnet | `GET /api/permits?q=`, `/api/permit/<id>`, `/api/monitor` (200 verified on Node-3 today) |
| Report export | built | live-tailnet | `/permit/<id>/report?fmt=md\|html\|json` + `cli report`; every RAI item cites source; demo banner; monitor health included |
| Node-3 NSSM dashboard service | live, tailnet-only by design | tailnet IP:8765 | Service `ZQM-PermitIntelligence` Running/Automatic, restart-tested 2026-12-14 03:12 ET; re-verified today (`/` + `/api/monitor` 200); `hidden_files/nssm-service-2026-12-14.md`; caveat: Python path is an actions-runner tool cache — stable-Python repoint still pending |
| Daily 08:15 ET monitor cron | enabled, first scheduled run today 08:15 ET | local (VM cron) | `~/workspace/goals/zqm-permit-intelligence-build/crons/daily/permit-intelligence-sjrwmd-monitor__daily@08:15:00.md`: enabled, daily 08:15 America/New_York, runs `monitor --live --permit-no 15570 --sequences 92,97,104`, quiet on no-change, reports changes/TSR/failure. Last evidence: DB holds 1 monitor run (ok, 200 docs) — the 2026-12-13 live verification replayed offline during the 2026-12-14 reseed; no cron-run receipt yet because 08:15 ET had not occurred at check time |
| Scheduling design (publish + digest cadence) | design only, not enabled | draft | `docs/SCHEDULING_DESIGN.md`; proposes amending the 08:15 monitor-only cron to also publish — Alex's call, not done |
| CIO pipeline registration | proposal only, not registered | draft | `docs/CIO_PIPELINE_PROPOSAL.md` + `docs/cio-pipeline-permit-monitor.json` ("PROPOSAL ONLY - not registered with the CIO"); no officer repo touched |
| Dataset README + metadata | pre-release, unpublished | draft | `docs/DATASET_README.md` + `docs/dataset-metadata.json`; status "pre-release, not published", license UNDECIDED |
| Observatory drafts (data-sources / methods / roadmap) | approval-ready drafts, unpublished | draft | `docs/observatory-drafts/{data-sources-entry,methods-note,roadmap-entry}.md`, each headed NOT PUBLISHED pending Alex's approval; public page carries the same substance in summary form |
| Pilot one-pager | draft, not sent | internal | `docs/PILOT_ONE_PAGER.md`; pricing ($149–299/mo hypothesis) unvalidated, no pilot offer live, nothing sent |
| Architecture / taxonomy / integration docs | built (documentation) | local | `docs/ARCHITECTURE.md`, `RAI_TAXONOMY.md`, per-district `*_INTEGRATION.md`, `OBSERVATORY.md`, `SITE_MAP.md`, `CONTRACT.md` |
| CLI | built | local | `init, seed, ingest, monitor, serve, report, analyze, publish, export-observatory` (`cli.py`); Python 3.12 stdlib only |
| Test suite | green | local | 258 tests OK, 2026-12-14 (19 test files incl. per-district, publish, dashboard, site-map, audit-fix suites) |

## Internal-only by design (not gaps)

- **Node-3 dashboard + APIs + report export** — tailnet bind only
  (tailnet IP:8765), no auth; exposing it publicly would need an
  auth/tenancy design first (`docs/ARCHITECTURE.md`). Commercial layer.
- **Snapshots, change feed, STAC catalog, GeoJSON layers, intel digest** —
  generated locally, license UNDECIDED; publishing bulk data waits on the
  licensing decision. The public page states no bulk data is published.
- **Watchlist, monitor cron, DB** — operational internals; monitor health
  surfaces in the dashboard/digest, not publicly.
- **Pilot one-pager, CIO proposal, scheduling design, dataset README,
  observatory drafts** — drafts/proposals awaiting Alex's approval or a
  decision; deliberately unsent/unregistered/unpublished.
- **Demo seed data** (10 documents, 20 RAI items, 15 geo features,
  4 opportunities) — labeled demo everywhere; never citable externally.

## Gaps / blockers — Alex's one action each

1. **Map dashboard not public yet** (assets 404 at 08:00 ET) — sibling
   workstream in flight. *Action: none — wait for its publish report, then
   re-verify the four data URLs.*
2. **Licensing undecided** — blocks publishing snapshots/STAC/layers/dataset
   as open data. *Action: decide open (e.g. CC BY 4.0) vs commercial
   boundary, or explicitly defer.*
3. **SWFWMD dark** — robots unverified from this egress; search 403.
   *Action: approve an in-hours check from Node-3 egress (or accept dark).*
4. **SFWMD documents login-walled** — metadata only, no RAI surface.
   *Action: decide whether to pursue a permitted path (account/records
   request) or accept metadata-only.*
5. **Full-text extraction has no live document source** — SJRWMD/SRWMD/NWFWMD
   downloads are robots-disallowed; RAI extraction runs on demo/fixture text.
   *Action: decide on agency permission / records delivery / customer-supplied
   files as the full-text source.*
6. **Only SJRWMD permits in DB** — SRWMD/NWFWMD/SFWMD are watchlist-only
   (0 rows); publish/monitor breadth is unproven beyond SJRWMD.
   *Action: approve a `publish --live` run to populate all enabled districts.*
7. **Monitor cron unproven** — enabled, but no scheduled-run receipt yet
   (first run 2026-12-14 08:15 ET); it also monitors only, does not publish.
   *Action: confirm after 08:15 whether it ran; decide on the scheduling-design
   amendment (monitor → monitor+publish).*
8. **Node-3 Python path fragility** — service runs from an actions-runner
   tool cache; a prune breaks it. *Action: approve the stable-Python repoint
   (one `nssm set` + restart).*
9. **No RAI deadlines in data** (0/20) and **no verified claims** (10/10
   `extracted`) — deadline/overdue and verification features have no live
   input yet. *Action: none until a real (non-demo) permit file is ingested;
   then a human verification pass.*
10. **Pilot not offered** — one-pager drafted, pricing unvalidated, outreach
    not started. *Action: approve exact text + first recipient, or defer
    until licensing is decided.*
11. **CIO registration not done** — proposal + spec JSON ready.
    *Action: approve registering the pipeline with the CIO (officer-repo
    change via branch → PR → merge).*
12. **Observatory drafts unpublished** — data-sources/methods/roadmap entries
    await approval. *Action: approve, edit, or hold.*

## Verification log (this pass, 2026-12-14 ~08:00 ET)

- `curl --resolve zqmlabs.com:443:104.21.71.253`: `/observatory/` 200
  19,447 B; `/computing/` 200; `/observatory/app.js` and
  `/observatory/data/{summary.json,permits.geojson,districts.geojson,permit-points.geojson}`
  404 — checked twice (13:00 and 13:01 UTC), publish still in flight.
- Node-3 via `n3.sh` (fingerprint match): service Running/Automatic,
  `/` 200 (12,224 B), `/api/monitor` 200 (2,179 B).
- Test suite: 258 tests OK.
- DB counts, snapshot manifest (latest `2026-12-14-2`, 04:41:11Z), watchlist,
  and cron definition read directly from disk.
