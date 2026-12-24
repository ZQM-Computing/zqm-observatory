# Active Plans Review — 2026-12-23

## Scope

Reviewed: strategic roadmap and product roadmap (`zqm-observatory`), utility roadmap/diagnostics/gap ledger/completion audit/security readiness (`zqm-utility-master`), the integrated milestone implementation plan (`docs/integrated-milestone-implementation-plan.md`), `MASTER_SUMMARY_OF_FINDINGS.md`, and qgis-resources PR #59.

No production deployment, merge, or infrastructure expansion is authorized by this review.

## Verdict

The plans are directionally consistent, but the status layer is stale in three places. The utility completion audit has multiple stale numbers; `MASTER_SUMMARY_OF_FINDINGS.md` is a 2026-12-16 snapshot that contradicts the current 2026-12-23 repository and GitHub state; and the integrated plan's Stage 1 is incomplete with a stale branch-count and exit-criteria baseline. The utility roadmap, gap ledger, README, and security readiness are internally consistent after the audit correction below.

## Current state — verified

### zqm-utility-master

- Branch: `feature/utility-master-buildout` at `6308ef0` after this audit correction; `main` is README-only (`dad1f4d`).
- Branch gap: `HEAD` is 300 commits ahead of `main` after the audit commit; before that commit it was 299. `git diff --shortstat main...HEAD` at the audit point: 191 files, +29,284/-4.
- Full suite: 759 passed, 1 skipped (760 collected); line coverage 93% (471 of 6,468 statements missed).
- Governance suite: 24 passed. Governance coverage is 81% (114/593 lines missed) per the ledger.
- Gap ledger: 20 rows — 2 `complete`, 2 `closed`, 12 `partial`, 3 `not_started`, 1 `blocked`. Fully done is 4/20 (20%); `complete`-only is 2/20 (10%).
- README: 759 tests at 93% line coverage, 760 collected, one platform-specific skip.
- Security readiness: 759 passed/1 skipped; production or tenant-facing deployment remains unapproved.
- Shipping decision still open: `main` is README-only; either merge the feature branch or change the default branch. Until then, `main` is 0% by construction.

### zqm-observatory

- `origin/main` is `09bf660` — the merge of PR #134 on 2026-12-16. Local `main` is `0e4e32f`, 1 commit behind.
- Active branch `developing/permit-intelligence` is `fdfaf47`, equal to `origin/developing/permit-intelligence` (0/0).
- 15 local heads and 59 remote heads.
- Working tree: 1 modified summary, 11 untracked paths, 1 stash (`WIP on pr-116`).
- 18 open PRs: 7 drafts, 11 clean, 3 conflicting, 0 behind. PR #134 is merged. #118, #133, #135, and #136 are conflicting or dirty/unstable. #142, #138, and #137 are clean drafts. #132–#127 are dependabot branches and clean.
- `config/source-rights.json` contains 7 `BLOCKED_PENDING_REVIEW` entries, not the 52/54 quoted in the summary.
- No `"116 checks queued"` line exists in `README.md` or `docs/`.
- `MASTER_SUMMARY_OF_FINDINGS.md` has an uncommitted diff of 665 insertions and 25 deletions at review time; section 22 (2026-12-23 addendum) is the current-status authority, while the 2026-12-16 sections remain historical.

### Integrated plan and product roadmap

- `docs/integrated-milestone-implementation-plan.md` is an untracked draft dated 2026-12-15. Stage 1 is not complete: there is no `phase-a-stabilization` branch, local `main` is 1 behind `origin/main`, the exposure-classification document is still untracked, and the plan says 29 remote-tracking branches while the clone has 59.
- `docs/roadmap.md` carried Stage 1 as “This stage”; a 2026-12-23 status line now records 7 blocked rights reviews, 18 open PRs, and the research-contract gate. `MASTER_SUMMARY` says Stage 1 is in progress; Stage 2 and Stage 3 are not started. That is consistent at the stage level, but the roadmap now carries the current gate evidence.

### qgis-resources PR #59

