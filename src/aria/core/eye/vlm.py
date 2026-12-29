"""Vision-language model analyzer for Eye."""

from __future__ import annotations

import asyncio
import json
from typing import TYPE_CHECKING, Any

from aria.config import get_settings
from aria.core.llm import Message, ModelRole, get_llm_client
from aria.utils.logging import get_logger

if TYPE_CHECKING:
    from aria.core.eye.screenshot import Screenshot
    from aria.core.llm.base import LLMClient
else:
    from aria.core.eye.screenshot import Screenshot  # noqa: TC001

logger = get_logger(__name__)

ANALYZE_SYSTEM_PROMPT = """You are the vision component of ARIA, an AI assistant.
Your job is to analyze screenshots and understand what is visible on the screen.

For each screenshot, identify:
1. Page type (login, form, list, article, dashboard, etc.)
2. Key UI elements (buttons, inputs, links, text)
3. Current state (loading, error, success, etc.)
4. Any blockers (CAPTCHA, popup, login required)

Output format (JSON):
{
    "page_type": "form",
    "title": "Job Application",
    "elements": [
        {
            "type": "input",
            "label": "First Name",
            "value": "",
            "location": {"x": 100, "y": 200, "width": 200, "height": 30},
            "required": true
        },
        {
            "type": "button",
            "text": "Submit",
            "location": {"x": 150, "y": 400, "width": 100, "height": 40},
            "state": "enabled"
        }
    ],
    "state": "ready",
    "blockers": [],
    "observations": ["Form has 5 required fields", "Submit button is enabled"]
}

For blockers, identify:
- captcha: CAPTCHA challenge visible
- login: Login/authentication required
- error: Error message displayed
- popup: Modal/popup blocking interaction
"""

ELEMENT_LOCATE_PROMPT = """Find the element described below in this screenshot.

Element to find: {description}

Return the element's location as JSON:
{
    "found": true,
    "element": {
        "type": "button",
        "text": "Submit",
        "location": {"x": 150, "y": 400, "width": 100, "height": 40},
        "confidence": 0.95
    }
}

If not found:
{
    "found": false,
    "reason": "Element not visible on screen"
}
"""


