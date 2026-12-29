"""Observer node for ARIA Brain."""

from __future__ import annotations

import asyncio
import json
import os
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from aria.core.brain.observation_sanitizer import ObservationSanitizer
from aria.core.brain.state import AgentState, HITLRequest, TaskClass, TaskStatus
from aria.core.eye import Observation, get_eye
from aria.models.events import EventType
from aria.utils.events import EventEmitter
from aria.utils.logging import get_logger

logger = get_logger(__name__)


def _resolve_observer_timeout_seconds() -> float:
    raw = str(os.getenv("ARIA_OBSERVER_TIMEOUT_SECONDS", "")).strip()
    default = 45.0
    minimum = 10.0
    if not raw:
        return default
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return default
    if value < minimum:
        return minimum
    return value


_OBSERVER_TIMEOUT_SECONDS = _resolve_observer_timeout_seconds()
_VISION_BACKEND_DEGRADED_HINTS = (
    "ollama circuit breaker open",
    "status code: 500",
    "primary vlm failed",
    "vlm fallback also failed",
    "model unavailable",
    "connection refused",
)


class ObserverNode:
    """Collect observations from Eye and update state."""

    def __init__(self) -> None:
        self._sanitizer = ObservationSanitizer()

    async def __call__(self, state: AgentState) -> dict:
        """Collect observation from Eye and update state."""
        logger.debug("Getting observation", session_id=state["session_id"])

        try:
            eye = await get_eye()
            preferred_source = self._resolve_preferred_source(state, eye)
            if preferred_source == "browser" and not self._has_browser_page(eye):
                observation_dict = await self._build_fast_fallback_observation(
                    eye=eye,
                    preferred_source=preferred_source,
                    reason="browser_page_not_ready",
                )
                sanitized = self._sanitizer.sanitize(observation_dict)
                observation_message = {
                    "role": "system",
                    "content": json.dumps(sanitized.observation),
                }
                return {
                    "current_observation": sanitized.observation,
                    "observations_history": [observation_message],
                    "task_status": state["task_status"],
                    "error": None,
                    "last_update": datetime.now(UTC),
                }
            if self._should_use_fast_fallback(state):
                fallback_reason = self._fast_fallback_reason(state)
                observation_dict = await self._build_fast_fallback_observation(
                    eye=eye,
                    preferred_source=preferred_source,
                    reason=fallback_reason,
                )
                sanitized = self._sanitizer.sanitize(observation_dict)
                observation_message = {
                    "role": "system",
                    "content": json.dumps(sanitized.observation),
                }
                return {
                    "current_observation": sanitized.observation,
                    "observations_history": [observation_message],
                    "task_status": state["task_status"],
                    "error": None,
                    "last_update": datetime.now(UTC),
                }
            observe_timeout = self._observe_timeout_seconds(state)
            try:
                observation = await asyncio.wait_for(
                    eye.observe(
                        domain=state["domain"],
                        context={
                            "goal": state["goal"],
                            "current_step": state["plan"].current_step if state["plan"] else None,
                        },
                        source=preferred_source,
                    ),
                    timeout=observe_timeout,
                )
            except asyncio.TimeoutError as exc:
                msg = f"observation_timeout:{observe_timeout:.1f}s"
                raise RuntimeError(msg) from exc

            await self._emit_event(
                EventType.EYE_PERCEPTION_COMPLETED,
                {
                    "page_type": observation.page_type,
                    "source": observation.source,
                    "elements_found": len(observation.elements),
                    "screenshot_ref": observation.screenshot_ref,
                },
            )

            observation_dict = {
                "source": observation.source,
                "page_type": observation.page_type,
                "state": observation.state.value,
                "timestamp": datetime.now(UTC).isoformat(),
                "screenshot_ref": observation.screenshot_ref,
                "page_title": observation.page_title,
                "page_url": observation.page_url,
                "elements": [element.model_dump() for element in observation.elements],
                "blockers": [blocker.model_dump() for blocker in observation.blockers],
                "has_captcha": observation.has_captcha,
                "requires_login": observation.requires_login,
                "text_content": (
                    observation.text_content[:1000] if observation.text_content else None
                ),
            }
            if str(observation_dict.get("state") or "").strip().lower() == "error":
                observation_dict = await self._enrich_degraded_observation(
                    eye=eye,
                    observation=observation_dict,
                    preferred_source=preferred_source,
                )
            sanitized = self._sanitizer.sanitize(observation_dict)
            observation_dict = sanitized.observation

            hitl_request = self._check_hitl_needed(observation, goal=state.get("goal", ""))
            automation_mode = bool(state.get("automation_mode", False))
            task_status = state["task_status"]
            if hitl_request and not automation_mode:
                task_status = TaskStatus.WAITING_HUMAN

            observation_message = {
                "role": "system",
                "content": json.dumps(observation_dict),
            }

            return {
                "current_observation": observation_dict,
                "observations_history": [observation_message],
                "hitl_request": hitl_request,
                "task_status": task_status,
                "error": None,
                "last_update": datetime.now(UTC),
            }

        except Exception as exc:
            logger.exception("Observation failed")
            fallback_observation: dict[str, Any] = {
                "source": "observer_fallback",
                "state": "error",
                "timestamp": datetime.now(UTC).isoformat(),
                "page_type": "unknown",
                "elements": [],
                "blockers": [],
                "has_captcha": False,
                "requires_login": False,
                "error": str(exc),
            }
            try:
                eye = await get_eye()
                preferred_source = self._resolve_preferred_source(state, eye)
                fallback_observation = await self._enrich_degraded_observation(
                    eye=eye,
                    observation=fallback_observation,
                    preferred_source=preferred_source,
                )
            except Exception as enrich_exc:  # noqa: BLE001
                logger.debug("Observer fallback enrichment skipped", error=str(enrich_exc))
            fallback_observation = self._sanitizer.sanitize(fallback_observation).observation

            observation_message = {
                "role": "system",
                "content": json.dumps(fallback_observation),
            }
            return {
                "error": f"Observation failed: {exc}",
                "current_observation": fallback_observation,
                "observations_history": [observation_message],
                "last_update": datetime.now(UTC),
            }

    @staticmethod
    def _has_browser_page(eye: Any) -> bool:  # noqa: ANN401
        screenshot_service = getattr(eye, "screenshot_service", None)
        return bool(getattr(screenshot_service, "has_browser_page", False))

    @staticmethod
    def _current_step_capability(state: AgentState) -> str:
        plan = state.get("plan")
        if plan is None:
            return ""
        step = getattr(plan, "current_step", None)
        if step is None:
            return ""
        return str(getattr(step, "capability", "") or "").strip().lower()

    @classmethod
    def _requires_browser_observation(cls, state: AgentState) -> bool:
        capability = cls._current_step_capability(state)
        if capability.startswith("web."):
            return True
        if capability in {
            "brain.verify_product_page",
            "brain.discover_seller_area",
            "brain.extract_and_persist_offers",
        }:
            return True
        task_class = state.get("task_class")
        if isinstance(task_class, TaskClass):
            return task_class in {TaskClass.WEB, TaskClass.HYBRID}
        return str(task_class or "").strip().lower() in {"web", "hybrid"}

    @classmethod
    def _resolve_preferred_source(cls, state: AgentState, eye: Any) -> str:  # noqa: ANN401
        if cls._has_browser_page(eye):
            return "browser"
        if cls._requires_browser_observation(state):
            return "browser"
        return "desktop"

    @staticmethod
    def _observe_timeout_seconds(state: AgentState) -> float:
        prefs = state.get("user_preferences") or {}
        raw = prefs.get("observer_timeout_seconds")
        if raw is None:
            return _OBSERVER_TIMEOUT_SECONDS
        try:
            value = float(raw)
        except (TypeError, ValueError):
            return _OBSERVER_TIMEOUT_SECONDS
        return max(10.0, value)

    async def _enrich_degraded_observation(
        self,
        *,
        eye: Any,  # noqa: ANN401
        observation: dict[str, Any],
        preferred_source: str,
    ) -> dict[str, Any]:
        """Best-effort enrichment when VLM observation is degraded/unavailable."""
        enriched = dict(observation)

        try:
            screenshot = await eye.screenshot_service.capture(source=preferred_source)
            source_value = str(enriched.get("source") or "").strip().lower()
            if source_value in {"", "observer_fallback"}:
                enriched["source"] = preferred_source
            else:
                enriched["source"] = str(enriched.get("source"))
            enriched["screenshot_ref"] = enriched.get("screenshot_ref") or screenshot.ref
            if not enriched.get("page_title"):
                enriched["page_title"] = screenshot.metadata.get("title")
            if not enriched.get("page_url"):
                enriched["page_url"] = screenshot.metadata.get("url")
        except Exception as exc:  # noqa: BLE001
            logger.debug("Observer screenshot enrichment skipped", error=str(exc))

        page = getattr(getattr(eye, "screenshot_service", None), "_browser_page", None)
        if page is not None:
            try:
                text = await page.evaluate("() => (document.body ? (document.body.innerText || '') : '')")
                text_value = str(text or "").strip()
                if text_value:
                    enriched["text_content"] = text_value[:1000]
                    if str(enriched.get("state") or "").strip().lower() == "error":
                        enriched["state"] = "ready"
                    error_value = str(enriched.get("error") or "").strip()
                    if error_value:
                        enriched["degraded_reason"] = error_value
                        enriched.pop("error", None)
            except Exception as exc:  # noqa: BLE001
                logger.debug("Observer text enrichment skipped", error=str(exc))

        return enriched

    async def _build_fast_fallback_observation(
        self,
        *,
        eye: Any,  # noqa: ANN401
        preferred_source: str,
        reason: str = "observation_timeout_backoff",
    ) -> dict[str, Any]:
        base: dict[str, Any] = {
            "source": preferred_source,
            "state": "error",
            "timestamp": datetime.now(UTC).isoformat(),
            "page_type": "unknown",
            "elements": [],
            "blockers": [],
            "has_captcha": False,
            "requires_login": False,
            "error": reason,
        }
        return await self._enrich_degraded_observation(
            eye=eye,
            observation=base,
            preferred_source=preferred_source,
        )

    @staticmethod
    def _contains_degraded_vision_hint(value: str) -> bool:
        lowered = str(value or "").strip().lower()
        if not lowered:
            return False
        return any(token in lowered for token in _VISION_BACKEND_DEGRADED_HINTS)

    @classmethod
    def _fast_fallback_reason(cls, state: AgentState) -> str:
        raw_error = str(state.get("error") or "")
        if cls._contains_degraded_vision_hint(raw_error):
            return "vlm_degraded_backoff"
        current = state.get("current_observation")
        if isinstance(current, dict):
            if cls._contains_degraded_vision_hint(str(current.get("error") or "")):
                return "vlm_degraded_backoff"
        return "observation_timeout_backoff"

    @classmethod
    def _should_use_fast_fallback(cls, state: AgentState) -> bool:
        error = str(state.get("error") or "").strip().lower()
        if "observation_timeout" in error:
            current_observation = state.get("current_observation")
            if not isinstance(current_observation, dict):
                return True
            current_error = str(current_observation.get("error") or "").strip().lower()
            if "observation_timeout" in current_error:
                return True
        if cls._contains_degraded_vision_hint(error):
            return True
        current_observation = state.get("current_observation")
        if isinstance(current_observation, dict):
            current_error = str(current_observation.get("error") or "").strip().lower()
            if cls._contains_degraded_vision_hint(current_error):
                return True
        history = state.get("observations_history") or []
        if isinstance(history, list) and history:
            last = history[-1]
            content = ""
            if isinstance(last, dict):
                content = str(last.get("content") or "").strip()
            else:
                content = str(getattr(last, "content", "") or "").strip()
            if content:
                try:
                    parsed = json.loads(content)
                except json.JSONDecodeError:
                    parsed = None
                if isinstance(parsed, dict):
                    msg_error = str(parsed.get("error") or "").strip().lower()
                    if "observation_timeout" in msg_error:
                        return True
                    if cls._contains_degraded_vision_hint(msg_error):
                        return True
                elif "observation_timeout:" in content.lower():
                    return True
                elif cls._contains_degraded_vision_hint(content.lower()):
                    return True
        return False

    def _check_hitl_needed(self, observation: Observation, *, goal: str) -> HITLRequest | None:
        """Check if HITL is needed based on observation."""
        if observation.has_captcha:
            return HITLRequest(
                request_id=str(uuid4()),
                reason="captcha",
                context={
                    "screenshot_ref": observation.screenshot_ref,
                    "page_url": observation.page_url,
                },
                user_explanation="A CAPTCHA was detected. You need to solve it to continue.",
                action_summary="Solve the CAPTCHA on the page.",
                risk_description="The page may block automated access until the CAPTCHA is solved.",
                if_approved="You will solve the CAPTCHA; the agent will continue after.",
                if_rejected="The agent will stop; you may need to complete the task manually.",
            )

        if observation.requires_login and self._needs_human_for_login(goal):
            return HITLRequest(
                request_id=str(uuid4()),
                reason="login",
                context={
                    "screenshot_ref": observation.screenshot_ref,
                    "page_url": observation.page_url,
                    "login_form": observation.login_form_ref,
                },
                user_explanation="A login form was detected. Your goal does not mention login; approval is needed.",
                action_summary="Log in to the page.",
                risk_description="Proceeding without login may fail or access restricted content.",
                if_approved="You will log in; the agent will continue after authentication.",
                if_rejected="The agent will stop; the task may require manual login.",
            )

        return None

    @staticmethod
    def _needs_human_for_login(goal: str) -> bool:
        text = (goal or "").lower()
        allow_tokens = (
            "login",
            "log in",
            "sign in",
            "signin",
            "authenticate",
            "ورود",
            "لاگین",
            "password",
            "پسورد",
        )
        return not any(token in text for token in allow_tokens)

    async def _emit_event(self, event_type: EventType, payload: dict) -> None:
        """Emit event with error handling."""
        try:
            await EventEmitter.emit(event_type, payload)
        except Exception as exc:  # noqa: BLE001
            logger.debug("Observer event emission skipped", error=str(exc))
