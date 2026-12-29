import pytest

from aria.core.eye.uiref import Locator, LocatorType, UIRef
from aria.core.hand.uiref_resolver import UIRefResolver


class FakeLocator:
    def __init__(self, should_fail: bool = False) -> None:
        self._should_fail = should_fail

    async def wait_for(self, timeout: int, state: str) -> None:  # noqa: ARG002
        if self._should_fail:
            raise RuntimeError("not found")


class FakePage:
    def __init__(self) -> None:
        self._calls = []

    def locator(self, value: str) -> FakeLocator:
        self._calls.append(value)
        return FakeLocator(should_fail=value == "#missing")

    def get_by_text(self, value: str) -> FakeLocator:
        self._calls.append(value)
        return FakeLocator(should_fail=False)

    def get_by_role(self, role: str, name: str | None = None) -> FakeLocator:  # noqa: ARG002
        self._calls.append(role)
        return FakeLocator()

    def get_by_label(self, value: str) -> FakeLocator:
        self._calls.append(value)
        return FakeLocator()


class FakeSemanticMemory:
    async def add_uiref(self, uiref_id: str, uiref_def: dict, description: str) -> None:  # noqa: ARG002
        return

    async def get_uiref(self, uiref_id: str):  # noqa: ANN001
        return None


@pytest.mark.asyncio
async def test_uiref_resolver_tries_locators_in_order() -> None:
    resolver = UIRefResolver(min_confidence=0.1)
    resolver.semantic_memory = FakeSemanticMemory()
    uiref = UIRef(
        uiref_id="uiref_test",
        description="button",
        domain="example.com",
        page_pattern="example",
        locators=[
            Locator(type=LocatorType.CSS, value="#missing", confidence=0.9),
            Locator(type=LocatorType.TEXT, value="Click Me", confidence=0.8),
        ],
    )
    page = FakePage()

    result = await resolver.resolve(uiref, page, timeout_ms=10)
    assert result.success is True
    assert result.locator_used is not None
    assert result.locator_used.type == LocatorType.TEXT
