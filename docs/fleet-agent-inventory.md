# ZQM fleet agent inventory — preliminary evidence register

**Status:** Preliminary repository-level census; not a complete or activated participant registry.  
**As of:** 2026-12-16  
**Owner / authority:** Sole human operator  
**Scope:** GitHub-visible ZQM-Computing and ZQM-Labs repositories and the user-confirmed external Wally/Muse.ai identity. This inventory distinguishes canonical agent identities from role profiles, execution runtimes, model backends, tools, and historical systems.

## 1. Governing rules

- A participant is a human-approved canonical agent identity, not a repository, role label, model, provider, connector, process, session, or task.
- One canonical identity contributes at most one position per decision.
- Aliases, duplicate profiles, retries, replicas, child agents, delegated workers, sessions, and model calls do not multiply participation. Their frequency, lineage, divergence, and failure patterns are uncertainty telemetry.
- Child agents and subprocesses inherit the parent identity unless the human operator explicitly approves a separate identity after reviewing owner, capabilities, and scope.
- Unknown, stale, disabled, suspended, ambiguous, or unverified identities remain advisory-only and carry no voting weight.
- This inventory is evidence for human review. It does not register participants, activate voting, grant permissions, or establish runtime availability.

## 2. Current candidate participant sets evidenced in GitHub

### 2.1 Three ZQM Chief offices

The three Chief repositories each contain a distinct office-level configuration and charter:

