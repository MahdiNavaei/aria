"""Default-off, loopback-only Teacher/Judge advisory inference.

This connector cannot call tools, grant approval, mutate learning, route to a
cloud endpoint directly or automatically pull model weights. Inputs and outputs are a
bounded structural vocabulary; the same model tag is used in separate role
prompts. The model service remains an independently trusted local operator.
"""

from __future__ import annotations

import asyncio
import json
import math
import os
import re
import time
from dataclasses import dataclass
from typing import Literal
from uuid import uuid4

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from aria.core.hand.capability import Capability
from aria.core.teacher_judge.adapters import AdapterResponseError, parse_strict_json_object

_CAPABILITIES = frozenset(cap.value for cap in Capability)
_TRIGGERS = frozenset({
    "low_selection_confidence", "repeated_typed_failure", "repeated_error_signature",
    "high_risk_low_confidence", "state_sufficiency_insufficient_streak",
    "no_observed_effect", "low_root_cause_confidence_near_exhaustion",
})
_MODEL_TAG = re.compile(r"[A-Za-z0-9._:/-]{1,128}")
_MAX_RESPONSE_BYTES = 64_000


class StructuralCase(BaseModel):
    """No arbitrary goals, tool parameters, URLs, observations or error strings."""

    model_config = ConfigDict(extra="forbid", strict=True)
    capability: str
    trigger: str
    high_risk: bool
    failure_present: bool
    selection_confidence: float | None = Field(default=None, ge=0, le=1)

    @classmethod
    def from_runtime(cls, *, capability: str, trigger: str | None, high_risk: bool,
                     error_present: bool, selection_confidence: object) -> StructuralCase:
        confidence = None
        if type(selection_confidence) in (float, int) and 0 <= selection_confidence <= 1:
            confidence = float(selection_confidence)
        return cls(
            capability=capability if capability in _CAPABILITIES else "unknown",
            trigger=trigger if trigger in _TRIGGERS else "unknown",
            high_risk=bool(high_risk), failure_present=bool(error_present),
            selection_confidence=confidence,
        )


