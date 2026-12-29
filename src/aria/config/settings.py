"""Application settings loader for ARIA."""

from __future__ import annotations

import json
import os
import re
import shlex
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

if TYPE_CHECKING:
    from pydantic_settings import PydanticBaseSettingsSource

from aria.config.api import APIConfig
from aria.config.eye import EyeConfig
from aria.config.event_bus import EventBusConfig
from aria.config.hand import HandConfig
from aria.config.job_apply import JobApplyConfig
from aria.config.kafka import KafkaConfig
from aria.config.learning import LearningConfig
from aria.config.learning_artifacts import LearningArtifactsConfig
from aria.config.llm import LLMConfig
from aria.config.mcp import MCPConfig
from aria.config.matching import MatchingConfig
from aria.config.memory import MemoryConfig
from aria.config.policy_wall import PolicyWallConfig
from aria.config.redis import RedisConfig
from aria.config.safety import SafetyConfig
from aria.config.teacher_judge import TeacherJudgeConfig
from aria.config.tooling_execution import ToolingExecutionConfig
from aria.config.ui import UIConfig
from aria.config.vendor import VendorConfig
from aria.config.voice import VoiceConfig
from aria.config.outcome_tracking import OutcomeTrackingConfig, AnalyticsConfig as BIAnalyticsConfig
from aria.config.user_context import UserContextConfig


