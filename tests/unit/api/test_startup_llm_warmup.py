from __future__ import annotations

import pytest

from aria.api import main as api_main


def test_should_run_startup_llm_warmup_skips_when_pytest_env_is_set(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PYTEST_CURRENT_TEST", "unit-test")
    assert api_main._should_run_startup_llm_warmup() is False


def test_should_run_startup_llm_warmup_delegates_to_warmup_policy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PYTEST_CURRENT_TEST", "")
    monkeypatch.setattr(
        "aria.core.llm.warmup.should_run_startup_warmup",
        lambda env_name=None: bool(env_name),
    )
    assert api_main._should_run_startup_llm_warmup() is True


@pytest.mark.asyncio
async def test_run_startup_llm_warmup_swallows_internal_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def _fail() -> dict[str, bool]:
        msg = "boom"
        raise RuntimeError(msg)

    monkeypatch.setattr("aria.core.llm.warmup.warmup_from_settings", _fail)
    await api_main._run_startup_llm_warmup()
