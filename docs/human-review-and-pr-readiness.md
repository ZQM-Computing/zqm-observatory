# Human review and pull-request readiness

**Status:** Review preparation; not an approval to merge  
**Reviewed:** 2026-12-16  
**Baseline:** `main` at `0e4e32f419497fec01a5138afd8783fae0feb999`  
**Related approved direction:** [Approved working governance direction](approved-working-governance-direction.md)

## Current review queue

| PR | Current state | Scope | Immediate gate |
| --- | --- | --- | --- |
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

## Human review session log (2026-12-16)

Guided session with the human operator; one decision at a time. Boundary throughout:
documentation and review preparation only — no merges, provisioning, deployment, or
collection without separate explicit approval.

### Review 1 — Trust-root governance (Packet A, PR #134)

- **Decision:** multilateral, human-primacy governance. The human (sole operator,

  weight 51/100 proposed) retains permanent access to overarching trust roots and an
  explicit override; the three ZQM Chiefs and other authorized AI systems may
  research, propose, vote, review, and independently advance scoped platform/data
  work at lesser weight; no agent vote can transfer ultimate root control, alter its
  own weight/permissions, or remove the override; dissent stays visible.

- **Recorded:** PR #134 commit `52e5610` (verified on GitHub). A parallel weighted

  governance proposal (`docs/weighted-ai-governance-model-proposal.md`) landed on
  this branch during this session and is canonical: the human-approved starting
  allocation is **51 / 8 / 8 / 8 / 25** (human / CoS / COO / CoI / shared pool),
  with Chief-local specialists eligible for independently attributable positions
  in the shared pool. This session's independent 14-system inventory (incl. the
  `zqm-local-tools` enforcement plane and bot seats; AI Council archived; Wally
  unverified) corroborates that proposal and is retained in the session record.
  No voting or permissions have been activated.

- **Consequences:** human primacy is structural (51 > 49 maximum agent bloc);

  agents keep momentum on scoped work; enforcement must live outside agent
  workspaces (approval broker, branch protection, exact-head CI); the human is the
  bottleneck only for consequential/trust-root decisions.

- **Status:** governance direction recorded; weights/quorum/enforcement still to be

  approved and tested. PR #134 remains draft and unmerged; no trust roots provisioned.

### Review 2 — Signing-key rotation (Packet A, PR #134)

- **Decision:** controlled overlap **approved**, with the clarification that the

  human wanted the weighted model designed first. Policy: bounded, event-driven
  transition (replacement authorized before activation; new attestations use the new
  key after activation; old key stops accepting new attestations at the deadline;
  historical verification retained via validity records; **compromise revoked
  immediately, even inside an unexpired overlap**; human authorizes root changes,
  agents may prepare/review but not execute). Maximum duration set only after
  propagation/offline-verification/recovery/rollback testing.

- **Recorded:** decision-register row updated in

  `approved-working-governance-direction.md`.

### Review 3 — Recovery quorum and human-unreachable path (Packet A, PR #134)

- **Decision:** human-led, AI-assisted recovery. Alex Zelenski

  (`zqmcomputing@gmail.com`) is the named sole human recovery and break-glass
  authority and must always retain break-glass and recovery pathways. AI agents
  and Chiefs may detect, preserve evidence, contain within pre-authorized
  reversible controls, diagnose, prepare recovery options, and execute steps the
  human has authorized — but they never lead root recovery, never approve
  reserved actions while the human is unreachable, and never hold a path that
  could lock the human out, transfer root custody, or remove the override.
  If the human is unavailable: preserve evidence, contain known hazards, run
  safe read-only diagnostics, and wait (fail closed) — consistent with
  `weighted-ai-governance-model-proposal.md` §6.2.5 and §7.

- **Consequences:** availability risk is accepted by design — no recovery action

  can proceed on agent consensus alone; a pre-authorized but untested break-glass
  is not recovery, so break-glass mechanisms, custody, and rollback must be
  implemented and tested before production provisioning (still deferred).

- **Recorded:** this entry only. No custodian added, no shares issued, no

  mechanism activated; the §9 unresolved items (Wally identity, external
  assistants in scope, low-risk AI-recommendation scope) remain open.

### Review 4 — PR #133 architecture and revocation semantics (Packet B)

