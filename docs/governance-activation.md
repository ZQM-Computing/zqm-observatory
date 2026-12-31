# Governance activation: implementation record

**Status:** Implementation built; **not activated**.
**Date:** 2026-12-16
**Owner:** Sole human operator

This document records the implementation of the weighted AI governance
machinery described in the
[weighted AI governance model proposal](weighted-ai-governance-model-proposal.md).
On 2026-12-16 the human operator approved **building** this machinery.
Building is not activation. Nothing in this implementation, and nothing
in this document, activates voting, changes any participant's
permissions, provisions or alters trust roots, or authorizes autonomous
execution, protected merges, deployment, or publication. Those remain
reserved decisions requiring explicit affirmative human authorization,
as listed in section 7 of the proposal.

This document is also **not an independent security review**. It was
written alongside the implementation it describes. Independent security
review is a separate, still-outstanding prerequisite to activation
(see "What remains before activation" below).

## What is being implemented

The implementation covers steps 2–5 of the implementation plan in
section 8 of the proposal: a canonical participant registry, a
versioned decision schema, a deterministic weighted tally, and
append-only decision history. It deliberately does not cover step 1
(full fleet reconciliation), step 6 enforcement (registry write
protection), step 7 adversarial testing beyond unit-level cases, or
step 8 (independent security review and recovery testing).

- [`config/governance-registry.json`](../config/governance-registry.json)
  (schema: [`schemas/governance-registry.schema.json`](../schemas/governance-registry.schema.json)) —
  Canonical participant registry: one record per
  participant identity, with canonical ID, aliases, accountable owner,
  role, decision domains, weight class, status, and approval record.
- [`schemas/governance-decision.schema.json`](../schemas/governance-decision.schema.json) — Versioned contract for a decision
  and its positions: decision ID, policy version, participant ID,
  position, rationale, evidence references, uncertainty, timestamps, and
  human disposition.
- [`scripts/governance.py`](../scripts/governance.py) —
  Deterministic tally and history tooling: validates the registry and
  decision records, computes the weighted tally and quorum
  determination, and appends hash-chained entries to the decision
  history.
- [`test_governance_activation.py`](../tests/test_governance_activation.py) —
  Unit tests (in `tests/`) for registry validation, tally arithmetic,
  quorum determination, duplicate/alias handling, and history integrity.

Design constraints carried over from the proposal:

- The tally is a pure, deterministic calculation over the registry
  snapshot and the submitted positions. Same inputs, same result.
- One canonical identity casts at most one position per decision.
  Aliases, duplicate profiles, subprocesses, retries, and sessions
  resolve to the canonical identity; they never add weight.
- Uncast weight stays uncast. It is never reassigned to another
  participant, and a missing Chief office seat never transfers its
  8 points to another office or to the shared pool.
- Missing, malformed, stale, duplicate, or unverifiable positions are
  excluded from the tally and recorded with the reason. Silence is
  never counted as agreement, abstention, or a negative vote.
- Decision history is append-only. Each entry carries a content hash
  chained to the previous entry, so later modification of a recorded
  entry is detectable (see the threat model for what this does and
  does not guarantee).
- A tally produces a recommendation record only. It grants no
  execution permission by itself.

## Current eligibility reality

The approved starting allocation (proposal section 2) is:

| Participant class | Weight |
| --- | ---: |
| Human operator | 51 points |
| Chief of Staff office | 8 points |
| Chief of Operations office | 8 points |
| Chief of Information office | 8 points |
| All other registered AI agents and assistants, collectively | 25 points |

That allocation is a policy model. It is **not** the current eligible
population. As of this implementation, exactly two participants are
human-approved in the registry:

- the human operator (Alex), at the fixed 51-point majority; and
- one AI identity, Wally (`zqm.agent.museai.wally`), whose logical
  binding the human operator approved on 2026-12-16, accepting the
  recorded identity/runtime self-audit as the binding evidence. No
  platform-issued runtime identifier is available for this identity;
  the key is a human-approved logical identifier, not a
  platform-issued binding.

Every other candidate in the
[fleet agent inventory](fleet-agent-inventory.md) — the three Chief
office seats, Chief-local role profiles, the Void Council named
agents, the multi-council slots, other assistants, and Hermes-managed
agents — is recorded as a candidate or advisory-only entry. None of
them is an approved, eligible voter. Candidate records carry no
voting weight.

### Quorum eligibility after Chief-office approvals

The approved quorum rule (proposal section 6.1) requires at least
**three eligible, distinct, human-approved AI identities**, spanning
at least **two distinct organizational domains**, before a weighted
AI tally may be treated as a valid AI recommendation.

