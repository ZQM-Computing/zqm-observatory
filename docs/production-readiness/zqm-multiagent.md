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

At the initial assessment, no code or workflow had been changed in `zqm-multiagent`. No infrastructure, credentials, secrets, model runtime, network exposure, release, or production deployment was changed or activated at that stage.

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

## Follow-up validation and remediation — 2026-12-16 (latest readback)

The earlier no-runs result was incomplete. A fresh Actions lookup for PR #16's original head `514e65c6e3e36bc5682e128feda2699974deccf9` returned three completed workflow runs:

| Workflow | Result | Evidence |
| --- | --- | --- |
| Security Scan | PASS | Gitleaks job completed successfully. |
| CI | FAIL | Documentation check and Python install/test job failed. |
| Supply Chain Security Scan | FAIL | pip-audit could not resolve the private `zqm-intel-platforms>=0.1.0` distribution from the public package index; this is a package-source/provenance blocker, not evidence of a reported CVE. |

Failure diagnosis:

- The documentation checker identified three stale sibling-workspace relative links in `INTEGRATION.md`: the wiki matrix, Hermes stability reference, and Universal Map integration guide.
- The Python CI job failed during `pip install -e ".[test]"`: setuptools refused implicit flat-layout discovery because the repository contains multiple top-level packages (`rag`, `agents`, `workflows`, `harmonics`).
- The supply-chain job successfully installed pip-audit and reported no known vulnerabilities in the first manifest audit, then failed while trying to resolve the private internal package from the public index.

Scoped fixes committed to PR #16 after the original failing run:

- `8959cfb` / `51a3ed7`: changed CI test dependency installation to install the declared public runtime dependencies and test tools without trying to build this multi-package repository as an editable distribution. The private internal dependency is explicitly excluded from this test-install step; private-source integration validation remains a separate release gate.
- `398ec92`: replaced the two verified sibling-repository links with canonical GitHub file links and removed the unverifiable historical Hermes stability-file link, noting that its current tracked location remains unresolved.
- `ae601c0`: narrowed remote `read_file` access to Markdown documentation under `docs/` plus root `README.md` and `INTEGRATION.md`; rejects traversal, backslash paths, symlinks, source/config files, and `.env` access.
- `3a00683`: added API regression tests for permitted documentation reads and denial of `.env`, source/config files, and traversal paths.
- `2903473`: clarified the private dependency exclusion in CI.

Current validation state:

- Latest PR head readback: `2903473f30a96f1c8b8401da69daa90d923269c7`; PR #16 remains open, draft, and unmerged.
- Readback confirms the remote-document guard and tests are present, the CI requirements generator uses newline separators, and the three original broken relative links are gone.
- No workflow runs were returned for the latest remediation commits. The fixes are therefore **not yet validated by CI**; the prior failed runs are still the only completed evidence.
- Security Scan passed on the original PR head, not on the latest head.
- Supply-chain validation remains blocked until the private dependency is resolved and audited from its authoritative source.
- Main remains unprotected (`protected=false`; required status checks disabled). An attempt to read branch protection through the administration endpoint was denied by the connected integration, but the branch listing itself reports protection disabled.
- Production deployment remains unauthorized. No merge, branch-protection change, secret rotation, network exposure, or deployment was performed.

Next acceptance steps:

1. Obtain a fresh CI run on the latest PR head and resolve any new test failures.
2. Audit `zqm-intel-platforms` from its private source and establish immutable source/version provenance; do not suppress the failed dependency resolution.
3. Re-run Gitleaks and supply-chain scans on the latest head.
4. Complete independent review of the full route authorization surface, especially workflow/council/cache mutations and remote-read policy.
5. Establish required branch protection through an authorized owner path, then require human approval of a specific release candidate.

## Latest dependency and CI follow-up — 2026-12-16

Further remediation commits and run evidence supersede the previous latest-head line:

