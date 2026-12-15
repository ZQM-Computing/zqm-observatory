# Live Florida agency source reference

## Purpose

This utility replaces stale, manually copied source metadata with a timestamped reference to official agency ArcGIS layers. It is deliberately **not** a permit-record collector.

Configured live sources:

| Source | Live layer | Meaning and limitation |
| --- | --- | --- |
| FDEP MapDirect PA, layer 19 | [Official layer metadata](https://ca.dep.state.fl.us/arcgis/rest/services/Map_Direct/Program_Support/MapServer/19?f=pjson) | DEP describes statewide Permit Application Tracking System/PA coverage. It is an application/project/site representation, not an issued-permit census. |
| FDEP OpenData ERP PA, layer 3 | [Official layer metadata](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/3?f=pjson) | PA applications filtered to ERP and Beaches/Coastal Systems; not interchangeable with the statewide PA layer. |
| FDEP OpenData ERP issued permits, layer 1 | [Official layer metadata](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/1?f=pjson) | Issued ERP permits from 2007 onward; source description excludes DE, EE, ME and FD-07 permit types. |
| SJRWMD ERP, layer 0 | [Official layer metadata](https://services.arcgis.com/s8wtJX9suxFen6TA/ArcGIS/rest/services/Environmental_Resource_Permit_ERP/FeatureServer/0?f=pjson) | Applicant-supplied project geometry. SJRWMD warns that map quality varies; it is not a legal parcel, wetland or jurisdictional boundary. |

## Run

~~~bash
python scripts/live_source_reference.py --output private/live-source-reference.json --strict
~~~

Aggregate count-only requests require both an explicit command-line flag and a source-specific registry approval. All current sources are set to false, so those requests remain blocked:

~~~bash
python scripts/live_source_reference.py --include-counts --output private/live-source-reference-with-counts.json
~~~

The default run requests only layer metadata (f=pjson). Aggregate count-only requests (where=1=1, returnCountOnly=true, f=json) are disabled unless a source-specific approval is recorded in the registry and the operator passes --include-counts. The metadata report flags applicant/permittee/owner/party/user/contact fields and address/ZIP/coordinate/location fields for privacy and precision review; no field values are requested. It never requests feature records, attachments, document content or individual permit/application records. Responses are bounded to 2 MB, redirects are rejected, URLs are fixed in the checked-in registry, and each response is SHA-256 fingerprinted. No credentials are sent.

## Interpretation

- A count is the source's live feature count at retrieval time. It is not a permit count, a count of all applications, or proof of statewide completeness.
- Layer metadata is evidence about the published interface and schema, not a data dictionary or permission grant.
- The statewide PA, ERP-filtered PA and issued-permit layers represent different lifecycle/program slices. Do not union them or count them as unique permits without source-verified relationships.
- SJRWMD project geometry is applicant-supplied; preserve that limitation in every map and report.
- Metadata lastEditDate is recorded only when the source publishes it. A retrieval timestamp is not a source update timestamp.
- All configured sources retain rights_state=unknown. Live reference does not authorize automated feature capture, transformation, public display, raw redistribution or derived redistribution.

## Collection boundary

This step intentionally does not fetch actual feature records. Before a source-specific collector is enabled, the rights register must establish the intended operation(s), privacy review must cover exposed fields, and the adapter must implement server-side pagination, stable object-ID ordering, count reconciliation, checkpoint/resume, bounded retries, immutable raw snapshots, schema drift detection and provenance. Missing records must remain evidence gaps; they must not be interpreted as proof that no permit exists.

No synthetic permit/application data is included in this source registry or report path. CI tests validate parsing and fail-closed behavior only; they do not populate the product with fabricated records.
