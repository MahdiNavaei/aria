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
        except Exception as exc:  # noqa: BLE001
            logger.error("Teacher analysis failed", error=str(exc))
            feedback = TeacherFeedback(
                trace_id=trace.trace_id,
                verdict=FeedbackVerdict.NEEDS_REVIEW,
                confidence=FeedbackConfidence.LOW,
                summary=f"Analysis failed: {str(exc)[:200]}",
                issues=[FeedbackIssue(issue_type=IssueType.ROBUSTNESS, severity=IssueSeverity.HIGH, description="Teacher analysis failed")],
            )
        feedback.teacher_model = self._model
        feedback.analysis_duration_ms = int((time.time() - t0) * 1000)
        return feedback

    def _build_prompt(self, trace: ExecutionTrace, desc: str | None) -> str:
        lines: list[str] = []
        for i, step in enumerate(trace.steps[:20]):
            cap = step.input.capability
            outcome = step.output.outcome.value
            err = step.output.error or ""
            lines.append(f"Step {i + 1} [{cap}]: {outcome}" + (f" error={err[:80]}" if err else ""))
        if len(trace.steps) > 20:
            lines.append(f"... +{len(trace.steps) - 20} more")
        return TEACHER_PROMPT.format(
            task_description=desc or trace.goal or "Unknown",
            execution_result=trace.final_outcome.value if trace.final_outcome else "unknown",
            duration_ms=trace.total_duration_ms or 0,
            step_count=len(trace.steps),
            trace_summary="\n".join(lines),
        )

    async def _call_llm(self, prompt: str) -> str:
        if self._provider == "together":
            return await self._call_together(prompt)
        if self._provider == "openai":
            return await self._call_openai(prompt)
        if self._provider == "anthropic":
            return await self._call_anthropic(prompt)
        # default: mock
        return self._mock_response()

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
        except ImportError:
            logger.warning("together SDK not installed, falling back to mock")
            return self._mock_response()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Together API call failed, falling back to mock", error=str(exc))
            return self._mock_response()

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
        except ImportError:
            logger.warning("openai SDK not installed, falling back to mock")
            return self._mock_response()
        except Exception as exc:  # noqa: BLE001
            logger.warning("OpenAI API call failed, falling back to mock", error=str(exc))
            return self._mock_response()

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
        except ImportError:
            logger.warning("anthropic SDK not installed, falling back to mock")
            return self._mock_response()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Anthropic API call failed, falling back to mock", error=str(exc))
            return self._mock_response()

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
            issues = [
                FeedbackIssue(
                    issue_type=self._safe_enum(IssueType, d.get("issue_type"), IssueType.ROBUSTNESS),
                    severity=self._safe_enum(IssueSeverity, d.get("severity"), IssueSeverity.MEDIUM),
                    description=d.get("description", ""),
                    affected_step_id=d.get("affected_step_id"),
                    evidence=d.get("evidence"),
                    potential_impact=d.get("potential_impact"),
                )
                for d in data.get("issues", [])
            ]
            suggestions = [
                FeedbackSuggestion(action=s.get("action", ""), rationale=s.get("rationale", ""), priority=s.get("priority", 1))
                for s in data.get("suggestions", [])
            ]
            return TeacherFeedback(
                trace_id=trace_id,
                verdict=self._safe_enum(FeedbackVerdict, data.get("verdict"), FeedbackVerdict.NEEDS_REVIEW),
                confidence=self._safe_enum(FeedbackConfidence, data.get("confidence"), FeedbackConfidence.LOW),
                summary=str(data.get("summary", ""))[:500],
                issues=issues,
                suggestions=suggestions,
                scores=data.get("scores", {}),
            )
        except Exception as exc:  # noqa: BLE001
            logger.error("Parse failed", error=str(exc))
            return TeacherFeedback(trace_id=trace_id, verdict=FeedbackVerdict.NEEDS_REVIEW, confidence=FeedbackConfidence.LOW, summary=f"Parse error: {str(exc)[:200]}")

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