- **Decision:** approve the PR #133 architecture to proceed to author test-fixes

  and independent security review, **with amended revocation semantics**. The
  current `8c9bdc4` behaviour — every `revoked` key rejected for all entries,
  including signatures issued before `revoked_at` — is superseded:

  - **Routine revocation (non-compromised):** signatures issued at or before

    `revoked_at` remain valid; signatures issued after `revoked_at` are rejected.
    This mirrors `retired` within-validity behaviour, with `revoked_at` as the
    effective end of issuability.

  - **Compromise revocation:** still immediate and total — a compromised key is

    rejected regardless of overlap or issuance time, per Review 2. The registry
    must therefore distinguish *why* a key was revoked (routine vs compromised);
    the current `status`/`revoked_at` fields alone cannot express this, so the
    schema needs an explicit revocation-reason/compromise marker (fail closed if
    absent or ambiguous for revoked keys).

  - All other Packet B findings stand for the author/security review: fix the 3

    drifted error-string test assertions, close the anchor/release key-separation
    scope gap (currently only keys that signed the verified history are checked),
    harden the residual checkpoint/key/rollback-state filesystem boundary, and
    specify the human-authorized registry custodian procedure. No merge and no
    production provisioning until those gates pass and are separately approved.

- **Consequences:** routine rotation/revocation no longer destroys history

  verifiability, matching controlled overlap; the cost is a schema change plus a
  trust-critical classification — mislabelling a compromised key as routine
  would wrongly preserve its signatures, so the compromise marker needs
  human-authorized registry control (Review 1/3), adversarial tests for both
  paths, and security-review sign-off. `test_revoked_signer_fails_closed` must be
  split into routine (pre-revocation valid, post-revocation rejected) and
  compromised (all rejected) cases.

- **Recorded:** this entry only. PR #133 code/schema/tests are unchanged by this

  decision (`8c9bdc4`, product-structure still failing on the 3 known assertions);
  implementation is an author follow-up under security review.

### Review 5 — Anchor/release key separation: dedicated anchor registry (Packet B)

- **Decision (production-ward):** build a dedicated anchor registry/role

  (Option 3) rather than relying on a fingerprint comparison. Today PR #133
  trusts a single out-of-band anchor public-key PEM (`--public-key`), pins the
  checkpoint `key_fingerprint` to it, binds rollback state to that fingerprint,
  and only then rejects reuse against keys that signed the verified history.
  The production direction replaces that with:

  - a separate anchor-trust registry with its own schema, scope

    (checkpoint signing only), validity windows, and revocation semantics —
    including Review 4's routine-vs-compromised distinction;

  - structural disjointness: no key enrolled in the release-attestation

    registry may be enrolled as an anchor, and vice versa, enforced at
    enrollment/provisioning time under human-authorized registry control
    (Reviews 1/3);

  - its own custodian procedure, distribution/authentication channel,

    rotation/overlap, recovery, and rollback-state binding; the current
    single PEM is treated as the bootstrap seed to be migrated, not as the
    production mechanism;

  - checkpoint acceptance fails closed on any registry mismatch, unknown or

    revoked anchor signer, out-of-scope history, or cross-registry enrollment.

- **Consequences:** strongest separation and the clearest production audit

  story, at the cost of the largest build (schema, provisioning, migration,
  dual-registry enrollment checks, adversarial tests). An unsigned anchor
  registry would merely relocate the trust question, so its provisioning must
  sit in the same human-controlled out-of-band channel as the release registry
  until an authenticated distribution mechanism (e.g. TUF, still deferred) is
  approved. Interim fingerprint checks stay fail-closed but are not the
  production design.

- **Recorded:** this entry only. **Design direction only — no anchor registry,

  keys, shares, or provisioning were created**, and PR #133 (`8c9bdc4`) is
  unchanged: implementing the anchor registry is author work under the
  independent security review, ahead of any production provisioning (still
  deferred).

### Review 6 — Residual filesystem hardening is a pre-merge gate (Packet B)

