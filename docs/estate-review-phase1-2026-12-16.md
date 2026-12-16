# ZQM Estate Review — Phase 1 Evidence Checkpoint

**Review date:** 2026-12-16  
**Status:** IN PROGRESS — NOT A COMPREHENSIVE ESTATE SIGN-OFF  
**Purpose:** Preserve verified cross-estate findings and explicitly identify unreviewed scope. This document is not a release authorization, deployment authorization, branch-protection change, payment authorization, or data-publication approval.

## 1. Scope and confidence

Fresh GitHub searches returned 179 repositories across ZQM-Computing (152) and ZQM-Labs (27): 118 public, 61 private, 162 active and 17 archived. The inventory is unique by full repository name.

Fresh open-PR searches returned 332 open PRs across 75 repositories: 263 in ZQM-Computing and 69 in ZQM-Labs. Of these, 280 are bot-authored and 52 human-authored. Twenty-two human PRs are drafts and 30 human PRs are not drafts. Sixty-seven PRs have not been updated for more than 30 days; 20 for more than 90 days. Thirty-eight open PRs are in repositories whose GitHub repository metadata says archived. These are inventory facts, not a review of all 332 diffs.

The repository and PR counts are confirmed. The recursive README census, all-repository branch census, full PR patch review, all-workflow review, dependency graph and complete runtime review are not complete. Do not represent this checkpoint as a comprehensive review.

## 2. Critical-repository branch inventory

GitHub branch-list API results for these ten repositories:

| Repository | Branches | main protected flag |
|---|---:|---|
| ZQM-Computing/zqm-observatory | 65 | false |
| ZQM-Computing/zqm-multiagent | 4 | false |
| ZQM-Computing/zqm-intel | 7 | false |
| ZQM-Computing/zqm-chief-of-staff | 20 | false |
| ZQM-Computing/zqm-chief-of-operations | 14 | false |
| ZQM-Computing/zqm-chief-of-information | 11 | false |
| ZQM-Computing/zqm-labs | 21 | false |
| ZQM-Labs/zqmlabs-site | 13 | true |
| ZQM-Labs/quest-player | 8 | true |
| ZQM-Labs/quest-packs | 7 | true |

The branch API's protected flag is not the same as a full inspection of every branch rule. For public Observatory, the repository rulesets endpoint returned an empty list. Detailed branch-protection reads were denied to the connected integration. Ruleset reads for private repositories returned GitHub's plan/feature restriction. The false protected flags on the seven critical repositories are a material governance concern; the effective organization-level controls remain unverified.

Branch-to-PR reconciliation is complete only for the ten repositories above. Many branches in Observatory and the three Chiefs have no open PR association and need classification as active work, stale work, superseded work, or deletion candidates. No branches were deleted.

## 3. Selected PR findings

### Observatory