- Latest `zqm-multiagent` PR #16 head: `989842476be2183beb562a1232b6f90604fa229a`; still open, draft, and unmerged.
- Security Scan on that exact head: **PASS** (Gitleaks).
- Documentation job on that exact head: **PASS**.
- CI on the previous head `4acb5c1` remained in progress while a focused test-dependency installation was prepared. On latest head `9898424`, the documentation and detect jobs have passed; the Python install/test job is running. No test result is claimed yet.
- Supply Chain Security Scan on that exact head: **FAIL** because pip-audit cannot resolve `zqm-intel-platforms>=0.1.0` from the public package index. This remains a source/provenance failure, not a vulnerability finding.
- The prior CI attempt at `004a2f3` failed because `localai-python-client` is unavailable from the configured package index. Repository code search did not find references to that client; the dependency declaration was removed from `pyproject.toml` in commit `4acb5c1`. The current CI run is the first validation of that correction.
- The docs checker now passes after the stale sibling-workspace links were corrected.

Private dependency source review:

- `ZQM-Computing/zqm-intel` is a private repository; its `pyproject.toml` declares distribution `zqm-intel-platforms` version `0.1.0`, which matches the consuming requirement.
- Its inspected main head is `c07ea7c6a2ca9f49a6d500ccfff8537122a8431b`. The branch listing reports `protected=false`.
- The source repository's latest inspected CI, Tests, and Supply Chain Security Scan runs all concluded **failure** (run IDs `46348754163`, `46348754081`, and `46348754220`). Detailed job logs were not available through the connected integration, so causes remain unknown.
- Code search against the consumer's default branch did not find import references to `zqm-intel-platforms`; the dependency is declared and described in README, but runtime integration is not yet demonstrated. Do not remove or bypass the dependency merely to make the consumer audit green. Reconcile intended usage, private distribution delivery, source pinning, and the source repository's failing gates.

Latest known remediation commit sequence includes:

- `ae601c0`: remote documentation-only read boundary.
- `3a00683`: remote read and request-limit regression tests.
- `2903473`: CI public-dependency filtering and docs link fixes.
- `004a2f3`: standard-library dependency-name filtering (the preceding attempt failed because `packaging` was not installed in the runner).
- `4acb5c1`: remove the unavailable, unreferenced `localai-python-client` dependency.
- `17de98b` / `9898424`: declare only the test suite's required runtime packages in the test extra and have CI install that focused set, avoiding a slow full production dependency install during security regression tests.

No merge, release, or deployment has occurred. Continue to require exact-head CI, security and supply-chain passes, independent review, and explicit human release approval.

### Current-head follow-up — 2026-12-16 06:12Z

- Exact PR head: `989842476be2183beb562a1232b6f90604fa229a`.
- Security Scan: **PASS**.
- Supply Chain Security Scan: **FAIL** on the private `zqm-intel-platforms>=0.1.0` package resolution. This remains a blocker.
- CI: docs and detection jobs **PASS**; Python test job is **in progress**. The focused test dependency workflow change is not yet validated by a completed test result.
- The current PR remains draft and unmerged. No release or deployment authorization is implied.

## Follow-up execution — CI validation and shared dependency provenance (2026-12-16)

### Multiagent security candidate

- PR #16 latest head after remote tool argument hardening: `c83369b885d076ef844a547481c327aae2b8100d`.
- The immediately preceding head `989842476be2183beb562a1232b6f90604fa229a` completed CI successfully:
  - Documentation check: pass.
  - Detection job: pass.
  - Python security/regression suite: **51 passed**.
  - Gitleaks: pass.
  - Supply-chain scan: fail at dependency resolution for private `zqm-intel-platforms>=0.1.0`; pip-audit reported no known vulnerabilities for the resolvable public requirements before failing to resolve the private package.
- Additional hardening on `c83369b` bounds the only remotely enabled tool arguments: `read_file` accepts only a filepath up to 512 characters; `search_documents` accepts only a query up to 8,000 characters. Unexpected keys and oversized values return 422.
- Fresh CI, Gitleaks and supply-chain workflows for `c83369b` were queued/in progress at the last read. Do not inherit prior-head passes as proof for the new head.
- PR #16 remains draft/open/unmerged. No production release.

### Shared package source repository: `ZQM-Computing/zqm-intel`

