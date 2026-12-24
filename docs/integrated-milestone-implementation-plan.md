# Integrated Milestone Implementation Plan

**Date:** 2026-12-15  
**Status:** Draft  
**Repository:** ZQM-Computing/zqm-observatory  
**Related:** docs/product-requirements-specification.md, docs/canonical-architecture-service-contracts.md, MASTER_SUMMARY_OF_FINDINGS.md  
**Milestone target:** Florida intelligence workspace (integrated vertical slice)

---

## 1. Purpose

Defines the dependency graph, repository assignments, tests, security gates, and release criteria for delivering Milestone 1 — one end-to-end Florida intelligence workspace workflow.

Executes the architectural brief's 6-stage sequence across three repositories:

- `zqm-observatory` — Stages 1–4 (branch reconciliation, data contracts, source registry, integrated workspace)
- `zqmlabs-site` — Stage 5 (public presentation and application integration)
- `zqm-labs` — Stage 6 (controlled assembly, validation, release)

No production deployment, public data refresh, merge, or infrastructure expansion is authorized by this plan.

---

## 2. Execution Sequence (6 Stages)

| Stage | Work | Repository | Depends on |
|---|---|---|---|
| 1 | Branch reconciliation and stabilization | zqm-observatory | — |
| 2 | Canonical data, evidence, and service contracts | zqm-observatory | Stage 1 |
| 3 | Source registry and first operational connectors | zqm-observatory | Stage 2 |
| 4 | Integrated workspace and search experience | zqm-observatory | Stage 3 |
| 5 | Public presentation and application integration | zqmlabs-site | Stage 4 |
| 6 | Controlled assembly, validation, and release | zqm-labs | Stage 5 |

## 3. Stage 1 — Branch Reconciliation and Stabilization (zqm-observatory)

### Objectives — Stage 1

- Synchronize local clone with GitHub upstream
- Remediate exposure-classification findings
- Establish canonical branch structure

### Tasks — Stage 1

| # | Task | Details | Verification |
|---|---|---|---|
| 1.1 | Fetch all remote branches | `git fetch --all --prune` | All 29 remote-tracking branches present |
| 1.2 | Fast-forward local `main` | `git checkout main && git merge --ff-only origin/main` | Local `main` == `origin/main` |
| 1.3 | Decide on exposure-classification file | Commit `docs/exposure-classification-2026-12-15.md` as review record or move to private storage | File either committed or removed from working tree |
| 1.4 | Remediate finding #1 — public page UNDECIDED data | Remove `zqmlabs.com/observatory` data endpoints or obtain license decision + update page copy | Page no longer serves UNDECIDED data while denying publication |
| 1.5 | Remediate finding #2 — demo fixture PII | Move `permit-intelligence/data/fixtures` and `fixtures_live` to private working storage | Public tree contains no individual-level records |
| 1.6 | Remediate finding #4 — synthetic `live: true` flags | Fix `data/observatory/layers/*.geojson` envelope or split demo/live layers | No synthetic geometry presented as live |
| 1.7 | Resolve missing `docs/FULL_HISTORY.md` | Create or remove the reference in `history.py` | No broken doc references |
| 1.8 | Establish Phase A branch | `git checkout -b phase-a-stabilization` from `developing/permit-intelligence` | Branch exists with stabilization work |

### Status — Stage 1 as of 2026-12-23

