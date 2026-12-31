# Governance activation: implementation record

**Status:** Implementation built; **not activated**.
**Date:** 2026-12-16; security-review disposition updated 2026-12-31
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

This document is **not an independent security review**. An
independent review was performed on 2026-12-31 against head
`ec346782`; its verdict was **do not activate**. The code-level
findings were fixed on 2026-12-31 (see the disposition table below);
the operational findings (key provisioning/custody, registry write
protection, history-anchor custody, live recovery drills) remain open
human decisions and continue to block activation.

## What is being implemented

The implementation covers steps 2–5 of the implementation plan in
section 8 of the proposal: a canonical participant registry, a
versioned decision schema, a deterministic weighted tally, and
append-only decision history. It deliberately does not cover step 1
(full fleet reconciliation), step 6 enforcement (registry write
protection), step 7 adversarial testing beyond unit-level cases, or
step 8 live recovery drills (independent security review and
simulated-fault recovery testing were completed 2026-12-31; see
disposition table and failure-test matrix).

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

That allocation is a policy model. As of 2026-12-31, **five**
participants are human-approved in the registry: the human operator
(Alex) at the fixed 51-point majority; Wally
(`zqm.agent.museai.wally`), whose logical binding the human operator
approved on 2026-12-16 (a human-approved logical identifier, not a
platform-issued binding); and the three Chief office seats, approved
as eligible 8-point seats on 2026-12-16. Every other candidate in the
[fleet agent inventory](fleet-agent-inventory.md) — Chief-local role
profiles, the Void Council named agents, the multi-council slots,
other assistants, and Hermes-managed agents — is recorded as a
candidate or advisory-only entry with no voting weight.

Approval and eligibility are **not authentication**. The registry
currently declares `verification.method: "none"` for every
participant: no signing keys are provisioned. Since the 2026-12-31
hardening, a position counts only with a valid Ed25519 attestation
bound to the canonical identity, the decision ID, and the position
content hash, verified against registry-declared material — so with
no material declared, **no position can count and no human
disposition is accepted**, and no tally can reach `ok`. That is the
intended fail-closed state until the human operator makes the
trust-root/key-provisioning decision.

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
**substantive** (support/oppose), authenticated, in-scope positions.
Abstentions are recorded but never satisfy quorum. Eligibility is not activation: voting remains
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
| Governance unit tests | 110 tests, all passing (73 original + 14 security-review regressions + 23 failure/recovery tests; local run 2026-12-31; CI re-runs on the PR head) |
| Registry contents | 39 participants: 5 approved and eligible (human operator, Wally, three Chief offices), 32 candidate, 2 advisory-only; 4 eligible AI identities |

Test coverage is unit-level: registry validation, tally arithmetic
(including tie, abstention, unavailable, stale, and duplicate
positions), quorum determination, history hash-chain integrity, and
the 2026-12-31 review probes as regression tests (forged
positions/disposition, tampered/wrong-signer attestations, time-window
and transplant rejection, Chief scope filtering, abstention quorum,
schema-strength registry validation, anchored history
truncation/rewrite detection, malformed-input handling).
The section 6.2.6 infrastructure failure tests were exercised on
2026-12-31 as simulated-fault tests
(`tests/test_governance_failure_recovery.py`, 23 tests, temp
directories and monkeypatched I/O, no network, no live
infrastructure). Results are recorded in the matrix below. Simulated
faults demonstrate the code's fail-closed behavior; they are **not**
live operational drills and do not demonstrate real orchestrator,
connector, or CI outage handling, real credential-compromise
containment, or anchor custody in operation.

## Section 6.2.6 failure / recovery test matrix (2026-12-31)

