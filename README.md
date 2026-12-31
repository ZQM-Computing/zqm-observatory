# ZQM Observatory — spatial workbench for traceable location analysis

**ZQM Observatory** is the spatial workbench from **ZQM Computing**: prepare
geographic data, ask traceable location questions, capture field observations,
compare coverage gaps, and review maps with their sources and methods.

**Status: Stage 0 / working prototype.** The five connected workspaces are
implemented for local engineering review. They start with invented Providence
records. This repository does not establish a live public service, a verified
data product, or permission to publish imported records. ZQM Computing and
ZQM Labs remain separate. Open-ended research and evidence synthesis is a
proposed capability contract only; no research orchestrator or public Q&A
service is implemented or enabled.

![ZQM Observatory with five connected spatial workspaces](apps/map-explain/docs/qa/workspaces-desktop.jpg)

## Purpose and scope

The Observatory is a local-first spatial workbench and source-governance research repository. It covers preparation and review of geographic data, supported location questions, local field observations, point-based coverage comparisons, and map editing. Volusia County is the proving ground, not the geographic limit. This repository does not establish a live public service, a verified data product, source reuse rights, engineering determinations, or permission to publish imported records. ZQM Computing and ZQM Labs remain separate.

### Mission and focus

**Volusia County, Florida is the proving ground, not the boundary.** Alongside
the workbench, the Observatory develops reproducible GEOINT and public-data
research for residents, families, and practitioners using traceable public
evidence:

- **Safety context:** what available evidence says about places and routes—and what remains unverified.
- **Situational awareness:** dated information about conditions and changes in a defined area.
- **Operational awareness:** the documented state of public services, infrastructure, and systems.
- **Security awareness:** public-source risk context within lawful, passive collection boundaries.
- **Family life:** sourced public places and activities, with access details and conditions clearly distinguished from unverified map attributes.
- **Geospatial engineering:** repeatable source capture, metadata preservation, CRS-aware processing, QA, and publication gates.

Conservation and environmental conditions are in scope, but they are one use case rather than the entire mission.

### Principles

1. **Public and permitted sources only.** Public accessibility is not a license. Credentialed, paywalled, or private sources are outside scope.
2. **Passive collection against third parties.** Active tests or scans are limited to owned or explicitly authorized systems.
3. **Verify before claim.** Record source identity, retrieval date, version, method, and material limitations for every product.
4. **Free and open-source stack.** No purchases are required as a project principle.
5. **Privacy by design.** Publish only appropriately aggregated or generalized information. Never publish individual tracks, personal data, or identifiable children's data.
6. **No silent corrections.** Material corrections to a published product must be dated and explained.
7. **Fail closed.** Unknown source rights, missing provenance, unresolved privacy risks, or incomplete review block publication.

### How questions flow

Every question travels the same cycle: **Direction → Collection → Processing → Analysis → Dissemination → Feedback → Governance.** The software exists to serve the cycle, not the other way around.

## Status

**In version control today:** repository standards, source-governance documentation, metadata-only source preflight tooling, an item-level Volusia source audit, a machine-readable source-rights register, data-product bundle validation standards, and five integrated local spatial workspaces with an optional private conversion/sync service.

**Not yet established:** a live public service; a released data product; a production data pipeline; a deployed Observatory PostGIS/GeoServer stack; an operational weekly digest; or a live STAC catalog. Three synthetic cross-repository handoffs are implemented in CI: pinned QGIS dataset QA, GeoParquet/DuckDB Spatial analysis, and a disposable PostGIS handoff that executes a pinned row-level-security pattern. They validate specific technical interfaces, not a production pipeline. Documentation and green CI checks are not proof of deployment, factual accuracy, or source permission.

Real-source collection and publication remain gated by the exact source's rights decision, provenance, data QA, privacy review, and product-level human approval. While source permissions are unresolved, use deterministic synthetic fixtures for pipeline development.

## Prerequisites

- Node.js 22.12+ and npm for the browser workspaces.
- Python 3 for repository governance and product-validation scripts.
- Optional private conversion/sync service: Python 3.11+ and the binary geospatial wheels listed in [its service guide](services/observatory/README.md).

## Quickstart