- **Decision:** harden all residual checkpoint/key/state filesystem paths,

  with adversarial tests, **before** PR #133 can be recommended to merge.
  This strengthens the contract's "before production use" wording at
  `8c9bdc4` to a pre-merge gate. Scope (verified in current code):

  - checkpoint envelope reads (`verify_history_checkpoint.py:56`, ordinary

    `read_text`);

  - out-of-band anchor public-key read (`:142`, ordinary `read_bytes`) — the

    fingerprint pin only helps if the key file itself cannot be substituted
    together with a matching checkpoint;

  - anchor private-key read on the issuer side

    (`create_history_checkpoint.py:73`, ordinary `read_bytes`) — a swapped
    path must not silently sign with an unintended key;

  - persisted rollback-state file and its sidecar lock (`:213`, path-level

    symlink checks only), including Windows reparse points, replacement
    races between check and open, parent-directory trust, permissions,
    interrupted atomic replacement, network-filesystem behaviour, and
    clean-host restore.
  Each path needs the same no-follow/fstat/reparse-point identity controls
  the evidence-bundle verifier already uses, failing closed.

- **Consequences:** merges into reusable verifier code only once the whole

  checkpoint boundary — not just the evidence bundle — is safe to operate;
  no "merge now, harden later" path, so the sharpest residual (trusted-key
  substitution) cannot reach `main` unaddressed. Cost: author/security-review
  scope grows and the targeted test suite must gain symlink/reparse/race/
  replacement cases for every residual path before exact-head CI can pass.

- **Recorded:** this entry only. PR #133 (`8c9bdc4`) is unchanged — no code,

  tests, keys, or provisioning were touched by this decision; hardening is
  author work gated by the independent security review.

### Review 7 — Registry custody: threshold approval before activation (Packet B)

- **Decision:** changes to the trusted-attester registry — and, once built,

  the dedicated anchor registry (Review 5) — require threshold/multi-party
  approval before activation. The current `8c9bdc4` registry is unsigned
  JSON (`schema_version`, `registry_type`, `keys` only), so this is a design
  change, not a description of existing behaviour. Direction:

  - a registry version activates only when the required threshold of

    distinct, human-approved custodian signatures is present over the exact
    canonical registry bytes, with distinct key fingerprints and no
    self-approved or duplicate custody identities counted twice;

  - monotonic registry versioning plus expiry/anti-rollback rules bind the

    threshold to *which* registry is active, so a signed-but-stale registry
    cannot be replayed;

  - agents/Chiefs may propose registry changes and contribute evidence, but

    never enroll a key alone; no threshold outcome may remove the human
    override or break-glass (Reviews 1/3), and AI co-signing caps still apply
    until separately approved if AI custodians are ever designated;

  - urgent compromise response (Review 4) must not wait on ceremony: a

    pre-authorized, narrowly scoped emergency path excludes the compromised
    key immediately (fail-closed direction), with full threshold ratification
    recorded afterwards.

- **Consequences:** no single stolen key, device, agent, or filesystem write

  can redefine trust — the strongest custody option, at the highest ceremony
  cost: custodian key generation/storage, quorum availability, loss/recovery
  of custodians, and amendment procedures must all be designed, tested, and
  exercised before production provisioning (still deferred). Exact threshold
  composition (m-of-n and who the custodians are) is the next decision.

- **Recorded:** this entry only. PR #133 (`8c9bdc4`) is unchanged — no

  signatures, custodians, schemas, keys, or provisioning were created by
  this decision; threshold custody is author work under the independent
  security review.

### Review 8 — Threshold composition: sole human now, multi-human-ready (Packet B)

- **Decision:** the human intends to remain the **only human operator for

  now**, while the custody design is built for future multi-human operation.

  - **Phase 1 (now):** Alex Zelenski is the sole human custodian and the

    only activation signer. AI agents/Chiefs are proposers and evidence
    contributors, never activation custodians; AI co-signatures, if ever
    added, can at most block — never authorize alone (Review 7).

  - **Design requirement:** the registry schema/policy must be

    threshold-capable from day one — an explicit custodian set of distinct
    human identities/fingerprints, a configurable m-of-n threshold,
    monotonic registry versioning, and anti-rollback/expiry rules — so that
    adding future human custodians is a policy amendment, not a redesign.

  - **Expansion rule:** adding or removing custodians, or changing the

    threshold itself, is a trust-root change: it requires approval under the
    *current* policy plus the human's unremovable override/break-glass
    (Reviews 1/3). No agent path may expand the custodian set, and a future
    custodian's loss or refusal must never lock the operator out of recovery.

