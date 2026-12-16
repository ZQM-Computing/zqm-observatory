# Approved working governance direction

**Status:** Approved working direction; recorded 2026-12-16  
**Authority:** User-approved decisions in the ZQM Observatory project conversation  
**Scope:** ZQM Observatory governance, research, source integration, and first product planning  
**Effect:** Governs documentation, technical preparation, review planning, and roadmap sequencing. It does not approve a merge, production trust-root provisioning, external source collection, publication, or deployment.

## Decision register

| Area | Approved direction | Operational interpretation |
| --- | --- | --- |
| Trust-root governance | Multilateral, human-primacy governance | The user is the sole human operator and retains the highest decision weight, permanent access to overarching trust roots, and explicit override authority. The three ZQM Chiefs and other authorized AI agents may independently research, propose, vote, review, and advance scoped platform/data work, but carry lesser decision weight and cannot override the human or expand their own authority. Exact weights, quorum, named agents, and enforcement remain to be specified and tested. |
| Signing-key rotation | Controlled overlap (approved 2026-12-16) | Bounded, event-driven transition: replacement authorized before activation, old/new coexist only for the defined window, new attestations use the new key after activation, and the old key stops being accepted for new attestations at the transition deadline. Maximum duration is set only after propagation/offline-verification/recovery/rollback testing. Compromise is revoked immediately even inside an unexpired overlap window; the human authorizes root changes, agents may prepare and review proposals but cannot execute them. |
| Verification failures | Block / fail closed | Unknown, invalid, incomplete, stale, revoked, tampered, or unverifiable trust evidence blocks checkpoint acceptance and downstream release decisions. Preserve diagnostic evidence separately; do not downgrade to warning-only acceptance. |
| Production provisioning | Deferred | Do not provision production trust roots, production signing keys, or external anchors until an independent security review and documented recovery/governance procedure are complete. Any later provisioning requires explicit human authorization and multi-party controls. |
| External connectors | All six priority families | Plan for ArcGIS REST, OGC API Records/Features, EPA ECHO, modern USGS Water Data APIs, NOAA CO-OPS, and STAC. “All” means roadmap coverage and staged engineering—not blanket permission to query, download, retain, transform, display, or redistribute any source. |
| Research autonomy | Risk-tiered | Permit independent low-risk discovery and analysis within approved sources and bounded budgets. Require human review for sensitive, consequential, ambiguous, rights-sensitive, privacy-sensitive, or public-release decisions. |
| Evidence standard | Tiered | Prefer authoritative primary evidence; corroborate material claims where independence and relevance warrant it; preserve contradictions and uncertainty; distinguish source facts, calculations, interpretation, hypotheses, and recommendations. |
| First deliverable | Environmental intelligence brief | Prepare one bounded, dated, source-backed Florida environmental brief, using Volusia County as the initial proving ground. Exact watershed/geography, question, sources, and publication scope must be defined through the product intake and release gate. |

## Trust and key-management controls

1. Keep the trusted-attester registry and trust-root public keys outside writable release history and evidence directories.
2. Separate release-attestation signing keys from checkpoint-anchor signing keys.
3. Require explicit signer identity, key fingerprint, issuer, attestation type, history scope, validity interval, and revocation state.
4. Define a controlled overlap window for rotation, with exact start/end timestamps and allowed scopes. Reject signatures outside the applicable key validity interval.
5. Treat compromise as revocation, not retirement: compromised keys are rejected regardless of overlap.
6. Require human authorization for trust-root changes. AI agents may prepare and review proposals and contribute weighted votes, but cannot authorize a root change, alter their own weights/permissions, remove the human override, or transfer ultimate root control. Record proposals, votes, rationale, dissent, approvals, and resulting changes. Define recovery testing and a documented rollback/revocation path.
7. Fail closed on missing registry, unknown signer, invalid signature, inconsistent history, unanchored history tail, invalid manifest, tampered evidence, unsafe path, or incomplete verification.
8. Keep production provisioning deferred pending independent security review. Synthetic test keys and offline test registries remain acceptable for isolated tests only.

## Connector authorization boundary

