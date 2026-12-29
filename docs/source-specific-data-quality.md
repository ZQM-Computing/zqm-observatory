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

## Metadata-only DEP profile inventory

The following metadata-only profiles are now present under `config/source-data-quality/`. They are **not approved for record-level use**; all linked source-rights records remain `BLOCKED_PENDING_REVIEW`.

| Source record class | Profile | Geometry | Temporal field | Identifier claim |
|---|---|---|---|---|
| OpenData ERP layer 0 — SPGP eligible | `fdep-erp-layer-0-spgp.metadata-profile.json` | Point | None selected; multiple agency dates have distinct meanings | None |
| OpenData ERP layer 1 — published 2007+ | `fdep-erp-layer-1.metadata-profile.json` | Point | `AGENCY_ACTION_DATE` | None; `PERMIT_ID` uniqueness unverified |
| OpenData ERP layer 2 — historic | `fdep-erp-layer-2-historic.metadata-profile.json` | MultiPoint | `STATUS_DATE` | None; `PATS_DATA_ID` and `OBJECTID` unverified |
| OpenData ERP layer 3 — PA applications | `fdep-erp-layer-3-pa-applications.metadata-profile.json` | Point | `RCVD_DATE` | None; `APP_NO` uniqueness unverified |
| OpenData ERP layer 4 — compliance/enforcement subset | `fdep-erp-layer-4-compliance-enforcement.metadata-profile.json` | Point | `DETERMINATION_DATE` | None; COMET subset identity not established |
| OpenData ERP layer 5 — easement event points | `fdep-erp-layer-5-easement-events.metadata-profile.json` | Point | None; numeric date encoding not confirmed | None; event/feature keys are linkage candidates only |
| OpenData ERP layer 6 — inspection workflow | `fdep-erp-layer-6-inspection-status.metadata-profile.json` | Point | None; received/begin/due/end dates are not interchangeable | None |
| OpenData ERP layer 7 — Broward delegation | `fdep-erp-layer-7-delegation-areas.metadata-profile.json` | Polygon | None | None; GLOBALID not promoted to business identity |
| Map Direct layer 16 — easement Areas companion | `fdep-mapdirect-erp-conservation-easement-areas.metadata-profile.json` | Polygon | None; numeric date encoding not confirmed | None; EVENTKEY/FEATKEY linkage unverified |

All profiles intentionally leave `required_properties` and `identifier_fields` empty, permit unexpected properties, and omit geographic extent, status domains and temporal ranges unless those constraints are supported by reviewed metadata. Expected property names are a metadata snapshot, not a completeness guarantee. The Areas companion has a separate source-inventory entry because it is hosted by a different MapServer service. The profiles do not perform CRS transformation; inputs must be independently verified as RFC 7946 CRS84 GeoJSON before the assessor can be used.

## Current Observatory source readiness

The Florida environmental evidence matrix is explicitly a research inventory; collection and publication are disabled, rights remain blocked, and record-level capture is not authorized by this feature. In particular:

- DEP ERP child layers are distinct record classes with known exclusions; do not combine applications, issued permits, historic permits, inspections, compliance/enforcement, easement events, and delegation boundaries into one QA profile.
- The issued ERP layer's documented exclusions must remain visible in the profile and resulting coverage interpretation.
- Historic ERP multipoint geometry and inspection workflow status require separate semantic treatment.
- Layer-specific native identifiers, field types/domains, geometry, CRS, temporal semantics, and geographic scope must be reviewed before a production-quality profile can be authored.
- Metadata-only profiles are supplied for DEP ERP layers 0–7 and the separate Map Direct Areas companion. They record documented field names and geometry classes but deliberately do not assert required values, unique identifiers, status domains, extents, completeness or update cadence. Rights remain blocked, so record-level QA is not authorized.

A passing assessment means only that the supplied snapshot passed the configured screening rules. It does not establish source completeness, a complete permit universe, factual accuracy, positional accuracy, legal status, source rights, privacy safety, or publication eligibility.

## Verification

Validate a completed profile without loading a snapshot, then run focused tests:

```sh
python scripts/assess_source_data_quality.py --profile path/to/completed-profile.json --validate-profile-only
python -m unittest tests.test_source_data_quality -v
```

The blank example template is intentionally not semantically valid until its source-specific geometry rules are reviewed and filled. The profile validator checks semantic constraints; the JSON Schema is a separate machine-readable contract and still requires a JSON Schema validator for full schema validation.

No live-source request is made by the tests. They use synthetic in-memory GeoJSON fixtures.
