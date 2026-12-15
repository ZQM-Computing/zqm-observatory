# Observatory service and deployment inventory

**Status:** evidence-based architecture inventory; not a production readiness certification.  
**Audit date:** 2026-12-15  
**Scope:** Observatory-related repositories, the public zqmlabs.com publisher, and read-only Cloudflare configuration.  
**Safety boundary:** this document records only the minimum operational facts needed to describe the system. It does not disclose credentials, private host addresses, private filesystem paths, tunnel configuration, internal account identifiers, or unrelated Project Volusia data.

## 1. Executive findings

Observatory currently consists of distinct artifacts that are not yet integrated into one deployed service:

1. A public static Observatory map/dashboard at `zqmlabs.com/observatory/`, built from static Hugo assets and dated GeoJSON/JSON snapshots.
2. A five-workspace React/TypeScript spatial workbench in `ZQM-Computing/zqm-observatory` `main`, which is a browser/local prototype and is not included in the current apex-site publisher build.
3. An optional private Python/SQLite service in the same repository for local project sync, bounded vector preparation, and GeoPackage export. Its own documentation explicitly says it is a private prototype, not an Internet-facing gateway.
4. A separate Permit Intelligence collector/analysis runtime and local dashboard associated with the private development environment. The inspected public repository and Cloudflare configuration do not establish a hosted, multi-tenant Permit Intelligence API.
5. Geospatial CI handoffs and release-evidence tools. These prove bounded test contracts and local/CI verification behavior, not a persistent production geospatial platform or independent trust service.

**Conclusion:** the public dashboard is deployed; the full workbench, private project service, and Permit Intelligence operations are not demonstrated as public hosted Observatory services. Do not describe the overall platform as live nationwide or as one integrated application.

## 2. Repository ownership and source-of-truth map

| Repository | Visibility / role | Observatory relationship | Operational classification |
| --- | --- | --- | --- |
| `ZQM-Computing/zqm-observatory` | Public; default branch `main` | Canonical workbench, private service source, methods, product governance, geospatial QA handoffs, Permit Intelligence branch and tests | Primary Observatory application/domain repository |
| `ZQM-Computing/zqm-labs` | Private; default branch `main` | Composite public-site publisher, Hugo assembly tree, Pages workflow, release manifest, Cloudflare router source | Production publisher; not the canonical Observatory application repository |
| `ZQM-Labs/zqmlabs-site` | Public; default branch `main` | Canonical public content and Observatory static page/data assets | Content source imported by pinned revision |
| `ZQM-Labs/quest-player` | Public; default branch `main` | Canonical game player imported by pinned revision | Separate Labs product dependency; not an Observatory runtime dependency |
| `ZQM-Computing/zqm-node-01-indexer` | Private; GitHub repository metadata currently reports `archived=false`, while its README labels the project archived | Local workstation file indexer; no verified Observatory dependency or integration | Adjacent homelab tool; reconcile repository lifecycle metadata before relying on its archived status; exclude from Observatory runtime architecture unless a future integration is designed and approved |

Project Volusia and unrelated Labs/game backends are intentionally outside this inventory. Repository proximity, organization membership, or the existence of a running service does not make it an Observatory dependency.

### 2.1 Current source revisions observed

| Source | Observed `main` revision |
| --- | --- |
| `ZQM-Computing/zqm-observatory` | `36e346ceeb0d3e90bca86fd52a28ea8cffa3380a` |
| `ZQM-Computing/zqm-labs` | `515deb64401400a30d7a0d7cec02f4edd8cfbb31` |
| `ZQM-Labs/zqmlabs-site` | `21d1affaa2444a895eb625ca2880573d3681908c` |
| `ZQM-Labs/quest-player` | `5d8813f10d9858f1409ac9704496a3c6cdfac367` |

The publisher workflow pins the canonical site at the observed current site revision and pins the player at a different revision (`b9eb3449cf58c3f2ce5bdc40945a3a09731b6217`). This is a separate release-control decision, not evidence of an Observatory dependency. Player pin currency should be reviewed within the Labs release process, not changed as part of Observatory work.

## 3. Deployment inventory

### 3.1 Public website and static Observatory dashboard

