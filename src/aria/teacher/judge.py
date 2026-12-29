"""Judge role adapter and schema for acceptance/risk gating."""

from __future__ import annotations

import asyncio
import json
import os
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from aria.core.events.keying import privacy_safe_payload


class JudgeDecision(BaseModel):
    """Strict schema for judge decisions."""

    accept: bool
    score: int = Field(ge=0, le=100)
    risk: str
    reason_codes: list[str] = Field(default_factory=list)


_ALLOWED_RISK = {"low", "med", "high"}


class TogetherJudgeClient:
    """Judge client powered by Together + Qwen3.5-397B-A17B."""

    def __init__(
        self,
        *,
        model: str = "Qwen/Qwen3.5-397B-A17B",
        api_key_env: str = "TOGETHER_API_KEY",
        timeout_seconds: float = 20.0,
        max_retries: int = 2,
    ) -> None:
        self._model = model
        self._api_key_env = api_key_env
        self._timeout_seconds = float(timeout_seconds)
        self._max_retries = max(0, int(max_retries))

    async def evaluate(self, payload: dict[str, Any]) -> JudgeDecision:
        """Evaluate acceptance/risk as a strict JSON contract."""
        safe_payload = privacy_safe_payload(payload)
        prompt = self._build_prompt(safe_payload)
        last_error = ""
        for attempt in range(self._max_retries + 1):
            try:
                raw = await self._call_model(prompt)
                decision = self._parse_decision(raw)
            except Exception as exc:  # noqa: BLE001
                last_error = str(exc)
                if attempt >= self._max_retries:
                    return JudgeDecision(
                        accept=False,
                        score=0,
                        risk="high",
                        reason_codes=[f"judge_unavailable:{last_error[:80]}"],
                    )
                await asyncio.sleep(0.25 * (attempt + 1))
                continue
            return decision
        return JudgeDecision(accept=False, score=0, risk="high", reason_codes=["judge_unknown_error"])

    @staticmethod
    def _build_prompt(payload: dict[str, Any]) -> str:
        body = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
        return (
            "You are a strict Judge for agent actions.\n"
            "Do NOT propose solutions. Do NOT provide counterfactuals or rules.\n"
            "Return JSON only with keys: "
            '{"accept": true|false, "score": 0-100, "risk": "low|med|high", "reason_codes": ["..."]}\n'
            f"Case:\n{body}"
        )

    async def _call_model(self, prompt: str) -> str:
        """Call Together model with timeout and bounded retries in caller."""
        return await asyncio.wait_for(asyncio.to_thread(self._sync_call_model, prompt), timeout=self._timeout_seconds)

    def _sync_call_model(self, prompt: str) -> str:
        from together import Together  # noqa: PLC0415

        api_key = os.getenv(self._api_key_env)
        client = Together(api_key=api_key) if api_key else Together()
        response = client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": "Return valid JSON only."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.0,
            max_tokens=300,
        )
        choices = getattr(response, "choices", None)
        if not choices:
            msg = "Judge response has no choices"
            raise RuntimeError(msg)
        message = getattr(choices[0], "message", None)
        content = getattr(message, "content", None) if message is not None else None
        if not isinstance(content, str):
            msg = "Judge response has no text payload"
            raise RuntimeError(msg)
        return content

    @staticmethod
    def _parse_decision(raw: str) -> JudgeDecision:
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            start = raw.find("{")
            end = raw.rfind("}") + 1
            if start >= 0 and end > start:
                payload = json.loads(raw[start:end])
            else:
                raise
        try:
            decision = JudgeDecision.model_validate(payload)
        except ValidationError as exc:
            raise ValueError(f"judge_schema_invalid:{exc.errors()[:1]}") from exc
        if decision.risk not in _ALLOWED_RISK:
            raise ValueError(f"judge_risk_invalid:{decision.risk}")
        return decision

