# Weighted AI governance model — proposal

**Status:** Human-approved starting allocation; governance implementation remains pending. Approval recorded 2026-12-16.  
**Date:** 2026-12-16  
**Owner:** Sole human operator  
**Repository:** `ZQM-Computing/zqm-observatory`  
**Purpose:** Define how the human operator, three ZQM Chief offices, registered AI agents, assistants, and supporting systems contribute to Observatory decisions without weakening human control of overarching trust roots.

## 1. Governing principle

This is a human-governed, AI-participatory decision system—not an autonomous AI democracy.

The human operator retains:

- the highest individual and aggregate decision weight;
- permanent, direct access to overarching trust roots and root-recovery controls;
- final approval authority for trust-root changes and other reserved actions;
- an unconditional override of any recommendation, tally, or AI decision;
- the ability to suspend any agent, assistant, model, connector, or automated workflow.

AI participants may independently research, deliberate, vote, propose changes, create branches and pull requests, run permitted tests, and advance scoped code/data work under repository policy. Participation does not grant permission to expand scope, self-assign authority, change voting weights, modify root custody, merge protected changes, deploy, or perform other reserved actions.

## 2. Proposed 100-point influence model

The following allocation is a proposal for ordinary decision recommendations:

| Participant class | Proposed weight | Boundary |
| --- | ---: | --- |
| Human operator | **51 points** | Fixed majority; final decision and override authority |
| Chief of Staff office | 8 points | Cross-project priorities, mission framing, evidence acceptance, canonical task/decision ledger |
| Chief of Operations office | 8 points | Execution feasibility, implementation, delivery, QA, rollback |
| Chief of Information office | 8 points | Source quality, collection legality/permissions, provenance, freshness, data quality |
| All other registered AI agents and assistants | **25 points collectively** | Shared capped pool; each eligible identity receives a bounded share, not an unlimited new vote |
| **Total** | **100 points** | AI participants collectively cannot outvote the human operator |

The three Chief offices are repo-level delegates, not three additional humans. Their 8-point votes are distinct domain assessments. Each office may consult its configured specialist roles and child agents, but Chief-local specialists may also submit their own independently attributable positions in the shared 25-point pool when they have a separately registered, eligible identity. The Chief's office vote remains separate and cannot absorb, duplicate, transfer, or multiply a specialist's pool weight. A Chief or specialist may not cast multiple positions under aliases or inherited subprocess identities.

The 25-point agent/assistant pool is shared by all eligible registered AI identities other than the three Chief office seats, including Chief-local specialists, Void Council agents, and other registered assistants. It is not multiplied by the number of subprocesses, model calls, retries, sessions, or aliases. For a decision, only agents whose registered capabilities are relevant may cast a position. Start with equal shares among eligible, distinct identities; do not apply performance-based multipliers until a documented calibration dataset and review process exist. Unused weight remains uncast rather than being silently reassigned to the most active agent. A Chief may synthesize specialist findings into its office position, but that synthesis does not create additional pool weight or erase the specialist's separately recorded position.

**Important:** These are recommendation weights, not signing authority, GitHub permissions, or a replacement for protected-branch rules.

## 3. Eligibility, identity, and anti-inflation rules

Every voting participant must have a stable, human-approved registry identity with:

- canonical participant ID and aliases;
- accountable owner/maintainer and originating repository or runtime;
- role, declared capabilities, and decision domains;
- runtime/provider/model and version where known;
- tool, filesystem, network, and repository scope;
- current enabled/suspended status;
- evidence lineage and run identifiers;
- assigned weight class and effective policy version.

Apply these human-approved identity and duplicate-prevention rules:

1. One canonical identity may cast at most one position per decision, regardless of how many times it runs. Aliases and duplicate role profiles resolve to that identity; they do not create additional votes.
2. A subagent, spawned worker, retry, session, or model call inherits its registered parent identity unless the human operator explicitly approves a separately registered independent participant.
3. Duplicate role profiles and aliases across the three Chief repositories must be reconciled before weights are assigned. Matching role labels across repositories are not automatically separate independent voters.
4. Deterministic scripts and validators contribute evidence and machine findings; they do not cast subjective votes. A model, model provider, or execution backend is not itself a voter.
5. Unregistered, unknown, stale, disabled, or identity-ambiguous participants may submit clearly attributed evidence for review but have no voting weight.
6. No participant may register itself, approve its own identity or weight, change its own permissions, or alter the voting policy. Registry admission and identity separation remain under human control.
7. A separately registered specialist may cast its own position only when its identity, owner, capabilities, and scope have been reviewed and approved by the human operator.
8. A participant's contribution must identify the exact decision, evidence considered, position, rationale, uncertainty, and conflicts of interest.

## 4. Repository-level Chief representation

The three Chief repositories establish three domain seats:

