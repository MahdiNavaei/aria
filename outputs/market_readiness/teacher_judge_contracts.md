# Teacher Judge Contracts

## Teacher Contract
- Strict teacher contract is implemented in `src/aria/teacher/structured_contract.py`.
- Required fields enforced:
  - verdict
  - error_type
  - evidence
  - counterfactual
  - rule
  - confidence
  - severity
- Invalid teacher payload is converted to `uncertain` and marked `valid_schema=false`.

## Trigger Engine
- Deterministic trigger engine in `src/aria/teacher/trigger_engine.py` supports:
  - low confidence
  - repeated tool failures / timeout / captcha
  - permission denied escalation
  - plan instability / budget nearing
  - contradiction
  - high-impact action pending
- Trigger-to-request mapping implemented:
  - `clarification_needed`
  - `safe_alternative`
  - `tool_recovery`
  - `policy_check`
  - `high_impact_review`

## Judge Contract + Together Integration
- Judge adapter in `src/aria/teacher/judge.py`:
  - model: `Qwen/Qwen3.5-397B-A17B`
  - API key from env (default `TOGETHER_API_KEY`)
  - bounded retry + timeout
  - privacy-safe payload redaction before outbound call
  - deterministic prompt template
- Judge schema fields:
  - `accept`
  - `score`
  - `risk`
  - `reason_codes`

## Cost Ladder
- Base ladder policy in `src/aria/teacher/ladder.py`.
- Extended cost-aware ladder + hard call budgets in `src/aria/core/teacher_judge/ladder.py`:
  - local checks
  - teacher lite/heavy
  - judge gating
  - call caps and escalation behavior

## Note About Contract Priority
- Newer Teacher-Judge spec contract-first module is implemented in `src/aria/core/teacher_judge/`.
- Where naming differs from older prompt wording, current code keeps newer contract intact to avoid conflicting changes.

## Tests
- `tests/unit/teacher/test_structured_contract.py`
- `tests/unit/teacher/test_judge.py`
- `tests/unit/teacher_judge/test_message_models.py`
- `tests/unit/teacher_judge/test_triggers.py`
- `tests/unit/teacher_judge/test_ladder.py`
