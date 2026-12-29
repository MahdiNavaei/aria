import pytest

import aria.events.bus.factory as factory_module


@pytest.mark.asyncio
async def test_factory_recreates_event_bus_when_loop_changes() -> None:
    class FakeBus:
        def __init__(self) -> None:
            self.disconnected = False

        async def connect(self) -> None:
            return None

        async def disconnect(self) -> None:
            self.disconnected = True

        async def publish(self, event, retries: int = 3) -> None:
            _ = event
            _ = retries

        async def subscribe(self, topics, handler, group_id: str | None = None) -> None:
            _ = topics
            _ = handler
            _ = group_id

    created: list[FakeBus] = []

    async def _fake_create_event_bus():
        bus = FakeBus()
        created.append(bus)
        return bus

    original_bus = factory_module._event_bus
    original_loop = factory_module._event_bus_loop
    original_create = factory_module.create_event_bus

    try:
        factory_module._event_bus = None
        factory_module._event_bus_loop = None
        factory_module.create_event_bus = _fake_create_event_bus  # type: ignore[assignment]

        first = await factory_module.get_event_bus()
        assert first is created[0]

        factory_module._event_bus_loop = object()  # type: ignore[assignment]
        second = await factory_module.get_event_bus()

        assert len(created) == 2
        assert second is created[1]
        assert created[0].disconnected is True
    finally:
        factory_module._event_bus = original_bus
        factory_module._event_bus_loop = original_loop
        factory_module.create_event_bus = original_create
