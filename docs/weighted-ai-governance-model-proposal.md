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
|---|---:|---|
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
|---|---|---|
| Chief of Staff (CoS) | [zqm-chief-of-staff](https://github.com/ZQM-Computing/zqm-chief-of-staff) | Mission framing, priorities, evidence acceptance, cross-Chief coordination, canonical ledger |
| Chief of Operations (COO) | [zqm-chief-of-operations](https://github.com/ZQM-Computing/zqm-chief-of-operations) | Delivery feasibility, implementation, QA, artifact lineage, recovery and rollback |
| Chief of Information (CoI) | [zqm-chief-of-information](https://github.com/ZQM-Computing/zqm-chief-of-information) | External evidence acquisition, ETL, source permissions, provenance, freshness, data quality |

The existing Three-Chief contract already defines CoI → CoS evidence acceptance → COO execution. The weighted model must preserve this workflow. A vote cannot convert a CoI evidence packet into an accepted task or authorize COO execution. The Chief offices remain separately accountable to their repository charters and existing action boundaries.

## 5. Initial AI-agent inventory from GitHub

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
- **Wally:** referenced by the Chief of Staff and COO charters as an assistant/agent. The inspected Chief `config/agents.json` files do not define a Wally role. Wally therefore remains a referenced but not yet reconciled registry identity.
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

The human operator approved the proposed 51 / 8 / 8 / 8 / 25 allocation as the starting governance model on 2026-12-16; approved the participation structure on 2026-12-16; and approved the identity and duplicate-prevention policy on 2026-12-16. The approved identity policy requires one human-approved canonical identity per participant, alias/profile reconciliation, inherited identity for child processes by default, human approval for separately registered specialists, and advisory-only status for unknown or ambiguous identities. This approval does not activate voting, change repository permissions, or authorize production trust-root provisioning. The following items remain for explicit human review:

- identify Wally's canonical runtime, owner, and repository/ledger identity;
- decide which additional external assistants/providers are currently in scope;
- define tie, abstention, unavailable-agent, and stale-vote behavior;
- decide which low-risk decisions may use an AI recommendation without waiting for the human, while preserving the reserved-action list above.

No unresolved item in this document is silently treated as approved. The allocation approval is limited to the starting model and does not approve any implementation or activation.

## 10. Evidence reviewed

- `zqm-chief-of-staff/CHARTER.md`, `config/agents.json`, `docs/AGENT_PROTOCOL.md`, `docs/THREE_CHIEF_AGENT_BLUEPRINT.md`, and `docs/THREE_CHIEF_GOVERNANCE_2026-11-07.md`.
- `zqm-chief-of-operations/CHARTER.md`, `config/agents.json`, `config/autonomy.json`, and `docs/THREE_CHIEF_GOVERNANCE_2026-11-07.md`.
- `zqm-chief-of-information/CHARTER.md`, `config/agents.json`, `docs/CHIEF_LINK.md`, and `docs/THREE_CHIEF_GOVERNANCE_2026-11-07.md`.
- `zqm-ai-master/app/orchestrator/agent_registry.py`, `app/orchestrator/void_council.py`, and `app/void_council_history.jsonl`.
- `zqm-agent/README.md` and `AGENTS.md`.
- Chief repository commit history, including Hermes-attributed changes.

**Verification limitation:** GitHub file contents and commit history were inspected. This document does not claim that all listed profiles are deployed, online, independently authenticated, or currently available. Runtime state, complete external assistant inventory, and production enforcement remain unverified.
