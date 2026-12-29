"""Task and language-aware LLM routing helpers."""

from __future__ import annotations

import re
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from aria.core.llm.base import ModelRole
from aria.core.llm.adaptive_selector import AdaptiveModelSelector
from aria.config import get_settings
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class TaskComplexity(str, Enum):
    """Heuristic complexity classes."""

    TRIVIAL = "trivial"
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"


class TaskType(str, Enum):
    """Detected task families for model routing."""

    CLASSIFICATION = "classification"
    EXTRACTION = "extraction"
    CODING = "coding"
    MATH_LOGIC = "math_logic"
    PLANNING = "planning"
    VISION = "vision"
    AUDIO = "audio"
    GENERAL = "general"


class Language(str, Enum):
    """Prompt language bucket used for FA/EN routing."""

    EN = "en"
    FA = "fa"
    MIXED = "mixed"


class ModelTier(str, Enum):
    """Model tier abstractions independent from providers."""

    TINY = "tiny"
    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"


class ReliabilityMode(str, Enum):
    """Reliability posture requested by caller."""

    FAST = "fast"
    BALANCED = "balanced"
    HIGH = "high"


class RoutingDecision(BaseModel):
    """Routing decision output for one task."""

    task_complexity: TaskComplexity
    task_type: TaskType
    language: Language
    reliability_mode: ReliabilityMode = ReliabilityMode.BALANCED
    selected_tier: ModelTier
    selected_model: str
    selected_role: ModelRole
    estimated_latency_ms: int
    reason: str
    fallback_model: str | None = None
    fallback_models: list[str] = Field(default_factory=list)


class ComplexityClassifier:
    """Fast heuristic classifier for routing."""

    TRIVIAL_PATTERNS = (
        "classify",
        "extract",
        "parse",
        "select",
        "yes or no",
        "true or false",
        "label",
        "categorize",
    )
    SIMPLE_PATTERNS = (
        "summarize",
        "describe",
        "what is",
        "define",
    )
    COMPLEX_PATTERNS = (
        "plan",
        "analyze",
        "compare",
        "step by step",
        "reason",
        "multi",
    )
    CODING_PATTERNS = (
        "code",
        "python",
        "javascript",
        "typescript",
        "sql",
        "debug",
        "bug",
        "refactor",
        "regex",
        "function",
    )
    MATH_LOGIC_PATTERNS = (
        "solve",
        "equation",
        "integral",
        "derivative",
        "proof",
        "theorem",
        "matrix",
        "probability",
        "logic",
        "syllogism",
        "ریاضی",
        "معادله",
        "انتگرال",
        "مشتق",
        "منطق",
        "برهان",
    )
    PLANNING_PATTERNS = (
        "plan",
        "roadmap",
        "strategy",
        "workflow",
        "checklist",
        "program",
        "schedule",
        "برنامه",
        "برنامه‌ریزی",
        "نقشه راه",
    )
    VISION_PATTERNS = (
        "screenshot",
        "image",
        "ocr",
        "vision",
        "ui",
        "element",
        "screen",
        "تصویر",
        "اسکرین",
        "اسکرین‌شات",
    )
    AUDIO_PATTERNS = (
        "audio",
        "voice",
        "speech",
        "transcribe",
        "stt",
        "wav",
        "mp3",
        "صوت",
        "صدا",
        "گفتار",
        "رونویسی",
    )
    _PERSIAN_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F]")

    def detect_language(self, task: str) -> Language:
        """Detect a coarse prompt language bucket."""
        if not task.strip():
            return Language.EN
        has_fa = bool(self._PERSIAN_RE.search(task))
        has_en = bool(re.search(r"[A-Za-z]", task))
        if has_fa and has_en:
            return Language.MIXED
        if has_fa:
            return Language.FA
        return Language.EN

    def detect_task_type(self, task: str) -> TaskType:
        """Detect task family from lexical cues."""
        lowered = task.lower().strip()
        if any(pattern in lowered for pattern in self.CODING_PATTERNS):
            return TaskType.CODING
        if any(pattern in lowered for pattern in self.MATH_LOGIC_PATTERNS):
            return TaskType.MATH_LOGIC
        if any(pattern in lowered for pattern in self.PLANNING_PATTERNS):
            return TaskType.PLANNING
        if any(pattern in lowered for pattern in self.VISION_PATTERNS):
            return TaskType.VISION
        if any(pattern in lowered for pattern in self.AUDIO_PATTERNS):
            return TaskType.AUDIO
        if any(pattern in lowered for pattern in self.TRIVIAL_PATTERNS):
            return TaskType.CLASSIFICATION
        if any(pattern in lowered for pattern in self.SIMPLE_PATTERNS):
            return TaskType.EXTRACTION
        return TaskType.GENERAL

    async def classify_complexity(
        self,
        task: str,
        task_type: TaskType,
        context: dict[str, Any] | None = None,
    ) -> TaskComplexity:
        """Classify task complexity from text+context."""
        lowered = task.lower().strip()

        if task_type in {TaskType.CLASSIFICATION, TaskType.EXTRACTION}:
            if len(lowered) < 80:
                return TaskComplexity.TRIVIAL
            return TaskComplexity.SIMPLE

        if task_type in {TaskType.CODING, TaskType.MATH_LOGIC, TaskType.PLANNING}:
            if len(lowered) >= 180:
                return TaskComplexity.COMPLEX
            return TaskComplexity.MODERATE

        if task_type in {TaskType.VISION, TaskType.AUDIO}:
            return TaskComplexity.MODERATE

        if any(pattern in lowered for pattern in self.COMPLEX_PATTERNS):
            return TaskComplexity.COMPLEX

        weight = len(lowered)
        if context:
            weight += int(context.get("history_len", 0)) * 10
            if context.get("requires_reasoning"):
                weight += 100

        if weight < 80:
            return TaskComplexity.SIMPLE
        if weight < 220:
            return TaskComplexity.MODERATE
        return TaskComplexity.COMPLEX


