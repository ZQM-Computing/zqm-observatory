# Production readiness assessment — ZQM-AI-Council / zqm-multiagent

**Assessment date:** 2026-12-16  
**Repository:** [ZQM-Computing/zqm-multiagent](https://github.com/ZQM-Computing/zqm-multiagent)  
**Default branch:** `main`  
**Current commit inspected:** `982d3c27f6720a000af65e25fee3fc848acdacb6`  
**Repository state:** Unarchived (verified from GitHub repository metadata).  
**Disposition:** **NOT READY for public or production network deployment.** Continue bounded remediation and local validation; do not expose the current API.

## Executive assessment

Unarchiving restored the repository to active GitHub operation. It did not make the software production-ready. The repository currently combines a local Ollama deliberation engine, Windows/PowerShell orchestration scripts, a FastAPI service, and a separately described agent toolkit. The README describes four councils × eight role slots, but the implementation uses role labels such as `council-01` through `council-32`; these are simulated role slots, not evidence of 32 independently authenticated agent identities.

The checked-in release workflow is a placeholder. No Dockerfile or Compose manifest was found at repository root. The API defaults to binding `0.0.0.0`, has no visible authentication dependency on its API-key setting, and exposes mutating/tool endpoints. Two security workflows last observed for the inspected main commit failed. The CI workflow exists but the inspected commit had no reported successful CI run in the fetched workflow-run set. These are release blockers.

## Verified repository facts

- GitHub repository metadata: `archived=false`; private repository; default branch `main`.
- Main head at inspection: `982d3c27f6720a000af65e25fee3fc848acdacb6`.
- Main branch was reported as `protected=false` by the branch listing.
- Release `v0.1.0` exists (published 2026-08-08) but has no release assets.
- Two open Dependabot pull requests update `actions/setup-go` and `actions/setup-node`.
- Workflows present: CI, Release, Security Scan, Supply Chain Security Scan, Test, and Fulfill.
- `.github/workflows/release.yml` only prints `Release workflow placeholder`; it does not build, attest, publish, or deploy an artifact.
- No root `Dockerfile` or `docker-compose.yml` was found.
- README installation assumes a Windows virtual environment and a local Ollama service at `127.0.0.1:11434`.
- `council_engine.py` defaults to local Ollama and assigns 32 role IDs across four councils. `run_council.ps1` calls `openclaw agent --agent <role-id>`; actual configured agent identities and deployment are not proven by those strings.
- The FastAPI service exposes health, generation, agent, RAG, tool, workflow, council, model, board, and cache endpoints.

## Release blockers

### P0 — API authorization and dangerous endpoints

1. `config.py` defines `API_KEY`, but the inspected `service.py` does not apply an authentication dependency or middleware to protect API routes.
2. `/tool` exposes `write_file`, `list_directory`, and `execute_code` through request-selected tool names. Path validation in `read_file`/`write_file` is not equivalent to API authorization. `list_directory` directly calls `os.listdir(path)` on the caller-supplied path without the same safe-root check.
3. `/council/topic` mutates persistent board state; `/council/round` starts model execution; `/cache/clear` mutates service state. These routes have no visible authorization gate in the inspected service.
4. The application binds to `0.0.0.0` by default. CORS origin restrictions are not authentication and do not prevent direct non-browser API clients.
5. Do not deploy this service on a public or shared network until all routes have explicit authentication, authorization, request limits, safe tool policy, audit logging, and security regression tests. Disable or remove remote filesystem/write/code-execution capabilities unless there is a separately isolated, authenticated, least-privilege execution design.

### P1 — API correctness and runtime reliability

- `/agent/chat` and `/agent/tool` currently return placeholder echo responses rather than actual agent execution.
- `/rag` currently returns a placeholder answer assembled from retrieved context rather than a verified model-generated response.
- Request models need explicit validation limits for prompt sizes, document counts, token budgets, round counts, timeouts, and concurrency.
- `RAGRequest.documents` uses a mutable list default; replace with a factory.
- Health semantics need dependency-aware readiness/liveness separation. The health response should not disclose sensitive runtime/model inventory to unauthenticated callers.
- The board state requires concurrency control and durable, tested persistence/backup/restore semantics before multi-worker deployment.
- Confirm that the PowerShell/OpenClaw orchestration path and the FastAPI/Ollama path are intentional, supported deployment modes rather than competing/legacy implementations.

### P1 — Reproducible build and release engineering

- Replace the placeholder release workflow with a versioned build, test, SBOM, provenance/attestation, artifact publication, and release verification pipeline.
- Pin third-party GitHub Actions to immutable commit SHAs, including checkout/setup actions.
- Add deterministic dependency locking and hash verification. Current `requirements.txt` contains comments only; project dependencies are declared in `pyproject.toml` with several unconstrained version ranges.
- Resolve the `zqm-intel-platforms>=0.1.0` dependency to its authoritative repository/package name and verify package availability, provenance, licensing, and compatibility.
- Add an actual supported deployment target and infrastructure definition only after the runtime architecture is selected. Do not assume a cloud container can reach a workstation-local Ollama instance.
- Add a tested configuration/secrets contract, TLS termination, network policy, resource quotas, structured logs, metrics, traces, backups, and rollback procedure.

### P1 — CI and security validation

- The inspected main commit's Security Scan and Supply Chain Security Scan runs (2026-10-20) both concluded `failure`. This historical failure is not evidence of current code failure, but it must be diagnosed and superseded by successful current-head runs.
- The fetched workflow-run set did not show a successful CI run for the inspected commit. Trigger/reconcile a fresh CI run after dependency and test setup is verified.
- The CI workflow installs `requirements.txt` and then the project dependencies; tests include `tests/test_security.py`. The test suite needs API-level tests that prove unauthorized requests are rejected and dangerous routes are inaccessible by default.
- The current security tests check CORS configuration and local path traversal but do not establish route authentication/authorization, remote caller isolation, abuse limits, or operational hardening.
- Main branch protection was reported false. Establish appropriate branch protection and required checks before production releases, consistent with ZQM release governance.

## Required acceptance gates

1. Select and document the authoritative runtime: local/private homelab service, private network service, or cloud-hosted control plane with a separately secured model backend.
2. Implement authentication and per-route authorization; prove deny-by-default with integration tests.
3. Remove/disable unauthenticated file, directory, write, code-evaluation, board mutation, and cache mutation endpoints.
4. Add input/resource bounds, concurrency safety, audit trail, and durable state recovery tests.
5. Lock dependencies; resolve package provenance/licensing; pin Actions to immutable SHAs.
6. Make CI, Gitleaks, and supply-chain checks pass on the exact release candidate commit.
7. Add deployment manifests, environment validation, secret management, health/readiness checks, monitoring, backups, rollback, and an operator runbook.
8. Produce a signed/attested release artifact and verify it independently before staged deployment.
9. Validate local Ollama model availability, model/license provenance, inference capacity, network isolation, and degraded/offline behavior.
10. Human release approval remains required for production deployment; no release is authorized by this assessment.

## Next bounded work

- Diagnose historical failed Gitleaks and dependency audit runs using available run logs/check details; do not suppress findings without verification.
- Build an endpoint-to-permission matrix and implement deny-by-default auth before enabling any externally reachable service.
- Add API integration tests for every route and abuse case.
- Decide whether the production deliverable is the council CLI/PowerShell runner, the FastAPI service, or both as separate deployment profiles.
- Create a reproducible package and deployment path after the security boundary is settled.

## Non-actions

No code was changed in `zqm-multiagent`. No workflow was run or modified. No infrastructure, credentials, secrets, model runtime, network exposure, release, or production deployment was changed or activated by this assessment.


## Remediation work opened — 2026-12-16

A bounded security remediation branch and draft PR were created in the target repository:

- Branch: `security/deny-by-default-api-auth-2026-12-16`
- Draft PR: [#16 — enforce API authentication and restrict remote tools](https://github.com/ZQM-Computing/zqm-multiagent/pull/16)
- PR head at last readback: `514e65c6e3e36bc5682e128feda2699974deccf9`
- State: open, draft, unmerged.

Changes on the PR branch:
- API key authentication is required for all routes except low-disclosure `/health` and CORS preflight.
- Protected routes fail closed if no API key is configured; missing/invalid credentials are rejected.
- Health output no longer discloses model inventory, cache state, or limiter internals.
- Remote tool endpoint is limited to document search and safe-root reads; remote writes, directory listing, and code execution are disabled.
- Default service bind changed to loopback.
- Prompt/query lengths, RAG document count, similarity range, council rounds/context/timeouts, and summary length are bounded.
- Existing in-process API limiter is now applied to authenticated requests (100 requests per 60 seconds).
- Added security regression tests, test dependencies, CI test-dependency installation, README guidance, and `docs/API_SECURITY.md`.

Validation status:
- GitHub content API readback confirmed the branch changes and PR metadata.
- GitHub Actions run lookup and combined commit-status lookup returned no runs/status checks for the inspected PR head. CI is **unverified**, not passed.
- The repository's historical security workflow failures remain unresolved until current-head scans execute successfully.
- No local execution of the test suite was available through the connected GitHub integration; the tests are authored but not proven passing.

The original production blockers remain open: deployment architecture, dependency provenance, immutable action pins, branch protection, hardened ASGI ingress/TLS, secret lifecycle, durable state, observability, backup/restore, rollback, independent review, and human release approval. This remediation PR does not authorize merge or deployment.
