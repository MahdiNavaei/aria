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