The six connector families are approved as research and engineering priorities only. Source-specific permissions remain governed by `config/source-rights.json`, the source-rights/provenance contract, and any applicable source-specific review. No connector may infer authorization from inclusion in a catalog or roadmap. Rights must be assessed independently for discovery, query, download, raw retention, transformation, spatial joins, fact extraction, display, redistribution, and commercial use. Unknown or unapproved operations remain blocked.

Connector sequence should minimize risk and maximize reusable interfaces:

1. ArcGIS REST and OGC API patterns as shared geospatial foundations.
2. EPA ECHO and modern USGS Water Data APIs for environmental/regulatory evidence.
3. NOAA CO-OPS for coastal and water-level context.
4. STAC for imagery/catalog discovery, with item-level license and asset review.

The sequence is planning guidance, not a commitment to enable all operations at once. Live endpoint testing and collection require the exact source/operation authorization and bounded network controls.

## Research autonomy and evidence controls

- Low-risk internal research may proceed without a human decision at each retrieval step when the source and operation are already approved, the question is bounded, and request/retention budgets are enforced.
- A human must review source-rights changes, sensitive data, privacy/mosaic risks, disputed interpretations, consequential recommendations, and all public product releases.
- Every material claim must link to evidence that directly supports it. Primary-source status does not eliminate the need to check freshness, scope, method, and limitations.
- Corroboration must be genuinely independent; syndicated copies of one source do not count as independent confirmation.
- Contradictions, source gaps, stale observations, and uncertainty remain visible. If evidence is insufficient, abstain rather than infer a stronger conclusion.

## First product boundary

The first deliverable is a bounded environmental intelligence brief, not a general-purpose nationwide platform release. Volusia County remains the proving ground. The product intake must define one decision-relevant environmental question, a bounded watershed or other defensible geography, an observation/publication time window, audience, and acceptance criteria. It must pass the existing first-product release gate, methods standard, source-specific rights checks, privacy review, independent factual/method review, and exact-head validation. No currently blocked source is made available by this decision.

## Approval boundaries and deferred decisions

This record does **not**:

- merge PR #118, PR #133, or any other pull request;
- provision or activate production trust roots, signing keys, checkpoint anchors, or external transparency services;
- approve collection, download, retention, processing, display, redistribution, or commercial use for any source;
- approve a public product or its release;
- authorize production deployment or changes to production infrastructure.

Still to be designated or decided before production trust provisioning:

- the exact human/AI decision weights, quorum, tie and abstention rules, and the scope of the human override;
- the identity and authorization boundaries of the three ZQM Chiefs and any additional participating agents;
- the technical enforcement mechanism that keeps overarching trust roots under permanent human control and prevents agents from self-escalating;
- recovery quorum and emergency access procedures;
- key custody and hardware-backed storage requirements;
- exact rotation overlap duration and emergency-revocation runbook;
- independent security reviewer and audit scope;
- external checkpoint/anchor mechanism, if any, and its privacy/availability implications.

These are implementation prerequisites, not reasons to delay documentation, synthetic testing, connector research, or review preparation.

## Weighted AI governance model

The human-primacy multilateral direction is being translated into a separate review proposal: [Weighted AI governance model proposal](weighted-ai-governance-model-proposal.md). The human operator approved the 51/8/8/8/25 allocation as the starting model on 2026-12-16. The participant inventory, detailed voting rules, and implementation remain subject to review; no voting weights or permissions have been activated or changed.

## Signing-key rotation — approved working policy (2026-12-16)

The human operator approved controlled, bounded key overlap with these conditions:

- A replacement key is authorized before activation.
- Old and new keys may coexist only during a bounded transition; the maximum duration is set after propagation, offline verification, recovery, and rollback testing rather than assumed in advance.
- New attestations use the replacement key after cutover.
- Historical verification may continue for legitimate attestations created under the old key, using its historical validity record.
- A compromised key is revoked immediately; no overlap or grace period applies.
- The old key is not accepted for new attestations after the transition deadline.
- AI agents may prepare and review rotation proposals but cannot independently authorize or execute overarching trust-root changes.

This is an approved working policy, not an implemented rotation procedure. Production provisioning remains deferred.