- **Consequences:** honest about today's concentration — phase 1 has a single

  human point of trust (mitigated only by key custody, backup, and tested
  recovery, all still to be built) — while avoiding a schema that would have
  to be discarded when a second human arrives. The residual risk is accepted
  knowingly for now; it does not justify inventing custodian humans or
  dressing up AI signatures as multi-party approval.

- **Recorded:** this entry only. No custodians were designated beyond the

  operator, no keys/signatures/schemas were created, and PR #133 (`8c9bdc4`)
  is unchanged. Custodian expansion remains a future human decision.

### Review 9 — Security review ownership: AI-assisted now, external before production (Packet B)

- **Decision:** security review of PR #133 proceeds in two tiers:
  - **Tier 1 (now):** AI-assisted self-review in this human review session,

    with limitations disclosed in the record. Scope: the amended revocation
    semantics (Review 4), dedicated anchor registry (Review 5), pre-merge
    filesystem hardening (Review 6), threshold custody and sole-human
    composition (Reviews 7–8), the anchor/release key-separation scope gap,
    and the 3 drifted test assertions. Findings feed author fixes; they do
    **not** constitute independent assurance.

  - **Tier 2 (before production provisioning):** an external independent

    security review (reviewer designated by the human) is required before
    any production trust roots, custodian keys, or anchor provisioning.
    Tier 1 cannot substitute for Tier 2, and Tier 2 remains a hard gate
    regardless of merge state.

- **Consequences:** author fixes can proceed immediately under Tier 1 without

  pretending the result is independently verified — consistent with
  Review 1's recusal-by-scope rule (this session's reviewers are not
  independent of the work they reviewed). The cost is discipline: every
  Packet B claim in this log is labelled self-reviewed until Tier 2 closes,
  and production provisioning stays deferred (already the standing boundary).

- **Recorded:** this entry only. No reviewer was designated, no review was

  performed beyond this session's evidence reads, and PR #133 (`8c9bdc4`)
  is unchanged.

### Review 10 — Reconciliation: parallel tracks, deliberate combined branch (Packet B/C)

- **Decision:** parallel tracks with a deliberate merge at the checkpoint

  scripts. Neither PR #118 nor PR #133 lands first by default; the author
  prepares a combined reconciliation branch, and the human approves that
  branch **before either PR merges**. Verified overlap (2026-12-16):
  `scripts/release_history.py`, `scripts/create_history_checkpoint.py`,
  `scripts/verify_history_checkpoint.py`, their two test files, and
  `docs/roadmap.md`. The issue-#119 fix commit `94ba810` is an ancestor of
  PR #118's head (`a0e472c`) and is **not** in PR #133 (`8c9bdc4`) — so the
  reconciliation must preserve #119's fail-closed attestation guarantees as
  tests/behaviour inside #133's complete-history verifier, not by blind
  cherry-pick (which would conflict with #133's rewire of the same scripts).

- **Requirements for the reconciliation branch:**
  - exact-head CI green on the combined branch (including the 3 drifted

    assertion fixes from Review 4) before the human is asked to approve;

  - #119 regression cases (missing/swapped/symlinked/out-of-tree/

    hash-mismatched attestation; acceptance behind a valid chain) shown
    passing against the combined verifier;

  - Reviews 4–9 amendments reflected or explicitly scheduled as gated

    follow-ups (revocation semantics, anchor registry, filesystem
    hardening as pre-merge gate, threshold custody design);

  - no production keys, registries, checkpoints, or provisioning created.
- **Consequences:** avoids a rushed either/or landing order and the silent

  loss of #119 guarantees inside #133's superseding design — at the cost of
  one more author branch and review cycle, during which both PRs stay draft.
  Issue #119 remains open until the combined branch is approved and merged,
  then closes with the reconciliation evidence.

- **Recorded:** this entry only. No branch was created and neither PR was

  modified by this decision.

### Review 11 — PR #118 content approved directionally, sources remain blocked (Packet C)

- **Decision:** approve PR #118's inventory and connector-phasing content

  **directionally**. Verified on the branch head (`a0e472c`, direct JSON
  reads 2026-12-16): 58 evidence-matrix rows, 72 catalog entries, 84
  source-rights records; all 58 matrix rows `rights_status =
  blocked_pending_review`, all 72 catalog entries `approval_status =
  unapproved`. Directional approval grants **no** discovery-to-collection
  rights: every source remains blocked pending operation-specific review,
  consistent with Packet A. Landing still requires exact-head CI and the
  Review 10 combined reconciliation branch.

