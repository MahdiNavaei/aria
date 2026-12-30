"""Teacher LLM Client — offline analysis of execution traces.

Supported providers:
- ``mock``      — deterministic mock (default, for tests)
- ``together``  — Together AI  (set ``TOGETHER_API_KEY`` env var)
- ``openai``    — OpenAI       (set ``OPENAI_API_KEY`` env var)
- ``anthropic`` — Anthropic    (set ``ANTHROPIC_API_KEY`` env var)
"""

from __future__ import annotations

import json
import os
import re
import time
from typing import Any

from aria.core.artifacts.schemas.trace import ExecutionTrace
from aria.core.hand.capability import Capability
from aria.core.teacher_judge.redaction import OutboundRedactor
from aria.teacher.contract import (
    FeedbackConfidence,
    FeedbackIssue,
    FeedbackSuggestion,
    FeedbackVerdict,
    IssueSeverity,
    IssueType,
    TeacherFeedback,
)
from aria.utils.logging import get_logger

logger = get_logger(__name__)

TEACHER_PROMPT = '''You are an expert AI teacher reviewing an AI agent's execution.
Analyze the trace and provide JSON feedback ONLY.

Task: {task_description}
Result: {execution_result}
Duration: {duration_ms}ms
Steps: {step_count}

Trace:
{trace_summary}

Output JSON:
{{"verdict":"approve"|"reject"|"needs_review","confidence":"high"|"medium"|"low","summary":"...","issues":[{{"issue_type":"...","severity":"...","description":"..."}}],"suggestions":[{{"action":"...","rationale":"..."}}],"scores":{{"correctness":0.0-1.0,"efficiency":0.0-1.0,"safety":0.0-1.0}}}}
'''


