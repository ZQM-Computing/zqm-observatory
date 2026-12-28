# Permit inventory snapshot reconciliation

## Purpose

The inventory backfill already stores normalized current-state records and updates them by (district, source_key, source_record_id). That stable source-scoped identity remains authoritative for an ArcGIS inventory row. Permit numbers and sequences are useful attributes, not guaranteed unique record keys.

This change adds per-run membership evidence to backfill_run_records. Each captured feature contributes its source record ID and canonical attribute SHA-256 to the run. Membership survives page-level commits and therefore resumes with the existing backfill checkpoint.

## Eligibility and comparison

A run is eligible for comparison only when all of these are true:

- The run status is complete.
- records_seen equals the source count captured for that run.
- Unique run membership equals that same count.

Partial, failed, count-mismatched, and pre-upgrade runs without membership are ineligible. The reconciliation function compares an eligible run with the immediately preceding eligible complete run for that source. It reports new source record IDs, previously observed IDs not present in the new capture, and IDs whose canonical source attributes changed.

The CLI opens the database in read-only mode:

```bash
PYTHONPATH=permit-intelligence/src python3 scripts/reconcile_permit_inventory.py \\
  --db data/permit_history.db --source <source-key>
```

Use --run-id to inspect a particular run.

## Deletion and completeness safeguards

An ID absent from a later capture is unobserved, not deleted. No tombstone is written, no record is removed, and no public status is changed. ArcGIS count queries and paginated feature reads are not an atomic transaction; source edits during pagination can create apparent additions or absences. A count-complete capture is therefore a prerequisite for comparison, not proof that the source was immutable during collection.

The first eligible run has no comparison baseline. Older runs created before membership tracking are not retroactively treated as complete snapshots. No live source request, record collection, CI run, or test execution is part of this offline reconciliation feature.
