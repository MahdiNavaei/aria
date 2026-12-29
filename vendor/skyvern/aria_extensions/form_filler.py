"""Skyvern form filler bridge for ARIA."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from aria.core.eye import get_eye
from aria.core.llm import Message, ModelRole, get_llm_client
from aria.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class SkyvernFillResult:
    """Result of Skyvern form filling."""

    success: bool
    filled_fields: list[str]
    actions: list[dict[str, Any]]
    error: str | None = None
    field_analysis: dict[str, Any] | None = None


class SkyvernFormFiller:
    """Bridge to Skyvern's vision-based form filling."""

    def __init__(self, confidence_threshold: float = 0.8) -> None:
        """Initialize the form filler."""
        self.confidence_threshold = confidence_threshold
        self._eye = None
        self._llm = None

    async def initialize(self) -> None:
        """Initialize dependencies."""
        self._eye = await get_eye()
        self._llm = get_llm_client()

    async def fill_form(
        self,
        form_screenshot_ref: str,
        profile_data: dict[str, Any],
        context: dict[str, Any] | None = None,
    ) -> SkyvernFillResult:
        """Fill a form using vision-based field detection.

        Args:
            form_screenshot_ref: Reference to screenshot of the form.
            profile_data: Key-value data to fill into the form.
            context: Additional context (platform, form type, etc.).

        Returns:
            SkyvernFillResult containing filled fields and actions.
        """
        if self._eye is None or self._llm is None:
            await self.initialize()

        context = context or {}

        logger.info(
            "Skyvern form filling started",
            fields_to_fill=len(profile_data),
        )

        field_analysis = await self._analyze_form_fields(
            form_screenshot_ref,
            context,
        )

        fields = field_analysis.get("fields", {})
        if not fields:
            return SkyvernFillResult(
                success=False,
                error="No form fields detected in screenshot",
                filled_fields=[],
                actions=[],
                field_analysis=field_analysis,
            )

        field_mapping = await self._map_fields_to_data(fields, profile_data, context)

        actions: list[dict[str, Any]] = []
        filled_fields: list[str] = []
        for field_name, value in field_mapping.items():
            if value is None:
                continue
            field = fields.get(field_name)
            if not field:
                continue

            actions.append(
                {
                    "type": "click",
                    "x": field["center_x"],
                    "y": field["center_y"],
                    "confidence": field.get("confidence", 1.0),
                },
            )
            actions.append({"type": "type", "text": str(value), "field_name": field_name})
            filled_fields.append(field_name)

        return SkyvernFillResult(
            success=True,
            filled_fields=filled_fields,
            actions=actions,
            field_analysis=field_analysis,
        )

    async def _analyze_form_fields(
        self,
        screenshot_ref: str,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Analyze screenshot to detect form fields.

        Args:
            screenshot_ref: Screenshot reference to analyze.
            context: Additional context for analysis.

        Returns:
            Dict with detected fields and raw analysis.
        """
        _ = context
        screenshot = self._eye.screenshot_service.get_screenshot(screenshot_ref)
        if screenshot is None:
            return {"fields": {}}

        analysis = await self._eye.vlm.analyze(screenshot)

        fields: dict[str, Any] = {}
        for element in analysis.get("elements", []):
            element_type = element.get("type")
            if element_type not in {"input", "textarea", "select"}:
                continue

            confidence = float(element.get("confidence", 1.0))
            if confidence < self.confidence_threshold:
                continue

            location = element.get("location") or {}
            field_name = self._infer_field_name(element)

            fields[field_name] = {
                "type": element_type,
                "input_type": (element.get("attributes") or {}).get("type", "text"),
                "label": element.get("label") or element.get("text") or field_name,
                "center_x": int(location.get("x", 0) + location.get("width", 0) / 2),
                "center_y": int(location.get("y", 0) + location.get("height", 0) / 2),
                "confidence": confidence,
                "bbox": {
                    "x": int(location.get("x", 0)),
                    "y": int(location.get("y", 0)),
                    "width": int(location.get("width", 0)),
                    "height": int(location.get("height", 0)),
                },
            }

        return {"fields": fields, "raw": analysis}

    async def _map_fields_to_data(
        self,
        fields: dict[str, Any],
        profile_data: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Map profile data to detected fields using LLM."""
        prompt = (
            "Map the following profile data to form fields.\n\n"
            f"Form fields detected:\n{list(fields.keys())}\n\n"
            f"Profile data available:\n{list(profile_data.keys())}\n\n"
            f"Context: {context.get('form_type', 'job application')}\n\n"
            "Return a JSON mapping of field_name -> profile_key.\n"
            "Only map fields where there's a clear match.\n\n"
            'Example output: {"first_name": "name", "email_address": "email"}\n'
        )

        try:
            response = await self._llm.generate(
                [Message(role="user", content=prompt)],
                role=ModelRole.BRAIN,
                temperature=0.2,
                max_tokens=800,
            )
            mapping = json.loads(self._extract_json(response.content))
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to map fields with LLM", error=str(exc))
            mapping = {}

        if not mapping:
            return self._heuristic_mapping(fields, profile_data)

        result: dict[str, Any] = {}
        for field_name, profile_key in mapping.items():
            if profile_key in profile_data:
                result[field_name] = profile_data[profile_key]
        return result

    def _heuristic_mapping(
        self,
        fields: dict[str, Any],
        profile_data: dict[str, Any],
    ) -> dict[str, Any]:
        """Fallback heuristic mapping based on key similarity."""
        result: dict[str, Any] = {}
        for field_name in fields:
            field_lower = field_name.lower()
            best_key = None
            best_score = 0
            for key in profile_data:
                key_lower = key.lower()
                if key_lower in field_lower or field_lower in key_lower:
                    score = len(set(key_lower) & set(field_lower))
                    if score > best_score:
                        best_score = score
                        best_key = key
            if best_key:
                result[field_name] = profile_data[best_key]
        return result

    def _infer_field_name(self, element: dict[str, Any]) -> str:
        """Infer field name from element attributes."""
        attributes = element.get("attributes") or {}
        for attr in ("name", "id", "placeholder", "aria-label"):
            value = attributes.get(attr)
            if value:
                return str(value).strip().lower().replace(" ", "_")

        label = element.get("label") or element.get("text")
        if label:
            return str(label).strip().lower().replace(" ", "_")

        location = element.get("location") or {}
        return f"field_{location.get('x', 0)}_{location.get('y', 0)}"

    @staticmethod
    def _extract_json(content: str) -> str:
        json_start = content.find("{")
        json_end = content.rfind("}")
        if json_start == -1 or json_end == -1 or json_end <= json_start:
            return "{}"
        return content[json_start : json_end + 1]


_skyvern_filler: SkyvernFormFiller | None = None


async def get_skyvern_filler() -> SkyvernFormFiller:
    """Get Skyvern form filler singleton.

    Returns:
        SkyvernFormFiller instance.
    """
    global _skyvern_filler  # noqa: PLW0603
    if _skyvern_filler is None:
        _skyvern_filler = SkyvernFormFiller()
        await _skyvern_filler.initialize()
    return _skyvern_filler
