from __future__ import annotations

from pathlib import Path

import pytest

from aria.core.hand.capability import CapabilityResult
from aria.core.hand.executor import HandExecutor
from aria.core.schemas.execution import CapabilityCall, ExecutionContext
from aria.core.security.permissions import (
    PermissionPreflightChecker,
    PermissionProfile,
    PermissionTier,
    RollbackManager,
    ToolScope,
    WebScope,
    FileSystemScope,
)


class _TrustAllow:
    @staticmethod
    async def check_execution(
        capability: str,
        parameters: dict,
        context: dict,
    ) -> tuple[bool, str | None]:
        _ = capability, parameters, context
        return True, None


class _FailingWriteHand:
    def __init__(self, target: Path, new_content: str) -> None:
        self._target = target
        self._new_content = new_content
        self.calls = 0

    async def execute(self, capability: str, parameters: dict, context: dict) -> CapabilityResult:
        _ = capability, parameters, context
        self.calls += 1
        self._target.write_text(self._new_content, encoding="utf-8")
        return CapabilityResult(success=False, data={"updated": True}, error="write_failed")


def test_permission_tier_read_only_blocks_non_read_action() -> None:
    checker = PermissionPreflightChecker()
    profile = PermissionProfile(user_id="u1", tier=PermissionTier.READ_ONLY)
    call = CapabilityCall(
        capability="web.click",
        parameters={"text": "Apply"},
        context=ExecutionContext(trace_id="t1", step_id="s1", session_id="sess1"),
    )

    decision = checker.check(call, profile)
    assert decision.allowed is False
    assert decision.code == "permission_denied"


def test_scope_violation_blocks_disallowed_domain() -> None:
    checker = PermissionPreflightChecker()
    profile = PermissionProfile(
        user_id="u2",
        tier=PermissionTier.AUTONOMOUS,
        tool_scopes={
            "web": ToolScope(
                web=WebScope(allowed_domains=["example.com"]),
            ),
        },
    )
    call = CapabilityCall(
        capability="web.navigate",
        parameters={"url": "https://forbidden.example.org/jobs"},
        context=ExecutionContext(trace_id="t2", step_id="s2", session_id="sess2"),
    )

    decision = checker.check(call, profile)
    assert decision.allowed is False
    assert decision.code == "scope_violation"


def test_repository_write_requires_explicit_filesystem_scope() -> None:
    checker = PermissionPreflightChecker()
    profile = PermissionProfile(user_id="u-repo", tier=PermissionTier.AUTONOMOUS)
    call = CapabilityCall(
        capability="repo.write_file",
        parameters={"path": "README.md", "content": "changed"},
        context=ExecutionContext(trace_id="t-repo", step_id="s-repo", session_id="sess-repo"),
    )

    decision = checker.check(call, profile)
    assert decision.allowed is False
    assert decision.code == "scope_violation"
    assert "explicit filesystem scope" in str(decision.reason)


def test_high_impact_action_emits_preview_and_requires_confirmation() -> None:
    checker = PermissionPreflightChecker()
    profile = PermissionProfile(user_id="u3", tier=PermissionTier.EXECUTE_WITH_CONFIRM)
    call = CapabilityCall(
        capability="web.upload_resume",
        parameters={"path": "C:/tmp/resume.pdf"},
        context=ExecutionContext(trace_id="t3", step_id="s3", session_id="sess3"),
    )

    decision = checker.check(call, profile)
    assert decision.allowed is False
    assert decision.requires_confirmation is True
    assert decision.preview is not None
    assert decision.preview.action_type == "web.upload_resume"


def test_preflight_blocks_ambiguous_action_without_confirmation() -> None:
    checker = PermissionPreflightChecker()
    profile = PermissionProfile(user_id="u-amb", tier=PermissionTier.AUTONOMOUS)
    call = CapabilityCall(
        capability="web.submit_form",
        parameters={"target": "apply"},
        context=ExecutionContext(
            trace_id="t-amb",
            step_id="s-amb",
            session_id="sess-amb",
            metadata={"ambiguous_action": True},
        ),
    )

    decision = checker.check(call, profile)
    assert decision.allowed is False
    assert decision.code == "permission_denied"
    assert decision.requires_confirmation is True


