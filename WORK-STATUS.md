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

## Current evidence and remaining release blockers

- The latest main push had failing CI. Unit collection and several E2E/CLI gates failed because import-time PyAutoGUI reached mouseinfo and raised KeyError: DISPLAY; this branch's lazy-import changes are intended to address that cause but have not yet been run in Actions.
- frontend/package-lock.json is out of sync with frontend/package.json; clean npm ci reports missing @emnapi/runtime, @emnapi/core, @swc/helpers, and a mismatched @emnapi/wasi-threads. A lockfile regeneration and clean install/build/typecheck/lint are still required.
- Phase 9 and Phase 10 gates reference uppercase Docs/ paths. The recorded failures show the required documents missing from the checkout, so this needs a verified documentation reconciliation rather than an assumed case-only rename.
- The Phase 10 gate reports missing D8 incident-drill and D9 permission-simulator evidence. These must be produced by real safe test executions before any gate can pass.
- The pre-commit job failed fetching alessandrojcm/commitlint-pre-commit without GitHub credentials. No hook was disabled.
- Vendor-clone behavior, revision pinning, upstream license compatibility, full CI, frontend build, and live local-model/browser/desktop behavior remain unverified.

## Environment limitation

The selected cloud computer is read-only. A permitted /tmp write probe returned: mktemp: failed to create file ... Read-only file system. No escalation was attempted. Remote GitHub file APIs were used only on this isolated branch.