Requires Node.js 22.12+ and npm. From the repository root:

```sh
cd apps/map-explain
npm ci --ignore-scripts
npm test
npm run build
npm run dev
```

Open the local address the development server prints. The browser workflows work without paid
APIs, map tiles, or a server. For GeoPackage/Shapefile conversion and private
project sync, follow the optional [Python service setup](services/observatory/README.md).
The [application guide](apps/map-explain/README.md) covers formats, question
patterns, backups, offline behavior, privacy, and limits. The [verification
record](apps/map-explain/QA.md) separates local results, browser observations,
remaining device checks, and GitHub CI status.

The affected build-dependency chain has been removed. A clean hosted Windows
run passed all workspace checks and the full audit with zero vulnerabilities.
See the [dated audit record](docs/dependency-audit-2026-11-17.md) for evidence,
reproduction commands, and the retained security gate.

## Examples / Patterns

### Integrated Observatory workspaces

The [local application](apps/map-explain/README.md) connects five workspaces
under **ZQM Observatory**, by **ZQM Computing**:

| Workspace | User value |
| --- | --- |
| MapExplain | Ask supported location questions; inspect the map, records, sources, and steps |
| Data Prep | Review and prepare spatial files with explicit CRS and repair choices |
| Field Collection | Save observations/photos locally, then review and explicitly sync |
| Coverage Analysis | Compare point-based coverage gaps and weighted supply scenarios |
| Map Workspace | Style, filter, draw, edit attributes, and leave review notes |

They share project layers, source lineage, IndexedDB persistence, history,
portable draft bundles, and optional authenticated SQLite revision sync.
Opening another project retains a local recovery copy, with review/export
controls in Project & Sync. Up to three copies fit within a combined 12 MB;
restoring creates a new project identity. Export files for durable backup.
Private uploads retain their exact retry snapshot across reloads; confirmation
preserves newer local edits for a later push. Tokens remain memory-only.
The [private Python service](services/observatory/README.md) adds bounded vector
format conversion and conflict-aware shared projects. No paid API or new
recurring service is required. The [build-out mapping](docs/observatory-workspaces-build.md)
identifies implemented prototype behavior and deferred specification items. The [complete-system blueprint](docs/complete-system-blueprint.md) audits existing workspaces and Permit Intelligence features and defines the nationwide source-first target architecture. The [service and deployment inventory](docs/service-deployment-inventory.md) records current repository ownership, Cloudflare deployment boundaries, private-service limits, and stabilization gaps.

Starter Providence data is invented. User-supplied records remain unverified;
source rights and publication remain blocked. This is a reviewable engineering
prototype, not a production service or an approved data-product pipeline. Existing
source-rights, privacy, factual review, security, and release gates still apply.
No production deployment, public data publication, or ZQM Labs integration is
included.

### Florida environmental evidence inventory

The [Florida environmental evidence matrix](config/florida-environmental-evidence-matrix.json) is the machine-readable Florida coverage inventory for DEP, the five water management districts, USACE, EPA, USFWS, NOAA Fisheries, NOAA Office for Coastal Management, FEMA, and USGS, including source exclusions, native identifiers/CRS, provenance requirements, rights status, QA state, and next validation. Its [JSON Schema](schemas/florida-environmental-evidence-matrix.schema.json) and [validator](scripts/validate_florida_environmental_evidence_matrix.py) check register references and fail-closed controls. It is a research inventory, not source validation or permission to collect or publish.

**DEP ERP rights gap (2026-12-29 review):** the MapServer source row covers child layers 0–7 but currently references the blocked issued-permits layer-1 rights record. That reference is a fail-closed block, not evidence that layer 1's assessment applies to the other child layers. Layer 3 has a separate blocked record; distinct records remain outstanding for layers 0, 2, and 4–7, plus the separate conservation-easement Areas companion. No DEP record-level collection, attachment processing, or publication is authorized.

### Planned outputs — not live services

