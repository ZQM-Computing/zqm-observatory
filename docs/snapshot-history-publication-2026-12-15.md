# Snapshot history publication scope

Date: 2026-12-15
Owner: ZQM Computing / ZQM Labs
Decision: snapshots are not for public consumption, but may be made
available for documenting the history of development of the platform.

## Decision

The 2026-12-14 permit-intelligence snapshot package, and future snapshots in
the same history series, are not for public consumption. They may be made
available for documenting the history of development of the platform.

## What is allowed

- Publish the snapshot package, manifest, and this note in the repository
  with a clear historical label.
- Use the snapshot to explain how the platform collected, changed, or failed
  to collect records on 2026-12-14.
- Cite the snapshot date, source endpoints, counts, and limitations.
- Include the development-history context needed to interpret the record.

## What is not allowed

- Use the snapshot as current permitting data or as proof of current
  operational completeness.
- Present snapshot records as live or as a current mirror of a permitting
  system.
- Redistribute the snapshot or its components as open data.
- Use the snapshot for product claims, marketing, or operational decisions
  without a separate rights review.
- Remove the historical label or present the snapshot as a general public
  dataset.

## Scope and provenance

- Snapshot: 2026-12-14, revision 1, baseline.
- 6 permits (0 demo-only, 5 live-only, 1 mixed); 233 documents (10 demo,
  223 live); 20 RAI items (all demo); 15 geometry features; zero change
  counts.
- Sources: Florida WMD public permit-metadata surfaces (SFWMD, SJRWMD,
  SRWMD, NWFWMD) plus records already in the local database; document
  downloads were not fetched where robots disallows.
- The snapshot contains demo and live records; the historical label does
  not change per-record provenance.

## Attribution

ZQM Computing / ZQM Labs. Snapshot date 2026-12-14. Source manifest:
`permit-intelligence/data/observatory/snapshots/manifest.json`.

## Register entry

`config/source-rights.json`: `zqm-observatory-snapshot-history`,
`APPROVED_WITH_CONDITIONS`, documentation-only. The register's
`permitted_uses` reflect the narrow documentation display; raw and derived
redistribution remain false.

## Recheck

Re-review if the snapshot version, source, intended use, publication scope,
or downstream product changes. Do not treat this note as a license to
redistribute.
