"""Task Router for ARIA domain-level routing with ETAC context."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel

from aria.core.router.capability_registry import get_capability_registry
from aria.routing import Intent, IntentBuilder, IntentType, UIKnowledge, get_router
from aria.utils.logging import get_logger

logger = get_logger(__name__)

# Tool verbs and intents that imply automation (not respond-only)
_TOOL_VERBS = frozenset({
    "open", "click", "fill", "type", "navigate", "extract", "run", "execute",
    "باز کن", "کلیک", "پر کن", "تایپ", "برو", "استخراج", "اجرا",
})
# File/app/site intents
_ACTION_INTENTS = frozenset({
    "file", "folder", "app", "site", "url", "browser", "excel", "word",
    "فایل", "پوشه", "برنامه", "وبسایت", "مرورگر",
})


def is_respond_only(goal: str) -> bool:
    """Cheap deterministic detector: short prompt, no tool verbs, no file/app/site intents."""
    text = (goal or "").strip()
    if len(text) > 200:
        return False
    lower = text.lower()
    if any(verb in lower for verb in _TOOL_VERBS):
        return False
    if any(intent in lower for intent in _ACTION_INTENTS):
        return False
    return True


class Domain(str, Enum):
    """Supported domain targets for task routing."""

    JOB_APPLY = "job_apply"
    CURSOR = "cursor"
    DESKTOP = "desktop"
    GENERIC = "generic"


class TaskRoutingResult(BaseModel):
    """Detailed routing result for a task description."""

    domain: Domain
    intent_type: IntentType
    reason: str
    etac_tool: str | None = None
    etac_capability: str | None = None
    etac_success: bool = False


class TaskRouter:
    """Route free-form tasks to domain plugins and ETAC intent classes."""

    def __init__(self) -> None:
        """Initialize keyword heuristics and ETAC router dependency."""
        self._etac_router = get_router()
        self._registry = get_capability_registry()
        self._domain_keywords: dict[Domain, list[str]] = self._build_domain_keywords()

    def _build_domain_keywords(self) -> dict[Domain, list[str]]:
        """Build keywords from registry (config) + built-in fallbacks."""
        base: dict[Domain, list[str]] = {
            Domain.JOB_APPLY: [
                "job", "apply", "resume", "cv", "linkedin", "indeed", "cover letter",
                "jobvision", "جاب ویژن", "کاریابی", "استخدام", "اپلای", "رزومه", "کاور لتر",
            ],
            Domain.CURSOR: [
                "code", "refactor", "editor", "terminal", "debug", "cursor", "test", "commit",
                "کد", "برنامه نویسی", "گیت", "کامیت", "دیباگ", "ترمینال",
            ],
            Domain.DESKTOP: [
                "excel", "spreadsheet", "desktop", "window", "file", "folder", "outlook", "word",
                "ویندوز", "اکسل", "ورد", "اوتلوک", "پنجره", "فایل", "پوشه", "کلیک",
            ],
        }
        for domain_key, entry in self._registry.items():
            if not isinstance(entry, dict) or not (kw := entry.get("keywords")):
                continue
            kw_list = list(kw) if isinstance(kw, list) else []
            try:
                d = Domain(domain_key)
                base[d] = kw_list or base.get(d, [])
            except ValueError:
                pass  # Skip registry domains not in Domain enum
        return base

    _INTENT_KEYWORDS: list[tuple[IntentType, list[str]]] = [
        (IntentType.GENERATE, ["generate", "write", "create", "draft", "بساز", "بنویس", "ایجاد"]),
        (IntentType.NAVIGATE, ["open", "go to", "navigate", "باز کن", "برو", "رفتن"]),
        (IntentType.INPUT, ["fill", "type", "enter", "update", "پر کن", "تایپ", "وارد کن", "به‌روزرسانی"]),
        (IntentType.INTERACT, ["click", "submit", "run", "کلیک", "اجرا", "ارسال"]),
        (IntentType.EXTRACT, ["extract", "read", "parse", "استخراج", "بخوان", "تحلیل"]),
        (IntentType.VERIFY, ["verify", "check", "validate", "بررسی", "اعتبارسنجی", "چک"]),
        (IntentType.WAIT, ["wait", "pause", "صبر", "مکث"]),
        (IntentType.OBSERVE, ["observe", "look", "inspect", "مشاهده", "نگاه", "بازرسی"]),
    ]

    async def route(
        self,
        task_description: str,
        context: dict[str, Any] | None = None,
    ) -> TaskRoutingResult:
        """Return full routing decision with ETAC metadata."""
        domain, reason = self._detect_domain(task_description)
        intent_type = self._detect_intent_type(task_description)
        intent = self._build_intent(task_description, domain, intent_type, context or {})

        etac_tool = None
        etac_capability = None
        etac_success = False

        try:
            decision = await self._etac_router.route(intent)
            etac_success = decision.success
            etac_tool = decision.selected_tool.value if decision.selected_tool else None
            etac_capability = (
                decision.selected_capability.capability_id
                if decision.selected_capability
                else None
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("ETAC routing failed during task routing", error=str(exc))

        result = TaskRoutingResult(
            domain=domain,
            intent_type=intent_type,
            reason=reason,
            etac_tool=etac_tool,
            etac_capability=etac_capability,
            etac_success=etac_success,
        )
        logger.info(
            "Task routed",
            domain=result.domain.value,
            intent_type=result.intent_type.value,
            etac_tool=result.etac_tool,
            etac_capability=result.etac_capability,
        )
        return result

    async def route_task(
        self,
        task_description: str,
        context: dict[str, Any] | None = None,
    ) -> Domain:
        """Return only domain for compatibility with simple callers."""
        result = await self.route(task_description, context=context)
        return result.domain

    def get_plugin_for_domain(self, domain: Domain) -> type[Any] | None:
        """Return plugin class for one domain."""
        from aria.plugins.cursor import CursorPlugin  # noqa: PLC0415
        from aria.plugins.desktop import DesktopPlugin  # noqa: PLC0415
        from aria.plugins.job_apply import JobApplyPlugin  # noqa: PLC0415

        plugins: dict[Domain, type[Any]] = {
            Domain.JOB_APPLY: JobApplyPlugin,
            Domain.CURSOR: CursorPlugin,
            Domain.DESKTOP: DesktopPlugin,
        }
        return plugins.get(domain)

    def _detect_domain(self, task_description: str) -> tuple[Domain, str]:
        # 1. Cheap respond_only detector: short, no tool verbs, no file/app/site intents
        if is_respond_only(task_description):
            return Domain.GENERIC, "respond_only"
        text = task_description.lower()
        # 2. Keyword match from registry-backed keywords
        for domain, keywords in self._domain_keywords.items():
            for keyword in keywords:
                if keyword in text:
                    return domain, f"keyword:{keyword}"
        return Domain.GENERIC, "fallback:generic"

    def _detect_intent_type(self, task_description: str) -> IntentType:
        text = task_description.lower()
        for intent_type, keywords in self._INTENT_KEYWORDS:
            if any(keyword in text for keyword in keywords):
                return intent_type
        return IntentType.OBSERVE

    @staticmethod
    def _build_intent(  # noqa: PLR0911
        task_description: str,
        domain: Domain,
        intent_type: IntentType,
        context: dict[str, Any],
    ) -> Intent:
        goal = task_description.strip() or f"route task for {domain.value}"
        common_kwargs = {
            "trace_id": context.get("trace_id"),
            "step_id": context.get("step_id"),
            "page_context": context.get("page_context"),
        }
        if intent_type == IntentType.GENERATE:
            return IntentBuilder.generate(
                goal=goal,
                domain=domain.value,
                generation_prompt=goal,
                **common_kwargs,
            )
        if intent_type == IntentType.INPUT:
            return IntentBuilder.input(
                goal=goal,
                domain=domain.value,
                data=context.get("data") if isinstance(context.get("data"), dict) else {},
                **common_kwargs,
            )
        if intent_type == IntentType.INTERACT:
            return IntentBuilder.interact(
                goal=goal,
                domain=domain.value,
                target_uiref_id=context.get("target_uiref_id"),
                target_description=context.get("target_description"),
                **common_kwargs,
            )
        if intent_type == IntentType.NAVIGATE:
            return Intent(
                intent_type=IntentType.NAVIGATE,
                goal=goal,
                required_effect="navigation_completed",
                domain=domain.value,
                ui_knowledge=UIKnowledge.UNKNOWN,
                **common_kwargs,
            )
        if intent_type == IntentType.VERIFY:
            return Intent(
                intent_type=IntentType.VERIFY,
                goal=goal,
                required_effect="verification_completed",
                domain=domain.value,
                ui_knowledge=UIKnowledge.PARTIAL,
                **common_kwargs,
            )
        if intent_type == IntentType.EXTRACT:
            return Intent(
                intent_type=IntentType.EXTRACT,
                goal=goal,
                required_effect="extraction_completed",
                domain=domain.value,
                ui_knowledge=UIKnowledge.PARTIAL,
                **common_kwargs,
            )
        if intent_type == IntentType.WAIT:
            return Intent(
                intent_type=IntentType.WAIT,
                goal=goal,
                required_effect="wait_completed",
                domain=domain.value,
                ui_knowledge=UIKnowledge.UNKNOWN,
                **common_kwargs,
            )
        return IntentBuilder.observe(goal=goal, domain=domain.value, **common_kwargs)


_router: TaskRouter | None = None


def get_task_router() -> TaskRouter:
    """Return singleton task router."""
    global _router  # noqa: PLW0603
    if _router is None:
        _router = TaskRouter()
    return _router