- Remote-tracking branches: 59 (task 1.1's 29 is stale).
- Local `main`: `0e4e32f`, 1 commit behind `origin/main` `09bf660`; not synced.
- No `phase-a-stabilization` branch; task 1.8 is not started.
- `docs/exposure-classification-2026-12-15.md` is untracked; task 1.3 is not complete.
- Tasks 1.4–1.7 have no completion evidence in this pass. Do not mark Stage 1 complete.
- Exit criteria are not met: clone not synced, exposure status unresolved, Phase A branch absent.
- This status note does not authorize a merge, deployment, or provisioning.

### Exit criteria — Stage 1

- Local clone fully synced with GitHub
- No untreated exposure-classification findings
- Phase A branch created

## 4. Stage 2 — Canonical Data, Evidence, and Service Contracts (zqm-observatory)

### Objectives — Stage 2

- Implement canonical data model entities
- Define API contracts (public, workspace, private collection, identity)
- Implement evidence lineage tracing

### Tasks — Stage 2

| # | Task | Details | Verification |
|---|---|---|---|
| 2.1 | Implement authority and source entities | Database tables + registry UI/schema | Authorities and sources queryable |
| 2.2 | Implement permit, event, document entities | Core permit intelligence data model | Permits, events, documents linked to authorities/sources |
| 2.3 | Implement evidence_claim and relationship entities | Evidence graph nodes and edges | Claims traceable to source documents |
| 2.4 | Implement workspace, project entities | Account-backed workspace model | Workspaces creatable and queryable |
| 2.5 | Define public API contract | `/api/search`, `/api/place/{id}`, `/api/permit/{id}`, `/api/document/{id}`, `/api/evidence/{id}` | API endpoints respond with correct shapes |
| 2.6 | Define workspace API contract | `/api/workspaces`, `/api/workspaces/{id}/layers`, `/api/workspaces/{id}/alerts`, `/api/reports/{id}` | Workspace CRUD operations functional |
| 2.7 | Implement evidence panel flow | Original source → normalized record → related entities → derived findings → confidence/limitations | Evidence traceable end-to-end for Florida pilot data |
| 2.8 | Add unit tests for data model | Tests for entities, relationships, evidence chain | Test suite passes |
| 2.9 | Add security gate — data boundaries | Public/internal/customer/project separation enforced | No cross-tenant data leakage in tests |

### Exit criteria — Stage 2

- Canonical data model implemented and tested
- API contracts defined
- Evidence lineage verified for Florida pilot data
- Security gates pass

## 5. Stage 3 — Source Registry and First Operational Connectors (zqm-observatory)

### Objectives — Stage 3

- Build source registry with coverage states
- Implement first operational connectors (Florida WMD permit + one SIGINT source)
- Establish collection health monitoring

### Tasks — Stage 3

| # | Task | Details | Verification |
|---|---|---|---|
| 3.1 | Implement source registry | Authority/source entries with coverage states (`not_discovered`…`failed`) | Registry queryable; coverage states assignable |
| 3.2 | Implement source adapter contract | Discovery, access method, permissions, rate limits, original preservation, update detection, redistribution rights, failure reporting | Adapters conform to contract |
| 3.3 | Implement first OSINT connector | Florida WMD permit adapter (reuse existing 5 adapters) | Permit metadata collection operational for pilot district |
| 3.4 | Implement first SIGINT connector | One public procurement or page-change source (replace `fetch_procurement_opportunities()` `NotImplementedError`) | Live SIGINT collection operational for one source |
| 3.5 | Implement collection health monitoring | `monitor_runs` table; status (ok/failed/partial); error logging; never silent | Collection failures visible and recorded |
| 3.6 | Implement coverage measurement | Coverage state per source/jurisdiction/program/permit type | Coverage gaps visible |
| 3.7 | Add connector tests | Tests for adapter contract, collection health, coverage | Connector test suite passes |
| 3.8 | Add security gate — source rights | Source rights register decision enforced per use type | No unauthorized redistribution in tests |

### Exit criteria — Stage 3

- Source registry operational with coverage states
- At least one OSINT and one SIGINT connector operational
- Collection health monitoring and coverage measurement working
- Source rights enforced

## 6. Stage 4 — Integrated Workspace and Search Experience (zqm-observatory)

### Objectives — Stage 4

- Build integrated workspace UI (maps, searches, records, feeds, analysis, documents, reports)
- Implement universal discovery search
- Implement evidence panel UI

### Tasks — Stage 4

| # | Task | Details | Verification |
|---|---|---|---|
| 4.1 | Build workspace shell | Customizable workspace combining maps, searches, records, feeds, analysis, documents, reports | Workspace loads and renders |
| 4.2 | Implement universal discovery | Search across GEOINT, OSINT, SIGINT, Permit Intelligence, Environmental, Situational | Search returns cross-domain results |
| 4.3 | Implement map view | Geographic features and source-backed records on map | Map displays permit, parcel, infrastructure layers |
| 4.4 | Implement record view | Permit details, events, documents, evidence panel | Record detail page functional |
| 4.5 | Implement workspace persistence | Save research, custom layers, projects, monitoring alerts | Workspace state persists across sessions |
| 4.6 | Implement report generation | Reproducible report with source citations and limitations | Reports generate and export |
| 4.7 | Implement monitoring subscriptions | Subscribe to permitted updates; receive notifications | Alerts fire on detected changes |
| 4.8 | Add workspace tests | UI and integration tests for workspace flows | Test suite passes |
| 4.9 | Add security gate — access control | Optional accounts; required for persistent features | Public browsing works without account; workspace requires login |

### Exit criteria — Stage 4

- Integrated workspace operational for Florida pilot
- Universal discovery returns cross-domain results
- Evidence panel UI renders end-to-end evidence chain
- Workspace persistence and alerts functional

## 7. Stage 5 — Public Presentation and Application Integration (zqmlabs-site)

### Objectives — Stage 5

- Integrate Observatory workspace into public site
- Address publication-gate findings
- Present public discovery layer

### Tasks — Stage 5

| # | Task | Details | Verification |
|---|---|---|---|
| 5.1 | Integrate workspace into zqmlabs-site | Public-facing Observatory page on `zqmlabs.com/observatory` | Page loads and integrates workspace |
| 5.2 | Resolve publication-gate failure | Remove UNDECIDED data endpoints or obtain license decision + update page copy | Page serves only authorized data |
| 5.3 | Present public discovery layer | Open search, maps, public information without account | Public access works unauthenticated |
| 5.4 | Present account gateway | Optional sign-in for persistent features | Account creation and login functional |
| 5.5 | Add integration tests | End-to-end tests for public presentation | Integration test suite passes |

### Exit criteria — Stage 5

- Public Observatory page integrated and functional
- Publication-gate findings resolved
- Public discovery layer accessible without account

## 8. Stage 6 — Controlled Assembly, Validation, and Release (zqm-labs)

### Objectives — Stage 6

- Controlled assembly of all components
- Validation against release criteria
- Controlled release decision

### Tasks — Stage 6

| # | Task | Details | Verification |
|---|---|---|---|
| 6.1 | Assembly of all stages | Components from Stages 1–5 assembled | Full system builds and runs |
| 6.2 | Validation against Milestone 1 criteria | 10 acceptance criteria tested end-to-end | All 10 criteria pass |
| 6.3 | Security validation | Data boundaries, source rights, access control | Security audit passes |
| 6.4 | Release integrity | Sign release attestation, create checkpoint | Attestation signed; checkpoint created |
| 6.5 | Controlled release decision | Go/no-go based on validation results | Release authorized or deferred |

### Exit criteria — Stage 6

- All Milestone 1 acceptance criteria pass
- Release integrity artifacts signed
- Controlled release decision documented

## 9. Tests and Security Gates

### Test categories

| Category | Scope | Location |
|---|---|---|
| Unit tests | Data model, adapters, evidence chain, scoring | `tests/`, `permit-intelligence/tests/`, `apps/map-explain/tests/` |
| Integration tests | Workspace flows, API contracts, collection health | `tests/`, `apps/map-explain/tests/` |
| Security tests | Data boundaries, source rights, access control | `tests/test_validate_source_rights.py`, new security test suite |
| Release integrity tests | Attestation signing, checkpoint verification | `tests/test_release_attestation.py`, `tests/test_verify_history_checkpoint.py` |

### Security gates (must pass before Stage 6)

| Gate | Requirement |
|---|---|
| Data boundary separation | Public/internal/customer/project data logically separated; no cross-tenant leakage |
| Source rights enforcement | Capture/transformation/display/redistribution rights checked per source; `null` = blocked |
| Access control | Optional accounts for browsing; required for persistent features; role-based access enforced |
| Release integrity | Signatures and hashes verified; checkpoints created; fail-closed on verification failure |
| Publication gate | No data published with `license: UNDECIDED`; all public data has explicit license decision |

---

## 10. Release Criteria for Milestone 1

| Criterion | Definition |
|---|---|
| All 10 acceptance criteria pass | End-to-end Florida workspace workflow verified |
| Source registry operational | Coverage states assigned; at least one OSINT + one SIGINT connector |
| Evidence lineage verified | Original source → normalized → related → derived → confidence/limitations traceable |
| Security gates pass | Data boundaries, source rights, access control, release integrity |
| Publication gate resolved | No UNDECIDED data served publicly; license decisions documented |
| Tests pass | Unit, integration, security, release integrity suites green |
| Release artifacts signed | Attestation signed; checkpoint created and verified |

---

## 11. Repository Assignments Summary

| Repository | Stages | Primary deliverables |
|---|---|---|
| `zqm-observatory` | 1–4 | Branch reconciliation, canonical contracts, source registry, connectors, integrated workspace |
| `zqmlabs-site` | 5 | Public presentation, publication-gate remediation, public discovery layer |
| `zqm-labs` | 6 | Controlled assembly, validation, release integrity, release decision |

---

## 12. Reuse Guidance

Reuse existing work where it satisfies requirements; do not duplicate:

- Permit Intelligence collectors (5 Florida WMD adapters, polite collection contract)
- Five-workspace spatial application (`apps/map-explain/`)
- Source-rights register (`config/source-rights.json`)
- Release integrity tooling (`scripts/sign_release_attestation.py`, `create_history_checkpoint.py`, etc.)
- PR #93 blueprint (reconciled, not replaced)
- PRs #90 and #92 (remain subject to existing review and dependency sequence)

---

## 13. Open Items for Design Review

1. Confirm repository access and CI configuration for `zqmlabs-site` and `zqm-labs`
2. Determine initial SIGINT source for Stage 3 (procurement, page-change, hiring, or press release)
3. Confirm human-review threshold definition for Stage 2 security gates
4. Set release criteria thresholds (e.g., minimum coverage %, minimum connector count)
| 6 | Controlled assembly, validation, and release | zqm-labs | Stage 5 |
