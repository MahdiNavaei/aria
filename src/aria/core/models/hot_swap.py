"""Hot-swap manager for runtime model slot activation."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum

from pydantic import BaseModel, Field

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ModelSlot(str, Enum):
    """Dedicated execution slots for model roles."""

    PLANNER = "planner"
    EVALUATOR = "evaluator"
    VISION = "vision"
    REASONING = "reasoning"


class SlotModelRecord(BaseModel):
    """Loaded model entry in one slot."""

    model_id: str
    slot: ModelSlot
    loaded_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    vram_mb: int = 0
    ram_mb: int = 0
    active: bool = False
    preloaded: bool = False


class HotSwapManager:
    """Manage load/activate/deactivate/unload operations per slot."""

    def __init__(self) -> None:
        self._loaded: dict[ModelSlot, dict[str, SlotModelRecord]] = {
            slot: {} for slot in ModelSlot
        }
        self._active: dict[ModelSlot, str | None] = {slot: None for slot in ModelSlot}

    def load(
        self,
        slot: ModelSlot,
        model_id: str,
        *,
        vram_mb: int = 0,
        ram_mb: int = 0,
        preloaded: bool = False,
    ) -> SlotModelRecord:
        """Load model into slot inventory."""
        record = SlotModelRecord(
            model_id=model_id,
            slot=slot,
            vram_mb=max(0, vram_mb),
            ram_mb=max(0, ram_mb),
            preloaded=preloaded,
        )
        self._loaded[slot][model_id] = record
        return record.model_copy(deep=True)

    def activate(self, slot: ModelSlot, model_id: str) -> SlotModelRecord:
        """Activate one loaded model in slot (single active model constraint)."""
        if model_id not in self._loaded[slot]:
            msg = f"Model {model_id} is not loaded in slot {slot.value}"
            raise ValueError(msg)

        current = self._active[slot]
        if current and current in self._loaded[slot]:
            self._loaded[slot][current].active = False

        self._loaded[slot][model_id].active = True
        self._active[slot] = model_id
        logger.info("Slot model activated", slot=slot.value, model_id=model_id)
        return self._loaded[slot][model_id].model_copy(deep=True)

    def deactivate(self, slot: ModelSlot) -> bool:
        """Deactivate currently active model in slot."""
        current = self._active[slot]
        if not current:
            return False
        record = self._loaded[slot].get(current)
        if record:
            record.active = False
        self._active[slot] = None
        return True

    def unload(self, slot: ModelSlot, model_id: str) -> bool:
        """Unload model from slot inventory."""
        if model_id not in self._loaded[slot]:
            return False
        if self._active[slot] == model_id:
            self._active[slot] = None
        del self._loaded[slot][model_id]
        logger.info("Slot model unloaded", slot=slot.value, model_id=model_id)
        return True

    def hot_swap(
        self,
        slot: ModelSlot,
        new_model_id: str,
        *,
        vram_mb: int = 0,
        ram_mb: int = 0,
    ) -> SlotModelRecord:
        """Atomically activate new model and deactivate previous one."""
        previous = self._active[slot]
        try:
            if new_model_id not in self._loaded[slot]:
                self.load(slot, new_model_id, vram_mb=vram_mb, ram_mb=ram_mb)
            record = self.activate(slot, new_model_id)
            return record
        except Exception:
            if previous is not None and previous in self._loaded[slot]:
                self.activate(slot, previous)
            raise

    def preload(
        self,
        slot: ModelSlot,
        model_id: str,
        *,
        vram_mb: int = 0,
        ram_mb: int = 0,
    ) -> SlotModelRecord:
        """Load model in preloaded (inactive) state."""
        return self.load(
            slot,
            model_id,
            vram_mb=vram_mb,
            ram_mb=ram_mb,
            preloaded=True,
        )

    def active_model(self, slot: ModelSlot) -> str | None:
        """Return active model id for slot."""
        return self._active[slot]

    def memory_usage(self) -> dict[str, int]:
        """Return aggregated VRAM/RAM usage for loaded models."""
        vram = 0
        ram = 0
        for records in self._loaded.values():
            for item in records.values():
                vram += item.vram_mb
                ram += item.ram_mb
        return {"vram_mb": vram, "ram_mb": ram}

    def list_slot_models(self, slot: ModelSlot) -> list[SlotModelRecord]:
        """List all loaded models in slot."""
        return [record.model_copy(deep=True) for record in self._loaded[slot].values()]


_manager: HotSwapManager | None = None


def get_hot_swap_manager() -> HotSwapManager:
    """Return singleton hot-swap manager."""
    global _manager  # noqa: PLW0603
    if _manager is None:
        _manager = HotSwapManager()
    return _manager