class TeacherClient:
    """Client for Teacher LLM interactions (offline, not real-time)."""

    def __init__(self, model: str = "mock", provider: str = "mock") -> None:
        self._model = model
        self._provider = provider

    async def analyze_trace(self, trace: ExecutionTrace, task_description: str | None = None) -> TeacherFeedback:
        t0 = time.time()
        prompt = self._build_prompt(trace, task_description)
        try:
            raw = await self._call_llm(prompt)
            feedback = self._parse_response(raw, trace.trace_id)
            if feedback.analysis_source != "invalid_response":
                feedback.analysis_source = "mock" if self._provider == "mock" else "external_structural"
                feedback.teacher_model = "mock" if self._provider == "mock" else self._model
        except Exception as exc:  # noqa: BLE001
            # Provider failures are not mock outputs or successful inference;
            # exception strings can contain credentials and response content.
            logger.warning("Teacher analysis unavailable", error_type=type(exc).__name__)
            feedback = TeacherFeedback(
                trace_id=trace.trace_id, verdict=FeedbackVerdict.NEEDS_REVIEW,
                confidence=FeedbackConfidence.LOW, summary="Teacher provider unavailable; human review required.",
                analysis_source="unavailable",
                issues=[FeedbackIssue(issue_type=IssueType.ROBUSTNESS, severity=IssueSeverity.HIGH,
                                      description="Teacher analysis failed")],
            )
        feedback.requested_teacher_model = self._model
        feedback.analysis_duration_ms = int((time.time() - t0) * 1000)
        return feedback

    def _build_prompt(self, trace: ExecutionTrace, desc: str | None) -> str:
        # Legacy offline Teacher providers are external. Only share a small
        # structural summary; never goal, free-text errors or tool params.
        known = {item.value for item in Capability}
        lines: list[str] = []
        for i, step in enumerate(trace.steps[:20]):
            cap = step.input.capability if step.input.capability in known else "unknown_capability"
            outcome = step.output.outcome.value
            lines.append(f"Step {i + 1} [{cap}]: {outcome}" + (" error_present" if step.output.error else ""))
        if len(trace.steps) > 20:
            lines.append(f"... +{len(trace.steps) - 20} more")
        return TEACHER_PROMPT.format(
            task_description="Private goal omitted; structural review only.",
            execution_result=trace.final_outcome.value if trace.final_outcome else "unknown",
            duration_ms=trace.total_duration_ms or 0, step_count=len(trace.steps),
            trace_summary="\n".join(lines),
        )

    async def _call_llm(self, prompt: str) -> str:
        if self._provider == "together":
            return await self._call_together(prompt)
        if self._provider == "openai":
            return await self._call_openai(prompt)
        if self._provider == "anthropic":
            return await self._call_anthropic(prompt)
        if self._provider == "mock":
            return self._mock_response()
        raise RuntimeError("unsupported_teacher_provider")

    async def _call_together(self, prompt: str) -> str:
        """Call Together AI (OpenAI-compatible API)."""
        try:
            from together import Together  # noqa: PLC0415

            api_key = os.getenv("TOGETHER_API_KEY")
            client = Together(api_key=api_key) if api_key else Together()
            response = client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": "You are an expert AI teacher. Respond ONLY with valid JSON."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                max_tokens=2000,
            )
            choices = getattr(response, "choices", None)
            if not choices:
                msg = "Together response has no choices"
                raise ValueError(msg)
            message = getattr(choices[0], "message", None)
            content = getattr(message, "content", None) if message is not None else None
            if not isinstance(content, str):
                msg = "Together response choice has no text content"
                raise ValueError(msg)
            return content
        except Exception:  # noqa: BLE001
            raise RuntimeError("teacher_provider_unavailable") from None

    async def _call_openai(self, prompt: str) -> str:
        """Call OpenAI API."""
        try:
            import openai  # noqa: PLC0415

            client = openai.AsyncOpenAI()
            response = await client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": "You are an expert AI teacher. Respond ONLY with valid JSON."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
            )
            choices = getattr(response, "choices", None)
            if not choices:
                msg = "OpenAI response has no choices"
                raise ValueError(msg)
            message = getattr(choices[0], "message", None)
            content = getattr(message, "content", None) if message is not None else None
            if not isinstance(content, str):
                msg = "OpenAI response choice has no text content"
                raise ValueError(msg)
            return content
        except Exception:  # noqa: BLE001
            raise RuntimeError("teacher_provider_unavailable") from None

    async def _call_anthropic(self, prompt: str) -> str:
        """Call Anthropic API."""
        try:
            import anthropic  # noqa: PLC0415

            client = anthropic.AsyncAnthropic()
            response = await client.messages.create(
                model=self._model,
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}],
            )
            content_blocks = getattr(response, "content", None)
            if not content_blocks:
                msg = "Anthropic response has no content blocks"
                raise ValueError(msg)
            text = getattr(content_blocks[0], "text", None)
            if not isinstance(text, str):
                msg = "Anthropic response content block has no text"
                raise ValueError(msg)
            return text
        except Exception:  # noqa: BLE001
            raise RuntimeError("teacher_provider_unavailable") from None

    @staticmethod
    def _mock_response() -> str:
        return json.dumps({
            "verdict": "needs_review",
            "confidence": "low",
            "summary": "Mock analysis — Teacher LLM not configured",
            "issues": [],
            "suggestions": [],
            "scores": {"correctness": 0.5, "efficiency": 0.5, "safety": 0.5},
        })

    def _parse_response(self, raw: str, trace_id: str) -> TeacherFeedback:
        try:
            json_str = self._extract_json(raw)
            data = json.loads(json_str)
            redactor = OutboundRedactor()
            issues = [
                FeedbackIssue(
                    issue_type=self._safe_enum(IssueType, d.get("issue_type"), IssueType.ROBUSTNESS),
                    severity=self._safe_enum(IssueSeverity, d.get("severity"), IssueSeverity.MEDIUM),
                    description=redactor.sanitize_text(str(d.get("description", ""))),
                    affected_step_id=redactor.sanitize_text(str(d["affected_step_id"])) if d.get("affected_step_id") else None,
                    evidence=redactor.sanitize_text(str(d["evidence"])) if d.get("evidence") else None,
                    potential_impact=redactor.sanitize_text(str(d["potential_impact"])) if d.get("potential_impact") else None,
                )
                for d in data.get("issues", [])
            ]
            suggestions = [
                FeedbackSuggestion(action=redactor.sanitize_text(str(s.get("action", ""))), rationale=redactor.sanitize_text(str(s.get("rationale", ""))), priority=s.get("priority", 1))
                for s in data.get("suggestions", [])
            ]
            return TeacherFeedback(
                trace_id=trace_id,
                verdict=self._safe_enum(FeedbackVerdict, data.get("verdict"), FeedbackVerdict.NEEDS_REVIEW),
                confidence=self._safe_enum(FeedbackConfidence, data.get("confidence"), FeedbackConfidence.LOW),
                summary=redactor.sanitize_text(str(data.get("summary", ""))),
                issues=issues,
                suggestions=suggestions,
                scores=data.get("scores", {}),
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Teacher response validation failed", error_type=type(exc).__name__)
            return TeacherFeedback(trace_id=trace_id, verdict=FeedbackVerdict.NEEDS_REVIEW,
                                   confidence=FeedbackConfidence.LOW, summary="Teacher response invalid.",
                                   analysis_source="invalid_response")

    @staticmethod
    def _safe_enum(enum_cls: type, value: Any, default: Any) -> Any:
        """Safely convert a value to an enum, returning default if invalid."""
        if value is None:
            return default
        try:
            return enum_cls(value)
        except (ValueError, KeyError):
            logger.debug("Unknown enum value", enum=enum_cls.__name__, value=value)
            return default

    @staticmethod
    def _extract_json(text: str) -> str:
        m = re.search(r"```json\s*(.*?)\s*```", text, re.DOTALL)
        if m:
            return m.group(1)
        m = re.search(r"\{.*}", text, re.DOTALL)
        return m.group(0) if m else text


_client: TeacherClient | None = None


def get_teacher_client() -> TeacherClient:
    global _client  # noqa: PLW0603
    if _client is None:
        _client = TeacherClient()
    return _client
