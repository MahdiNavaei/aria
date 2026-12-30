from __future__ import annotations

from aria.core.hand.safety_matrix import CapabilitySafetyMatrix


def test_safety_matrix_marks_click_type_hotkey_as_side_effect() -> None:
    matrix = CapabilitySafetyMatrix()
    assert matrix.rule_for("web.click").side_effect_level in {"write", "submit"}
    assert matrix.rule_for("desktop.click").side_effect_level in {"write", "submit"}
    assert matrix.rule_for("desktop.type").side_effect_level in {"write", "submit"}
    assert matrix.rule_for("desktop.hotkey").side_effect_level in {"write", "submit"}


def test_safety_matrix_requires_hitl_when_injection_risk_on_side_effect() -> None:
    matrix = CapabilitySafetyMatrix()
    decision = matrix.evaluate(
        capability="web.click",
        parameters={"text": "Apply"},
        metadata={
            "automation_mode": True,
            "approved_domains": ["linkedin.com"],
            "risk_flags": ["prompt_injection_suspected"],
        },
        runtime_url="https://www.linkedin.com/jobs",
    )
    assert decision.allowed is False
    assert decision.require_human is True
    assert decision.reason_code == "HAND_SIDE_EFFECT_REQUIRES_HITL"


def test_safety_matrix_allows_safe_automation_context() -> None:
    matrix = CapabilitySafetyMatrix()
    decision = matrix.evaluate(
        capability="web.click",
        parameters={
            "text": "View details",
            "role": "button",
            "target_verified": True,
            "effect_verified": True,
        },
        metadata={
            "automation_mode": True,
            "approved_domains": ["linkedin.com"],
            "risk_flags": [],
        },
        runtime_url="https://www.linkedin.com/jobs/view/123",
    )
    assert decision.allowed is True
    assert decision.require_human is False


def test_safety_matrix_allows_web_agent_without_human_gate_by_default() -> None:
    matrix = CapabilitySafetyMatrix()
    decision = matrix.evaluate(
        capability="web.agent",
        parameters={"instruction": "search product and open exact page"},
        metadata={"automation_mode": True, "approved_domains": ["digikala.com"], "risk_flags": []},
        runtime_url="https://www.digikala.com/",
    )
    assert decision.allowed is True
    assert decision.require_human is False


def test_safety_matrix_allows_workspace_file_write_without_human_gate() -> None:
    matrix = CapabilitySafetyMatrix()
    decision = matrix.evaluate(
        capability="fs.write",
        parameters={"path": "workspace/report.txt"},
        metadata={},
        runtime_url=None,
    )
    assert decision.allowed is True
    assert decision.require_human is False
    assert decision.two_phase_required is False



async def test_scoped_web_metadata_cannot_auto_approve_side_effects() -> None:
    from aria.core.task_scope import task_runtime_scope

    matrix = CapabilitySafetyMatrix()
    metadata = {
        "automation_mode": True,
        "approved_domains": ["example.com"],
        "phase2_approved": True,
        "approval_source": "hitl_response",
        "recent_human_approval": True,
    }
    async with task_runtime_scope("matrix-web-task", "alice"):
        for capability in ("web.click", "web.fill", "web.select", "web.upload", "web.agent", "web.unknown"):
            decision = matrix.evaluate(
                capability=capability, parameters={"text": "View details", "target_verified": True},
                metadata=metadata, runtime_url="https://example.com/jobs",
            )
            assert not decision.allowed and decision.require_human and decision.two_phase_required
        for capability in ("web.navigate", "web.extract", "web.screenshot", "web.scroll", "web.wait"):
            assert matrix.evaluate(
                capability=capability, parameters={}, metadata={}, runtime_url="https://example.com/jobs",
            ).allowed


async def test_scoped_direct_hand_blocks_side_effects_before_adapter_init(monkeypatch) -> None:
    from unittest.mock import AsyncMock

    from aria.core.hand.hand import Hand
    from aria.core.task_scope import task_runtime_scope

    hand = Hand()
    initialize = AsyncMock()
    monkeypatch.setattr(hand, "initialize", initialize)
    async with task_runtime_scope("direct-hand-scoped", "alice"):
        for capability in ("web.click", "web.agent", "web.upload", "web.fill", "web.select"):
            result = await hand.execute(
                capability, {"text": "View details"},
                {"session_id": "direct-hand-scoped", "domain": "jobs", "metadata": {
                    "automation_mode": True, "phase2_approved": True, "approved_domains": ["example.com"],
                }},
            )
            assert not result.success
            assert result.data["error_code"] == "HAND_SIDE_EFFECT_REQUIRES_HITL"
    initialize.assert_not_awaited()
