# Resumable Florida permit record collector

## Status and rights boundary

The collector is implemented for four official Florida agency ArcGIS layers, but every source is disabled by default. Florida Statutes §119.07 provides public-record inspection and copying subject to reasonable conditions and supervision, requires production of nonexempt portions after valid redaction, and permits a reasonable special service charge when the nature or volume of a request requires extensive IT resources or staff assistance. It also addresses remote electronic access and fees under contractual arrangements. Therefore, an open API does not establish that every large automated extraction is cost-free or exempt from agency process. In *Microdecisions, Inc. v. Skinner*, 889 So. 2d 871 (Fla. 2d DCA 2004), the court held that a property appraiser could not impose an unauthorized copyright/license fee on GIS maps created by that office as public records; that holding should not be generalized to applicant-submitted plans, consultant reports, engineering drawings, sealed surveys, or third-party attachments. SJRWMD's published disclaimer addresses dynamic data, no update commitment, accuracy/completeness warranties, liability, and off-site links; it is not treated here as a blanket API license or as a blanket prohibition on automated access. Access, retention, transformation, display, and redistribution remain separate decisions. References: [F.S. §119.07](https://www.flsenate.gov/Laws/Statutes/2026/119.07), [*Microdecisions* official appellate opinion](https://flcourts-media.flcourts.gov/content/download/248128/opinion/2D03-3346.pdf), [SJRWMD GIS guidance and disclaimer](https://ra.sjrwmd.com/data/gis/).

The authorization register in config/arcgis-record-collection.json requires source-specific approval for individual feature queries, private raw-record storage, and handling of personal/precise-location fields. It also requires verified encryption at rest, an authorization reference, approver identity, and timezone-aware expiry. The program checks these fields before making any network request or creating a storage directory. No current source passes the gate.

## Registered sources

| Source ID | Agency layer | Default |
| --- | --- | --- |
| fdep-mapdirect-pa-statewide-layer | FDEP MapDirect PA statewide, layer 19 | Blocked |
| fdep-open-data-erp-pa-layer | FDEP OpenData ERP PA applications, layer 3 | Blocked |
| fdep-open-data-erp-issued-permits-layer | FDEP OpenData ERP issued permits, layer 1 | Blocked |
| sjrwmd-erp-feature-layer | SJRWMD ERP applications, layer 0 | Blocked |

## Capture method

After authorization is independently recorded for a source, the collector:

1. Fetches and fingerprints current layer metadata; validates the object-ID field, pagination capability, and server record ceiling.
2. Requests the source object-ID list once and persists an immutable ID snapshot.
3. Sorts IDs deterministically and fetches bounded batches (at most 500 or the source-advertised maximum, whichever is lower) by explicit object IDs. It does not rely on offsets over a changing source.
4. Stores each exact ArcGIS JSON response page without normalization or mutation.
5. Writes a checkpoint after every verified page, including requested/returned ID counts and SHA-256 digest.
6. On resume, verifies the ID snapshot and every completed page checksum and requires the current metadata fingerprint to match the original run. It also parses every saved page and reconciles its actual feature IDs to the exact deterministic batch in the immutable ID snapshot; duplicate page entries, mismatched record counts, orphan page files, and manifest count tampering stop recovery.
7. Re-reads source metadata after capture. If the source data edit timestamp changes during the run, the result is marked incomplete and must be reconciled in a new run.

A page is accepted only when returned feature IDs exactly match the requested ID batch, there are no duplicate IDs, and the server has not indicated a transfer-limit condition. Before a run is finalized, every checkpoint is revalidated from its stored bytes and the manifest record total is recomputed from those bytes rather than trusted. A short page is not silently accepted as completion.

The method follows Esri's documented object-ID query workflow and record-set limits. It sends requests sequentially with a 500 ms minimum interval by default and adaptively increases that interval when responses are slow. It identifies itself with a descriptive User-Agent. A 429 or 503 permits at most one retry after the full Retry-After interval (or a conservative 30-second fallback); a wait longer than five minutes, a repeated rate-limit response, any other HTTP error, or a network failure stops the run. There is no concurrent request fan-out and no automatic retry storm. If the source returns an incomplete object-ID list, reaches the documented one-million-object-ID ceiling, or any page reports a transfer-limit condition, the collector fails closed rather than claiming completeness.