- **Evidence-backed research briefs** for open-ended questions, with a research plan, claim-level citations, counterevidence, uncertainty, and limitations; this capability remains specified, not implemented.
- **Dated community briefs** with a defined question, geography, sources, methods, and limitations.
- **Family guides** to sourced public places and activities, without inferring opening hours, safety, accessibility, or public access from geometry alone.
- **Map layers and OGC/tiles delivery** only after data and service deployment are verified.
- **STAC imagery discovery** with item-level metadata, licensing review, and provenance.
- **Dated research digests** with explicit retrieval dates and correction history.
- **Reusable methods and QA reports** so practitioners can reproduce and audit the workflow.

Every future product must distinguish source-recorded facts, calculated values, analyst interpretation, and conditions that require field verification.

### Reproducible synthetic pipeline

A first offline end-to-end pipeline is available for engineering and CI validation. It uses an invented GeoJSON fixture only; it does not fetch real sources or authorize publication. Run it with:

```sh
python scripts/build_synthetic_product.py --output-dir build/synthetic-product --bundle-dir build/synthetic-product-bundle
```

It produces deterministic normalized GeoJSON, a QA report, and SHA-256 provenance under `build/synthetic-product/`, then packages a standards-shaped draft under `build/synthetic-product-bundle/`. The draft intentionally fails the publication gate until a human privacy review is recorded; it is not a publishable product. Run `python scripts/verify_synthetic_provenance.py --input tests/fixtures/synthetic-places.geojson --output-dir build/synthetic-product` to check that the recorded input, pipeline source, normalized output, and QA report hashes still match. Compare normalized runs with `scripts/compare_product_runs.py` to identify added, removed, and changed features by stable ID, including geometry and attribute differences plus extent changes. Its optional `--movement-threshold-meters` flag reports great-circle coordinate movement above a configurable review threshold, and `--rules-json config/change-review-rules.example.json` adds configurable attribute/geometry review severities. Both are triage aids, not positional-accuracy evidence or publication approval. Invalid input fails closed and emits no normalized product. See [synthetic pipeline quickstart](docs/synthetic-pipeline.md) for the contract and limitations.

Pipeline reruns revoke any earlier draft review before replacing assets, and
write passing QA only after data and provenance succeed. Canonical demo bundles
require verified fixture content; custom inputs remain artifact-only. The
[maintenance record](docs/observatory-maintenance-2026-11-17.md) maps the older
PRs to their adopted fixes and retained publication protections.

### First-product release workflow

Start with a decision-relevant question and the smallest suitable product—not bulk collection.

1. **Define the question and scope:** geography, audience, publication date, shelf life, owner, and reviewer.
2. **Review each source item:** preserve authoritative terms and evidence; record permissions separately for capture, transformation, joins, display, and redistribution.
3. **Keep unknown rights blocked:** a public URL, blank copyright field, or “as is” disclaimer is not a redistribution grant.
4. **Develop on synthetic data** until the intended real-source operations are explicitly permitted.
5. **Validate data and provenance:** schema, nulls, identifiers, geometry, CRS, units, temporal coverage, joins, and transformation lineage.
6. **Review privacy and field conditions:** aggregation alone is not a privacy guarantee. State where on-the-ground verification has not occurred.
7. **Validate the product bundle** and obtain independent human review at the exact proposed commit.
8. **Publish only with approval:** keep a dated correction path and an appropriate review/expiry trigger.

Use the [first-product release gate](docs/first-product-release-gate.md) as the execution checklist and the [data product standard](docs/product-standard.md) for bundle structure. No single script or CI badge can approve a product.

## Validation

### Repository governance checks

The governance checks run locally without connecting to a data source or collecting source records. Requires Python 3.

```sh
python -m unittest discover -s tests -v
python scripts/validate_source_rights.py
python scripts/validate_florida_environmental_evidence_matrix.py
python scripts/validate_products.py
```

A clean validation run confirms structural checks only. It does **not** clear source licenses, establish factual accuracy, prove privacy safety, or authorize publication. Unknown source permissions remain blocked.

Run the metadata-only ArcGIS preflight only when a fresh metadata snapshot is useful:

```sh
python scripts/audit_source_metadata.py --output build/source-metadata-preflight.json
```

This preflight is deliberately bounded to eligible layer metadata. It does not request feature records, authorize collection, establish a license, or approve publication. Review its output before committing a report; the exact network boundaries are documented in [metadata-only source preflight](docs/metadata-only-source-preflight.md).

