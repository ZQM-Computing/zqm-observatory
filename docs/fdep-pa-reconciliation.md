# DEP PA candidate reconciliation harness

## Purpose

This is an **offline, candidate-only** comparison of two DEP ArcGIS representations:

- MapDirect Program Support, layer 19: statewide coverage of Permit Application Tracking System/PA.
- OpenData/ERP, layer 3: PA records filtered to Environmental Resource Permitting and Beaches and Coastal Systems.

The sources are not interchangeable. The statewide layer is described as statewide PA coverage; the ERP layer is explicitly program-filtered. Neither is a complete issued-permit, exempt-activity, document, inspection, compliance, or enforcement history.

## Current field-level identity hypotheses

| Concept | MapDirect PA layer 19 | OpenData ERP PA layer 3 | Treatment |
| --- | --- | --- | --- |
| Application/permit number | `APP_PER_NO` | `APP_NO` | Candidate overlap only; semantics not confirmed |
| Site | `AK_SITE` | `SITE_ID` | Candidate overlap only; semantics not confirmed |
| Project number | `PROJ_NO` | `PROJ_NO` | Candidate overlap only; same name does not prove same namespace |
| Project PK | `PK_PROJECT` | No confirmed counterpart | Do not match to `PP_PROJECT_ID` without a data dictionary |
| Site + project | `AK_SITE + PROJ_NO` | `SITE_ID + PROJ_NO` | Candidate only; never auto-merge |

DEP's current layer metadata also records materially different query ceilings: MapDirect layer 19 advertises a 4,000-record maximum, while OpenData/ERP layer 3 advertises 1,000. Both advertise pagination support and neither exposes attachments. The source metadata identifies both as point layers in WKID 6439. A real extraction must prove pagination completion and compare returned record counts to the export; a single first-page response is not a valid census.

The candidate-key field types also differ: MapDirect `AK_SITE` is an 8-character string while ERP `SITE_ID` is a 30-character string; both project-number fields are 3-character strings; `APP_PER_NO` and `APP_NO` are 30-character strings. MapDirect `PK_PROJECT` and ERP `PP_PROJECT_ID` are both integer fields, but this does not establish a shared namespace. MapDirect also exposes `AK_PARTY`; it is profiled only and is not used as an identity key.

The layer metadata also exposes different date semantics. MapDirect has `AP_RCVD_DT` and `ISS_DATE`; the ERP PA layer has `RCVD_DATE` and `ACT_DATE`. Do not equate `ISS_DATE` with `ACT_DATE` without source documentation. Shared `EXPIR_DATE` and `COMP_DATE` names are also only candidate correspondences until their definitions are confirmed.

## Execution

The harness accepts local JSON (ArcGIS `features[].attributes`, GeoJSON `features[].properties`, a `records` array, or a plain record array) and CSV exports.

```bash
python scripts/reconcile_fdep_pa.py \
  --config config/fdep-pa-reconciliation.json \
  --statewide-pa /path/to/authorized-mapdirect-pa-export.json \
  --erp-pa /path/to/authorized-erp-pa-export.json \
  --output build/fdep-pa-reconciliation/report.json \
  --manifest /path/to/private-extraction-manifest.json
```

Example manifest shape (replace counts, timestamps, query parameters, and metadata hashes with values from the actual authorized extraction; this example is not evidence of a real extraction):

```json
{
  "schema_version": 1,
  "sources": {
    "fdep-mapdirect-pa-statewide-layer": {
      "retrieved_at_utc": "2026-12-15T12:00:00Z",
      "service_metadata_url": "https://ca.dep.state.fl.us/arcgis/rest/services/Map_Direct/Program_Support/MapServer/19",
      "service_metadata_retrieved_at_utc": "2026-12-15T11:50:00Z",
      "service_metadata_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "query_parameters": {"where": "1=1", "outFields": "*", "returnGeometry": "false"},
      "returned_record_count": 0,
      "pagination_complete": false,
      "errors": []
    },
    "fdep-open-data-erp-pa-layer": {
      "retrieved_at_utc": "2026-12-15T12:05:00Z",
      "service_metadata_url": "https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/3",
      "service_metadata_retrieved_at_utc": "2026-12-15T11:55:00Z",
      "service_metadata_sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
      "query_parameters": {"where": "1=1", "outFields": "*", "returnGeometry": "false"},
      "returned_record_count": 0,
      "pagination_complete": false,
      "errors": []
    }
  }
}
```