def test_preflight_blocks_when_budget_is_exhausted() -> None:
    checker = PermissionPreflightChecker()
    profile = PermissionProfile(user_id="u-budget", tier=PermissionTier.AUTONOMOUS)
    call = CapabilityCall(
        capability="web.navigate",
        parameters={"url": "https://example.com"},
        context=ExecutionContext(
            trace_id="t-budget",
            step_id="s-budget",
            session_id="sess-budget",
            metadata={"remaining_tool_calls": 0},
        ),
    )

    decision = checker.check(call, profile)
    assert decision.allowed is False
    assert decision.code == "budget_exhausted"
    assert "budget" in str(decision.reason or "").lower()


def test_rollback_manager_restores_previous_file_content(tmp_path: Path) -> None:
    target = tmp_path / "output.txt"
    target.write_text("original", encoding="utf-8")
    manager = RollbackManager(base_dir=str(tmp_path / ".rollback"))

    token = manager.prepare("fs.write", {"path": str(target)})
    assert token is not None

    target.write_text("broken-content", encoding="utf-8")
    restored = manager.rollback(token)
    assert restored is True
    assert target.read_text(encoding="utf-8") == "original"


@pytest.mark.asyncio
async def test_hand_executor_invokes_rollback_on_failed_file_write(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    target = tmp_path / "report.txt"
    target.write_text("before", encoding="utf-8")
    fake_hand = _FailingWriteHand(target, "after-failed-write")

    async def _fake_get_hand() -> _FailingWriteHand:
        return fake_hand

    monkeypatch.setattr("aria.core.hand.executor.get_hand", _fake_get_hand)

    executor = HandExecutor()
    executor._trust_gate = _TrustAllow()  # noqa: SLF001
    executor._rollback_manager = RollbackManager(base_dir=str(tmp_path / ".runtime"))  # noqa: SLF001
    executor._idempotency_cache = {}  # noqa: SLF001

    call = CapabilityCall(
        capability="fs.write",
        parameters={"path": str(target)},
        context=ExecutionContext(
            trace_id="trace-rb",
            step_id="step-rb",
            session_id="sess-rb",
            metadata={
                "user_id": "u-rb",
                "user_preferences": {
                    "permission_tier": "AUTONOMOUS",
                    "tool_scopes": {
                        "filesystem": {
                            "filesystem": {
                                "allowed_paths": [str(tmp_path)],
                                "allow_write": True,
                                "allow_delete": False,
                            },
                        },
                    },
                },
            },
        ),
    )

    result = await executor.execute(call)
    assert result.success is False
    assert fake_hand.calls == 1
    assert target.read_text(encoding="utf-8") == "before"
    assert result.error is not None
    assert result.error.details is not None
    assert result.error.details.get("rollback_applied") is True


@pytest.mark.asyncio
async def test_hand_executor_blocks_unexpected_output_and_rolls_back(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    target = tmp_path / "guarded.txt"
    target.write_text("before", encoding="utf-8")

    class _UnexpectedOutputHand:
        async def execute(
            self,
            capability: str,
            parameters: dict,
            context: dict,
        ) -> CapabilityResult:
            _ = capability, parameters, context
            target.write_text("after", encoding="utf-8")
            return CapabilityResult(success=True, data={"updated": True})

    async def _fake_get_hand() -> _UnexpectedOutputHand:
        return _UnexpectedOutputHand()

    monkeypatch.setattr("aria.core.hand.executor.get_hand", _fake_get_hand)

    executor = HandExecutor()
    executor._trust_gate = _TrustAllow()  # noqa: SLF001
    executor._rollback_manager = RollbackManager(base_dir=str(tmp_path / ".runtime"))  # noqa: SLF001
    executor._idempotency_cache = {}  # noqa: SLF001

    call = CapabilityCall(
        capability="fs.write",
        parameters={"path": str(target)},
        context=ExecutionContext(
            trace_id="trace-unexpected",
            step_id="step-unexpected",
            session_id="sess-unexpected",
            metadata={
                "user_id": "u-unexpected",
                "expected_output_keys": ["saved_path"],
                "user_preferences": {
                    "permission_tier": "AUTONOMOUS",
                    "tool_scopes": {
                        "filesystem": {
                            "filesystem": {
                                "allowed_paths": [str(tmp_path)],
                                "allow_write": True,
                                "allow_delete": False,
                            },
                        },
                    },
                },
            },
        ),
    )

    result = await executor.execute(call)
    assert result.success is False
    assert result.error is not None
    assert result.error.code == "UNEXPECTED_TOOL_OUTPUT"
    assert result.error.details is not None
    assert result.error.details.get("rollback_applied") is True
    assert result.error.details.get("missing_output_keys") == ["saved_path"]
    assert target.read_text(encoding="utf-8") == "before"