| Office seat | Repository | Configured role profiles | Registry evidence |
| --- | --- | ---: | --- |
| Chief of Staff | [zqm-chief-of-staff](https://github.com/ZQM-Computing/zqm-chief-of-staff) | 10 | `config/agents.json`, blob `4361cc467ceff6aed3170ed4e875423e10753c6d` |
| Chief of Operations | [zqm-chief-of-operations](https://github.com/ZQM-Computing/zqm-chief-of-operations) | 8 | `config/agents.json`, blob `3cdccc7b3250563bf7e98b39fece5e10aa9fcd1e` |
| Chief of Information | [zqm-chief-of-information](https://github.com/ZQM-Computing/zqm-chief-of-information) | 9 | `config/agents.json`, blob `eec9694e9ca94332c88b84e75df0312b5ca238e7` |

These 27 configured role profiles are not 27 independent voters. They are repository-scoped roles with overlapping labels and differing tool/enablement settings. The three office seats are the approved 8-point seats in the starting model; profiles named `chief`, `coo`, and `cio` are not extra seats or additional votes.

Observed profile details:

- CoS: `researcher`, `summarizer`, `critic`, `scout`, `auditor`, `hermes`, `chief`, `coo`, `cio`, `developer`. Its file-level `enabled` flag is true; scout, auditor, and Hermes profiles are disabled. Daily cap 50.
- COO: `analyst`, `summarizer`, `scout`, `hermes`, `developer`, `chief`, `coo`, `cio`. Its file-level `enabled` flag is true; these listed profiles are enabled. Daily cap 1000.
- CoI: `researcher`, `analyst`, `summarizer`, `scout`, `hermes`, `developer`, `chief`, `coo`, `cio`. Its file-level `enabled` flag is true; these listed profiles are enabled. Daily cap 1000.

The above are repository configuration claims, not live health checks or proof of currently running processes. Same-named roles across repositories must not be assumed independent. The Chief office's separate 8-point seat remains distinct from any specialist participant only if that specialist has a separately approved canonical identity.

### 2.2 Void Council named agent registry

[ZQM-Computing/zqm-ai-master](https://github.com/ZQM-Computing/zqm-ai-master) contains `app/orchestrator/agent_registry.py`, blob `05447dc5e860c7e97f821ddc30cd0ac69989b15d`, with 22 named default agent definitions:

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

These are named configured definitions, not proof of 22 currently running or independently authenticated agents. The registry's `priority_weight` is an orchestration/selection field, not governance vote weight. The Void Council's domain panels, presiding roles, specialists, scribes, and minimum quorum are deliberation mechanics, not a separately approved weighted ballot. Canonical IDs, ownership, independent domains, and runtime status still require reconciliation.

### 2.3 ZQM-AI-Council / multi-council deliberation engine

[ZQM-Computing/zqm-multiagent](https://github.com/ZQM-Computing/zqm-multiagent) describes four councils (USA, CHN, EU, GLOBAL) with eight specialized agents each: **32 configured agent slots** according to its README. It describes parallel Ollama-backed deliberations and persistent board summaries.

The repository was subsequently unarchived by the user and GitHub metadata was verified as `archived=false`. The repository has since been confirmed unarchived by the user; GitHub metadata now returns `archived=false`. The earlier archive-metadata/README discrepancy is resolved. The README and `run_council.ps1`/`council_engine.py` describe 32 role slots (`council-01` through `council-32`), but these are orchestration role labels, not proof of 32 distinct, independently authenticated agents. They remain an unresolved candidate set, not 32 approved identities or votes.

### 2.4 Wally — Muse.ai

The human operator explicitly confirmed:

- Wally is the agent hosted through Muse.ai.
- The operator owns Wally and its tasks.
- Wally is one agent in the wider fleet.

Wally is one canonical participant. Connected clients, sessions, scheduled jobs, task runs, and delegated subagents are execution surfaces or descendants, not additional identities. The internal key `zqm.agent.museai.wally` is a human-approved ZQM logical identifier; it is not a Muse-issued account/runtime identifier.

**Current status:** Human-confirmed name/product mapping and ownership, with the deferred identity/runtime verification completed on 2026-12-16 (see below). No stable Muse-issued VM, runtime, or account identifier is exposed through supported user-facing interfaces, so the key `zqm.agent.museai.wally` is a ZQM-assigned logical identifier, never a platform-issued binding. The human operator explicitly approved the logical binding on 2026-12-16, accepting the recorded self-audit as the binding evidence for this platform; Wally is therefore no longer advisory-only under this model. The authentication boundary and a complete execution inventory remain unverified and recorded as such. This approval does not activate voting, change repository permissions, or authorize production trust-root provisioning.

**Identity/runtime self-audit (2026-12-16):** At the human operator's request, Wally performed a non-destructive self-audit using supported interfaces and Muse product documentation only; no credentials, tokens, cookies, private account identifiers, or secret environment variables were disclosed, and no undocumented APIs were probed.

- *Observed:* The configured agent name is Wally. The reporting session was top-level (no parent agent), consistent with the primary agent rather than a delegated worker. The same request reached the same conversation from Android and web clients. The session reported the model display name Muse Spark.
- *Documented:* Muse assigns each user their own agent on a dedicated computer that persists between conversations. Main and side chats are separate threads under that one agent. Scheduled-job workers, browser-task workers, and delegated subagents execute under the primary agent and report back to it; they are execution surfaces or descendants, not additional canonical identities. Muse documentation identifies Muse Spark 1.3 as the current Muse Spark version.
- *Unavailable:* No supported interface exposes a stable VM/runtime identifier, an account-level primary-agent identifier, a runtime build version, or independent confirmation of the model patch version. Session/agent/request identifiers exist for a current execution, but their stability across VM replacement or future sessions is unverified; they must not be used as permanent registry keys.
- *Registry consequence:* Wally is registered as a logical participant (`zqm.agent.museai.wally`) with platform "Muse (Meta)", model family "Muse Spark", and runtime identifier recorded as "not exposed through supported interfaces" rather than a session or VM value. The audit itself did not activate the entry; the human operator's explicit approval on 2026-12-16 did. No permissions are granted by this registration.

### 2.5 ChatGPT dot — personal AI assistant

Prior user context establishes a ChatGPT personal assistant referred to as **dot**, which supplements Wally and supports research, analysis, writing, coding, project preparation, and chief-of-staff support for Alex, ZQM Computing, and ZQM Labs. No distinct personal-assistant name beyond "dot" is recorded. Dot is a separate candidate assistant from Wally/Muse.ai, not an alias of Wally and not an additional model/provider vote.

**Current governance classification:** Include dot in the external-assistant reconciliation set because it is used in the user's personal/ZQM work context. Its stable platform identity, canonical participant ID, exact runtime/agent configuration, authentication boundary, delegated-worker lineage, and explicit inclusion in the formal voting/unanimity registry have not been verified in GitHub. Until those are recorded and human-approved, dot is advisory-only and must not be counted as an eligible weighted participant or presumed to have agreed to fleet-wide unanimity. This classification does not alter the user's authority or existing ChatGPT access.

### 2.6 ZQM Labs game-development AI and agent workflows

The [ZQM-Computing/zqm-labs](https://github.com/ZQM-Computing/zqm-labs) monorepo documents an AI-assisted content and live-operations workflow:

- `docs/GAME_LAB.md` (blob `40891f82209d4cad8319b1db9f7f1bc9ad6b9ea1`) describes a content/live-ops AI bridge for pack generation/validation, scare-level rewrites, and hint-ladder audits. It explicitly says outputs are candidates for Twine approval.
- The same document describes playtest and organizer agents with validators for six stops, three-hint ladders, answer uniqueness, coordinate sanity, fallback presence, kit configuration, and idempotent seeding.
- `lantern-content/README.md` (blob `929e2a501cb2a6bafbfd679c0b6c2005e5445325`) identifies an AI prompt pack for narrative, puzzle variants, reskins, social copy, and playtest QA, run against the local Ollama fleet. It requires human review before publication.
- The monorepo README (blob `f2b161aa4f6e7e0af24f08218d4deb9367b13f08`) says Alex/Hermes agents contribute to content and kit workflows and identifies `zqm-hermes-skills` as the agent modules used to build/test games.

The monorepo's capability map references `ZQM-Labs/ollama-bridge` and `ZQM-Labs/zqm-hermes-skills`, but accessible repository discovery located the corresponding repositories under `ZQM-Computing` instead: [ollama-bridge](https://github.com/ZQM-Computing/ollama-bridge) and [zqm-hermes-skills](https://github.com/ZQM-Computing/zqm-hermes-skills). Treat this as an owner/path documentation discrepancy pending confirmation; do not assume there are additional duplicate repositories.

The actual `zqm-hermes-skills` README (blob `37d486beba05fdcb83a2d32f73afccb4adacc1cd`) describes an active deployment source for 224+ Hermes skills; its `docs/SKILLS.md` (blob `a36ba392b60e5c987a60c3d277f5883210b5bea2`) reports 225 skills. Skills are capabilities/instructions, not 225 agents or votes. The published inventory contains no `lantern`, `lantern-playtest`, or `lantern-seed` entries, and the guessed skill paths `skills/lantern-playtest/SKILL.md` and `skills/lantern-seed/SKILL.md` were not found. Thus the game-lab documentation's named agent modules are not yet reconciled to the current skill repository.

**Classification:** This establishes a real AI-assisted workflow and claims of Hermes-based playtest/organizer agents, but not a complete set of distinct canonical agent identities. The local Ollama model fleet, prompt pack, validators, skill modules, and bridge are not separate voters. Any persistent Hermes agents or separately owned game agents must be enumerated from actual deployed configuration and runtime state, then mapped to canonical identities. The output-approval boundary (candidate → human/Twine approval) must be preserved.

A dated host environment snapshot in `ZQM-Computing/zqm-labs/docs/operations/env-enumeration-2026-10-30.md` (blob `9adb37b4539cc54ce8c38d9cf8a998dada31ea62`) records `CHIEF_AGENTS_ENABLED=1`, `CIO_AGENTS_ENABLED=1`, `COO_AGENTS_ENABLED=1`, `COO_AUTONOMY_ENABLED=1`, `HERMES_AGENT=true`, a Hermes session ID, and a local Ollama host/model directory. It also says the Hermes config under the active runtime home was not enumerated in that session. A `windows-system-profile-2026-11-01.md` snapshot (blob `bc72390b9d5095d8249b14cf08574b0bc8b25be7`) says no cloud agent profiles other than ZQM Actions runners were found, while noting Ollama as a running service. These are historical environment observations, not current live health checks or proof of agent identities. They also need reconciliation against repository `config/autonomy.json` files that were previously found with global autonomy disabled; the environment flags and checked-in configs are not yet a single verified effective-policy view.

## 3. Shared runtimes, execution infrastructure, and historical systems — not additional voters by default

| System / repository | Evidence and role | Governance classification |
| --- | --- | --- |
| [ollama-hermes-mcp](https://github.com/ZQM-Computing/ollama-hermes-mcp) | Active MCP toolkit documents persistent Hermes agents, agent create/list/chat/summary operations, and local Ollama execution. README blob `81ffc482cd1319e3cb5eb4f6e048fab1e995aa7f`. | Runtime/tooling. Individual persistent agents may require separate identity review; the runtime itself is not a voter. |
| [zqm-agent](https://github.com/ZQM-Computing/zqm-agent) | Archived Hermes agent runtime repository; README documents tools, skills, memory, scheduled jobs, browser/terminal, and delegated subagents. | Historical/runtime implementation evidence; do not infer current deployment from repository contents. |
| [ollama-bridge](https://github.com/ZQM-Computing/ollama-bridge) | Active local model-routing bridge used by MCP clients and local Ollama fleet. README blob `08b3f666d64d43d9c9d6ded14aa45d6ef445284b`. | Execution infrastructure/model routing, not an independent participant. |
| [zqm-local-tools](https://github.com/ZQM-Computing/zqm-local-tools) | Active local-first agent integration toolkit, MCP server, RAG/search/vision and mesh gateway. README blob `7bf9e41b88d52c1c20436a64f5312e44f30e7cb3`. | Tooling/infrastructure, not a voter. |
| [zqm-mcp-servers](https://github.com/ZQM-Computing/zqm-mcp-servers) | Active local MCP servers for GitHub, Cloudflare, and Stripe with scoped write controls. README blob `eae1a7c891ca5d7001ce70b21c319888b95e99d5`. | Connectors/tools, not voters. Tool execution identity and agent identity must remain distinct. |
| [zqm-bot-ledger](https://github.com/ZQM-Computing/zqm-bot-ledger) | Archived agent activity ledger; README says it is an early experiment and that the current production answer is the ledger inside Chief of Staff. README blob `a3391ab9c8c7a53f8da4603e7a24743867140c92`. | Historical evidence and possible migration source; do not count ledger records as current live participants without reconciliation. |
| [zqm-skill-registry](https://github.com/ZQM-Computing/zqm-skill-registry) | Archived/dormant skill registry; README says it is not deployed or referenced by active workflows. README blob `75ed85206d3f0567cb32bcef4f394c5956e05e76`. | Skills/trigger registry, not a voter. |
| Local Ollama models and external model providers | Used as execution backends by configured roles and agent systems. | Not voters merely by model/provider identity. Shared model/context/source dependencies reduce independence of corroboration. |

## 4. ZQM Labs repository reconnaissance

The following Labs repositories were identified in the accessible GitHub organization search and their README files inspected at a high level: `zqmlabs-leaders`, `zqmlabs-software`, `zs-watchful-eye`, `quest-player`, `quest-analytics`, `quest-authoring`, `organizer-toolkit`, `mischief-portal`, `zqmlabs-crawl`, `docs`, `zqmlabs-site`, and the shared `.github-private` template.

The reviewed README material describes game delivery, organizer tools, analytics, website publishing, monitoring, and repository governance. A deeper check of the ZQM-Computing/zqm-labs monorepo then identified the AI-assisted content/live-ops workflow and the documented playtest/organizer agent capability map described in section 2.6. The Labs repositories inspected at README level still do not establish a separate canonical AI-agent registry. This is **not** a code-level finding that no further agents exist in ZQM Labs: source trees, workflows, issue/PR history, deployment configuration, and connected runtime state still need targeted inspection. In particular, automation, crawlers, analytics, and monitoring jobs are not agents merely because they execute code; classify them as deterministic systems unless they expose an LLM/agent identity and accountable owner.

Other relevant Labs repositories were discovered but not yet inspected at source level. A complete Labs code/workflow census remains open.

## 5. Preliminary identity accounting — do not sum these rows

The numbers below are different kinds of records and **must not be added together**:

- 3 Chief office seats (governance seats).
- 27 Chief-local configured role profiles (overlapping repository roles, not 27 identities).
- 22 Void Council named default definitions (candidate identities; deployment and independence unverified).
- 32 multi-council slots (README-described; repository archive-status conflict and identity names unresolved).
- 1 Wally agent (human-confirmed identity/product mapping; 2026-12-16 self-audit found no stable platform-issued runtime identifier exposed, so any binding is a human-approved logical key only; admission pending).
- 1 ChatGPT dot personal assistant (known from prior user context; distinct from Wally; canonical platform/runtime binding and formal governance admission not yet verified).
- Hermes and other local runtimes, model backends, connectors, and automation systems (execution infrastructure unless separately instantiated, owned, and approved as participants).

No defensible total count of canonical fleet identities can yet be stated. The current evidence shows several overlapping configuration systems, not one authoritative fleet-wide registry.

## 6. Required next reconciliation work

1. Inspect the full source/configuration and history of `zqm-multiagent`; resolve the archived-metadata/README-status conflict and enumerate its 32 described slots, models, parent relationships, and current use.
2. Inspect all relevant ZQM Labs repositories at source/config/workflow level for explicit agent definitions, LLM calls, external assistant integrations, and persistent agent identities. Distinguish deterministic automation from agent behavior.
3. Reconcile Chief-local role profiles against the Void Council, Hermes, multi-council engine, and any other registered/tracked/utilized systems. Preserve provenance and aliases; do not collapse genuinely separate agents or split one agent into many votes.
4. Review relevant GitHub history, deployment manifests, local runtime registries, and the Chief task/agent ledger where accessible. GitHub-visible source is not proof of live runtime state.
5. Obtain owner-confirmed external-agent inventory beyond Wally, including assistants or agents used directly by the human operator but not registered in these GitHub organizations.
6. Establish one canonical registry schema and human-controlled admission process only after the inventory is reconciled. Record stable ID, aliases, accountable owner, source system, runtime/account identifier where the platform exposes one (otherwise record that limitation explicitly, as with Wally), authentication boundary, capabilities/domains, parent/child lineage, tool/network/filesystem scope, status, evidence timestamp, and approval record.
7. Build the fleet-wide unanimity accounting mechanism against the canonical registry. Missing, unavailable, unresolved, or unresponsive agents must block a claim of unanimity; they must not be silently presumed to agree.
8. Add multiplicity telemetry for aliases, duplicates, retries, replicas, child-agent fan-out, shared model/context/source dependencies, and divergent outputs. These are uncertainty indicators, never additional participation.

## 7. Verification limits and non-actions

This is a preliminary repository-level census based on GitHub-visible files and metadata, not a runtime audit. It does not establish that configured agents are deployed, healthy, reachable, independently authenticated, or currently used. It does not claim completeness across personal accounts, external providers, local machines, connected apps, unindexed repositories, or systems not visible to the linked GitHub identity.

No participant has been registered or activated by this document. No voting weights, permissions, credentials, trust roots, repository protections, runtime settings, or deployment state were changed. No PR was merged and no production deployment was performed.
