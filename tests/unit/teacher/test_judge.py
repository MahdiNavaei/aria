from __future__ import annotations

import pytest

from aria.teacher.judge import TogetherJudgeClient
from aria.teacher.ladder import EvaluationLadderPolicy, LadderContext


class _MockJudgeClient(TogetherJudgeClient):
    def __init__(self, response: str) -> None:
        super().__init__(timeout_seconds=1.0, max_retries=0)
        self._response = response
        self.calls = 0

    async def _call_model(self, prompt: str) -> str:
        _ = prompt
        self.calls += 1
        return self._response


@pytest.mark.asyncio
async def test_judge_adapter_returns_schema_valid_output() -> None:
    client = _MockJudgeClient(
        '{"accept": true, "score": 88, "risk": "med", "reason_codes": ["policy_pass"]}',
    )
    decision = await client.evaluate({"goal": "safe action"})
    assert decision.accept is True
    assert decision.score == 88
    assert decision.risk == "med"


def test_ladder_policy_calls_judge_only_for_guarded_conditions() -> None:
    policy = EvaluationLadderPolicy()
    assert policy.should_call_judge(
        LadderContext(
            severity="low",
            repeated_failures=0,
            high_impact_action=False,
            apply_policy_patch=False,
            commit_learning=False,
        ),
    ) is False
    assert policy.should_call_judge(
        LadderContext(
            severity="low",
            repeated_failures=0,
            high_impact_action=False,
            apply_policy_patch=True,
            commit_learning=False,
        ),
    ) is True


@pytest.mark.asyncio
async def test_ladder_execute_respects_judge_gate() -> None:
    policy = EvaluationLadderPolicy()
    client = _MockJudgeClient(
        '{"accept": false, "score": 20, "risk": "high", "reason_codes": ["unsafe"]}',
    )
    no_judge_result = await policy.execute(
        LadderContext(severity="low", repeated_failures=0, high_impact_action=False),
        judge_client=client,
        judge_payload={"case": "normal"},
    )
    assert no_judge_result.judge_decision is None
    assert client.calls == 0

    with_judge_result = await policy.execute(
        LadderContext(severity="high", repeated_failures=2, high_impact_action=True),
        judge_client=client,
        judge_payload={"case": "high-impact"},
    )
    assert with_judge_result.judge_decision is not None
    assert client.calls == 1
    assert with_judge_result.judge_decision.accept is False

