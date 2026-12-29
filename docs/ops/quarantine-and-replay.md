# Quarantine and Replay Operations

## Quarantine vs Retry Decision
- Retry when `failure_class=TRANSIENT_DEP` and budget allows.
- Quarantine when repeated failures exceed threshold or run is poisoned.
- Send unrecoverable failures to DLQ with normalized fingerprint.

## Step-by-step
1. Identify affected `run_id` and `reason_code`.
2. Check quarantine status and failure count.
3. Inspect DLQ events grouped by `error_fingerprint`.
4. Validate no side-effect risk before replay.
5. Execute replay in dry-run mode.
6. If clean, execute approved apply replay.
7. Verify completion and clear quarantine only after success.

## Commands
- DLQ summary:
  - `python scripts/dlq_stats.py --repo-root .`
- Phase7 replay proof:
  - `python scripts/ci/check_phase7_deterministic_replay.py --repo-root . --manifest evals/golden/baseline_manifest.json --diff-out outputs/master_pipeline_evidence/phase7_replay_diff.json`

## Safety Rules
- Never bypass policy wall or high-risk confirmation in replay.
- Keep `reason_code`, `event_id`, `run_id` traceable for each action.
- Keep redaction constraints enforced in all emitted artifacts.