| Scenario (proposal section 6.2.6) | Expected | Observed | Result |
| --- | --- | --- | --- |
| Participant unavailable, duplicated, stale, suspended mid-decision | Only clean substantive positions count; quorum fails closed; no weight transfer | 1 of 3 Chief offices counted, missing offices named, status not `ok` | Pass |
| Chief office unavailable, no weight transfer | 8 points uncast, never reassigned | Covered in unit suite + partial-outage tests | Pass |
| Provider/model fallback, no vote multiplication | One canonical identity, one position | Covered in unit suite (duplicate/alias/subprocess) | Pass |
| Registry/policy mismatch; stale-cache hash | No position counts; fail closed | `stale_registry_cache` / policy mismatch, recommendation `none`; caller pin overrides decision pin | Pass |
| Orchestrator crash, in-flight reconciliation, idempotent retry | Recompute identical; double-record refused | Tally bit-identical on retry; replayed history append refused | Pass (simulated) |
| Connector outage (evidence source), rate limiting, schema drift | Dependent positions invalidated; flood/drift fail closed; no partial tally as valid | Evidence withdrawal excluded all dependents; 201-position flood `invalid_decision`; drifted position excluded, quorum lost | Pass (simulated) |
| Attestation source outage | Unattested positions never count on claimed identity | All excluded `unauthenticated_position` | Pass (simulated) |
| Evidence withdrawal/corruption | Dependent positions invalidated | As above | Pass |
| Deterministic tally failure, tie, abstention, quorum failure | No winner/recommendation declared | Covered in unit suite | Pass |
| Audit-store outage (missing/unwritable/full disk) | Recording errors surface; nothing silently recorded; human authority unaffected | Append raised `OSError`, store byte-identical at anchor; authenticated disposition still accepted by tally | Pass (simulated) |
| Crash mid-append (partial line) | Corruption detected, appends refused until restore | Verify failed, append refused; truncation to anchored backup restored service | Pass |
| Full-disk partial write | No partial line poisoning the chain | **Defect found and fixed 2026-12-31:** `append_history` now rolls back to pre-append size on `OSError`; retry succeeds exactly once | Pass after fix |
| History truncation, fork, wholesale rewrite, anchor mismatch | Detected against externally held anchor | All detected; unanchored self-consistent rewrite passes chain check alone (documented limit) | Pass with anchor |
| Concurrent append contention | No fork, no lost entries | 8 concurrent appends serialized by file lock; chain verified, count exact | Pass |
| Credential/key compromise containment | Suspended/rotated/revoked identity cannot count; forged human disposition rejected | Suspension requires revoking verification material (else registry invalid); old-key and revoked-key attestations excluded; disposition unaccepted | Pass (simulated) |
| Clock skew / future timestamps | Beyond 5-minute skew excluded; within skew accepted | Future position and future disposition rejected; within-skew position counted | Pass |
| Backup restore, rollback, human override under partial outage | Restore to anchored registry+history; rollback visibly absent vs newer anchor; human decides without quorum | Restore verified against anchor, tally healthy; rollback detected vs newer anchor; authenticated disposition accepted with 2 offices unavailable | Pass (simulated) |
| GitHub/CI/runner outage, exact-head check enforcement | No merge/activation on missing or stale checks | **Not demonstrated by these tests** — tally code has no CI integration; exact-head enforcement is repository process, still to drill live | Open |
| Real orchestrator/connector outage, real compromise, anchor custody | Operational containment and recovery in live systems | **Not demonstrated** — simulated faults only; requires live drills and human custody decisions | Open |

Section 8 status after this run: step 8's recovery-testing component
is satisfied at the simulated-fault level with results recorded
above; live-infrastructure drills, trust-root provisioning, registry
write protection (step 6), anchor custody, and fleet reconciliation
(step 1) remain open and continue to block activation.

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

- Mitigation: A position counts only with a valid Ed25519 attestation
  bound to the canonical identity, decision ID, and content hash,
  verified against registry-declared verification material; the human
  disposition likewise. Claimed IDs alone never count, and generic
  role-word aliases are rejected in the registry.
- Residual risk: **Blocked on key provisioning.** No verification
  material is declared yet, so the system fails closed (nothing
  counts). Once keys exist, residual risk becomes key custody and
  compromise containment, which are trust-root decisions.