### Application and workflow validation

From the repository root, run the governance checks:

```sh
python -m unittest discover -s tests -v
python scripts/validate_source_rights.py
python scripts/validate_florida_environmental_evidence_matrix.py
python scripts/validate_products.py
```

For the browser application, run `npm test` and `npm run build` from `apps/map-explain`. The [verification record](apps/map-explain/QA.md) separates local test results, browser observations, remaining device checks, and GitHub CI status. Passing structural checks do not establish factual accuracy, source permission, privacy safety, deployment, or publication approval.

## Coordinate reference systems and spatial semantics

The application and service documentation define supported formats and CRS handling. The optional service returns prepared vector data in WGS 84 and accepts an explicit EPSG target for GeoPackage export; source CRS, repair, and invalid-feature handling are explicit choices. The Florida evidence matrix records source-native identifiers and CRS. CRS conversion or successful geometry validation does not establish positional accuracy, legal boundaries, access, or source fitness. See [application guide](apps/map-explain/README.md), [private service contract](services/observatory/README.md), and [source inventory](config/florida-environmental-evidence-matrix.json).

## Data provenance and licensing

Starter Providence records and the reproducible pipeline fixture are invented. User-supplied records remain unverified. Public accessibility is not a redistribution grant; capture, transformation, joins, display, and redistribution require source-specific rights review. The source-rights register and Florida evidence matrix are research/governance inventories, not source validation or collection permission. Code is Apache-2.0; future data products are only intended for CC BY 4.0 where upstream terms permit it. Upstream data retains its own terms. Publication remains blocked until rights, provenance, QA, privacy, and human release gates are satisfied.

## Performance and operational limits

The browser workspaces use local browser storage and optional bounded private conversion/sync. Recovery copies are convenience copies, not durable backups; export a project bundle for durable backup. The private service documents file, feature, coordinate, ZIP, request, and response limits in its [service guide](services/observatory/README.md). Mobile-device, GPS, camera, physical storage exhaustion, and long-running offline eviction checks remain incomplete as recorded in [QA](apps/map-explain/QA.md). No production capacity or availability claim is made.

## Security

Do not place credentials, private datasets, identifiable personal data, or children's data in public artifacts. The optional service uses a shared bearer token, stores SQLite and photos unencrypted, and is a private prototype—not an Internet-facing production gateway. Keep it loopback-only; do not enable the Permit Intelligence endpoints on a public-facing instance. Tokens remain memory-only in the browser. Source rights, privacy, security, factual review, and release gates remain mandatory; see [service security limits](services/observatory/README.md) and [methods](docs/methods.md).

## Relationships

- **Optional downstream consumer:** Utility Master may export reviewed files for later Observatory review; the handoff is not yet an implemented integration.
- **Verified synthetic CI handoffs:** pinned QGIS dataset QA, GeoParquet/DuckDB Spatial analysis, and disposable PostGIS checks validate specific interfaces only.
- **Documentation/pattern references:** GDAL, GeoPandas, DuckDB Spatial, PostGIS, QGIS, STAC, H3, pgRouting, and the geospatial API reference are independently maintained repositories; links alone do not create runtime dependencies.
- **No ZQM Labs integration:** the two organizations remain separate.

See the [geospatial repository integration map](docs/geospatial-repository-integration.md) for exact pins and evidence boundaries.

### Repository guide

