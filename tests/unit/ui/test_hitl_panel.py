"""Tests for HITL panel clarity fields."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from aria.ui.components.hitl_panel import render_hitl_panel


@dataclass
class _Recorder:
    logs: list[tuple[str, Any]] = field(default_factory=list)

    def markdown(self, value: str, **_kwargs) -> None:
        self.logs.append(("markdown", value))

    def write(self, value: Any = "") -> None:  # noqa: ANN401
        self.logs.append(("write", value))

    def error(self, value: str) -> None:
        self.logs.append(("error", value))

    def warning(self, value: str) -> None:
        self.logs.append(("warning", value))

    def info(self, value: str) -> None:
        self.logs.append(("info", value))

    def code(self, value: str) -> None:
        self.logs.append(("code", value))

    def caption(self, value: str) -> None:
        self.logs.append(("caption", value))

    def text_input(self, *_args, **_kwargs) -> str:  # noqa: ANN002, ANN003
        return ""

    def columns(self, n: int):  # noqa: ANN001
        return [_Column() for _ in range(n)]

    def button(self, *_args, **_kwargs) -> bool:  # noqa: ANN002, ANN003
        return False

    def expander(self, *_args, **_kwargs):  # noqa: ANN002, ANN003
        return _Column()


class _Column:
    def __enter__(self):  # noqa: ANN204
        return self

    def __exit__(self, _exc_type, _exc, _tb) -> bool:  # noqa: ANN001, ANN204
        return False


class _ClickRecorder(_Recorder):
    def __init__(self, *, click_index: int):
        super().__init__()
        self._button_calls = 0
        self._click_index = click_index

    def button(self, *_args, **_kwargs) -> bool:  # noqa: ANN002, ANN003
        self._button_calls += 1
        return self._button_calls == self._click_index


def test_hitl_panel_renders_clarity_fields(monkeypatch) -> None:  # noqa: ANN001
    recorder = _Recorder()
    monkeypatch.setattr("aria.ui.components.hitl_panel.st", recorder)

    request = {
        "reason": "confirmation",
        "context": {"action": "delete file"},
        "risk_level": "high",
        "timeout_seconds": 120,
        "user_explanation": "This action changes system state.",
        "action_summary": "Delete a local file permanently.",
        "risk_description": "Operation is irreversible.",
        "if_approved": "The file will be removed.",
        "if_rejected": "The file remains unchanged.",
    }

    result = render_hitl_panel(request)
    assert result is None

    markdown_values = [v for t, v in recorder.logs if t == "markdown"]
    caption_values = [v for t, v in recorder.logs if t == "caption"]

    assert any("Why approval is required" in v for v in markdown_values)
    assert any("Planned action" in v for v in markdown_values)
    assert any("Decision impact" in v for v in markdown_values)
    assert any("Decision timeout:" in v for v in caption_values)
    assert any("Risk level: high" in v for v in caption_values)


def test_hitl_panel_policy_domain_review_returns_add_allowlist(monkeypatch) -> None:  # noqa: ANN001
    recorder = _ClickRecorder(click_index=1)
    monkeypatch.setattr("aria.ui.components.hitl_panel.st", recorder)

    request = {
        "reason": "policy_wall_domain_not_allowlisted",
        "options": ["add_to_allowlist", "block", "cancel"],
        "context": {
            "policy_wall_decision_kind": "domain_allowlist_review",
            "domain": "digikala.com",
            "runtime_url": "https://digikala.com",
        },
    }

    result = render_hitl_panel(request)
    assert isinstance(result, dict)
    assert result.get("action") == "approve"
    assert result.get("policy_wall_domain_action") == "add_to_allowlist"
    assert result.get("domain") == "digikala.com"


def test_hitl_panel_policy_domain_review_returns_cancel_action(monkeypatch) -> None:  # noqa: ANN001
    recorder = _ClickRecorder(click_index=3)
    monkeypatch.setattr("aria.ui.components.hitl_panel.st", recorder)

    request = {
        "reason": "policy_wall_domain_not_allowlisted",
        "options": ["add_to_allowlist", "block", "cancel"],
        "context": {
            "policy_wall_decision_kind": "domain_allowlist_review",
            "domain": "digikala.com",
            "runtime_url": "https://digikala.com",
        },
    }

    result = render_hitl_panel(request)
    assert isinstance(result, dict)
    assert result.get("action") == "cancel"
    assert result.get("policy_wall_domain_action") == "cancel"
    assert result.get("domain") == "digikala.com"