On 2026-12-16 the human operator approved all three Chief offices
(Chief of Staff, Chief of Operations, Chief of Information) as
eligible 8-point seats in this registry, alongside the previously
approved Wally logical binding. There are therefore **four** eligible
AI identities across four organizational domains, and quorum is
arithmetically reachable when at least three of them cast valid
positions. Eligibility is not activation: voting remains
not activated, tallies remain recommendations only, and the
pre-activation prerequisites below (independent security review,
infrastructure failure tests, recovery testing, trust-root decision,
registry write protection) still apply. Autonomy state was re-read
on 2026-12-31: since 2026-12-30, by explicit human-operator
directive, all three Chief repositories carry uniform autonomy
configuration (`enabled`, `allow_merge`, and `allow_deploy` all
true, with required checks), superseding the 2026-12-16 dormant-flag
drift this document originally flagged. Effective autonomous
merge/deploy remains fail-closed behind authenticated exact-head
evidence gating. Seat approval itself enables none of this, and
live autonomy state must still be re-read before any activation.

This does not limit the human operator. Quorum governs only the
validity of an AI recommendation; the human operator's independent
decision authority, fixed majority, and unconditional override are
unaffected, with or without any AI tally.

## How to run the tests and validator

From the repository root, with Python 3:

```bash
python -m unittest discover -s tests -p 'test_governance_activation.py' -v
python scripts/validate_governance_registry.py config/governance-registry.json
```

The first command runs the governance unit tests. The second validates
the canonical registry against the registry invariants in
`scripts/governance.py` (the JSON Schema in
`schemas/governance-registry.schema.json` states the same contract)
(unique canonical IDs, alias resolution, weight-class caps, approval
records present for every eligible identity) and fails closed with a
non-zero exit on any violation.

The full repository test suite, which CI also runs, is:

```bash
python -m unittest discover -s tests -v
```

## Evidence

Recorded at implementation time; values are filled in from the exact
commit under review, not copied from an earlier run.

| Evidence item | Value |
| --- | --- |
| Governance unit tests | 73 tests, all passing (local run 2026-12-16; CI re-runs on the PR head) |
| Registry contents | 39 participants: 5 approved and eligible (human operator, Wally, three Chief offices), 32 candidate, 2 advisory-only; 4 eligible AI identities |

Test coverage is unit-level: registry validation, tally arithmetic
(including tie, abstention, unavailable, stale, and duplicate
positions), quorum determination, and history hash-chain integrity.
The infrastructure failure tests listed in section 6.2.6 of the
proposal — orchestrator crash with in-flight reconciliation, connector
outage, audit-store outage, CI outage, credential-compromise
containment, backup restore and rollback under partial outage — are
**not** demonstrated by this implementation and remain outstanding
pre-activation work. Passing unit tests are not evidence that those
failure modes are handled in operation.

## Threat model and residual risks

The system being protected is the integrity of the recommendation
record: who was eligible, what position each identity took, what the
tally and quorum determination were, and what the human operator
decided. The assets are the registry, the decision records, and the
append-only history. The tally itself authorizes nothing, which bounds
the blast radius of a tally error — but a corrupted record could still
mislead a human decision, so record integrity is the security goal.

**Identity spoofing: a position submitted under another participant's
canonical ID.**

- Mitigation: Positions must reference a canonical registry ID and pass
  schema and eligibility validation.
- Residual risk: **High.** Without platform-issued identifiers or
  signatures, attribution rests on the submission channel, not on
  cryptographic proof. Wally's binding is a human-approved logical key;
  no platform runtime ID exists to check against. Anyone or anything
  able to write a decision record can claim any canonical ID.

**Registry tampering: adding a fake eligible identity, changing weights,
or approving oneself.**

- Mitigation: Registry changes land through reviewed pull requests; the
  validator rejects structurally invalid registries.
- Residual risk: **High.** Write access to the registry is the root of
  trust for the whole system. Until branch protection and required human
  review specifically cover the registry and policy files, anyone with
  merge access can manufacture eligibility. No participant may register
  or approve itself — that rule is currently procedural, not enforced by
  the code.

**History tampering: editing or deleting recorded decisions.**

- Mitigation: Append-only history with a hash chain; modification of a
  recorded entry breaks the chain and is detected on validation.
- Residual risk: **Medium.** A hash chain detects tampering; it does not
  prevent it. An attacker with write access can rewrite the whole chain
  from genesis and produce a self-consistent fake history. Detection
  depends on an externally held copy or anchor hash, which does not yet
  exist.

**No signatures or trust roots.**

- Mitigation: None yet, by design: production trust-root provisioning is
  a reserved decision that has not been made.
- Residual risk: **High for activation.** There is no signing key, no
  attestation, and no root of trust outside the repository. The human
  override is likewise not yet enforced through a trust boundary outside
  agent-writable repositories, as section 7 of the proposal requires.

**Prompt injection in rationale or evidence text.**

- Mitigation: Rationale and evidence references are recorded as data;
  the tally reads only structured position fields.
- Residual risk: **Medium.** The tally cannot be injected, but the human
  reader can. A crafted rationale, or evidence text quoted into one,
  could attempt to steer the human operator or a later agent that reads
  the record. Records must be treated as untrusted text when consumed by
  other agents.

