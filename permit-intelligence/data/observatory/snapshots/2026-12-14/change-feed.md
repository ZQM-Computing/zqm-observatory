# Observatory Change Feed - Permit Intelligence - 2026-12-14

- License: UNDECIDED (UNDECIDED - pending owner decision on the open/commercial boundary; do not redistribute as open data)
- Source: Florida WMD public permit-metadata surfaces (per-district adapters; public agency records; document downloads not fetched where robots disallows) plus records already in the local database
- Retrieval dates (records in database): 2026-12-14
- Generated: 2026-12-14T04:59:41+00:00
- Snapshot: 2026-12-14 (date 2026-12-14, revision 1; snapshot directories are versioned and never overwritten)
- Method: permit_intel heuristic extraction over public agency records; confidence labeled per record; human verification required before operational use; snapshot diff of document SHA-256 fingerprint and RAI-item status inventories against the previous snapshot
- Collection: ok - live WMD permit-metadata collection (robots-checked, rate-limited, per-district adapters): 4 ok, 0 partial, 0 failed, 1 skipped-disabled of 5 watchlist entries
- Demo: demo-labeled records are present in this snapshot (10 demo / 223 live documents; labels derived from document provenance counts) and demo records must not be cited as live monitoring.

## Baseline snapshot

This is the first snapshot: there is no previous valid snapshot to diff against, so nothing is reported as new or changed. The document-fingerprint and RAI-status inventories in snapshot.json are the baseline for the next snapshot.

- Permits: 6 (0 demo-only, 5 live-only, 1 mixed demo+live)
- Documents: 233 (10 demo, 223 live)
- RAI items: 20 {'unresolved_gap': 20}
