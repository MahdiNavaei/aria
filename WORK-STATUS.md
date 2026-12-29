# ARIA release preparation checkpoint

## Baseline and scope

- Repository: MahdiNavaei/aria
- Main baseline: `4c112fc56b2f5f8b87b862bd8b277e8641905cd3`
- Working branch: `codex/aria-release-prep-2026-12-29`
- Latest checkpoint commit: `4b4acb3136d424bf3cf79406b0a3a58b9d73c59e`
- Draft PR #1 remains open against main. Main is unchanged. No archive, credentials, raw logs, or personal data were added.

## Changes on this branch

- Moved PyAutoGUI imports out of core import paths and into desktop capture methods; desktop tests now patch that boundary explicitly.
- Replaced the two invalid Phase 6.1 dotted workflow job IDs with underscore IDs.
- Corrected Phase 8, Phase 9, and Phase 10 gate source paths from `Docs/` to the tracked lowercase `docs/` paths.
- Replaced the unavailable commitlint hook repository (GitHub returned 404) with a local validator based on the repository's configured types and scopes, and added focused tests.
- Reworked `scripts/vendor-clone.sh` to fetch exact commit IDs into temporary staging directories, preserve tracked `aria_extensions/` files, verify checkout SHAs and root license files, and refuse implicit replacement of an existing different snapshot.
- Recorded pinned upstream commits and license/integration boundaries in `vendor/README.md`. AIHawk was renamed/redesigned; its current pin is recorded but its legacy adapter compatibility remains unverified. Skyvern is AGPL-3.0 and remains local-only; its distribution boundary requires review.

## Verification and release blockers

- No local tests or builds ran: the selected cloud computer has a hard read-only filesystem. A `/tmp` write probe failed with `Read-only file system`; no escalation was attempted.
- GitHub Actions for commit `7187df2485cc8805527ffcb718ee1e7130fc4faf` were all queued at last inspection (13 runs, no conclusions). The vendor changes at this checkpoint need their own CI runs; they are not verified.
- The frontend lockfile still needs regeneration by npm and clean `npm ci`/build/typecheck/lint verification. It was not hand-edited.
- Latest main Phase 10 gate reported missing real D8 incident-drill and D9 permission-simulator evidence. No evidence was fabricated; inspect current PR gate output before claiming resolution.
- Fresh vendor bootstrap, upstream compatibility, license review, full CI, local model inference, and headed browser/desktop behavior remain unverified.
- Task API multi-user isolation is not established: `TaskCreate` accepts caller-supplied `user_id`; task history is stored under one shared index; task and HITL endpoints have no authenticated principal check. Do not treat this as secure isolation. A safe fix requires an actual identity/authentication contract and regression tests; partitioning only by the unauthenticated request field would not solve it.
- HITL authorization is not established for the same reason. Keep high-risk operations behind existing gates and do not claim production multi-user readiness.

## Environment limitation

The selected cloud computer is read-only. Remote GitHub file APIs were used only on the isolated branch. No changes were made to main or unrelated repositories.
