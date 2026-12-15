# Reference modes: live direct vs local copy

Date: 2026-12-15
Status: implemented on `developing/permit-intelligence` (local commit, not pushed)

## Problem

The store previously treated a document row as "source_url plus text" and
had no way to distinguish:

1. a live reference to a source (metadata only; no specific local copy), from
2. a specific local copy of a document (text or a local path), even when a
   source URL is also recorded, from
3. an unresolved record with neither locator nor content.

That matters for "live reference" as defined here: a live reference is
direct from source, without a specific local copy. Reporting a local copy
as live, or an unresolved record as live, would make provenance claims
false.

## Semantics

`documents.reference_mode` is a truth claim, not a storage hint:

- `live_direct` — a live reference to the source. Requires
  `source_url` or `source_document_id`, and **no** `text` or `local_path`.
  The row stores metadata and a SHA-256 fingerprint of canonical metadata.
  It is not a claim that the full body is available locally, and not a
  claim that the document does not exist.
- `local_copy` — a specific local copy exists. Requires `text` or
  `local_path`, even when a source URL is also present. A fetched-and-saved
  document is a local copy.
- `unknown` — neither a source locator nor local content is recorded. It is
  counted separately and never silently treated as live.

Inference rules in `add_document`:

1. `local_path` or non-empty `text` wins -> `local_copy`.
2. Otherwise `source_url` or non-empty `source_document_id` -> `live_direct`.
3. Otherwise `unknown`.

An explicit `reference_mode` must be one of the three and must be supported
by the stored evidence. A live claim without a locator, or a local-copy
claim without content/path, raises `ValueError` before insert.

## Schema and migration

`documents` gains `source_document_id TEXT` and
`reference_mode TEXT NOT NULL DEFAULT 'unknown'`.

`init_db` -> `_migrate_documents` adds any missing columns and backfills
each row from the same rules:

- `local_path`/text non-empty -> `local_copy`
- else `source_url`/`source_document_id` non-empty -> `live_direct`
- else `unknown`

The backfill only changes rows currently `unknown`; explicit values are
preserved. `document_columns()` introspects the table so readers and reports
work on older databases that lack the new columns.

## Fingerprints

Content-only rows hash text (or local file bytes when loaded). Metadata-only
live rows hash canonical metadata (`title`, `doc_type`, `source_url`,
`source_document_id`, `published_at`) so two distinct source records cannot
share the empty-content hash. `retrieved_at` is not part of the metadata
fingerprint, so re-fetching the same live record is idempotent.

## Reporting

- `provenance()` now returns `document_count`, per-mode counts
  (`live_direct_document_count`, `local_copy_document_count`,
  `unknown_reference_document_count`), and the existing `documents_*`
  aliases.
- `geo.permit_provenance()` includes the same per-mode counts; on databases
  without the column it reports zeros for the split while retaining total
  and demo/live counts.
- `publish._inventory()` exposes `documents_live_direct`,
  `documents_local_copy`, and `documents_reference_unknown`.
- `reports.report_data()` selects only columns that exist on the database,
  adds `text_chars`, and renders a `Reference` column with labels such as
  `live (source record ABC123)`, `local copy (content or local path)`, and
  `reference not classified`.
- `dashboard` exposes the per-mode counts in list/detail payloads, a
  per-permit document breakdown, and a `Reference` column in the document
  table.

`reference_health()` returns per-mode totals, document total, and anomalies
for a `live_direct` row with no locator or a `local_copy` row with no
content/path. It does not mutate data.

## Tests

`tests/test_reference_modes.py` covers:

- metadata-only live fingerprints and per-mode provenance counts;
- local copy winning when content and source coexist;
- unknown never guessed as live;
- inconsistent explicit mode rejection;
- report/dashboard exposure of the three states;
- migration of a minimal legacy schema and backfill;
- legacy-schema compatibility for `publish._inventory()` and
  `geo.permit_provenance()`.

Full suite: 279 tests, 4.0 s, OK.

## Limits

- This change does not fetch any source, activate an adapter, or claim
  collection coverage. It makes the reference model explicit and verifiable.
- A `live_direct` row still depends on source access and rights; those
  checks remain outside the database and must be recorded by the collector.
- A local copy can still be stale or incomplete; mode says a copy exists,
  not that it is current or complete. Freshness remains in
  `retrieved_at`/`published_at` and monitor runs.
- `reference_health()` is a consistency check, not a rights or source-
  availability check.