from __future__ import annotations

import pytest

from aria.core.teacher_judge.kafka_contracts import KafkaTopicMap
from aria.core.teacher_judge.learning import RunIdentity
from aria.core.teacher_judge.policy_flags import (
    PatchFlagContext,
    PatchScopeType,
    PolicyPatchFlagRegistry,
)


class _FakeProducer:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, object], dict[str, object]]] = []

    async def produce(
        self,
        *,
        topic: str,
        message: dict[str, object],
        error_payload: dict[str, object],
    ) -> bool:
        self.calls.append((topic, message, error_payload))
        return True


def _identity(step_id: str = "s1") -> RunIdentity:
    return RunIdentity(
        user_id_hash="u_hash",
        trace_id="t1",
        run_id="r1",
        step_id=step_id,
        agent_id="planner",
    )


@pytest.mark.asyncio
async def test_policy_flag_scope_and_rollout_behavior() -> None:
    registry = PolicyPatchFlagRegistry()
    await registry.create_flag(
        patch_id="patch_a",
        rollout_percent=100,
        enabled=True,
        scope=PatchScopeType.USER,
        scope_value="user_A",
    )
    assert registry.is_patch_enabled(
        patch_id="patch_a",
        context=PatchFlagContext(user_id_hash="user_A"),
    )
    assert not registry.is_patch_enabled(
        patch_id="patch_a",
        context=PatchFlagContext(user_id_hash="user_B"),
    )

    await registry.create_flag(
        patch_id="patch_zero",
        rollout_percent=0,
        enabled=True,
    )
    assert not registry.is_patch_enabled(
        patch_id="patch_zero",
        context=PatchFlagContext(user_id_hash="any"),
    )


@pytest.mark.asyncio
async def test_policy_flag_rollout_percent_validation() -> None:
    registry = PolicyPatchFlagRegistry()
    with pytest.raises(ValueError, match="rollout_percent must be one of"):
        await registry.create_flag(
            patch_id="patch_invalid",
            rollout_percent=50,
            enabled=True,
        )


@pytest.mark.asyncio
async def test_policy_flag_rollback_emits_rollout_event() -> None:
    producer = _FakeProducer()
    registry = PolicyPatchFlagRegistry(producer=producer)
    identity = _identity()
    await registry.create_flag(
        patch_id="patch_roll",
        rollout_percent=25,
        enabled=True,
        scope=PatchScopeType.GLOBAL,
        identity=identity,
    )
    rolled_back = await registry.rollback_patch(
        patch_id="patch_roll",
        reason="regression_fail",
        identity=_identity(step_id="s2"),
    )
    assert rolled_back is True
    assert producer.calls

    topic, message, _payload = producer.calls[-1]
    assert topic == KafkaTopicMap.LEARNING_ROLLOUT_EVENTS
    assert message["payload"]["action"] == "flag_rollback"
    assert message["payload"]["reason"] == "regression_fail"
    assert message["payload"]["payload"]["enabled"] is False