- **Current CI state (corrects earlier "queued" summaries):**

  `product-structure` **failed** on this head (308 tests, 3 failures);
  link-check and markdownlint still pending. Failures are data-completeness
  validator errors, not rights leaks:

  - `sources[54].discovery_status must distinguish official discovery from

    user-supplied candidates` (catalog validator);

  - `sources[49].known_exclusions must explicitly record coverage

    limitations` (matrix validator, incl. `usgs-water-samples-api` row).
  Author fixes these fields; the directional approval does not waive them.

- **Consequences:** the six-family phasing and expanded inventory can proceed

  to author remediation without re-litigating scope, while the blocked
  posture prevents any accidental inference of collection/display rights
  from catalog inclusion. Cost: #118 stays draft until validators pass and
  Review 10's reconciliation branch is approved.

- **Recorded:** this entry only. PR #118 (`a0e472c`) is unchanged — no data,

  rights records, or code were modified by this decision.

### Review 12 — Connector engineering order: foundations + Volusia evidence first (Packet C)

- **Decision:** both approved sequences, combined into one engineering

  order:

  1. **ArcGIS REST + OGC API** patterns as the shared geospatial

     foundation (Packet A phasing, unchanged);

  2. **in parallel with (1): EPA ECHO + modern USGS Water Data APIs

     prioritized** as the evidence-first track for the Volusia brief
     (regulatory/water evidence), rather than waiting for the foundation
     track to finish;

  3. **NOAA CO-OPS** (coastal/water-level context);
  4. **STAC** (imagery/catalog discovery, item-level license review).

  This supersedes a strictly serial reading of Packet A's four-step list:
  steps 1 and 2 proceed concurrently, with the foundation track's reusable
  interfaces (discovery, pagination, provenance, rights gating) shared
  with — not blocking — the evidence track.

- **Boundary (unchanged):** engineering order grants no collection,

  query, download, retention, display, or redistribution rights. Every
  source remains `BLOCKED_PENDING_REVIEW` / `unapproved` (Review 11) until
  its exact operations pass source-specific rights review; endpoint
  liveness testing likewise requires per-source authorization.

- **Consequences:** the first deliverable's evidence needs (EPA/USGS) are

  not queued behind foundation completeness, while the reusable geospatial
  patterns still get built once, first-class. Cost: two tracks must share
  the same provenance/rights-gating contracts from the start, so the
  evidence track cannot shortcut the foundation interfaces.

- **Recorded:** this entry only. No connector was built or enabled and no

  source rights changed; PR #118 (`a0e472c`) is unchanged.

### Review 13 — Volusia brief questions: one brief, three linked themes (Packet D)

- **Decision:** the first deliverable remains **one** bounded brief, now

  structured as a primary question with two linked supporting themes —
  not three competing briefs:

  1. **Primary:** surface-water quality and impairments affecting Volusia

     waters (USGS water data + EPA/FDEP regulatory signals).

  2. **Regulatory context:** permitted discharges and compliance signals

     in Volusia (EPA ECHO + FDEP/SJRWMD permit evidence), used to explain
     or qualify impairment signals — never as proof of causation on
     their own.

  3. **Land-pressure context:** wetland/floodplain development pressure

     in Volusia (SJRWMD/FDEP geospatial evidence), used to situate
     changing stress on the same waters.
  Drinking-water systems were offered and **not** selected for this first
  brief; it may become a later bounded product.

- **Still to define in product intake (next decisions):** the single

  bounded geography (watershed/sub-basin vs county-wide), observation and
  publication time window, audience, exact source set, and acceptance
  criteria. The brief must still pass the first-product release gate,
  methods standard, source-specific rights checks, privacy review,
  independent factual/method review, and exact-head validation.

- **Consequences:** the brief can triangulate impairment → discharge/

  compliance → land-pressure context within one evidence chain (Review 12's
  EPA/USGS-first track supplies themes 1–2), at the cost of tighter scoping
  discipline: every claim must stay tied to its theme's evidence, and
  contradictions/uncertainty remain visible rather than smoothed over.

- **Recorded:** direction only. No source was approved for collection,

  query, or publication by this decision; all sources remain blocked
  pending operation-specific rights review (Review 11).