**Registry tampering: adding a fake eligible identity, changing weights,
or approving oneself.**

- Mitigation: The validator enforces the registry schema contract in
  code (exact key sets, canonical-ID/domain patterns, approval-record
  shape with the human operator as approver, no self-approval, no
  privilege keys), and every tally requires a registry-hash pin.
- Residual risk: **High until write protection exists.** Verified
  2026-12-31: the default branch has no protection and no rulesets, so
  anyone with merge access under the shared account can still land a
  self-approving registry that passes validation. Required fix
  (human decision, not code): branch protection or a ruleset requiring
  the human operator's review approval — with agent accounts unable
  to approve or merge — specifically covering
  `config/governance-registry.json`, `schemas/`,
  `scripts/governance.py`, `scripts/validate_governance_registry.py`,
  and the governance policy documents.

**History tampering: editing or deleting recorded decisions.**

- Mitigation: Append-only hash-chained history with exclusive append
  locking, symlink refusal, strict-JSON parsing (duplicate keys and
  NaN/Infinity rejected), and external-anchor support:
  `history_anchor()` returns count + head hash, and verification or
  append against that anchor detects tail truncation, fork, and
  wholesale rewrite.
- Residual risk: **Medium until anchor custody exists.** Without an
  externally held anchor, truncation/rewrite remain undetectable in
  principle. Recording the anchor outside the writable store as part
  of each human disposition is an operational decision still to make.

**No provisioned keys or trust roots.**

- Mitigation: Attestation verification is implemented and fail-closed;
  absent material, nothing counts and no disposition is accepted.
- Residual risk: **High for activation.** Key provisioning, custody,
  rotation, revocation, and compromise containment are reserved
  trust-root decisions that have not been made. The human override is
  not yet enforced through a trust boundary outside agent-writable
  repositories, as section 7 of the proposal requires.

**Prompt injection in rationale or evidence text.**

- Mitigation: The tally reads only structured fields; a
  Unicode-normalized instruction-text guard scans every free-text
  field (rationale, role, uncertainty, evidence references, conflicts,
  title, disposition rationale) and quarantines matches.
- Residual risk: **Medium.** The guard is narrow and bypassable in
  principle; it is not injection proof. The tally cannot be injected,
  but the human reader can. A crafted rationale, or evidence text quoted into one,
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

- Mitigation: Positions bind to a decision ID, policy version, time
  window (`opened_at`..`deadline`, not future-dated), and attestation
  content hash; transplanted, pre-open, post-deadline, and
  future-dated positions are excluded, and duplicate resolution is
  order-independent.
- Residual risk: **Low** once keys are provisioned; until then the
  fail-closed authentication gate dominates.

**Automated review mistaken for security review.**

- Mitigation: This document states the limitation explicitly.
- Residual risk: **Medium.** Automated code-review tools (for example
  CodeRabbit or Codex) commenting on the implementation pull request are
  **not** an independent security review and must not be cited as one.
  They do not examine the threat model, the registry trust boundary, or
  operational recovery.

## Security-review disposition (2026-12-31)

Independent review of head `ec346782` returned **do not activate**.
Disposition of each finding:

