# Source coverage profile

**Status:** offline assessment contract; not a source connector, collection authorization, or completeness assertion.  
**Schema:** `schemas/source-coverage-profile.schema.json`  
**Example:** `config/source-coverage-profile.example.json`

## Purpose

A source being documented, reachable, fresh, or successfully paginated does not establish that Observatory contains the complete in-scope record universe. The profile makes the denominator, scope, capture state, data-quality observations, and remaining limitations explicit before any coverage percentage is shown.

This complements (rather than replaces) the source matrix, source-health report, capture-run ledger, and inventory reconciliation:

- The Florida environmental evidence matrix describes source scope, known exclusions, rights, and validation status.
- Source-health reporting evaluates operational freshness and metadata-report reconciliation.
- Capture-run reconciliation accounts for records observed in a particular source capture.
- This profile assesses whether a defensible denominator exists and whether the observed records are comparable to it.

## Required dimensions

1. **Scope:** authority, source, record class, geography, and date period. Keep source-native record classes separate; do not combine applications, permits, inspections, enforcement, and easements into one count.
2. **Expected universe:** define exactly what qualifies. Record denominator provenance, method, observation date, and comparability. A service-reported count is not automatically a universe denominator.
3. **Observation:** reference the capture run and preserve complete/incomplete/failed/stale/inaccessible/out-of-scope/not-attempted state. Counts must be derived from verified capture lineage, not a user-entered dashboard total.
4. **Quality:** record schema conformance, duplicates, rejected records, and named checks. Unique records—not raw rows—are the numerator.
5. **Coverage:** report a percentage only when the denominator is measured and comparable and the capture is complete. Reconcile the percentage to unique records / denominator. Otherwise the percentage must be null.

## State semantics

| State | Meaning |
|---|---|
| `complete` | A complete, comparable capture matches the measured denominator; it is not a claim that the agency's own universe is legally exhaustive. |
| `incomplete` | A measurable gap remains within the defined scope, or a complete capture has fewer unique records than the denominator. |
| `unknown` | No defensible denominator or comparable observation exists. |
| `stale` | The latest observation exceeds the applicable freshness policy. |
| `inaccessible` | The source could not be assessed under current access/rights conditions. |
| `out_of_scope` | The source or record class is explicitly outside the declared assessment scope. |
| `not_applicable` | Coverage is not meaningful for this profile. |

A failed, incomplete, or unattempted capture cannot be reported as complete and cannot emit a coverage percentage. An inaccessible source is not an empty source. A skipped source is not healthy. A source's published record count is only a valid denominator if the query filters, time window, geography, record class, and counting semantics match the captured numerator.

## Interpretation and safeguards

- Never infer a statewide or program-wide universe from a partial layer, a portal's advertised coverage, a map extent, a sample, or a source catalog.
- Preserve exclusions and scope boundaries even when they make a percentage unattractive.
- Separate source unavailability from absence of records.
- Keep the denominator's authority, query, filters, timestamp, and method in lineage.
- Do not compare counts across different layer versions or source scopes without an explicit compatibility assessment.
- Keep unknowns as null/unknown; do not replace them with zero.
- A 100% match to a measured source denominator means only that the capture matches that denominator. It does not prove the denominator itself is complete.
- Schema validation is not factual validation, positional validation, or legal interpretation.
- This contract performs no network requests and does not change source rights, collection policy, publication permissions, or production behavior.

## Validation

Run the semantic validator with the repository's Python environment:

```sh
python scripts/validate_source_coverage_profile.py
python -m unittest tests.test_source_coverage_profile
```

The validator checks cross-field consistency that JSON Schema alone cannot express. It is intentionally dependency-free. JSON Schema validation remains a separate check and is not claimed by the semantic validator.
