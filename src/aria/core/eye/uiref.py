"""UI reference extraction and storage for Eye."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from aria.core.task_scope import current_task_scope
from aria.config import get_settings
from aria.core.memory import SemanticMemory
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class LocatorType(str, Enum):
    """Supported locator types."""

    CSS = "css"
    TEXT = "text"
    ARIA_LABEL = "aria_label"
    ROLE = "role"
    VISION_BBOX = "vision_bbox"
    COORDINATES = "coordinates"


def normalize_locator_type(raw: Any) -> LocatorType | None:
    """Map legacy/current locator labels to a canonical enum."""
    if isinstance(raw, LocatorType):
        return raw
    value = str(raw or "").strip().lower()
    if not value:
        return None
    aliases = {
        "css": LocatorType.CSS,
        "selector": LocatorType.CSS,
        "text": LocatorType.TEXT,
        "aria_label": LocatorType.ARIA_LABEL,
        "aria-label": LocatorType.ARIA_LABEL,
        "arialabel": LocatorType.ARIA_LABEL,
        "role": LocatorType.ROLE,
        "vision_bbox": LocatorType.VISION_BBOX,
        "vision-bbox": LocatorType.VISION_BBOX,
        "coordinates": LocatorType.COORDINATES,
    }
    return aliases.get(value)


class BoundingBox(BaseModel):
    """Bounding box for vision-based element location."""

    x: int
    y: int
    width: int
    height: int
    screenshot_ref: str | None = None

    @property
    def center(self) -> tuple[int, int]:
        return (self.x + self.width // 2, self.y + self.height // 2)

    @property
    def area(self) -> int:
        return self.width * self.height

    def contains_point(self, px: int, py: int) -> bool:
        return self.x <= px <= self.x + self.width and self.y <= py <= self.y + self.height

    def overlaps(self, other: BoundingBox) -> bool:
        return not (
            self.x + self.width < other.x
            or other.x + other.width < self.x
            or self.y + self.height < other.y
            or other.y + other.height < self.y
        )

    def iou(self, other: BoundingBox) -> float:
        """Intersection over Union."""
        x1 = max(self.x, other.x)
        y1 = max(self.y, other.y)
        x2 = min(self.x + self.width, other.x + other.width)
        y2 = min(self.y + self.height, other.y + other.height)
        if x2 < x1 or y2 < y1:
            return 0.0
        intersection = (x2 - x1) * (y2 - y1)
        union = self.area + other.area - intersection
        return intersection / union if union > 0 else 0.0


class Locator(BaseModel):
    """A UI locator with confidence score."""

    type: LocatorType
    value: Any
    confidence: float = 0.5
    last_success: str | None = None
    last_failure: str | None = None
    bbox: BoundingBox | None = None


class UIRef(BaseModel):
    """UI reference definition for reuse."""

    uiref_id: str
    description: str
    domain: str
    page_pattern: str
    locators: list[Locator] = Field(default_factory=list)
    visual_description: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    primary_vision_bbox: BoundingBox | None = None

    def add_vision_locator(self, bbox: BoundingBox, confidence: float = 0.7) -> None:
        """Add or update a vision-based locator."""
        for loc in self.locators:
            if loc.type == LocatorType.VISION_BBOX:
                loc.bbox = bbox
                loc.value = {"x": bbox.x, "y": bbox.y, "width": bbox.width, "height": bbox.height}
                loc.confidence = confidence
                loc.last_success = datetime.now(UTC).isoformat()
                self.primary_vision_bbox = bbox
                return
        self.locators.append(
            Locator(
                type=LocatorType.VISION_BBOX,
                value={"x": bbox.x, "y": bbox.y, "width": bbox.width, "height": bbox.height},
                confidence=confidence,
                bbox=bbox,
                last_success=datetime.now(UTC).isoformat(),
            ),
        )
        self.primary_vision_bbox = bbox

    def get_best_locator(self) -> Locator | None:
        """Return the locator with the highest confidence."""
        if not self.locators:
            return None
        return max(self.locators, key=lambda loc: loc.confidence)


class UIRefExtractor:
    """Extract UIRefs from Playwright element handles."""

    def __init__(self, semantic_memory: SemanticMemory | None = None) -> None:
        """Initialize UIRef extractor with semantic memory."""
        self.semantic_memory = semantic_memory or SemanticMemory()
        self._browser_page: Any | None = None
        self._settings = get_settings().eye.uiref

    def set_browser_page(self, page: Any) -> None:  # noqa: ANN401
        """Set Playwright page context for extraction."""
        self._browser_page = page

    async def extract_from_element(  # noqa: PLR0912, PLR0915, C901
        self,
        element_handle: Any,  # noqa: ANN401
        description: str,
        domain: str,
    ) -> UIRef:
        """Extract locators from an element handle."""
        locators: list[Locator] = []

        try:
            text = await element_handle.inner_text()
            max_text_length = 120
            if text and len(text) < max_text_length:
                locators.append(
                    Locator(
                        type=LocatorType.TEXT,
                        value=text.strip(),
                        confidence=0.8,
                    ),
                )
        except Exception:  # noqa: BLE001
            logger.debug("Failed to extract inner text", exc_info=True)

        try:
            css_selector = await _build_css_locator(element_handle)
            if css_selector:
                locators.append(
                    Locator(
                        type=LocatorType.CSS,
                        value=css_selector,
                        confidence=0.95 if css_selector.startswith("#") else 0.85,
                    ),
                )
        except Exception:  # noqa: BLE001
            logger.debug("Failed to extract CSS locator", exc_info=True)

        try:
            aria_label = await element_handle.get_attribute("aria-label")
            if aria_label:
                locators.append(
                    Locator(
                        type=LocatorType.ARIA_LABEL,
                        value=aria_label,
                        confidence=0.9,
                    ),
                )
        except Exception:  # noqa: BLE001
            logger.debug("Failed to extract aria-label", exc_info=True)

        try:
            role = await element_handle.get_attribute("role")
            if role:
                locators.append(
                    Locator(
                        type=LocatorType.ROLE,
                        value=role,
                        confidence=0.7,
                    ),
                )
        except Exception:  # noqa: BLE001
            logger.debug("Failed to extract role attribute", exc_info=True)

        locators = _dedupe_locators(locators)
        threshold = self._settings.confidence_threshold
        if threshold > 0:
            locators = [loc for loc in locators if loc.confidence >= threshold]

        page_url = self._browser_page.url if self._browser_page else "unknown"
        uiref_id = f"{domain}.{_slugify(description)}"

        uiref = UIRef(
            uiref_id=uiref_id,
            description=description,
            domain=domain,
            page_pattern=page_url,
            locators=locators,
            visual_description=description,
        )

        logger.debug(
            "UIRef extracted",
            uiref_id=uiref_id,
            locators_count=len(locators),
        )

        return uiref

    async def save_uiref(self, uiref: UIRef) -> None:
        """Save UIRef to semantic memory."""
        await self.semantic_memory.add_uiref(
            uiref_id=uiref.uiref_id,
            uiref_def=uiref.model_dump(),
            description=uiref.description,
        )

    async def get_uiref(self, uiref_id: str) -> UIRef | None:
        """Load UIRef by id."""
        data = await self.semantic_memory.get_uiref(uiref_id)
        if data:
            return UIRef(**data)
        return None

    async def find_uiref(self, description: str, domain: str) -> UIRef | None:
        """Find UIRef by description search."""
        uiref_id = f"{domain}.{_slugify(description)}"
        return await self.get_uiref(uiref_id)


def _slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", text.strip().lower())
    cleaned = cleaned.strip("_")
    return cleaned or "element"


def _dedupe_locators(locators: list[Locator]) -> list[Locator]:
    seen = set()
    unique: list[Locator] = []
    for locator in locators:
        value = locator.value
        if isinstance(value, dict):
            key = (locator.type, tuple(sorted(value.items())))
        else:
            key = (locator.type, value)
        if key in seen:
            continue
        seen.add(key)
        unique.append(locator)
    return unique


async def _build_css_locator(element_handle: Any) -> str | None:
    for attr_name, formatter in (
        ("id", lambda value: f"#{value}"),
        ("data-testid", lambda value: f'[data-testid="{value}"]'),
        ("name", lambda value: f'[name="{value}"]'),
    ):
        value = await element_handle.get_attribute(attr_name)
        candidate = str(value or "").strip()
        if candidate:
            return formatter(candidate)
    return None


_uiref_extractor: UIRefExtractor | None = None


def get_uiref_extractor() -> UIRefExtractor:
    """Return singleton UIRefExtractor instance."""
    scope = current_task_scope()
    if scope is not None:
        memory = scope.service("uiref_memory", lambda: SemanticMemory(scope_id=f"api-uiref:{scope.user_id}"))
        return scope.service("uiref_extractor", lambda: UIRefExtractor(semantic_memory=memory))
    global _uiref_extractor  # noqa: PLW0603
    if _uiref_extractor is None:
        _uiref_extractor = UIRefExtractor()
    return _uiref_extractor
