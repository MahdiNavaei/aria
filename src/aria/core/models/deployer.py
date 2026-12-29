"""Model deployment strategies with rollback support."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, Field

from aria.core.models.hot_swap import ModelSlot, get_hot_swap_manager
from aria.core.models.registry import ModelState, get_model_registry
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class DeploymentStrategy(str, Enum):
    """Supported deployment strategies."""

    DIRECT = "direct"
    BLUE_GREEN = "blue_green"
    CANARY = "canary"


class DeploymentRecord(BaseModel):
    """Deployment action record."""

    deployment_id: str = Field(default_factory=lambda: str(uuid4()))
    slot: ModelSlot
    strategy: DeploymentStrategy
    new_model_id: str
    previous_model_id: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    rolled_back: bool = False


class ModelDeployer:
    """Coordinates registry and hot-swap manager."""

    def __init__(self) -> None:
        self._registry = get_model_registry()
        self._hot_swap = get_hot_swap_manager()
        self._history: dict[str, DeploymentRecord] = {}

    def deploy(
        self,
        slot: ModelSlot,
        model_id: str,
        *,
        strategy: DeploymentStrategy = DeploymentStrategy.DIRECT,
        vram_mb: int = 0,
        ram_mb: int = 0,
    ) -> DeploymentRecord:
        """Deploy model to slot."""
        record = self._registry.get(model_id)
        if record is None:
            msg = f"Model not registered: {model_id}"
            raise ValueError(msg)
        if record.state == ModelState.QUARANTINED:
            msg = f"Model is quarantined: {model_id}"
            raise ValueError(msg)

        previous = self._hot_swap.active_model(slot)
        deployed = DeploymentRecord(
            slot=slot,
            strategy=strategy,
            new_model_id=model_id,
            previous_model_id=previous,
        )

        if strategy in {DeploymentStrategy.DIRECT, DeploymentStrategy.BLUE_GREEN, DeploymentStrategy.CANARY}:
            self._hot_swap.hot_swap(slot, model_id, vram_mb=vram_mb, ram_mb=ram_mb)
            self._registry.activate(model_id)
        else:
            msg = f"Unsupported strategy: {strategy}"
            raise ValueError(msg)

        self._history[deployed.deployment_id] = deployed
        logger.info(
            "Model deployed",
            deployment_id=deployed.deployment_id,
            slot=slot.value,
            model_id=model_id,
            strategy=strategy.value,
        )
        return deployed.model_copy(deep=True)

    def rollback(self, deployment_id: str) -> DeploymentRecord:
        """Rollback a deployment to previous model when available."""
        deployment = self._history.get(deployment_id)
        if deployment is None:
            msg = f"Deployment not found: {deployment_id}"
            raise ValueError(msg)
        if deployment.previous_model_id is None:
            msg = "Rollback unavailable: no previous model recorded"
            raise ValueError(msg)

        self._hot_swap.hot_swap(deployment.slot, deployment.previous_model_id)
        deployment.rolled_back = True
        self._history[deployment_id] = deployment
        logger.warning(
            "Model deployment rolled back",
            deployment_id=deployment_id,
            slot=deployment.slot.value,
            restored_model=deployment.previous_model_id,
        )
        return deployment.model_copy(deep=True)

    def history(self) -> list[DeploymentRecord]:
        """List deployment history."""
        return [item.model_copy(deep=True) for item in self._history.values()]
