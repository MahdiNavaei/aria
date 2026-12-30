"""Eye service orchestrating perception."""

from __future__ import annotations

import math
from typing import Any
from uuid import uuid4

from aria.core.task_scope import current_task_scope
from aria.core.eye.models import (
    Blocker,
    BlockerType,
    Element,
    ElementType,
    Location,
    Observation,
    PageState,
)
from aria.core.policy_wall import get_input_firewall
from aria.core.eye.screenshot import Screenshot, get_screenshot_service
from aria.core.eye.uiref import UIRef, get_uiref_extractor
from aria.core.eye.vlm import get_vlm_analyzer, validate_analysis
from aria.models.events import EventType
from aria.utils.events import EventEmitter
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class Eye:
    """ARIA Eye - perception component."""

    def __init__(self) -> None:
        """Initialize Eye with screenshot, VLM, and UIRef services."""
        self.screenshot_service = get_screenshot_service()
        self.vlm = get_vlm_analyzer()
        self.uiref_extractor = get_uiref_extractor()
        self._browser_page: Any | None = None

    def set_browser_page(self, page: Any) -> None:  # noqa: ANN401
        """Set Playwright page for browser operations."""
        self._browser_page = page
        self.screenshot_service.set_browser_page(page)
        self.uiref_extractor.set_browser_page(page)

    async def observe(
        self,
        domain: str,
        context: dict | None = None,
        source: str = "browser",
    ) -> Observation:
        """Capture screenshot, analyze it, and return an Observation."""
        ctx = context or {}
        logger.debug("Creating observation", domain=domain, source=source)

        screenshot = await self.screenshot_service.capture(source=source)
        vlm_analysis = await self.vlm.analyze(screenshot, context=ctx)
        try:
            vlm_analysis = validate_analysis(vlm_analysis)
        except (ValueError, TypeError):
            vlm_analysis = {
                "page_type": "unknown", "state": "error", "elements": [],
                "blockers": [{"type": "error", "description": "Unusable VLM analysis"}],
            }

        observation = Observation(
            observation_id=str(uuid4()),
            source=source,
            screenshot_ref=screenshot.ref,
            screenshot_base64=screenshot.base64,
            page_title=screenshot.metadata.get("title") or vlm_analysis.get("title"),
            page_url=screenshot.metadata.get("url"),
            page_type=vlm_analysis.get("page_type"),
            vlm_analysis=vlm_analysis,
        )

        observation.elements = self._extract_elements(
            vlm_analysis, width=screenshot.width, height=screenshot.height,
        )

        blockers = self._detect_blockers(vlm_analysis)
        observation.blockers = blockers
        observation.has_captcha = any(b.type == BlockerType.CAPTCHA for b in blockers)
        observation.requires_login = any(b.type == BlockerType.LOGIN for b in blockers)

        if vlm_analysis.get("state") == "error":
            observation.state = PageState.ERROR
        elif observation.is_blocked or vlm_analysis.get("state") == "blocked":
            observation.state = PageState.BLOCKED
        elif vlm_analysis.get("state") == "loading":
            observation.state = PageState.LOADING
        else:
            observation.state = PageState.READY

        observations = vlm_analysis.get("observations")
        if isinstance(observations, list):
            observation.text_content = "\n".join(str(item) for item in observations)
        elif isinstance(observations, str):
            observation.text_content = observations

        firewall = get_input_firewall()
        firewall_result = firewall.inspect(
            payload={
                "text_content": observation.text_content,
                "page_title": observation.page_title,
                "page_url": observation.page_url,
                "vlm_analysis": observation.vlm_analysis,
                "context": ctx,
            },
            source=source,
            requested_tool=str(ctx.get("requested_tool") or "") or None,
            requested_mcp_server=str(ctx.get("requested_mcp_server") or "") or None,
        )
        sanitized_payload = firewall_result.sanitized_payload
        if isinstance(sanitized_payload.get("text_content"), str):
            observation.text_content = sanitized_payload.get("text_content")
        if isinstance(sanitized_payload.get("vlm_analysis"), dict):
            observation.vlm_analysis = sanitized_payload.get("vlm_analysis")

        observation.trust_boundary = "untrusted"
        observation.risk_flags = list(firewall_result.risk_flags)
        observation.context_digest = firewall_result.context_digest
        observation.policy_decision = firewall_result.policy.decision.value
        observation.policy_reason_code = firewall_result.policy.reason_code
        if firewall_result.policy.decision.value in {"ask_user", "require_judge", "quarantine", "deny"}:
            observation.state = PageState.BLOCKED
            blockers.append(
                Blocker(
                    type=BlockerType.ERROR,
                    description=f"Input firewall: {firewall_result.policy.reason_code}",
                ),
            )
            observation.blockers = blockers

        await self._emit_observation_event(observation)

        logger.info(
            "Observation created",
            observation_id=observation.observation_id,
            state=observation.state.value,
            elements=len(observation.elements),
        )

        return observation

    def _extract_elements(
        self, vlm_analysis: dict, *, width: int | None = None, height: int | None = None,
    ) -> list[Element]:
        elements: list[Element] = []
        for index, elem_data in enumerate(vlm_analysis.get("elements", [])):
            if not isinstance(elem_data, dict):
                continue
            elem_type = _parse_element_type(elem_data.get("type"))

            location = _parse_location(elem_data.get("location"), width=width, height=height)

            element = Element(
                element_id=elem_data.get("id") or f"elem_{index}",
                type=elem_type,
                text=elem_data.get("text") or elem_data.get("label"),
                value=elem_data.get("value"),
                location=location,
                is_visible=True,
                is_enabled=elem_data.get("state") != "disabled",
                attributes=elem_data.get("attributes", {}),
                confidence=_safe_confidence(elem_data.get("confidence", 1.0)),
            )
            elements.append(element)
        return elements

    def _detect_blockers(self, vlm_analysis: dict) -> list[Blocker]:
        blockers: list[Blocker] = []
        for blocker_data in vlm_analysis.get("blockers", []):
            if isinstance(blocker_data, str):
                lowered = blocker_data.lower()
                if "captcha" in lowered:
                    blockers.append(
                        Blocker(type=BlockerType.CAPTCHA, description=blocker_data),
                    )
                elif "login" in lowered:
                    blockers.append(
                        Blocker(type=BlockerType.LOGIN, description=blocker_data),
                    )
                elif "popup" in lowered:
                    blockers.append(
                        Blocker(type=BlockerType.POPUP, description=blocker_data),
                    )
                elif "rate" in lowered:
                    blockers.append(
                        Blocker(type=BlockerType.RATE_LIMIT, description=blocker_data),
                    )
                else:
                    blockers.append(
                        Blocker(type=BlockerType.ERROR, description=blocker_data),
                    )
            elif isinstance(blocker_data, dict):
                blocker_type = _parse_blocker_type(blocker_data.get("type"))
                blockers.append(
                    Blocker(
                        type=blocker_type,
                        description=blocker_data.get("description", "Unknown blocker"),
                    ),
                )
        return blockers

    async def locate_element(
        self,
        description: str,
        screenshot: Screenshot | None = None,
    ) -> Element | None:
        """Locate an element by description using VLM."""
        if screenshot is None:
            screenshot = await self.screenshot_service.capture()

        element_data = await self.vlm.locate_element(screenshot, description)
        if not element_data:
            return None

        location = _parse_location(
            element_data.get("location"),
            width=getattr(screenshot, "width", None), height=getattr(screenshot, "height", None),
        )
        if location is None:
            return None

        return Element(
            element_id="located",
            type=_parse_element_type(element_data.get("type")),
            text=element_data.get("text"),
            location=location,
            confidence=_safe_confidence(element_data.get("confidence", 0.8)),
            is_visible=True,
            is_enabled=True,
        )

    async def extract_uiref(
        self,
        element_handle: Any,  # noqa: ANN401
        description: str,
        domain: str,
    ) -> UIRef:
        """Extract and save UIRef for an element."""
        uiref = await self.uiref_extractor.extract_from_element(
            element_handle,
            description,
            domain,
        )
        await self.uiref_extractor.save_uiref(uiref)
        return uiref

    async def _emit_observation_event(self, observation: Observation) -> None:
        try:
            await EventEmitter.emit(
                EventType.EYE_PERCEPTION_COMPLETED,
                {
                    "observation_id": observation.observation_id,
                    "screenshot_ref": observation.screenshot_ref,
                    "page_type": observation.page_type,
                    "state": observation.state.value,
                    "elements_count": len(observation.elements),
                    "blockers_count": len(observation.blockers),
                    "source": observation.source,
                },
            )
        except RuntimeError as exc:
            logger.debug("Event context not initialized", error=str(exc))


