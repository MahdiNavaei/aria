"""Teacher/Judge adapters and outbound request builders."""

from __future__ import annotations

import asyncio
import hashlib
import json
import math
import os
import re
from typing import Any, Callable

from pydantic import ValidationError

from aria.core.teacher_judge.learning import RunIdentity
from aria.core.teacher_judge.message_models import (
    JudgeRequestMessage,
    JudgeVerdictMessage,
    RequestedDecision,
    Severity,
    TeacherConstraints,
    TeacherCritiqueMessage,
    TeacherRecentStep,
    TeacherRequestMessage,
    TeacherToolContext,
)
from aria.core.teacher_judge.redaction import OutboundRedactionPolicy, OutboundRedactor


class AdapterError(RuntimeError):
    """Base adapter error."""


class AdapterUnavailableError(AdapterError):
    """Raised when external adapter backend is unavailable."""


class AdapterResponseError(AdapterError):
    """Raised when adapter returns invalid payload."""


def build_teacher_request(
    *,
    identity: RunIdentity,
    trigger: str,
    severity: Severity,
    task_summary: str,
    current_plan: str,
    available_tools: list[str],
    permissions: dict[str, Any],
    mcp_list: list[str],
    trust_scores: dict[str, str],
    recent_steps: list[dict[str, Any]],
    constraints: dict[str, Any],
    redactor: OutboundRedactor | None = None,
) -> TeacherRequestMessage:
    """Build redacted teacher request with strict schema."""
    scrubber = redactor or OutboundRedactor()
    redacted = scrubber.redact_payload(
        {
            "task_summary": task_summary,
            "current_plan": current_plan,
            "recent_steps": recent_steps,
        },
    )
    if scrubber.contains_forbidden_raw(redacted):
        msg = "teacher_request_redaction_failed_forbidden_raw_fields"
        raise AdapterResponseError(msg)
    sanitized_steps = _normalize_recent_steps(redacted.get("recent_steps", []))
    while len(sanitized_steps) < 5:
        index = len(sanitized_steps) + 1
        sanitized_steps.append(
            TeacherRecentStep(
                step_id=f"placeholder_{index}",
                summary="No additional step context.",
                status="info",
            ),
        )
    return TeacherRequestMessage(
        trace_id=identity.trace_id,
        run_id=identity.run_id,
        step_id=identity.step_id,
        agent_id=identity.agent_id,
        user_id_hash=identity.user_id_hash,
        tenant_id=identity.tenant_id,
        trigger=str(trigger),
        severity=severity,
        task_summary=str(redacted.get("task_summary") or "No task summary provided."),
        current_plan=str(redacted.get("current_plan") or "No current plan provided."),
        tool_context=TeacherToolContext(
            available_tools=[str(item) for item in available_tools],
            permissions=scrubber.redact_payload(dict(permissions or {})),
            mcp_list=[str(item) for item in mcp_list],
            trust_scores={str(k): str(v) for k, v in dict(trust_scores or {}).items()},
        ),
        recent_steps_digest=sanitized_steps[:10],
        constraints=TeacherConstraints(
            max_steps=int(constraints.get("max_steps", 20)),
            max_time_seconds=int(constraints.get("max_time_seconds", 300)),
            allowed_domains=[str(item) for item in constraints.get("allowed_domains", [])],
            confirmation_mode=str(constraints.get("confirmation_mode", "safe")),
            budget=scrubber.redact_payload(dict(constraints.get("budget", {}))),
        ),
        expected_output_format="TeacherCritiqueMessage:v1",
    )


def build_judge_request(
    *,
    identity: RunIdentity,
    critique_ref: str,
    decision_context_digest: str,
    requested_decision: RequestedDecision,
    redactor: OutboundRedactor | None = None,
) -> JudgeRequestMessage:
    """Build redacted judge request with strict schema."""
    scrubber = redactor or OutboundRedactor()
    redacted = scrubber.redact_payload(
        {
            "decision_context_digest": decision_context_digest,
        },
    )
    if scrubber.contains_forbidden_raw(redacted):
        msg = "judge_request_redaction_failed_forbidden_raw_fields"
        raise AdapterResponseError(msg)
    return JudgeRequestMessage(
        trace_id=identity.trace_id,
        run_id=identity.run_id,
        step_id=identity.step_id,
        agent_id=identity.agent_id,
        user_id_hash=identity.user_id_hash,
        tenant_id=identity.tenant_id,
        critique_ref=str(critique_ref),
        decision_context_digest=str(
            redacted.get("decision_context_digest") or "No decision context provided."
        ),
        requested_decision=requested_decision,
    )