| Attribute | Observed state |
| --- | --- |
| Public origin | `https://zqmlabs.com` |
| Pages project | `zqmlabs-site` |
| Publisher repository | `ZQM-Computing/zqm-labs` |
| Publisher workflow | `.github/workflows/pages-deploy.yml` |
| Build | Hugo Extended; `hugo --gc --minify` |
| Hugo assembly root | Publisher repository's nested `zqmlabs-site` directory |
| Canonical content | Explicit selected-file overlay from pinned `ZQM-Labs/zqmlabs-site` revision |
| Canonical game player | Explicit pinned overlay from `ZQM-Labs/quest-player` |
| Production writer | Manual `workflow_dispatch` from publisher `main`; self-hosted release path |
| Native Pages production Git deployment | Disabled (`production_deployments_enabled=false`) |
| Pages preview deployment setting | `none` in the current project configuration |
| Production domain | `zqmlabs.com` active on the Pages project |

The publisher's single-brain architecture is authoritative: the composite workflow is the only intended production writer. A direct Pages deployment, an independently built Hugo artifact, or a native Pages Git build would bypass pinned source composition and release validation. Do not change this arrangement as part of Observatory integration.

**Observed deployment evidence:** Cloudflare reported a successful production deployment created 2026-12-14 at 14:41 UTC, deployment ID `4571103a-5fca-4e41-9372-500d5f55a632`, using publisher commit `515deb64401400a30d7a0d7cec02f4edd8cfbb31`. The deployment trigger was `ad_hoc` and Cloudflare returned `commit_dirty=true`. That metadata flag alone does not prove that the publisher checkout was modified or that the artifact is wrong. The corresponding GitHub Actions `workflow_dispatch` run `49310718694` completed successfully. This proves that the publisher workflow reported success and Cloudflare accepted the deployment; it does not independently prove the exact bytes currently served by every route.

### 3.2 Static Observatory route

The public content repository contains `content/observatory.md` and `static/observatory/` assets. The dashboard JavaScript loads static district boundaries, permit polygons, derived permit points, and a summary JSON file from the same origin. It uses MapLibre and external basemap sources.

The dashboard is a **static snapshot product**, not a live query service. Its documented snapshot date is 2026-12-14. It reports five Florida water management districts and three permit features in the audited snapshot. Its provenance includes mixed demo/live context and demo RAI metrics; the data assets carry `UNDECIDED` licensing. Those facts prohibit treating the files as an approved open-data release or presenting demo counts as live agency facts.

The static dashboard can be publicly served without exposing the private collector. That separation is correct and should be preserved.

### 3.3 Five-workspace browser application

| Attribute | Observed state |
| --- | --- |
| Repository | `ZQM-Computing/zqm-observatory` |
| Application | `apps/map-explain` |
| Stack | React 19, TypeScript, browser application build |
| Workspaces | MapExplain, Data Prep, Field Collection, Coverage Analysis, Map Workspace |
| Persistence | Browser IndexedDB/local recovery; optional shared-project sync |
| Backend dependency | Optional same-origin private Python service |
| Current production deployment | Not demonstrated |
| Included in apex publisher build | No publisher workflow step was found that builds or deploys `apps/map-explain` |

The app should therefore be described as a repository-implemented local/browser prototype, not as the application currently served at `/observatory/`. The existing public route is a separate static map dashboard.

### 3.4 Optional private Python project/preparation service

| Attribute | Observed state |
| --- | --- |
| Repository path | `services/observatory/` |
| Runtime | Python 3.11+ standard-library HTTP server plus pinned GIS dependencies |
| Storage | SQLite with WAL |
| Default network behavior | Loopback bind |
| Authentication | One bearer token for the instance |
| Functions | Project read/write/delete, revision-aware sync, vector preparation, GeoPackage export, health |
| Resource limits | Bounded JSON, files, features, coordinates, archive members and concurrent conversion |
| Remote deployment | Explicitly not included |
| Multi-user authorization | Not implemented; one token covers all projects |
| Encryption / backup | SQLite and photos are unencrypted; documented manual backup guidance, no verified production backup service |

The service validates project schema, geometry and draft-only publication state; uses revision/operation receipts for retries; and restricts file conversion. It rejects remote URL ingestion and disables PROJ network access. These are useful defensive prototype controls.

The README explicitly requires managed TLS, network access controls, individual identity/authorization, resource/process isolation for native parsers, monitoring, encryption and backup before remote use. None of those deployment controls should be assumed present. Keep the default loopback boundary and use only synthetic or approved nonsensitive data until a separately reviewed deployment design exists.

### 3.5 Permit Intelligence collector and analysis runtime

