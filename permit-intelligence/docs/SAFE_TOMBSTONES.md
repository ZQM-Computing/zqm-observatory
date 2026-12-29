# Safe permit inventory tombstones

**Status:** implemented on `feat/permit-safe-tombstone-reconciliation`; tests are added but have not been executed.

## Safety contract

A source record is never physically deleted from `inventory_records`. A tombstone is an append-only lifecycle event that marks the record as absent from the currently observed source inventory. Historical inventory versions remain intact.

A tombstone is emitted only after the record is absent from at least two consecutive, independently completed full scans of the same source. A record that reappears in a later verified complete scan receives an append-only `restored` event. A complete scan that sees the record resets any pending absence streak.

## What qualifies as a complete scan

The backfill now requires all of the following:

1. A valid non-negative source count is returned before pagination.
2. Every requested page returns exactly the expected number of features for its offset and page size. An empty or short page before the expected end is an error, not end-of-data.
3. Every feature has a source record ID.
4. Source record IDs are unique within the scan. Duplicate IDs fail the scan.
5. The scan's offset, feature count, and persisted unique-ID membership all equal the initial source count.
6. A second count query at the end equals the initial count.

A changed end count produces an `incomplete` run. Short pages, duplicate IDs, missing IDs, and request errors produce a failed run. Partial, failed, incomplete, and interrupted runs cannot be used for reconciliation.

Run membership is persisted in `backfill_run_records`, so a resumed scan can continue from its last committed page without losing its evidence set. A changed source count or source-scope fingerprint invalidates the prior checkpoint and starts a fresh run rather than resuming against a different expected universe. An end-of-scan count mismatch is not resumable: a later run must fetch the source again from offset zero. The fingerprint covers the source key, district, layer URL, query predicate, record-ID mapping, and stable ordering field. A changed scope also resets an existing absence streak; records are never compared across unlike source universes.

## Reconciliation model

- `inventory_record_missing_observations` stores a mutable count of consecutive completed-scan absences.
- `inventory_record_lifecycle_events` stores immutable `tombstoned` and `restored` events.
- Reconciliation runs automatically after a scan is marked complete.
- Reconciliation is limited to the most recent source run, preventing out-of-order replay; a repeated call for that same run is idempotent.
- A partial or unverified run is rejected by the reconciliation API.
- `active_inventory_records(conn, source_key)` returns rows whose latest lifecycle event is not `tombstoned`.
- `record_lifecycle(conn, source_key, source_record_id)` returns the append-only lifecycle history.

The default threshold is two consecutive complete scans. The API refuses thresholds below two. Tombstoning is soft-state only; the original inventory row, geometry, attributes, and immutable version snapshots remain available for audit.

## Important limitations

A source API generally does not provide a transactionally consistent snapshot across multiple paginated requests. Exact counts, ordered pagination, unique IDs, and a second count reduce risk but cannot prove that the source did not change and change back during a scan. Requiring two consecutive complete absences further reduces false positives. A later reappearance restores the record without erasing the tombstone event.

A tombstone means **not present in the source inventory during repeated verified scans**. It does not establish permit termination, revocation, expiration, or any agency legal conclusion. Source-specific scope, filters, layer identity, and query semantics must remain stable; a changed count or scan scope must not be treated as comparable evidence.

No document-index tombstones, cross-agency identity resolution, physical record deletion, publication, live collection, or deployment are included.

## Verification

From `permit-intelligence/`:

```bash
PYTHONPATH=src python3 -m unittest tests.test_history -v
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Tests added for short pages, malformed feature payloads, duplicate source IDs, failed-page rollback and counter restoration on resume, changing source counts, source-scope changes, out-of-order replay rejection, partial-scan rejection, two-scan tombstone confirmation, restoration after reappearance, and atomic rollback of a partially failed document-index sequence. Tests and CI have not been run as part of this change.