### Review 14 — Volusia brief geography: one bounded watershed/sub-basin (Packet D)

- **Decision:** the first brief's geography is **one Volusia

  watershed/sub-basin**, not county-wide. The exact watershed is selected
  during product intake against three criteria: (a) evidence density
  (USGS monitoring/discharge points inside the basin), (b) impairment
  relevance to the Review 13 primary question, and (c) rights readiness
  of the specific operations needed. County-wide coverage is deferred to
  a later product once the bounded pattern passes its release gate.

- **Consequences:** impairment, discharge/compliance, and land-pressure

  evidence can be joined inside one hydrologic unit with defensible
  upstream/downstream logic, instead of a county-wide inventory that
  could not support causal qualification. Cost: findings do not
  generalize across Volusia County, and the intake must resist scope
  creep toward "just add the neighbouring basin."

- **Recorded:** direction only. No watershed was named, no source was

  approved for collection, and no publication was authorized; the release
  gate, source-rights checks, privacy review, independent factual/method
  review, and exact-head validation remain prerequisites.

### Review 15 — Volusia brief time window: trailing five years (Packet D)

- **Decision:** the observation window is the **trailing five years**

  ending at the latest date each approved source can defensibly support
  at intake; the publication date is fixed at intake, stamped on the
  brief, and never silently moved. The window is an intake invariant:
  widening, narrowing, or re-anchoring it requires a new recorded
  decision, not an edit. Trend language is permitted only where sampling
  density supports it; seasonal variation and gaps are disclosed, and no
  extrapolated or future-dated claims are allowed.

- **Consequences:** five years supports both current-status and trend

  readings for impairments and discharge/compliance signals (Reviews
  13–14), while the fixed end-date prevents "latest data" drift between
  collection and publication. Cost: older structural changes (pre-window
  permits, historic land conversion) enter only as dated context, clearly
  labelled outside the observation window.

- **Recorded:** direction only. Exact start/end dates are set at intake

  once the watershed and approved sources are fixed; no collection or
  publication is authorized by this decision.

### Review 16 — Volusia brief audience: layered public + technical (Packet D)

- **Decision:** one evidence base, two reading layers:
  - **Front layer (public/civic):** a plain-language summary of what the

    evidence shows, what it does not show, and why it matters — carrying
    the same bounded watershed (Review 14) and trailing-five-year window
    (Review 15) as the body.

  - **Body layer (decision-maker/technical):** the full evidence chain —

    impairments, discharge/compliance signals, land-pressure context —
    with provenance, methods, uncertainty, contradictions, and exact
    source references.
  The public layer may only restate claims the body supports, at equal or
  weaker strength; it must not introduce stronger causal language,
  undisclosed locations, or claims absent from the body. Sensitive
  locations and rights-restricted material stay out of the public layer
  entirely (privacy review still applies to both layers).

- **Consequences:** civic readers get an honest, bounded story while

  decision-makers get the auditable evidence behind every sentence —
  at the cost of writing discipline: each public claim must trace to a
  body claim, and each body claim to approved evidence.

- **Recorded:** direction only. Audience layering authorizes no

  publication; the first-product release gate, source-rights checks,
  privacy review, independent factual/method review, and exact-head
  validation remain prerequisites for both layers.

### Review 17 — Volusia brief sources: broader corroborating set (Packet D)

- **Decision:** adopt a **broader corroborating source set** rather than a

  minimal spine. The USGS + EPA/FDEP primary spine (Reviews 12–13) stands,
  and additional inventoried families — NOAA CO-OPS water-level/coastal
  context, STAC imagery/catalog evidence (item-level license review), and
  others — are included **where genuinely relevant** to a brief theme.
  Relevance, not availability, admits a source: each source/operation
  still requires its own rights review before any query, download,
  retention, transformation, display, or redistribution, and syndicated
  copies of one origin never count as independent corroboration. The
  human accepts the longer intake and larger rights-review load this
  implies.

- **Acceptance bar (unchanged, applies to both audience layers):**

  first-product release gate, methods standard, source-specific rights
  checks, privacy review, independent factual/method review, and
  exact-head validation on the final brief artifact.