## Private storage and evidence

Use a dedicated private directory outside the Git checkout. The tool requires the operator to verify encryption at rest, rejects the filesystem root, and requires an existing capture root to have no group/other permissions. It creates source/run directories and files with owner-only permissions (0700/0600 on POSIX). File permissions are not encryption and do not replace host/storage security controls. Raw pages, object IDs, and manifests may contain personal or sensitive location information and must never be committed to Git, attached to public issues, or uploaded to public CI artifacts.

Each run contains:

- source-metadata.json: metadata used to validate the capture.
- object-ids.json: source object-ID snapshot.
- pages/page-XXXXXX.json: unmodified ArcGIS query responses.
- manifest.json: metadata fingerprints, query description, page hashes, counts, timestamps, and completion status.

The manifest is updated atomically after every page. A completed run requires exact page coverage of the ID snapshot and an unchanged source data edit timestamp. If a source does not expose a usable data/edit timestamp, the run remains partial even when every ID was retrieved; the collector will not invent a consistency guarantee. A capped run is always partial. Resuming also requires the same record cap as the original run. Resume the same run ID after interruption; do not reuse a run ID for a new source snapshot.

## Usage (only after authorization)

Full baseline:

    python scripts/collect_arcgis_records.py \\
      --source-id sjrwmd-erp-feature-layer \\
      --private-root /secure/private/observatory-captures \\
      --run-id sjrwmd-erp-baseline-20261215

Incremental changes since a stored UTC epoch-millisecond watermark (one-day overlap by default):

    python scripts/collect_arcgis_records.py \\
      --source-id sjrwmd-erp-feature-layer \\
      --private-root /secure/private/observatory-captures \\
      --run-id sjrwmd-erp-delta-20261215 \\
      --modified-since-epoch-ms 1765756800000

Use the final successful source watermark from the previous completed run as the next requested watermark. Retain the overlap and deduplicate only in the downstream versioned record store; never discard the raw delta evidence. Delta mode is currently enabled only for SJRWMD ERP because `LAST_EDITED_DATE` is confirmed in its live schema.

    python scripts/collect_arcgis_records.py \
      --source-id fdep-mapdirect-pa-statewide-layer \
      --private-root /secure/private/observatory-captures \
      --run-id 20261215T120000Z

Resume:

    python scripts/collect_arcgis_records.py \
      --source-id fdep-mapdirect-pa-statewide-layer \
      --private-root /secure/private/observatory-captures \
      --run-id 20261215T120000Z --resume

The above commands currently exit with code 3 and make no network requests because all source authorization flags are false.

## Government-service non-impairment policy

This is a strict collection invariant for every agency adapter, not just SJRWMD:

- Sequential requests only; no concurrency or request fan-out.
- At least 500 ms between requests by default, with adaptive slowing when responses take five seconds or more; three consecutive slow responses stop the run.
- Respect HTTP 429/503 and the complete `Retry-After` interval. At most one retry is allowed; repeated rate limiting stops the run. If the requested wait exceeds five minutes, stop and require operator review rather than retrying early.
- Do not retry ordinary HTTP errors or network failures automatically. Never retry around a 401/403, CAPTCHA, WAF challenge, or access-control decision.
- Stop immediately on an agency objection, service warning, three consecutive responses taking five seconds or longer, or evidence that the collection is affecting interactive users. Preserve the stop stage and exception class in `operator-events.json` without copying response bodies or permit attributes.
- Use official bulk-download products first when they are equivalent and current. Do not force enormous dynamic API exports; follow the agency's published records-request or cost-recovery process when directed. The Florida statute's special-service-charge provision is relevant to requests requiring extensive IT resources or staff assistance; it is not a blanket authorization for an agency to charge merely because a public API is queried.
- No CAPTCHA bypass, credential spoofing, hidden-ID enumeration, proxy/IP rotation to evade controls, or other access-control circumvention.
- Cache stable metadata and preserve delta watermarks to avoid repeated full scans. A delta run is not a substitute for periodic, deliberately scheduled completeness reconciliation.
- Access method and public-record status do not alone authorize raw retention, derived use, public display, or redistribution. Preserve source attribution, provenance, field-level sensitivity and third-party rights. Protected records and restricted attachments remain excluded or linked to the official source.

