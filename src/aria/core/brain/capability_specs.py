"""Schema-first capability specifications for Brain planning/execution."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from aria.core.schemas.execution import ExecutionConfig

_MINIMAL_OUTPUT_STATUS = ("status",)


class SideEffectLevel(str, Enum):
    """Normalized side-effect classification for one capability."""

    READ = "read"
    WRITE = "write"
    SUBMIT = "submit"


@dataclass(slots=True, frozen=True)
class CapabilitySpec:
    """Capability contract used by planner and executor."""

    capability_id: str
    params_model: type[BaseModel]
    output_model: type[BaseModel] | None = None
    expected_output_keys: tuple[str, ...] = ()
    side_effect_level: SideEffectLevel = SideEffectLevel.READ
    default_requires_human: bool = False
    default_execution_config: ExecutionConfig = field(default_factory=ExecutionConfig)
    success_signals: tuple[str, ...] = ()

    def validate_params(self, raw: dict[str, Any] | None) -> dict[str, Any]:
        """Validate and normalize raw params with spec model."""
        payload = dict(raw or {})
        model = self.params_model.model_validate(payload)
        return model.model_dump(mode="json")


@dataclass(slots=True, frozen=True)
class CapabilityValidationResult:
    """Result of capability schema validation."""

    ok: bool
    normalized_params: dict[str, Any]
    error_code: str | None = None
    error_message: str | None = None
    details: dict[str, Any] | None = None


class CapabilitySpecRegistry:
    """In-memory capability spec registry."""

    def __init__(self, specs: list[CapabilitySpec] | None = None) -> None:
        self._specs: dict[str, CapabilitySpec] = {}
        for spec in specs or []:
            self.register(spec)

    def register(self, spec: CapabilitySpec) -> None:
        self._specs[str(spec.capability_id)] = spec

    def get(self, capability_id: str) -> CapabilitySpec | None:
        return self._specs.get(str(capability_id))

    def has(self, capability_id: str) -> bool:
        return self.get(capability_id) is not None

    def validate(self, capability_id: str, raw_params: dict[str, Any] | None) -> CapabilityValidationResult:
        spec = self.get(capability_id)
        if spec is None:
            return CapabilityValidationResult(
                ok=False,
                normalized_params={},
                error_code="unknown_capability",
                error_message=f"Unknown capability: {capability_id}",
                details={"capability_id": capability_id},
            )
        try:
            normalized = spec.validate_params(raw_params)
        except ValidationError as exc:
            return CapabilityValidationResult(
                ok=False,
                normalized_params={},
                error_code="invalid_params",
                error_message=f"Invalid params for capability: {capability_id}",
                details={"capability_id": capability_id, "validation_errors": exc.errors()},
            )
        return CapabilityValidationResult(ok=True, normalized_params=normalized)

    def all_specs(self) -> dict[str, CapabilitySpec]:
        return dict(self._specs)

    def coverage_rows(self) -> list[dict[str, Any]]:
        """Return normalized rows for registry coverage reporting."""
        rows: list[dict[str, Any]] = []
        for capability_id in sorted(self._specs):
            spec = self._specs[capability_id]
            rows.append(
                {
                    "capability_id": capability_id,
                    "params_model_present": spec.params_model is not None,
                    "output_contract_present": bool(spec.output_model is not None or spec.expected_output_keys),
                    "side_effect_level": spec.side_effect_level.value,
                    "default_requires_human": bool(spec.default_requires_human),
                    "runtime_domain_affecting": capability_id.startswith("web."),
                },
            )
        return rows


class _AnyParams(BaseModel):
    model_config = ConfigDict(extra="allow")


class _NoParams(BaseModel):
    model_config = ConfigDict(extra="forbid")


class NavigateParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: str = Field(min_length=1)

    @model_validator(mode="after")
    def _block_local_and_metadata_urls(self) -> NavigateParams:
        candidate = str(self.url or "").strip()
        parsed = urlparse(candidate if "://" in candidate else f"https://{candidate}")
        scheme = str(parsed.scheme or "").strip().lower()
        host = str(parsed.hostname or "").strip().lower()
        if scheme == "file":
            msg = "file:// URLs are not allowed"
            raise ValueError(msg)
        blocked_hosts = {
            "localhost",
            "127.0.0.1",
            "0.0.0.0",
            "::1",
            "169.254.169.254",
            "metadata.google.internal",
        }
        if host in blocked_hosts:
            msg = f"Blocked local/metadata host: {host}"
            raise ValueError(msg)
        return self


class AgentParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    instruction: str = Field(min_length=1)


class ClickParams(BaseModel):
    model_config = ConfigDict(extra="allow")
    text: str | None = None
    uiref_id: str | None = None
    selector: str | None = None
    x: int | None = None
    y: int | None = None

    @model_validator(mode="after")
    def _ensure_target(self) -> ClickParams:
        has_target = bool(self.text or self.uiref_id or self.selector)
        has_coords = self.x is not None and self.y is not None
        if not (has_target or has_coords):
            msg = "click requires one of text/uiref_id/selector or x+y"
            raise ValueError(msg)
        return self


class FillParams(BaseModel):
    model_config = ConfigDict(extra="allow")
    value: str = Field(min_length=1)
    selector: str | None = None
    uiref_id: str | None = None

    @model_validator(mode="after")
    def _ensure_target(self) -> FillParams:
        if not (self.selector or self.uiref_id):
            msg = "fill requires selector or uiref_id"
            raise ValueError(msg)
        return self


class SelectParams(BaseModel):
    model_config = ConfigDict(extra="allow")
    value: str = Field(min_length=1)
    selector: str | None = None
    uiref_id: str | None = None

    @model_validator(mode="after")
    def _ensure_target(self) -> SelectParams:
        if not (self.selector or self.uiref_id):
            msg = "select requires selector or uiref_id"
            raise ValueError(msg)
        return self


class ExtractParams(BaseModel):
    model_config = ConfigDict(extra="allow")
    text: str | None = None


class ScrollParams(BaseModel):
    model_config = ConfigDict(extra="allow")
    direction: str = Field(default="down")
    amount: int = Field(default=600, ge=1)


class WaitParams(BaseModel):
    model_config = ConfigDict(extra="allow")
    seconds: float | None = Field(default=1.0, ge=0.0)
    text: str | None = None


class UploadParams(BaseModel):
    model_config = ConfigDict(extra="allow")
    path: str = Field(min_length=1)
    selector: str | None = None
    uiref_id: str | None = None

    @model_validator(mode="after")
    def _ensure_target(self) -> UploadParams:
        if not (self.selector or self.uiref_id):
            msg = "upload requires selector or uiref_id"
            raise ValueError(msg)
        return self


class MLMatchJobParams(BaseModel):
    model_config = ConfigDict(extra="allow")
    job_data: dict[str, Any]
    profile: dict[str, Any]


class MLCoverLetterParams(BaseModel):
    model_config = ConfigDict(extra="allow")
    job_data: dict[str, Any]
    profile: dict[str, Any]


class MLExtractJobInfoParams(BaseModel):
    model_config = ConfigDict(extra="allow")
    text: str = Field(min_length=1)


class WorkspacePathParams(BaseModel):
    """Path-bearing contract; actual containment is enforced by the runtime."""
    model_config = ConfigDict(extra="forbid")
    path: str = Field(min_length=1, max_length=4096)


class WorkspaceWriteParams(WorkspacePathParams):
    content: str
    protected: bool = False


class WorkspaceEditParams(WorkspacePathParams):
    old_text: str = Field(min_length=1)
    new_text: str


class WorkspaceRenameParams(WorkspacePathParams):
    destination: str = Field(min_length=1, max_length=4096)


class RepoSearchParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=1)
    path: str | None = None


class LocalGitScopeParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    path: str | None = None


class LocalGitLogParams(LocalGitScopeParams):
    limit: int = Field(default=20, ge=1, le=500)


class LocalGitBranchParams(LocalGitScopeParams):
    branch: str = Field(min_length=1, max_length=255)


class LocalGitCommitParams(LocalGitScopeParams):
    message: str = Field(min_length=1, max_length=4096)


def _embedding_workspace_specs() -> list[CapabilitySpec]:
    """Describe existing capability enum/safety contracts, not installed adapters.

    The embedding runtime must independently provide a workspace-bound adapter;
    stock Hand still fails closed when there is no matching adapter.
    """
    read = SideEffectLevel.READ
    write = SideEffectLevel.WRITE
    submit = SideEffectLevel.SUBMIT
    rows = [
        ("fs.write", WorkspaceWriteParams, write, False),
        ("git.status", LocalGitScopeParams, read, False),
        ("git.diff", LocalGitScopeParams, read, False),
        ("git.log", LocalGitLogParams, read, False),
        ("git.create_local_branch", LocalGitBranchParams, write, True),
        ("git.local_commit", LocalGitCommitParams, submit, True),
        ("repo.read_file", WorkspacePathParams, read, False),
        ("repo.search", RepoSearchParams, read, False),
        ("repo.write_file", WorkspaceWriteParams, write, False),
        ("repo.edit_file", WorkspaceEditParams, write, False),
        ("repo.modify_dependency_manifest", WorkspaceWriteParams, write, True),
        ("repo.modify_protected_config", WorkspaceWriteParams, write, True),
        ("repo.rename_protected_file", WorkspaceRenameParams, write, True),
    ]
    return [
        CapabilitySpec(
            capability, params_model=model, side_effect_level=effect,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS if effect != read else (),
            default_requires_human=human,
            default_execution_config=ExecutionConfig(timeout_ms=30_000, retry_count=0),
        )
        for capability, model, effect, human in rows
    ]


def _default_specs() -> list[CapabilitySpec]:
    return [
        *_embedding_workspace_specs(),
        CapabilitySpec(
            capability_id="web.agent",
            params_model=AgentParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.WRITE,
            default_execution_config=ExecutionConfig(timeout_ms=60_000, retry_count=1),
        ),
        CapabilitySpec(
            capability_id="web.navigate",
            params_model=NavigateParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.WRITE,
            default_execution_config=ExecutionConfig(timeout_ms=45_000, retry_count=1),
        ),
        CapabilitySpec(
            capability_id="web.click",
            params_model=ClickParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.SUBMIT,
            default_execution_config=ExecutionConfig(timeout_ms=30_000, retry_count=1),
        ),
        CapabilitySpec(
            capability_id="web.fill",
            params_model=FillParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.WRITE,
            default_execution_config=ExecutionConfig(timeout_ms=30_000, retry_count=1),
        ),
        CapabilitySpec(
            capability_id="web.select",
            params_model=SelectParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.WRITE,
            default_execution_config=ExecutionConfig(timeout_ms=30_000, retry_count=1),
        ),
        CapabilitySpec(
            capability_id="web.extract",
            params_model=ExtractParams,
            side_effect_level=SideEffectLevel.READ,
            default_execution_config=ExecutionConfig(timeout_ms=30_000, retry_count=0),
        ),
        CapabilitySpec(
            capability_id="web.screenshot",
            params_model=_NoParams,
            side_effect_level=SideEffectLevel.READ,
            default_execution_config=ExecutionConfig(timeout_ms=20_000, retry_count=0),
        ),
        CapabilitySpec(
            capability_id="web.scroll",
            params_model=ScrollParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.WRITE,
            default_execution_config=ExecutionConfig(timeout_ms=20_000, retry_count=0),
        ),
        CapabilitySpec(
            capability_id="web.wait",
            params_model=WaitParams,
            side_effect_level=SideEffectLevel.READ,
            default_execution_config=ExecutionConfig(timeout_ms=20_000, retry_count=0),
        ),
        CapabilitySpec(
            capability_id="web.upload",
            params_model=UploadParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.SUBMIT,
            default_requires_human=True,
            default_execution_config=ExecutionConfig(timeout_ms=45_000, retry_count=0),
        ),
        CapabilitySpec(
            capability_id="desktop.click",
            params_model=_AnyParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.SUBMIT,
            default_execution_config=ExecutionConfig(timeout_ms=30_000, retry_count=1),
        ),
        CapabilitySpec(
            capability_id="desktop.type",
            params_model=_AnyParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.SUBMIT,
            default_execution_config=ExecutionConfig(timeout_ms=30_000, retry_count=1),
        ),
        CapabilitySpec(
            capability_id="desktop.hotkey",
            params_model=_AnyParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.SUBMIT,
            default_execution_config=ExecutionConfig(timeout_ms=30_000, retry_count=1),
        ),
        CapabilitySpec(
            capability_id="desktop.screenshot",
            params_model=_NoParams,
            side_effect_level=SideEffectLevel.READ,
            default_execution_config=ExecutionConfig(timeout_ms=20_000, retry_count=0),
        ),
        CapabilitySpec(
            capability_id="desktop.find_window",
            params_model=_AnyParams,
            side_effect_level=SideEffectLevel.READ,
            default_execution_config=ExecutionConfig(timeout_ms=20_000, retry_count=0),
        ),
        CapabilitySpec(
            capability_id="desktop.focus_window",
            params_model=_AnyParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.WRITE,
            default_execution_config=ExecutionConfig(timeout_ms=20_000, retry_count=0),
        ),
        CapabilitySpec(
            capability_id="desktop.window.list",
            params_model=_AnyParams,
            side_effect_level=SideEffectLevel.READ,
            default_execution_config=ExecutionConfig(timeout_ms=20_000, retry_count=0),
        ),
        CapabilitySpec(
            capability_id="desktop.window.maximize",
            params_model=_AnyParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.WRITE,
            default_execution_config=ExecutionConfig(timeout_ms=20_000, retry_count=0),
        ),
        CapabilitySpec(
            capability_id="desktop.window.minimize",
            params_model=_AnyParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.WRITE,
            default_execution_config=ExecutionConfig(timeout_ms=20_000, retry_count=0),
        ),
        CapabilitySpec(
            capability_id="desktop.window.close",
            params_model=_AnyParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.SUBMIT,
            default_execution_config=ExecutionConfig(timeout_ms=20_000, retry_count=0),
        ),
        CapabilitySpec(
            capability_id="desktop.ui.find_element",
            params_model=_AnyParams,
            side_effect_level=SideEffectLevel.READ,
            default_execution_config=ExecutionConfig(timeout_ms=20_000, retry_count=0),
        ),
        CapabilitySpec(
            capability_id="desktop.ui.click_element",
            params_model=_AnyParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.SUBMIT,
            default_execution_config=ExecutionConfig(timeout_ms=20_000, retry_count=0),
        ),
        CapabilitySpec(
            capability_id="desktop.ui.type_in_element",
            params_model=_AnyParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.SUBMIT,
            default_execution_config=ExecutionConfig(timeout_ms=20_000, retry_count=0),
        ),
        CapabilitySpec(
            capability_id="desktop.ui.get_tree",
            params_model=_AnyParams,
            side_effect_level=SideEffectLevel.READ,
            default_execution_config=ExecutionConfig(timeout_ms=20_000, retry_count=0),
        ),
        CapabilitySpec(
            capability_id="desktop.move_mouse",
            params_model=_AnyParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.WRITE,
            default_execution_config=ExecutionConfig(timeout_ms=20_000, retry_count=0),
        ),
        CapabilitySpec(
            capability_id="cursor.open_file",
            params_model=_AnyParams,
            side_effect_level=SideEffectLevel.READ,
            default_execution_config=ExecutionConfig(timeout_ms=30_000, retry_count=0),
        ),
        CapabilitySpec(
            capability_id="cursor.edit",
            params_model=_AnyParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.SUBMIT,
            default_execution_config=ExecutionConfig(timeout_ms=45_000, retry_count=1),
        ),
        CapabilitySpec(
            capability_id="cursor.run_command",
            params_model=_AnyParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.SUBMIT,
            default_requires_human=True,
            default_execution_config=ExecutionConfig(timeout_ms=60_000, retry_count=0),
        ),
        CapabilitySpec(
            capability_id="cursor.chat",
            params_model=_AnyParams,
            side_effect_level=SideEffectLevel.READ,
            default_execution_config=ExecutionConfig(timeout_ms=30_000, retry_count=0),
        ),
        CapabilitySpec(
            capability_id="ml.match_job",
            params_model=MLMatchJobParams,
            side_effect_level=SideEffectLevel.READ,
            default_execution_config=ExecutionConfig(timeout_ms=30_000, retry_count=0),
        ),
        CapabilitySpec(
            capability_id="ml.generate_cover_letter",
            params_model=MLCoverLetterParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.WRITE,
            default_execution_config=ExecutionConfig(timeout_ms=45_000, retry_count=0),
        ),
        CapabilitySpec(
            capability_id="ml.extract_job_info",
            params_model=MLExtractJobInfoParams,
            side_effect_level=SideEffectLevel.READ,
            default_execution_config=ExecutionConfig(timeout_ms=30_000, retry_count=0),
        ),
        CapabilitySpec("brain.verify_product_page", params_model=_NoParams, side_effect_level=SideEffectLevel.READ),
        CapabilitySpec("brain.discover_seller_area", params_model=_NoParams, side_effect_level=SideEffectLevel.READ),
        CapabilitySpec(
            "brain.extract_and_persist_offers",
            params_model=_NoParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.WRITE,
        ),
        CapabilitySpec("brain.validate_offers", params_model=_NoParams, side_effect_level=SideEffectLevel.READ),
        CapabilitySpec(
            "brain.write_excel",
            params_model=_NoParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.WRITE,
        ),
        CapabilitySpec("brain.verify_learning_pipeline", params_model=_NoParams, side_effect_level=SideEffectLevel.READ),
        CapabilitySpec(
            "brain.write_run_report",
            params_model=_NoParams,
            expected_output_keys=_MINIMAL_OUTPUT_STATUS,
            side_effect_level=SideEffectLevel.WRITE,
        ),
    ]


_registry: CapabilitySpecRegistry | None = None


def get_capability_spec_registry() -> CapabilitySpecRegistry:
    """Return singleton capability spec registry."""
    global _registry  # noqa: PLW0603
    if _registry is None:
        _registry = CapabilitySpecRegistry(_default_specs())
    return _registry
