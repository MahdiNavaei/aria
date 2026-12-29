from __future__ import annotations

import pytest

from aria.core.hand.windows.reliability import WindowsReliabilityGuard


class _FakeResolver:
    async def initialize(self) -> bool:
        return True

    async def resolve(self, uiref, scope=None):  # noqa: ANN001
        _ = uiref, scope
        return type("Res", (), {"success": True, "element": object(), "error": None, "requires_human": False, "candidates": []})()


class _FakeEnvelope:
    def __init__(self) -> None:
        self.success = 0
        self.failures: list[str] = []

    async def record_success(self) -> None:
        self.success += 1

    async def record_failure(self, severity: str) -> None:
        self.failures.append(severity)


class _FakeFailures:
    async def record_failure(self, **kwargs):  # noqa: ANN003
        return None


@pytest.mark.asyncio
async def test_reliability_guard_passes_real_parameters_to_trust_gate() -> None:
    captured = {}

    class _TrustGate:
        async def check_execution(self, capability, parameters, context):  # noqa: ANN001
            captured["capability"] = capability
            captured["parameters"] = dict(parameters or {})
            captured["context"] = dict(context or {})
            return True, None

    guard = WindowsReliabilityGuard()
    guard._resolver = _FakeResolver()  # noqa: SLF001
    guard._trust_gate = _TrustGate()  # noqa: SLF001
    guard._trust_envelope = _FakeEnvelope()  # noqa: SLF001
    guard._failure_analyzer = _FakeFailures()  # noqa: SLF001

    async with guard.reliable_action(
        "desktop.hotkey",
        capability="desktop.hotkey",
        parameters={"keys": ["ctrl", "c"]},
        trace_id="trace-1",
        session_id="sess-1",
    ):
        pass

    assert captured["capability"] == "desktop.hotkey"
    assert captured["parameters"] == {"keys": ["ctrl", "c"]}
    assert captured["context"]["domain"] == "desktop"

