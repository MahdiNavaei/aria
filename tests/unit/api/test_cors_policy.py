from __future__ import annotations

import pytest

from aria.api.main import _build_cors_runtime_config
from aria.config.api import CORSConfig


def test_cors_wildcard_with_credentials_fails_in_production() -> None:
    cors = CORSConfig(
        enabled=True,
        origins=["*"],
        allow_credentials=True,
        unsafe_policy_mode="prod_fail_dev_safe",
    )
    with pytest.raises(RuntimeError, match="Unsafe CORS config in production"):
        _build_cors_runtime_config(env_name="production", cors_settings=cors)


def test_cors_wildcard_with_credentials_auto_corrects_in_non_production() -> None:
    cors = CORSConfig(
        enabled=True,
        origins=["*"],
        allow_credentials=True,
        unsafe_policy_mode="prod_fail_dev_safe",
    )
    resolved = _build_cors_runtime_config(env_name="development", cors_settings=cors)
    assert resolved["allow_origins"] == ["*"]
    assert resolved["allow_credentials"] is False