- OPEN, not a draft. Head `409e4df`; base `94f8a13`; `main` is `35e14e8`; `mergeable=MERGEABLE`; `mergeStateStatus=BEHIND`.
- 13 checks: 11 SUCCESS, 1 NEUTRAL (CodeRabbit), 1 SKIPPED (GitHub Pages opt-in).
- The description says “9/9 workflows”; the count is not a failing gate, but the wording should be updated to the actual check set.
- The PR is green at its exact head but behind current `main`. It should be updated/rebased, revalidated at the new exact head, then squash-merged after approval.

## Contradictions and findings

1. High — `MASTER_SUMMARY_OF_FINDINGS.md` is stale in its 2026-12-16 sections. It says #134 is a draft, local `main` is `0e4e32f` after 0/0, there are 40 remote heads, 19 untracked paths, only `main` and `developing/permit-intelligence` local branches, no stashes, the active branch is 13 ahead and not pushed, and section 21.3 says #134 was not merged and the sequencing includes “fix #134 lint → merge #134.” Current state: #134 merged as `09bf660`; local `main` is 1 behind; 59 remote heads; 11 untracked + 1 modified; 15 local heads; 1 stash; active branch 0/0; 18 open PRs (7 drafts, 11 clean, 3 conflicting, 0 behind); #134 is merged. The summary’s section 15.1 also says 52/54 rights reviews blocked; current count is 7. Section 22 is the current-status authority; 15.1 and 21.3 carry dated correction notes, and the stale lines are retained for traceability.
2. High — utility completion audit was stale. It carried 11 partial/4 not started, 292 commits, 189 files/28,230 insertions, 451/6,344 coverage, 756 tests, 738/739 collected, 21 governance tests, and 3 governance passes. Current audit: 12 partial/3 not started, 299 commits before the correction commit (300 after), 191 files/+29,284, 471/6,468, 759 tests, 759/760, 24 governance tests, and 24 passes. The audit has been corrected and committed as `6308ef0`.
3. Medium — integrated plan Stage 1 is incomplete and its verification baseline was stale. Task 1.1 expected all 29 remote-tracking branches; there are 59. Task 1.2 expected local `main == origin/main`; local `main` is 1 behind. Task 1.8 expected a `phase-a-stabilization` branch; none exists. Task 1.3 expected the exposure document committed or moved; it is untracked. The exit criteria (“local clone fully synced,” “no untreated exposure findings,” “Phase A branch created”) are not met. A 2026-12-23 status subsection now records these facts and keeps Stage 1 not complete.
4. Medium — product roadmap Stage 1 status was only “This stage,” with no current gate evidence. `MASTER_SUMMARY` had the same stage status but a stale rights count (52/54 vs 7) and no open PRs (current 18). A 2026-12-23 status line now records 7 blocked rights reviews, 18 open PRs, and the research-contract gate; Stage 2/3 remain not started.
5. Low — qgis-resources PR #59 is open/not draft with 11 successful checks, so the “keep it draft until checks pass” guard is satisfied; the remaining issue is `BEHIND` against `main`. A separate process note was not found in the repo at review time. Rebase/update before squash merge after approval.
6. Low — `D:/zqm-computing/zqm-utility-master/docs/roadmap-gap-diagnostics-2026-12-21.md` (utility repo, not observatory) is explicitly historical in the completion audit, but its own header did not say superseded. A one-line status was added: “Historical baseline; current status: `docs/completion-audit-2026-12-23.md` and `docs/operational-gap-ledger.md`.”
7. Info — the utility roadmap/ledger/README/security readiness are consistent. The roadmap’s explicit rule that checkboxes are not updated until ledger acceptance evidence exists explains why P4-04 can be checked on the roadmap while `partial` in the ledger. No duplicate statuses found.

## Recommended actions

Priority 1

- Commit the utility audit correction (done locally as `6308ef0`); do not push without approval.
- Refresh `MASTER_SUMMARY_OF_FINDINGS.md`: either update the header and section 21.3 to current state or append a dated 2026-12-23 refresh that supersedes the 2026-12-16 sections. Note the uncommitted 665-line diff and the `pr-116` stash.
- Decide the utility default-branch shipping question: merge `feature/utility-master-buildout` into `main` or change the default branch. Until then, treat `main` as README-only.

Priority 2

