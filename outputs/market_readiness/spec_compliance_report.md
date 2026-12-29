# ARIA Teacher–Judge Loop Spec Compliance Report

Date: 2026-02-18
Branch: fix/teacher_judge_spec_14041129_0551
Mode: CODE-ONLY (no UI/E2E/Playwright)

## Checklist (Sections 1-10)

1. Roles & Interfaces hard separation: PASS
- Added explicit role interfaces and read-only guard in `src/aria/core/teacher_judge/interfaces.py`.
- Added test coverage for forbidden execution API exposure.

2. Trigger system (categories + severity + evidence): PASS
- Implemented exact trigger names/categories in `src/aria/core/teacher_judge/triggers.py`.
- Trigger payload includes `trigger_name`, `severity`, and privacy-safe `evidence_refs`.

3. Cost-aware decision ladder + limits: PASS
- Implemented ladder in `src/aria/core/teacher_judge/ladder.py`.
- Enforced limits: max teacher calls/run = 2, max judge calls/run = 1.
- Enforced escalation rule: judge rejects twice => ask user/safe stop path.

4. Kafka topics (exact mapping): PASS
- Added exact topic map in `src/aria/core/teacher_judge/kafka_contracts.py`:
  - `aria.runs.events`
  - `aria.teacher.requests`
  - `aria.teacher.critiques`
  - `aria.judge.requests`
  - `aria.judge.verdicts`
  - `aria.learning.policy_candidates`
  - `aria.learning.policy_patches`
  - `aria.learning.memory_notes`
  - `aria.learning.eval_cases`
  - `aria.learning.rollout_events`

5. Message schemas (contract-first, validation enforced): PASS
- Implemented strict Pydantic contracts in `src/aria/core/teacher_judge/message_models.py`.
- Base required fields enforced on all message types:
  `schema_version,event_id,timestamp,trace_id,run_id,step_id,agent_id,user_id_hash`.
- Added runtime validation (`validate_message`) and JSON schema export (`json_schema_for`).

6. Kafka idempotency + deterministic key: PASS
- Implemented deterministic key formula in `event_key_for`:
  `user_id_hash + run_id + step_id + error_hash`.
- Added duplicate suppression in `TeacherJudgeKafkaProducer`.
- Added schema major-version compatibility guard.

7. Judge-gated learning outputs (policy + memory + eval): PASS
- Implemented in `src/aria/core/teacher_judge/learning.py`.
- If Judge accepts => produce policy patch, memory note, eval case.
- If Judge rejects => log-only path.
- Added rollout/rollback event hooks.

8. Trust score per MCP/Tool: PASS
- Implemented registry in `src/aria/core/teacher_judge/trust_registry.py`.
- Unknown/low trust requires confirmation; unknown+high-impact triggers teacher.

9. Operating modes (Safe/Normal/Autonomous): PASS
- Implemented mode configs in `src/aria/core/teacher_judge/modes.py`.
- Modes affect confirmation and trigger thresholds.

10. Tests required by spec: PASS
- Added focused unit test suite in `tests/unit/teacher_judge/` covering:
  - schema validation for all message types
  - idempotent Kafka emission
  - trigger severity mapping
  - ladder judge gating + stop conditions
  - learning artifacts only when judge accepts
  - trust score effect on confirmation/teacher triggers

## Commits

- `894ead8` fix(kafka): add teacher-judge topics and idempotent producer contracts
- `30c0588` fix(triggers): add deterministic teacher trigger taxonomy with severity mapping
- `ff245bb` fix(ladder): implement cost-aware escalation with strict call budgets
- `7cdcde4` fix(learning): gate policy-memory-eval artifacts behind judge approval
- `9eb9aa8` fix(spec): enforce role contracts and strict teacher-judge message schemas
- `2268e4c` test(spec): cover schemas, idempotency, triggers, ladder, trust, and learning gates

## How to Run

```bash
.venv\Scripts\ruff.exe check src/aria/core/teacher_judge tests/unit/teacher_judge
.venv\Scripts\python.exe -m pytest -q tests/unit/teacher_judge
.venv\Scripts\python.exe -m pytest -q tests/unit/teacher/test_structured_contract.py tests/unit/teacher/test_judge.py
```

## Result Snapshot

- New teacher_judge tests: 30 passed
- Existing teacher tests sanity check: 7 passed
- Ruff (targeted paths): passed
