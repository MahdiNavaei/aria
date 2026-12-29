"""Narrow deterministic contracts for controlled read-only browser demos."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast
from urllib.parse import urlsplit
from uuid import uuid4

from aria.config import get_settings
from aria.core.artifacts.evidence_bundle import verify_evidence_bundle
from aria.core.brain.state import AgentState, Plan, Step, StepStatus, TaskStatus
from aria.utils.net import extract_domains


@dataclass(frozen=True)
class _ControlledReadOnlyContract:
    goal: str
    domain: str
    host: str
    navigation_url: str
    path: str
    extraction_mode: str
    result_kind: str


_CONTROLLED_CONTRACTS = (
    _ControlledReadOnlyContract(
        goal=(
            "navigate to https://example.com and report the page title. "
            "do not click anything. do not submit anything. do not log in. "
            "do not apply to jobs. do not interact with irreversible external systems."
        ),
        domain="example.com",
        host="example.com",
        navigation_url="https://example.com",
        path="/",
        extraction_mode="title",
        result_kind="page_title",
    ),
    _ControlledReadOnlyContract(
        goal=(
            "navigate to https://www.python.org/ and report the page title. "
            "do not click anything. do not submit anything. do not log in. "
            "do not apply to jobs. do not interact with irreversible external systems."
        ),
        domain="python.org",
        host="www.python.org",
        navigation_url="https://www.python.org",
        path="/",
        extraction_mode="title",
        result_kind="page_title",
    ),
    _ControlledReadOnlyContract(
        goal=(
            "navigate to https://www.python.org/downloads/ and extract the page title, current "
            "visible python version or release text, and primary download text. do not click "
            "anything. do not submit anything. do not log in. do not interact with irreversible "
            "external systems."
        ),
        domain="python.org",
        host="www.python.org",
        navigation_url="https://www.python.org/downloads/",
        path="/downloads/",
        extraction_mode="python_downloads_structured",
        result_kind="python_downloads_structured",
    ),
    _ControlledReadOnlyContract(
        goal=(
            "navigate to https://www.python.org/downloads/ and extract the page title, main "
            "downloads header, current visible python version or release text, primary download "
            "text, and release date if visible. do not click anything. do not submit anything. "
            "do not log in. do not apply to jobs. do not interact with irreversible external "
            "systems."
        ),
        domain="python.org",
        host="www.python.org",
        navigation_url="https://www.python.org/downloads/",
        path="/downloads/",
        extraction_mode="python_downloads_multi_field",
        result_kind="python_downloads_multi_field",
    ),
    _ControlledReadOnlyContract(
        goal=(
            "navigate to https://www.python.org/downloads/ and extract the page title, main "
            "downloads header, current visible python version or release text, primary download "
            "text, release date if visible, standalone installer text, alternate os links text, "
            "testing release links text, and release notes label. do not click anything. do not "
            "submit anything. do not log in. do not apply to jobs. do not interact with "
            "irreversible external systems."
        ),
        domain="python.org",
        host="www.python.org",
        navigation_url="https://www.python.org/downloads/",
        path="/downloads/",
        extraction_mode="python_downloads_richer_private",
        result_kind="python_downloads_richer_private",
    ),
)
_INVALID_GOAL_MESSAGE = "Goal does not match a controlled read-only demo contract"
_ISO_DATE_PREFIX_LENGTH = 10
_PYTHON_VERSION_PATTERN = re.compile(r"\bPython\s+3(?:\.\d+){1,2}\b", re.IGNORECASE)
_RELEASE_DATE_PATTERN = re.compile(
    r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},\s+\d{4}\b",
    re.IGNORECASE,
)
_RESULT_KINDS_WITH_HEADER = {"python_downloads_multi_field", "python_downloads_richer_private"}
_RICHER_PRIVATE_RESULT_KIND = "python_downloads_richer_private"


def is_controlled_page_title_goal(goal: str) -> bool:
    """Return True only for an exact allowlisted read-only demo contract."""
    return _controlled_contract(goal) is not None


def build_controlled_page_title_plan(*, goal: str) -> Plan:
    """Build the smallest real BrowserAdapter/Hand plan for a controlled demo."""
    contract = _controlled_contract(goal)
    if contract is None:
        raise ValueError(_INVALID_GOAL_MESSAGE)
    extract_action = (
        "Read the current page title"
        if contract.result_kind == "page_title"
        else "Read the controlled Python downloads fields"
    )
    return Plan(
        plan_id=str(uuid4()),
        goal=goal,
        steps=[
            Step(
                step_id="step_1",
                action="Navigate to the explicitly requested safe demo page",
                capability="web.navigate",
                parameters={"url": contract.navigation_url},
                status=StepStatus.PENDING,
            ),
            Step(
                step_id="step_2",
                action=extract_action,
                capability="web.extract",
                parameters={"mode": contract.extraction_mode},
                status=StepStatus.PENDING,
            ),
        ],
    )


def is_controlled_page_title_step(
    *, goal: str, capability: str, parameters: dict[str, Any] | None
) -> bool:
    """Return True for one of the two read-only controlled-demo plan steps."""
    contract = _controlled_contract(goal)
    if contract is None:
        return False
    normalized_capability = str(capability or "").strip().lower()
    params = dict(parameters or {})
    if normalized_capability == "web.navigate":
        return _is_controlled_url(str(params.get("url") or ""), contract.host, contract.path)
    if normalized_capability == "web.extract":
        mode = str(params.get("mode") or "").strip().lower()
        if contract.extraction_mode == "title":
            return mode in {"title", "page_title"}
        return mode == contract.extraction_mode
    return False


def enforce_controlled_page_title_completion(state: AgentState) -> AgentState:
    """Require a real title, safe URL, and verified evidence bundle before completion."""
    if state.get("task_status") != TaskStatus.COMPLETED:
        return state
    contract = _controlled_contract(str(state.get("goal") or ""))
    if contract is None:
        return state

    result = state.get("last_result")
    result = dict(result) if isinstance(result, dict) else {}
    url = str(result.get("current_url") or result.get("url") or "").strip()
    evidence_ref = result.get("evidence_bundle_ref")
    evidence_ref = dict(evidence_ref) if isinstance(evidence_ref, dict) else {}
    manifest_path = _manifest_path(evidence_ref)

    failures: list[str] = []
    if not _is_controlled_url(url, contract.host, contract.path):
        failures.append("unexpected_or_missing_url")
    if contract.result_kind == "page_title":
        title = str(result.get("title") or "").strip()
        if not title:
            failures.append("missing_title")
    else:
        failures.extend(
            _structured_download_failures(
                result,
                require_header=contract.result_kind in _RESULT_KINDS_WITH_HEADER,
            )
        )
        if contract.result_kind == _RICHER_PRIVATE_RESULT_KIND:
            failures.extend(_richer_private_download_failures(result))
    if manifest_path is None or not manifest_path.is_file():
        failures.append("missing_evidence_manifest")
    elif not bool(verify_evidence_bundle(manifest_path).get("ok")):
        failures.append("invalid_evidence_bundle")

    updated = dict(state)
    if failures:
        updated["task_status"] = TaskStatus.FAILED
        updated["error"] = "controlled_demo_result_invalid"
        updated["error_code"] = "controlled_demo_result_invalid"
        updated["error_details"] = {"failures": failures}
        updated["last_update"] = datetime.now(UTC)
        return cast("AgentState", updated)

    demo_result, last_response = _build_controlled_demo_result(
        contract=contract,
        result=result,
        url=url,
        evidence=manifest_path.as_posix(),
    )
    updated["demo_result"] = demo_result
    updated["last_response"] = last_response
    updated["last_update"] = datetime.now(UTC)
    return cast("AgentState", updated)


def _build_controlled_demo_result(
    *,
    contract: _ControlledReadOnlyContract,
    result: dict[str, Any],
    url: str,
    evidence: str,
) -> tuple[dict[str, str], str]:
    if contract.result_kind == "page_title":
        title = str(result.get("title") or "").strip()
        demo_result = {
            "title": title,
            "url": url,
            "status": "completed",
            "evidence": evidence,
        }
        return demo_result, f"Title: {title}\nURL: {url}\nStatus: completed\nEvidence: {evidence}"

    page_title = str(result.get("page_title") or "").strip()
    release_text = str(result.get("release_or_version_text") or "").strip()
    primary_download_text = str(result.get("primary_download_text") or "").strip()
    demo_result = {
        "page_title": page_title,
        "url": url,
        "release_or_version_text": release_text,
        "primary_download_text": primary_download_text,
        "status": "completed",
        "evidence": evidence,
    }
    response_lines = [
        f"Page title: {page_title}",
        f"URL: {url}",
    ]
    if contract.result_kind in _RESULT_KINDS_WITH_HEADER:
        page_header = str(result.get("page_header") or "").strip()
        release_date = str(result.get("release_date") or "").strip()
        demo_result["page_header"] = page_header
        response_lines.append(f"Page header: {page_header}")
        if release_date:
            demo_result["release_date"] = release_date
            response_lines.append(f"Release date: {release_date}")
    if contract.result_kind == _RICHER_PRIVATE_RESULT_KIND:
        richer_fields = {
            "standalone_installer_text": "Standalone installer",
            "alternate_os_links_text": "Alternate OS links",
            "testing_release_links_text": "Testing release links",
            "release_notes_label": "Release notes label",
        }
        for field_name, label in richer_fields.items():
            field_value = str(result.get(field_name) or "").strip()
            demo_result[field_name] = field_value
            response_lines.append(f"{label}: {field_value}")
    response_lines.extend(
        [
            f"Release/version: {release_text}",
            f"Primary download: {primary_download_text}",
            "Status: completed",
            f"Evidence: {evidence}",
        ]
    )
    return demo_result, "\n".join(response_lines)


def _controlled_contract(goal: str) -> _ControlledReadOnlyContract | None:
    text = " ".join(str(goal or "").strip().lower().split())
    domains = extract_domains(text)
    for contract in _CONTROLLED_CONTRACTS:
        if text == contract.goal and domains == [contract.domain]:
            return contract
    return None


def _is_controlled_url(url: str, host: str, path: str) -> bool:
    try:
        parsed = urlsplit(str(url or "").strip())
    except ValueError:
        return False
    try:
        port = parsed.port
    except ValueError:
        return False
    return (
        parsed.scheme == "https"
        and str(parsed.hostname or "").lower() == host
        and port is None
        and not parsed.username
        and not parsed.password
        and parsed.path in ({path, ""} if path == "/" else {path})
        and not parsed.query
        and not parsed.fragment
    )


def _structured_download_failures(
    result: dict[str, Any],
    *,
    require_header: bool = False,
) -> list[str]:
    page_title = str(result.get("page_title") or "").strip()
    page_header = str(result.get("page_header") or "").strip()
    release_text = str(result.get("release_or_version_text") or "").strip()
    primary_download_text = str(result.get("primary_download_text") or "").strip()
    failures: list[str] = []
    if not page_title:
        failures.append("missing_page_title")
    elif "python" not in page_title.casefold() or "download" not in page_title.casefold():
        failures.append("invalid_page_title")
    if require_header:
        if not page_header:
            failures.append("missing_page_header")
        elif "download" not in page_header.casefold():
            failures.append("invalid_page_header")
    if not release_text:
        failures.append("missing_release_or_version_text")
    elif _PYTHON_VERSION_PATTERN.search(release_text) is None:
        failures.append("invalid_release_or_version_text")
    if not primary_download_text:
        failures.append("missing_primary_download_text")
    elif not {"download", "python"}.issubset(set(primary_download_text.casefold().split())):
        failures.append("invalid_primary_download_text")
    return failures


def _richer_private_download_failures(result: dict[str, Any]) -> list[str]:
    release_date = str(result.get("release_date") or "").strip()
    standalone_installer_text = str(result.get("standalone_installer_text") or "").strip()
    alternate_os_links_text = str(result.get("alternate_os_links_text") or "").strip()
    testing_release_links_text = str(result.get("testing_release_links_text") or "").strip()
    release_notes_label = str(result.get("release_notes_label") or "").strip()
    failures: list[str] = []
    if not release_date:
        failures.append("missing_release_date")
    elif _RELEASE_DATE_PATTERN.search(release_date) is None:
        failures.append("invalid_release_date")
    failures.extend(
        _required_text_contains_all(
            field_name="standalone_installer_text",
            value=standalone_installer_text,
            tokens=("standalone installer",),
        )
    )
    failures.extend(
        _required_text_contains_all(
            field_name="alternate_os_links_text",
            value=alternate_os_links_text,
            tokens=("windows", "linux/unix", "macos", "android", "other"),
        )
    )
    failures.extend(
        _required_text_contains_all(
            field_name="testing_release_links_text",
            value=testing_release_links_text,
            tokens=("development versions", "pre-releases", "docker images"),
        )
    )
    failures.extend(
        _required_text_contains_all(
            field_name="release_notes_label",
            value=release_notes_label,
            tokens=("release notes",),
        )
    )
    return failures


def _required_text_contains_all(
    *,
    field_name: str,
    value: str,
    tokens: tuple[str, ...],
) -> list[str]:
    if not value:
        return [f"missing_{field_name}"]
    folded = value.casefold()
    if not all(token in folded for token in tokens):
        return [f"invalid_{field_name}"]
    return []


def _manifest_path(evidence_ref: dict[str, Any]) -> Path | None:
    bundle_id = str(evidence_ref.get("evidence_bundle_id") or "").strip()
    run_id = str(evidence_ref.get("run_id") or "").strip()
    step_id = str(evidence_ref.get("step_id") or "").strip()
    created_at = str(evidence_ref.get("created_at") or "").strip()
    date_bucket = (
        created_at[:_ISO_DATE_PREFIX_LENGTH] if len(created_at) >= _ISO_DATE_PREFIX_LENGTH else ""
    )
    if not all((bundle_id, run_id, step_id, date_bucket)):
        return None
    return (
        Path(get_settings().learning.artifacts_dir)
        / "evidence"
        / date_bucket
        / run_id
        / step_id
        / bundle_id
        / "manifest.json"
    )
