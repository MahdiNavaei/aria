from __future__ import annotations

import pytest

from aria.core.hand.windows.uiref_resolver import UIRefResolver


class _FakeElement:
    def __init__(self, title: str, handle: int) -> None:
        self._title = title
        self.handle = handle

    def exists(self) -> bool:
        return True

    def is_visible(self) -> bool:
        return True

    def is_enabled(self) -> bool:
        return True

    def window_text(self) -> str:
        return self._title


class _FakeDesktop:
    def windows(self, **criteria):  # noqa: ANN003
        _ = criteria
        return [
            _FakeElement("Browser - Profile A", 101),
            _FakeElement("Browser - Profile B", 102),
        ]

    def window(self, **criteria):  # noqa: ANN003
        _ = criteria
        return _FakeElement("Browser - Profile A", 101)


@pytest.mark.asyncio
async def test_uiref_resolver_returns_requires_human_on_ambiguity() -> None:
    resolver = UIRefResolver()
    resolver._automation = _FakeDesktop()  # noqa: SLF001

    result = await resolver.resolve(
        {"id": "btn-submit", "name": "Submit"},
        scope={"window_title": "Browser", "window_pid": 1234},
    )
    assert result.success is False
    assert result.requires_human is True
    assert len(result.candidates) == 2
    assert "Ambiguous UIRef" in str(result.error)


@pytest.mark.asyncio
async def test_uiref_resolver_requires_strict_scope_contract() -> None:
    resolver = UIRefResolver()
    resolver._automation = _FakeDesktop()  # noqa: SLF001

    result = await resolver.resolve(
        {"id": "btn-submit", "name": "Submit"},
        scope={"window_title": "Browser"},
    )
    assert result.success is False
    assert result.requires_human is True
    assert "window_handle or window_pid" in str(result.error)
