# Permit inventory record version history

**Status:** implemented across `feat/permit-inventory-version-history` and its stacked follow-up; local test execution and CI remain pending.

## Scope

The history database's `inventory_records` table remains the current-state projection used by existing inventory queries. The new `inventory_record_versions` table stores immutable snapshots for each distinct observed source-record state.

A record is identified by the existing source-scoped key:

`(district, source_key, source_record_id)`

This key identifies one source feature, not a permit-wide case. Permit number and sequence remain attributes and may be absent, corrected, or reused by an agency.

## Version rules

1. First observation creates current row version 1.
2. Re-observing an identical source-state hash updates only `last_seen`; it does not create a version.
3. A changed source-state hash appends the next sequential version before updating the current-state row.
4. Snapshots preserve the source attributes, source URL, normalized fields, full geometry, vertex count, and bounding box as observed.
5. Version rows are append-only and SQLite triggers reject UPDATE and DELETE statements.
6. A version's `captured_at` is the collector's retrieval timestamp, not an agency-authored effective date.
7. Versions observed during a paginated inventory backfill store the exact `backfill_runs.id` in nullable `capture_run_id`, with a foreign key to the run. This links a source-state snapshot to the scan that observed it; it does not claim the source state became effective at that time.
8. Baseline versions created while migrating pre-existing inventory rows have `capture_run_id = NULL`: the migration cannot infer which historical scan produced the already-stored current row. Direct/manual `upsert_record` calls without a run context are likewise unlinked.
9. Capture-run rows referenced by immutable versions must be retained. The foreign key uses `ON DELETE RESTRICT`; deleting a referenced run would destroy provenance and is intentionally rejected.
10. The legacy `attr_hash` column now fingerprints the canonical pair of source attributes and geometry. Geometry-only changes therefore create a new version. The column name is retained for compatibility; semantically it is a full source-state hash.

## Migration behavior

On opening the history database, existing inventory rows without version records receive one baseline version using their current values and `first_seen` as the baseline timestamp. This preserves the current state and explicitly does not claim to reconstruct earlier versions that were overwritten before this migration.

The migration is idempotent: records that already have version rows are not backfilled again. It adds the nullable `capture_run_id` foreign-key column to existing version tables without fabricating lineage for historical rows. It also recomputes the new combined source-state fingerprint for legacy current rows before the baseline is written, preventing a false revision event on the first subsequent scan.

## Query API

`record_versions(conn, district, source_key, source_record_id) -> list[dict]`

Returns ordered version metadata and `snapshot_json`. Unknown source-record identities return an empty list.

## Explicit non-goals

- No tombstones or deletion inference. Absence from a partial, failed, filtered, or differently scoped scan is not evidence of deletion.
- No cross-agency permit/case identity resolution.
- No document-index versioning in this change; the document index currently maintains its own latest-observed metadata.
- No real-source collection, source-rights changes, publication, or production deployment.
- No rewriting of historical rows to manufacture effective dates.

## Required verification

Run from `permit-intelligence/`:

```bash
PYTHONPATH=src python3 -m unittest tests.test_history -v
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Acceptance tests cover first-version creation, no-op repeat observations, changed-state append, preservation of the prior snapshot, baseline migration for pre-existing rows, adding the nullable foreign-key column to a legacy version table, rejection of invalid capture-run references, and retention of referenced run rows. The repository's full suite must pass before merge.
