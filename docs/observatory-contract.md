# Observatory provenance and license contract

This package is the release gate for data products built from external sources.
It records authority and source rights, requires operation-specific permission,
and fails closed when a needed right is missing, null, pending, or prohibited.

It is an engineering control, not a legal opinion. The recorded assessment must
still come from a competent review of the source terms and any applicable
redaction or fee rules.

Dependency: `pydantic>=2.0` (see `requirements-contract.txt`).

## Data model

| Object | Purpose |
| --- | --- |
| `authorities` | Legal or administrative authority that can grant or delegate rights |
| `sources` | A specific endpoint, service, or extract, with approval status and operation-specific rights |
| `cases` | A permit, application, project, or similar native case |
| `records` | A source record or record bundle, with geometry, attributes, and provenance |
| `events` | Time-bounded events attached to a record |
| `record_relationships` | Evidence-backed relationships between records |

The SQL DDL is in `observatory_contract/canonical.sql`. It is SQLite-compatible
so the contract can be exercised without a spatial extension. A PostGIS target
should map JSON columns to `JSONB` and add geometry/geography columns and a
spatial index where needed.

## Rights assessment

`SourceRights.permitted_uses` must contain every right:

- `ingest_internal`
- `extract_facts_ephemeral`
- `publish_metadata`
- `publish_geometry`
- `mirror_attachments`
- `commercial_use`

Each value is `allowed`, `prohibited`, `pending_review`, or `unknown`. A missing
or null value is not permission. The model rejects a source with a placeholder
license such as `UNDECIDED`, `UNKNOWN`, `TBD`, or `NONE`.

`approval_status` starts as `unapproved` or `under_review`. Only `approved`
sources can pass export validation. A `suspended` source fails like any
non-approved source.

## Export operations

`validate_export(source, provenance, operation)` checks a release operation:

- `metadata_only`: requires internal ingest and metadata publication.
- `geometry_only`: requires internal ingest and geometry publication.
- `full_packet`: requires metadata, geometry, and attachment mirroring.
- `attachment_mirror`: requires attachment mirroring.

For every operation, internal ingest is required. If `commercial_use` is true,
commercial-use permission is required too.

For `full_packet` and `attachment_mirror`, the contract also requires:

- third-party copyright to be false or explicitly cleared;
- critical-infrastructure exclusion to be enabled;
- archaeological-site exclusion to be enabled.

## Provenance

`RecordProvenance` must carry:

- matching `source_id` and `authority_id`;
- the same `upstream_license` as the source;
- a 64-character hexadecimal `sha256`;
- `retrieved_at`;
- a non-empty `evidence_ref`;
- `redaction_status` of `applied` or `not_required`.

`pending` or `unknown` redaction status fails the release. This keeps "not
collected", "redacted", "exempt", "withheld", and "no activity" as distinct
states rather than collapsing them into a silent empty result.

## Usage

```python
from observatory_contract import (
    RecordProvenance,
    SourceRights,
    validate_export_or_raise,
)

source = SourceRights(
    source_id="example-source",
    authority_id="example-authority",
    approval_status="approved",
    upstream_license="explicit_license",
    permitted_uses={
        "ingest_internal": "allowed",
        "extract_facts_ephemeral": "allowed",
        "publish_metadata": "allowed",
        "publish_geometry": "allowed",
        "mirror_attachments": "prohibited",
        "commercial_use": "allowed",
    },
    terms_evidence=["Source terms page", "Statute or policy citation"],
    reviewed_at="2026-12-15",
    reviewer="Named reviewer",
    critical_infra_exclusion=True,
    archaeological_exclusion=True,
)

provenance = RecordProvenance(
    source_id="example-source",
    authority_id="example-authority",
    retrieved_at="2026-12-15T12:00:00Z",
    upstream_license="explicit_license",
    sha256="0" * 64,
    redaction_status="applied",
    evidence_ref="snapshot:example-source:2026-12-15T12:00:00Z",
)

validate_export_or_raise(source, provenance, "metadata_only")
```

`validate_export` returns a sorted list of blocking errors. An empty list means
the release gate passes. A non-empty list should abort the export before any
publication or redistribution step.

## Tests

`tests/test_observatory_contract.py` covers valid metadata export, unapproved
sources, placeholder licenses, license mismatches, missing rights, redaction
pending, third-party copyright, commercial use, exclusion flags, missing terms
evidence, missing reviewer, malformed SHA-256, and the SQL DDL. Run:

```text
python -m unittest discover -s tests -p 'test_observatory_contract.py' -v
```