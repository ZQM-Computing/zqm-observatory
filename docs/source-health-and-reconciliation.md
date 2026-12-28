# Source health and freshness reconciliation

The source-health report combines previously captured Observatory metadata-only and live source-reference reports. It is an offline evaluator: it does not contact agencies, request feature records, change the source-rights register, or authorize collection or publication.

## Run

Capture inputs separately, when a metadata observation is appropriate:

```sh
python scripts/audit_source_metadata.py --output build/source-metadata-preflight.json
python scripts/live_source_reference.py --output build/live-florida-source-reference.json
python scripts/source_health_report.py --reports build/source-metadata-preflight.json build/live-florida-source-reference.json --output build/source-health.json
```

Use `--strict` to return exit code 1 when any expected source is missing, any latest observation is stale/failed/invalid/future-dated, or report counters do not reconcile. Input/configuration errors return exit code 2. A successful non-strict run means only that the report was constructed.

For a reproducible evaluation, pass a timezone-aware `--as-of 2026-12-28T12:00:00Z`. The policy in `config/source-health-policy.json` defines a default seven-day maximum age and explicit expected sources. Adjust thresholds only with a documented operational rationale; a freshness threshold is not a source update guarantee.

## Interpretation

- `CURRENT`: latest successful observation is within its configured age threshold.
- `STALE`: latest successful observation is older than its threshold.
- `SOURCE_ERROR`: the latest observation failed; an older success does not mask a newer failure.
- `SKIPPED`: source was deliberately skipped by the capture tool; this is not a healthy observation.
- `MISSING`: policy expects the source but none of the supplied reports contains it.
- `INVALID_TIMESTAMP` / `FUTURE_TIMESTAMP`: observation time cannot be trusted.
- `reconciliation.issues`: input report counters disagree with recomputed source-entry totals, or source entries are malformed.

The tool selects the latest observation per source ID across all supplied reports. If two observations have identical timestamps, the later input wins; include reports in a deliberate order when resolving that tie. Each input is identified by filename, report type, and SHA-256 of its exact bytes.

## Important limits

This is operational metadata health, not record-level completeness. It does not reconcile agency feature counts against stored records because these input tools do not collect feature records. A live aggregate count is preserved as a reference only; it is not a permit census or proof of completeness. A source may be current and still be incomplete, inaccurate, unsuitable, or legally blocked.

The report emits `rights_state: UNCHANGED_NOT_REASSESSED` and carries forward any collection gate. Unknown rights remain unknown. Publication still requires the existing source-specific rights, privacy, QA, factual review, and human approval gates. The report is local output and should be reviewed before any commit or publication.