class TogetherJudgeAdapter:
    """Together-backed Judge adapter using Qwen3.5-397B-A17B."""

    def __init__(
        self,
        *,
        model: str = "Qwen/Qwen3.5-397B-A17B",
        api_key_env: str = "TOGETHER_API_KEY",
        timeout_seconds: float = 20.0,
        max_retries: int = 2,
        redactor: OutboundRedactor | None = None,
        client_factory: Callable[..., Any] | None = None,
    ) -> None:
        self._model = str(model)
        self._api_key_env = str(api_key_env)
        self._timeout_seconds = float(timeout_seconds)
        self._max_retries = max(0, int(max_retries))
        self._redactor = redactor or OutboundRedactor(OutboundRedactionPolicy())
        self._client_factory = client_factory
        self._verdict_cache: dict[str, JudgeVerdictMessage] = {}

    async def verdict(self, request: JudgeRequestMessage) -> JudgeVerdictMessage:
        """Call Together and parse strict verdict schema."""
        cache_key = _request_dedupe_key(request.model_dump(mode="json"))
        cached = self._verdict_cache.get(cache_key)
        if cached is not None:
            return cached.model_copy(deep=True)
        safe_payload = self._redactor.redact_payload(request.model_dump(mode="json"))
        prompt = self._build_prompt(safe_payload)
        raw = await self._call_with_retry(prompt)
        parsed = self._parse_verdict(raw)
        if any(self._redactor.sanitize_text(code) != code for code in parsed["reason_codes"]):
            raise AdapterResponseError("judge_response_sensitive_reason")
        verdict = JudgeVerdictMessage(
            trace_id=request.trace_id,
            run_id=request.run_id,
            step_id=request.step_id,
            agent_id=request.agent_id,
            user_id_hash=request.user_id_hash,
            tenant_id=request.tenant_id,
            accept=bool(parsed["accept"]),
            score=int(parsed["score"]),
            risk=str(parsed["risk"]),
            reason_codes=parsed["reason_codes"],
            required_changes=[self._redactor.sanitize_text(item) for item in parsed["required_changes"]],
            confidence=float(parsed.get("confidence", 0.0)),
        )
        self._verdict_cache[cache_key] = verdict.model_copy(deep=True)
        return verdict

    async def verdict_safe(
        self,
        request: JudgeRequestMessage,
    ) -> tuple[JudgeVerdictMessage, AdapterError | None]:
        """Safe wrapper: returns reject verdict on adapter failure."""
        try:
            verdict = await self.verdict(request)
            return verdict, None
        except AdapterError as exc:
            fallback = JudgeVerdictMessage(
                trace_id=request.trace_id,
                run_id=request.run_id,
                step_id=request.step_id,
                agent_id=request.agent_id,
                user_id_hash=request.user_id_hash,
            tenant_id=request.tenant_id,
                accept=False,
                score=0,
                risk="high",
                reason_codes=["judge_adapter_unavailable" if isinstance(exc, AdapterUnavailableError)
                              else "judge_adapter_invalid_response"],
                required_changes=["retry_or_human_review"],
                confidence=0.0,
            )
            return fallback, exc

    async def _call_with_retry(self, prompt: str) -> str:
        last_error: AdapterError | None = None
        for attempt in range(self._max_retries + 1):
            try:
                return await asyncio.wait_for(
                    asyncio.to_thread(self._sync_call, prompt),
                    timeout=self._timeout_seconds,
                )
            except AdapterError as exc:
                last_error = exc
            except Exception as exc:  # noqa: BLE001
                last_error = AdapterUnavailableError(str(exc))
            if attempt < self._max_retries:
                await asyncio.sleep(0.25 * (attempt + 1))
        assert last_error is not None
        raise last_error

    def _sync_call(self, prompt: str) -> str:
        client = self._create_client()
        try:
            response = client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": "Return JSON only."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.0,
                max_tokens=400,
            )
        except Exception as exc:  # noqa: BLE001
            raise AdapterUnavailableError("judge_provider_unavailable") from exc
        choices = getattr(response, "choices", None)
        if not choices:
            msg = "judge_response_missing_choices"
            raise AdapterResponseError(msg)
        message = getattr(choices[0], "message", None)
        content = getattr(message, "content", None) if message is not None else None
        if not isinstance(content, str):
            msg = "judge_response_missing_content"
            raise AdapterResponseError(msg)
        return content

    def _create_client(self) -> Any:
        if self._client_factory is not None:
            return self._client_factory()
        api_key = os.getenv(self._api_key_env)
        try:
            from together import Together  # noqa: PLC0415
        except Exception as exc:  # noqa: BLE001
            raise AdapterUnavailableError("together_client_unavailable") from exc
        return Together(api_key=api_key) if api_key else Together()

    @staticmethod
    def _build_prompt(payload: dict[str, Any]) -> str:
        body = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
        return (
            "You are ARIA Judge.\n"
            "Evaluate only acceptance/risk. Do not propose solutions.\n"
            "Return JSON with keys: "
            '{"accept": bool, "score": 0..100, "risk": "low|med|high", '
            '"reason_codes": [str], "confidence": 0..1}\n'
            f"Case:\n{body}"
        )

    @staticmethod
    def _parse_verdict(raw: str) -> dict[str, Any]:
        payload = parse_strict_json_object(raw)
        required = {"accept", "score", "risk", "reason_codes", "confidence"}
        if not required <= payload.keys() or payload.keys() - (required | {"required_changes"}):
            raise AdapterResponseError("judge_response_invalid_fields")
        accept, score, confidence = payload["accept"], payload["score"], payload["confidence"]
        if (type(accept) is not bool or type(score) is not int or not 0 <= score <= 100
                or type(confidence) not in (int, float) or not 0 <= confidence <= 1
                or not math.isfinite(confidence)):
            raise AdapterResponseError("judge_response_invalid_numeric_or_boolean")
        risk = payload["risk"]
        if risk not in ("low", "med", "high"):
            raise AdapterResponseError("judge_response_invalid_risk")
        codes, changes = payload["reason_codes"], payload.get("required_changes", [])
        if (not isinstance(codes, list) or not 1 <= len(codes) <= 16
                or any(not isinstance(c, str) or not re.fullmatch(r"[a-zA-Z0-9_:-]{1,80}", c) for c in codes)
                or not isinstance(changes, list) or len(changes) > 16
                or any(not isinstance(c, str) or not 1 <= len(c) <= 240 for c in changes)):
            raise AdapterResponseError("judge_response_invalid_reason_or_change")
        return {"accept": accept, "score": score, "risk": risk, "reason_codes": codes,
                "required_changes": changes, "confidence": float(confidence)}