Permit Intelligence is developed in the Observatory domain but has a distinct private runtime and SQLite-backed collection workflow. Existing code includes source adapters, record/document inventory, document classification, RAI extraction/reconciliation, party relationships, evidence claims, spatial enrichment, change detection, opportunity scoring, snapshots, reports, dashboard/API utilities, CLI and scheduling.

**Verified deployment status:** repository evidence and prior private-runtime inspection establish local/private operation, not a public multi-tenant service. The Cloudflare inventory did not identify an Observatory-specific Worker, Pages Function binding, Access application, or public API route. No public connection to the private collector database is established.

Operational facts still requiring direct private-host verification before calling this service production-ready:

- Exact process/service identity and startup/restart behavior.
- Database path, schema version, write ownership and concurrent access model.
- Source-specific scheduler state and last successful run per adapter.
- Backup job, backup destination, retention, and tested restore.
- Log rotation, error alerting, disk capacity and source-health alerts.
- Inbound/outbound firewall and tunnel boundaries.
- API/dashboard authentication and authorization.
- Recovery procedure and last successful recovery test.

Do not publish private hostnames, filesystem paths, service names, dashboard ports, credentials, tunnel routes, or raw operational logs in public documentation.

## 4. Cloudflare control-plane observations

Read-only Cloudflare inspection on 2026-12-15 found:

- One active `zqmlabs.com` zone.
- Pages project `zqmlabs-site` with production Git deployments disabled and preview deployments disabled.
- Four deployed Workers in the account; none was named for Observatory.
- No Cloudflare Access application matching Observatory or an Observatory-specific hostname/path was returned.
- No Worker route for `zqmlabs.com/observatory/*` was present.
- The deployed subdomain router is configured on `api.zqmlabs.com/*`; its architecture is unrelated to the Observatory static route and must not be repurposed as an Observatory API without a separate design and approval.

These observations establish configuration at the time of inspection. They do not establish traffic, private-host state, or absence of all possible external services. A Worker route inventory is not a substitute for inspecting every origin or DNS record.

## 5. CI, QA, and release-integrity services

| Capability | Existing evidence | What it does not prove |
| --- | --- | --- |
| Observatory unit/product validation | GitHub workflows for tests, product bundle validation, source-rights and source-access contracts | Live source correctness or release authorization |
| QGIS dataset QA | Read-only pinned CLI handoff against synthetic fixture | A deployed QGIS server |
| GeoParquet + DuckDB Spatial | Pinned conversion/query/aggregate handoff with synthetic data | Persistent analytical warehouse |
| PostGIS handoff | Disposable database validation and RLS cookbook integration | Production PostGIS service, tenant model or backups |
| Source-rights/product validators | Structural checks over declared evidence and intended operations | Legal interpretation, privacy safety or scientific validity |
| Signed release attestations/history | Local/CI signing and verification tools | Independent external trust anchor or clean-host disaster recovery |
| Publisher release manifest | Pinned source revisions and selected-file asset inventory | Proof of current live byte parity without a live artifact comparison |

CI handoffs should become reusable, versioned adapter contracts. They must not be described as production services.

## 6. Security and data-boundary assessment

### 6.1 Boundaries to preserve

1. Public Pages serves only approved static assets and public content.
2. Private collector databases, logs, source archives, runtime configuration and internal dashboards remain private.
3. The local Python project service remains loopback-only until a separate production threat model, identity design and operational plan are approved.
4. Customer uploads and field observations remain tenant/workspace-scoped; public agency records and customer-provided records must not be silently mixed.
5. No individual tracking, private enrichment, child-identifying data, private-account monitoring, or credentialed-source collection is introduced.
6. The public API must expose a minimized, reviewed product projection—not a direct database proxy or private dashboard.

### 6.2 Material gaps / unknowns

- No Observatory-specific Cloudflare Access app or public API route was observed.
- No production deployment of the five-workspace React application was observed.
- No production deployment of the optional Python project service was documented.
- No publicly reachable Permit Intelligence API was observed.
- No dedicated Observatory PostGIS/GeoServer/OGC/COG service was observed.
- No independent external release-history anchor was established.
- Backup/restore, alerting, source scheduler health, retention and recovery evidence for the private collector remain to be verified from the private host.
- The public static snapshot's rights status and mixed demo/live semantics remain release blockers for unrestricted data redistribution.

### 6.3 Monitoring documentation is not monitoring evidence

The publisher repository contains a monitoring setup guide describing possible UptimeRobot, Sentry, Cloudflare Analytics and security-audit configuration. A setup guide is not proof those monitors are configured, receiving telemetry, or alerting. Record each monitor only after checking its account-side configuration and a successful test notification.

