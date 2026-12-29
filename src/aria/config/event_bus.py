"""Event bus configuration."""

from __future__ import annotations

from pydantic import BaseModel, Field


class EventBusConfig(BaseModel):
    """Configuration for event bus backend."""

    backend: str = Field(default="kafka", description="inmemory | redis | kafka")
    redis_stream: str = Field(default="aria.events", description="Redis stream name")
    redis_group: str = Field(default="aria-consumer", description="Redis consumer group")
    redis_consumer: str = Field(default="aria", description="Redis consumer name")
    dlq_stream: str = Field(default="aria.events.dlq", description="Dead letter stream")
