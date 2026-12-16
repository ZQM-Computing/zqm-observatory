# Human review and pull-request readiness

**Status:** Review preparation; not an approval to merge  
**Reviewed:** 2026-12-16  
**Baseline:** `main` at `0e4e32f419497fec01a5138afd8783fae0feb999`  
**Related approved direction:** [Approved working governance direction](approved-working-governance-direction.md)

## Current review queue

| PR | Current state | Scope | Immediate gate |
|---|---|---|---|
| [#133 — complete trusted attestation verification](https://github.com/ZQM-Computing/zqm-observatory/pull/133) | Open, draft; head `8c9bdc47bfb5b6a449771c582deacbec9256a874` | Offline history-wide attestation, signer, manifest, evidence, and checkpoint verification | Exact-head CI; independent security review; governance and recovery review; evidence-layout compatibility |
| [#118 — cryptographic trust and external connectors](https://github.com/ZQM-Computing/zqm-observatory/pull/118) | Open, draft; head `a0e472c331fe3e881e7b5f11b5147e14bef985e4` | Trust/transparency research, typed connector contracts, expanded source inventory and rights register, roadmap changes | Exact-head CI; cross-register consistency; connector/source rights review; reconcile inventory baseline and claims |

The two PRs overlap in trust and roadmap documentation but are not substitutes for one another. PR #118 documents the original trust gap and connector design; PR #133 implements a candidate offline verifier for the gap. Review them together for consistency, but keep their separate scopes and acceptance criteria visible.

## PR #133 — security review checklist

### Trust model and governance
- [ ] Confirm the trusted-attester registry is out-of-band from writable history/evidence and cannot be modified by the release process it verifies.
- [ ] Identify the independent trust authority and authorized custodians before any production registry is provisioned.
- [ ] Verify issuer, attestation type, exact history scope, key fingerprint, validity interval, and revocation semantics are all mandatory and non-wildcard.
- [ ] Verify release-attestation and checkpoint-anchor key roles cannot be reused interchangeably.
- [ ] Review controlled key overlap, retirement, emergency revocation, compromise response, recovery quorum, and audit trail.
- [ ] Confirm production provisioning remains disabled until independent security review and explicit human/multi-party authorization.

### Verifier implementation and filesystem boundary
- [ ] Review no-follow file opening, file identity checks, private snapshots, and resistance to symlink/path traversal attacks.
- [ ] Check for time-of-check/time-of-use gaps between validating source files and verifying captured bytes.
- [ ] Confirm every history entry is checked; no partial-history or valid-prefix acceptance is possible.
- [ ] Confirm manifest paths, duplicate filenames, reserved trust-material names, and evidence-directory constraints fail closed.
- [ ] Confirm checkpoints cannot be accepted behind a newer verified local history head.
- [ ] Confirm summary sequence/hash arrays and signer sets are internally consistent and non-empty.
- [ ] Verify resource bounds for file sizes, directory traversal, and streamed evidence snapshots.

### Tests and validation
- [ ] Review synthetic valid, tampered, missing, unknown-key, revoked-key, retired/expired-key, issuer/scope mismatch, symlink, path traversal, duplicate-name, multi-entry untrusted signer, and unanchored-tail tests.
- [ ] Inspect test doubles in checkpoint unit tests and ensure they do not mask integration defects.
- [ ] Run the full Python regression suite and relevant focused tests on the exact PR head.
- [ ] Require exact-head Product/Prose/security workflow results; queued is not passed.
- [ ] Confirm the production evidence directory matches the verifier's same-directory basename contract.
- [ ] Record an independent reviewer and disposition for every blocking finding.

## PR #118 — connector and source-governance review checklist

### Connector architecture
- [ ] Confirm adapters are typed and registry-bound, not arbitrary-URL fetchers.
- [ ] Validate SSRF protections, DNS/IP validation, redirect handling, host allowlists, protocol restrictions, response-size limits, timeouts, pagination bounds, and retry budgets.
- [ ] Enforce source-specific rate ceilings, Retry-After, sequential access where required, caching, and stop-on-impact behavior.
- [ ] Preserve native identifiers, publisher/authority lineage, source versions, timestamps, CRS, units, and attribution.
- [ ] Confirm no credentialed/private access, CAPTCHA/WAF bypass, identifier enumeration, IP rotation, or active probing of third-party systems.

### Source rights and inventory
- [ ] Reconcile every new catalog source to exactly one intended rights-register record and evidence-matrix row where applicable.
- [ ] Verify each operation separately: discover, query, download, retain raw, transform, join, derive facts, display, redistribute raw/derived, and commercial use.
- [ ] Confirm catalog inclusion and public endpoint availability never imply permission.
- [ ] Validate EPA ECHO query-only versus bulk-download distinctions.
- [ ] Validate USGS modern API migration claims and avoid building against legacy WaterServices.
- [ ] Validate NOAA CO-OPS data, metadata, and derived-product APIs as distinct interfaces; distinguish preliminary observations, verified observations, predictions, and model guidance.
- [ ] Validate ArcGIS REST, OGC API Records/Features, and STAC interfaces against their native documentation and item/service metadata.
- [ ] Confirm the expanded inventory remains discovery-only until exact operation-specific approval.

### Inventory and roadmap reconciliation
- [ ] Main baseline at review time: 36 Florida evidence-matrix rows, 50 authority-source catalog entries, 62 source-rights records, 26 authorities.
- [ ] PR #118 branch describes an expanded candidate inventory: 58 matrix rows, 72 catalog entries, 84 rights records, 27 authorities. These counts are branch-specific and must not be reported as merged-main inventory.
- [ ] PR #118 reports all 58 matrix rows remain blocked pending operation-specific review. Verify the exact current branch data and validators before relying on this count.
- [ ] Ensure the roadmap does not retain stale statements that PR #117 is unmerged; PR #117 is already included in the main baseline history.
- [ ] Distinguish repository Stage 1 documentation/standards progress from the local application README's Stage 0 prototype status.
- [ ] Preserve Stage 2 as not started until one real product passes the full release gate; no source rights are granted by roadmap approval.

## Human decisions already approved

The user approved the working direction recorded in [approved-working-governance-direction.md](approved-working-governance-direction.md): independent trust governance, controlled key overlap, fail-closed verification, deferred production provisioning, all six connector families as roadmap priorities, risk-tiered research autonomy, tiered evidence, and an environmental intelligence brief as the first deliverable.

No further user decision is needed to prepare technical review materials or perform bounded synthetic tests. Production trust authority designation, key custody, multi-party quorum, and any source-specific operational rights remain unresolved prerequisites.

## Validation status at review preparation

At inspection time, all three checks on PR #133's exact head were queued: markdownlint, product-structure, and link check. The same three check families were queued on PR #118's exact head. No pass is claimed. The full Python regression suite and independent security review were not performed in this review-preparation pass.

## Explicit action boundary

Do not merge either PR, provision production trust roots or keys, submit external checkpoints, enable live source collection, publish a data product, or deploy. Those actions require separate gates and explicit authorization.
