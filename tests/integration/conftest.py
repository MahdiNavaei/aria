import asyncio
import secrets
from collections.abc import AsyncIterator

import pytest
import redis.asyncio as redis
from aiokafka.admin import AIOKafkaAdminClient, NewTopic
from fastapi.testclient import TestClient

from aria.adapters.kafka.event_bus import EventBus
from aria.adapters.kafka.topics import ensure_topics
from aria.adapters.redis.state_store import StateStore
from aria.config import get_settings


def _check_kafka_sync() -> bool:
    """Synchronously check if Kafka is reachable."""
    settings = get_settings().kafka

    async def _check() -> bool:
        admin = AIOKafkaAdminClient(bootstrap_servers=settings.bootstrap_servers)
        try:
            await asyncio.wait_for(admin.start(), timeout=3)
            await asyncio.wait_for(admin.list_topics(), timeout=3)
        except Exception:  # noqa: BLE001
            return False
        finally:
            await admin.close()
        await ensure_topics()
        return True

    try:
        return asyncio.get_event_loop().run_until_complete(_check())
    except Exception:  # noqa: BLE001
        try:
            return asyncio.run(_check())
        except Exception:  # noqa: BLE001
            return False


def _check_redis_sync() -> bool:
    """Synchronously check if Redis is reachable."""
    settings = get_settings().redis

    async def _check() -> bool:
        client = redis.Redis(
            host=settings.host,
            port=settings.port,
            db=settings.db,
            password=settings.password,
            decode_responses=True,
        )
        try:
            await asyncio.wait_for(client.ping(), timeout=3)
        except Exception:  # noqa: BLE001
            return False
        finally:
            await client.aclose()
        return True

    try:
        return asyncio.get_event_loop().run_until_complete(_check())
    except Exception:  # noqa: BLE001
        try:
            return asyncio.run(_check())
        except Exception:  # noqa: BLE001
            return False


@pytest.fixture(scope="session")
def kafka_ready() -> bool:
    if not _check_kafka_sync():
        pytest.skip("Kafka is not available")
    return True


@pytest.fixture(scope="session")
def redis_ready() -> bool:
    if not _check_redis_sync():
        pytest.skip("Redis is not available")
    return True


@pytest.fixture(scope="session")
def test_topic(kafka_ready: bool) -> str:
    settings = get_settings().kafka

    async def _create() -> str:
        admin = AIOKafkaAdminClient(bootstrap_servers=settings.bootstrap_servers)
        try:
            await asyncio.wait_for(admin.start(), timeout=3)
            existing = await asyncio.wait_for(admin.list_topics(), timeout=3)
            if "test.topic.v1" not in existing:
                await asyncio.wait_for(
                    admin.create_topics(
                        [NewTopic(name="test.topic.v1", num_partitions=1, replication_factor=1)]
                    ),
                    timeout=3,
                )
        finally:
            await admin.close()
        return "test.topic.v1"

    try:
        return asyncio.get_event_loop().run_until_complete(_create())
    except Exception:  # noqa: BLE001
        return asyncio.run(_create())


@pytest.fixture
async def event_bus(kafka_ready: bool) -> AsyncIterator[EventBus]:
    bus = EventBus()
    await bus.connect()
    try:
        yield bus
    finally:
        await bus.disconnect()


@pytest.fixture
async def state_store(redis_ready: bool) -> AsyncIterator[StateStore]:
    store = StateStore()
    await store.connect()
    try:
        yield store
    finally:
        await store.disconnect()


@pytest.fixture
def api_principals(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    """Ephemeral configured principals; never replace production auth dependencies."""
    keys = {
        name: secrets.token_urlsafe(32)
        for name in ("integration-user", "integration-admin", "integration-other")
    }
    auth = get_settings().api.auth
    monkeypatch.setattr(auth, "tokens", keys)
    monkeypatch.setattr(auth, "admin_principals", ["integration-admin"])
    return keys


@pytest.fixture
def admin_client(api_principals: dict[str, str]):
    from aria.api.main import app

    client = TestClient(app, headers={"x-api-key": api_principals["integration-admin"]})
    try:
        yield client
    finally:
        client.close()


@pytest.fixture
def owner_state_store(monkeypatch: pytest.MonkeyPatch):
    """Real in-memory implementation for isolated API contract tests."""
    from aria.adapters.redis import state_store as module

    store = module.InMemoryStateStore()
    monkeypatch.setattr(module, "_state_store", store)
    return store


@pytest.fixture
def owner_client(api_principals: dict[str, str], owner_state_store):
    """Authenticated owner; real Redis is tested separately."""
    from aria.api.main import app

    client = TestClient(app, headers={"x-api-key": api_principals["integration-user"]})
    try:
        yield client
    finally:
        client.close()