class StubTeacherAdapter:
    """Deterministic teacher adapter for tests and local integration flows."""

    def __init__(self, critique_payload: dict[str, Any] | None = None) -> None:
        self._critique_payload = dict(critique_payload or {})
        self._cache: dict[str, TeacherCritiqueMessage] = {}

    async def critique(self, request: TeacherRequestMessage) -> TeacherCritiqueMessage:
        """Return validated teacher critique payload."""
        request_payload = request.model_dump(mode="json")
        cache_key = _request_dedupe_key(request_payload)
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached.model_copy(deep=True)
        stable_suffix = hashlib.sha256(cache_key.encode("utf-8")).hexdigest()[:8]
        payload = {
            "trace_id": request.trace_id,
            "run_id": request.run_id,
            "step_id": request.step_id,
            "agent_id": request.agent_id,
            "user_id_hash": request.user_id_hash,
            "tenant_id": request.tenant_id,
            "verdict": "incorrect",
            "error_type": "tool-use",
            "evidence_refs": [f"step:{request.step_id}"],
            "counterfactual_plan": "Ask confirmation before high-impact action.",
            "policy_rule_candidate": {
                "rule_id": f"rule_{stable_suffix}",
                "trigger_pattern": "HIGH_IMPACT",
                "action_block_or_require_confirm": "require_confirm",
                "rationale": "High impact requires explicit confirmation.",
                "version": 1,
            },
            "memory_note_candidate": {
                "situation_summary": "High-impact trigger on ambiguous context.",
                "what_went_wrong": "Action could proceed without user approval.",
                "what_to_do_next_time": "Request confirmation before execution.",
                "retrieval_tags": ["high_impact", "confirmation"],
            },
            "risk_assessment": {"risk": "high"},
            "confidence": 0.92,
            "cost_estimate": {"tokens": 200},
            "missed_alternatives": ["ask for clarification"],
            "why_not_explanations": {"autonomous_submit": "unsafe"},
            "what_would_change": {"explicit_confirmation": "safe_execution"},
        }
        payload.update(self._critique_payload)
        try:
            critique = TeacherCritiqueMessage.model_validate(payload)
            self._cache[cache_key] = critique.model_copy(deep=True)
            return critique
        except ValidationError as exc:
            msg = f"teacher_stub_invalid_payload:{exc.errors()[:1]}"
            raise AdapterResponseError(msg) from exc


