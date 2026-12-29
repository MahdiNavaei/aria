"""LLM configuration models."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

MIN_TEMPERATURE = 0.0
MAX_TEMPERATURE = 2.0


class ModelConfig(BaseModel):
    """Legacy configuration for a single model role."""

    model_name: str
    temperature: float = 0.0
    max_tokens: int | None = None
    base_url: str | None = None
    api_key: str | None = None

    @field_validator("temperature")
    @classmethod
    def _validate_temperature(cls, value: float) -> float:
        if value < MIN_TEMPERATURE or value > MAX_TEMPERATURE:
            msg = f"temperature must be between {MIN_TEMPERATURE} and {MAX_TEMPERATURE}"
            raise ValueError(msg)
        return value


class OllamaModelOptions(BaseModel):
    """Per-model options for Ollama."""

    model_config = ConfigDict(extra="allow")

    temperature: float | None = 0.7
    num_predict: int | None = 2000
    top_p: float | None = None
    top_k: int | None = None
    num_ctx: int | None = None
    num_batch: int | None = None
    num_thread: int | None = None
    num_gpu: int | None = None
    repeat_penalty: float | None = None
    think: bool | Literal["low", "medium", "high"] | None = None

    @field_validator("temperature")
    @classmethod
    def _validate_temperature(cls, value: float | None) -> float | None:
        if value is None:
            return value
        if value < MIN_TEMPERATURE or value > MAX_TEMPERATURE:
            msg = f"temperature must be between {MIN_TEMPERATURE} and {MAX_TEMPERATURE}"
            raise ValueError(msg)
        return value


class OllamaRoleFallbacks(BaseModel):
    """Ordered fallback model names for each logical role."""

    brain: list[str] = Field(default_factory=list)
    brain_persian: list[str] = Field(default_factory=list)
    brain_persian_reasoning: list[str] = Field(default_factory=list)
    coder: list[str] = Field(default_factory=list)
    eye: list[str] = Field(default_factory=list)
    embedding: list[str] = Field(default_factory=list)
    audio: list[str] = Field(default_factory=list)
    ml: list[str] = Field(default_factory=list)

    def for_role(self, role: str) -> list[str]:
        """Return fallback list for a role value from ModelRole."""
        values = getattr(self, role, [])
        return [item for item in values if item]


class OllamaModels(BaseModel):
    """Model names for Ollama roles."""

    brain: str = "aria-brain"
    brain_persian: str | None = None
    brain_persian_reasoning: str | None = None
    coder: str | None = None
    eye: str | None = None
    embedding: str | None = None
    audio: str | None = None
    ml: str | None = None


class OllamaSettings(BaseModel):
    """Ollama-specific settings."""

    base_url: str = "http://localhost:11434"
    models: OllamaModels = Field(default_factory=OllamaModels)
    options: OllamaModelOptions = Field(default_factory=OllamaModelOptions)
    model_options: dict[str, OllamaModelOptions] = Field(default_factory=dict)
    fallbacks: OllamaRoleFallbacks = Field(default_factory=OllamaRoleFallbacks)
    resource_guard: "OllamaResourceGuardSettings" = Field(default_factory=lambda: OllamaResourceGuardSettings())
    startup_warmup: "OllamaStartupWarmupSettings" = Field(
        default_factory=lambda: OllamaStartupWarmupSettings(),
    )


class OllamaResourceGuardSettings(BaseModel):
    """Runtime guardrails to avoid local LLM/VLM resource saturation."""

    enabled: bool = False
    max_concurrent_requests: int = 2
    cpu_max_percent: float = 70.0
    gpu_max_percent: float = 70.0
    poll_interval_seconds: float = 0.5
    sample_interval_seconds: float = 0.15
    max_wait_seconds: float = 20.0
    enforce_hard_cap: bool = True
    require_cpu_signal: bool = True
    require_gpu_signal: bool = True
    allow_when_telemetry_unavailable: bool = False

    @field_validator("max_concurrent_requests")
    @classmethod
    def _validate_max_concurrency(cls, value: int) -> int:
        return max(1, int(value))

    @field_validator("cpu_max_percent", "gpu_max_percent")
    @classmethod
    def _validate_percent(cls, value: float) -> float:
        if value <= 0.0 or value > 100.0:
            msg = "percent thresholds must be in range (0, 100]"
            raise ValueError(msg)
        return float(value)

    @field_validator("poll_interval_seconds", "sample_interval_seconds", "max_wait_seconds")
    @classmethod
    def _validate_positive_seconds(cls, value: float) -> float:
        if float(value) <= 0.0:
            msg = "time thresholds must be > 0"
            raise ValueError(msg)
        return float(value)


class OllamaStartupWarmupSettings(BaseModel):
    """Startup warmup behavior for local Ollama inference models."""

    enabled: bool = True
    run_on_startup: bool = True
    block_startup: bool = False
    include_embedding: bool = True
    include_stt: bool = False
    include_fallback_models: bool = False
    max_models_per_run: int = 8
    per_model_timeout_seconds: float = 90.0
    inter_model_delay_seconds: float = 0.35
    retry_count: int = 1
    use_resource_guard: bool = True
    request_keep_alive: str | int | None = "45m"
    skip_environments: list[str] = Field(default_factory=lambda: ["test"])

    @field_validator("max_models_per_run")
    @classmethod
    def _validate_model_limit(cls, value: int) -> int:
        return max(1, int(value))

    @field_validator("retry_count")
    @classmethod
    def _validate_retry_count(cls, value: int) -> int:
        return max(0, int(value))

    @field_validator("per_model_timeout_seconds", "inter_model_delay_seconds")
    @classmethod
    def _validate_non_negative_seconds(cls, value: float) -> float:
        if float(value) < 0.0:
            msg = "time thresholds must be >= 0"
            raise ValueError(msg)
        return float(value)


class AdaptiveRoutingSettings(BaseModel):
    """Adaptive routing policy driven by runtime feedback."""

    enabled: bool = False
    state_path: str = "data/llm/adaptive_router_state.json"
    min_samples: int = 3
    exploration_rate: float = 0.08
    latency_budget_ms: dict[str, int] = Field(default_factory=lambda: {"default": 4000})


class LLMConfig(BaseModel):
    """Configuration for LLM providers and role assignments."""

    model_config = ConfigDict(extra="ignore")

    provider: Literal["ollama", "openai", "anthropic"] = "ollama"
    models_path: str | None = None

    # Legacy fields
    model_name: str = "aria-brain"
    base_url: str = "http://localhost:11434"
    api_key: str | None = None
    roles: dict[str, ModelConfig] = Field(default_factory=dict)

    # Provider-specific
    ollama: OllamaSettings = Field(default_factory=OllamaSettings)
    adaptive_routing: AdaptiveRoutingSettings = Field(default_factory=AdaptiveRoutingSettings)