These are operational safeguards, not a legal opinion. Public-records access, statutory exemptions, copyright, records-request fees, and service-specific terms must be assessed for each source and record class. A request to stop, a block, or a formal records-request direction is a hard stop for that collection path pending review.

## Explicitly out of scope

- Attachments, EDMS documents, and related records.
- Normalization, deduplication, cross-source joins, and AI extraction.
- Publication, display, and redistribution.
- Scheduled execution and credentials.
- Statewide completeness claims.

This is a private raw-acquisition component only. Separate authorization and later review are required for transformation, indexing, public display, and redistribution.

## SJRWMD source findings (2026-12-15)

The official SJRWMD GIS page points users to its ArcGIS Hub/Open Data site, which supports subset queries and output formats including Shapefile, KML, and File Geodatabase. It specifically identifies CUP and WWCR as commonly requested vector datasets available there; the page does not establish that the ERP boundary layer has a pre-packaged bulk-download package. Therefore the initial ERP baseline remains the public FeatureServer layer unless a matching ERP package is confirmed in Hub metadata. The portal's export feature should be preferred over thousands of API calls whenever an equivalent, current ERP export is confirmed. Before any baseline acquisition, verify whether a current official bulk export covers the required fields and geometry; do not force large dynamic server-side exports where an agency directs users to a formal records request or supported bulk-download route.

The live SJRWMD ERP layer exposes `OBJECTID`, a maximum response size of 2,000, no attachments, and a record-level `LAST_EDITED_DATE` field. It supports pagination. The description says permit geometry is based on location maps supplied by applicants and warns that map type and quality vary; Observatory must preserve that provenance and must not treat every polygon as a survey-grade or legal boundary. This is a live service view of ERP applications, not proof of complete permit lifecycle or document coverage. The current service metadata's data-edit timestamp is 2026-12-10 20:37:43 UTC. A separate nightly replacement process for the FDEP 10/2 records is described in the service metadata, so record-level changes and upstream batch behavior need explicit reconciliation.

The collector supports both a full object-ID baseline and a record-level delta run for sources with a verified delta field. For SJRWMD, `--modified-since-epoch-ms` filters on `LAST_EDITED_DATE` and defaults to a one-day overlap to absorb boundary timing and late-arriving edits. Repeated records in the overlap are expected and must be reconciled by stable source IDs downstream; the raw capture stage never overwrites or merges records. Delta runs do not discover deletions or withdrawn records removed from the service, so periodic full ID reconciliation and explicit tombstone handling remain required.

## Live schema notes (2026-12-15)

Current public layer metadata confirms that the three DEP MapServer layers expose OBJECTID as an esriFieldTypeOID field but do not expose an explicit objectIdField property in the layer response. The collector therefore derives the object ID only when exactly one OID field is present. The SJRWMD FeatureServer layer explicitly declares OBJECTID. DEP layers advertise pagination and Query capability; the MapDirect and ERP PA layers advertise 4,000 and 1,000 maximum records per response respectively. These are live schema facts, not permit-record counts. The DEP MapServer layers do not expose a reliable data edit timestamp in the inspected layer metadata; the collector will not mark a capture complete without a usable source edit marker. See the official [SJRWMD ERP layer](https://services.arcgis.com/s8wtJX9suxFen6TA/ArcGIS/rest/services/Environmental_Resource_Permit_ERP/FeatureServer/0?f=pjson), [SJRWMD GIS download guidance](https://www.sjrwmd.com/data/gis/), [MapDirect layer](https://ca.dep.state.fl.us/arcgis/rest/services/Map_Direct/Program_Support/MapServer/19?f=pjson), [ERP PA layer](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/3?f=pjson), [issued ERP layer](https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/1?f=pjson), and [SJRWMD ERP layer](https://services.arcgis.com/s8wtJX9suxFen6TA/ArcGIS/rest/services/Environmental_Resource_Permit_ERP/FeatureServer/0?f=pjson) metadata. Pagination follows the [Esri ArcGIS REST query documentation](https://developers.arcgis.com/rest/services-reference/enterprise/query-feature-service-layer/). The SJRWMD metadata shows a 2,000-record response ceiling; its record-level `LAST_EDITED_DATE` is available for the implemented delta adapter.