It makes no network requests. It emits record counts, null rates, distinct counts, duplicate excess, date ranges, aggregate category cardinality statistics without copying raw category values, and candidate key overlap. It does not emit raw attribute values.

When an extraction manifest is supplied, it checks that each source records retrieval time, service-metadata URL and SHA-256 fingerprint, query parameters, returned record count, pagination completion, and extraction errors. Query-parameter values are not copied into the report; only a SHA-256 digest is included. A manifest is marked consistent only when its returned count matches the supplied file, its declared pagination flag is true, and its error list is empty. This is not independent verification that the source server returned every record. Without a manifest, provenance status is explicitly `not_provided`.

The manifest is a private sidecar. Preserve it with the authorized source export in restricted storage; do not commit raw exports or manifests containing sensitive query filters to Git.

## Interpretation

- **Unique on both sides** means one normalized key occurs once in each supplied export. It is still a candidate, not a verified identity.
- **Ambiguous overlap** means a key occurs on both sides but is duplicated on at least one side.
- Normalization is limited to trimming surrounding whitespace and case-folding. Punctuation and leading zeros are preserved.
- Party names, company, job title, address, usernames, comments, and geometry are not identity keys.
- No records are merged, deduplicated, written back, or published.
- Counts and distributions apply only to the input exports and extraction windows.

## DEP source and historical-completeness limitations

DEP's MapDirect disclaimer disclaims warranties and responsibility for accuracy, completeness, and usefulness, and does not represent that use would not infringe privately owned rights. This is not a reuse license or a grant of automated-capture, transformation, public-display, or redistribution rights. Keep each operation's rights decision separate and unknown until reviewed.

DEP's public-records page identifies EDMS as a document repository organized by program and facility/site, and the Information Portal as a search interface by facility, site, street address, or document type. DEP also states that extensive staff research may incur charges. A publicly searchable map feature is therefore not a substitute for the authoritative record/document inventory.

DEP's public-records materials also explain that state records are subject to retention schedules and that records disposed under those schedules may no longer be retained or available. The Observatory cannot promise a complete historical mirror beyond records that still exist and are lawfully accessible. Record absence must be reported as an evidence gap, not proof that a permit, application, or enforcement event never existed.

Sources:

- [DEP MapDirect disclaimer](https://ca.dep.state.fl.us/mapdirect/v7.260309/disclaimer.htm)
- [DEP public records access and EDMS description](https://floridadep.gov/central/central/content/public-records)
- [DEP public records and retention presentation](https://floridadep.gov/sites/default/files/Oculus%20and%20Info%20Portal_0.pdf)
- [DEP GIS resources: Map Direct and Open Data Portal](https://floridadep.gov/otis/enterprise-application-services/gis)

## Rights and data handling gate

The source registry currently records unknown operation-specific rights. Do not acquire exports or run this harness against agency records until source-specific access and rights review authorizes the intended acquisition and handling. Keep any authorized exports outside the repository, restrict access, and avoid attaching raw exports to pull requests or CI.

## Acceptance criteria before a real parity exercise

1. Obtain authoritative data dictionaries for both layers, including identifier namespace, lifecycle, nullability, and update semantics.
2. Confirm written source-use conditions for the intended acquisition, storage, analysis, display, and redistribution operations.
3. Define a controlled, access-restricted sample design across program, status, year, district/county, and document availability.
4. Record extraction timestamp, query/filter parameters, returned counts, pagination completion, errors, and source metadata version.
5. Review candidate overlaps and mismatches with source-owner guidance before approving any identity mapping.
6. Expand to PA versus issued permits, EDMS/document references, and lifecycle events only after entity semantics are established.

## Source metadata

- [DEP MapDirect Program Support layer metadata](https://ca.dep.state.fl.us/arcgis/rest/services/Map_Direct/Program_Support/MapServer/layers)
- [DEP OpenData ERP layer 3 metadata](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/3)

Metadata was inspected on 2026-12-15. No permit records were retrieved for this implementation.
