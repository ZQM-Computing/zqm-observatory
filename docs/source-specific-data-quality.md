# Source-specific data quality assessment

**Status:** offline screening tool and profile contract. No real-source record capture, source validation, rights approval, or publication authorization is included.

## Why this layer exists

Generic product QA checks whether an output is structurally usable. Source-specific QA checks whether a local snapshot conforms to the semantics and constraints of one source and one native record class. Those are different questions.

The assessor accepts a local GeoJSON FeatureCollection and a reviewed profile. It does not call an API, inspect credentials, modify the input, infer source identities, or decide whether records are legally or scientifically correct.

## Checks

| Dimension | Assessment |
|---|---|
| Schema drift | Missing required/expected properties; unexpected property names when the profile disallows them |
| Identifiers | Missing/blank authoritative ID values and duplicate ID values |
| Geometry | GeoJSON geometry type, coordinate structure, finite CRS84 coordinate values/ranges, minimum line/ring sizes, polygon ring closure |
| Geography | Coordinates outside an explicitly declared CRS84 bounding box |
| Temporal | Invalid dates, values outside configured minimum/maximum, and gaps between observed distinct dates above a configured threshold |
| Coded values | Values outside explicit source-specific domains |
| Missingness | Null/blank value counts by property |
| Provenance | SHA-256 of the exact input bytes, profile/source/record-class identifiers, generation timestamp |

The report is deterministic for the same input, profile, and explicit as_of time at the Python API level. The CLI records the current UTC generation time.

## Run locally

```sh
python scripts/assess_source_data_quality.py \
  --input path/to/authorized-snapshot.geojson \
  --profile path/to/reviewed-profile.json \
  --output build/source-data-quality/report.json
```

The example profile is intentionally a blank template. Do not fill it with assumed field names, geometry types, domains, extents, or date rules. A profile must cite its source metadata and be reviewed against the exact source-native record class.

## Profile rules

- source_id must be an exact identifier from the source inventory; no fuzzy matching.
- identifier_fields is either empty (identity not yet established) or contains exactly one authoritative field. Do not substitute display names or transient object IDs without evidence.
- expected_properties should represent a reviewed source schema version. Set allow_unexpected_properties=false only when schema drift is intended to fail the assessment.
- allowed_geometry_types must be confirmed from the source layer, not inferred from a display name.
- geographic_extent is an optional CRS84 bounding box. It is a coarse screen, not a jurisdiction polygon or point-in-polygon test.
- temporal.field must identify a source-native date/time field with documented semantics. Do not mix created, effective, issued, received, closed, or last-edited dates.
- max_gap_days is a screening threshold over distinct observed dates. It is not a claim that a record is missing or that the source should publish daily.
- allowed_values must preserve source-native codes and case. Do not normalize lifecycle states or merge program vocabularies without a separate mapping and lineage record.

## Geometry and scientific limits

The standard-library geometry checks do not implement OGC topology validation. They do not detect polygon self-intersection, invalid hole relationships, slivers, overlaps, positional error, network breaks, route connectivity, or metric area/length error. Use an independently reviewed GIS engine and CRS-aware workflow for those checks; preserve its version, parameters, CRS, and output lineage.

GeoJSON coordinates are interpreted as OGC:CRS84 longitude/latitude under RFC 7946. The tool does not reproject data and does not verify that a producer has actually honored the GeoJSON coordinate contract. Extent checks use a bounding box only and do not handle antimeridian-crossing extents.

Temporal gaps are reported only when configured. The tool does not impute dates, infer cadence, infer missing records, or compare different source versions.

## Current Observatory source readiness

The Florida environmental evidence matrix is explicitly a research inventory; collection and publication are disabled, rights remain blocked, and record-level capture is not authorized by this feature. In particular:

- DEP ERP child layers are distinct record classes with known exclusions; do not combine applications, issued permits, historic permits, inspections, compliance/enforcement, easement events, and delegation boundaries into one QA profile.
- The issued ERP layer's documented exclusions must remain visible in the profile and resulting coverage interpretation.
- Historic ERP multipoint geometry and inspection workflow status require separate semantic treatment.
- Layer-specific native identifiers, field types/domains, geometry, CRS, temporal semantics, and geographic scope must be reviewed before a production-quality profile can be authored.
- No profile is supplied for a live DEP layer because the repository's current source-rights register blocks operations and the matrix does not yet contain verified record-level schemas.

A passing assessment means only that the supplied snapshot passed the configured screening rules. It does not establish source completeness, a complete permit universe, factual accuracy, positional accuracy, legal status, source rights, privacy safety, or publication eligibility.

## Verification

Validate a completed profile without loading a snapshot, then run focused tests:

```sh
python scripts/assess_source_data_quality.py --profile config/source-data-quality-profile.example.json --validate-profile-only
python -m unittest tests.test_source_data_quality -v
```

The blank example template is intentionally not semantically valid until its source-specific geometry rules are reviewed and filled. The profile validator checks semantic constraints; the JSON Schema is a separate machine-readable contract and still requires a JSON Schema validator for full schema validation.

No live-source request is made by the tests. They use synthetic in-memory GeoJSON fixtures.
