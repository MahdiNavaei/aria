# ARIA release preparation checkpoint

## Baseline and scope

- Repository: MahdiNavaei/aria
- Main baseline: 4c112fc56b2f5f8b87b862bd8b277e8641905cd3
- Working branch: codex/aria-release-prep-2026-12-29
- Main has not been modified. No archive, credentials, raw logs, or personal data were added.

## Verified changes on this branch

- Moved the PyAutoGUI import in the Eye desktop screenshot path into the desktop capture method, so browser screenshot use and core imports do not initialize a display backend.
- Replaced the desktop adapter's import-time PyAutoGUI load with a lazy loader that reports desktop unavailability at runtime.
- Replaced two Phase 6.1 workflow job IDs containing dots with valid underscore-separated IDs. Display names remain unchanged.
- Corrected Phase 8, Phase 9, and Phase 10 source gate paths from uppercase Docs/ to the actual tracked lowercase docs/ files. Verified the matching files exist on the branch before changing the paths.
- Replaced the unavailable commitlint hook repository (GitHub returned 404) with a local validator reading the repository's configured allowed types and scopes, and added focused unit cases.

## Verification state and remaining release blockers

- Draft PR #1 is open against the exact main baseline. Its GitHub Actions workflows have been created; as of this checkpoint they are queued or in progress, so the source changes are not yet CI-verified.
- Latest main unit/E2E/CLI runs failed because import-time PyAutoGUI reached mouseinfo and raised KeyError: DISPLAY. The lazy-import changes target that cause; CI must confirm it.
- frontend/package-lock.json is out of sync with frontend/package.json; clean npm ci reported missing @emnapi/runtime, @emnapi/core, @swc/helpers, and a mismatched @emnapi/wasi-threads. Regenerate and validate the lockfile, then run clean install/build/typecheck/lint.
- Latest main Phase 10 gate reported missing D8 incident-drill and D9 permission-simulator evidence. The new PR run includes the real gate/drill commands; inspect its outputs before treating these as resolved.
- Vendor-clone behavior, revision pinning, upstream license compatibility, full CI, frontend build, and live local-model/browser/desktop behavior remain unverified.

## Environment limitation

The selected cloud computer is read-only. A permitted /tmp write probe returned: mktemp: failed to create file ... Read-only file system. No escalation was attempted. Remote GitHub file APIs were used only on this isolated branch.