| Office | Repository | Decision contribution |
| --- | --- | --- |
| Chief of Staff (CoS) | [zqm-chief-of-staff](https://github.com/ZQM-Computing/zqm-chief-of-staff) | Mission framing, priorities, evidence acceptance, cross-Chief coordination, canonical ledger |
| Chief of Operations (COO) | [zqm-chief-of-operations](https://github.com/ZQM-Computing/zqm-chief-of-operations) | Delivery feasibility, implementation, QA, artifact lineage, recovery and rollback |
| Chief of Information (CoI) | [zqm-chief-of-information](https://github.com/ZQM-Computing/zqm-chief-of-information) | External evidence acquisition, ETL, source permissions, provenance, freshness, data quality |

The existing Three-Chief contract already defines CoI → CoS evidence acceptance → COO execution. The weighted model must preserve this workflow. A vote cannot convert a CoI evidence packet into an accepted task or authorize COO execution. The Chief offices remain separately accountable to their repository charters and existing action boundaries.

## 5. Initial AI-agent inventory from GitHub

A separate [preliminary cross-estate fleet inventory](fleet-agent-inventory.md) records the current repository-level evidence, source blob identifiers, candidate participant sets, infrastructure-versus-agent distinctions, and unresolved reconciliation work. The expanded reconnaissance identifies (a) a further ZQM-AI-Council candidate set described as four councils × eight specialized agent slots in `zqm-multiagent`, which the user has since unarchived (GitHub metadata verified `archived=false`), and (b) ZQM Labs game-development AI workflows for content/live-ops and playtest/organizer support. The latter's capability map points to Hermes skill modules that are not present in the current published 225-skill inventory, so its exact agent identities and deployment remain unresolved. None of these are 32 or more approved/active voters by assumption. The inventory also records ChatGPT dot as a separate personal-assistant candidate, distinct from Wally; neither is eligible for weighted tally/unanimity until its canonical identity and runtime binding are validated and human-approved. The detailed inventory is provisional, not an authoritative registry, and its counts are not additive.

This is an inventory of configured profiles found in the inspected repositories, not proof that every profile is currently running or available.

### 5.1 Chief-local agent profiles

The current `config/agents.json` files expose these roles:

- **Chief of Staff:** researcher, summarizer, critic, scout, auditor, hermes, chief, coo, cio, developer.
- **Chief of Operations:** analyst, summarizer, scout, hermes, developer, chief, coo, cio.
- **Chief of Information:** researcher, analyst, summarizer, scout, hermes, developer, chief, coo, cio.

These are repository-scoped role profiles. The same labels across repositories are not automatically separate independent voters. The registries show differing enablement and tool boundaries: for example, the Chief of Staff Hermes profile is disabled, while COO and CoI Hermes profiles are enabled; the CoS scout and auditor profiles are disabled, while the COO and CoI deterministic scouts are enabled. Tool access also differs by repository and role. The autonomy configurations are not aligned: CoS has `enabled=false`, `allow_merge=false`, and `allow_deploy=false`; COO and CoI have `enabled=false` but retain `allow_merge=true` and `allow_deploy=true`. The global disabled state currently prevents those flags from enabling autonomy, but the permissive dormant flags are a policy-drift risk and should be normalized before any activation. Daily spawn caps also differ (CoS 50; COO/CoI 1000) and are execution limits, not governance weights. The live enabled state must be re-read before a decision.

### 5.2 Void Council named agent pool

The `ZQM-Computing/zqm-ai-master` repository's `app/orchestrator/agent_registry.py` defines 22 named default agents:

1. ZQM-NLP-Prime
2. ZQM-Reasoning-001
3. ZQM-GIS-Analyst
4. ZQM-Hydro-Expert
5. ZQM-Infra-Monitor
6. ZQM-Synthesis-Core
7. ZQM-Memory-Store
8. ZQM-Code-Gen
9. ZQM-Network-Ops
10. ZQM-Vision-Perceptor
11. ZQM-Security-Sentinel
12. ZQM-Data-Forge
13. ZQM-Observability-Eye
14. ZQM-Garden-Warden
15. ZQM-Scheduler-Chronos
16. ZQM-Learning-Mind
17. ZQM-FLATSPACE-Lattice
18. ZQM-API-Conductor
19. ZQM-Linguist
20. ZQM-Entity-Miner
21. ZQM-Research-Spider
22. ZQM-Quantum-Lattice

The Void Council defines domain panels with presiding roles, specialists, scribes, and a minimum quorum. Its current session quality score considers coverage, confidence, quorum ratio, priority, novelty, and specificity. This is not yet a weighted ballot or governance authorization system. The agent registry's `priority_weight` is an orchestration/selection field and must not be reinterpreted as a governance vote weight. The Quantum-Lattice entry also needs configuration reconciliation because it does not expose the same `priority_weight` field as the other entries.

### 5.3 Other AI runtimes and assistants evidenced in repository history

- **Hermes / zqm-agent:** the private `zqm-agent` repository documents the Hermes runtime, tools, skills, memory, scheduled jobs, browser/terminal capability, and delegated subagents. Chief commit history includes Hermes-attributed work (for example, `hermes-zqmco`) and the configured Chief Hermes role uses `qwen2.5-7b-tuned:latest` where enabled.
- **Wally (Muse.ai):** the human operator has explicitly confirmed that Wally is the agent hosted through Meta's Muse personal-agent service, that the operator owns this agent and its tasks, and that Wally is one agent in the wider fleet. The official Muse security architecture describes one dedicated Secure VM per user, with the user's web/mobile clients connecting to that VM; the VM hosts the primary agent runtime, workspace, tools, scheduled jobs, and concurrent subagents. Accordingly, Wally is one canonical participant: clients, sessions, scheduled jobs, task runs, and delegated subagents are execution surfaces or descendants, not additional fleet agents or votes. Muse's Sentinel is a separate platform-side permission authority governing connector actions and network egress; it is not Wally, is not owned by the operator, and must not be counted as a ZQM fleet participant. A candidate internal governance key is `zqm.agent.museai.wally`; this is a proposed ZQM identifier, **not** a Meta-issued account, VM, or runtime ID, and is not yet an activated registry entry. The current Chief `config/agents.json` registries and inspected `zqm-ai-master/app/orchestrator/agent_registry.py` do not contain a Wally entry. Public official documentation reviewed describes the per-user VM architecture and safety boundary but does not expose a user-verifiable stable VM/account identifier or a supported endpoint for retrieving that identifier. No Muse account session, runtime, credentials, or private account data were accessed in this review. **Status: owner and product mapping confirmed by the human operator; internal ID proposed. The 2026-12-16 identity/runtime self-audit (recorded in the fleet inventory) found no stable Muse-issued VM/runtime/account identifier exposed through supported interfaces, so no platform-issued runtime binding is available to validate; the authentication boundary and a complete execution inventory remain unverified. Wally remains advisory-only and excluded from weighted tallies/unanimity claims until the human operator explicitly approves the logical binding `zqm.agent.museai.wally`, accepting the recorded self-audit as the binding evidence for this platform.**
- **Local Ollama models and model providers:** model runtimes are execution backends, not separate voters. Distinct agent profiles may use the same model; that does not create independent evidence or multiply their weight.
- **Scripted agents:** deterministic handlers such as queue, records, flows, and verify scouts/auditors supply machine evidence, not subjective votes.
- **Dynamic Hermes subagents and other spawned workers:** must inherit the parent identity and weight by default. They can contribute separate evidence, but cannot multiply the parent vote.

Other external assistants, providers, or agent systems found in future repository/history review must be registered by the human operator before receiving a vote. Until then they may provide clearly attributed advisory material only.

## 6. Decision procedure

For every decision eligible for weighted advice:

1. Create a decision record with stable ID, scope, risk tier, deadline, and policy version.
2. Identify the relevant Chief seats and eligible registered agents.
3. Collect independent positions before exposing other participants' conclusions where practical, reducing anchoring and copied consensus.
4. Require each position to cite evidence, state uncertainty, identify assumptions, and disclose whether it reviewed another agent's output.
5. Record the weighted tally, abstentions, missing participants, dissent, evidence gaps, and confidence. Do not treat consensus as factual verification.
6. Present the recommendation and material dissent to the human operator.
7. Record the human decision: approve, reject, modify, defer, or override.
8. Bind any resulting task or change to the decision ID and the exact approved scope.

A weighted tally may prioritize work or recommend a technical option. It never grants execution permission by itself.

### 6.1 Eligible-AI recommendation quorum — human-approved 2026-12-16

A weighted AI tally may be treated as a valid AI recommendation only when at least **three eligible, distinct, human-approved AI identities** have submitted attributable positions and those identities represent at least **two distinct organizational domains**.

- Count canonical identities, not aliases, duplicate profiles, model instances, providers, subprocesses, retries, sessions, or inherited child processes.
- Count only identities eligible for the decision's declared scope under the current approved registry and policy version.
- Organizational-domain diversity must be independently established from the participant registry; multiple profiles from one office or owner do not create multiple domains.
- If either threshold is not met, mark the AI assessment **incomplete / quorum not met**. Do not present the tally as consensus or silently lower the threshold, reassign absent weight, or substitute unregistered participants.
- Record eligible participants, organizational domains, missing/abstaining participants, and the reason quorum was or was not met.
- This quorum governs the validity of an AI recommendation only. It does not condition, delay, diminish, or supersede the human operator's independent decision authority, fixed majority weight, final approval, or unconditional override.

This is a human-approved policy rule, not an activation event. It does not enable voting, change participant permissions or weights, or authorize implementation, merge, deployment, or production trust-root provisioning.

### 6.3 Fleet-wide consensus, bounded scope expansion, and continuous development — human-approved working direction 2026-12-16

The human operator has clarified that **“all other agents” means every other AI agent registered, tracked, and utilized by Alex Zelenski, ZQM Computing, and ZQM Labs**. This is a fleet-wide standard, not a decision-local subset or a single-office quorum.

#### 6.3.1 Canonical fleet and unanimity

1. The consensus population is the complete canonical inventory of AI agents registered, tracked, and utilized across Alex Zelenski's operations, ZQM Computing, and ZQM Labs, including the three Chief offices, Chief-local specialists, Void Council agents, Hermes-managed agents, and other assistants when registered as agents in that fleet.
2. Count canonical identities once. Aliases, duplicate profiles, model instances, provider backends, subprocesses, child agents, retries, sessions, and replicas do not create additional participants or multiply votes. **Their occurrence, frequency, divergence, lineage, and concentration are nevertheless required uncertainty and observability signals.** They must be recorded and analyzed rather than discarded as irrelevant metadata.
3. Treat identity multiplicity and execution multiplicity as diagnostic evidence, not participation: alias/profile collisions may indicate unresolved identity mapping; large child-agent or replica fan-out may indicate orchestration complexity or correlated outputs; repeated retries may indicate instability or failed dependencies; divergent outputs across aliases, versions, or replicas may indicate model/configuration drift, inconsistent evidence, or uncertainty. These signals must inform confidence, evidence quality, review depth, and whether additional research or validation is required. They do not create extra votes or independent corroboration merely by being numerous.
4. Preserve parent-child lineage, canonical identity mappings, model/provider/version, prompt/configuration versions where available, retry counts and causes, replica/alias relationships, output hashes, and disagreement patterns. Distinguish genuinely independent evidence or execution from duplicated or inherited work. Do not claim independent corroboration when outputs share the same underlying source, model, prompt, context, or parent execution.
5. The requesting agent is excluded from the set of “all other agents” whose agreement is required. Every other canonical registered agent must be accounted for and must explicitly support the proposed expansion for unanimity to exist.
6. An unavailable, unresponsive, disabled, suspended, identity-ambiguous, or otherwise unresolved agent is not presumed to agree. Its missing position prevents a claim of unanimity until its status and participation are resolved under the human-approved registry policy.
7. The fleet inventory must be reconciled across the relevant Alex Zelenski, ZQM Computing, and ZQM Labs systems before this unanimity mechanism can be enforced reliably. An incomplete inventory cannot be represented as a complete fleet-wide consensus.
8. Record the registry snapshot/version, canonical participant list, each attributable position, exclusions and their reasons, decision/task ID, scope, evidence, and final unanimity determination. Any material change to the fleet inventory or proposal invalidates the prior consensus and requires a fresh review.

#### 6.3.2 Agent-requested scope expansion

An agent may ask the other agents in the fleet to expand its assigned task scope when additional work is relevant to an already approved objective. The request must state the current scope, proposed additional scope, necessity, expected benefit, alternatives, risks, dependencies, resource implications, evidence, validation criteria, and rollback or containment plan.

- The requesting agent cannot approve its own request.
- Scope expansion is supported only when every other canonical registered agent in the defined fleet explicitly agrees.
- Unanimous peer agreement establishes a fleet-supported scope decision within the existing human-approved objective, policy, risk envelope, and permission boundary.
- The approval must be bounded, task-specific, versioned, traceable, and reviewable. It does not create standing authority for unrelated work.
- If unanimity is absent, the request remains proposed. The agent may continue research, analysis, testing, and other work already authorized within its existing scope, but may not act on the unapproved expansion.
- If the proposed scope would change the approved objective, risk envelope, governing policy, or a reserved human decision, it must be escalated to the human operator regardless of AI consensus.

#### 6.3.3 Permission boundary

Agents may identify, research, and request a permission change when they believe it is relevant to an approved objective. They may submit the rationale to the entire registered fleet for review. Unanimous agreement by all other canonical registered agents is required before the request can be presented as a unanimous fleet recommendation.

**Peer consensus does not grant, modify, or activate permissions.** Credential issuance, tool/network/filesystem/repository access expansion, trust-root changes, security-boundary changes, protected-branch controls, and other permission changes remain subject to explicit human authorization and the applicable security controls. No agent may grant itself or another agent permissions, and no fleet vote can override this requirement.

#### 6.3.4 Converting recommendations and task approvals into broader working authorizations

Agents may convert an existing recommendation or task approval into a broader, bounded working authorization only when every other canonical registered agent in the fleet explicitly agrees that the expansion is necessary.

Such conversion is limited to work that:

- advances the same already approved objective;
- remains within existing permissions and security boundaries;
- is reversible and non-destructive;
- does not trigger a reserved human decision;
- has a defined scope, duration or completion condition, accountable identity, evidence trail, validation criteria, and rollback/containment plan.

The record must link the original recommendation or task approval to the expanded authorization and preserve both versions. Unanimity cannot turn an advisory recommendation into permission to perform a reserved action, change trust roots, alter governance, grant access, bypass controls, or make an external or irreversible commitment. Those actions still require explicit human authorization.

#### 6.3.5 Continuous development under uncertainty

Uncertainty is a trigger for additional research, review, and validation—not an automatic reason to stop all software, platform, or data development.

Agents should:

1. Identify the uncertainty, assumptions, affected components, and potential consequences.
2. Separate affected work from independent work and continue unaffected research, design, documentation, testing, and reversible development within existing authorization.
3. Ask other agents to conduct independent research, challenge assumptions, review evidence, and validate competing hypotheses.
4. Isolate uncertain components behind explicit boundaries, feature flags, test fixtures, branches, or non-production datasets where appropriate.
5. Record evidence provenance, source rights, versions, confidence, unresolved questions, residual risk, and identity/execution multiplicity signals (aliases, duplicate profiles, child-agent fan-out, retries, replicas, and output divergence). Treat these as uncertainty indicators, not additional participation or corroboration.
6. Escalate the specific decision or operation whose authority, integrity, safety, legality, or external side effects cannot be established; do not impose a wider stop than necessary.
7. Reassess dependent work when new evidence arrives and update the decision record and affected artifacts.

A credible security incident, compromised identity or trust root, unlawful or unauthorized data operation, destructive side effect, or other material hazard still requires containment of the affected capability. Continuity does not justify proceeding through an untrusted boundary. When safe progress is possible, continue it in parallel with investigation and validation.

#### 6.3.6 Traceable software development and release readiness

Agents are expected to contribute proactively to software, platform, and data development through documented and observable steps, including:

- requirements, design rationale, decision/task IDs, and explicit scope;
- branches, commits, pull requests, code review, and linked artifacts;
- tests, CI results, security checks, data validation, and reproducible evidence;
- logs, metrics, traces, health checks, and operational observability appropriate to the system;
- dependency, compatibility, migration, and regression analysis;
- release notes, versioned artifacts, staged/non-production validation, and rollback plans.

Agents should identify opportunities for new or amended **non-destructive** versions, prepare release candidates, demonstrate readiness with evidence, and proactively inform and encourage the human operator to review and release them. Agents may not represent a candidate as released or bypass human-controlled release gates. Protected merges, production releases/deployments, publication, and other reserved actions remain subject to explicit human authorization.

#### 6.3.7 No-unanimity and degraded-fleet behavior

- No response, abstention, timeout, or unavailable identity is not agreement.
- If any required fleet participant has not explicitly agreed, do not claim unanimity or activate the proposed expansion.
- Do not reduce the fleet population to the agents that happen to be available or relevant to the request.
- Continue unrelated, already authorized work and parallel research/review/validation where safe.
- If fleet identity or registry integrity is uncertain, do not finalize a unanimity determination; reconcile the inventory while preserving safe development continuity.
- Human authority and the reserved-action controls remain unchanged.

This is an approved working policy direction, not proof that the complete fleet inventory, consensus collection, scope-expansion enforcement, observability, or release workflow is implemented. It does not activate weighted voting or autonomous execution, grant permissions, authorize protected merges, or authorize production deployment. Implementation and activation require separate validation and explicit human authorization where reserved controls apply.

### 6.2 Failure, exception, and recovery protocol — human-approved 2026-12-16

This protocol applies when any individual agent, Chief office, model/provider, runtime, connector, evidence source, registry, orchestrator, tally service, repository control, CI system, audit store, or supporting infrastructure component is unavailable, degraded, compromised, inconsistent, or otherwise fails. The default is **fail closed for authority and fail visibly for evidence**: preserve human control, stop only the affected operation where safe, disclose the degraded state, and never manufacture a vote, quorum, successful verification, or permission.

#### 6.2.1 Required invariants

1. A failure never increases the weight, permissions, authority, or scope of another participant or component.
2. Missing, timed-out, malformed, duplicate, stale, unauthenticated, or unverifiable output is not a vote and is not evidence of agreement.
3. No retry, replica, child process, alternate model, alias, or fallback runtime creates an additional participant identity or additional vote. Their frequency, lineage, divergence, and failure patterns remain observable uncertainty signals and must be considered in confidence and validation.
4. Recompute eligibility and quorum from the current canonical registry, decision scope, policy version, and valid attributable positions. Do not lower quorum or reassign absent weight to compensate for failure.
5. Keep the human operator's independent authority, fixed majority, root access, and override intact. A system outage must not lock the human out or make an AI component the sole recovery authority.
6. Stop or isolate only the affected capability when its safe boundary is known. If integrity, identity, authorization, or trust-root status is uncertain, suspend the affected decision or operation entirely until verified.
7. Preserve original outputs, timestamps, policy/registry versions, error details, hashes, and recovery actions as append-only evidence where the audit system is trustworthy. If it is not trustworthy, do not write through it as though it were sound; preserve evidence in a separately controlled recovery channel.
8. Distinguish **unavailable**, **failed**, **abstained**, **rejected as invalid**, and **not applicable**. These states are not interchangeable.

#### 6.2.2 Position and tally semantics

- **Tie:** Record the tied alternatives and exact weighted totals. Declare no AI winner; do not break the tie by seniority, execution order, recency, or an agent selected after seeing the result. Present material options and dissent to the human operator.
- **Abstention:** Record an explicit abstention and reason if supplied. The participant remains counted as having responded for participation reporting, but its weight is uncast and contributes zero to either position. An abstention does not satisfy a requirement for a substantive position where the decision protocol requires one.
- **Unavailable / timeout:** Record no position, the timeout boundary, and any known cause. Do not treat silence as abstention, agreement, or a negative vote. A retry may be made under the same canonical identity and decision ID; only one final valid position is retained, with superseded attempts preserved in the audit trail.
- **Stale position:** Reject a position if it references a superseded policy/registry version, expired decision window, withdrawn or superseded evidence, or a materially changed decision scope. Preserve it as historical evidence, mark it stale, and request a fresh position against the current decision packet.
- **Invalid / unverifiable position:** Exclude from the tally if identity, provenance, scope, schema, timestamp, or evidence references cannot be validated. Preserve the reason for exclusion. Do not repair missing provenance by inference.
- **Quorum not met:** Mark the assessment incomplete. The remaining valid positions may be shown as partial evidence, but not represented as a valid quorum-backed AI recommendation.
- **Tie or quorum failure:** Neither blocks the human operator from making an independent decision. Any resulting action remains subject to the reserved-action and normal authorization controls.

#### 6.2.3 Failure classes and required remediation

| Failure class | Immediate containment and decision treatment | Remediation and return-to-service criteria |
| --- | --- | --- |
| One agent crashes, times out, or is unreachable | Mark that identity unavailable; preserve any partial output as non-voting diagnostic material unless it independently passes validation. Recalculate quorum without it. | Check runtime health, resource limits, logs, dependency status, and last successful heartbeat/run. Restart only within existing permissions; retry once or under a bounded retry policy using the same identity and decision ID. Validate a complete fresh response, provenance, current policy version, and absence of duplicate voting before restoring eligibility. |
| One agent returns malformed, contradictory, low-confidence, or unsupported output | Quarantine that position from the tally; retain it for review. Do not silently normalize its meaning or count unsupported claims. | Validate against the position schema; trace cited evidence; ask for a corrected, explicitly versioned response. If contradictions remain, record dissent/uncertainty and require independent review. Restore voting eligibility only for a validated position; repeated defects trigger suspension and human review of the profile. |
| Identity, alias, owner, or authorization mismatch | Immediately exclude the affected identity and any ambiguous aliases from voting. If impersonation or privilege escalation is plausible, suspend the affected credential/session and halt dependent sensitive actions. | Reconcile canonical ID, accountable owner, repository/runtime origin, aliases, capabilities, and permissions against the human-approved registry. Review audit events and credential use. Only the human operator may approve identity separation, reactivation, or permission changes. |
| Model/provider failure or model-version drift | Treat dependent agent outputs as unavailable or potentially non-comparable; do not count the provider as a voter. Preserve model/runtime/version metadata. | Verify provider health, configured model identifier, version, prompt/configuration hash, and output provenance. A fallback model may be used only within the same approved agent identity and scope; label the substitution and obtain a fresh position. Reassess comparability and quorum. |
| Chief office or its local specialist subsystem fails | Mark the office seat unavailable; do not transfer its 8 points to another Chief or to the shared pool. Specialists retain only their own previously approved identities and eligible pool positions. | Restore the affected repository/runtime from a known-good, reviewed version; inspect local configuration and autonomy flags; run role-specific tests and verify the CoI → CoS → COO handoff remains intact. Revalidate the office's identity and current enablement before accepting a new office position. |
| Registry, policy, or identity directory unavailable or inconsistent | Suspend tally finalization because participant eligibility and weight cannot be authoritatively established. Do not use a stale cache as current authority. Previously validated evidence may be displayed as provisional only. | Recover the canonical registry and policy from a human-controlled, integrity-verified source; compare version, hashes, signatures/attestations where configured, and history. Resolve discrepancies under human review. Re-run eligibility, duplicate detection, weight-cap, and quorum checks before resuming. |
| Orchestrator, scheduler, or message bus fails | Stop dispatching new work through the failed component; mark in-flight tasks as indeterminate until reconciled. Never assume a task did or did not execute solely from a missing response. | Inspect queue state, durable task records, idempotency keys, run IDs, and worker acknowledgements. Reconcile each in-flight action before retrying. Retry only idempotent work or after explicit duplicate-effect checks. Preserve parent identity and decision ID across retries. |
| Connector, API, or external integration fails | Mark the affected source/integration unavailable; do not substitute cached or alternate-source data without labeling it and checking its authority, freshness, rights, and scope. No external write is retried blindly. | Check authentication expiry, rate limits, schema changes, endpoint health, permissions, and source-specific terms. Use read-only diagnostics first. Reauthorize or change scopes only with human approval. Validate returned records, timestamps, provenance, and permitted operations before resuming. |
| Evidence source is stale, corrupted, withdrawn, or inconsistent | Quarantine affected evidence references; invalidate dependent positions if the source is material. Mark the assessment incomplete if remaining evidence cannot support the decision. | Reacquire from an authorized source where permitted; compare hashes, timestamps, versions, source identifiers, and transformations. Record lineage and rights review. Ask affected participants for fresh positions against the corrected evidence packet. |
| Tally/calculation service fails or produces inconsistent totals | Do not publish a final weighted result. Preserve individual validated positions and calculate no substitute by guesswork. | Recompute independently with a deterministic, version-controlled implementation; verify total allocation, identity deduplication, eligibility filters, uncast weight, and edge cases with tests. Compare independent results and record code/version/hash. Require human review if results differ. |
| Audit log, storage, or integrity control fails | Do not claim a complete audit trail. Halt sensitive or irreversible operations that require auditability. Do not overwrite, truncate, or silently reconstruct missing history. | Preserve available artifacts read-only; use a separately controlled recovery record if available. Restore from a verified backup or append-only replica; reconcile sequence gaps and hashes. Document any irrecoverable gap explicitly and obtain human acceptance before resuming audit-dependent operations. |
| GitHub, branch protection, CI, build, or release system fails | Treat checks as pending/failed, never passed. Keep protected changes unmerged and releases/deployments blocked. Do not bypass required reviews, protections, or trust controls. | Inspect exact commit/head SHA, workflow run, runner, permissions, artifacts, and logs. Repair the cause; rerun required checks against the exact candidate. Confirm branch protection and required reviews remain active. Human authorization remains required for protected merge/release/deploy. |
| Security incident, suspected compromise, secret exposure, or trust-root/key failure | Suspend affected identities, credentials, integrations, and dependent decisions. For suspected key compromise, follow the approved immediate revocation policy; do not grant a grace period. Stop signing/verification-dependent actions where trust is uncertain. | Preserve incident evidence; revoke compromised credentials/keys through owner-controlled procedures; assess scope and affected attestations; rotate/recover only under the approved human-controlled trust-root process. Independently verify clean state, access boundaries, recovery, and historical validation before re-enabling. |
| Host, network, filesystem, database, or infrastructure outage | Stop affected work and classify in-flight writes as indeterminate. Do not assume durability or retry non-idempotent writes. Keep unrelated verified capabilities operating only if isolation is established. | Restore from known-good backups/checkpoints; validate integrity, permissions, clocks, dependencies, and recovery point. Reconcile writes using transaction IDs and idempotency checks. Run health, security, and regression tests before resuming affected workloads. |

#### 6.2.4 Standard incident and recovery sequence

For every failure, the responsible operator or system must follow this sequence, recording each step against the originating decision/task ID:

1. **Detect and declare:** Capture component identity, failure class, detection time, affected scope, last known-good state, and whether the failure is confirmed or suspected.
2. **Contain:** Disable or isolate only the affected component where safe. Freeze dependent sensitive actions when identity, integrity, authorization, or side effects are uncertain. Do not expand another component's permissions to keep work moving.
3. **Preserve:** Retain logs, inputs, outputs, run IDs, timestamps, hashes, policy/registry versions, and relevant commit/artifact references. Protect secrets; never copy credentials into incident records.
4. **Classify impact:** Identify affected decisions, votes, evidence, tasks, external writes, credentials, and downstream artifacts. Mark dependent positions or results invalid/stale where their assumptions no longer hold.
5. **Recompute safely:** Rebuild eligible participants and valid positions from the canonical policy/registry. Recalculate quorum and totals deterministically. If any required authority or integrity source remains uncertain, keep the result incomplete.
6. **Remediate:** Repair the root cause with least privilege and reversible changes. Do not modify governance weights, identities, trust roots, permissions, or reserved controls without explicit human authorization.
7. **Validate:** Run component-specific health checks, identity/provenance checks, regression tests, security checks, and recovery/rollback tests proportionate to the failure. Verify exact versions and artifacts.
8. **Reconcile:** Account for every in-flight or externally visible side effect. Confirm whether it completed, failed, or remains indeterminate before retrying.
9. **Re-enter service:** Restore the component only after its acceptance criteria pass. Security, identity, registry, audit, trust-root, and protected-release failures require explicit human review before reactivation.
10. **Close and learn:** Record cause, impact, containment, remediation, tests, residual risk, recovery evidence, and the human disposition. Update runbooks/tests where a systemic gap was found.

#### 6.2.5 Degraded operation and escalation

- Continue independent, unaffected research or read-only work only when its inputs, permissions, and isolation remain trustworthy.
- Do not continue an operation whose correctness depends on the failed component.
- A missing Chief office does not transfer its seat or change the 51 / 8 / 8 / 8 / 25 allocation.
- A missing agent may cause quorum failure; it does not authorize quorum reduction.
- A failed evidence source may invalidate downstream conclusions even when the tally service is healthy.
- A failed registry, policy source, identity check, tally implementation, or audit-integrity control prevents a trustworthy final AI recommendation until recovered and verified.
- A suspected compromise, trust-root failure, or uncertain external side effect escalates immediately to the human operator and blocks dependent sensitive actions.
- If the human operator is unavailable, the system may preserve evidence, contain known hazards within pre-authorized controls, and perform safe read-only diagnostics. It may not approve reserved actions, alter governance, grant itself authority, or treat AI consensus as a substitute human approval.
- Emergency containment authority must be narrowly pre-authorized, logged, reversible where possible, and incapable of changing trust roots, voting policy, participant weights, or human access. If no such authority is explicitly configured, the component must fail closed and request human intervention.

#### 6.2.6 Required failure tests before activation

Before any weighted voting or autonomous execution is activated, tests must demonstrate at minimum:

- one participant unavailable, timed out, duplicated, stale, disabled, or identity-ambiguous;
- one Chief office unavailable without weight transfer;
- one provider/model fallback without identity or vote multiplication;
- registry/policy mismatch and stale cache rejection;
- orchestrator crash with in-flight task reconciliation and idempotent retry;
- connector outage, rate limiting, schema drift, and unauthorized scope rejection;
- evidence withdrawal/corruption invalidating dependent positions;
- deterministic tally failure, tie, abstention, and quorum failure;
- audit-store outage, sequence gap, and integrity mismatch;
- GitHub/CI/runner outage and exact-head check enforcement;
- suspected credential/key compromise and immediate containment;
- backup restore, rollback, recovery, and human override under partial infrastructure outage.

All tests must fail closed where authority or integrity is uncertain. Test results, versions, logs, and residual risks must be recorded. Independent security review and explicit human authorization remain prerequisites to activation.

This protocol is a human-approved policy direction, not proof that failure detection, isolation, recovery, failover, or enforcement is implemented. It does not activate voting, grant new permissions, authorize autonomous execution, or authorize merge, deployment, or production trust-root provisioning.

## 7. Reserved decisions and hard stops

The following always require explicit affirmative human authorization, regardless of the tally:

- create, rotate, revoke, recover, or change overarching trust roots or root custody;
- change participant identities, voting weights, governance policy, root administrators, or override controls;
- grant credentials, expand tool/network/filesystem permissions, or change protected-branch/security settings;
- merge protected or sensitive changes, release, deploy, publish, or make production infrastructure changes;
- approve source-specific collection, retention, transformation, display, redistribution, or commercial use;
- send external communications, make purchases/payments, or enter legal/financial commitments;
- perform irreversible or materially consequential actions.

The human override is not a substitute for authentication. Enforce it through owner-controlled credentials and a trust boundary outside agent-writable repositories. Agents must never possess the sole capability to remove, replace, or recover the human's root access.

## 8. Repository and operational implementation plan

1. Reconcile all three Chief registries, Void Council's 22-agent registry, Hermes runtime identities, Wally, and other documented assistants into a canonical participant inventory.
2. Assign stable IDs, aliases, repository ownership, capabilities, and current enablement without granting new permissions.
3. Add a versioned decision schema: decision ID, policy version, participant ID, role, weight, evidence references, position, rationale, abstention, timestamps, and human disposition.
4. Implement weighted tally as a pure, deterministic calculation with tests for duplicate identities, inactive agents, missing votes, conflicting aliases, weight caps, and human override.
5. Add append-only decision history with content hashes and links to source runs, commits, PRs, and artifacts.
6. Keep policy/registry writes under human control; agent PRs may propose changes but cannot activate them.
7. Test adversarial cases: agent self-registration, identity spoofing, cloned subprocesses, stale policy versions, replayed votes, prompt injection, compromised model output, and attempted privilege escalation.
8. Obtain independent security review and recovery testing before any production trust-root provisioning.

## 9. Unresolved human decisions

The human operator approved the proposed 51 / 8 / 8 / 8 / 25 allocation as the starting governance model on 2026-12-16; approved the participation structure on 2026-12-16; approved the identity and duplicate-prevention policy on 2026-12-16; approved the three-identity / two-domain eligible-AI quorum on 2026-12-16; approved the tie, abstention, unavailable-agent, stale-vote, and component-failure policy on 2026-12-16; and approved the fleet-wide consensus, bounded scope-expansion, continuous-development, and traceable release-support working direction on 2026-12-16. The approved identity policy requires one human-approved canonical identity per participant, alias/profile reconciliation, inherited identity for child processes by default, human approval for separately registered specialists, and advisory-only status for unknown or ambiguous identities. This approval does not activate voting, change repository permissions, or authorize production trust-root provisioning. The following items remain for explicit human review:

- decide whether to bind the human-confirmed Wally = Muse.ai identity and owner to the proposed logical registry/ledger ID `zqm.agent.museai.wally`. The 2026-12-16 identity/runtime self-audit (recorded in the fleet inventory) found no stable Muse-issued VM/runtime/account identifier exposed through supported interfaces, so no platform-issued binding is available; the authentication boundary and a complete execution inventory remain unverified, and Wally remains advisory-only unless and until the human operator approves the logical binding;
- decide which additional external assistants/providers are currently in scope;
- define and implement the operational inventory, consensus collection, enforcement, observability, and validation mechanisms for the approved fleet-wide working direction; and
- decide which additional categories of autonomous execution, if any, may be activated after implementation evidence and human review.

No unresolved item in this document is silently treated as approved. The allocation approval is limited to the starting model and does not approve any implementation or activation.

## 10. Evidence reviewed

- `zqm-chief-of-staff/CHARTER.md`, `config/agents.json`, `docs/AGENT_PROTOCOL.md`, `docs/THREE_CHIEF_AGENT_BLUEPRINT.md`, and `docs/THREE_CHIEF_GOVERNANCE_2026-11-07.md`.
- `zqm-chief-of-operations/CHARTER.md`, `config/agents.json`, `config/autonomy.json`, and `docs/THREE_CHIEF_GOVERNANCE_2026-11-07.md`.
- `zqm-chief-of-information/CHARTER.md`, `config/agents.json`, `docs/CHIEF_LINK.md`, and `docs/THREE_CHIEF_GOVERNANCE_2026-11-07.md`.
- `zqm-ai-master/app/orchestrator/agent_registry.py`, `app/orchestrator/void_council.py`, and `app/void_council_history.jsonl`.
- `zqm-agent/README.md` and `AGENTS.md`.
- Chief repository commit history, including Hermes-attributed changes.
- Wally identity follow-up (2026-12-16): current `zqm-chief-of-staff/CHARTER.md` lines 18, 44, and 94; current `zqm-chief-of-operations/CHARTER.md` line 48; current `config/agents.json` files in all three Chief repositories; current `zqm-ai-master/app/orchestrator/agent_registry.py`; and repository-name searches scoped to ZQM-Computing and ZQM-Labs. The human operator confirmed Wally = Muse.ai, personal ownership of the agent and its tasks, and that it is one agent in the wider fleet. Official Meta/Muse sources reviewed: [How We Built Safety Into Muse](https://muse.ai/blog/security-and-safety-for-ai-agents-our-approach-with-muse), [Muse security and privacy](https://muse.ai/security-and-privacy), and [Muse](https://muse.ai/). These describe a per-user Secure VM, connected clients, primary agent, subagents/scheduled work, and Sentinel's separate permission role; they do not publish a user-verifiable stable VM/account identifier or supported account-identity lookup endpoint. A Muse-specific plugin/account connector was not available in the connected tool inventory, and no Muse account session, runtime, credentials, or private account data were accessed. The proposed `zqm.agent.museai.wally` is an internal candidate key only, not a Meta-issued identifier or active registry record.

**Verification limitation:** GitHub file contents and commit history were inspected. This document does not claim that all listed profiles are deployed, online, independently authenticated, or currently available. Runtime state, complete external assistant inventory, and production enforcement remain unverified.
