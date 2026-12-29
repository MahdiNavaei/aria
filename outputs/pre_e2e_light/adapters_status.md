# Adapters Status

## What Was Found
- `src/aria/core/teacher_judge/` had contracts/schemas/triggers/ladder/learning, but no real Together-backed Judge adapter in this package.
- Request building for Teacher/Judge existed at contract level, but outbound redaction/minimum-context enforcement was missing.
- No deterministic mini harness existed for non-UI Teacher->Judge->Learning flow validation.

## What Was Added
- `src/aria/core/teacher_judge/adapters.py`
  - `TogetherJudgeAdapter` (model: `Qwen/Qwen3.5-397B-A17B`)
  - env-based key (`TOGETHER_API_KEY` by default)
  - timeout + bounded retry (max configurable; default 2)
  - strict Judge verdict JSON parsing/validation
  - safe fallback (`verdict_safe`) on adapter failure
  - typed failures (`AdapterUnavailableError`, `AdapterResponseError`)
- `src/aria/core/teacher_judge/pipeline.py`
  - `TeacherJudgeMiniPipeline` synthetic non-UI harness for high-impact flow

## How To Run Tests
```powershell
$env:PYTHONPATH='src'
.venv\Scripts\python.exe -m pytest -q tests/unit/teacher_judge/test_adapters_redaction.py tests/unit/teacher_judge/test_teacher_judge_pipeline_integration.py
```
