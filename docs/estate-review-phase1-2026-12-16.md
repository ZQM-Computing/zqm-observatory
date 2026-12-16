# ZQM Estate Review — Phase 1 Evidence Checkpoint

**Review date:** 2026-12-16  
**Status:** IN PROGRESS — NOT A COMPREHENSIVE ESTATE SIGN-OFF  
**Purpose:** Preserve verified cross-estate findings and explicitly identify unreviewed scope. This document is not a release authorization, deployment authorization, branch-protection change, payment authorization, or data-publication approval.

## 1. Scope and confidence

Fresh GitHub searches returned 179 repositories across ZQM-Computing (152) and ZQM-Labs (27): 118 public, 61 private, 162 active and 17 archived. The inventory is unique by full repository name.

Fresh open-PR searches returned 332 open PRs across 75 repositories: 263 in ZQM-Computing and 69 in ZQM-Labs. Of these, 280 are bot-authored and 52 are non-bot-authored in the pre-audit-PR snapshot. The non-bot author identity is the ZQM-Computing account; this does not establish 52 human reviewers. Twenty-two PRs are drafts and 310 are not drafts. Sixty-seven PRs have not been updated for more than 30 days; 20 for more than 90 days. Thirty-eight open PRs are in repositories whose GitHub repository metadata says archived. These are inventory facts, not a review of all 332 diffs. After this checkpoint PR was opened, the live count became 333 open PRs (280 bot-authored, 53 non-bot-authored); the added PR is a draft.

The repository and PR counts are confirmed. The recursive README census, all-repository branch census, full PR patch review, all-workflow review, dependency graph and complete runtime review are not complete. Do not represent this checkpoint as a comprehensive review.

## 2. Critical-repository branch inventory

GitHub branch-list API results for these ten repositories:

