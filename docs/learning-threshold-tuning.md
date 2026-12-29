# Learning Threshold Tuning (Proposal-Only)

## Purpose
Phase 6.1 adds a weekly baseline-driven threshold tuning job that proposes safer rollback thresholds without auto-applying any change.

## Safety Model
- Reads rollout metrics from recent events (7–14 days configurable).
- Computes deterministic baselines (`p50`, `p95`, `p99`).
- Generates:
  - proposal JSON (audit-friendly)
  - patch YAML (PR-ready)
- Never mutates runtime config automatically (`auto_applied=false`).

## Inputs
- Rollout events: `artifacts/rollouts/*_events.jsonl`
- Metrics used:
  - `error_rate`
  - `regret_rate`
  - `safety_incident_rate`
  - `latency_increase_ratio`
  - `cost_increase_ratio`

## Outputs
- `outputs/master_pipeline_evidence/phase6_1_threshold_proposal.json`
- `outputs/master_pipeline_evidence/phase6_1_threshold_patch.yaml`

## Command
`python scripts/learning/propose_learning_thresholds.py --repo-root .`

## Review Procedure
1. Run the job and inspect sample size/warnings.
2. Validate the proposal against recent incidents and SLO objectives.
3. Open a PR with the generated patch and explicit rationale.
4. Merge only after reviewer approval (no direct auto-apply).

## Failure Handling
- If sample count is below minimum, the job still emits proposal with warning for manual inspection.
- If event payload quality is poor, fix rollout attribution/metrics first, then regenerate proposal.