| Finding | Disposition | Evidence |
| --- | --- | --- |
| C1 No authentication (forgeable votes + human 51) | Fixed in code; activation still blocked on key provisioning (human trust-root decision) | Ed25519 attestation bound to identity + decision ID + content hash for positions and human disposition; absent/unverifiable = excluded/unaccepted; regression tests `test_c1_*`, RFC 8032 vector test |
| C2 Registry unprotected; self-approval procedural | Deferred to human operator (branch protection/ruleset); validator + registry-hash pin hardened in code | Exact required paths recorded in threat model and item 5 below; no protection settings changed by this implementation |
| H1 History truncation/rewrite/fork; racy append | Fixed in code; anchor custody deferred to human operator | `history_anchor()`, anchored verify/append, exclusive file lock, symlink refusal; `test_h1_*` |
| H2 No decision/time binding; future replay override | Fixed | `decision_id` binding, opened/deadline/future window, order-independent duplicates; `test_h2_*`, `test_m3_*` |
| H3 Chief scope bypass; abstention-carried quorum | Fixed | Scope filters all AI seats; domains are controlled tokens; quorum counts substantive positions only; `test_h3_*` |
| H4 Validator weaker than schemas | Fixed | Schema contract enforced in `validate_registry` (exact keys, patterns, approval shape/approver/date, activation flags, domain tokens); schemas updated to match; `test_h4_*` |
| M1 Malformed-input crashes / history poisoning | Fixed | Typed fail-closed errors; entry shape validated on append; UTF-8 errors reported; `test_m1_*` |
| M2 Duplicate JSON keys / NaN in history | Fixed | Strict loads everywhere; `allow_nan=False`; `test_m1_m2_*` |
| M3 Order-dependent determinism | Fixed | Tie-break on canonical position JSON; `test_m3_*` |
| M4 Injection guard bypassable / one field | Strengthened; residual risk recorded | NFKC + confusable folding + zero-width handling; all free-text fields scanned; records remain untrusted text; `test_m4_*` |
| M5 Evidence/uncertainty/conflicts not implemented | Fixed | Non-empty evidence or explicit reason; `uncertainty` + `conflicts` required; `test_m5_*` |
| M6 Registry-hash pin optional | Fixed | Pin required for tally validity (`missing_registry_hash_pin`); `test_m6_*` |
| M7 Self-contradictory eligibility section | Fixed | Eligibility section rewritten to the five-approved state, date-stamped |
| M8 No size limits | Fixed | Caps on positions, rationale, title, evidence refs, registry, history file/entry |
| L1 Float weight beside fraction | Documented | Float labeled display-only in code; fraction authoritative |
| L2 `tally` vs `validate_decision` divergence | Fixed for disposition | Tally itself rejects unauthenticated/malformed-dated dispositions; both should still run in a recording pipeline |
| L3 Pool-share dilution / correlated identities | Recorded risk | Unchanged policy arithmetic; noted in threat model |
| L4 Test fixture approval shape violated schema | Fixed | Fixture uses schema approval shape and canonical IDs |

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
2. **Independent security review.** Done 2026-12-31 (verdict: do not
   activate); code findings fixed and regression-tested the same day.
   The operational findings below remain open. Automated PR review
   does not satisfy this item and was not cited as doing so.
3. **Recovery testing.** Simulated-fault section 6.2.6 tests done
   2026-12-31 (23 tests, matrix above; one defect found and fixed:
   partial-write rollback in `append_history`). Still open: live
   drills — real orchestrator/connector/CI outage handling,
   exact-head check enforcement under CI outage, and real
   credential-compromise containment — which simulated faults do
   not demonstrate.
4. **Trust-root / key-provisioning decision.** Attestation
   verification is implemented, but the human operator must decide
   whether and how per-identity signing keys are provisioned, where
   custody lives, and how rotation/revocation/compromise containment
   and the human override are enforced outside agent-writable
   repositories. Until material is declared in the registry, no
   position counts and no disposition is accepted.
5. **Registry write protection.** Branch protection or a ruleset
   requiring the human operator's review approval (agent accounts
   unable to approve/merge those paths) specifically covering
   `config/governance-registry.json`, `schemas/`,
   `scripts/governance.py`, `scripts/validate_governance_registry.py`,
   and the governance policy documents.
6. **History-anchor custody.** Decide where the externally held
   history anchor (count + head hash) lives and record it as part of
   each human disposition; without it, truncation/rewrite detection
   cannot be claimed.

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
> domains, casting authenticated, substantive, in-scope positions
> under the 51 / 8 / 8 / 8 / 25 allocation, with every tally,
> dissent, and authenticated human disposition recorded in the
> append-only, externally anchored decision history?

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