def _project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _load_yaml_file(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _load_yaml_settings() -> dict[str, Any]:
    root = _project_root()
    config_dir = root / "config"
    base = _load_yaml_file(config_dir / "default.yaml")
    memory = _load_yaml_file(config_dir / "memory.yaml")
    llm = _load_yaml_file(config_dir / "llm.yaml")
    matching = _load_yaml_file(config_dir / "matching.yaml")
    eye = _load_yaml_file(config_dir / "eye.yaml")
    hand = _load_yaml_file(config_dir / "hand.yaml")
    job_apply = _load_yaml_file(config_dir / "job_apply.yaml")
    learning = _load_yaml_file(config_dir / "learning.yaml")
    ui = _load_yaml_file(config_dir / "ui.yaml")
    api = _load_yaml_file(config_dir / "api.yaml")
    event_bus = _load_yaml_file(config_dir / "event_bus.yaml")
    voice = _load_yaml_file(config_dir / "voice.yaml")
    safety = _load_yaml_file(config_dir / "safety.yaml")
    tooling_execution = _load_yaml_file(config_dir / "tooling_execution.yaml")
    learning_artifacts = _load_yaml_file(config_dir / "learning_artifacts.yaml")
    policy_wall = _load_yaml_file(config_dir / "policy_wall.yaml")
    teacher_judge = _load_yaml_file(config_dir / "teacher_judge.yaml")
    vendor = _load_yaml_file(config_dir / "vendor.yaml")
    outcome_tracking = _load_yaml_file(config_dir / "outcome_tracking.yaml")
    analytics_cfg = _load_yaml_file(config_dir / "analytics.yaml")
    user_context_cfg = _load_yaml_file(config_dir / "user_context.yaml")
    mcp_cfg = _load_yaml_file(config_dir / "mcp.yaml")
    base = _deep_merge(base, memory)
    base = _deep_merge(base, llm)
    base = _deep_merge(base, matching)
    base = _deep_merge(base, eye)
    base = _deep_merge(base, hand)
    base = _deep_merge(base, job_apply)
    base = _deep_merge(base, learning)
    base = _deep_merge(base, ui)
    base = _deep_merge(base, api)
    base = _deep_merge(base, event_bus)
    base = _deep_merge(base, voice)
    base = _deep_merge(base, safety)
    base = _deep_merge(base, tooling_execution)
    base = _deep_merge(base, learning_artifacts)
    base = _deep_merge(base, policy_wall)
    base = _deep_merge(base, teacher_judge)
    base = _deep_merge(base, vendor)
    base = _deep_merge(base, outcome_tracking)
    base = _deep_merge(base, analytics_cfg)
    base = _deep_merge(base, user_context_cfg)
    base = _deep_merge(base, mcp_cfg)
    env_name = os.getenv("ARIA_ENV", "development")
    env_config = _load_yaml_file(config_dir / f"{env_name}.yaml")
    return _deep_merge(base, env_config)


def _read_dotenv(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    data: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        data[key.strip()] = value.strip().strip('"').strip("'")
    return data


def _parse_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(value: str, default: int) -> int:
    try:
        return int(value)
    except ValueError:
        return default


def _parse_float(value: str, default: float) -> float:
    try:
        return float(value)
    except ValueError:
        return default


def _env_overrides() -> dict[str, Any]:  # noqa: C901, PLR0912, PLR0915
    root = _project_root()
    env = _read_dotenv(root / ".env")
    env.update(os.environ)

    data: dict[str, Any] = {}

    if "ARIA_ENV" in env:
        data["env"] = env["ARIA_ENV"]
    if "ARIA_DEBUG" in env:
        data["debug"] = _parse_bool(env["ARIA_DEBUG"])
    if "ARIA_EVENT_BUS_BACKEND" in env:
        data.setdefault("event_bus", {})["backend"] = env["ARIA_EVENT_BUS_BACKEND"]

    if any(key.startswith("KAFKA_") for key in env):
        kafka: dict[str, Any] = {}
        if "KAFKA_BOOTSTRAP_SERVERS" in env:
            kafka["bootstrap_servers"] = [
                item.strip()
                for item in env["KAFKA_BOOTSTRAP_SERVERS"].split(",")
                if item.strip()
            ]
        if "KAFKA_CONSUMER_GROUP" in env:
            kafka["consumer_group"] = env["KAFKA_CONSUMER_GROUP"]
        if "KAFKA_AUTO_OFFSET_RESET" in env:
            kafka["auto_offset_reset"] = env["KAFKA_AUTO_OFFSET_RESET"]
        if "KAFKA_SCHEMA_REGISTRY_URL" in env:
            kafka["schema_registry_url"] = env["KAFKA_SCHEMA_REGISTRY_URL"].strip()
        if "KAFKA_SCHEMA_COMPATIBILITY_DEFAULT" in env:
            kafka["schema_compatibility_default"] = env[
                "KAFKA_SCHEMA_COMPATIBILITY_DEFAULT"
            ].strip()
        if "KAFKA_SCHEMA_COMPATIBILITY_SENSITIVE" in env:
            kafka["schema_compatibility_sensitive"] = env[
                "KAFKA_SCHEMA_COMPATIBILITY_SENSITIVE"
            ].strip()
        if "KAFKA_ENVELOPE_STRICT_MODE" in env:
            kafka["envelope_strict_mode"] = _parse_bool(env["KAFKA_ENVELOPE_STRICT_MODE"])
        if "KAFKA_ALLOW_LEGACY_ENVELOPE" in env:
            kafka["allow_legacy_envelope"] = _parse_bool(env["KAFKA_ALLOW_LEGACY_ENVELOPE"])
        if kafka:
            data["kafka"] = kafka

    if any(
        key in env
        for key in (
            "ARIA_MODE",
            "TEACHER_ENABLED",
            "TEACHER_MODE",
            "TEACHER_MAX_CALLS_PER_RUN",
            "TEACHER_TIMEOUT_SECONDS",
            "TEACHER_BUDGET_TOKENS_PER_RUN",
            "JUDGE_ENABLED",
            "JUDGE_MODE",
            "JUDGE_MAX_CALLS_PER_RUN",
            "JUDGE_TIMEOUT_SECONDS",
            "JUDGE_BUDGET_TOKENS_PER_RUN",
            "HIGH_IMPACT_REQUIRES_USER_CONFIRM",
            "IRREVERSIBLE_REQUIRES_JUDGE",
            "LEARNING_APPLY_MODE",
            "RETRY_ORDERED_ENABLED",
            "RETRY_ORDERED_MARKER_TTL_SECONDS",
            "RETRY_ORDERED_MAX_PENDING_EVENTS",
        )
    ):
        teacher_judge: dict[str, Any] = {}
        if "ARIA_MODE" in env:
            teacher_judge["aria_mode"] = env["ARIA_MODE"].strip().lower()
        if "HIGH_IMPACT_REQUIRES_USER_CONFIRM" in env:
            teacher_judge["high_impact_requires_user_confirm"] = _parse_bool(
                env["HIGH_IMPACT_REQUIRES_USER_CONFIRM"],
            )
        if "IRREVERSIBLE_REQUIRES_JUDGE" in env:
            teacher_judge["irreversible_requires_judge"] = _parse_bool(
                env["IRREVERSIBLE_REQUIRES_JUDGE"],
            )

        teacher_cfg: dict[str, Any] = {}
        if "TEACHER_ENABLED" in env:
            teacher_cfg["enabled"] = _parse_bool(env["TEACHER_ENABLED"])
        if "TEACHER_MODE" in env:
            teacher_cfg["mode"] = env["TEACHER_MODE"].strip().lower()
        if "TEACHER_MAX_CALLS_PER_RUN" in env:
            teacher_cfg["max_calls_per_run"] = _parse_int(env["TEACHER_MAX_CALLS_PER_RUN"], 2)
        if "TEACHER_TIMEOUT_SECONDS" in env:
            teacher_cfg["timeout_seconds"] = _parse_float(env["TEACHER_TIMEOUT_SECONDS"], 20.0)
        if "TEACHER_BUDGET_TOKENS_PER_RUN" in env:
            teacher_cfg["budget_tokens_per_run"] = _parse_int(env["TEACHER_BUDGET_TOKENS_PER_RUN"], 6000)
        if teacher_cfg:
            teacher_judge["teacher"] = teacher_cfg

        judge_cfg: dict[str, Any] = {}
        if "JUDGE_ENABLED" in env:
            judge_cfg["enabled"] = _parse_bool(env["JUDGE_ENABLED"])
        if "JUDGE_MODE" in env:
            judge_cfg["mode"] = env["JUDGE_MODE"].strip().lower()
        if "JUDGE_MAX_CALLS_PER_RUN" in env:
            judge_cfg["max_calls_per_run"] = _parse_int(env["JUDGE_MAX_CALLS_PER_RUN"], 1)
        if "JUDGE_TIMEOUT_SECONDS" in env:
            judge_cfg["timeout_seconds"] = _parse_float(env["JUDGE_TIMEOUT_SECONDS"], 20.0)
        if "JUDGE_BUDGET_TOKENS_PER_RUN" in env:
            judge_cfg["budget_tokens_per_run"] = _parse_int(env["JUDGE_BUDGET_TOKENS_PER_RUN"], 3000)
        if judge_cfg:
            teacher_judge["judge"] = judge_cfg

        learning_cfg: dict[str, Any] = {}
        if "LEARNING_APPLY_MODE" in env:
            learning_cfg["apply_mode"] = env["LEARNING_APPLY_MODE"].strip().lower()
        if learning_cfg:
            teacher_judge["learning"] = learning_cfg

        retry_cfg: dict[str, Any] = {}
        if "RETRY_ORDERED_ENABLED" in env:
            retry_cfg["enabled"] = _parse_bool(env["RETRY_ORDERED_ENABLED"])
        if "RETRY_ORDERED_MARKER_TTL_SECONDS" in env:
            retry_cfg["marker_ttl_seconds"] = _parse_int(env["RETRY_ORDERED_MARKER_TTL_SECONDS"], 600)
        if "RETRY_ORDERED_MAX_PENDING_EVENTS" in env:
            retry_cfg["max_pending_events"] = _parse_int(env["RETRY_ORDERED_MAX_PENDING_EVENTS"], 256)
        if retry_cfg:
            teacher_judge["retry"] = retry_cfg

        if teacher_judge:
            data["teacher_judge"] = teacher_judge

    if any(
        key in env
        for key in (
            "TOOLING_EVIDENCE_REQUIRED",
            "TOOLING_SANDBOX_ENABLED",
            "TOOLING_SANDBOX_MODE",
            "TOOLING_SANDBOX_FAIL_CLOSED",
            "TOOLING_SANDBOX_NETWORK_ALLOWLIST_DOMAINS",
            "TOOLING_TRUST_ENABLED",
            "TOOLING_TRUST_REGISTRY_PATH",
            "TOOLING_TRUST_UNKNOWN_DEFAULT_SCORE",
            "TOOLING_REMOTE_RUNNER_ENABLED",
            "TOOLING_REMOTE_RUNNER_ENDPOINT",
            "TOOLING_REMOTE_RUNNER_REQUIRE_MTLS",
            "TOOLING_REMOTE_RUNNER_ENFORCE_ALLOWLIST_IN_PRODUCTION",
            "TOOLING_REMOTE_RUNNER_DISABLE_WHEN_ALLOWLIST_MISSING",
            "TOOLING_REMOTE_RUNNER_EXPECTED_IDENTITY",
            "TOOLING_REMOTE_RUNNER_CLIENT_CERT_PATH",
            "TOOLING_REMOTE_RUNNER_CLIENT_KEY_PATH",
            "TOOLING_REMOTE_RUNNER_CA_CERT_PATH",
            "TOOLING_REMOTE_RUNNER_ALLOWED_IDENTITIES",
        )
    ):
        tooling_execution: dict[str, Any] = {}
        evidence_cfg: dict[str, Any] = {}
        sandbox_cfg: dict[str, Any] = {}
        trust_cfg: dict[str, Any] = {}
        remote_cfg: dict[str, Any] = {}

        if "TOOLING_EVIDENCE_REQUIRED" in env:
            evidence_cfg["required_for_external_actions"] = _parse_bool(env["TOOLING_EVIDENCE_REQUIRED"])

        if "TOOLING_SANDBOX_ENABLED" in env:
            sandbox_cfg["enabled"] = _parse_bool(env["TOOLING_SANDBOX_ENABLED"])
        if "TOOLING_SANDBOX_MODE" in env:
            sandbox_cfg["mode"] = env["TOOLING_SANDBOX_MODE"].strip().lower() or "container"
        if "TOOLING_SANDBOX_FAIL_CLOSED" in env:
            sandbox_cfg["fail_closed"] = _parse_bool(env["TOOLING_SANDBOX_FAIL_CLOSED"])
        if "TOOLING_SANDBOX_NETWORK_ALLOWLIST_DOMAINS" in env:
            sandbox_cfg["network_allowlist_domains"] = [
                item.strip()
                for item in env["TOOLING_SANDBOX_NETWORK_ALLOWLIST_DOMAINS"].split(",")
                if item.strip()
            ]

        if "TOOLING_TRUST_ENABLED" in env:
            trust_cfg["enabled"] = _parse_bool(env["TOOLING_TRUST_ENABLED"])
        if "TOOLING_TRUST_REGISTRY_PATH" in env:
            trust_cfg["registry_path"] = env["TOOLING_TRUST_REGISTRY_PATH"].strip()
        if "TOOLING_TRUST_UNKNOWN_DEFAULT_SCORE" in env:
            trust_cfg["unknown_default_score"] = _parse_float(env["TOOLING_TRUST_UNKNOWN_DEFAULT_SCORE"], 0.25)

        if "TOOLING_REMOTE_RUNNER_ENABLED" in env:
            remote_cfg["enabled"] = _parse_bool(env["TOOLING_REMOTE_RUNNER_ENABLED"])
        if "TOOLING_REMOTE_RUNNER_ENDPOINT" in env:
            remote_cfg["endpoint"] = env["TOOLING_REMOTE_RUNNER_ENDPOINT"].strip()
        if "TOOLING_REMOTE_RUNNER_REQUIRE_MTLS" in env:
            remote_cfg["require_mtls"] = _parse_bool(env["TOOLING_REMOTE_RUNNER_REQUIRE_MTLS"])
        if "TOOLING_REMOTE_RUNNER_ENFORCE_ALLOWLIST_IN_PRODUCTION" in env:
            remote_cfg["enforce_allowlist_in_production"] = _parse_bool(
                env["TOOLING_REMOTE_RUNNER_ENFORCE_ALLOWLIST_IN_PRODUCTION"],
            )
        if "TOOLING_REMOTE_RUNNER_DISABLE_WHEN_ALLOWLIST_MISSING" in env:
            remote_cfg["disable_when_allowlist_missing"] = _parse_bool(
                env["TOOLING_REMOTE_RUNNER_DISABLE_WHEN_ALLOWLIST_MISSING"],
            )
        if "TOOLING_REMOTE_RUNNER_EXPECTED_IDENTITY" in env:
            remote_cfg["expected_runner_identity"] = env["TOOLING_REMOTE_RUNNER_EXPECTED_IDENTITY"].strip()
        if "TOOLING_REMOTE_RUNNER_CLIENT_CERT_PATH" in env:
            remote_cfg["mtls_client_cert_path"] = env["TOOLING_REMOTE_RUNNER_CLIENT_CERT_PATH"].strip()
        if "TOOLING_REMOTE_RUNNER_CLIENT_KEY_PATH" in env:
            remote_cfg["mtls_client_key_path"] = env["TOOLING_REMOTE_RUNNER_CLIENT_KEY_PATH"].strip()
        if "TOOLING_REMOTE_RUNNER_CA_CERT_PATH" in env:
            remote_cfg["mtls_ca_cert_path"] = env["TOOLING_REMOTE_RUNNER_CA_CERT_PATH"].strip()
        if "TOOLING_REMOTE_RUNNER_ALLOWED_IDENTITIES" in env:
            remote_cfg["allowed_runner_identities"] = [
                item.strip()
                for item in env["TOOLING_REMOTE_RUNNER_ALLOWED_IDENTITIES"].split(",")
                if item.strip()
            ]

        if evidence_cfg:
            tooling_execution["evidence"] = evidence_cfg
        if sandbox_cfg:
            tooling_execution["sandbox"] = sandbox_cfg
        if trust_cfg:
            tooling_execution["trust"] = trust_cfg
        if remote_cfg:
            tooling_execution["remote_runner"] = remote_cfg
        if tooling_execution:
            data["tooling_execution"] = tooling_execution

    if any(
        key in env
        for key in (
            "LEARNING_ARTIFACTS_ENABLED",
            "LEARNING_ARTIFACTS_AUTO_APPLY_IN_PRODUCTION",
            "LEARNING_ARTIFACTS_DEFAULT_APPLY_MODE",
            "LEARNING_ARTIFACTS_JUDGE_SCORE_THRESHOLD",
            "LEARNING_ARTIFACTS_SIGNING_ENABLED",
            "LEARNING_ARTIFACTS_SIGNING_REQUIRED_IN_PRODUCTION",
            "LEARNING_ARTIFACTS_SIGNING_KEY_URI_ENV",
            "LEARNING_ARTIFACTS_REQUIRE_CANARY_BEFORE_PROMOTE",
            "LEARNING_ARTIFACTS_REQUIRE_EVAL_GREEN_BEFORE_CANARY",
            "LEARNING_ARTIFACTS_REMOTE_RUNNER_REQUIRE_MTLS",
            "LEARNING_ARTIFACTS_REMOTE_RUNNER_ALLOWED_IDENTITIES",
            "LEARNING_ARTIFACTS_REGISTRY_BACKEND_MODE",
            "LEARNING_ARTIFACTS_BREAK_GLASS_MAX_TTL_MINUTES",
        )
    ):
        learning_artifacts: dict[str, Any] = {}
        signing_cfg: dict[str, Any] = {}
        remote_cfg: dict[str, Any] = {}
        registry_cfg: dict[str, Any] = {}
        break_glass_cfg: dict[str, Any] = {}

        if "LEARNING_ARTIFACTS_ENABLED" in env:
            learning_artifacts["enabled"] = _parse_bool(env["LEARNING_ARTIFACTS_ENABLED"])
        if "LEARNING_ARTIFACTS_AUTO_APPLY_IN_PRODUCTION" in env:
            learning_artifacts["auto_apply_in_production"] = _parse_bool(
                env["LEARNING_ARTIFACTS_AUTO_APPLY_IN_PRODUCTION"],
            )
        if "LEARNING_ARTIFACTS_DEFAULT_APPLY_MODE" in env:
            learning_artifacts["default_apply_mode"] = (
                env["LEARNING_ARTIFACTS_DEFAULT_APPLY_MODE"].strip().lower()
            )
        if "LEARNING_ARTIFACTS_JUDGE_SCORE_THRESHOLD" in env:
            learning_artifacts["judge_score_threshold"] = _parse_int(
                env["LEARNING_ARTIFACTS_JUDGE_SCORE_THRESHOLD"],
                85,
            )
        if "LEARNING_ARTIFACTS_REQUIRE_CANARY_BEFORE_PROMOTE" in env:
            learning_artifacts["require_canary_before_promote"] = _parse_bool(
                env["LEARNING_ARTIFACTS_REQUIRE_CANARY_BEFORE_PROMOTE"],
            )
        if "LEARNING_ARTIFACTS_REQUIRE_EVAL_GREEN_BEFORE_CANARY" in env:
            learning_artifacts["require_eval_green_before_canary"] = _parse_bool(
                env["LEARNING_ARTIFACTS_REQUIRE_EVAL_GREEN_BEFORE_CANARY"],
            )

        if "LEARNING_ARTIFACTS_SIGNING_ENABLED" in env:
            signing_cfg["enabled"] = _parse_bool(env["LEARNING_ARTIFACTS_SIGNING_ENABLED"])
        if "LEARNING_ARTIFACTS_SIGNING_REQUIRED_IN_PRODUCTION" in env:
            signing_cfg["required_in_production"] = _parse_bool(
                env["LEARNING_ARTIFACTS_SIGNING_REQUIRED_IN_PRODUCTION"],
            )
        if "LEARNING_ARTIFACTS_SIGNING_KEY_URI_ENV" in env:
            signing_cfg["signing_key_uri_env"] = env["LEARNING_ARTIFACTS_SIGNING_KEY_URI_ENV"].strip()
        if signing_cfg:
            learning_artifacts["signing"] = signing_cfg

        if "LEARNING_ARTIFACTS_REMOTE_RUNNER_REQUIRE_MTLS" in env:
            remote_cfg["require_mtls"] = _parse_bool(
                env["LEARNING_ARTIFACTS_REMOTE_RUNNER_REQUIRE_MTLS"],
            )
        if "LEARNING_ARTIFACTS_REMOTE_RUNNER_ALLOWED_IDENTITIES" in env:
            remote_cfg["allowed_runner_identities"] = [
                item.strip()
                for item in env["LEARNING_ARTIFACTS_REMOTE_RUNNER_ALLOWED_IDENTITIES"].split(",")
                if item.strip()
            ]
        if remote_cfg:
            learning_artifacts["remote_runner_security"] = remote_cfg

        if "LEARNING_ARTIFACTS_REGISTRY_BACKEND_MODE" in env:
            registry_cfg["backend_mode"] = env["LEARNING_ARTIFACTS_REGISTRY_BACKEND_MODE"].strip().lower()
        if registry_cfg:
            learning_artifacts["registry"] = registry_cfg

        if "LEARNING_ARTIFACTS_BREAK_GLASS_MAX_TTL_MINUTES" in env:
            break_glass_cfg["max_ttl_minutes"] = _parse_int(
                env["LEARNING_ARTIFACTS_BREAK_GLASS_MAX_TTL_MINUTES"],
                60,
            )
        if break_glass_cfg:
            learning_artifacts["break_glass"] = break_glass_cfg

        if learning_artifacts:
            data["learning_artifacts"] = learning_artifacts

    if any(key.startswith("REDIS_") for key in env):
        redis: dict[str, Any] = {}
        if "REDIS_HOST" in env:
            redis["host"] = env["REDIS_HOST"]
        if "REDIS_PORT" in env:
            redis["port"] = _parse_int(env["REDIS_PORT"], 6379)
        if "REDIS_DB" in env:
            redis["db"] = _parse_int(env["REDIS_DB"], 0)
        if env.get("REDIS_PASSWORD"):
            redis["password"] = env["REDIS_PASSWORD"]
        if "REDIS_HITL_PENDING_LEGACY_FALLBACK" in env:
            redis["hitl_pending_legacy_fallback"] = _parse_bool(
                env["REDIS_HITL_PENDING_LEGACY_FALLBACK"],
            )
        if "REDIS_RETRY_MAX_ATTEMPTS" in env:
            redis["retry_max_attempts"] = _parse_int(env["REDIS_RETRY_MAX_ATTEMPTS"], 3)
        if "REDIS_RETRY_BASE_DELAY_SECONDS" in env:
            redis["retry_base_delay_seconds"] = _parse_float(
                env["REDIS_RETRY_BASE_DELAY_SECONDS"],
                0.2,
            )
        if "REDIS_RETRY_MAX_DELAY_SECONDS" in env:
            redis["retry_max_delay_seconds"] = _parse_float(
                env["REDIS_RETRY_MAX_DELAY_SECONDS"],
                1.0,
            )
        if "REDIS_RETRY_JITTER_RATIO" in env:
            redis["retry_jitter_ratio"] = _parse_float(env["REDIS_RETRY_JITTER_RATIO"], 0.1)
        if "REDIS_LOCK_RETRY_MAX_ATTEMPTS" in env:
            redis["lock_retry_max_attempts"] = _parse_int(env["REDIS_LOCK_RETRY_MAX_ATTEMPTS"], 1)
        if "REDIS_LOCK_RETRY_BASE_DELAY_SECONDS" in env:
            redis["lock_retry_base_delay_seconds"] = _parse_float(
                env["REDIS_LOCK_RETRY_BASE_DELAY_SECONDS"],
                0.05,
            )
        if "REDIS_LOCK_RETRY_MAX_DELAY_SECONDS" in env:
            redis["lock_retry_max_delay_seconds"] = _parse_float(
                env["REDIS_LOCK_RETRY_MAX_DELAY_SECONDS"],
                0.1,
            )
        if "REDIS_LOCK_RETRY_JITTER_RATIO" in env:
            redis["lock_retry_jitter_ratio"] = _parse_float(
                env["REDIS_LOCK_RETRY_JITTER_RATIO"],
                0.0,
            )
        if "REDIS_LOCK_ACQUIRE_MAX_ATTEMPTS" in env:
            redis["lock_acquire_max_attempts"] = _parse_int(env["REDIS_LOCK_ACQUIRE_MAX_ATTEMPTS"], 3)
        if "REDIS_LOCK_ACQUIRE_MIN_BACKOFF_MS" in env:
            redis["lock_acquire_min_backoff_ms"] = _parse_int(env["REDIS_LOCK_ACQUIRE_MIN_BACKOFF_MS"], 20)
        if "REDIS_LOCK_ACQUIRE_MAX_BACKOFF_MS" in env:
            redis["lock_acquire_max_backoff_ms"] = _parse_int(env["REDIS_LOCK_ACQUIRE_MAX_BACKOFF_MS"], 200)
        if "REDIS_LOCK_ACQUIRE_JITTER_RATIO" in env:
            redis["lock_acquire_jitter_ratio"] = _parse_float(env["REDIS_LOCK_ACQUIRE_JITTER_RATIO"], 0.2)
        if "REDIS_RECOVERY_SWEEP_LIMIT" in env:
            redis["recovery_sweep_limit"] = _parse_int(env["REDIS_RECOVERY_SWEEP_LIMIT"], 200)
        if "REDIS_PREFIX_HITL" in env:
            prefixes = dict(redis.get("key_prefixes", {}))
            prefixes["hitl"] = env["REDIS_PREFIX_HITL"].strip() or "aria:hitl"
            redis["key_prefixes"] = prefixes
        if "REDIS_PREFIX_LOCK" in env:
            prefixes = dict(redis.get("key_prefixes", {}))
            prefixes["lock"] = env["REDIS_PREFIX_LOCK"].strip() or "aria:lock"
            redis["key_prefixes"] = prefixes
        if "REDIS_PREFIX_FENCE" in env:
            prefixes = dict(redis.get("key_prefixes", {}))
            prefixes["fence"] = env["REDIS_PREFIX_FENCE"].strip() or "aria:fence"
            redis["key_prefixes"] = prefixes
        if redis:
            data["redis"] = redis

    if any(key.startswith(("LLM_", "OLLAMA_")) for key in env):
        llm: dict[str, Any] = {}
        if "LLM_PROVIDER" in env:
            llm["provider"] = env["LLM_PROVIDER"]
        if "OLLAMA_BASE_URL" in env:
            llm["base_url"] = env["OLLAMA_BASE_URL"]
        if "OLLAMA_MODEL_BRAIN" in env:
            llm["model_name"] = env["OLLAMA_MODEL_BRAIN"]

        api_key = env.get("LLM_API_KEY") or env.get("OPENAI_API_KEY") or env.get(
            "ANTHROPIC_API_KEY",
        )
        if api_key:
            llm["api_key"] = api_key

        roles: dict[str, dict[str, Any]] = {}
        role_env_map = {
            "brain": "OLLAMA_MODEL_BRAIN",
            "brain_persian": "OLLAMA_MODEL_BRAIN_PERSIAN",
            "eye": "OLLAMA_MODEL_EYE",
            "coder": "OLLAMA_MODEL_CODER",
            "audio": "OLLAMA_MODEL_AUDIO",
            "ml": "OLLAMA_MODEL_ML",
        }
        for role, env_key in role_env_map.items():
            if env.get(env_key):
                roles.setdefault(role, {})["model_name"] = env[env_key]
        if roles:
            llm["roles"] = roles

        if llm:
            data["llm"] = llm

    if any(key in env for key in ("UI_HOST", "UI_PORT", "UI_THEME")):
        ui: dict[str, Any] = {}
        if "UI_HOST" in env:
            ui["host"] = env["UI_HOST"]
        if "UI_PORT" in env:
            ui["port"] = _parse_int(env["UI_PORT"], 3000)
        if "UI_THEME" in env:
            ui["theme"] = env["UI_THEME"]
        if ui:
            data["ui"] = ui

    if any(
        key in env
        for key in (
            "API_HOST",
            "ARIA_API_AUTH_TOKENS",
            "ARIA_API_ADMIN_PRINCIPALS",
            "API_PORT",
            "API_RELOAD",
            "CORS_ORIGINS",
            "CORS_ORIGIN_REGEX",
            "CORS_ENABLED",
            "CORS_ALLOW_CREDENTIALS",
            "CORS_ALLOW_METHODS",
            "CORS_ALLOW_HEADERS",
            "CORS_UNSAFE_POLICY_MODE",
            "WS_PING_INTERVAL",
            "WS_MAX_CONNECTIONS",
            "WS_REQUIRE_TOKEN",
            "WS_AUTH_TOKEN",
            "WS_AUTH_HEADER",
            "WS_ENFORCE_TENANT_ISOLATION",
            "WS_TENANT_HEADER",
            "HITL_TIMEOUT_ENABLED_IN_API",
            "HITL_TIMEOUT_DEDICATED_WORKER_ENABLED",
            "HITL_TIMEOUT_POLL_INTERVAL_SECONDS",
            "HITL_TIMEOUT_BATCH_SIZE",
            "HITL_TIMEOUT_LEADER_LOCK_NAME",
            "HITL_TIMEOUT_LEADER_LOCK_TTL_SECONDS",
            "HITL_TIMEOUT_LEADER_RENEW_INTERVAL_SECONDS",
            "HITL_TIMEOUT_LEADER_RENEW_JITTER_RATIO",
            "HITL_TIMEOUT_JITTER_MS",
        )
    ):
        api: dict[str, Any] = {}
        if "API_HOST" in env:
            api["host"] = env["API_HOST"]
        if "API_PORT" in env:
            api["port"] = _parse_int(env["API_PORT"], 8000)
        if "API_RELOAD" in env:
            api["reload"] = _parse_bool(env["API_RELOAD"])
        if "ARIA_API_AUTH_TOKENS" in env:
            try:
                token_subjects = json.loads(env["ARIA_API_AUTH_TOKENS"])
            except (TypeError, json.JSONDecodeError) as exc:
                raise ValueError("ARIA_API_AUTH_TOKENS must be a JSON object mapping user IDs to API keys") from exc
            if (
                not isinstance(token_subjects, dict)
                or not token_subjects
                or any(
                    not isinstance(user_id, str)
                    or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.@-]{0,63}", user_id) is None
                    or not isinstance(token, str)
                    or len(token) < 32
                    for user_id, token in token_subjects.items()
                )
                or len(set(token_subjects.values())) != len(token_subjects)
            ):
                raise ValueError(
                    "ARIA_API_AUTH_TOKENS must map unique keys of at least 32 characters "
                    "to safe principal IDs"
                )
            api["auth"] = {"tokens": token_subjects}
        if "ARIA_API_ADMIN_PRINCIPALS" in env:
            admin_principals = [
                item.strip()
                for item in env["ARIA_API_ADMIN_PRINCIPALS"].split(",")
                if item.strip()
            ]
            if any(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.@-]{0,63}", item) is None for item in admin_principals):
                raise ValueError("ARIA_API_ADMIN_PRINCIPALS must contain safe principal IDs")
            api.setdefault("auth", {})["admin_principals"] = admin_principals

        cors: dict[str, Any] = {}
        if "CORS_ENABLED" in env:
            cors["enabled"] = _parse_bool(env["CORS_ENABLED"])
        if "CORS_ORIGINS" in env:
            cors["origins"] = [
                origin.strip()
                for origin in env["CORS_ORIGINS"].split(",")
                if origin.strip()
            ]
        if "CORS_ORIGIN_REGEX" in env:
            cors["origin_regex"] = env["CORS_ORIGIN_REGEX"].strip() or None
        if "CORS_ALLOW_CREDENTIALS" in env:
            cors["allow_credentials"] = _parse_bool(env["CORS_ALLOW_CREDENTIALS"])
        if "CORS_ALLOW_METHODS" in env:
            cors["allow_methods"] = [
                method.strip()
                for method in env["CORS_ALLOW_METHODS"].split(",")
                if method.strip()
            ]
        if "CORS_ALLOW_HEADERS" in env:
            cors["allow_headers"] = [
                header.strip()
                for header in env["CORS_ALLOW_HEADERS"].split(",")
                if header.strip()
            ]
        if "CORS_UNSAFE_POLICY_MODE" in env:
            cors["unsafe_policy_mode"] = env["CORS_UNSAFE_POLICY_MODE"].strip() or "prod_fail_dev_safe"
        if cors:
            api["cors"] = cors

        websocket: dict[str, Any] = {}
        if "WS_PING_INTERVAL" in env:
            websocket["ping_interval"] = _parse_int(env["WS_PING_INTERVAL"], 30)
        if "WS_MAX_CONNECTIONS" in env:
            websocket["max_connections"] = _parse_int(env["WS_MAX_CONNECTIONS"], 100)
        if "WS_REQUIRE_TOKEN" in env:
            websocket["require_token"] = _parse_bool(env["WS_REQUIRE_TOKEN"])
        if "WS_AUTH_TOKEN" in env:
            websocket["auth_token"] = env["WS_AUTH_TOKEN"].strip() or None
        if "WS_AUTH_HEADER" in env:
            websocket["auth_header"] = env["WS_AUTH_HEADER"].strip() or "x-api-key"
        if "WS_ENFORCE_TENANT_ISOLATION" in env:
            websocket["enforce_tenant_isolation"] = _parse_bool(env["WS_ENFORCE_TENANT_ISOLATION"])
        if "WS_TENANT_HEADER" in env:
            websocket["tenant_header"] = env["WS_TENANT_HEADER"].strip() or "x-tenant-id"
        if websocket:
            api["websocket"] = websocket

        hitl_timeout_worker: dict[str, Any] = {}
        if "HITL_TIMEOUT_ENABLED_IN_API" in env:
            hitl_timeout_worker["enabled_in_api"] = _parse_bool(env["HITL_TIMEOUT_ENABLED_IN_API"])
        if "HITL_TIMEOUT_DEDICATED_WORKER_ENABLED" in env:
            hitl_timeout_worker["dedicated_worker_enabled"] = _parse_bool(
                env["HITL_TIMEOUT_DEDICATED_WORKER_ENABLED"],
            )
        if "HITL_TIMEOUT_POLL_INTERVAL_SECONDS" in env:
            hitl_timeout_worker["poll_interval_seconds"] = _parse_int(
                env["HITL_TIMEOUT_POLL_INTERVAL_SECONDS"],
                5,
            )
        if "HITL_TIMEOUT_BATCH_SIZE" in env:
            hitl_timeout_worker["batch_size"] = _parse_int(env["HITL_TIMEOUT_BATCH_SIZE"], 128)
        if "HITL_TIMEOUT_LEADER_LOCK_NAME" in env:
            hitl_timeout_worker["leader_lock_name"] = env["HITL_TIMEOUT_LEADER_LOCK_NAME"].strip()
        if "HITL_TIMEOUT_LEADER_LOCK_TTL_SECONDS" in env:
            hitl_timeout_worker["leader_lock_ttl_seconds"] = _parse_int(
                env["HITL_TIMEOUT_LEADER_LOCK_TTL_SECONDS"],
                30,
            )
        if "HITL_TIMEOUT_LEADER_RENEW_INTERVAL_SECONDS" in env:
            hitl_timeout_worker["leader_renew_interval_seconds"] = _parse_int(
                env["HITL_TIMEOUT_LEADER_RENEW_INTERVAL_SECONDS"],
                10,
            )
        if "HITL_TIMEOUT_LEADER_RENEW_JITTER_RATIO" in env:
            hitl_timeout_worker["leader_renew_jitter_ratio"] = _parse_float(
                env["HITL_TIMEOUT_LEADER_RENEW_JITTER_RATIO"],
                0.1,
            )
        if "HITL_TIMEOUT_JITTER_MS" in env:
            hitl_timeout_worker["jitter_ms"] = _parse_int(env["HITL_TIMEOUT_JITTER_MS"], 250)
        if hitl_timeout_worker:
            api["hitl_timeout_worker"] = hitl_timeout_worker

        if api:
            data["api"] = api

    if "SCREENSHOT_DIR" in env or "SCREENSHOT_QUALITY" in env:
        eye: dict[str, Any] = {}
        screenshot: dict[str, Any] = {}
        if "SCREENSHOT_DIR" in env:
            screenshot["dir"] = env["SCREENSHOT_DIR"]
        if "SCREENSHOT_QUALITY" in env:
            screenshot["quality"] = _parse_int(env["SCREENSHOT_QUALITY"], 85)
        if screenshot:
            eye["screenshot"] = screenshot
        if eye:
            data["eye"] = eye

    if any(key.startswith(("BROWSER_", "PLAYWRIGHT_")) for key in env):
        hand: dict[str, Any] = {}
        browser: dict[str, Any] = {}
        if "BROWSER_HEADLESS" in env:
            browser["headless"] = _parse_bool(env["BROWSER_HEADLESS"])
        if "BROWSER_SLOW_MO" in env:
            browser["slow_mo"] = _parse_int(env["BROWSER_SLOW_MO"], 50)
        if "PLAYWRIGHT_TIMEOUT" in env:
            browser["timeout"] = _parse_int(env["PLAYWRIGHT_TIMEOUT"], 30000)
        if browser:
            hand["browser"] = browser
        if hand:
            data["hand"] = hand

    if any(
        key in env
        for key in (
            "ARIA_MCP_ENDPOINT",
            "ARIA_MCP_TRANSPORT",
            "ARIA_MCP_PORT",
            "ARIA_MCP_CMD",
            "ARIA_MCP_ARGS",
            "ARIA_MCP_CONNECT_TIMEOUT_MS",
            "ARIA_MCP_CONNECT_TIMEOUT_SECONDS",
            "ARIA_MCP_TOOL_TIMEOUT_MS",
            "ARIA_MCP_NAV_TIMEOUT_MS",
            "ARIA_MCP_SCREENSHOT_TIMEOUT_MS",
        )
    ):
        mcp: dict[str, Any] = {}
        if "ARIA_MCP_ENDPOINT" in env:
            mcp["endpoint"] = env["ARIA_MCP_ENDPOINT"]
        if "ARIA_MCP_TRANSPORT" in env:
            mcp["transport"] = env["ARIA_MCP_TRANSPORT"].strip().lower()
        if "ARIA_MCP_PORT" in env:
            mcp["port"] = _parse_int(env["ARIA_MCP_PORT"], 8931)
        if "ARIA_MCP_CMD" in env:
            mcp["cmd"] = env["ARIA_MCP_CMD"].strip() or None
        if "ARIA_MCP_ARGS" in env:
            try:
                mcp["args"] = shlex.split(env["ARIA_MCP_ARGS"])
            except ValueError:
                mcp["args"] = [
                    item.strip()
                    for item in env["ARIA_MCP_ARGS"].split(" ")
                    if item.strip()
                ]
        if "ARIA_MCP_CONNECT_TIMEOUT_MS" in env:
            mcp["connect_timeout_ms"] = _parse_int(
                env["ARIA_MCP_CONNECT_TIMEOUT_MS"],
                10000,
            )
        if "ARIA_MCP_CONNECT_TIMEOUT_SECONDS" in env:
            mcp["connect_timeout_seconds"] = _parse_float(
                env["ARIA_MCP_CONNECT_TIMEOUT_SECONDS"],
                8.0,
            )
        if "ARIA_MCP_TOOL_TIMEOUT_MS" in env:
            mcp["tool_timeout_ms"] = _parse_int(env["ARIA_MCP_TOOL_TIMEOUT_MS"], 20000)
        if "ARIA_MCP_NAV_TIMEOUT_MS" in env:
            mcp["nav_timeout_ms"] = _parse_int(env["ARIA_MCP_NAV_TIMEOUT_MS"], 30000)
        if "ARIA_MCP_SCREENSHOT_TIMEOUT_MS" in env:
            mcp["screenshot_timeout_ms"] = _parse_int(env["ARIA_MCP_SCREENSHOT_TIMEOUT_MS"], 30000)
        if mcp:
            data["mcp"] = mcp

    if any(
        key in env
        for key in (
            "LINKEDIN_EMAIL",
            "PROFILES_DIR",
            "JOBS_DIR",
            "APPLICATIONS_DIR",
        )
    ):
        job_apply: dict[str, Any] = {}
        if "LINKEDIN_EMAIL" in env:
            job_apply["linkedin"] = {"email": env["LINKEDIN_EMAIL"]}
        if "PROFILES_DIR" in env:
            job_apply["profiles_dir"] = env["PROFILES_DIR"]
        if "JOBS_DIR" in env:
            job_apply["jobs_dir"] = env["JOBS_DIR"]
        if "APPLICATIONS_DIR" in env:
            job_apply["applications_dir"] = env["APPLICATIONS_DIR"]
        if job_apply:
            data["job_apply"] = job_apply

    if any(
        key in env
        for key in (
            "LEARNING_ENABLED",
            "ARTIFACTS_DIR",
            "RECORDINGS_DIR",
            "KAFKA_CONSUMER_GROUP_LEARNING",
        )
    ):
        learning: dict[str, Any] = {}
        if "LEARNING_ENABLED" in env:
            learning["enabled"] = _parse_bool(env["LEARNING_ENABLED"])
        if "ARTIFACTS_DIR" in env:
            learning["artifacts_dir"] = env["ARTIFACTS_DIR"]
        if "RECORDINGS_DIR" in env:
            learning["recordings_dir"] = env["RECORDINGS_DIR"]
        if "KAFKA_CONSUMER_GROUP_LEARNING" in env:
            learning["consumer_group"] = env["KAFKA_CONSUMER_GROUP_LEARNING"]
        if learning:
            data["learning"] = learning

    if any(key in env for key in ("VOICE_ENABLED", "STT_MODEL", "STT_AUDIO_MODEL")):
        voice: dict[str, Any] = {}
        if "VOICE_ENABLED" in env:
            voice["enabled"] = _parse_bool(env["VOICE_ENABLED"])
        if "STT_MODEL" in env or "STT_AUDIO_MODEL" in env:
            stt: dict[str, Any] = {}
            if "STT_MODEL" in env:
                stt["primary"] = env["STT_MODEL"]
            if "STT_AUDIO_MODEL" in env:
                stt["audio_model"] = env["STT_AUDIO_MODEL"]
            if stt:
                voice["stt"] = stt
        if voice:
            data["voice"] = voice

    if any(
        key in env
        for key in (
            "SAFETY_ENABLED",
            "SAFETY_STRICT_MODE",
            "DOMAIN_ALLOWLIST_PATH",
            "DOMAIN_DENYLIST_PATH",
            "RATE_LIMIT_ENABLED",
            "RATE_LIMIT_DEFAULT",
            "RATE_LIMIT_SUBMIT",
            "RATE_LIMIT_APPLY",
            "RATE_LIMIT_API_CALL",
            "RATE_LIMIT_LOGIN",
            "PII_DETECTION_ENABLED",
            "PII_LOG_REDACTION",
            "PII_REDACT_IN_EVENTS",
        )
    ):
        safety: dict[str, Any] = {}
        if "SAFETY_ENABLED" in env:
            safety["enabled"] = _parse_bool(env["SAFETY_ENABLED"])
        if "SAFETY_STRICT_MODE" in env:
            safety["strict_mode"] = _parse_bool(env["SAFETY_STRICT_MODE"])
        if "RATE_LIMIT_ENABLED" in env:
            safety["rate_limit_enabled"] = _parse_bool(env["RATE_LIMIT_ENABLED"])

        domain_policy: dict[str, Any] = {}
        if "DOMAIN_ALLOWLIST_PATH" in env:
            domain_policy["allowlist_path"] = env["DOMAIN_ALLOWLIST_PATH"]
        if "DOMAIN_DENYLIST_PATH" in env:
            domain_policy["denylist_path"] = env["DOMAIN_DENYLIST_PATH"]
        if domain_policy:
            safety["domain_policy"] = domain_policy

        rate_limits: dict[str, Any] = {}
        if "RATE_LIMIT_DEFAULT" in env:
            rate_limits["default"] = env["RATE_LIMIT_DEFAULT"]
        if "RATE_LIMIT_SUBMIT" in env:
            rate_limits["submit"] = env["RATE_LIMIT_SUBMIT"]
        if "RATE_LIMIT_APPLY" in env:
            rate_limits["apply"] = env["RATE_LIMIT_APPLY"]
        if "RATE_LIMIT_API_CALL" in env:
            rate_limits["api_call"] = env["RATE_LIMIT_API_CALL"]
        if "RATE_LIMIT_LOGIN" in env:
            rate_limits["login"] = env["RATE_LIMIT_LOGIN"]
        if rate_limits:
            safety["rate_limits"] = rate_limits

        pii: dict[str, Any] = {}
        if "PII_DETECTION_ENABLED" in env:
            pii["detect"] = _parse_bool(env["PII_DETECTION_ENABLED"])
        if "PII_LOG_REDACTION" in env:
            pii["redact_in_logs"] = _parse_bool(env["PII_LOG_REDACTION"])
        if "PII_REDACT_IN_EVENTS" in env:
            pii["redact_in_events"] = _parse_bool(env["PII_REDACT_IN_EVENTS"])
        if pii:
            safety["pii"] = pii

        if safety:
            data["safety"] = safety

    if any(
        key in env
        for key in (
            "POLICY_WALL_ENABLED",
            "POLICY_WALL_MODE",
            "POLICY_WALL_ALLOWLIST_DOMAINS",
            "POLICY_WALL_ALLOWLIST_TOOLS",
            "POLICY_WALL_ALLOWLIST_MCP_SERVERS",
            "POLICY_WALL_UNSAFE_OPS_BLOCKED",
            "POLICY_WALL_BLOCKED_COMMAND_TOKENS",
        )
    ):
        policy_wall: dict[str, Any] = {}
        if "POLICY_WALL_ENABLED" in env:
            policy_wall["enabled"] = _parse_bool(env["POLICY_WALL_ENABLED"])
        if "POLICY_WALL_MODE" in env:
            policy_wall["mode"] = env["POLICY_WALL_MODE"].strip().lower() or "strict"

        allowlist: dict[str, Any] = {}
        if "POLICY_WALL_ALLOWLIST_DOMAINS" in env:
            allowlist["domains"] = [
                item.strip()
                for item in env["POLICY_WALL_ALLOWLIST_DOMAINS"].split(",")
                if item.strip()
            ]
        if "POLICY_WALL_ALLOWLIST_TOOLS" in env:
            allowlist["tools"] = [
                item.strip()
                for item in env["POLICY_WALL_ALLOWLIST_TOOLS"].split(",")
                if item.strip()
            ]
        if "POLICY_WALL_ALLOWLIST_MCP_SERVERS" in env:
            allowlist["mcp_servers"] = [
                item.strip()
                for item in env["POLICY_WALL_ALLOWLIST_MCP_SERVERS"].split(",")
                if item.strip()
            ]
        if allowlist:
            policy_wall["allowlist"] = allowlist

        unsafe_ops: dict[str, Any] = {}
        if "POLICY_WALL_UNSAFE_OPS_BLOCKED" in env:
            unsafe_ops["blocked"] = _parse_bool(env["POLICY_WALL_UNSAFE_OPS_BLOCKED"])
        if "POLICY_WALL_BLOCKED_COMMAND_TOKENS" in env:
            unsafe_ops["blocked_command_tokens"] = [
                item.strip()
                for item in env["POLICY_WALL_BLOCKED_COMMAND_TOKENS"].split(",")
                if item.strip()
            ]
        if unsafe_ops:
            policy_wall["unsafe_ops"] = unsafe_ops

        if policy_wall:
            data["policy_wall"] = policy_wall

    if any(
        key in env
        for key in (
            "AIHAWK_ENABLED",
            "AIHAWK_AUTO_LOGIN",
            "AIHAWK_MAX_APPLICATIONS_PER_SESSION",
            "AIHAWK_APPLY_DELAY_SECONDS",
            "AIHAWK_EASY_APPLY_ONLY",
            "AIHAWK_LINKEDIN_EMAIL",
            "AIHAWK_LINKEDIN_PASSWORD",
            "SKYVERN_ENABLED",
            "SKYVERN_VISION_MODEL",
            "SKYVERN_CONFIDENCE_THRESHOLD",
            "SKYVERN_FALLBACK_TO_DOM",
            "SKYVERN_USE_FOR_COMPLEX_FORMS",
            "OPENADAPT_ENABLED",
            "OPENADAPT_RECORDINGS_DIR",
            "OPENADAPT_AUTO_LEARN",
            "OPENADAPT_MIN_RECORDING_STEPS",
            "BROWSER_USE_ENABLED",
            "BROWSER_USE_HEADLESS",
            "BROWSER_USE_USE_FOR_NAVIGATION",
            "BROWSER_USE_EMIT_EVENTS",
            "BROWSER_USE_EXECUTABLE_PATH",
            "BROWSER_USE_USER_DATA_DIR",
        )
    ):
        vendor: dict[str, Any] = {}

        if any(key.startswith("AIHAWK_") for key in env):
            aihawk: dict[str, Any] = {}
            if "AIHAWK_ENABLED" in env:
                aihawk["enabled"] = _parse_bool(env["AIHAWK_ENABLED"])
            if "AIHAWK_AUTO_LOGIN" in env:
                aihawk["auto_login"] = _parse_bool(env["AIHAWK_AUTO_LOGIN"])
            if "AIHAWK_MAX_APPLICATIONS_PER_SESSION" in env:
                aihawk["max_applications_per_session"] = _parse_int(
                    env["AIHAWK_MAX_APPLICATIONS_PER_SESSION"],
                    25,
                )
            if "AIHAWK_APPLY_DELAY_SECONDS" in env:
                aihawk["apply_delay_seconds"] = _parse_int(
                    env["AIHAWK_APPLY_DELAY_SECONDS"],
                    30,
                )
            if "AIHAWK_EASY_APPLY_ONLY" in env:
                aihawk["easy_apply_only"] = _parse_bool(
                    env["AIHAWK_EASY_APPLY_ONLY"],
                )
            if "AIHAWK_LINKEDIN_EMAIL" in env:
                aihawk["linkedin_email"] = env["AIHAWK_LINKEDIN_EMAIL"]
                data.setdefault("job_apply", {}).setdefault(
                    "linkedin",
                    {},
                )["email"] = env["AIHAWK_LINKEDIN_EMAIL"]
            if "AIHAWK_LINKEDIN_PASSWORD" in env:
                aihawk["linkedin_password"] = env["AIHAWK_LINKEDIN_PASSWORD"]
            if aihawk:
                vendor["aihawk"] = aihawk

        if any(key.startswith("SKYVERN_") for key in env):
            skyvern: dict[str, Any] = {}
            if "SKYVERN_ENABLED" in env:
                skyvern["enabled"] = _parse_bool(env["SKYVERN_ENABLED"])
            if "SKYVERN_VISION_MODEL" in env:
                skyvern["vision_model"] = env["SKYVERN_VISION_MODEL"]
            if "SKYVERN_CONFIDENCE_THRESHOLD" in env:
                skyvern["confidence_threshold"] = _parse_float(
                    env["SKYVERN_CONFIDENCE_THRESHOLD"],
                    0.8,
                )
            if "SKYVERN_FALLBACK_TO_DOM" in env:
                skyvern["fallback_to_dom"] = _parse_bool(
                    env["SKYVERN_FALLBACK_TO_DOM"],
                )
            if "SKYVERN_USE_FOR_COMPLEX_FORMS" in env:
                skyvern["use_for_complex_forms"] = _parse_bool(
                    env["SKYVERN_USE_FOR_COMPLEX_FORMS"],
                )
            if skyvern:
                vendor["skyvern"] = skyvern

        if any(key.startswith("OPENADAPT_") for key in env):
            openadapt: dict[str, Any] = {}
            if "OPENADAPT_ENABLED" in env:
                openadapt["enabled"] = _parse_bool(env["OPENADAPT_ENABLED"])
            if "OPENADAPT_RECORDINGS_DIR" in env:
                openadapt["recordings_dir"] = env["OPENADAPT_RECORDINGS_DIR"]
            if "OPENADAPT_AUTO_LEARN" in env:
                openadapt["auto_learn"] = _parse_bool(env["OPENADAPT_AUTO_LEARN"])
            if "OPENADAPT_MIN_RECORDING_STEPS" in env:
                openadapt["min_recording_steps"] = _parse_int(
                    env["OPENADAPT_MIN_RECORDING_STEPS"],
                    5,
                )
            if openadapt:
                vendor["openadapt"] = openadapt

        if any(key.startswith("BROWSER_USE_") for key in env):
            browser_use: dict[str, Any] = {}
            if "BROWSER_USE_ENABLED" in env:
                browser_use["enabled"] = _parse_bool(env["BROWSER_USE_ENABLED"])
            if "BROWSER_USE_HEADLESS" in env:
                browser_use["headless"] = _parse_bool(env["BROWSER_USE_HEADLESS"])
            if "BROWSER_USE_USE_FOR_NAVIGATION" in env:
                browser_use["use_for_navigation"] = _parse_bool(
                    env["BROWSER_USE_USE_FOR_NAVIGATION"],
                )
            if "BROWSER_USE_EMIT_EVENTS" in env:
                browser_use["emit_events"] = _parse_bool(
                    env["BROWSER_USE_EMIT_EVENTS"],
                )
            if "BROWSER_USE_EXECUTABLE_PATH" in env:
                browser_use["executable_path"] = env["BROWSER_USE_EXECUTABLE_PATH"]
            if "BROWSER_USE_USER_DATA_DIR" in env:
                browser_use["user_data_dir"] = env["BROWSER_USE_USER_DATA_DIR"]
            if browser_use:
                vendor["browser_use"] = browser_use

        if vendor:
            data["vendor"] = vendor

    return data


class ARIASettings(BaseSettings):
    """Main ARIA settings model."""

    env: str = Field(default="development")
    debug: bool = False
    kafka: KafkaConfig = Field(default_factory=KafkaConfig)
    redis: RedisConfig = Field(default_factory=RedisConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    eye: EyeConfig = Field(default_factory=EyeConfig)
    hand: HandConfig = Field(default_factory=HandConfig)
    job_apply: JobApplyConfig = Field(default_factory=JobApplyConfig)
    learning: LearningConfig = Field(default_factory=LearningConfig)
    learning_artifacts: LearningArtifactsConfig = Field(default_factory=LearningArtifactsConfig)
    api: APIConfig = Field(default_factory=APIConfig)
    ui: UIConfig = Field(default_factory=UIConfig)
    voice: VoiceConfig = Field(default_factory=VoiceConfig)
    memory: MemoryConfig = Field(default_factory=MemoryConfig)
    mcp: MCPConfig = Field(default_factory=MCPConfig)
    matching: MatchingConfig = Field(default_factory=MatchingConfig)
    safety: SafetyConfig = Field(default_factory=SafetyConfig)
    policy_wall: PolicyWallConfig = Field(default_factory=PolicyWallConfig)
    tooling_execution: ToolingExecutionConfig = Field(default_factory=ToolingExecutionConfig)
    teacher_judge: TeacherJudgeConfig = Field(default_factory=TeacherJudgeConfig)
    vendor: VendorConfig = Field(default_factory=VendorConfig)
    event_bus: EventBusConfig = Field(default_factory=EventBusConfig)
    outcome_tracking: OutcomeTrackingConfig = Field(default_factory=OutcomeTrackingConfig)
    analytics: BIAnalyticsConfig = Field(default_factory=BIAnalyticsConfig)
    user_context: UserContextConfig = Field(default_factory=UserContextConfig)

    model_config = SettingsConfigDict(extra="ignore")

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],  # noqa: ARG003
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,  # noqa: ARG003
        dotenv_settings: PydanticBaseSettingsSource,  # noqa: ARG003
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        """Customize the settings sources for ARIA configuration."""
        return (
            init_settings,
            _env_settings_source,
            _yaml_settings_source,
            file_secret_settings,
        )


def _yaml_settings_source(
    settings_cls: type[BaseSettings] | None = None,
) -> dict[str, Any]:
    _ = settings_cls
    return _load_yaml_settings()


def _env_settings_source(
    settings_cls: type[BaseSettings] | None = None,
) -> dict[str, Any]:
    _ = settings_cls
    return _env_overrides()


@lru_cache
def get_settings() -> ARIASettings:
    """Return cached ARIA settings."""
    return ARIASettings()
