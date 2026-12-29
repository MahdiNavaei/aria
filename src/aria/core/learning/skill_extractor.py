"""Skill extraction from execution traces."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any

from aria.config import get_settings
from aria.core.llm import LLMClient, Message, ModelRole, get_llm_client
from aria.core.memory import SemanticMemory
from aria.models.events import EventEnvelope, EventType
from aria.utils.events import EventEmitter
from aria.utils.logging import get_logger

if TYPE_CHECKING:
    from aria.config.learning import LearningConfig

logger = get_logger(__name__)

try:
    from vendor.openadapt.aria_extensions import (
        OpenAdaptSkillConverter,
        RecordingBridge,
    )

    OPENADAPT_AVAILABLE = True
except ImportError:
    OPENADAPT_AVAILABLE = False


@dataclass
class ErrorHandler:
    """Error handling strategy for a skill step."""

    error_pattern: str
    action: str  # retry, skip, abort, human, fallback
    max_retries: int = 3
    fallback_skill_id: str | None = None
    message: str | None = None


@dataclass
class Skill:
    """Learned skill definition."""

    skill_id: str
    name: str
    description: str
    domain: str
    trigger: str
    steps: list[dict[str, Any]]
    parameters: list[str] = field(default_factory=list)
    success_rate: float = 1.0
    use_count: int = 0
    error_handlers: list[dict[str, Any]] = field(default_factory=list)
    status: str = "learned"
    version: int = 1
    last_used: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert skill to dictionary."""
        return {
            "skill_id": self.skill_id,
            "name": self.name,
            "description": self.description,
            "domain": self.domain,
            "trigger": self.trigger,
            "steps": self.steps,
            "parameters": self.parameters,
            "success_rate": self.success_rate,
            "use_count": self.use_count,
            "error_handlers": self.error_handlers,
            "status": self.status,
            "version": self.version,
        }

    def add_error_handler(
        self,
        error_pattern: str,
        action: str = "retry",
        max_retries: int = 3,
        fallback_skill_id: str | None = None,
        message: str | None = None,
    ) -> None:
        """Add an error handler to this skill."""
        self.error_handlers.append({
            "error_pattern": error_pattern,
            "action": action,
            "max_retries": max_retries,
            "fallback_skill_id": fallback_skill_id,
            "message": message,
        })

    def get_handler_for_error(self, error: str) -> ErrorHandler | None:
        """Find matching error handler for the given error string."""
        import re as _re  # noqa: PLC0415

        for handler_dict in self.error_handlers:
            pattern = handler_dict.get("error_pattern", "")
            if pattern and _re.search(pattern, error, _re.IGNORECASE):
                return ErrorHandler(
                    error_pattern=pattern,
                    action=handler_dict.get("action", "retry"),
                    max_retries=handler_dict.get("max_retries", 3),
                    fallback_skill_id=handler_dict.get("fallback_skill_id"),
                    message=handler_dict.get("message"),
                )
        return None


