"""Tests for UI Contract Validator."""

from __future__ import annotations

from aria.ui.contract.validator import UIActionType, UIContractValidator, ValidationResult


def test_allowed_action() -> None:
    v = UIContractValidator()
    r = v.validate_action("start_task")
    assert r.allowed is True


def test_view_always_allowed() -> None:
    v = UIContractValidator()
    for action in ("view_screenshot", "view_activity_log", "view_plan_steps", "view_status"):
        assert v.validate_action(action).allowed is True


def test_unknown_action_denied() -> None:
    v = UIContractValidator()
    r = v.validate_action("nonexistent_action")
    assert r.allowed is False
    assert "Unknown" in (r.reason or "")


def test_forbidden_action_denied() -> None:
    v = UIContractValidator()
    r = v.validate_action("execute_tools")
    assert r.allowed is False
    assert "forbidden" in (r.reason or "").lower()


def test_pause_requires_running() -> None:
    v = UIContractValidator()
    r = v.validate_action("pause_task", context={"task_status": "idle"})
    assert r.allowed is False


def test_pause_when_running() -> None:
    v = UIContractValidator()
    r = v.validate_action("pause_task", context={"task_status": "running"})
    assert r.allowed is True


def test_resume_requires_paused() -> None:
    v = UIContractValidator()
    r = v.validate_action("resume_task", context={"task_status": "running"})
    assert r.allowed is False


def test_stop_requires_confirmation() -> None:
    v = UIContractValidator()
    r = v.validate_action("stop_task", context={"task_status": "running"})
    assert r.allowed is True
    assert r.requires_confirmation is True


def test_hitl_requires_active() -> None:
    v = UIContractValidator()
    r = v.validate_action("hitl_respond", context={})
    assert r.allowed is False

    r2 = v.validate_action("hitl_respond", context={"hitl_active": True})
    assert r2.allowed is True


def test_rate_limit_chat() -> None:
    v = UIContractValidator()
    for _ in range(10):
        r = v.validate_action("send_chat")
        assert r.allowed is True
    r = v.validate_action("send_chat")
    assert r.allowed is False
    assert r.rate_limit_info is not None


def test_get_allowed_actions() -> None:
    assert len(UIContractValidator.get_allowed_actions()) >= 10


def test_get_forbidden_actions() -> None:
    forbidden = UIContractValidator.get_forbidden_actions()
    assert "execute_tools" in forbidden
    assert "override_safety" in forbidden
