"""UIRef resolver for ARIA Hand."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, NamedTuple

from aria.core.task_scope import current_task_scope
from aria.core.eye.uiref import Locator, LocatorType, UIRef, normalize_locator_type
from aria.core.memory import SemanticMemory
from aria.models.events import EventType
from aria.utils.events import EventEmitter
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ResolveResult(NamedTuple):
    """Result of UIRef resolution."""

    success: bool
    element: Any | None
    locator_used: Locator | None
    all_tried: list[tuple[Locator, str]]
    resolution_time_ms: int


class UIRefResolver:
    """Resolve UIRefs using multi-locator strategy."""

    def __init__(
        self,
        confidence_decay_days: int = 7,
        min_confidence: float = 0.1,
        semantic_memory: SemanticMemory | None = None,
    ) -> None:
        self.confidence_decay_days = confidence_decay_days
        self.min_confidence = min_confidence
        self.semantic_memory = semantic_memory or SemanticMemory()

    async def resolve(
        self,
        uiref: UIRef | str,
        browser_page: Any,
        timeout_ms: int = 5000,
    ) -> ResolveResult:
        """Resolve UIRef to a page element or coordinates."""
        start_time = datetime.now(UTC)

        if isinstance(uiref, str):
            uiref_data = await self.semantic_memory.get_uiref(uiref)
            if not uiref_data:
                return ResolveResult(
                    success=False,
                    element=None,
                    locator_used=None,
                    all_tried=[],
                    resolution_time_ms=0,
                )
            uiref = UIRef(**uiref_data)

        active_locators = self._get_sorted_locators(uiref)
        if not active_locators:
            logger.warning("No active locators for UIRef", uiref_id=uiref.uiref_id)
            return ResolveResult(
                success=False,
                element=None,
                locator_used=None,
                all_tried=[],
                resolution_time_ms=self._elapsed_ms(start_time),
            )

        tried: list[tuple[Locator, str]] = []

        for locator in active_locators:
            try:
                element = await self._try_locator(browser_page, locator, timeout_ms)
                if element is not None:
                    tried.append((locator, "success"))
                    await self._update_confidence(uiref, locator, success=True)
                    logger.info(
                        "UIRef resolved",
                        uiref_id=uiref.uiref_id,
                        locator_type=locator.type.value,
                        attempts=len(tried),
                    )
                    return ResolveResult(
                        success=True,
                        element=element,
                        locator_used=locator,
                        all_tried=tried,
                        resolution_time_ms=self._elapsed_ms(start_time),
                    )
                tried.append((locator, "not_found"))
            except Exception as exc:  # noqa: BLE001
                tried.append((locator, str(exc)))
                logger.debug(
                    "Locator failed",
                    locator_type=locator.type.value,
                    error=str(exc),
                )

        for locator, _ in tried:
            await self._update_confidence(uiref, locator, success=False)

        await self._emit_failure_event(uiref, tried)
        logger.warning(
            "UIRef resolution failed",
            uiref_id=uiref.uiref_id,
            attempted=len(tried),
        )

        return ResolveResult(
            success=False,
            element=None,
            locator_used=None,
            all_tried=tried,
            resolution_time_ms=self._elapsed_ms(start_time),
        )

    def _get_sorted_locators(self, uiref: UIRef) -> list[Locator]:
        now = datetime.now(UTC)

        def effective_confidence(locator: Locator) -> float:
            base = locator.confidence
            if locator.last_success:
                try:
                    last = datetime.fromisoformat(locator.last_success)
                    days_since = (now - last).days
                    decay = max(0.5, 1 - (days_since / self.confidence_decay_days * 0.5))
                    base *= decay
                except Exception as exc:  # noqa: BLE001
                    logger.debug(
                        "Failed to apply locator confidence decay",
                        locator_type=locator.type.value,
                        error=str(exc),
                    )
            return base

        active = [loc for loc in uiref.locators if loc.confidence >= self.min_confidence]
        return sorted(active, key=effective_confidence, reverse=True)

    async def _try_locator(
        self,
        page: Any,
        locator: Locator,
        timeout_ms: int,
    ) -> Any | None:
        locator_type = normalize_locator_type(locator.type)
        if locator_type == LocatorType.CSS:
            element = page.locator(str(locator.value))
            await element.wait_for(timeout=timeout_ms, state="visible")
            return element
        if locator_type == LocatorType.TEXT:
            element = page.get_by_text(locator.value)
            await element.wait_for(timeout=timeout_ms, state="visible")
            return element
        if locator_type == LocatorType.ROLE:
            parts = str(locator.value).split(":", 1)
            role = parts[0]
            name = parts[1] if len(parts) > 1 else None
            element = page.get_by_role(role, name=name)
            await element.wait_for(timeout=timeout_ms, state="visible")
            return element
        if locator_type == LocatorType.ARIA_LABEL:
            element = page.get_by_label(locator.value)
            await element.wait_for(timeout=timeout_ms, state="visible")
            return element
        if locator_type == LocatorType.VISION_BBOX:
            bbox = locator.value if isinstance(locator.value, dict) else {}
            # Support both formats:
            # Format A (from uiref.py): {x, y, width, height}
            # Format B (legacy):        {x1, y1, x2, y2}
            if "width" in bbox and "height" in bbox:
                # Format A: {x, y, width, height} -> center point
                bx = bbox.get("x", 0)
                by = bbox.get("y", 0)
                bw = bbox.get("width", 0)
                bh = bbox.get("height", 0)
                if bw == 0 or bh == 0:
                    return None
                center_x = int(bx + bw / 2)
                center_y = int(by + bh / 2)
            elif "x1" in bbox and "x2" in bbox:
                # Format B: {x1, y1, x2, y2} -> center point
                x1 = bbox.get("x1")
                y1 = bbox.get("y1")
                x2 = bbox.get("x2")
                y2 = bbox.get("y2")
                if None in (x1, y1, x2, y2):
                    return None
                center_x = int((x1 + x2) / 2)
                center_y = int((y1 + y2) / 2)
            else:
                return None
            return {
                "type": "coordinates",
                "x": center_x,
                "y": center_y,
                "bbox": bbox,
            }
        if locator_type == LocatorType.COORDINATES:
            coords = locator.value if isinstance(locator.value, dict) else {}
            x = coords.get("x")
            y = coords.get("y")
            if x is None or y is None:
                return None
            return {"type": "coordinates", "x": x, "y": y, "bbox": None}
        logger.warning("Unknown locator type", locator_type=locator.type)
        return None

    async def _update_confidence(
        self,
        uiref: UIRef,
        locator: Locator,
        success: bool,
    ) -> None:
        for item in uiref.locators:
            if item.type == locator.type and item.value == locator.value:
                if success:
                    item.confidence = min(1.0, item.confidence + 0.05)
                    item.last_success = datetime.now(UTC).isoformat()
                else:
                    item.confidence = max(self.min_confidence, item.confidence - 0.1)
                break

        await self.semantic_memory.add_uiref(
            uiref.uiref_id,
            uiref.model_dump(),
            uiref.description,
        )

    async def _emit_failure_event(
        self,
        uiref: UIRef,
        tried: list[tuple[Locator, str]],
    ) -> None:
        try:
            await EventEmitter.emit(
                EventType.HAND_EXECUTION_FAILED,
                {
                    "error_type": "uiref_resolution_failed",
                    "uiref_id": uiref.uiref_id,
                    "attempted_locators": [
                        {"type": loc.type.value, "result": result}
                        for loc, result in tried
                    ],
                },
            )
        except RuntimeError as exc:
            logger.debug("Event context not initialized", error=str(exc))
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to emit uiref failure event", error=str(exc))

    @staticmethod
    def _elapsed_ms(start: datetime) -> int:
        return int((datetime.now(UTC) - start).total_seconds() * 1000)


_uiref_resolver: UIRefResolver | None = None


def get_uiref_resolver() -> UIRefResolver:
    """Get UIRef resolver singleton."""
    scope = current_task_scope()
    if scope is not None:
        memory = scope.service("uiref_memory", lambda: SemanticMemory(scope_id=f"api-uiref:{scope.user_id}"))
        return scope.service("uiref_resolver", lambda: UIRefResolver(semantic_memory=memory))
    global _uiref_resolver  # noqa: PLW0603
    if _uiref_resolver is None:
        _uiref_resolver = UIRefResolver()
    return _uiref_resolver
