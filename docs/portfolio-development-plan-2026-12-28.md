# ZQM product development plan — 2026-12-28

Status: planning baseline for internal execution. This document authorizes no merge, deployment, source collection, publication, paid provisioning, trust-root provisioning, or security-control relaxation.

## Portfolio objective

Advance two independently useful products with a shared evidence discipline:

- **ZQM Observatory**: regulatory and environmental intelligence, source history, provenance, and reviewable evidence synthesis.
- **ZQM Utility Master**: utility corridor/facility pre-feasibility, constraints, alternatives, cost/sensitivity analysis, and verified decision packages.

Utility Master must remain operationally standalone. Observatory is an optional context/evidence consumer, not a runtime dependency or shared database.

## State vocabulary

Use these states consistently in plans, PRs, and product claims:

1. **Planned** — documented intent only.
2. **Implemented** — code exists; no execution claim.
3. **Locally tested** — identified commands and results recorded against an exact commit.
4. **Independently validated** — a reviewer not responsible for the change verified the evidence.
5. **Accepted** — product acceptance criteria passed.
6. **Production-approved** — explicit human release decision and operational controls completed.

A test file, successful static inspection, or CI job that never allocated a runner is not test-pass evidence.

## Portfolio dependency graph

```text
Observatory O0: stabilize source/event provenance
        |
        v
Observatory O1: source rights + coverage evidence
        |
        v
Observatory O2: environmental context + claim-level synthesis
        |
        v
Observatory O3: first reviewed environmental product

Utility U0: PR #100 release stabilization
        |
        v
Utility U1: complete ReviewPackage/workbench workflow
        |
        v
Utility U2: positive + negative real-data acceptance cases
        |
        v
Utility U3: transmission/substation pre-feasibility pilot

Optional exchange: verified Utility assessment bundle
        |
        v
Observatory draft evidence project (no automatic publication)
```

The two tracks can proceed in parallel through O3/U3. The exchange is deliberately downstream of each product's independent acceptance.

## Observatory work packages

### O0 — provenance and event reconciliation stabilization (P0)

Dependencies: current open PRs #143, #144, #145, and stacked #146.

- Review and reconcile migration compatibility across the source-history and Permit Intelligence databases.
- Ensure event idempotency retries compare the complete canonical payload; same-key/different-payload collisions must fail closed.
- Test source-record identity collisions across district and permit-program namespaces before using canonical permit IDs for cross-source joins.
- Require operation-specific rights decisions before any projection that creates a derived dataset; local projection is not a rights exemption.
- Classify and minimize sensitive source attributes before broadening storage, dashboard, API, or export access.
- Keep absence events distinct from deletion; keep operator-attested deletion distinct from authenticated reviewer verification.
- Record exact-head test results only after execution; tests currently added to #143–146 are not presumed passing.

Exit criteria:
- Migration tests cover pre-existing database states and interrupted migration recovery.
- Re-running identical projections is stable; altered payload under an existing event key raises an integrity error.
- Canonical identity collisions are detected and surfaced, never silently merged.
- Rights, privacy, and reviewer limitations are explicit at each data boundary.

### O1 — source coverage and operation-specific rights

- Reconcile authority, source catalog, evidence matrix, and rights-register identifiers.
- For every candidate source, decide separately on discovery, acquisition, local retention, transformation, joins, display, and redistribution.
- Produce source coverage reports distinguishing current, stale, skipped, inaccessible, missing, partial, and unreviewed.
- Compare source-reported counts with locally captured counts only where the source semantics make the comparison valid.
- Preserve all blocked decisions; public accessibility is not implied authorization.

Exit criteria: a reviewer can state exactly which source/operation combinations are allowed and what coverage is unknown.

### O2 — environmental evidence and claim synthesis

- Select one bounded Volusia study geography and document the analytical question.
- Integrate only rights-cleared, dated environmental context layers.
- Attach each analytical claim to source records, retrieval/observation dates, method version, conflicts, uncertainty, and review state.
- Distinguish agency findings, direct observations, deterministic derived measures, and AI-generated hypotheses.
- Keep contradictory and missing evidence visible.

Exit criteria: every material claim in the draft product is traceable and reproducible.

### O3 — first reviewed environmental intelligence product

- Produce one bounded, dated, aggregated environmental/regulatory brief.
- Require rights, privacy, data-quality, factual, and independent-review sign-off.
- Include source coverage, methods, limitations, and unresolved questions.
- Do not release raw inventories or bulk datasets by implication.

Exit criteria: the first-product release gate passes for the exact artifact and exact sources.

### Observatory deferred work

Defer broad OSINT/GEOINT expansion, autonomous governance activation, broad public permit search, recurring public products, and additional jurisdictions until O0–O3 pass. Governance implementation PR #142 remains separate from activation; no voting, permissions, or trust roots are activated by this plan.

## Utility Master work packages

Utility Master execution and release details are tracked in its own repository at `docs/next-phase-acceptance-plan.md` and in PR #100. The controlling order is:

1. U0: exact-head branch and persistence/provenance review.
2. U1: complete verified ReviewPackage export through the workbench.
3. U2: rights-reviewed positive and negative real-data acceptance cases.
4. U3: transmission corridor and substation pre-feasibility workflow.
5. U4: validated engineering solver adapters and network semantics.
6. U5: planner workflow and operational release readiness.

Do not treat the presence of an adapter or a generated screening summary as a verified engineering result or complete ReviewPackage.

## Cross-product exchange contract

Only after both verticals have their own accepted evidence workflows:

- Exchange a versioned, immutable assessment bundle, not database access.
- Include manifest, checksums, software/config versions, source acquisition and rights references, geometry, candidate alternatives, impact/cost summaries, uncertainty, dispositions, and limitations.
- Import into Observatory as a draft evidence project.
- Do not transfer source permissions, publish automatically, synchronize databases, or expose sensitive infrastructure layers by default.
- Reject unknown schema versions, incomplete manifests, hash mismatches, and unapproved source-use operations.

## Execution and release controls

- Work in bounded, reviewable PRs; keep PRs draft until exact-head validation and human review are complete.
- Do not run CI or tests under the current execution constraint unless separately authorized.
- Do not perform live collection, publish data, provision paid services, merge, deploy, activate governance, or provision trust roots without separate explicit authorization.
- Keep a record of exact branch/head SHA, changed files, test status, validation gaps, and dependency/merge order.
- Prefer completing one end-to-end workflow over adding another isolated module.

## Immediate next actions

1. Finish the focused event-idempotency integrity change in Observatory PR #146 and review its regression test.
2. Reconcile PR #145/#146 migration and identity semantics; preserve their stack order.
3. Keep PR #143 and #144 independently reviewable; do not bundle their distinct capture/source-health concerns.
4. In Utility Master, resolve acquisition-to-run lineage and complete package hydration before adding new routing or solver features.
5. Establish the positive-control transmission case only with approved sources and independent review.