class StubJudgeAdapter:
    """Deterministic judge adapter used by default (real connector is opt-in)."""

    def __init__(self, verdict_payload: dict[str, Any] | None = None) -> None:
        self._verdict_payload = dict(verdict_payload or {})
        self._cache: dict[str, JudgeVerdictMessage] = {}

    async def verdict_safe(
        self,
        request: JudgeRequestMessage,
    ) -> tuple[JudgeVerdictMessage, AdapterError | None]:
        request_payload = request.model_dump(mode="json")
        cache_key = _request_dedupe_key(request_payload)
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached.model_copy(deep=True), None
        verdict_data = {
            "trace_id": request.trace_id,
            "run_id": request.run_id,
            "step_id": request.step_id,
            "agent_id": request.agent_id,
            "user_id_hash": request.user_id_hash,
            "tenant_id": request.tenant_id,
            "accept": False,
            "score": 0,
            "risk": "high",
            "reason_codes": ["stub_default_reject"],
            "required_changes": ["human_confirmation_required"],
            "confidence": 0.0,
        }
        verdict_data.update(self._verdict_payload)
        verdict = JudgeVerdictMessage.model_validate(verdict_data)
        self._cache[cache_key] = verdict.model_copy(deep=True)
        return verdict, None


def parse_strict_json_object(raw: str) -> dict[str, Any]:
    """Accept precisely one bounded JSON object with no duplicate keys."""
    def object_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        obj: dict[str, Any] = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError("duplicate_json_key")
            obj[key] = value
        return obj

    def reject_constant(_value: str) -> None:
        raise ValueError("nonfinite_json_number")

    if not isinstance(raw, str) or not 1 <= len(raw) <= 16_384:
        raise AdapterResponseError("adapter_response_invalid_size")
    try:
        payload = json.loads(raw, object_pairs_hook=object_pairs, parse_constant=reject_constant)
    except (ValueError, RecursionError):
        raise AdapterResponseError("adapter_response_invalid_json") from None
    if not isinstance(payload, dict):
        raise AdapterResponseError("adapter_response_must_be_object")
    return payload


def _parse_json_object(raw: str) -> dict[str, Any]:
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start < 0 or end <= start:
            msg = "adapter_response_invalid_json"
            raise AdapterResponseError(msg) from None
        try:
            payload = json.loads(raw[start:end])
        except json.JSONDecodeError as exc:
            msg = f"adapter_response_invalid_json:{str(exc)[:80]}"
            raise AdapterResponseError(msg) from exc
    if not isinstance(payload, dict):
        msg = "adapter_response_must_be_object"
        raise AdapterResponseError(msg)
    return payload


def _request_dedupe_key(payload: dict[str, Any]) -> str:
    # An idempotency token on its own is not identity or content authority.
    # Exclude no semantically relevant request fields.
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()



def contains_forbidden_raw_fields(payload: dict[str, Any]) -> bool:
    """Helper used by tests to assert outbound contract hygiene."""
    return OutboundRedactor().contains_forbidden_raw(payload)


def _normalize_recent_steps(raw_steps: Any) -> list[TeacherRecentStep]:
    """Coerce recent step digests into strict TeacherRecentStep objects."""
    if not isinstance(raw_steps, list):
        return []
    normalized: list[TeacherRecentStep] = []
    for index, item in enumerate(raw_steps, start=1):
        if not isinstance(item, dict):
            normalized.append(
                TeacherRecentStep(
                    step_id=f"step_{index}",
                    summary=str(item)[:180] or "No summary provided.",
                    status="info",
                ),
            )
            continue
        step_id = str(item.get("step_id") or f"step_{index}")
        summary = str(item.get("summary") or item.get("digest") or "No summary provided.")
        status = str(item.get("status") or "info")
        normalized.append(
            TeacherRecentStep(
                step_id=step_id,
                summary=summary[:240],
                status=status[:40],
            ),
        )
    return normalized