- [PR 135](https://github.com/ZQM-Computing/zqm-observatory/pull/135): draft documentation intake; head 5580f381a02282898831a08abc8bee28d9e9b123; based on current main 09bf660da85245f28b6049013add490c02572583. Link check and markdownlint passed. The PR explicitly does not authorize collection, publication or merge.
- [PR 133](https://github.com/ZQM-Computing/zqm-observatory/pull/133): trusted release-history verification; head 8c9bdc47bfb5b6a449771c582deacbec9256a874; based on older main 0e4e32f419497fec01a5138afd8783fae0feb999. Current observed merge state is dirty. Exact candidate checks include markdownlint failure and product-validation failures. The product-validation run reported three failing tests: checkpoint-ahead error-message expectation, manifest traversal error-message expectation, and missing-attestation-directory error-message expectation. Do not merge without correction, fresh exact-head checks and independent review.
- [PR 118](https://github.com/ZQM-Computing/zqm-observatory/pull/118): cryptographic trust and external connector documentation; head a0e472c331fe3e881e7b5f11b5147e14bef985e4; based on older main 0e4e32f419497fec01a5138afd8783fae0feb999. Markdownlint and product-structure checks failed. The connector integrations described are candidate contracts, not deployed capabilities.
- Observatory README accurately labels the workbench Stage 0 / working prototype and distinguishes invented starter data from approved public data. Permit Intelligence README labels the product a working demo and live collection metadata-only where document downloads are disallowed.

### Multiagent and shared intelligence

- [Multiagent PR 16](https://github.com/ZQM-Computing/zqm-multiagent/pull/16): head 83d9a0439795c27df22373ae71c3b1c880c042f3; base matches current main. Documentation, detection and Gitleaks passed; Python and supply-chain audit failed closed because repository secret ZQM_INTEL_READ_TOKEN is absent. The secret must be a fine-grained read-only credential scoped to ZQM-Computing/zqm-intel; never paste it into chat. No secret was added.
- PR 16 hardens authentication and remote tool access, but it does not make the API a complete product. In the candidate source, /agent/chat and /agent/tool return placeholder responses; search_documents is a stub; /rag returns a summary of request-supplied text rather than a complete grounded answer. /generate is the model-backed route. Error handling still returns exception text to API clients in some paths. This candidate is not production-ready.
- [Intel PR 18](https://github.com/ZQM-Computing/zqm-intel/pull/18): head 2fe3cf079bdb49619380d6f80c502c4608d50756; base matches current main. Python, tests, docs, detection and dependency audit passed on that exact head. It redacts Shodan exception text and removes the CLI token argument in favor of an environment variable. Independent review remains outstanding.
- README consistency defect: Multiagent and Intel READMEs display ZQM Labs branding despite these being Computing repositories. Multiagent README points to ZQM-Labs/zqm-intel-platforms and describes a version-range dependency, while its current pyproject declares a pinned VCS dependency on ZQM-Computing/zqm-intel. Reconcile brand, package, owner and dependency documentation.

### Three Chiefs

- Chief of Staff PR 22 has no check runs on its current head and is based on an older main SHA; its merge state is dirty.
- Chief of Operations PR 56 and Chief of Information PR 41 have passing unit tests but failed supply-chain scans. The logs show the optional private ollama-hermes-mcp Git dependency could not be cloned without authentication; the scanner also reports a license issue. Keep the supply-chain gate fail-closed. Both PRs are based on older main SHAs.
- Do not treat an unexecuted or skipped check as a pass. No credential, license exception or scanner suppression was added.

### ZQM Labs product and website

- [Monorepo PR 432](https://github.com/ZQM-Computing/zqm-labs/pull/432): ecosystem charter draft. Markdownlint failed on CHARTER.md formatting; dependency audit failed after a network connection reset. The latter is an infrastructure failure, not evidence of zero vulnerabilities.
- [Monorepo PR 422](https://github.com/ZQM-Computing/zqm-labs/pull/422): commerce runtime reconciliation draft. Its observed checks passed, including fulfillment audit, dependency audit, Gitleaks, docs, links and tests. It is based on an older main SHA; revalidate before considering merge.
- [Monorepo PR 363](https://github.com/ZQM-Computing/zqm-labs/pull/363): GIS inquiry routing draft. Its recorded CodeQL/analyze check failed and it is based on an older main SHA.
- [Site PR 208](https://github.com/ZQM-Labs/zqmlabs-site/pull/208): public Observatory snapshot containment. All observed checks passed on head fee0ec31419af1f02317156873b3d66d9640717c; it remains a draft. This is a high-priority human review because source rights, privacy and publication authorization remain unresolved.
- Site PRs 177 and 163 are older drafts based on a stale main SHA. Their historical checks passed, but those checks do not validate the current base. PR 162 is non-draft but its recorded analyze, audit, validate and Gitleaks checks failed. Quest Player PR 103 passed its recorded checks but is behind current main.
- Do not merge these PRs solely because their historical checks passed.

## 4. Cloudflare and production publisher

Read-only Cloudflare inventory returned one active zone, zqmlabs.com, and 22 Pages projects.

- The canonical zqmlabs-site Pages project builds from ZQM-Computing/zqm-labs/zqmlabs-site. Production deployments are intentionally disabled. The latest main push was skipped for that reason.
- The last successful canonical production deployment observed was ad hoc and marked commit_dirty=true, with commit hash b4ab44328c78bac8c6996f3b083447f36b5de4a0. That is not clean, reproducible source provenance. www.zqmlabs.com remains pending validation; zqmlabs.com is active.
- Five Pages projects had no Git source metadata in the returned project configuration: docs, mischief-portal, leaders, software and zoo. Mischief Portal has owner-only Access applications. The docs, leaders, software and zoo hostnames were not present in the Access application inventory and require explicit public/private classification.
- Seven tunnels: zqm-node3-api and zqm-fulfillment healthy; geonode-tunnel, zqm-n8n and zqmlabs-local down; zqm-internal and zqm-services inactive.
- D1 database zqm-waitlist has zero tables. No Workers KV namespaces were returned. R2 is not enabled. Therefore waitlist persistence and object-storage assumptions are not established.
- Cloudflare account-level two-factor enforcement is false. This does not establish whether the user's personal login has MFA enabled.

## 5. Stripe and public commercial claims

Read-only live Stripe inventory returned five payment links: four active and one inactive. Two webhook endpoints are enabled: the fulfillment endpoint and a Grok connector endpoint for subscription events. Automatic tax and tax-ID collection are disabled. The latest 100 checkout sessions returned by the list operation were expired/unpaid; no successful paid checkout was observed in that page.

The live public tiers page says paid checkout is live and links to the active payment links, while also stating the Halloween 2026 window ended and the next edition is not on sale yet. Stripe's active flag, not the explanatory inactive_message text, determines whether a link is active. The success message promises email delivery, which remains unverified end-to-end. Paid sales, fulfillment, refund and support readiness are not established.

The live Computing page currently advertises multiple price points and commitments beyond the bounded $500 starter: $250 tasks, $1,000–$1,500 production, automation from $3,000, programs from $25,000, a $1,000/month retainer, a three-day delivery promise, a $750 rush option and a one-business-day first-reply promise. These require owner revalidation and operational evidence before being treated as approved offers. The public page also describes a 50% deposit. No customer outreach was initiated.

## 6. Development direction

Controlling sequence remains:

1. Secure release governance on critical repositories, including effective main-branch protections and human approval gates.
2. Close source-rights, privacy and public-snapshot containment gaps before any Observatory data publication.
3. Reconcile production publisher source pins and eliminate dirty/ad hoc production provenance.
4. Correct the Wisp public checkout and fulfillment mismatch; keep paid availability paused until payment-to-entitlement-to-delivery-to-support/refund evidence exists.
5. Reconcile Computing public claims to the approved bounded service offer and actual capacity.
6. Integrate the three Chiefs through one evidence/task/approval contract; do not create more agent frameworks.
7. Classify the 332 open PRs and all unassociated branches before adding new product scope.

## 7. Outstanding work before comprehensive sign-off

- Recursive README inventory and review across all 179 repositories, including nested READMEs and documentation links.
- Complete branch inventory and branch-to-PR reconciliation across all 179 repositories.
- Individual review of all 332 open PR diffs, exact-head checks, base freshness, conflicts, dependency impact and disposition.
- Workflow permissions, runner trust, artifacts, secrets, dependency manifests, license policy, vulnerabilities and provenance across all repositories.
- Full Cloudflare Pages deployment/source/domain/access inventory, DNS and tunnel route mapping, backup/restore evidence, and endpoint checks.
- Full purchase-to-delivery test evidence, webhook authorization review, customer email delivery, refund handling and public-copy reconciliation.
- Complete agent identity, alias, child-agent, permission, data-flow and execution-scope reconciliation.
- Project Volusia source rights, privacy and publication boundaries remain a hard stop.

No repository default branch, branch protection, credential, deployment, DNS record, payment link, webhook, database, or public data was changed during this review.