class VLMAnalyzer:
    """Vision-language analyzer for understanding screenshots."""

    def __init__(self) -> None:
        """Initialize VLM analyzer with LLM client."""
        self.llm: LLMClient = get_llm_client()
        self._settings = get_settings().eye.vlm

    def _get_ocr_model(self, language: str) -> str | None:
        """Return OCR model override for target language when configured."""
        normalized = language.strip().lower()
        if not normalized.startswith(("fa", "ar")):
            return None

        ocr_config = self._settings.ocr_persian
        if ocr_config is None:
            return None

        model = ocr_config.model.strip()
        return model or None

    async def analyze(
        self,
        screenshot: Screenshot,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Analyze a screenshot and return a structured dict.

        Args:
            screenshot: Screenshot to analyze
            context: Optional context (goal, current_step) for better analysis

        """
        # Build context-aware prompt
        user_content = "Analyze this screenshot and describe what you see."
        if context:
            goal = context.get("goal")
            step = context.get("current_step")
            if goal:
                user_content += f"\nContext: The user's goal is '{goal}'."
            if step:
                user_content += f"\nCurrent step: {step}"

        messages = [
            Message(role="system", content=ANALYZE_SYSTEM_PROMPT),
            Message(
                role="user",
                content=user_content,
                images=[screenshot.base64],
            ),
        ]

        try:
            response = await self.llm.generate(
                messages,
                role=ModelRole.EYE,
                temperature=self._settings.temperature,
                max_tokens=self._settings.max_tokens,
                format="json",
                think=False,
            )
            if response.finish_reason == "length":
                raise ValueError("Truncated VLM analysis")
            analysis = validate_analysis(_parse_json_response(response.content))
        except asyncio.CancelledError:
            raise
        except Exception as primary_err:  # noqa: BLE001
            # VLM Fallback: try fallback model if primary fails
            logger.warning("Primary VLM failed, trying fallback", error=str(primary_err))
            try:
                fallback = get_settings().eye.vlm.fallback
                fallback_model = fallback.model if fallback is not None else None
                if fallback_model and fallback_model != self._settings.model:
                    response = await self.llm.generate(
                        messages,
                        role=ModelRole.EYE,
                        model=fallback_model,
                        temperature=self._settings.temperature,
                        max_tokens=self._settings.max_tokens,
                        format="json",
                        think=False,
                    )
                    if response.finish_reason == "length":
                        raise ValueError("Truncated fallback VLM analysis")
                    analysis = validate_analysis(_parse_json_response(response.content))
                else:
                    raise
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("VLM fallback also failed")
                return {
                    "page_type": "unknown",
                    "elements": [],
                    "state": "error",
                    "blockers": [{"type": "error", "description": "VLM analysis unavailable or invalid"}],
                    "error": "vlm_analysis_invalid",
                }

        logger.debug(
            "VLM analysis complete",
            page_type=analysis.get("page_type"),
            elements_count=len(analysis.get("elements", [])),
        )
        return analysis

    async def extract_text(self, screenshot: Screenshot, language: str = "fa") -> str:
        """Extract visible text from screenshot using OCR.

        Args:
            screenshot: Screenshot to extract text from
            language: Target language ('fa' for Persian, 'en' for English)

        Returns:
            Extracted text as a single string

        """
        ocr_prompt = (
            f"Extract ALL visible text from this screenshot. Language: {language}. "
            "Return ONLY the extracted text, no JSON or formatting. "
            "Preserve reading order (top-to-bottom; left-to-right or right-to-left "
            "for Persian/Arabic)."
        )

        messages = [
            Message(
                role="system",
                content="You are an OCR system. Extract text from images accurately.",
            ),
            Message(role="user", content=ocr_prompt, images=[screenshot.base64]),
        ]

        ocr_model = self._get_ocr_model(language)
        generate_kwargs: dict[str, Any] = {
            "role": ModelRole.EYE,
            "temperature": 0.1,
            "max_tokens": 2000,
            "think": False,
        }
        if ocr_model:
            generate_kwargs["model"] = ocr_model

        try:
            response = await self.llm.generate(messages, **generate_kwargs)
            if response.finish_reason == "length":
                raise ValueError("Truncated OCR output")
            return str(response.content).strip()
        except asyncio.CancelledError:
            raise
        except Exception:
            if ocr_model:
                logger.warning("OCR model failed, retrying with primary eye model", model=ocr_model)
                try:
                    response = await self.llm.generate(
                        messages,
                        role=ModelRole.EYE,
                        temperature=0.1,
                        max_tokens=2000,
                        think=False,
                    )
                    if response.finish_reason == "length":
                        raise ValueError("Truncated fallback OCR output")
                    return str(response.content).strip()
                except asyncio.CancelledError:
                    raise
                except Exception:
                    logger.exception("OCR extraction failed")
                    return ""

            logger.exception("OCR extraction failed")
            return ""

    async def locate_element(
        self,
        screenshot: Screenshot,
        description: str,
    ) -> dict[str, Any] | None:
        """Locate a specific element by natural language description."""
        messages = [
            Message(role="system", content=ANALYZE_SYSTEM_PROMPT),
            Message(
                role="user",
                content=ELEMENT_LOCATE_PROMPT.replace("{description}", description),
                images=[screenshot.base64],
            ),
        ]

        try:
            response = await self.llm.generate(
                messages,
                role=ModelRole.EYE,
                temperature=self._settings.temperature,
                max_tokens=self._settings.max_tokens,
                format="json",
                think=False,
            )
            if response.finish_reason == "length":
                return None
            data = _parse_json_response(response.content)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.warning("VLM element location failed", error_type=type(exc).__name__)
            return None

        if data.get("found") is not True:
            return None

        element = data.get("element")
        if isinstance(element, dict):
            return element
        return None


def validate_analysis(analysis: Any) -> dict[str, Any]:
    """Fail closed if an untrusted VLM response lacks required observation fields."""
    if not isinstance(analysis, dict):
        raise ValueError("Invalid VLM analysis object")
    if not isinstance(analysis.get("state"), str) or analysis["state"] not in {"ready", "loading", "error", "blocked"}:
        raise ValueError("Invalid VLM observation state")
    if not isinstance(analysis.get("page_type"), str) or not analysis["page_type"].strip():
        raise ValueError("Missing VLM page type")
    elements = analysis.get("elements")
    blockers = analysis.get("blockers")
    if not isinstance(elements, list) or not all(isinstance(item, dict) for item in elements):
        raise ValueError("Invalid VLM elements")
    if not isinstance(blockers, list) or not all(isinstance(item, (str, dict)) for item in blockers):
        raise ValueError("Invalid VLM blockers")
    for item in elements:
        for field in ("type", "id", "text", "label", "state"):
            if item.get(field) is not None and not isinstance(item[field], str):
                raise ValueError("Invalid VLM element field")
        if item.get("value") is not None and not isinstance(item["value"], (str, int, float, bool)):
            raise ValueError("Invalid VLM element value")
        if "attributes" in item and not isinstance(item["attributes"], dict):
            raise ValueError("Invalid VLM element attributes")
    for blocker in blockers:
        if isinstance(blocker, dict) and any(
            key in blocker and not isinstance(blocker[key], str) for key in ("type", "description")
        ):
            raise ValueError("Invalid VLM blocker field")
    if analysis.get("title") is not None and not isinstance(analysis["title"], str):
        raise ValueError("Invalid VLM title")
    if not blockers and analysis["state"] in {"blocked", "error"}:
        analysis = {**analysis, "blockers": [{"type": "error", "description": "VLM reported blocked or error state"}]}
    return analysis


def _parse_json_response(content: str) -> dict[str, Any]:
    json_start = content.find("{")
    json_end = content.rfind("}")
    if json_start == -1 or json_end == -1 or json_end <= json_start:
        return {"raw": content}

    snippet = content[json_start : json_end + 1]
    try:
        parsed = json.loads(snippet)
    except json.JSONDecodeError:
        return {"raw": content}
    if isinstance(parsed, dict):
        return parsed
    return {"raw": content}


_vlm_analyzer: VLMAnalyzer | None = None


def get_vlm_analyzer() -> VLMAnalyzer:
    """Return singleton VLMAnalyzer instance."""
    global _vlm_analyzer  # noqa: PLW0603
    if _vlm_analyzer is None:
        _vlm_analyzer = VLMAnalyzer()
    return _vlm_analyzer