- Package metadata identifies distribution `zqm-intel-platforms`, version `0.1.0`, Python 3.11+, under a private source repository.
- Inspected source main commit: `c07ea7c6a2ca9f49a6d500ccfff8537122a8431b`.
- No GitHub Releases were present at inspection; package distribution is not yet demonstrated through a versioned release artifact or private Python index.
- A current scheduled supply-chain scan on that source commit (run `49286608482`, 2026-12-14) passed. The earlier 2026-11-30 push-triggered CI/test failures had no runner assigned and no retained job logs; they are not evidence of code test failures.
- Draft source PR #15: [CI install and test dependency repair](https://github.com/ZQM-Computing/zqm-intel/pull/15), head `56bd4fe15dc610d1842aaf25cf8822b8c28285ab`.
  - CI Python job: pass, **13 tests passed**.
  - Dedicated Tests workflow: pass, **13 tests passed**.
  - Supply-chain scan: pass.
  - Workflow changes install the package and its declared `dev` extra before pytest, making the `src/` package importable and ensuring pytest is present.
  - PR #15 remains draft/open/unmerged; no changes have been merged to source main.
- Source package's own supply-chain scan is positive evidence for its declared public dependencies, but it does not solve installation by the private consumer.

### Distribution decision — still blocked

The consumer currently declares `zqm-intel-platforms>=0.1.0` as a normal PyPI-style dependency. The private source repository has no published wheel/index entry, so a standard pip/pip-audit resolver cannot retrieve it. GitHub's official registry support list does not include Python/PyPI packages; GitHub Packages is therefore not a direct native private-PyPI solution. See GitHub's [supported package formats](https://docs.github.com/en/packages/learn-github-packages/introduction-to-github-packages) and [private registry guidance](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/manage-your-dependency-security/configure-private-registries).

Possible supported paths:

1. Install from the private Git repository at an immutable commit, using a read-only GitHub credential available to CI/deployment.
2. Operate or select a private Python package index, subject to cost/security review.
3. Change the consuming integration contract only after confirming whether the package is actually imported and whether the current README's integration claims are accurate.

No credential was created, rotated, or added; no private repository was made public; no recurring service was provisioned. Do not silently exclude this dependency from supply-chain auditing or downgrade it to optional merely to obtain a green check. The source package must remain separately versioned, provenance-verifiable, and installable before the multiagent release gate can pass.

### Next validation

1. Obtain completed exact-head CI/security/supply-chain results for `c83369b`.
2. Review the source PR #15 checks after their successful runs; keep draft pending independent review.
3. Resolve the private dependency distribution path without weakening repository privacy or creating unapproved credentials/recurring spend.
4. Re-run consumer supply-chain validation using the approved distribution mechanism and immutable package provenance.

### Shared intelligence package security review — 2026-12-16

Static source review of `ZQM-Computing/zqm-intel` found a concrete credential-handling risk:

- Shodan API credentials are supplied as a query parameter; raw `requests` exception text can include the full request URL, potentially disclosing `SHODAN_API_KEY` in logs.
- The CLI exposed `--splunk-token`, placing a long-lived HEC credential in shell history and process arguments.
- Draft PR #16: [redact OSINT secrets and remove CLI token argument](https://github.com/ZQM-Computing/zqm-intel/pull/16), head `478903f326f0241477b4e4dfccd151a66aa48e37`.
- Proposed changes log only the exception class for Shodan failures and read the Splunk token from `SPLUNK_HEC_TOKEN` in the environment. Regression tests cover both controls.
- PR #16 is draft and its fresh workflows had not yet appeared at last read. No validation is claimed yet.
- Other inspected adapters use HTTPS endpoints and requests' default certificate verification with explicit timeouts. Configurable sink URLs still require deployment-time validation and trusted endpoint controls; no production integrations are approved.

The earlier CI/source PR #15 has completed all three workflows successfully on its exact branch head, including 13 tests in both Python jobs. It remains draft and unmerged.

## Latest exact-head results — 2026-12-16 06:20Z

### Multiagent PR #16

- Head: `c83369b885d076ef844a547481c327aae2b8100d`.
- CI: **PASS**; Python security/regression suite completed with 52 tests passing.
- Gitleaks Security Scan: **PASS**.
- Supply Chain Security Scan: **FAIL** only at resolving the private `zqm-intel-platforms>=0.1.0` distribution from the public package index. The scan had already reported no known vulnerabilities in the resolvable public dependencies.
- The latest remote tool parameter hardening is included in the passing test suite.
- PR remains draft/open/unmerged. No production release.

### Intelligence package PR #18

- Head: `2fe3cf079bdb49619380d6f80c502c4608d50756`.
- CI: **PASS**, 16 tests passed.
- Dedicated Tests workflow: **PASS**, 16 tests passed.
- Supply Chain Security Scan: **PASS**.
- Shodan exception log redaction, CLI removal of the SPLUNK token argument, and environment-based Splunk token loading are covered by tests.
- Ten non-fatal Python deprecation warnings remain in the checks.
- PR #18 is draft/open/unmerged. Earlier PR #15, #16, and #17 were closed as superseded; no source changes were merged or released.

### Distribution gate remains unresolved

The source package itself now has passing tests and supply-chain validation on its proposed security candidate, but the consumer's standard pip dependency still cannot resolve the private package. The consumer needs an approved, immutable distribution path and authenticated access strategy. No credentials, private index, recurring service, or release asset were created.

### Outstanding

1. Select and approve the private package distribution/access mechanism.
2. Re-run the consumer supply-chain scan after that mechanism is implemented and pinned.
3. Complete independent review of both draft PRs and then obtain explicit human merge/release approval.
4. Resolve branch protection and production deployment architecture separately; neither is changed by these PRs.

## Independent implementation review — 2026-12-16 (exact-head follow-up)

The two security PRs were re-inspected at their recorded candidate heads using GitHub file patches, current file readback, review-thread queries, and workflow-run evidence.

### Review coverage and status

- Multiagent PR #16, head `c83369b885d076ef844a547481c327aae2b8100d`: seven changed files inspected, including API middleware, request models, remote tool policy, tests, CI, dependency metadata, and integration documentation.
- Intel PR #18, head `2fe3cf079bdb49619380d6f80c502c4608d50756`: six changed files inspected, including Shodan logging, CLI credential handling, sink configuration tests, and both Python workflows.
- GitHub reports no submitted PR reviews and no inline review threads on either PR. This inspection is an internal static review, not an independent reviewer approval.
- Exact-head workflow runs were re-queried. Multiagent CI and Gitleaks pass; supply-chain audit fails at private package resolution. Intel CI, dedicated Tests, and supply-chain audit pass.

### Findings requiring follow-up

1. **Multiagent CI is a focused regression environment, not a full runtime-install validation.** The checked-in `requirements.txt` contains comments only. The PR's CI installs the `test` optional dependency list from `pyproject.toml`, but does not install the project or its complete declared runtime dependencies. The 52 passing tests are valid evidence for the tested code paths in that focused environment; they do not prove that a clean production installation resolves or imports every runtime dependency. This is separate from, and consistent with, the supply-chain failure on the private `zqm-intel-platforms>=0.1.0` dependency. Keep the full-install gate blocked until private distribution is approved and an install/smoke-test path is run against the complete manifest.

2. **API key strength is a deployment convention, not an enforced invariant.** The middleware fails closed when `API_KEY` is empty and compares supplied values using `hmac.compare_digest`, but accepts any non-empty configured value, including a weak or short secret. Documentation says to use a high-entropy key, but the service does not enforce a minimum length or reject whitespace-only/low-entropy configuration. Add a configuration validation gate and tests before production deployment; do not treat the existing auth tests as proof of secret strength.

3. **Remote documentation reads have a narrow filesystem boundary, with a residual local-filesystem race.** The endpoint rejects traversal, backslashes, non-Markdown paths, and symlink-resolved paths outside the intended documentation area. It then calls the existing `read_file` helper, which resolves and opens the path separately. If an actor with local write access can replace a path or parent between validation and open, a time-of-check/time-of-use race is theoretically possible. This is not remotely exploitable through the disabled write endpoint alone, but a hardened implementation should open via a directory file descriptor with no-follow semantics or otherwise eliminate the second path resolution before a production exposure.

4. **Intel credential remediation is materially improved but remains a scoped fix.** Shodan now logs only the exception class instead of raw exception text that could contain its query-string API key. The CLI no longer accepts `--splunk-token`; the sink reads `SPLUNK_HEC_TOKEN` from the environment. Tests cover those changes. The Splunk sink still logs up to 200 characters of an external endpoint's error response and raw exception text; treat that response as untrusted log content and sanitize or reduce it in a later hardening pass. This is a defense-in-depth observation, not evidence that the current tests failed.

5. **Dependency removal needs retained provenance.** PR #16 removes `localai-python-client` from the multiagent dependency list. Prior repository code search was recorded as finding no imports of that client, and the package was not resolvable from the configured index. Preserve that rationale in the dependency decision record and ensure the chosen runtime path does not depend on it indirectly.

### Current disposition

- Both PRs remain draft/open/unmerged; neither has an independent GitHub review recorded.
- Multiagent #16: CI PASS (52 tests), Gitleaks PASS, supply-chain FAIL because pip cannot resolve the private package from the public index. The audit log explicitly reports no known vulnerabilities in the dependencies it could resolve before the install failure; this is not a clean full-manifest audit.
- Intel #18: CI PASS (16 tests), dedicated Tests PASS (16 tests), supply-chain PASS.
- Both repositories remain private and unarchived. Repository metadata confirms `main` as the default branch. Prior branch listing reported `protected=false`; the connected GitHub integration previously denied access to branch-protection administration, so protection settings have not been changed or newly verified in this pass.
- No credentials were created or rotated, no private package was published, no PR was marked ready, no branch protection was altered, and no merge, release, or deployment occurred.

### Remaining gates

1. Human decision on private package distribution: immutable private Git dependency plus scoped read-only credential, or an approved private Python index. No credential or paid service without explicit approval.
2. Complete-manifest install, package provenance audit, and runtime smoke test after the distribution mechanism is approved.
3. Enforce API key quality and close the filesystem validation/open race before any network deployment.
4. Sanitize external sink error logging and run security tests on the resulting exact candidate heads.
5. Obtain an actual independent code review, configure required branch protections through an authorized owner path, and require explicit approval for any merge/release candidate.

## API key-strength hardening follow-up — 2026-12-16

The independent review identified that API authentication accepted any non-empty configured key despite documentation requiring a high-entropy secret. A bounded follow-up was committed to the existing draft PR #16 branch:

- New multiagent candidate head: `7cabfe4c93244434a58a2d997b2bc8754045f76f`.
- Protected routes now fail closed with HTTP 503 if `API_KEY` is whitespace-only or shorter than 32 UTF-8 bytes.
- Regression coverage adds weak/whitespace key cases; existing valid-key tests now use a test key longer than the enforced minimum.
- README and API security documentation specify the 32-byte minimum.
- GitHub content readback verified the middleware, tests, and both documentation updates at the new head.
- A workflow-run lookup for this exact head returned no runs at the time of this update. **No test or scan pass is claimed for this new head.** The preceding head's 52-test CI and Gitleaks passes do not transfer to this candidate.

This is a minimum-length control, not a proof of entropy. Production secret generation, storage, access policy, rotation, and revocation remain deployment gates. The API service still defaults to loopback; no exposure or deployment was performed.

### Candidate-head workflow update — 2026-12-16

A fresh Actions lookup has now returned runs for multiagent candidate `7cabfe4c93244434a58a2d997b2bc8754045f76f`, superseding the earlier no-runs observation:

- Gitleaks Security Scan: **PASS** (run `49736430555`).
- CI run `49736430554`: detect and documentation jobs **PASS**; Python install/test job **IN PROGRESS** at last read. Node and Go jobs were skipped because those project manifests are absent.
- Supply Chain Security Scan `49736430686`: audit job **IN PROGRESS** at last read.
- The 32-byte API key configuration check, new weak-key tests, and documentation are present in the candidate commit. Their test result remains pending until the Python job completes.
- Do not treat the earlier 52-test result on `c83369b` as validation of this new head.

### Additional current-service functional/security observations

The exact-head `service.py` readback confirms the global API-key middleware wraps the API routes, including council mutations, workflow execution, model inventory, cache statistics, and cache clearing. The following issues remain outside the just-added API-key-strength fix:

- `/agent/chat` and `/agent/tool` still return hard-coded placeholder text rather than invoking the agent. `/rag` still returns a context-derived placeholder string rather than a verified model-generated answer. These routes are authenticated, but their current behavior is not production functionality; either implement and test them or explicitly disable/remove them from the supported API contract.
- `/generate` and `/tool` log raw exception messages and return exception text in HTTP 500 responses. Review these paths for secrets, filesystem details, and provider internals; production responses should use stable generic error identifiers while detailed, sanitized diagnostics stay in protected logs.
- The remote documentation reader's path validation and subsequent open remain separate operations. The documented residual TOCTOU risk remains for environments where another local actor can mutate the service tree.
- The minimum API key length now has code and test coverage, but no pass is claimed until the exact candidate's Python CI job completes.

These observations do not change the current disposition: the service remains loopback-only by default, and production exposure remains blocked.


## Approved private dependency distribution implementation — 2026-12-16

Alex approved the immutable private Git dependency approach with a narrowly scoped read-only GitHub credential.

### Implementation in multiagent PR #16

- Intel dependency is now pinned in `pyproject.toml` to immutable source commit `2fe3cf079bdb49619380d6f80c502c4608d50756` in private repository `ZQM-Computing/zqm-intel` (PR #18 candidate).
- CI now installs the complete project dependency manifest plus test extras, rather than only a small test-only subset. It deliberately installs declared dependencies without editable project packaging because prior setuptools flat-layout discovery failed on this repository's multi-package layout.
- CI and supply-chain audit configure Git's HTTPS extraheader from repository secret `ZQM_INTEL_READ_TOKEN`, mask the secret in logs, and remove the temporary global Git credential configuration at job exit.
- Both workflows fail closed with a clear error if the secret is absent.
- Test fixture Authorization headers were corrected to use the same 32-byte test key as the configured API key.

### Credential boundary and current blocker

The connected GitHub integration exposes repository/file/workflow operations but does not expose GitHub Actions repository-secret creation or mutation. No token was generated, viewed, or stored by ChatGPT. The user must create a fine-grained PAT outside this connector and add it as the repository Actions secret `ZQM_INTEL_READ_TOKEN` in `ZQM-Computing/zqm-multiagent`.

Required PAT scope: only repository `ZQM-Computing/zqm-intel`, **Contents: read-only**; no organization-wide access, no write permission, no workflow permission. Set a short expiry consistent with operational needs and rotate/revoke it through the normal secret lifecycle. Do not paste the token into chat, source files, issue comments, or workflow logs.

### Candidate and validation status

- Multiagent PR #16 remains draft/open/unmerged.
- Latest implementation commits on its branch include dependency pinning, CI and audit authentication, full-manifest CI install, and corrected test fixtures. Exact-head CI and supply-chain results are not yet verified.
- Workflows cannot resolve the private dependency until the Actions secret exists. Missing-secret failure is intentional and safer than falling back to an unauthenticated public package index.
- Intel PR #18 remains draft/open/unmerged; the pinned commit is immutable, but it is still a candidate source commit rather than a merged/released package.
- No secret was created or altered, no PR was merged, and no deployment was performed.

Next gate: add `ZQM_INTEL_READ_TOKEN` using the scoped permissions above, then rerun and verify full-manifest CI and dependency audit against the exact candidate heads.


### Private dependency delivery workflow verification — 2026-12-16

Latest multiagent PR #16 head: `83d9a0439795c27df22373ae71c3b1c880c042f3`.

- Gitleaks Security Scan: **PASS**.
- CI detection and documentation jobs: **PASS**.
- CI Python job: **FAIL CLOSED** at the private dependency credential preflight because `ZQM_INTEL_READ_TOKEN` is not configured in repository Actions secrets. The log confirms the environment value was empty and the workflow stopped before attempting dependency installation. This is the expected secure behavior; it is not evidence of a dependency vulnerability or failed source checkout.
- Supply-chain scan was still in progress at the latest status read; no result is claimed.
- Test fixture header values were corrected to match the 32-byte test key before this candidate run.
- The candidate branch includes the immutable Git dependency pin, complete declared dependency install in CI, and credential setup in both CI and supply-chain workflows. The full install/audit remain unvalidated until the secret exists.

The connector has no supported Actions secret create/update operation. The user must add the fine-grained read-only token as repository secret `ZQM_INTEL_READ_TOKEN` in `ZQM-Computing/zqm-multiagent`, scoped only to `ZQM-Computing/zqm-intel` with Contents: read-only. Never provide the token in chat. After it is set, rerun and verify the exact PR head. PR #16 and #18 remain draft/open/unmerged; no deployment.


The supply-chain workflow for the same head has now completed **FAIL CLOSED** at the identical missing-secret preflight. Its Python/npm/Go audit steps were skipped; no dependency vulnerability conclusion can be drawn from this run. Both validation workflows therefore await the user-managed Actions secret. Gitleaks remains passed.