class LLMRouter:
    """Route tasks to an appropriate model tier and role."""

    DEFAULT_TIER_TO_MODEL = {
        ModelTier.TINY: "tinyllama",
        ModelTier.SMALL: "phi-3-mini",
        ModelTier.MEDIUM: "qwen3-7b",
        ModelTier.LARGE: "gpt-4o-mini",
    }
    COMPLEXITY_TO_TIER = {
        TaskComplexity.TRIVIAL: ModelTier.TINY,
        TaskComplexity.SIMPLE: ModelTier.SMALL,
        TaskComplexity.MODERATE: ModelTier.MEDIUM,
        TaskComplexity.COMPLEX: ModelTier.MEDIUM,
    }
    TASK_TO_TIER = {
        TaskType.CLASSIFICATION: ModelTier.TINY,
        TaskType.EXTRACTION: ModelTier.SMALL,
        TaskType.CODING: ModelTier.MEDIUM,
        TaskType.MATH_LOGIC: ModelTier.MEDIUM,
        TaskType.PLANNING: ModelTier.MEDIUM,
        TaskType.VISION: ModelTier.MEDIUM,
        TaskType.AUDIO: ModelTier.MEDIUM,
        TaskType.GENERAL: ModelTier.MEDIUM,
    }
    TIER_TO_ROLE = {
        ModelTier.TINY: ModelRole.ML,
        ModelTier.SMALL: ModelRole.BRAIN_PERSIAN,
        ModelTier.MEDIUM: ModelRole.BRAIN,
        ModelTier.LARGE: ModelRole.BRAIN,
    }
    ESTIMATED_LATENCY = {
        ModelTier.TINY: 120,
        ModelTier.SMALL: 320,
        ModelTier.MEDIUM: 850,
        ModelTier.LARGE: 2000,
    }

    def __init__(self, allow_cloud: bool = False) -> None:
        self._allow_cloud = allow_cloud
        self._classifier = ComplexityClassifier()
        self._tier_to_model = dict(self.DEFAULT_TIER_TO_MODEL)
        self._role_to_model: dict[ModelRole, str] = {}
        self._role_fallbacks: dict[ModelRole, list[str]] = {}
        self._load_config_overrides()
        self._load_llm_model_overrides()
        self._selector = self._build_selector()

    async def route(
        self,
        task: str,
        context: dict[str, Any] | None = None,
        reliability_mode: ReliabilityMode | str | None = None,
    ) -> RoutingDecision:
        """Route one task into tier/model/role."""
        context = dict(context or {})
        requested_mode = (
            reliability_mode
            if reliability_mode is not None
            else context.get("reliability_mode")
        )
        mode: ReliabilityMode
        if isinstance(requested_mode, ReliabilityMode):
            mode = requested_mode
        elif isinstance(requested_mode, str):
            normalized = requested_mode.strip().lower()
            mapping = {
                "fast": ReliabilityMode.FAST,
                "balanced": ReliabilityMode.BALANCED,
                "high": ReliabilityMode.HIGH,
            }
            mode = mapping.get(normalized, ReliabilityMode.BALANCED)
        else:
            mode = ReliabilityMode.BALANCED

        language = self._classifier.detect_language(task)
        task_type = self._classifier.detect_task_type(task)
        complexity = await self._classifier.classify_complexity(task, task_type, context)

        tier = self.TASK_TO_TIER.get(task_type, self.COMPLEXITY_TO_TIER[complexity])
        if complexity == TaskComplexity.TRIVIAL and tier == ModelTier.MEDIUM:
            tier = ModelTier.SMALL
        if complexity == TaskComplexity.COMPLEX and self._allow_cloud:
            tier = ModelTier.LARGE
        if mode == ReliabilityMode.HIGH:
            if tier in {ModelTier.TINY, ModelTier.SMALL}:
                tier = ModelTier.MEDIUM
            if self._allow_cloud and task_type in {
                TaskType.CODING,
                TaskType.MATH_LOGIC,
                TaskType.PLANNING,
            }:
                tier = ModelTier.LARGE
        elif mode == ReliabilityMode.FAST and tier == ModelTier.LARGE:
            tier = ModelTier.MEDIUM

        selected_role = self._select_role(task_type, language, tier)
        default_model = self._resolve_model(selected_role, tier)
        candidate_models = self._build_candidate_models(selected_role, default_model)
        selected_model = self._selector.select(
            candidates=candidate_models,
            task_type=task_type,
            language=language,
        )
        fallback_models = [item for item in candidate_models if item != selected_model]
        fallback_model = fallback_models[0] if fallback_models else None

        decision = RoutingDecision(
            task_complexity=complexity,
            task_type=task_type,
            language=language,
            reliability_mode=mode,
            selected_tier=tier,
            selected_model=selected_model,
            selected_role=selected_role,
            estimated_latency_ms=self.ESTIMATED_LATENCY[tier],
            reason=(
                f"type={task_type.value}, language={language.value}, mode={mode.value}, "
                f"complexity={complexity.value} -> tier={tier.value}, role={selected_role.value}"
            ),
            fallback_model=fallback_model,
            fallback_models=fallback_models,
        )

        logger.debug(
            "LLM router decision",
            task_type=task_type.value,
            language=language.value,
            reliability_mode=mode.value,
            complexity=complexity.value,
            tier=tier.value,
            model=selected_model,
            role=selected_role.value,
            fallback_models=fallback_models,
        )
        return decision

    def observe_outcome(
        self,
        *,
        model: str,
        task_type: TaskType,
        language: Language,
        success: bool,
        latency_ms: int,
        quality: float | None = None,
    ) -> None:
        """Record routing outcome for adaptive selector."""
        self._selector.observe(
            model=model,
            task_type=task_type,
            language=language,
            success=success,
            latency_ms=latency_ms,
            quality=quality,
        )

    def _select_role(self, task_type: TaskType, language: Language, tier: ModelTier) -> ModelRole:
        """Select runtime role from task family + language."""
        if task_type == TaskType.CODING:
            return ModelRole.CODER
        if task_type == TaskType.VISION:
            return ModelRole.EYE
        if task_type == TaskType.AUDIO:
            return ModelRole.AUDIO
        if task_type == TaskType.CLASSIFICATION and language == Language.EN:
            return ModelRole.ML
        if language in {Language.FA, Language.MIXED}:
            if task_type in {TaskType.MATH_LOGIC, TaskType.PLANNING}:
                return ModelRole.BRAIN_PERSIAN_REASONING
            return ModelRole.BRAIN_PERSIAN
        if tier == ModelTier.TINY:
            return ModelRole.ML
        return ModelRole.BRAIN

    def _resolve_model(self, role: ModelRole, tier: ModelTier) -> str:
        """Resolve model name for role, fallback to tier mapping."""
        role_model = self._role_to_model.get(role)
        if role_model:
            return role_model
        return self._tier_to_model[tier]

    def _resolve_fallbacks(self, role: ModelRole, selected_model: str) -> list[str]:
        """Resolve ordered fallback models for selected role."""
        raw = self._role_fallbacks.get(role, [])
        deduped: list[str] = []
        for model in raw:
            normalized = model.strip()
            if not normalized or normalized == selected_model or normalized in deduped:
                continue
            deduped.append(normalized)
        return deduped

    def _build_candidate_models(self, role: ModelRole, selected_model: str) -> list[str]:
        """Build ordered candidate list for adaptive selection."""
        return [selected_model, *self._resolve_fallbacks(role, selected_model)]

    def _build_selector(self) -> AdaptiveModelSelector:
        """Build adaptive selector from configuration."""
        cfg = get_settings().llm.adaptive_routing
        return AdaptiveModelSelector(
            enabled=cfg.enabled,
            state_path=cfg.state_path,
            min_samples=cfg.min_samples,
            exploration_rate=cfg.exploration_rate,
            latency_budget_ms=cfg.latency_budget_ms,
        )

    def _load_config_overrides(self) -> None:
        """Best-effort override from config/llm_optimization.yaml."""
        path = Path("config") / "llm_optimization.yaml"
        if not path.exists():
            return
        try:
            import yaml  # noqa: PLC0415

            payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            tiers = payload.get("llm_optimization", {}).get("tiers", {})
            mapping = {
                "tiny": ModelTier.TINY,
                "small": ModelTier.SMALL,
                "medium": ModelTier.MEDIUM,
                "large": ModelTier.LARGE,
            }
            for key, tier in mapping.items():
                models = tiers.get(key, {}).get("models")
                if isinstance(models, list) and models:
                    self._tier_to_model[tier] = str(models[0])

            routing_task_types = (
                payload.get("llm_optimization", {}).get("routing", {}).get("task_types", {})
            )
            task_mapping = {
                "classification": TaskType.CLASSIFICATION,
                "extraction": TaskType.EXTRACTION,
                "coding": TaskType.CODING,
                "math_logic": TaskType.MATH_LOGIC,
                "planning": TaskType.PLANNING,
                "vision": TaskType.VISION,
                "audio": TaskType.AUDIO,
                "general": TaskType.GENERAL,
            }
            for key, task_type in task_mapping.items():
                configured_tier = routing_task_types.get(key)
                if not isinstance(configured_tier, str):
                    continue
                normalized = configured_tier.lower().strip()
                if normalized in mapping:
                    self.TASK_TO_TIER[task_type] = mapping[normalized]
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to load llm_optimization overrides", error=str(exc))

    def _load_llm_model_overrides(self) -> None:
        """Best-effort model aliases and fallbacks from config/llm.yaml."""
        path = Path("config") / "llm.yaml"
        if not path.exists():
            return
        try:
            import yaml  # noqa: PLC0415

            payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            ollama = payload.get("llm", {}).get("ollama", {})
            models = ollama.get("models", {})
            role_map = {
                ModelRole.BRAIN: "brain",
                ModelRole.BRAIN_PERSIAN: "brain_persian",
                ModelRole.BRAIN_PERSIAN_REASONING: "brain_persian_reasoning",
                ModelRole.CODER: "coder",
                ModelRole.EYE: "eye",
                ModelRole.ML: "ml",
                ModelRole.AUDIO: "audio",
            }
            for role, key in role_map.items():
                value = models.get(key)
                if isinstance(value, str) and value.strip():
                    self._role_to_model[role] = value.strip()

            fallback_source = ollama.get("fallbacks", {})
            for role, key in role_map.items():
                raw = fallback_source.get(key, [])
                if not isinstance(raw, list):
                    continue
                cleaned = [
                    str(item).strip() for item in raw if isinstance(item, str) and str(item).strip()
                ]
                self._role_fallbacks[role] = cleaned
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to load llm model overrides", error=str(exc))


_router: LLMRouter | None = None


def get_llm_router() -> LLMRouter:
    """Return singleton LLM router."""
    global _router  # noqa: PLW0603
    if _router is None:
        _router = LLMRouter()
    return _router
