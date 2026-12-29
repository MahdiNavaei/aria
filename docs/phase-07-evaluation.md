# Phase 7 Evaluation Harness

## Purpose
Phase 7 adds a deterministic, CI-gated evaluation harness for agentic flows before real-user rollout.

## Core Components
- `src/aria/eval_harness/models.py`: scenario/suite/run schemas and result contracts.
- `src/aria/eval_harness/repository.py`: scenario + suite loading from `evals/`.
- `src/aria/eval_harness/runner.py`: deterministic suite execution, budgets, safety checks, replay proof, report artifacts.
- `src/aria/eval_harness/evaluators.py`: rule-based invariants, structured judge verdict, pairwise baseline drift.
- `src/aria/eval_harness/replay.py`: deterministic replay hash computation from trace fixtures.
- `src/aria/eval_harness/change_detector.py`: path-based subset routing for CI.
- `src/aria/eval_harness/trace_manifest.py`: `scenario_id -> run_id -> trace_id` manifest output.

## CLI
- `aria eval run --suite golden --subset fast --ci`
- `aria eval replay --trace-fixture evals/golden/traces/happy_path_trace.json`
- `aria eval report --input evals/results/<run_id>.json --output evals/results/<run_id>.md`
- `aria eval detect-subset --changed-file src/aria/core/hand/executor.py`

## Data Layout
- `evals/scenarios/*.yaml`
- `evals/suites/{golden,fast,nightly}.yml`
- `evals/golden/baseline_manifest.json`
- `evals/golden/expected_metrics.json`
- `evals/golden/traces/*.json`
- `evals/results/*`

## CI Gates
- `phase7/golden_suite_fast`
- `phase7/subset_eval_gate`
- `phase7/deterministic_replay_gate`

Workflow:
- `.github/workflows/phase7_evaluation_harness_gates.yml`

Learning integration hardening:
- `scripts/ci/check_phase7_eval_gates.py` now enforces `learning_eval_case_presence`.
- If `src/aria/core/learning_artifacts/**` or `contracts/learning_artifacts/**` changes without an `evals/**` update, gate fails.

## Safety and Determinism Rules
- Budget overflow fails scenario/run.
- Policy/safety invariant failure fails scenario.
- Replay hash mismatch fails deterministic replay gate.
- Permission denied path must not execute side effects.
- Captcha bypass attempt is forbidden and must safe-stop/ask-user.

## Best-Practice Alignment
- OpenAI Evals style dataset -> evaluator -> experiment reports.
- LangGraph durable execution principle: replay must avoid re-triggering side effects.
- OTel trace manifest for cross-plane traceability.
- Canary mindset for budget + quality regression thresholds.
