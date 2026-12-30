"""Form filling helper using Eye observations."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from aria.config import get_settings
from aria.core.eye import get_eye
from aria.core.hand.capability import CapabilityResult
from aria.core.task_scope import current_task_scope
from aria.utils.logging import get_logger

if TYPE_CHECKING:
    from aria.core.eye import Observation

try:
    from vendor.skyvern.aria_extensions import (
        SkyvernFillResult,
        get_skyvern_filler,
    )

    SKYVERN_AVAILABLE = True
except ImportError:
    SKYVERN_AVAILABLE = False

logger = get_logger(__name__)


class FormFiller:
    """Intelligent form filler using Eye observations."""

    def __init__(self, browser_adapter: Any) -> None:  # noqa: ANN401
        """Initialize form filler with browser adapter."""
        self._runtime_scope = current_task_scope()
        self.browser = browser_adapter
        self._eye = None
        settings = get_settings()
        self._skyvern_settings = settings.vendor.skyvern
        self._use_skyvern = (
            SKYVERN_AVAILABLE
            and settings.vendor.skyvern.enabled
            and settings.job_apply.form_filling.use_skyvern
        )
        self._skyvern_filler = None

    def _scoped_failure(self) -> CapabilityResult | None:
        # Batch/vision fallback can click coordinates and disclose profile
        # values to a model. It has no exact single-action approval contract.
        if self._runtime_scope is not None or current_task_scope() is not None:
            return CapabilityResult.fail(
                "Scoped form filling requires individually reviewed actions",
                data={"safety_decision": "require_human", "error_code": "HAND_SIDE_EFFECT_REQUIRES_HITL"},
            )
        return None

    async def fill_form(
        self,
        form_data: dict[str, Any],
        context: dict | None = None,
    ) -> CapabilityResult:
        """Fill form using Eye observations."""
        blocked = self._scoped_failure()
        if blocked is not None:
            return blocked
        if self._eye is None:
            self._eye = await get_eye()
        page = getattr(self.browser, "page", None)
        if page is not None and hasattr(self._eye, "set_browser_page"):
            self._eye.set_browser_page(page)

        context = context or {}
        observation = await self._eye.observe(
            domain=context.get("domain", "job_apply"),
            source="browser",
        )

        form_fields = self._extract_form_fields(observation)
        field_mapping = self._map_data_to_fields(form_data, form_fields)

        filled_fields: list[str] = []
        errors: list[str] = []

        for field_name, (field_hint, value) in field_mapping.items():
            try:
                hint = str(field_hint or field_name).strip()
                result = await self.fill_with_vision(hint, str(value))
                if result.success:
                    filled_fields.append(field_name)
                else:
                    errors.append(result.error or f"{field_name}: vision lookup failed")
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{field_name}: {exc}")
                logger.warning("Failed to fill field", field=field_name, error=str(exc))

        if errors and self._should_use_skyvern(context):
            logger.info("DOM-based fill failed, attempting Skyvern fallback")
            return await self._fill_with_skyvern(
                observation.screenshot_ref,
                form_data,
                context,
            )

        if errors and not filled_fields:
            return CapabilityResult.fail("; ".join(errors))
        if errors:
            return CapabilityResult(
                success=True,
                data={"filled": filled_fields, "errors": errors, "method": "dom"},
            )

        return CapabilityResult.ok(
            {"filled": filled_fields, "total": len(field_mapping), "method": "dom"},
        )

    async def fill_from_profile(
        self,
        profile: Any,  # noqa: ANN401
        context: dict | None = None,
    ) -> CapabilityResult:
        """Fill form using a UserProfile or AIHawk-style profile dict."""
        blocked = self._scoped_failure()
        if blocked is not None:
            return blocked
        context = context or {}
        normalized = self._normalize_profile_data(profile)
        return await self.fill_form(normalized, context)

    def _extract_form_fields(self, observation: Observation) -> list[dict[str, Any]]:
        """Extract form fields from observation."""
        fields: list[dict[str, Any]] = [
            {
                "type": element.type.value,
                "label": element.text or "",
                "location": element.location,
                "attributes": element.attributes,
            }
            for element in observation.elements
            if element.type.value in {"input", "select", "checkbox", "radio"}
        ]

        if observation.vlm_analysis:
            for elem in observation.vlm_analysis.get("elements", []):
                if (
                    elem.get("type") in {"input", "select", "checkbox", "radio"}
                    and not any(f["label"] == elem.get("label") for f in fields)
                ):
                    fields.append(elem)
        return fields

    def _map_data_to_fields(
        self,
        data: dict[str, Any],
        fields: list[dict[str, Any]],
    ) -> dict[str, tuple[str | None, Any]]:
        """Map form data to field hints (vision-first; avoids DOM selectors)."""
        mapping: dict[str, tuple[str | None, Any]] = {}

        for data_key, value in data.items():
            best_match = None
            best_score = 0

            # Use rapidfuzz for better matching if available, else basic substring
            data_key_lower = data_key.lower()
            try:
                from rapidfuzz import fuzz  # noqa: PLC0415

                for field in fields:
                    label = str(field.get("label", "")).lower()
                    score = fuzz.token_sort_ratio(data_key_lower, label)
                    if score > best_score and score >= 50:
                        best_score = score
                        best_match = field
            except ImportError:
                for field in fields:
                    label = str(field.get("label", "")).lower()
                    if data_key_lower in label or label in data_key_lower:
                        score = len(data_key_lower) + len(label)
                        if score > best_score:
                            best_score = score
                            best_match = field

            if best_match:
                label = str(best_match.get("label") or "").strip() or None
                mapping[data_key] = (label, value)
            else:
                mapping[data_key] = (None, value)

        return mapping

    async def fill_with_vision(self, field_description: str, value: str) -> CapabilityResult:
        """Fill form field using vision-based element location."""
        blocked = self._scoped_failure()
        if blocked is not None:
            return blocked
        if self._eye is None:
            self._eye = await get_eye()

        locate_element = getattr(self._eye, "locate_element", None)
        if callable(locate_element):
            element = await locate_element(field_description)
        else:
            element = None
        if element and element.location and self.browser.page:
            x, y = element.location.center
            await self.browser.page.mouse.click(x, y)
            await self.browser.page.keyboard.type(value)
            return CapabilityResult.ok(
                {"filled_by_vision": field_description, "location": (x, y)},
            )

        page = getattr(self.browser, "page", None)
        if page is not None and hasattr(page, "fill"):
            normalized = self._normalize_field_key(field_description)
            selectors = [
                f'[aria-label="{field_description}"]',
                f'input[placeholder*="{field_description}" i]',
                f'textarea[placeholder*="{field_description}" i]',
            ]
            if normalized:
                selectors.extend(
                    [
                        f'input[name="{normalized}"]',
                        f'input[id="{normalized}"]',
                        f'textarea[name="{normalized}"]',
                        f'textarea[id="{normalized}"]',
                    ],
                )
            last_error = ""
            for selector in selectors:
                try:
                    await page.fill(selector, value)
                    return CapabilityResult.ok(
                        {"filled_by_dom": field_description, "selector": selector},
                    )
                except Exception as exc:  # noqa: BLE001
                    last_error = str(exc)
            if last_error:
                logger.debug("DOM fill fallback exhausted", field=field_description, error=last_error)

        return CapabilityResult.fail(f"Could not locate field: {field_description}")

    @staticmethod
    def _normalize_field_key(field_description: str) -> str:
        return "_".join(part for part in str(field_description or "").strip().lower().split() if part)

    def _should_use_skyvern(self, context: dict[str, Any]) -> bool:
        if not self._use_skyvern:
            return False
        if not context.get("allow_vision_fallback", True):
            return False
        return True

    def _normalize_profile_data(self, profile: Any) -> dict[str, Any]:  # noqa: ANN401
        if profile is None:
            return {}

        if hasattr(profile, "to_dict_for_llm"):
            return profile.to_dict_for_llm()

        if isinstance(profile, dict):
            data = dict(profile)
            if "personal_information" in data:
                info = data.get("personal_information", {})
                mapped = {
                    "First name": info.get("name") or "",
                    "Last name": info.get("surname") or "",
                    "Email": info.get("email") or "",
                    "Phone": info.get("phone") or "",
                    "LinkedIn": info.get("linkedin") or "",
                    "GitHub": info.get("github") or "",
                    "Website": info.get("website") or "",
                    "City": info.get("city") or "",
                    "Country": info.get("country") or "",
                }
                skills = data.get("skills") or []
                if skills:
                    mapped["Skills"] = ", ".join(str(skill) for skill in skills)
                return {key: value for key, value in mapped.items() if value}
            return data

        return {}

    async def _fill_with_skyvern(
        self,
        screenshot_ref: str | None,
        profile_data: dict[str, Any],
        context: dict[str, Any],
    ) -> CapabilityResult:
        blocked = self._scoped_failure()
        if blocked is not None:
            return blocked
        if not self._use_skyvern:
            return CapabilityResult.fail("Skyvern integration not enabled")

        if self._skyvern_filler is None:
            self._skyvern_filler = await get_skyvern_filler()

        if not screenshot_ref:
            return CapabilityResult.fail("No screenshot available for Skyvern fallback")

        result: SkyvernFillResult = await self._skyvern_filler.fill_form(
            form_screenshot_ref=screenshot_ref,
            profile_data=profile_data,
            context=context,
        )

        if not result.success:
            return CapabilityResult.fail(result.error or "Skyvern fill failed")

        if self.browser.page is None:
            return CapabilityResult.fail("Browser page not available for Skyvern actions")

        for action in result.actions:
            if action.get("type") == "click":
                await self.browser.page.mouse.click(action["x"], action["y"])
            elif action.get("type") == "type":
                await self.browser.page.keyboard.type(action.get("text", ""))

        return CapabilityResult.ok(
            {
                "filled": result.filled_fields,
                "method": "skyvern",
                "actions": len(result.actions),
            },
        )