**Correlated agents presented as independent.**

- Mitigation: Canonical-identity deduplication; shared
  model/provider/parent lineage is recordable in the registry.
- Residual risk: **Medium.** Deduplication stops one identity voting
  twice; it does not make distinct identities independent. Agents
  sharing a model, prompt, context, evidence source, or parent execution
  can produce correlated positions that look like corroboration. Quorum
  counts identities and domains, not independence of reasoning.

**Replay and stale positions.**

- Mitigation: Positions bind to a decision ID and policy version; stale-
  version positions are excluded.
- Residual risk: **Low–medium.** Binding is only as strong as the
  record-writing channel; without signatures, a replayed position is
  indistinguishable from a fresh submission by the same identity.

**Automated review mistaken for security review.**

- Mitigation: This document states the limitation explicitly.
- Residual risk: **Medium.** Automated code-review tools (for example
  CodeRabbit or Codex) commenting on the implementation pull request are
  **not** an independent security review and must not be cited as one.
  They do not examine the threat model, the registry trust boundary, or
  operational recovery.

## What remains before activation

Activation is blocked until each of the following is done and
recorded. This list is in addition to the unresolved human decisions
in section 9 of the proposal (which external assistants are in scope,
the fleet-wide consensus mechanism, and which categories of autonomous
execution, if any, may ever be activated).

1. **Individual participant approvals.** Done for quorum purposes:
   the three Chief offices were approved as eligible 8-point seats on
   2026-12-16, giving four eligible AI identities across four
   domains. Every further identity (Chief-local profiles, council
   agents, Hermes agents, external assistants) still requires its
   own individual human approval — canonical ID, owner, capabilities,
   domains, scope — after fleet reconciliation establishes which
   candidates are real, distinct, and currently operated. The
   2026-12-16 dormant-flag drift was resolved on 2026-12-30 by the
   human operator's directive enabling uniform autonomy
   configuration across all three Chief repositories (re-read and
   confirmed 2026-12-31); live autonomy state must be re-read again
   before activation.
2. **Independent security review.** A reviewer independent of the
   implementation examines the registry trust boundary, identity
   attribution, history integrity, and this threat model, and the
   findings are dispositioned. Automated PR review does not satisfy
   this item.
3. **Recovery testing.** The section 6.2.6 failure tests are
   exercised, including registry/policy mismatch, audit-store outage
   and integrity mismatch, backup restore, rollback, and human
   override under partial infrastructure outage, with results and
   residual risks recorded.
4. **Trust-root provisioning decision.** The human operator decides
   whether and how signing keys and overarching trust roots are
   provisioned, where root custody lives, and how the human override
   is enforced outside agent-writable repositories. Until this
   decision is made, there are no signatures and no trust roots, and
   activation claims must not imply otherwise.
5. **Registry write protection.** Branch rules and required human
   review specifically cover the registry, schemas, tally code, and
   policy documents, so eligibility and weights cannot change without
   the human operator's explicit approval on the exact change.

## The activation decision

When the items above are complete, activation is a single explicit
decision by the human operator. It would be put to Alex in exactly
this form:

> **Activation question:** Do you approve activating weighted AI
> governance recommendations for the ZQM Observatory, meaning that
> tallies produced by `scripts/governance.py` from the canonical
> registry in `config/governance-registry.json` may be treated as
> valid AI recommendations when — and only when — they meet the
> approved quorum of at least three eligible, distinct,
> human-approved AI identities spanning at least two organizational
> domains, under the 51 / 8 / 8 / 8 / 25 allocation, with every
> tally, dissent, and human disposition recorded in the append-only
> decision history?

A yes to that question authorizes only:

- treating quorum-meeting tallies as valid AI **recommendations** to
  the human operator, recorded as described above; and
- operating the registry, tally, and history machinery for that
  purpose, with participant approvals continuing to be granted
  individually by the human operator.

A yes to that question does **not** authorize:

- any change to participant permissions, tool, network, filesystem,
  or repository access;
- provisioning, rotation, revocation, or recovery of trust roots or
  signing keys;
- autonomous execution, protected merges, releases, deployment, or
  publication;
- fleet-wide unanimity claims, scope-expansion approvals, or
  permission recommendations being treated as granted;
- adding, approving, or reweighting any participant; or
- any reserved action listed in section 7 of the proposal.

Each of those requires its own explicit affirmative human
authorization. Silence, a quorum-meeting tally, or unanimous AI
agreement is never a substitute.

## Related documents

- [Weighted AI governance model proposal](weighted-ai-governance-model-proposal.md):
  the approved allocation, quorum rule, failure protocol, reserved
  decisions, implementation plan, and unresolved human decisions.
- [Fleet agent inventory](fleet-agent-inventory.md): the preliminary
  candidate census this registry draws from; not itself a registry.
- [Roadmap](roadmap.md): stage gates, including the Stage 1 checklist
  this implementation is tracked under.
