# Observatory private service

This optional Python service supplies authenticated vector conversion and
revision-aware shared projects for the [Observatory workspaces](../../apps/map-explain/README.md).
It serves the production frontend and `/api` on the same origin. No external
AI, geocoding, map tiles, hosted database, or paid service is required.

## Setup

Requires Python 3.11+ with binary wheels for the locked geospatial dependencies.
Build the frontend first. From this directory on Linux/macOS:

```sh
python -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: -r requirements.lock.txt
.venv/bin/python -m unittest discover -s tests -v
```

On Windows use `.venv/Scripts/python.exe` instead. `requirements.txt` records the
four direct GIS dependencies; `requirements.lock.txt` pins the tested complete
resolution. Dependency upgrades require fresh conversion and regression checks.

Set `OBSERVATORY_TOKEN` to a randomly generated secret of at least 32 characters
through your local process/secret manager, then start. The Permit Intelligence
read API is disabled by default. To enable its private, read-only endpoints for
local authenticated review, explicitly set `OBSERVATORY_PERMIT_INTELLIGENCE_ENABLED=1`
and `PERMIT_INTEL_DB` to the existing Permit Intelligence SQLite database path.
Do not enable this on a public-facing instance: the service currently uses one
shared bearer token and does not provide per-user or per-record authorization.

```sh
.venv/bin/python server.py
```

The service defaults to `127.0.0.1:8789`, SQLite at
`runtime/observatory.sqlite`, and the frontend at `../../apps/map-explain/dist`.
`--host`, `--port`, `--db`, and `--static` override these paths/settings.
When Permit Intelligence is enabled, the server accepts only a literal loopback
IP bind (`127.0.0.1` or `::1`); wildcard, LAN, and hostname binds are rejected.
The token is not printed. Runtime files and virtual environments are ignored by Git.
Open the service origin for production-build offline support, or run `npm run dev`
in `apps/map-explain` (its same-origin `/api` proxy targets port 8789).

## API contract

All `/api` calls require `Authorization: Bearer <token>`. Requests from a different
Origin are rejected. API responses use `Cache-Control: no-store`; tokens and
payloads are not logged. JSON has bounded size/depth and duplicate/reserved keys
are rejected. Authentication is checked before body processing.

| Endpoint | Contract |
| --- | --- |
| `GET /api/health` | Authenticated readiness response; no records |
| `GET /api/permit-intelligence/summary` | Optional authenticated aggregate view; requires explicit enable flag and a read-only Permit Intelligence database |
| `GET /api/permit-intelligence/permits` | Optional bounded search/list projection; excludes applicant names, document text, local paths, and coordinates pending location review |
| `GET /api/projects/{id}` | Current validated project and server revision |
| `PUT /api/projects/{id}` | `document`, integer `expected_revision`, unique `operation_id`; 409 returns current document on revision mismatch |
| `DELETE /api/projects/{id}` | Deletes current document, retained versions, and operation receipts |
| `POST /api/prep` | `filename`, `content_base64`, optional `source_crs`, `layer`, explicit `repair` and `drop_invalid`; returns diagnostics and WGS84 FeatureCollection or layer choices |
| `POST /api/export` | Validated project `layer` and EPSG `target_crs`; returns a draft GeoPackage as base64 with source/method metadata |

SQLite read/compare/write uses `BEGIN IMMEDIATE`. Only one writer can advance a
revision. Project sizes and response bodies use UTF-8 JSON so non-ASCII text does not
consume an inflated ASCII-escape budget; lone UTF-16 surrogates retain valid JSON
escapes for compatibility with browser documents. Operation receipts written by the prior
ASCII-escaped format remain valid for identical retries. Database contexts always
close their handles after commit or rollback.

Project PUT requests allow at most 8,001,024 bytes: the existing 8,000,000-byte
document plus a bounded revision/operation wrapper. The document limit itself
remains 8 MB; prep/export JSON requests retain their 8,000,000-byte transport cap.
Tests cover a full-budget save, identical retry/reload, an oversized document,
and oversized request headers.

Within the latest 20 revisions, repeating the same operation/body
returns its original receipt; reusing its ID for another body fails. Older
receipts expire, but a stale expected revision still fails. Twenty server
versions are retained for operational recovery; there is no version-selection
API yet. Deletion removes these versions too.

The frontend saves its unconfirmed upload snapshot and operation ID locally
before contacting this service. A manual retry after reload can confirm the same
receipt without replacing newer queued edits. The token remains memory-only.
Run `npm run test:sync-service` from `apps/map-explain` for a real loopback
Node/Python/SQLite check with a deliberately lost reply and a full-budget project.

Private prep allows files up to 4 MB, 2,000 input features, and 40,000 output
coordinates. ZIPs are limited to 100 members and 40 MB expanded, with traversal
and symlink rejection. Only the required same-dataset Shapefile companions are
extracted into a temporary directory. XML DTDs/entities and source URL ingestion
are rejected. PROJ network access is disabled. One conversion runs at a time;
concurrent conversion requests return 429. Native driver errors are returned as
a bounded diagnostic without exposing filesystem paths. Project geometry and
source metadata are independently validated on each save.

## Operational limits

Keep the default loopback bind for local review. This standard-library server is
a private prototype, not an Internet-facing production gateway. Before remote
use, deploy behind managed TLS and network access controls, define individual
identity/authorization, resource/process isolation for native file parsers,
monitoring, encryption and backup retention. No such deployment is included.
One token currently covers all projects in the instance; it provides no user
attribution, project-specific permission, quotas per user, or access revocation
for an individual recipient. Use only synthetic/permitted nonsensitive data in
this review environment.

SQLite and photos are stored unencrypted. Restrict operating-system access to
the runtime directory. Back up SQLite with its online backup API while live, or
stop the service and copy the database consistently; do not copy only the main
file while WAL writes are active. A rollback consists of stopping the service,
restoring a consistent database backup, and rebuilding the prior frontend commit.
The only schema is version 1; no migration of an existing production service is
performed. Keep rollback/export evidence before deleting or replacing records.

The Permit Intelligence adapter opens its SQLite database in read-only mode,
never initializes or mutates it, and returns only an explicit metadata allowlist.
Document flags distinguish `demo` from `non_demo_unverified`; a non-demo document
does not prove continuous or current monitoring. Mixed records are labeled
`mixed_demo_and_non_demo`, and records without associated document provenance
remain `provenance_unknown`. The legacy permit-row `is_demo` flag is not trusted.
Unscreened titles and source URLs are withheld until content-level privacy review
and an official-host allowlist exist. Coordinates are withheld until location review.
Both endpoints always report publication as blocked. This is a private integration
seam, not a public records API or a source-rights approval.

This service does not provide open-ended research, model inference, arbitrary URL
fetching, arbitrary SQL, or source collection. Observatory's proposed research
and evidence-synthesis capability is specified separately in [PR #115](https://github.com/ZQM-Computing/zqm-observatory/pull/115). Any future research orchestration must call typed, allowlisted, rights-checked adapters and keep analytical claims separate from source records. It must not widen this API's loopback-only or read-only boundary.

All documents and exports remain drafts with publication blocked. The service
cannot grant source rights or approve an Observatory data product.