def _parse_element_type(value: str | None) -> ElementType:
    if not value:
        return ElementType.OTHER
    try:
        return ElementType(value)
    except ValueError:
        return ElementType.OTHER


def _parse_blocker_type(value: str | None) -> BlockerType:
    if not value:
        return BlockerType.ERROR
    try:
        return BlockerType(value)
    except ValueError:
        return BlockerType.ERROR


def _safe_confidence(raw: Any) -> float:
    try:
        value = float(raw)
    except (ValueError, TypeError):
        return 0.0
    return value if math.isfinite(value) and 0.0 <= value <= 1.0 else 0.0


def _parse_location(
    value: Any, *, width: int | None = None, height: int | None = None,
) -> Location | None:
    """An invalid, missing, or out-of-image box must not become a click target."""
    if not isinstance(value, dict):
        return None
    coords: list[int] = []
    for name in ("x", "y", "width", "height"):
        raw = value.get(name)
        if isinstance(raw, bool) or raw is None:
            return None
        try:
            number = float(raw)
            if not math.isfinite(number) or not number.is_integer():
                return None
            coords.append(int(number))
        except (TypeError, ValueError, OverflowError):
            return None
    x, y, w, h = coords
    if x < 0 or y < 0 or w <= 0 or h <= 0:
        return None
    if width is not None and x + w > width:
        return None
    if height is not None and y + h > height:
        return None
    return Location(x=x, y=y, width=w, height=h)


_eye: Eye | None = None


async def get_eye() -> Eye:
    """Return singleton Eye instance."""
    scope = current_task_scope()
    if scope is not None:
        return scope.service("eye", Eye)
    global _eye  # noqa: PLW0603
    if _eye is None:
        _eye = Eye()
    return _eye