class SkillExtractor:
    """Extract reusable skills from successful execution traces.

    Analyzes sequences of actions that led to success and
    generalizes them into reusable skills.
    """

    def __init__(
        self,
        semantic_memory: SemanticMemory | None = None,
        llm_client: LLMClient | None = None,
        settings: LearningConfig | None = None,
    ) -> None:
        """Initialize skill extractor."""
        self._settings = settings or get_settings().learning
        if semantic_memory is None:
            artifacts_dir = Path(self._settings.artifacts_dir)
            semantic_memory = SemanticMemory(artifacts_dir=artifacts_dir)
        self.semantic_memory = semantic_memory
        self.llm = llm_client or get_llm_client()
        self._pending_traces: dict[str, list[EventEnvelope]] = {}
        self._session_meta: dict[str, dict[str, Any]] = {}
        self._trace_store: dict[str, list[dict[str, Any]]] = {}
        self._min_similar_traces = 3
        self._trace_retention_days = 30
        vendor_settings = get_settings().vendor
        self._openadapt_enabled = OPENADAPT_AVAILABLE and vendor_settings.openadapt.enabled
        self._recording_bridge: RecordingBridge | None = None
        self._skill_converter: OpenAdaptSkillConverter | None = None

        if self._openadapt_enabled:
            self._recording_bridge = RecordingBridge()
            self._skill_converter = OpenAdaptSkillConverter()
            logger.info("OpenAdapt integration enabled")

    async def on_execution_event(self, event: EventEnvelope) -> None:
        """Handle execution events."""
        session_id = event.session_id
        trace = self._pending_traces.setdefault(session_id, [])
        trace.append(event)

        meta = self._session_meta.setdefault(
            session_id,
            {
                "step_count": None,
                "completed_steps": 0,
                "has_failure": False,
                "goal": None,
                "domain": None,
            },
        )

        if event.event_type == EventType.BRAIN_PLAN_CREATED:
            meta["goal"] = event.payload.get("goal") or meta.get("goal")
            meta["domain"] = event.payload.get("domain") or meta.get("domain")
            if "step_count" in event.payload:
                meta["step_count"] = event.payload.get("step_count")

        if event.event_type == EventType.BRAIN_STEP_COMPLETED:
            meta["completed_steps"] = meta.get("completed_steps", 0) + 1
            if not event.payload.get("success", True):
                meta["has_failure"] = True

        if event.event_type == EventType.HAND_EXECUTION_FAILED:
            meta["has_failure"] = True

        if self._should_finalize(event, meta):
            await self._extract_from_trace(session_id)

    def _should_finalize(self, event: EventEnvelope, meta: dict[str, Any]) -> bool:
        """Return True if the trace should be finalized for extraction."""
        if event.event_type == EventType.SESSION_ENDED:
            success = event.payload.get("success")
            status = event.payload.get("status")
            return success is True or status in {"completed", "success"}

        if event.event_type == EventType.BRAIN_STEP_COMPLETED:
            final_status = event.payload.get("final_status")
            task_status = event.payload.get("task_status")
            if final_status in {"completed", "success"}:
                return True
            if task_status in {"completed", "success"}:
                return True

            step_count = meta.get("step_count")
            completed_steps = meta.get("completed_steps", 0)
            if step_count and completed_steps >= step_count:
                return True

        return False

    async def _extract_from_trace(self, session_id: str) -> None:
        """Extract skill from completed trace."""
        events = self._pending_traces.pop(session_id, [])
        meta = self._session_meta.pop(session_id, {})

        if not events:
            return

        if self._settings.skill_extraction.success_required and meta.get("has_failure"):
            logger.debug("Trace had failures, skipping skill extraction", session_id=session_id)
            return

        trace_summary = self._build_trace_summary(events, meta)
        if trace_summary["total_steps"] < self._settings.skill_extraction.min_steps:
            logger.debug(
                "Trace too short for skill extraction",
                session_id=session_id,
                steps=trace_summary["total_steps"],
            )
            return
        signature = self._compute_trace_signature(trace_summary)
        await self._store_trace_for_comparison(signature, trace_summary)
        similar_traces = await self._find_similar_traces(signature)
        if len(similar_traces) < self._min_similar_traces:
            logger.debug(
                "Stored trace for similarity",
                session_id=session_id,
                signature=signature[:8],
                count=len(similar_traces),
            )
            return

        logger.info(
            "Found similar traces, extracting skill",
            signature=signature[:8],
            count=len(similar_traces),
        )

        skill = await self._extract_from_similar_traces(similar_traces)
        if skill is not None:
            await self._save_skill(skill.to_dict())
            self._trace_store[signature] = []

    def _build_trace_summary(
        self,
        events: list[EventEnvelope],
        meta: dict[str, Any],
    ) -> dict[str, Any]:
        """Build summary of execution trace."""
        goal = meta.get("goal")
        domain = meta.get("domain") or "general"
        actions: list[dict[str, Any]] = []
        action_index: dict[str, int] = {}

        for event in events:
            goal, domain = self._process_event(
                event, actions, action_index, goal, domain,
            )

        actions = [a for a in actions if a.get("capability")]
        return {"goal": goal, "domain": domain, "actions": actions, "total_steps": len(actions)}

    def _process_event(
        self,
        event: EventEnvelope,
        actions: list[dict[str, Any]],
        action_index: dict[str, int],
        goal: str | None,
        domain: str,
    ) -> tuple[str | None, str]:
        """Process a single event and update actions list."""
        payload = event.payload or {}

        if event.event_type == EventType.BRAIN_PLAN_CREATED:
            goal = payload.get("goal") or goal
            domain = payload.get("domain") or domain

        self._process_hand_event(event, actions, action_index)
        self._process_step_event(event, actions, action_index)

        return goal, domain

    def _process_hand_event(
        self,
        event: EventEnvelope,
        actions: list[dict[str, Any]],
        action_index: dict[str, int],
    ) -> None:
        """Process HAND_EXECUTION_* events."""
        hand_events = {
            EventType.HAND_EXECUTION_STARTED,
            EventType.HAND_EXECUTION_COMPLETED,
            EventType.HAND_EXECUTION_FAILED,
        }
        if event.event_type not in hand_events:
            return

        payload = event.payload or {}
        nested = payload.get("payload") if isinstance(payload.get("payload"), dict) else {}
        capability = payload.get("capability") or nested.get("capability")
        if not capability:
            return

        step_id = payload.get("step_id") or event.step_id or nested.get("step_id")
        key = step_id or f"action_{len(actions)}"
        action = self._ensure_action(key, capability, actions, action_index)
        action["capability"] = capability

        if event.event_type == EventType.HAND_EXECUTION_STARTED:
            action["parameters"] = nested.get("parameters") or payload.get("parameters") or {}
        else:
            success = nested.get("success")
            if success is None and event.event_type == EventType.HAND_EXECUTION_FAILED:
                success = False
            if success is not None:
                action["success"] = bool(success)
            if nested.get("result"):
                action["result"] = nested.get("result")

    def _process_step_event(
        self,
        event: EventEnvelope,
        actions: list[dict[str, Any]],
        action_index: dict[str, int],
    ) -> None:
        """Process BRAIN_STEP_COMPLETED events."""
        if event.event_type != EventType.BRAIN_STEP_COMPLETED:
            return

        payload = event.payload or {}
        nested = payload.get("payload") if isinstance(payload.get("payload"), dict) else {}
        step_id = payload.get("step_id") or event.step_id or nested.get("step_id")

        if not step_id or step_id not in action_index:
            return
        action = actions[action_index[step_id]]
        if "success" in payload:
            action["success"] = bool(payload.get("success"))
        if payload.get("result"):
            action["result"] = payload.get("result")

    @staticmethod
    def _ensure_action(
        key: str,
        capability: str | None,
        actions: list[dict[str, Any]],
        action_index: dict[str, int],
    ) -> dict[str, Any]:
        """Ensure an action exists for the given key."""
        if key not in action_index:
            action_index[key] = len(actions)
            actions.append({
                "capability": capability,
                "parameters": {},
                "success": None,
                "result": {},
            })
        return actions[action_index[key]]

    async def _analyze_trace(self, trace: dict[str, Any]) -> dict[str, Any] | None:
        """Use LLM to analyze trace and extract a skill definition."""
        generalize_hint = ""
        if self._settings.skill_extraction.auto_generalize:
            generalize_hint = (
                "Generalize variable parameters (like text inputs) into templates."
            )

        prompt = (
            "Analyze this execution trace and extract a reusable skill.\n\n"
            f"Goal: {trace.get('goal')}\n"
            f"Domain: {trace.get('domain')}\n"
            f"Actions: {json.dumps(trace.get('actions', []), indent=2)}\n\n"
            f"{generalize_hint}\n"
            "If this is a repeatable pattern that could be reused, output a skill definition:"
            "\n{\n"
            '  "skill_id": "domain.action_name",\n'
            '  "name": "Human readable name",\n'
            '  "description": "What this skill does",\n'
            '  "trigger": "When to use this skill",\n'
            '  "steps": [\n'
            '    {"capability": "...", "parameters_template": {}}\n'
            "  ],\n"
            '  "parameters": ["param1", "param2"]\n'
            "}\n\n"
            'If this is too specific or not reusable, output: {"skip": true, "reason": '
            '"..."}'
        )

        response = await self.llm.generate(
            [Message(role="user", content=prompt)],
            role=ModelRole.BRAIN,
            temperature=0.3,
            max_tokens=1200,
        )

        result = self._parse_llm_response(response.content)
        if result is None:
            return None

        if result.get("skip"):
            logger.debug("Trace not suitable for skill", reason=result.get("reason"))
            return None

        return result

    def _parse_llm_response(self, raw: str) -> dict[str, Any] | None:
        """Parse JSON from LLM response content."""
        json_start = raw.find("{")
        json_end = raw.rfind("}") + 1
        if json_start < 0 or json_end <= json_start:
            logger.warning("Skill extraction failed: no JSON found in response")
            return None
        try:
            return json.loads(raw[json_start:json_end])
        except json.JSONDecodeError as exc:
            logger.warning("Skill extraction failed to parse", error=str(exc))
            return None

    async def _save_skill(self, skill_def: dict[str, Any]) -> None:
        """Save extracted skill."""
        skill = Skill(
            skill_id=skill_def.get("skill_id", "skill.unknown"),
            name=skill_def.get("name", "Unnamed skill"),
            description=skill_def.get("description", ""),
            domain=skill_def.get("domain", "general"),
            trigger=skill_def.get("trigger", ""),
            steps=skill_def.get("steps", []),
            parameters=skill_def.get("parameters", []),
        )

        await self.semantic_memory.add_skill(
            skill.skill_id,
            skill.to_dict(),
            skill.description,
        )

        logger.info(
            "Skill extracted and saved",
            skill_id=skill.skill_id,
            steps=len(skill.steps),
        )

    async def start_demonstration(
        self,
        skill_name: str,
        description: str,
        domain: str = "desktop",
    ) -> str:
        """Start recording a user demonstration."""
        if not self._openadapt_enabled or self._recording_bridge is None:
            raise RuntimeError("OpenAdapt integration not enabled")

        recording_id = await self._recording_bridge.start_recording(
            name=skill_name,
            description=description,
        )

        logger.info(
            "Demonstration recording started",
            recording_id=recording_id,
            skill_name=skill_name,
            domain=domain,
        )

        await self._emit_event(
            EventType.HUMAN_ACTION_RECEIVED,
            {
                "type": "demonstration_started",
                "recording_id": recording_id,
                "skill_name": skill_name,
                "domain": domain,
            },
        )

        return recording_id

    async def stop_demonstration(self, recording_id: str) -> Skill | None:
        """Stop recording and convert demonstration into a skill."""
        if not self._openadapt_enabled or self._recording_bridge is None:
            raise RuntimeError("OpenAdapt integration not enabled")

        recording = await self._recording_bridge.stop_recording()
        if not recording:
            logger.warning("No recording data received", recording_id=recording_id)
            return None

        logger.info(
            "Demonstration recording stopped",
            recording_id=recording_id,
            actions_count=len(recording.get("actions", [])),
        )

        min_steps = get_settings().vendor.openadapt.min_recording_steps
        if len(recording.get("actions", [])) < min_steps:
            logger.warning(
                "Recording too short",
                actions=len(recording.get("actions", [])),
                min_required=min_steps,
            )
            return None

        if self._skill_converter is None:
            logger.warning("OpenAdapt skill converter unavailable")
            return None

        skill = self._skill_converter.convert_recording(
            recording=recording,
            skill_id=f"demo_{recording_id}",
            name=recording.get("name", "Demonstrated Skill"),
            description=recording.get("description", "Learned from user demonstration"),
        )

        await self.semantic_memory.add_skill(
            skill.skill_id,
            skill.to_dict(),
            skill.description,
        )

        await self._emit_event(
            EventType.LEARNING_ARTIFACT,
            {
                "artifact_type": "skill",
                "artifact_id": skill.skill_id,
                "source": "openadapt_demonstration",
                "steps_count": len(skill.steps),
            },
        )

        logger.info(
            "Skill extracted from demonstration",
            skill_id=skill.skill_id,
            steps=len(skill.steps),
        )

        return skill

    async def learn_from_trace_similarity(
        self,
        session_id: str,
        min_similar_traces: int = 3,
    ) -> Skill | None:
        """Learn skill from multiple similar traces."""
        events = self._pending_traces.get(session_id, [])
        if len(events) < 3:
            return None

        current_trace = self._build_trace_summary(events, {})
        signature = self._compute_trace_signature(current_trace)

        similar_traces = await self._find_similar_traces(signature)
        if len(similar_traces) < min_similar_traces - 1:
            await self._store_trace_for_comparison(signature, current_trace)
            return None

        logger.info(
            "Found similar traces, extracting skill",
            count=len(similar_traces) + 1,
        )

        return await self._extract_from_similar_traces([current_trace] + similar_traces)

    def _compute_trace_signature(self, trace: dict[str, Any]) -> str:
        """Compute signature for trace comparison."""
        import hashlib

        capabilities = [action.get("capability", "") for action in trace.get("actions", [])]
        sig_parts = [
            trace.get("domain", ""),
            self._normalize_goal(trace.get("goal", "")),
            "|".join(capabilities),
        ]
        return hashlib.md5(":".join(sig_parts).encode()).hexdigest()  # noqa: S324

    def _normalize_goal(self, goal: str) -> str:
        """Normalize goal by replacing specific values with placeholders.

        "Apply to Software Engineer at Google" -> "apply to JOB_TITLE at COMPANY"
        """
        import re

        normalized = goal or ""

        # Replace URLs
        normalized = re.sub(r"https?://[^\s]+", "URL", normalized)

        # Replace email-like patterns
        normalized = re.sub(
            r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
            "EMAIL",
            normalized,
        )

        # Replace quoted strings
        normalized = re.sub(r'"[^"]*"', '"VALUE"', normalized)
        normalized = re.sub(r"'[^']*'", "'VALUE'", normalized)

        # Replace numbers
        normalized = re.sub(r"\d+", "N", normalized)

        return normalized.lower().strip()

    async def _find_similar_traces(self, signature: str) -> list[dict[str, Any]]:
        """Find similar traces from in-memory storage."""
        entries = self._trace_store.get(signature, [])
        return [entry.get("trace_data", {}) for entry in entries]

    async def _store_trace_for_comparison(
        self,
        signature: str,
        trace: dict[str, Any],
    ) -> None:
        """Store trace for future similarity comparison."""
        stored = self._trace_store.setdefault(signature, [])
        stored.append({
            "signature": signature,
            "trace_data": trace,
            "created_at": datetime.now(UTC).isoformat(),
        })
        self.cleanup_old_traces()

    async def _extract_from_similar_traces(
        self,
        traces: list[dict[str, Any]],
    ) -> Skill | None:
        """Extract common skill from similar traces.

        First performs structural analysis (LCS for common action sequence,
        parameter merging) then uses LLM to generate a polished skill definition.
        """
        # Step 1: Find common action sequence using LCS
        common_actions = self._find_common_sequence(traces)
        if not common_actions:
            logger.warning("No common action sequence found across traces")
            return None

        # Step 2: Detect which parameters vary (are dynamic)
        variable_parameters = self._detect_parameters(traces, common_actions)

        # Step 3: Use LLM to generate final skill definition
        skill_def = await self._generate_skill_definition(
            traces=traces,
            common_actions=common_actions,
            parameters=variable_parameters,
        )

        if not skill_def:
            return None

        try:
            return Skill(
                skill_id=skill_def.get("skill_id", f"skill_{id(traces) % 10000:04d}"),
                name=skill_def.get("name", "Learned Skill"),
                description=skill_def.get("description", ""),
                domain=traces[0].get("domain", "general") if traces else "general",
                trigger=skill_def.get("trigger", ""),
                steps=skill_def.get("steps", common_actions),
                parameters=skill_def.get("parameters", variable_parameters),
            )
        except Exception:  # noqa: BLE001
            logger.warning("Failed to build Skill from definition")
            return None

    # ------------------------------------------------------------------
    # Structural analysis helpers (LCS, parameter merging)
    # ------------------------------------------------------------------

    def _find_common_sequence(
        self,
        traces: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Find the common action sequence across all traces using LCS."""
        if not traces:
            return []

        sequences = [
            [a.get("capability") for a in t.get("actions", []) if a.get("capability")]
            for t in traces
        ]

        if not sequences:
            return []

        # Iteratively compute LCS across all traces
        common = sequences[0]
        for seq in sequences[1:]:
            common = self._lcs(common, seq)

        if not common:
            return []

        # Build action templates from common sequence
        actions: list[dict[str, Any]] = []
        for capability in common:
            instances = self._collect_capability_instances(traces, capability)
            merged_params = self._merge_parameters(instances)
            actions.append({
                "capability": capability,
                "parameters_template": merged_params,
            })

        return actions

    @staticmethod
    def _lcs(seq1: list[str], seq2: list[str]) -> list[str]:
        """Longest Common Subsequence of two sequences."""
        m, n = len(seq1), len(seq2)
        dp = [[0] * (n + 1) for _ in range(m + 1)]

        for i in range(1, m + 1):
            for j in range(1, n + 1):
                if seq1[i - 1] == seq2[j - 1]:
                    dp[i][j] = dp[i - 1][j - 1] + 1
                else:
                    dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])

        # Reconstruct LCS
        result: list[str] = []
        i, j = m, n
        while i > 0 and j > 0:
            if seq1[i - 1] == seq2[j - 1]:
                result.append(seq1[i - 1])
                i -= 1
                j -= 1
            elif dp[i - 1][j] > dp[i][j - 1]:
                i -= 1
            else:
                j -= 1

        return result[::-1]

    @staticmethod
    def _collect_capability_instances(
        traces: list[dict[str, Any]],
        capability: str,
    ) -> list[dict[str, Any]]:
        """Collect the first occurrence of *capability* from each trace."""
        instances: list[dict[str, Any]] = []
        for trace in traces:
            for action in trace.get("actions", []):
                if action.get("capability") == capability:
                    instances.append(action)
                    break
        return instances

    @staticmethod
    def _merge_parameters(instances: list[dict[str, Any]]) -> dict[str, Any]:
        """Merge parameters from multiple instances, detecting variables.

        Constant values are kept as-is.  Values that differ across instances
        are replaced with ``${key}`` placeholder strings.
        """
        if not instances:
            return {}

        all_keys: set[str] = set()
        for inst in instances:
            all_keys.update(inst.get("parameters", {}).keys())

        merged: dict[str, Any] = {}
        for key in sorted(all_keys):
            values = [
                inst.get("parameters", {}).get(key)
                for inst in instances
                if key in inst.get("parameters", {})
            ]
            unique_values = {str(v) for v in values}

            if len(unique_values) <= 1:
                # Constant value – keep as-is
                merged[key] = values[0] if values else None
            else:
                # Variable – use placeholder
                merged[key] = f"${{{key}}}"

        return merged

    @staticmethod
    def _detect_parameters(
        traces: list[dict[str, Any]],
        common_actions: list[dict[str, Any]],
    ) -> list[str]:
        """Detect which values vary across traces (become skill parameters)."""
        parameters: set[str] = set()
        for action in common_actions:
            params = action.get("parameters_template", {})
            for key, value in params.items():
                if isinstance(value, str) and value.startswith("${"):
                    parameters.add(key)
        return sorted(parameters)

    async def _generate_skill_definition(
        self,
        traces: list[dict[str, Any]],
        common_actions: list[dict[str, Any]],
        parameters: list[str],
    ) -> dict[str, Any] | None:
        """Use LLM to generate a polished skill definition."""
        prompt = (
            f"Analyze these {len(traces)} similar execution traces and create "
            "a reusable skill definition.\n\n"
            f"Common action sequence (found via LCS):\n"
            f"{json.dumps(common_actions, indent=2)}\n\n"
            f"Variable parameters detected:\n{parameters}\n\n"
            f"Sample goals from traces:\n"
            f"{[t.get('goal', '') for t in traces[:3]]}\n\n"
            "Create a skill definition with:\n"
            "1. A clear, descriptive name\n"
            "2. A description of what the skill does\n"
            "3. A trigger phrase (when to use this skill)\n"
            "4. The generalized steps\n\n"
            "Output JSON:\n{\n"
            '  "skill_id": "domain.action_name",\n'
            '  "name": "Human-readable name",\n'
            '  "description": "What this skill does",\n'
            '  "trigger": "When user says X or wants to Y",\n'
            '  "steps": [...],\n'
            '  "parameters": [...]\n'
            "}\n"
        )

        response = await self.llm.generate(
            [Message(role="user", content=prompt)],
            role=ModelRole.BRAIN,
            temperature=0.2,
            max_tokens=1200,
        )

        try:
            return json.loads(self._extract_json(response.content))
        except (json.JSONDecodeError, ValueError):
            logger.warning("Failed to parse skill definition from LLM response")
            return None

    def cleanup_old_traces(self) -> int:
        """Remove traces older than retention period."""
        cutoff = datetime.now(UTC) - timedelta(days=self._trace_retention_days)
        removed = 0
        for signature in list(self._trace_store.keys()):
            filtered = []
            for entry in self._trace_store[signature]:
                created_at = entry.get("created_at")
                if created_at:
                    try:
                        if datetime.fromisoformat(created_at) > cutoff:
                            filtered.append(entry)
                    except ValueError:
                        filtered.append(entry)
            if filtered:
                self._trace_store[signature] = filtered
            else:
                del self._trace_store[signature]
                removed += 1
        return removed

    @staticmethod
    def _extract_json(content: str) -> str:
        json_start = content.find("{")
        json_end = content.rfind("}")
        if json_start == -1 or json_end == -1 or json_end <= json_start:
            return "{}"
        return content[json_start : json_end + 1]

    async def _emit_event(self, event_type: EventType, payload: dict[str, Any]) -> None:
        try:
            await EventEmitter.emit(event_type, payload)
        except RuntimeError as exc:
            logger.debug("Event context not initialized", error=str(exc))