- **Consequences:** stronger triangulation across the three themes

  (impairment → discharge/compliance → land pressure) and more chances to
  catch contradictions early — at the cost of intake scope discipline:
  every added source must name the claim(s) it corroborates or qualifies,
  or it stays out.

- **Recorded:** direction only. No source list was frozen, no operation

  was approved, and no collection/publication was authorized; all sources
  remain blocked pending operation-specific review (Review 11).

### Review 18 — Packet A disposition: merge PR #134 once exact-head CI passes

- **Decision:** the human authorizes merging PR #134 **once exact-head CI

  passes** (markdownlint, link check, product-structure green on the
  final head), with no further review required. Race guard: the merging
  operator must re-verify immediately before merging that the head has
  not moved since this authorization and that all three checks are green
  on that exact head; if the head moved, authorization is re-confirmed
  first. This authorization covers PR #134 only — it grants nothing for
  PR #118 or PR #133 (Review 10 combined branch still required), and no
  production provisioning, collection, or publication authority.

- **Packet B disposition (Reviews 4–10):** PR #133 architecture approved

  conditionally — amended revocation semantics, dedicated anchor
  registry, threshold custody (sole-human now, multi-human-ready),
  pre-merge filesystem hardening, AI self-review now with external
  review before production. Author fixes (3 drifted assertions,
  key-separation scope, residual hardening) and the combined
  reconciliation branch precede any merge recommendation.

- **Packet C disposition (Reviews 11–12):** PR #118 content approved

  directionally; all sources remain blocked; connector order =
  ArcGIS REST + OGC API foundation in parallel with EPA ECHO + USGS
  Water Data evidence-first track, then NOAA CO-OPS, then STAC.

- **Packet D disposition (Reviews 13–17):** first deliverable specified

  at direction level — one Volusia watershed brief (impairments primary;
  discharge/compliance and land-pressure context), trailing five years,
  layered public + technical audiences, broader relevance-gated
  corroborating source set, unchanged acceptance bar. Intake must still
  name the exact watershed, dates, and per-operation rights.

- **Recorded:** this entry only. At recording time PR #134 was draft at

  `704fae1` with all three checks pending (single-runner queue); no merge
  was performed by this entry.

### Reviews 19–22 — Volusia scope and rights-review hold

- **Reviews 19–20:** the intake records an all-Volusia-watersheds
  comparative design using HUC-8 units and five complete water years
  (2021-10-01 through 2026-09-30). These replace the earlier single-
  watershed and rolling-window descriptions.
- **Review 21:** rights review proceeds across all themes in parallel,
  per source and per operation. The complete operation set includes
  query, download, raw retention, transformation/derivation, spatial
  joins where applicable, display, raw/derived redistribution, and
  commercial use.
- **Review 22:** all clearances remain on hold except the narrow
  conditional decision recorded for the one-time USGS OGC count query in
  `config/source-rights.json`. The query is complete; no other source or
  operation was authorized.
- **Current record:** see [Volusia brief intake](volusia-brief-intake.md),
  [rights-review spine](volusia-rights-review-spine.md), and
  [rights-review themes](volusia-rights-review-themes.md). Other source
  entries remain `BLOCKED_PENDING_REVIEW` / `unapproved`; the specific
  USGS count-query entry is `APPROVED_WITH_CONDITIONS`. The aggregate was
  reported privately and was not retained or published. The earlier
  NWIS snapshot remains incomparable until its exact query and vintage
  are recovered.
- **Documentation-only follow-up:** pass 3d adds official-page evidence
  for the Samples API, WQP, FDEP GIS/MapDirect, ECHO, SJRWMD, and NWI.
  The findings do not alter Review 22's hold: FDEP's portal-level
  `licenseInfo: CC-BY-SA` has no established per-dataset scope, and
  SJRWMD hydrologic data include multiple contributing agencies. No
  other dataset query or collection was performed. PR #135 remains a draft;
  its current head and exact-head CI must be checked on GitHub after
  every push rather than inferred from an earlier run.

### Lint remediation (this session)

- Fixed all 16 markdownlint errors in PR #134's three files (MD022/MD032/MD012) on

  the PR branch; local cli2 0.17.2 now reports 0 errors. Exact-head CI still queued.

## Explicit action boundary

Do not merge either PR, provision production trust roots or keys, submit external checkpoints, enable live source collection, publish a data product, or deploy. Those actions require separate gates and explicit authorization.
