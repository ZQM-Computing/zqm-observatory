# Permit inventory event projection

## Purpose

The ArcGIS inventory history database remains the capture authority. This
bridge projects complete, versioned per-run snapshots into the separate
Permit Intelligence database. It does not merge the databases or replace
document-index ingestion.

## Event classes

- **agency_observation**: a record and its mapped source attributes were
  present in a captured agency response. The stored after-state and source
  URL are the evidence; this is not a claim that the source is authoritative
  beyond what it published.
- **inferred_change**: a deterministic comparison between two eligible
  captures found changed fields, a changed status, or a record not observed
  in the later capture. These events remain unverified.
- **verified_deletion**: an explicit human assertion with verifier, rationale,
  and evidence reference. The API requires a prior complete-capture absence
  event and rejects verification if the record was observed again afterward. The
  verifier value is operator-supplied metadata, not an authenticated identity;
  the current local dashboard has no reviewer authentication.

An absence event is named `not_observed_in_complete_capture`. It never
deletes the permit, changes its status, or creates a verified-deletion event.
No automatic tombstone path exists.

## Capture and identity rules

A projected run must be complete and satisfy the source-count and unique-ID
membership checks. Every current member must also contain its per-run
snapshot JSON. The comparison baseline must itself have stored snapshots;
older runs without that evidence can be projected as agency observations but
cannot produce inferred field diffs or absence events.

Permit identity is mapped from district + permit number + sequence, matching
the existing Permit Intelligence key convention. Source record identity
remains source-key + source-record ID. ArcGIS OBJECTID is only stable within
the layer lineage; agency republication may reassign it. Records without a
permit number remain in the source event ledger but are not mapped to a
canonical permit row.

The snapshot hash includes attributes and geometry. Geometry-only changes
are therefore recorded. The event ledger stores the geometry hash, not a
second copy of the full polygon; full geometry remains in the inventory
history database.

## Usage

After the inventory database and Permit Intelligence database both exist:

```bash
PYTHONPATH=permit-intelligence/src python3 scripts/project_permit_inventory.py \
  --history-db data/permit_history.db \
  --permit-db permit-intelligence/data/permit_intel.db \
  --source sjrwmd-erp-boundaries
```

Use `--run-id` to project a specific capture. Project captures in ascending
source-run ID order; the projector refuses to apply an older run after a
newer run has already been projected. Projection is idempotent by source key,
source record ID, run ID, event class, and event kind. A retry is accepted only
when the existing event payload exactly matches the newly derived payload; a
same-key/different-payload collision raises an integrity error instead of
silently preserving conflicting history. It performs no network requests and
does not start collection.

The permit detail API and dashboard expose the source event ledger. Status
changes continue to populate the existing status timeline, with a note
linking them to the agency observation event.

## Operational limits

- Cross-database projection is an explicit local command, not an automatic
  background job.
- A successful projection does not validate agency licensing or authorize
  public redistribution. Existing derived-data licensing remains undecided.
- No permit or source record is physically deleted by this workflow.
- A verified-deletion event is a human-reviewed assertion, not a database
  deletion operation.