|Repository|Branches|main protected flag|
|---|---:|---|
|ZQM-Computing/zqm-observatory|65|false|
|ZQM-Computing/zqm-multiagent|4|false|
|ZQM-Computing/zqm-intel|7|false|
|ZQM-Computing/zqm-chief-of-staff|20|false|
|ZQM-Computing/zqm-chief-of-operations|14|false|
|ZQM-Computing/zqm-chief-of-information|11|false|
|ZQM-Computing/zqm-labs|21|false|
|ZQM-Labs/zqmlabs-site|13|true|
|ZQM-Labs/quest-player|8|true|
|ZQM-Labs/quest-packs|7|true|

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
- The last successful canonical production deployment observed was ad hoc and marked commit_dirty=true, with commit hash b4ab44328c78bac8c6996f3b083447f36b5de4a0. That is not clean, reproducible source provenance. [www.zqmlabs.com](https://www.zqmlabs.com) remains pending validation; zqmlabs.com is active.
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

## 8. Complete branch census and root README pass

A fresh branch-list API pass covered all 179 repositories. It returned **759 branches**. Across each repository's default branch (main, or master where applicable), GitHub's branch API returned:

- **24 protected=true**
- **155 protected=false**

The protected flag is an API observation, not a complete certification of all effective organization rulesets. Private-repository ruleset reads remain inaccessible to this integration. The public Observatory repository's rulesets endpoint returned no rulesets. Treat the 155 false results as a serious default-branch governance warning; do not assume hidden organization policy covers them.

The current root README pass fetched and scanned **179/179 README.md files**, with no missing root README. This is a mechanical full-text keyword/claim-risk scan, not a line-by-line editorial/legal review. The prior 2026-11-17 cockpit documentation inventory enumerated **552 README paths**: 179 root and 373 nested. The earlier retrieval ledger contains 193 README path instances (179 root plus 14 nested); nested README content has not been comprehensively re-fetched or editorially reviewed in this pass. A current recursive tree refresh is still required because the prior manifest is dated 2026-11-17.

The existing [Execution Cockpit documentation audit PR #6](https://github.com/ZQM-Computing/zqm-execution-cockpit/pull/6) is an unmerged draft, not a completed review. Its 2026-11-17 snapshot inventories 7,934 documentation-format path instances and 5,504 unique blob SHAs. It records 739 fetched path instances, 11 exact-blob editorial assessments, and 7,195 source items still missing from that retrieval. Its exporter is tested against synthetic GitHub responses, but the authenticated 5,504-blob local export has not been run against the live estate. The exporter requires an operator's existing local GitHub CLI authentication; no credential should be pasted into chat. This session has no authenticated local GitHub CLI, so it cannot execute that bulk export.

### Archive-state mismatches

At least 12 repositories have README documentation describing them as archived while GitHub repository metadata currently reports archived=false:

- zqm-skill-registry (0 open PRs)
- zqm-security-archive (2)
- zqm-pqc-assessment (2)
- zqm-attestation-clean (3)
- zqm-auth (4)
- zqm-attestation-awesome (4)
- zqm-dev-setup-archive (5)
- zqm-comfy-setup-archive (4)
- zqm-labs-legacy (15)
- zqm-labs-api (0)
- zqm-node-01-indexer (6)
- zqm-security-policy (4)

That is **49 open PRs** in repositories whose documentation says archived but whose GitHub archived flag is false. Most appear to be dependency-maintenance PRs, but they still require a deliberate disposition. Do not archive or unarchive these repositories automatically. Other stale README references describe zqm-intel and zqm-multiagent as archived even though both are active, and describe Project Volusia as archived even though its private repository metadata says active.

### Unassociated critical branches

The branch inventory identifies substantial unassociated work, especially in core repositories:

- Observatory: 66 branches, 15 open PRs, 50 non-default branches not referenced by an open PR.
- Chief of Staff: 20 branches, 1 open PR, 18 non-default branches without an open-PR association.
- Chief of Operations: 14 branches, 1 open PR, 12 unassociated non-default branches.
- Chief of Information: 11 branches, 1 open PR, 9 unassociated non-default branches.
- ZQM Labs publisher monorepo: 21 branches, 6 open PRs, 14 unassociated non-default branches.
- Canonical site: 13 branches, 9 open PRs, 3 unassociated non-default branches.

Some unassociated branches are stale or superseded; others contain potentially important work. Examples:

- The publisher's feat/stripe-fulfillment-integration branch is 12 commits ahead and 802 behind current main. fix/fulfillment-route-contract-and-audit-coverage is 1 ahead and 794 behind and includes temporary .tmp-wf and .wrangler/cache files. fix/production-deploy-pins-and-release-gate is 1 ahead and 880 behind. Do not merge these stale branches.
- fix/site-content-parity-2026-12-04 is 1 ahead and 24 behind; its parity checker is already present on main, so the remaining branch work appears superseded/documentary.
- Mischief Portal's unassociated fix-sales-banner-paused branch is 3 ahead and 11 behind. It contains hard-coded paused-sales copy and a zero sales-to-date value, but current Stripe state shows four active links and one completed $0 session. This branch is not authoritative live sales state.
- Observatory's fix/collector-per-request-authorization branch is redundant: the collector and test files have identical blob SHAs on that branch and current main.
- Observatory's feat/fail-closed-source-rights-gate is stale; main already contains the source-rights register and validator. The latest source-rights/authority registry work is on separate, large, unassociated branches.

## 9. Observatory branch and data-rights review

The current main branch has a conservative source-rights register and validator. A separate unassociated branch chain culminates in feat/florida-authority-registry-regulatory-model-2026-12-15:

- Head c3220117e05ec93597534f6d949df704a749292f is 212 commits ahead and 16 behind current main.
- It is 32 commits ahead of feat/source-rights-provenance-contract-2026-12-15 and contains a broader authority-registry/regulatory-model implementation.
- Its source-rights register contains 31 candidate sources: 30 BLOCKED_PENDING_REVIEW and 1 REJECTED. No source has a terms URL or retained terms evidence; all six use permissions remain null.
- The branch's authority inventory is explicitly non-exhaustive and does not authorize collection, retention, transformation, display or publication.
- Its only observed check on the exact head is product-structure success; CodeRabbit was skipped. No full test/security/release validation or independent human review was established.

**Current main and branch exposure:** the real SJRWMD application-form fixture is present on the current public `main` branch and on **42 of the repository's 66 branch references**. The same blob SHA (628408e4153acd48df06bcffbd51cec476457dfd) was independently confirmed across multiple development branches. The file first appeared on the public `developing/permit-intelligence` branch at 2026-12-15 04:50 UTC and was merged to main by PR #104 at 2026-12-15 15:21 UTC. The repository currently reports zero forks; external clones and caches are unknown.

The fixture manifest identifies the documents as real public-record excerpts. Pattern scanning confirmed populated home-telephone, email, street-address, applicant and representative fields in the application and hearing documents. A separate live NWF Water project-details fixture contains applicant and owner name fields. Values are intentionally not reproduced here. The permit-intelligence README acknowledges redaction of one private-citizen contact excerpt, but other documents still contain populated contact fields. Public-record availability does not itself resolve privacy, license, or redistribution rights. This is not evidence that Project Volusia was published; it is a separate SJRWMD record-data exposure.

The current main snapshot `permit-intelligence/data/observatory/snapshots/2026-12-14/snapshot.json` explicitly records:
- `license=UNDECIDED`
- `public_consumption=false`
- `redistribution_allowed=false`
- `owner_decision=not for public consumption`
- 6 permit records, 233 document-metadata records, and 20 RAI items.

The current main `config/source-rights.json` has 62 source entries: 60 blocked, one rejected and one approved with conditions. The six water-management source entries associated with this product are blocked; their privacy classifications remain unknown, with no terms URL/evidence or privacy controls. The rights validator checks register structure and permissions but does not scan fixture contents for contact data or enforce that blocked-source records are absent from public assets.

PR #104 merged 136 files and 49,192 additions. Its review endpoint contains only a bot comment, with no recorded approving human review. Recorded checks were product-structure, link check and markdownlint; CodeRabbit was skipped. No Python test, source-rights validation or PII scan was recorded for that merge. Observatory main reported protected=false at the time. The file was therefore published to a public default branch without an observed human approval or data-content gate.

Do not merge the large unassociated authority-registry branches. Before further public distribution, a human must determine whether the exposed records require redaction, whether their source terms permit redistribution, and what repository/history containment is required. No branch was deleted, no history rewritten, and no repository visibility changed during this review.

The separate feat/private-permit-intelligence-read-api branch is 40 commits ahead and 10 behind main. Its observed validate, link-check and markdownlint checks passed; CodeRabbit was neutral. Its README describes a private, loopback-only, read-only integration using a shared bearer token, with no per-user or per-record authorization. It is a candidate for a separately reviewed local/private integration, not an Internet-facing production gateway. It remains unassociated with an open PR.

## 10. Current commercial runtime reconciliation

The current main branch contains a substantial fulfillment-service implementation, not merely a cookbook example. Its current main commit's CI run (2026-12-15) passed build, tests, fulfillment audit, dependency audit, Gitleaks, docs, links and syntax checks. The deployment job was skipped because production deployment is disabled. This is source-level evidence, not current origin acceptance.

Fresh read-only Stripe checks show:

- Five live Payment Links: four active, one inactive.
- Active links are $49 Family Night, $199 Community License, $349 Office Team and $499 Office Event.
- The active links carry an inactive_message saying purchases are paused, but their Stripe active flag is true. That message does not deactivate the links.
- The fulfillment webhook is enabled at fulfillment.zqmlabs.com and currently lists six events; the runbook describes five.
- A second enabled webhook sends subscription events to Grok.
- 145 Checkout Sessions: 144 expired/unpaid and one complete/paid at $0. No positive-value completed session was observed.
- The one $0 event referenced in the historical runbook has aged out of Stripe's event-retention window; its current delivery/fulfillment outcome cannot be retrieved from that event record.

The Cloudflare zqm-fulfillment tunnel is currently healthy and ingress points to `http://127.0.0.1:18082`. That proves the tunnel connector/configuration, not that the local fulfillment process is running, enabled, current, or able to send customer email. The current origin process state and production artifact realism remain unverified.

The current public tiers/pricing pages advertise paid checkout as live. The unmerged draft [publisher PR #422](https://github.com/ZQM-Computing/zqm-labs/pull/422) adds a 2026-12-09 HOLD banner to the canonical Stripe runbook and tests, but its base is 18 commits behind main and its head is 3 commits ahead. It is not merged. Its HOLD is directionally correct; its statement that current link state is unknown has now been superseded by the fresh Stripe read showing four active links. Update the runbook's current-state block before merge.

The unassociated Mischief Portal fix-sales-banner-paused branch claims that the links take no money. That claim is contradicted by the live Stripe active flags. The admin page's hard-coded zero sales count also omits the completed $0 comp session. Do not use that branch or static admin copy as the source of truth for live checkout state.

**Current decision remains HOLD:** keep paid promotion/availability blocked until the operator verifies the running origin process, enabled/live mode, all four artifacts, PocketBase pack rows, signed webhook lifecycle, controlled customer-inbox delivery, download, refund/dispute revocation, and backup/restore. No payment link or webhook was changed.

## 11. Remaining work before comprehensive sign-off

- Refresh the recursive tree inventory for all 179 repositories and retrieve/review the 373 nested README files plus other critical docs. The Nov 17 7,934-path inventory is a useful baseline, not a current snapshot.
- Use the existing authenticated exporter in an authorized local environment to retrieve all unique blobs; this chat session cannot run the local GitHub CLI bulk exporter.
- Editorially review all 7,934 document instances (deduplicating identical blob content while preserving per-path ownership), not merely scan keywords.
- Review the 333 open PR diffs; current branch/PR metadata is reconciled, but not all diffs have been independently assessed.
- Resolve the 12 archive-state mismatches and disposition the 49 open PRs in those repositories.
- Classify unassociated branches across all repositories as current work, superseded, stale, or delete candidates; do not delete without owner approval.
- Contain and review the public Observatory permit-record fixture exposure.
- Complete effective branch-protection/ruleset inspection and release-control verification across all repositories.
- Complete remaining Cloudflare, origin, backup, monitoring, Access, DNS, source-rights and commercial end-to-end checks.

## 12. Public Observatory site and containment release path

The public site is not merely exposing source-control files. The canonical `ZQM-Labs/zqmlabs-site` main branch contains `content/observatory.md` and static map assets. The page says no bulk data is published, while the static assets contain live permit boundaries, points and summary metadata. The publisher workflow copies `static/observatory/data/{districts,permits,permit-points}.geojson` and `summary.json` into the production artifact. Its live acceptance checks explicitly require the map assets and old map markers, including `20 open (demo)`.

The publisher's 2026-12-15 verification record confirms production deployment run 49507429304 completed and `/observatory/` returned HTTP 200 with the map dashboard and expected markers. The published page and static map therefore contradict the snapshot's explicit `public_consumption=false` and `redistribution_allowed=false` decision.

Canonical-site containment candidate: [ZQM-Labs/zqmlabs-site PR #208](https://github.com/ZQM-Labs/zqmlabs-site/pull/208).
- Replaces the public permit GeoJSON collections with empty FeatureCollections, sets publication status to withheld, removes permit-level copy and data-fetching behavior, and adds a recursive fail-closed public-asset gate.
- The initial containment commit's self-test and generated-output gate passed. The latest hardening commit adds generic email, phone, street-address and sensitive JSON-key detection; its CI was queued at the latest check.
- The PR remains draft with no human reviews. It changes canonical source only; it does not alter the live site.
- The publisher monorepo currently pins `SITE_SOURCE_SHA=1ddf1088533f44247935387b6400f9fe6370ed02`, the pre-containment site source. A separate publisher PR must update that pin and replace the old live-map assertions before a manual production deployment can succeed.
- The source Observatory repository remains public and still contains the real record files. This site PR does not remove source-control exposure or historical Git objects.

**Release dependency:** the site containment PR is directionally correct, but not yet a complete release. The next safe sequence is human review of PR #208; merge only after its latest CI and content review; a separate publisher PR that pins the merged canonical source and enforces the withheld-state gate on the assembled artifact and live route; then a separately approved manual production deployment with post-deploy verification. Do not dispatch production while the old source pin and old live-map checks remain.

The public source repository's visibility, removal/redaction of current files, branch cleanup, and historical Git-object containment are separate high-impact actions requiring explicit owner authorization. No visibility, data, branch, history, publisher pin, or deployment change was made here.
