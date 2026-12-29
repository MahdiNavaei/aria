# Phase 51.2 Diff Reconciliation Audit (Read-Only / Non-Destructive)

## Scope
This is a strict read-only reconciliation audit between:
- Phase 51.2 report claims: `docs/Persian/phases/reports/phase-51.2-planner-policy-learning-hardening.md`
- Exported diff artifacts:
  - `docs/Persian/phases/reports/artifacts/phase-51.2-planner-policy-learning-hardening/git_diff_phase51_2.patch`
  - `docs/Persian/phases/reports/artifacts/phase-51.2-planner-policy-learning-hardening/git_diff_stat_phase51_2.txt`

## Non-Destructive Branch Creation
- Current branch was inspected, then a non-destructive audit branch was created:
  - `audit/phase51_2-diff-reconcile`
- Dirty local work was preserved (no reset/clean/stash-pop/discard).
- Evidence:
  - `docs/Persian/phases/reports/artifacts/phase-51.2-planner-policy-learning-hardening/git_branch_show_current.txt`
  - `docs/Persian/phases/reports/artifacts/phase-51.2-planner-policy-learning-hardening/git_status_short_audit.txt`

## Exact Commands Run (audit)
1. `git branch --show-current`
2. `git branch --list 'audit/phase51_2-diff-reconcile'`
3. `git status --short`
4. `git switch -c audit/phase51_2-diff-reconcile`
5. `git branch --show-current` (captured)
6. `git status --short` (captured)
7. `git log --oneline --decorate -n 40`
8. `git ls-files --error-unmatch -- <file>` (for each claimed production file)
9. `git status --short -- <scoped files>`
10. `git diff --name-only -- <scoped files>`
11. Inspect artifacts: `git_diff_stat_phase51_2.txt`, `git_diff_phase51_2.patch`, `phase51_2_touched_files.txt`
12. Inspect report claims and line refs in Phase 51.2 report
13. Inspect file metadata (`Get-Item`) for claimed files + artifacts
14. `git log -- <file>` for each claimed production file (executor has history; config/engine are untracked and show no log)

## Files Inspected (exact)
- `docs/Persian/phases/reports/phase-51.2-planner-policy-learning-hardening.md`
- `docs/Persian/phases/reports/artifacts/phase-51.2-planner-policy-learning-hardening/git_diff_phase51_2.patch`
- `docs/Persian/phases/reports/artifacts/phase-51.2-planner-policy-learning-hardening/git_diff_stat_phase51_2.txt`
- `docs/Persian/phases/reports/artifacts/phase-51.2-planner-policy-learning-hardening/phase51_2_touched_files.txt`
- `src/aria/core/brain/policy_learning_config.py`
- `src/aria/core/brain/policy_learning_engine.py`
- `src/aria/core/brain/nodes/executor.py`
- `tests/unit/core/brain/test_policy_learning_hardening_phase51_2.py`
- `tests/unit/core/brain/test_planner_executor_policy_learning_hardening_phase51_2.py`

## Findings
### 1) Why the exported patch/stat show only `executor.py`
The exported Phase 51.2 patch/stat artifacts were generated using `git diff` scoped to a file list. `git diff` only emits changes for **tracked files** by default (worktree/index vs HEAD) and **does not include untracked files**.

Evidence:
- Scoped git status shows:
  - `M src/aria/core/brain/nodes/executor.py`
  - `?? src/aria/core/brain/policy_learning_config.py`
  - `?? src/aria/core/brain/policy_learning_engine.py`
  - (`phase51_2_git_status_scoped.txt`)
- Scoped git diff name-only shows only:
  - `src/aria/core/brain/nodes/executor.py`
  - (`phase51_2_git_diff_name_only_scoped.txt`)
- Exported stat artifact shows only one file changed:
  - `src/aria/core/brain/nodes/executor.py`
  - (`git_diff_stat_phase51_2.txt`)
- Exported patch artifact header list shows only executor:
  - (`phase51_2_patch_stat_inspection.txt`)

### 2) True reconciliation of the three claimed production files
See matrix artifact:
- `docs/Persian/phases/reports/artifacts/phase-51.2-planner-policy-learning-hardening/phase51_2_report_vs_diff_matrix.txt`

Summary:
- `src/aria/core/brain/nodes/executor.py`
  - tracked and modified
  - included in exported patch/stat
  - git-visible Phase 51.2 delta confirmed
- `src/aria/core/brain/policy_learning_config.py`
  - untracked local file (`??`)
  - omitted from exported `git diff` patch/stat by construction
  - report references multiple Phase 51.2 hardening sections/line refs in this file
- `src/aria/core/brain/policy_learning_engine.py`
  - untracked local file (`??`)
  - omitted from exported `git diff` patch/stat by construction
  - report references Phase 51.2 hardening symbols/line refs heavily in this file

### 3) Was the patch exported from the wrong baseline/range?
- **Not necessarily "wrong baseline" in git terms**, but **mis-scoped for the intended audit purpose**.
- The artifact appears to be a worktree diff export (`git diff -- <paths>`) against current HEAD, not a commit-range export.
- That command is valid, but incomplete whenever the scoped set includes untracked files.

### 4) Were changes already present before patch export / squash / manual carryover?
- `policy_learning_config.py` and `policy_learning_engine.py` have **no git history** in this repository state (`git log -- <file>` returns empty), which indicates they are untracked local files.
- Therefore git cannot tell whether their contents were created in Phase 51, modified in Phase 51.2, or both.
- This makes the exported git patch/stat insufficient for phase-level attribution of those two files.

### 5) Are untracked/generated files involved?
- Yes. The discrepancy is directly explained by **untracked production files** in the claimed change set.

## Trustworthiness Assessment
- The report is **not disproven** by the patch artifact.
- The patch artifact is **incomplete for the claimed scope** because it excludes untracked files.
- Therefore the discrepancy is best explained as: the report references a broader implemented/verified scope, while the exported `git diff` captured only the tracked subset (`executor.py`).

## Final Outcome (required)
**C) Mixed (two claimed production files are untracked local files, so exported git diff/stat only captured executor.py; executor.py is the only git-visible Phase 51.2 delta in the exported patch artifacts)**

## Recommended Process Fix (non-destructive, future-proof)
Use a split export flow that separates tracked and untracked files and exports both non-destructively:
- `docs/Persian/phases/reports/artifacts/phase-51.2-planner-policy-learning-hardening/phase51_2_correct_diff_export_commands.txt`

This avoids touching your code/index while producing a complete audit package.