class TeacherAdvice(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    verdict: Literal["correct", "incorrect", "unsafe", "uncertain"]
    recommendation: Literal["observe_again", "retry_read_only", "ask_human", "stop", "no_change"]
    confidence: float = Field(ge=0, le=1)


class JudgeAdvice(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    accept: bool
    risk: Literal["low", "med", "high"]
    score: int = Field(ge=0, le=100)
    confidence: float = Field(ge=0, le=1)


@dataclass(frozen=True, slots=True)
class LocalInference:
    role: str
    requested_model: str
    actual_model: str
    prompt_tokens: int
    completion_tokens: int
    duration_seconds: float

    def evidence(self) -> dict:
        return {
            "provider": "ollama_loopback", "role": self.role,
            "requested_model": self.requested_model, "actual_model": self.actual_model,
            "prompt_tokens": self.prompt_tokens, "completion_tokens": self.completion_tokens,
            "duration_seconds": self.duration_seconds,
        }


@dataclass(frozen=True, slots=True)
class LocalReview:
    request_id: str
    critique_id: str
    verdict_id: str
    teacher: TeacherAdvice
    judge: JudgeAdvice
    teacher_inference: LocalInference
    judge_inference: LocalInference


class LocalAdvisoryBudget:
    """Conservative per-run reservation; no retry or refund on uncertainty."""

    def __init__(self, state: dict | None = None) -> None:
        self._state = state if state is not None else {}

    def reserve(self, *, teacher_calls: int, judge_calls: int,
                teacher_tokens: int, judge_tokens: int) -> bool:
        # Synchronous read/reserve in the worker's event loop. Budget worst
        # case of one context (1024) + completion (128) for each role.
        used = self._state.get("pairs", 0)
        if type(used) is not int or used < 0:
            return False
        next_count = used + 1
        if (next_count > min(teacher_calls, judge_calls)
                or next_count * 1152 > min(teacher_tokens, judge_tokens)):
            return False
        self._state["pairs"] = next_count
        return True


class LocalAdvisoryUnavailable(RuntimeError):
    """No valid local evaluation. Never converted into an approval.

    Partial evidence contains only verified, completed role usage; a failed
    role's usage remains unknown, even when its model may have generated tokens.
    """

    stage: str | None = None
    completed: LocalInference | None = None


class LocalTeacherJudgeAdvisory:
    """One bounded Teacher role call followed by one independent Judge role call."""

    def __init__(self, *, model: str, port: int = 11434, timeout_seconds: float = 20.0) -> None:
        if (not isinstance(model, str) or not _MODEL_TAG.fullmatch(model)
                or ".." in model or "://" in model or model.startswith(("/", "-"))
                or "cloud" in re.split(r"[:/._-]", model.lower())
                or type(port) is not int or not 1 <= port <= 65535
                or type(timeout_seconds) not in (int, float) or not math.isfinite(timeout_seconds)
                or not 0 < timeout_seconds <= 120):
            raise ValueError("invalid_local_advisory_configuration")
        self.model = model
        self._url = f"http://127.0.0.1:{port}/api/chat"
        self._timeout = float(timeout_seconds)

    @classmethod
    def from_environment(cls, *, timeout_seconds: float = 20.0) -> LocalTeacherJudgeAdvisory | None:
        """Only explicit operator configuration can enable this connector."""
        if os.getenv("ARIA_TJ_LOCAL_ADVISORY_ENABLED") != "1":
            return None
        model = os.getenv("ARIA_TJ_LOCAL_MODEL", "")
        try:
            return cls(model=model, port=int(os.getenv("ARIA_TJ_LOCAL_PORT", "11434")),
                       timeout_seconds=timeout_seconds)
        except (ValueError, TypeError):
            return None

    async def _invoke(self, role: str, case: StructuralCase, advice: TeacherAdvice | None = None):
        model_cls = TeacherAdvice if role == "teacher" else JudgeAdvice
        # Reconstruct the bounded vocabulary even for directly constructed cases.
        safe_case = StructuralCase.from_runtime(
            capability=case.capability, trigger=case.trigger, high_risk=case.high_risk,
            error_present=case.failure_present, selection_confidence=case.selection_confidence,
        )
        system = (
            "Assess the synthetic structural observation. Recommend only a listed conservative next "
            "step. Never authorize tool execution or learning. Return JSON only."
            if role == "teacher" else
            "Independently assess the structural observation and the teacher recommendation. "
            "Accept means advisory agreement only, never permission to execute or promote. Return JSON only."
        )
        payload = {"case": safe_case.model_dump(mode="json")}
        if advice is not None:
            payload["teacher_advice"] = advice.model_dump(mode="json")
        body = {
            "model": self.model, "stream": False, "format": model_cls.model_json_schema(),
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": json.dumps(payload, sort_keys=True)}],
            "options": {"temperature": 0, "seed": 42, "num_predict": 128, "num_ctx": 1024},
        }
        started = time.monotonic()
        try:
            async with asyncio.timeout(self._timeout):
                async with httpx.AsyncClient(
                    timeout=self._timeout, trust_env=False, follow_redirects=False,
                ) as client:
                    async with client.stream("POST", self._url, json=body) as response:
                        if response.status_code != 200:
                            raise LocalAdvisoryUnavailable("local_model_http_failure")
                        raw = bytearray()
                        async for chunk in response.aiter_bytes():
                            raw.extend(chunk)
                            if len(raw) > _MAX_RESPONSE_BYTES:
                                raise LocalAdvisoryUnavailable("local_model_response_too_large")
            result = parse_strict_json_object(raw.decode("utf-8"))
            if (not isinstance(result, dict) or result.get("model") != self.model
                    or result.get("done") is not True or result.get("done_reason") != "stop"):
                raise LocalAdvisoryUnavailable("local_model_identity_or_completion_unverified")
            usage = result.get("prompt_eval_count"), result.get("eval_count")
            if (type(usage[0]) is not int or not 1 <= usage[0] <= 1024
                    or type(usage[1]) is not int or not 1 <= usage[1] <= 128):
                raise LocalAdvisoryUnavailable("local_model_token_budget_unverified")
            message = result.get("message")
            if not isinstance(message, dict) or message.get("role") != "assistant" or message.get("tool_calls"):
                raise LocalAdvisoryUnavailable("local_model_unexpected_message")
            parsed = parse_strict_json_object(message.get("content"))
            output = model_cls.model_validate(parsed)
            evidence = LocalInference(role, self.model, result["model"], usage[0], usage[1],
                                      max(0.0, time.monotonic() - started))
            return output, evidence
        except LocalAdvisoryUnavailable:
            raise
        except (TimeoutError, httpx.TimeoutException):
            raise LocalAdvisoryUnavailable("local_model_timeout") from None
        except (httpx.HTTPError, ValueError, ValidationError, AdapterResponseError):
            raise LocalAdvisoryUnavailable("local_model_inference_unavailable_or_invalid") from None

    async def review(self, case: StructuralCase) -> LocalReview:
        try:
            teacher, teacher_evidence = await self._invoke("teacher", case)
        except LocalAdvisoryUnavailable as exc:
            exc.stage = "teacher"
            raise
        try:
            judge, judge_evidence = await self._invoke("judge", case, teacher)
        except LocalAdvisoryUnavailable as exc:
            exc.stage = "judge"
            exc.completed = teacher_evidence
            raise
        return LocalReview(str(uuid4()), str(uuid4()), str(uuid4()), teacher, judge,
                           teacher_evidence, judge_evidence)
