# Mini Integration Test (No UI)

## Added Test
- `tests/unit/teacher_judge/test_teacher_judge_pipeline_integration.py`

## Scenarios
1. `HIGH_IMPACT` trigger with Judge accept:
- emits TeacherRequest -> TeacherCritique -> JudgeRequest -> JudgeVerdict
- produces 3 artifacts (policy patch, memory note, eval case)
- creates policy feature flag
- validates event envelope fields and idempotency key format
- verifies outbound redaction on request payloads

2. `HIGH_IMPACT` trigger with Judge reject:
- emits request/critique/verdict events
- produces no learning artifacts
- no policy flag activation

## How To Run
```powershell
$env:PYTHONPATH='src'
.venv\Scripts\python.exe -m pytest -q tests/unit/teacher_judge/test_teacher_judge_pipeline_integration.py
```
