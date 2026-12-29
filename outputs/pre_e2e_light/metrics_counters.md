# Metrics Counters

## What Was Added
- `src/aria/core/teacher_judge/counters.py`
  - `TeacherJudgeCounterRegistry`
  - `CounterSnapshot`

## Dashboard-Ready Counters
- `teacher_calls_per_run`
- `judge_calls_per_run`
- `judge_accept_rate`
- `average_tokens_per_trigger`
- `rollback_count`
- `eval_pass_rate_trend` (last-N window)

## Idempotency
- Counter events are idempotent per deterministic `event_key` (`user_id_hash:run_id:step_id:error_hash`).

## Event Sink
- Optional emission to `aria.runs.events` via existing Kafka producer contract.

## How To Run Tests
```powershell
$env:PYTHONPATH='src'
.venv\Scripts\python.exe -m pytest -q tests/unit/teacher_judge/test_counters.py
```