- [Scope](docs/scope.md) — mission, intended users, and explicit boundaries.
- [Methods](docs/methods.md) — evidence, repeatability, field verification, privacy, and corrections.
- [Development resource catalog](docs/development-resource-catalog.md) — researched Florida and federal data sources, hydrology/imagery services, document processing, interoperability standards, and evaluation references; discovery only, not source approval.
- [Open-ended research and evidence synthesis](docs/open-ended-research-synthesis.md) — question planning, retrieval, evidence ledger, claim support, contradiction handling, answer contract, and evaluation gates; proposed, not implemented.
- [First-product release gate](docs/first-product-release-gate.md) — operational checklist from question selection through independent review and publication decision.
- [Release-history concurrency and external-anchor contract](docs/release-history-anchor-contract.md) — required writer locking, per-node trust roots, independent checkpoints, freshness/rollback handling, and fail-closed release behavior.
- [Data product standard](docs/product-standard.md) — machine-checkable product-bundle contract.
- [Data sources](docs/data-sources.md) — candidate source categories and the current Volusia research.
- [Source rights review](docs/source-rights-review.md) — item-level rights-evidence workflow.
- [Machine-readable source rights register](docs/source-rights-register.md) — conservative decisions and validation rules.
- [Metadata-only source preflight](docs/metadata-only-source-preflight.md) — bounded ArcGIS metadata inspection; no feature collection.
- [Item-level Volusia source audit](docs/item-level-source-audit.md) — layer semantics, staleness, rights gaps, and exclusions.
- [Geospatial repository integration map](docs/geospatial-repository-integration.md) — proposed handoffs and the evidence needed before calling them integrated.
- [Roadmap](docs/roadmap.md) — stage gates completed by evidence, not calendar promise.
- [Data directory](data/README.md) — confirms no verified product has been published yet.
- [Contributing](CONTRIBUTING.md) — product proposal and review requirements.

### ZQM Computing geospatial ecosystem

The Observatory is intended to reuse methods from the independently maintained [ZQM Computing geospatial cookbooks](https://github.com/ZQM-Computing/geospatial-cookbooks), including [GDAL](https://github.com/ZQM-Computing/gdal-cookbook), [GeoPandas](https://github.com/ZQM-Computing/geopandas-cookbook), [GeoParquet](https://github.com/ZQM-Computing/geoparquet-cookbook), [DuckDB Spatial](https://github.com/ZQM-Computing/duckdb-spatial-cookbook), [PostGIS](https://github.com/ZQM-Computing/postgis-cookbook), [QGIS resources](https://github.com/ZQM-Computing/qgis-resources), [Cloud Optimized GeoTIFF](https://github.com/ZQM-Computing/cog-cookbook), [STAC](https://github.com/ZQM-Computing/stac-cookbook), [H3](https://github.com/ZQM-Computing/h3-cookbook), [pgRouting](https://github.com/ZQM-Computing/pgrouting-cookbook), and the [geospatial API reference](https://github.com/ZQM-Computing/geospatial-api-reference).

The pinned QGIS dataset-QA, GeoParquet/DuckDB Spatial, disposable PostGIS loading, and pinned PostGIS row-level-security adapters are verified synthetic handoff paths, each with a distinct contract. Other links remain candidate methods, not shared runtime dependencies. These tests do not establish a production pipeline or authorize real-source publication. See the [integration map](docs/geospatial-repository-integration.md) for exact pins, evidence boundaries, and remaining work.

## Maintenance

The repository is maintained by ZQM Computing. The [verification record](apps/map-explain/QA.md), dated audit records, and current GitHub workflow runs are the sources of truth for the commit-specific checks. Re-run the documented checks after dependency, source-register, schema, or application changes. No production support or service-level commitment is established.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Contributions must preserve source-rights, privacy, factual-review, security, and release gates; distinguish synthetic fixtures from real data; and document the exact validation evidence and its limits.

## Contact

Questions or corrections: <zqmcomputing@gmail.com>.

## License

See [LICENSE](LICENSE) for the Apache License 2.0 governing code. Future data-product licensing remains conditional on upstream source terms as described above.

### Existing licensing detail

- **Code:** Apache License 2.0; see [LICENSE](LICENSE).
- **Future data products:** intended to use CC BY 4.0 with attribution, but only where upstream source terms permit that output license and distribution.
- **Upstream data:** retains its own license and terms. The Observatory's planned output license does not override source-specific conditions.

The data-product license file and first product should arrive together, after the source-rights and release gates are satisfied.


## ZQM maintainer workflow

ZQM maintainers and authorized agents must complete an institutional-governance pre-flight before every work unit and a post-flight after every outcome, including research, planning, audits, implementation, no-change, blocked, and deferred work. If required context is unavailable, affected work is blocked. The private institutional source is intentionally not linked from this public repository. Preserve the published contribution guidance; material changes use branches and pull requests. This notice does not authorize merges or deployments.
