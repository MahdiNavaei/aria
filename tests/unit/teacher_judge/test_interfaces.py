from __future__ import annotations

from types import ModuleType

import pytest

from aria.core.teacher_judge.interfaces import assert_no_execution_api_access


def test_read_only_module_passes_execution_api_guard() -> None:
    module = ModuleType("read_only_teacher")
    module.critique = lambda request: request  # type: ignore[attr-defined]
    assert_no_execution_api_access(module)


def test_execution_api_guard_raises_on_forbidden_prefix() -> None:
    module = ModuleType("bad_teacher")
    module.execute_action = lambda request: request  # type: ignore[attr-defined]
    with pytest.raises(RuntimeError, match="violates read-only constraint"):
        assert_no_execution_api_access(module)
