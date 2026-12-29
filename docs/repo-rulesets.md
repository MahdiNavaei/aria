# Repository Rulesets for Phase 0 Critical Paths

## Goal
Enforce stronger review requirements than CODEOWNERS alone for critical contract and data-plane paths.

## Create Branch Ruleset (GitHub UI)
1. Go to `Repository -> Settings -> Rules -> Rulesets`.
2. Click `New ruleset -> New branch ruleset`.
3. Target branch: default branch (for example `main`).
4. Rules:
   - Require pull request before merge.
   - Require status checks to pass.
   - Require approvals.
   - Restrict file paths for additional reviewer policy.

## Required Status Checks
Use exact job names:
- `phase0/schema_governance_check`
- `phase0/topic_ownership_check`
- `phase0/capability_guard`
- `phase0/master_report_evidence_gate`

## Required Reviewer Rule (Critical Paths)
Apply path-based reviewer enforcement for:
- `contracts/**`
- `.github/workflows/**`
- `src/**/kafka/**`
- `src/**/state_store/**`

Recommended approval policy:
- minimum 2 approvals total, or
- 1 approval from domain owners + 1 approval from maintainers.

Team mapping example:
- `@aria-data-plane-maintainers`
- `@aria-core-maintainers`

## Pattern Notes
- Keep broad patterns first (`contracts/**`) then specific subpaths.
- If your org needs exceptions, use include/exclude pattern sets in the ruleset UI.

## Verification Checklist
1. Open a test PR that changes `contracts/kafka/**`.
2. Confirm PR shows required checks above as blocking.
3. Confirm merge is blocked until required approvals are present.
4. Confirm missing approvals/checks prevent merge.
5. Confirm ruleset appears as `Active` in repository settings.