- Update the integrated plan’s Stage 1 baseline: 59 remote heads, current `main` sync, no `phase-a-stabilization` branch, exposure document untracked, and explicit exit criteria. Then either execute Stage 1 or mark it not started. Re-run the review after remediation.
- Add a product-roadmap Stage 1 status line with the 7 blocked rights reviews, the 18 open PRs, and the research-contract gate. Keep Stage 2/3 not started.
- No qgis process note was found in the repo. If one exists outside it, update it for PR #59: open/not draft, 11/13 green, `BEHIND` `main`; update the branch, revalidate exact head, then squash merge after approval.
- Add the supersession line to `D:/zqm-computing/zqm-utility-master/docs/roadmap-gap-diagnostics-2026-12-21.md` (utility repo, not observatory).

Priority 3

- PR queue cleanup: 18 open PRs, 7 drafts, 3 conflicting, 11 clean. #118/#133 overlap on `release_history.py` and need reconciliation; #135/#136 are docs conflicts. #132–#127 are dependabot noise. This is not a plan defect, but it is a merge/CI bottleneck.
- Re-run the full utility suite after any future code or doc change. No code changes were made in this review.

## Verification evidence

- Utility: `uv run pytest -q --cov=src/zqm_utility_master --cov-report=term-missing` → 759 passed, 1 skipped; `TOTAL 6468 471 93%`.
- Utility governance: `uv run pytest tests/unit/test_reporting_governance.py -q` → 24 passed.
- Utility ledger parse: 20 rows; 2 complete, 2 closed, 12 partial, 3 not_started, 1 blocked.
- Utility `git rev-list --count main..HEAD`: 299 before the audit commit, 300 after.
- Observatory `git status`: 1 modified summary, 11 untracked; `git stash list`: 1 entry.
- Observatory `git for-each-ref`: 15 local heads, 59 remote heads; `origin/main` `09bf660`, local `main` `0e4e32f` (1 behind).
- Observatory `gh pr list`: 18 open, 7 drafts, 11 clean, 3 conflicting, 0 behind.
- Observatory `config/source-rights.json`: 7 `BLOCKED_PENDING_REVIEW` entries.
- qgis PR #59: 11 SUCCESS, 1 NEUTRAL, 1 SKIPPED; `isDraft=false`, `mergeStateStatus=BEHIND`, `mergeable=MERGEABLE`.

## Follow-through 2026-12-23

Applied after the review:
- Utility diagnostics: supersession line added at `D:/zqm-computing/zqm-utility-master/docs/roadmap-gap-diagnostics-2026-12-21.md`.
- `MASTER_SUMMARY_OF_FINDINGS.md`: section 22 appended; 15.1/21.3 carry dated correction notes; their 2026-12-16 historical lines are retained.
- Integrated plan: Stage 1 status subsection added; 59 remote heads, local `main` 1 behind, no `phase-a-stabilization`, exposure doc untracked, exit criteria not met.
- Product roadmap: Stage 1 status line added with 7 blocked rights reviews, 18 open PRs, and the research-contract gate.
- Correction: the review’s “14 clean” PR count was wrong; current count is 11 clean (7 drafts, 11 clean, 3 conflicting, 0 behind).
- Not applied: utility default-branch shipping decision; qgis #59 rebase/update/squash merge (requires approval). No qgis process note was found in the repo.

## Commit/push status

- Utility audit correction: committed as `6308ef0`; follow-through `d2cec95` on `feature/utility-master-buildout`; pushed.
- This report: committed on `developing/permit-intelligence` as `e41a181`; current tip before this status update `9029353`; pushed.
- Follow-through changes: `22addd4` and `9029353` on `developing/permit-intelligence`; pushed.
- Push: performed 2026-12-23. `origin/feature/utility-master-buildout` at `d2cec95`; `origin/developing/permit-intelligence` at `9029353` before this status update. `origin/main` is `dafa64f` (includes #139-#141).

## Post-push status 2026-12-23

- Pushed `d2cec95` and the observatory `22addd4`/`9029353` commits.
- `origin/main` advanced to `dafa64f` after the review, including #139-#141; the review snapshot's `09bf660` is historical.
- This status update is committed and pushed as a new commit on `developing/permit-intelligence`.