## 7. Target deployment architecture

Use three explicit planes:

### Public presentation plane

- Static site and static approved Observatory product snapshots on Cloudflare Pages.
- Public routes render only signed/reviewed product versions.
- No access to private collector or project databases.
- Public status displays source date, snapshot date, coverage scope, known gaps, and correction history.

### Authenticated application plane

- Dedicated Observatory application/API with Cloudflare Access or another explicit identity provider.
- User/session identity, roles, organization/tenant boundaries, project permissions, audit events, quotas, and revocation.
- API reads from curated product/query services, not private SQLite files or the collector's local dashboard.
- Separate read and write scopes; all write actions carry actor, timestamp, reason and idempotency key.

### Private collection and processing plane

- Source-specific collectors and schedulers.
- Durable run ledger and source health.
- Raw/source-preserving evidence store, normalized record/event/document store, spatial database/object store, and derived intelligence layer.
- Queue-backed, resource-limited document/GIS processing.
- Private admin operations, logs, secrets and backups.
- Controlled publishing pipeline exports reviewed projections into the public presentation plane.

Do not split logical services into separate infrastructure merely to match the diagram. A modular application and a few well-defined deployment units are preferable until measured load, reliability, or isolation requirements justify more.

## 8. Recommended stabilization sequence

### S0 — establish operational truth

- Verify the deployed public artifact against the release manifest and compare the live Observatory assets with the source commit.
- Correct the contradiction between the main repository's old “not live” scope/roadmap wording and the separate static public dashboard.
- Freeze the static snapshot's license/provenance status; do not expand its distribution.
- Produce a private operations worksheet for the collector, database, scheduler, backups, logs, firewall, and recovery evidence.

### S1 — establish canonical application integration

- Decide whether the five-workspace app is the future Observatory UI or remains an analyst-only tool.
- Define a versioned API contract between the UI and curated data services.
- Keep project sync API separate from Permit Intelligence read API.
- Define user, organization, tenant, and project authorization before remote project sync.

### S2 — make data operations durable

- Establish authority/source registry and adapter-run ledger.
- Define raw evidence retention and document object storage with hash/provenance.
- Define PostGIS and object-store architecture only after access, rights, backup and cost reviews.
- Add queue-based conversion/extraction with strict resource limits.

### S3 — secure and operationalize

- Threat model each plane and trust boundary.
- Deploy identity, access, secret management, encryption, backups, alerting, rate limits and audit logs.
- Test backup restore, tenant isolation, API authorization, and incident recovery.
- Establish independent release anchoring and clean-host verification.

### S4 — publish controlled products

- Publish only a minimized, rights-cleared, privacy-reviewed product projection.
- Verify artifact parity, provenance labels, source date, coverage, freshness and corrections.
- Maintain rollback and correction history.

## 9. Evidence and confidence convention

This inventory uses four evidence classes:

- **Observed in repository:** code, config, workflow or documentation exists at the cited revision.
- **Observed in Cloudflare:** control-plane configuration or deployment metadata returned during the 2026-12-15 read-only inspection.
- **Documented but not operationally verified:** a runbook or setup guide describes a control but no live test/configuration was checked.
- **Proposed / unknown:** future design or a fact requiring access to the private runtime or a live artifact check.

A successful build, test, API response, or Cloudflare deployment status proves only the operation it reports. It does not prove a whole service is secure, current, complete, accurate, or approved for publication.

## 10. Next evidence requests

The remaining private-runtime checks cannot be established from public repository contents or the Cloudflare control plane. The next private-host audit should collect only sanitized evidence:

1. Service inventory and process status (service identity, version, startup mode; redact host/path details).
2. Database metadata (schema version, row counts by table, integrity check, last write; no permit payloads or personal fields).
3. Scheduler ledger (adapter name, last attempt, last success, counts, failure class, next scheduled run).
4. Backup inventory (timestamp, size, hash, retention class) and a restore test into an isolated scratch location.
5. Authentication/access configuration summary (mechanism and scope, no tokens or secret values).
6. Log/monitoring configuration and a synthetic test alert.
7. Network exposure summary (loopback/private/tunnel/public classification; no private IPs or tunnel identifiers).
8. Collector-to-publication export trace proving only approved, minimized assets reach the publisher.

No private-host command, production change, deployment, data refresh, or publication was performed as part of this inventory.
