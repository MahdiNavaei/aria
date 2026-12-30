from collections import deque

import pytest

from aria.adapters.browser.adapter import BrowserAdapter
from aria.core.hand.capability import Capability, CapabilityResult, ExecutionContext


@pytest.mark.asyncio
async def test_execute_without_page_returns_failure() -> None:
    adapter = BrowserAdapter()
    context = ExecutionContext(session_id="sess-1", domain="job_apply")

    result = await adapter._execute_capability(
        Capability.WEB_CLICK,
        {"selector": "#submit"},
        context,
    )

    assert result.success is False
    assert result.error == "Browser page not initialized"


@pytest.mark.asyncio
async def test_python_downloads_structured_extract_is_url_locked_and_complete() -> None:
    class _FakePage:
        url = "https://www.python.org/downloads/"

        async def title(self) -> str:
            return "Download Python | Python.org"

        async def evaluate(self, _script: str) -> dict[str, str]:
            assert "document.body.innerText" in _script
            assert "^Download Python\\b" in _script
            return {
                "release_or_version_text": "Python 3.14.5",
                "primary_download_text": "Download Python install manager",
            }

    adapter = BrowserAdapter()
    adapter._page = _FakePage()

    result = await adapter._extract({"mode": "python_downloads_structured"})

    assert result.success is True
    assert result.data == {
        "page_title": "Download Python | Python.org",
        "release_or_version_text": "Python 3.14.5",
        "primary_download_text": "Download Python install manager",
    }

    adapter._page.url = "https://www.python.org/"
    rejected = await adapter._extract({"mode": "python_downloads_structured"})
    assert rejected.success is False
    assert rejected.error == "controlled_structured_extraction_wrong_url"


@pytest.mark.asyncio
async def test_python_downloads_structured_extract_fails_closed_when_fields_missing() -> None:
    class _FakePage:
        url = "https://www.python.org/downloads/"

        async def title(self) -> str:
            return "Download Python | Python.org"

        async def evaluate(self, _script: str) -> dict[str, str]:
            return {"release_or_version_text": "", "primary_download_text": ""}

    adapter = BrowserAdapter()
    adapter._page = _FakePage()

    result = await adapter._extract({"mode": "python_downloads_structured"})

    assert result.success is False
    assert result.error == "controlled_structured_extraction_incomplete"
    assert result.data == {
        "page_title": "Download Python | Python.org",
        "release_or_version_text": "",
        "primary_download_text": "",
    }


@pytest.mark.asyncio
async def test_python_downloads_multi_field_extract_includes_visible_header_and_date() -> None:
    class _FakePage:
        url = "https://www.python.org/downloads/"

        async def title(self) -> str:
            return "Download Python | Python.org"

        async def evaluate(self, _script: str) -> dict[str, str]:
            assert "ol.list-row-container li" in _script
            assert "page_header" in _script
            assert "release_date" in _script
            return {
                "page_header": "Download the latest version for Windows",
                "release_or_version_text": "Python 3.14.5",
                "primary_download_text": "Download Python install manager",
                "release_date": "May 10, 2026",
            }

    adapter = BrowserAdapter()
    adapter._page = _FakePage()

    result = await adapter._extract({"mode": "python_downloads_multi_field"})

    assert result.success is True
    assert result.data == {
        "page_title": "Download Python | Python.org",
        "release_or_version_text": "Python 3.14.5",
        "primary_download_text": "Download Python install manager",
        "page_header": "Download the latest version for Windows",
        "release_date": "May 10, 2026",
    }

    adapter._page.url = "https://www.python.org/downloads/?source=demo"
    rejected = await adapter._extract({"mode": "python_downloads_multi_field"})
    assert rejected.success is False
    assert rejected.error == "controlled_structured_extraction_wrong_url"


@pytest.mark.asyncio
async def test_python_downloads_richer_private_extract_includes_visible_notes() -> None:
    class _FakePage:
        url = "https://www.python.org/downloads/"

        async def title(self) -> str:
            return "Download Python | Python.org"

        async def evaluate(self, _script: str) -> dict[str, str]:
            assert "standalone_installer_text" in _script
            assert "alternate_os_links_text" in _script
            assert "testing_release_links_text" in _script
            assert "release_notes_label" in _script
            return {
                "page_header": "Download the latest version for Windows",
                "release_or_version_text": "Python 3.14.5",
                "primary_download_text": "Download Python install manager",
                "release_date": "May 10, 2026",
                "standalone_installer_text": "Or get the standalone installer for Python 3.14.5",
                "alternate_os_links_text": (
                    "Looking for Python with a different OS? Python for Windows, "
                    "Linux/UNIX, macOS, Android, other"
                ),
                "testing_release_links_text": (
                    "Want to help test development versions of Python 3.15? "
                    "Pre-releases, Docker images"
                ),
                "release_notes_label": "Release notes",
            }

    adapter = BrowserAdapter()
    adapter._page = _FakePage()

    result = await adapter._extract({"mode": "python_downloads_richer_private"})

    assert result.success is True
    assert result.data == {
        "page_title": "Download Python | Python.org",
        "release_or_version_text": "Python 3.14.5",
        "primary_download_text": "Download Python install manager",
        "page_header": "Download the latest version for Windows",
        "release_date": "May 10, 2026",
        "standalone_installer_text": "Or get the standalone installer for Python 3.14.5",
        "alternate_os_links_text": (
            "Looking for Python with a different OS? Python for Windows, Linux/UNIX, "
            "macOS, Android, other"
        ),
        "testing_release_links_text": (
            "Want to help test development versions of Python 3.15? Pre-releases, Docker images"
        ),
        "release_notes_label": "Release notes",
    }

    adapter._page.url = "https://www.python.org/downloads/#notes"
    rejected = await adapter._extract({"mode": "python_downloads_richer_private"})
    assert rejected.success is False
    assert rejected.error == "controlled_structured_extraction_wrong_url"


@pytest.mark.asyncio
async def test_upload_returns_manual_fallback_when_set_input_files_is_unsupported(tmp_path) -> None:  # noqa: ANN001
    class _LocatorWithoutUpload:
        def __init__(self) -> None:
            self.first = self

        async def count(self) -> int:
            return 1

    class _FakePage:
        def get_by_label(self, _target: str, exact: bool = False):  # noqa: ARG002
            return _LocatorWithoutUpload()

    upload_file = tmp_path / "resume.pdf"
    upload_file.write_text("dummy", encoding="utf-8")

    adapter = BrowserAdapter()
    adapter._page = _FakePage()

    result = await adapter._upload(
        {
            "selector": "Upload Resume",
            "file_path": str(upload_file),
        },
    )

    assert result.success is False
    assert result.error == "upload_not_supported"
    assert result.data is not None
    assert result.data["error_code"] == "upload_not_supported"
    assert result.data["requires_manual_upload"] is True


@pytest.mark.asyncio
async def test_upload_returns_file_not_found_for_missing_path(tmp_path) -> None:  # noqa: ANN001
    adapter = BrowserAdapter()
    adapter._page = object()

    missing = tmp_path / "missing_resume.pdf"
    result = await adapter._upload({"selector": "Upload Resume", "file_path": str(missing)})

    assert result.success is False
    assert result.error == "upload_file_not_found"
    assert result.data is not None
    assert result.data["error_code"] == "upload_file_not_found"


@pytest.mark.asyncio
async def test_upload_uses_set_input_files_when_supported(tmp_path) -> None:  # noqa: ANN001
    called: dict[str, str] = {}

    class _LocatorWithUpload:
        def __init__(self) -> None:
            self.first = self

        async def count(self) -> int:
            return 1

        async def set_input_files(self, file_path: str) -> None:
            called["file_path"] = file_path

    class _FakePage:
        def get_by_label(self, _target: str, exact: bool = False):  # noqa: ARG002
            return _LocatorWithUpload()

    upload_file = tmp_path / "resume.pdf"
    upload_file.write_text("dummy", encoding="utf-8")

    adapter = BrowserAdapter()
    adapter._page = _FakePage()

    result = await adapter._upload(
        {
            "selector": "Upload Resume",
            "file_path": str(upload_file),
        },
    )

    assert result.success is True
    assert called["file_path"] == str(upload_file)


@pytest.mark.asyncio
async def test_execute_does_not_trigger_browser_use_fallback_for_navigate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    adapter = BrowserAdapter()
    adapter._browser_use_enabled = True
    context = ExecutionContext(session_id="sess-nav", domain="desktop")
    called = {"nl": 0}

    async def _fake_emit(*_args, **_kwargs):  # noqa: ANN001
        return None

    async def _fake_ensure() -> bool:
        return True

    async def _fake_execute_capability(_cap, _params, _ctx):  # noqa: ANN001
        return CapabilityResult.fail("navigate_failed")

    async def _fake_nl(_instruction, _context):  # noqa: ANN001
        called["nl"] += 1
        return CapabilityResult.ok({"success": True})

    monkeypatch.setattr(adapter, "_emit_event", _fake_emit)
    monkeypatch.setattr(adapter, "_ensure_page_ready", _fake_ensure)
    monkeypatch.setattr(adapter, "_execute_capability", _fake_execute_capability)
    monkeypatch.setattr(adapter, "execute_natural_language", _fake_nl)

    result = await adapter.execute(Capability.WEB_NAVIGATE, {"url": "https://example.com"}, context)
    assert result.success is False
    assert called["nl"] == 0


@pytest.mark.asyncio
async def test_execute_does_not_fallback_when_runtime_safety_blocks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    adapter = BrowserAdapter()
    adapter._browser_use_enabled = True
    adapter._page = object()
    context = ExecutionContext(session_id="sess-safe-block", domain="job_apply")
    called = {"nl": 0}

    async def _fake_emit(*_args, **_kwargs):  # noqa: ANN001
        return None

    async def _fake_ensure() -> bool:
        return True

    async def _fake_execute_capability(_cap, _params, _ctx):  # noqa: ANN001
        return CapabilityResult.fail(
            "blocked",
            data={"safety_decision": "block", "error_code": "runtime_domain_blocked"},
        )

    async def _fake_nl(_instruction, _context):  # noqa: ANN001
        called["nl"] += 1
        return CapabilityResult.ok({"success": True})

    monkeypatch.setattr(adapter, "_emit_event", _fake_emit)
    monkeypatch.setattr(adapter, "_ensure_page_ready", _fake_ensure)
    monkeypatch.setattr(adapter, "_execute_capability", _fake_execute_capability)
    async def _identity_runtime_guard(**kwargs):  # noqa: ANN003
        return kwargs["result"]

    monkeypatch.setattr(adapter, "_post_action_runtime_guard", _identity_runtime_guard)
    monkeypatch.setattr(adapter, "execute_natural_language", _fake_nl)

    result = await adapter.execute(Capability.WEB_CLICK, {"text": "Go"}, context)
    assert result.success is False
    assert called["nl"] == 0


def test_adapter_capabilities_contains_navigation() -> None:
    adapter = BrowserAdapter()
    assert Capability.WEB_NAVIGATE in adapter.capabilities
    assert Capability.WEB_AGENT in adapter.capabilities


@pytest.mark.asyncio
async def test_scroll_uses_parameterized_evaluate_calls() -> None:
    class _FakePage:
        def __init__(self) -> None:
            self.calls: list[tuple[str, int]] = []

        async def evaluate(self, script: str, value: int) -> None:
            self.calls.append((script, value))

    adapter = BrowserAdapter()
    fake_page = _FakePage()
    adapter._page = fake_page

    down_result = await adapter._scroll({"direction": "down", "amount": 150})
    up_result = await adapter._scroll({"direction": "up", "amount": 75})

    assert down_result.success is True
    assert up_result.success is True
    assert fake_page.calls == [
        ("(value) => window.scrollBy(0, value)", 150),
        ("(value) => window.scrollBy(0, -value)", 75),
    ]


@pytest.mark.asyncio
async def test_execute_syncs_eye_screenshot_page(monkeypatch: pytest.MonkeyPatch) -> None:
    class _FakeScreenshotService:
        def __init__(self) -> None:
            self.page = None

        def set_browser_page(self, page) -> None:  # noqa: ANN001
            self.page = page

    class _FakeEye:
        def __init__(self) -> None:
            self.screenshot_service = _FakeScreenshotService()

    adapter = BrowserAdapter()
    adapter._page = object()
    adapter._eye = _FakeEye()
    context = ExecutionContext(session_id="sess-eye", domain="job_apply")

    async def _fake_execute_capability(_capability, _parameters, _context):  # noqa: ANN001
        return CapabilityResult.ok({"ok": True})

    monkeypatch.setattr(adapter, "_execute_capability", _fake_execute_capability)

    result = await adapter.execute(Capability.WEB_WAIT, {"timeout": 1}, context)
    assert result.success is True
    assert adapter._eye.screenshot_service.page is adapter._page


@pytest.mark.asyncio
async def test_navigate_uses_execution_context_timeout_and_wait_until() -> None:
    class _FakePage:
        def __init__(self) -> None:
            self.url = "https://example.com"
            self.goto_calls: list[tuple[str, str, int | None]] = []

        async def goto(self, url: str, wait_until: str, timeout: int | None = None) -> None:
            self.goto_calls.append((url, wait_until, timeout))

        async def title(self) -> str:
            return "Example"

    adapter = BrowserAdapter()
    fake_page = _FakePage()
    adapter._page = fake_page

    result = await adapter._navigate(
        {"url": "https://example.com", "wait_until": "load", "timeout": 1},
        ExecutionContext(session_id="sess-nav-timeout", domain="job_apply", timeout=45),
    )

    assert result.success is True
    assert fake_page.goto_calls == [("https://example.com", "load", 45000)]


@pytest.mark.asyncio
async def test_navigate_invalid_wait_until_falls_back_to_domcontentloaded() -> None:
    class _FakePage:
        def __init__(self) -> None:
            self.url = "https://example.com"
            self.goto_calls: list[tuple[str, str, int | None]] = []

        async def goto(self, url: str, wait_until: str, timeout: int | None = None) -> None:
            self.goto_calls.append((url, wait_until, timeout))

        async def title(self) -> str:
            return "Example"

    adapter = BrowserAdapter()
    fake_page = _FakePage()
    adapter._page = fake_page

    result = await adapter._navigate(
        {"url": "https://example.com", "wait_until": "invalid", "timeout": "bad"},
        ExecutionContext(session_id="sess-nav-fallback", domain="job_apply", timeout=0),
    )

    assert result.success is True
    assert fake_page.goto_calls == [("https://example.com", "domcontentloaded", None)]


@pytest.mark.asyncio
async def test_navigate_retries_with_www_fallback_on_connection_timeout() -> None:
    class _FakePage:
        def __init__(self) -> None:
            self.url = "about:blank"
            self.goto_calls: list[tuple[str, str, int | None]] = []
            self._attempt = 0

        async def goto(self, url: str, wait_until: str, timeout: int | None = None) -> None:
            self.goto_calls.append((url, wait_until, timeout))
            self._attempt += 1
            if self._attempt == 1:
                raise Exception(f"Page.goto: net::ERR_CONNECTION_TIMED_OUT at {url}")  # noqa: TRY002
            self.url = url

        async def title(self) -> str:
            return "Digikala"

    adapter = BrowserAdapter()
    fake_page = _FakePage()
    adapter._page = fake_page

    result = await adapter._navigate(
        {"url": "https://digikala.com", "wait_until": "domcontentloaded"},
        ExecutionContext(session_id="sess-nav-www-fallback", domain="job_apply", timeout=0),
    )

    assert result.success is True
    assert fake_page.goto_calls == [
        ("https://digikala.com", "domcontentloaded", None),
        ("https://www.digikala.com/", "domcontentloaded", None),
    ]
    assert (result.data or {}).get("fallback_used") is True
    assert (result.data or {}).get("fallback_from") == "https://digikala.com"
    assert (result.data or {}).get("fallback_to") == "https://www.digikala.com/"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "url,error_text",
    [
        ("file:///etc/passwd", "Blocked scheme"),
        ("http://localhost:8000", "Blocked local/metadata host"),
        ("http://169.254.169.254/latest/meta-data/", "Blocked local/metadata host"),
    ],
)
async def test_navigate_blocks_local_and_metadata_urls(url: str, error_text: str) -> None:
    adapter = BrowserAdapter()
    result = await adapter._navigate(
        {"url": url},
        ExecutionContext(session_id="sess-nav-block", domain="job_apply", timeout=10),
    )
    assert result.success is False
    assert error_text in str(result.error)


@pytest.mark.asyncio
async def test_agent_capability_requires_ready_page_for_execution() -> None:
    adapter = BrowserAdapter()
    context = ExecutionContext(session_id="sess-agent", domain="job_apply")
    result = await adapter._execute_capability(
        Capability.WEB_AGENT,
        {"instruction": "do it"},
        context,
    )
    assert result.success is False
    assert result.error == "Browser page not initialized"


@pytest.mark.asyncio
async def test_agent_capability_runs_deterministic_agent_loop(monkeypatch: pytest.MonkeyPatch) -> None:
    adapter = BrowserAdapter()
    context = ExecutionContext(session_id="sess-agent-loop", domain="job_apply")

    async def _fake_ensure() -> bool:
        return True

    async def _fake_snapshot() -> dict[str, object]:
        return {
            "url": "https://example.com/item",
            "title": "Example Item",
            "text": "example content",
            "links": [],
            "actions": [],
            "inputs": [],
        }

    async def _fake_visual_context(**_kwargs):  # noqa: ANN003
        return {}

    async def _fake_extract(**_kwargs):  # noqa: ANN003
        return {"complete": True, "result": {"ok": True}, "reason": "ready"}

    monkeypatch.setattr(adapter, "_ensure_page_ready", _fake_ensure)
    monkeypatch.setattr(adapter, "_collect_page_snapshot", _fake_snapshot)
    monkeypatch.setattr(adapter, "_collect_visual_context", _fake_visual_context)
    monkeypatch.setattr(adapter, "_extract_structured_result_with_llm", _fake_extract)

    result = await adapter._execute_capability(
        Capability.WEB_AGENT,
        {"instruction": "Extract item details"},
        context,
    )

    assert result.success is True
    assert isinstance(result.data, dict)
    assert result.data.get("action_type") == "web_agent"


def test_extract_first_json_object_parses_embedded_payload() -> None:
    payload = BrowserAdapter._extract_first_json_object('prefix {"ok": true, "value": 1} suffix')
    assert payload == {"ok": True, "value": 1}


def test_sanitize_url_removes_trailing_punctuation() -> None:
    assert BrowserAdapter._sanitize_url("https://example.com/path).") == "https://example.com/path"
    assert BrowserAdapter._sanitize_url("not-a-url") == ""


def test_load_runtime_lessons_matches_overlapping_instruction(tmp_path) -> None:  # noqa: ANN001
    adapter = BrowserAdapter()
    lessons_path = tmp_path / "lessons.jsonl"
    lessons_path.write_text(
        "\n".join(
            [
                '{"instruction":"open marketplace and collect offers","success":false,"reason":"timeout","last_action":"click_text","last_error":"not found","final_url":"https://a"}',
                '{"instruction":"unrelated desktop action","success":true,"reason":"ok","last_action":"type","last_error":"","final_url":"https://b"}',
            ],
        ),
        encoding="utf-8",
    )
    adapter._adaptive_lessons_path = lessons_path

    lessons = adapter._load_runtime_lessons("collect offers from marketplace page")
    assert len(lessons) == 1
    assert lessons[0]["last_action"] == "click_text"


def test_save_runtime_lesson_writes_jsonl(tmp_path) -> None:  # noqa: ANN001
    adapter = BrowserAdapter()
    adapter._adaptive_lessons_path = tmp_path / "lessons" / "runtime.jsonl"
    adapter._save_runtime_lesson(
        instruction="open site and extract offers",
        success=False,
        history=[{"action": "click_text", "error": "not found"}],
        reason="no_progress",
        final_url="https://example.com",
    )
    content = adapter._adaptive_lessons_path.read_text(encoding="utf-8")
    assert "open site and extract offers" in content
    assert "no_progress" in content


@pytest.mark.asyncio
async def test_execute_with_browser_use_returns_disabled_result() -> None:
    adapter = BrowserAdapter()
    context = ExecutionContext(session_id="sess-fallback", domain="job_apply")
    result = await adapter._execute_with_browser_use("Open https://example.com", context)
    assert result["success"] is False
    assert result["action_type"] == "agent_disabled"
    assert result["error"] == "browser_agent_loop_disabled"


@pytest.mark.asyncio
async def test_execute_natural_language_is_disabled() -> None:
    adapter = BrowserAdapter()
    result = await adapter.execute_natural_language(
        "Open the site and decide next actions",
        ExecutionContext(session_id="sess-nl-disabled", domain="job_apply"),
    )
    assert result.success is False
    assert isinstance(result.data, dict)
    assert result.data.get("error_code") == "browser_agent_loop_disabled"
    assert result.data.get("safety_decision") == "require_human"


def test_recovery_navigate_from_links_rejects_tracking_domain_outside_goal_scope() -> None:
    adapter = BrowserAdapter()
    snapshot = {
        "url": "https://www.digikala.com/",
        "links": [
            {
                "href": (
                    "https://www.digikalajet.com/?utm_source=digikala&utm_medium=topbanner"
                    "&promo_name=%D9%85%DA%AF%D8%A7%D8%AA%D8%AE%D9%81%DB%8C%D9%81"
                ),
                "text": "مگاتخفیف",
            },
        ],
    }
    instruction = "لطفا برو داخل سایت digikala.com و محصول Galaxy S25 Ultra را پیدا کن"

    action = adapter._recovery_navigate_from_links(snapshot, instruction)
    assert action is None


def test_recovery_navigate_from_links_penalizes_recent_loop_urls() -> None:
    adapter = BrowserAdapter()
    snapshot = {
        "url": "https://www.digikala.com/search/?q=galaxy+s25",
        "links": [
            {
                "href": "https://www.digikala.com/search/category-mobile-phone/samsung-s25/",
                "text": "نتایج دسته‌بندی S25",
            },
            {
                "href": "https://www.digikala.com/product/dkp-123456/galaxy-s25-ultra/",
                "text": "Samsung Galaxy S25 Ultra",
            },
        ],
    }
    instruction = "قیمت گوشی موبایل سامسونگ Galaxy S25 Ultra را پیدا کن"
    action = adapter._recovery_navigate_from_links(
        snapshot,
        instruction,
        action_history=[
            {
                "action": "navigate",
                "success": True,
                "url": "https://www.digikala.com/search/category-mobile-phone/samsung-s25/",
            },
        ],
    )

    assert action is not None
    assert str(action["parameters"].get("url") or "").startswith("https://www.digikala.com/product/")


def test_recovery_navigate_from_links_prefers_critical_product_match_over_capacity_only_match() -> None:
    adapter = BrowserAdapter()
    snapshot = {
        "url": "https://www.digikala.com/search/?q=galaxy+s25+ultra",
        "links": [
            {
                "href": "https://www.digikala.com/product/dkp-17580036/redmi-note-14-4g-256-8/",
                "text": "گوشی شیائومی Redmi Note 14 ظرفیت 256 رم 8",
            },
            {
                "href": "https://www.digikala.com/product/dkp-123456/galaxy-s25-ultra-256-12/",
                "text": "گوشی سامسونگ Galaxy S25 Ultra ظرفیت 256 رم 12",
            },
        ],
    }
    instruction = "قیمت گوشی موبایل سامسونگ Galaxy S25 Ultra ظرفیت 256 رم 12 را پیدا کن"
    action = adapter._recovery_navigate_from_links(snapshot, instruction)

    assert action is not None
    assert "dkp-123456" in str(action["parameters"].get("url") or "")


def test_recovery_navigate_from_links_prefers_product_links_snapshot_pool() -> None:
    adapter = BrowserAdapter()
    snapshot = {
        "url": "https://www.digikala.com/search/?q=galaxy+s25+ultra",
        "links": [
            {
                "href": "https://www.digikala.com/search/category-mobile-phone/samsung/",
                "text": "گوشی های سامسونگ",
            },
            {
                "href": "https://www.digikala.com/tags/samsung-s25/",
                "text": "گوشی Samsung S25",
            },
        ],
        "product_links": [
            {
                "href": "https://www.digikala.com/product/dkp-111111/galaxy-s24-ultra-256-12/",
                "text": "گوشی سامسونگ Galaxy S24 Ultra ظرفیت 256 رم 12",
            },
            {
                "href": "https://www.digikala.com/product/dkp-222222/galaxy-s25-ultra-256-12/",
                "text": "گوشی سامسونگ Galaxy S25 Ultra ظرفیت 256 رم 12",
            },
        ],
    }
    instruction = "قیمت گوشی موبایل سامسونگ Galaxy S25 Ultra ظرفیت 256 رم 12 را پیدا کن"

    action = adapter._recovery_navigate_from_links(snapshot, instruction)

    assert action is not None
    assert "dkp-222222" in str(action["parameters"].get("url") or "")


def test_recovery_navigate_from_links_skips_previous_mismatch_url() -> None:
    adapter = BrowserAdapter()
    snapshot = {
        "url": "https://www.digikala.com/search/?q=galaxy+s25+ultra",
        "links": [],
        "product_links": [
            {
                "href": "https://www.digikala.com/product/dkp-111111/galaxy-s24-ultra-256-12/",
                "text": "گوشی سامسونگ Galaxy S24 Ultra ظرفیت 256 رم 12",
            },
            {
                "href": "https://www.digikala.com/product/dkp-222222/galaxy-s25-ultra-256-12/",
                "text": "گوشی سامسونگ Galaxy S25 Ultra ظرفیت 256 رم 12",
            },
        ],
    }
    instruction = "قیمت گوشی موبایل سامسونگ Galaxy S25 Ultra ظرفیت 256 رم 12 را پیدا کن"
    action = adapter._recovery_navigate_from_links(
        snapshot,
        instruction,
        action_history=[
            {
                "action": "navigate",
                "success": False,
                "error": "target_product_mismatch:model_signature_mismatch",
                "url": "https://www.digikala.com/product/dkp-111111/galaxy-s24-ultra-256-12/",
            },
        ],
    )

    assert action is not None
    assert "dkp-222222" in str(action["parameters"].get("url") or "")


@pytest.mark.asyncio
async def test_decide_next_action_prefers_search_url_bootstrap_for_product_lookup() -> None:
    adapter = BrowserAdapter()
    snapshot = {
        "url": "https://www.digikala.com/",
        "links": [
            {
                "href": (
                    "https://www.digikalajet.com/?utm_source=digikala&utm_medium=topbanner"
                    "&campaign=mega"
                ),
                "text": "مگاتخفیف",
            },
            {
                "href": "https://www.digikala.com/product/dkp-123456/",
                "text": "گوشی موبایل سامسونگ Galaxy S25 Ultra",
            },
        ],
        "actions": [],
        "inputs": [],
    }

    instruction = (
        "لطفا برو توی سایت www.digikala.com و صفحه محصول گوشی موبایل سامسونگ "
        "Galaxy S25 Ultra را باز کن"
    )
    action_plan = await adapter._decide_next_action_with_brain(
        instruction=instruction,
        snapshot=snapshot,
        action_history=[],
        extraction_reason="not_ready",
        lessons=[],
        visual_context={},
        blocked_actions=set(),
        blocked_click_targets=set(),
        recent_errors=[],
    )

    assert action_plan["action"] == "navigate"
    assert action_plan["reason"] == "deterministic_product_search_url_bootstrap"
    assert "/search/?q=" in str(action_plan["parameters"].get("url") or "")


@pytest.mark.asyncio
async def test_decide_next_action_skips_auth_click_candidate_for_product_lookup() -> None:
    adapter = BrowserAdapter()
    snapshot = {
        "url": "https://www.digikala.com/search/?q=galaxy+s25+ultra",
        "links": [],
        "product_links": [],
        "actions": ["ورود", "ثبت نام"],
        "inputs": [],
    }
    instruction = "قیمت گوشی موبایل سامسونگ Galaxy S25 Ultra را در دیجی‌کالا پیدا کن"
    action_plan = await adapter._decide_next_action_with_brain(
        instruction=instruction,
        snapshot=snapshot,
        action_history=[
            {
                "action": "navigate",
                "success": True,
                "reason": "deterministic_product_search_url_bootstrap",
                "url": "https://www.digikala.com/search/?q=galaxy+s25+ultra",
            },
        ],
        extraction_reason="not_ready",
        lessons=[],
        visual_context={},
        blocked_actions=set(),
        blocked_click_targets=set(),
        recent_errors=[],
    )

    assert action_plan["action"] in {"navigate", "scroll", "search_query"}
    assert action_plan["action"] != "click_text"


@pytest.mark.asyncio
async def test_decide_next_action_product_lookup_bootstraps_search() -> None:
    adapter = BrowserAdapter()
    snapshot = {
        "url": "https://www.digikala.com/",
        "links": [],
        "actions": [],
        "inputs": [{"tag": "input", "placeholder": "Search products"}],
    }
    instruction = "قیمت گوشی موبایل سامسونگ Galaxy S25 Ultra را در دیجی‌کالا پیدا کن"
    action_plan = await adapter._decide_next_action_with_brain(
        instruction=instruction,
        snapshot=snapshot,
        action_history=[],
        extraction_reason="not_ready",
        lessons=[],
        visual_context={},
        blocked_actions=set(),
        blocked_click_targets=set(),
        recent_errors=[],
    )

    assert action_plan["action"] == "search_query"
    assert action_plan["reason"] == "deterministic_product_search_bootstrap"


@pytest.mark.asyncio
async def test_decide_next_action_product_lookup_uses_search_url_when_input_not_detected() -> None:
    adapter = BrowserAdapter()
    snapshot = {
        "url": "https://www.digikala.com/",
        "links": [{"href": "https://www.digikala.com/product/dkp-111/", "text": "محصول ویژه"}],
        "actions": [],
        "inputs": [],
    }
    instruction = "لطفا قیمت گوشی موبایل سامسونگ Galaxy S25 Ultra را در دیجی‌کالا پیدا کن"
    action_plan = await adapter._decide_next_action_with_brain(
        instruction=instruction,
        snapshot=snapshot,
        action_history=[],
        extraction_reason="not_ready",
        lessons=[],
        visual_context={},
        blocked_actions=set(),
        blocked_click_targets=set(),
        recent_errors=[],
    )

    assert action_plan["action"] == "navigate"
    assert action_plan["reason"] == "deterministic_product_search_url_bootstrap"
    assert "/search/?q=" in str(action_plan["parameters"].get("url") or "")


@pytest.mark.asyncio
async def test_decide_next_action_does_not_repeat_search_url_bootstrap_after_success() -> None:
    adapter = BrowserAdapter()
    search_url = "https://www.digikala.com/search/?q=galaxy+s25+ultra"
    snapshot = {
        "url": search_url,
        "links": [
            {
                "href": "https://www.digikala.com/product/dkp-123456/galaxy-s25-ultra/",
                "text": "Samsung Galaxy S25 Ultra",
            },
        ],
        "actions": [],
        "inputs": [],
    }
    instruction = "لطفا قیمت گوشی موبایل سامسونگ Galaxy S25 Ultra را پیدا کن"
    action_plan = await adapter._decide_next_action_with_brain(
        instruction=instruction,
        snapshot=snapshot,
        action_history=[
            {
                "action": "navigate",
                "success": True,
                "reason": "deterministic_product_search_url_bootstrap",
                "url": search_url,
            },
        ],
        extraction_reason="not_ready",
        lessons=[],
        visual_context={},
        blocked_actions=set(),
        blocked_click_targets=set(),
        recent_errors=[],
    )

    assert action_plan["reason"] != "deterministic_product_search_url_bootstrap"


@pytest.mark.asyncio
async def test_decide_next_action_refines_search_on_wrong_product_page() -> None:
    adapter = BrowserAdapter()
    snapshot = {
        "url": "https://www.digikala.com/product/dkp-111111/",
        "links": [],
        "actions": [],
        "inputs": [{"tag": "input", "placeholder": "search in digikala"}],
    }
    instruction = "لطفا صفحه محصول Samsung Galaxy S25 Ultra 256 را پیدا کن"
    action_plan = await adapter._decide_next_action_with_brain(
        instruction=instruction,
        snapshot=snapshot,
        action_history=[{"action": "search_query", "success": True}],
        extraction_reason="not_ready",
        lessons=[],
        visual_context={},
        blocked_actions=set(),
        blocked_click_targets=set(),
        recent_errors=[],
    )

    assert action_plan["action"] == "search_query"
    assert action_plan["reason"] == "deterministic_refine_product_search"


@pytest.mark.asyncio
async def test_decide_next_action_refines_search_on_wrong_brand_despite_capacity_overlap() -> None:
    adapter = BrowserAdapter()
    snapshot = {
        "url": "https://www.digikala.com/product/dkp-17580036/redmi-note-14-4g-256-8/",
        "links": [],
        "actions": [],
        "inputs": [{"tag": "input", "placeholder": "search in digikala"}],
    }
    instruction = "لطفا صفحه محصول Samsung Galaxy S25 Ultra 256 را پیدا کن"
    action_plan = await adapter._decide_next_action_with_brain(
        instruction=instruction,
        snapshot=snapshot,
        action_history=[{"action": "search_query", "success": True}],
        extraction_reason="not_ready",
        lessons=[],
        visual_context={},
        blocked_actions=set(),
        blocked_click_targets=set(),
        recent_errors=[],
    )

    assert action_plan["action"] == "search_query"
    assert action_plan["reason"] == "deterministic_refine_product_search"


def test_build_site_search_url_is_host_agnostic() -> None:
    url = BrowserAdapter._build_site_search_url("https://shop.example.org/", "Samsung S25 Ultra")

    assert url == "https://shop.example.org/search/?q=Samsung+S25+Ultra"


def test_product_match_verdict_requires_product_page_for_completion() -> None:
    adapter = BrowserAdapter()
    verdict = adapter._product_match_verdict(
        instruction="قیمت گوشی سامسونگ Galaxy S25 Ultra را پیدا کن",
        snapshot={
            "url": "https://www.digikala.com/search/?q=galaxy+s25+ultra",
            "title": "نتایج جستجو",
            "text": "Samsung Galaxy S25 Ultra",
        },
        require_product_page=True,
    )

    assert verdict["match"] is False
    assert verdict["reason"] == "product_page_not_reached"


def test_product_match_verdict_flags_wrong_model_even_with_brand_overlap() -> None:
    adapter = BrowserAdapter()
    verdict = adapter._product_match_verdict(
        instruction="لطفا صفحه محصول Samsung Galaxy S25 Ultra را باز کن",
        snapshot={
            "url": "https://www.digikala.com/product/dkp-999/samsung-galaxy-a55-256-8/",
            "title": "گوشی سامسونگ Galaxy A55",
            "text": "Samsung Galaxy A55 256GB 8GB RAM",
        },
        require_product_page=False,
    )

    assert verdict["on_product_page"] is True
    assert verdict["match"] is False
    assert verdict["reason"] in {"model_signature_mismatch", "critical_tokens_mismatch"}


def test_loop_guard_triggers_for_repeated_fingerprint_and_mismatch_history() -> None:
    adapter = BrowserAdapter()
    fingerprint = "fp-repeated"
    window = deque([fingerprint, fingerprint, fingerprint], maxlen=14)
    history = [
        {
            "action": "navigate",
            "reason": "deterministic_link_follow_scored",
            "error": "target_product_mismatch:model_signature_mismatch",
            "url": "https://www.digikala.com/product/dkp-17580036/redmi-note-14-4g-256-8/",
        },
        {
            "action": "navigate",
            "reason": "deterministic_link_follow_scored",
            "error": "target_product_mismatch:model_signature_mismatch",
            "url": "https://www.digikala.com/product/dkp-17580036/redmi-note-14-4g-256-8/",
        },
    ]

    assert adapter._is_loop_guard_triggered(
        fingerprint_window=window,
        fingerprint=fingerprint,
        action_history=history,
    )


@pytest.mark.asyncio
async def test_agent_strict_product_verifier_rejects_wrong_link_follow(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    adapter = BrowserAdapter()
    context = ExecutionContext(session_id="sess-agent-product-guard", domain="job_apply")
    snapshots = iter(
        [
            {
                "url": "https://www.digikala.com/search/?q=galaxy+s25+ultra",
                "title": "نتایج جستجو",
                "text": "جستجو برای Galaxy S25 Ultra",
                "links": [],
                "actions": [],
                "inputs": [],
            },
            {
                "url": "https://www.digikala.com/product/dkp-17580036/redmi-note-14-4g-256-8/",
                "title": "Redmi Note 14",
                "text": "گوشی شیائومی ردمی نوت 14",
                "links": [],
                "actions": [],
                "inputs": [],
            },
        ],
    )

    async def _fake_ensure() -> bool:
        return True

    async def _fake_bootstrap(_instruction, _context):  # noqa: ANN001
        return None

    async def _fake_snapshot() -> dict[str, object]:
        try:
            return next(snapshots)
        except StopIteration:
            return {
                "url": "https://www.digikala.com/product/dkp-17580036/redmi-note-14-4g-256-8/",
                "title": "Redmi Note 14",
                "text": "fallback",
                "links": [],
                "actions": [],
                "inputs": [],
            }

    async def _fake_visual_context(**_kwargs):  # noqa: ANN003
        return {}

    async def _fake_extract(**_kwargs):  # noqa: ANN003
        return {"complete": False, "result": None, "reason": "not_ready"}

    async def _fake_decide(**_kwargs):  # noqa: ANN003
        return {
            "action": "navigate",
            "parameters": {"url": "https://www.digikala.com/product/dkp-17580036/"},
            "reason": "deterministic_link_follow_scored",
        }

    async def _fake_execute(_plan, _context):  # noqa: ANN001
        return {
            "action_type": "navigate",
            "success": True,
            "error": "",
            "url": "https://www.digikala.com/product/dkp-17580036/redmi-note-14-4g-256-8/",
        }

    monkeypatch.setattr(adapter, "_ensure_page_ready", _fake_ensure)
    monkeypatch.setattr(adapter, "_bootstrap_from_instruction", _fake_bootstrap)
    monkeypatch.setattr(adapter, "_collect_page_snapshot", _fake_snapshot)
    monkeypatch.setattr(adapter, "_collect_visual_context", _fake_visual_context)
    monkeypatch.setattr(adapter, "_extract_structured_result_with_llm", _fake_extract)
    monkeypatch.setattr(adapter, "_decide_next_action_with_brain", _fake_decide)
    monkeypatch.setattr(adapter, "_execute_llm_action", _fake_execute)

    result = await adapter._agent(
        {
            "instruction": "لطفا صفحه محصول Samsung Galaxy S25 Ultra را باز کن",
            "max_steps": 1,
        },
        context,
    )

    assert result.success is False
    assert result.error == "web_agent_no_progress"
    assert isinstance(result.data, dict)
    assert "target_product_mismatch" in str(result.data.get("reason") or "")


@pytest.mark.asyncio
async def test_agent_completes_on_exact_product_page_even_when_instruction_mentions_extraction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    adapter = BrowserAdapter()
    context = ExecutionContext(session_id="sess-agent-product-success", domain="job_apply")
    snapshots = iter(
        [
            {
                "url": "https://www.digikala.com/search/?q=galaxy+s25+ultra",
                "title": "نتایج جستجو",
                "text": "جستجو برای Galaxy S25 Ultra",
                "links": [],
                "actions": [],
                "inputs": [],
            },
            {
                "url": "https://www.digikala.com/product/dkp-17918956/galaxy-s25-ultra-256-12/",
                "title": "گوشی سامسونگ Galaxy S25 Ultra ظرفیت 256 رم 12",
                "text": "Samsung Galaxy S25 Ultra 256GB 12GB RAM",
                "links": [],
                "actions": [],
                "inputs": [],
            },
        ],
    )

    async def _fake_ensure() -> bool:
        return True

    async def _fake_bootstrap(_instruction, _context):  # noqa: ANN001
        return None

    async def _fake_snapshot() -> dict[str, object]:
        try:
            return next(snapshots)
        except StopIteration:
            return {
                "url": "https://www.digikala.com/product/dkp-17918956/galaxy-s25-ultra-256-12/",
                "title": "Galaxy S25 Ultra",
                "text": "fallback",
                "links": [],
                "actions": [],
                "inputs": [],
            }

    async def _fake_visual_context(**_kwargs):  # noqa: ANN003
        return {}

    async def _fake_extract(**_kwargs):  # noqa: ANN003
        return {"complete": False, "result": None, "reason": "structured_payload_not_ready"}

    async def _fake_decide(**_kwargs):  # noqa: ANN003
        return {
            "action": "navigate",
            "parameters": {"url": "https://www.digikala.com/product/dkp-17918956/"},
            "reason": "deterministic_link_follow_scored",
        }

    async def _fake_execute(_plan, _context):  # noqa: ANN001
        return {
            "action_type": "navigate",
            "success": True,
            "error": "",
            "url": "https://www.digikala.com/product/dkp-17918956/galaxy-s25-ultra-256-12/",
        }

    monkeypatch.setattr(adapter, "_ensure_page_ready", _fake_ensure)
    monkeypatch.setattr(adapter, "_bootstrap_from_instruction", _fake_bootstrap)
    monkeypatch.setattr(adapter, "_collect_page_snapshot", _fake_snapshot)
    monkeypatch.setattr(adapter, "_collect_visual_context", _fake_visual_context)
    monkeypatch.setattr(adapter, "_extract_structured_result_with_llm", _fake_extract)
    monkeypatch.setattr(adapter, "_decide_next_action_with_brain", _fake_decide)
    monkeypatch.setattr(adapter, "_execute_llm_action", _fake_execute)

    result = await adapter._agent(
        {
            "instruction": (
                "قیمت گوشی Samsung Galaxy S25 Ultra ظرفیت 256 رم 12 را پیدا کن "
                "و بعدا استخراج انجام بده"
            ),
            "max_steps": 1,
        },
        context,
    )

    assert result.success is True
    assert isinstance(result.data, dict)
    assert str(result.data.get("current_url") or "").startswith("https://www.digikala.com/product/")
    assert result.data.get("product_match", {}).get("match") is True


def test_derive_query_extracts_goal_block_and_compacts_prompt_wrapper() -> None:
    instruction = (
        "Use the website navigation/search to find product.\n"
        "GOAL:\n"
        "لطفا قیمت گوشی موبایل سامسونگ Galaxy S25 Ultra دو سیم کارت ظرفیت 256 گیگابایت و رم 12 گیگابایت "
        "- پک ویتنام را پیدا کن\n"
        "Do not extract sellers yet."
    )
    query = BrowserAdapter._derive_query_from_instruction(instruction)

    lowered = query.lower()
    assert "use the website" not in lowered
    assert "do not" not in lowered
    assert "galaxy" in lowered
    assert "s25" in lowered


@pytest.mark.asyncio
async def test_execute_llm_action_navigate_applies_runtime_domain_guard(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    adapter = BrowserAdapter()
    context = ExecutionContext(session_id="sess-domain-guard", domain="job_apply")
    guard_calls: dict[str, object] = {"called": False, "capability": None}

    async def _fake_execute_capability(_capability, _parameters, _context):  # noqa: ANN001
        return CapabilityResult.ok({"url": "https://www.digikalajet.com/"})

    async def _fake_post_action_runtime_guard(*, capability, result, context):  # noqa: ANN001
        _ = result, context
        guard_calls["called"] = True
        guard_calls["capability"] = capability
        return CapabilityResult.fail(
            "runtime_domain_requires_human",
            data={"current_url": "https://www.digikalajet.com/"},
        )

    monkeypatch.setattr(adapter, "_execute_capability", _fake_execute_capability)
    monkeypatch.setattr(adapter, "_post_action_runtime_guard", _fake_post_action_runtime_guard)

    result = await adapter._execute_llm_action(
        {"action": "navigate", "parameters": {"url": "https://www.digikalajet.com/"}},
        context,
    )

    assert result["success"] is False
    assert result["error"] == "runtime_domain_requires_human"
    assert guard_calls["called"] is True
    assert guard_calls["capability"] == Capability.WEB_NAVIGATE


@pytest.mark.asyncio
async def test_execute_enriches_web_result_with_redirect_chain(monkeypatch: pytest.MonkeyPatch) -> None:
    class _FakePage:
        def __init__(self) -> None:
            self.url = "https://example.com/start"

        def on(self, _event: str, _cb):  # noqa: ANN001
            return None

    adapter = BrowserAdapter()
    adapter._page = _FakePage()
    adapter._record_navigation("https://example.com/start")
    adapter._record_navigation("https://example.com/next")

    async def _fake_emit(*_args, **_kwargs):  # noqa: ANN001
        return None

    async def _fake_ensure() -> bool:
        return True

    async def _fake_execute_capability(_capability, _parameters, _context):  # noqa: ANN001
        return CapabilityResult.ok({"ok": True, "current_url": "https://example.com/next"})

    async def _identity_runtime_guard(**kwargs):  # noqa: ANN003
        return kwargs["result"]

    monkeypatch.setattr(adapter, "_emit_event", _fake_emit)
    monkeypatch.setattr(adapter, "_ensure_page_ready", _fake_ensure)
    monkeypatch.setattr(adapter, "_execute_capability", _fake_execute_capability)
    monkeypatch.setattr(adapter, "_post_action_runtime_guard", _identity_runtime_guard)

    context = ExecutionContext(session_id="sess-chain", domain="job_apply")
    result = await adapter.execute(Capability.WEB_CLICK, {"text": "Next"}, context)

    assert result.success is True
    assert isinstance(result.data, dict)
    assert result.data.get("redirect_chain") == [
        "https://example.com/start",
        "https://example.com/next",
    ]


@pytest.mark.asyncio
async def test_click_text_uses_first_locator_candidate() -> None:
    class _FakeLocator:
        def __init__(self, available: bool, *, fail_click: bool = False) -> None:
            self._available = available
            self._fail_click = fail_click
            self.click_count = 0
            self.first = self

        async def count(self) -> int:
            return 1 if self._available else 0

        async def click(self, timeout: int = 0) -> None:  # noqa: ARG002
            self.click_count += 1
            if self._fail_click:
                raise RuntimeError("click failed")

    class _FakePage:
        def __init__(self) -> None:
            self.button_locator = _FakeLocator(True)
            self.url = "https://example.com"

        def get_by_role(self, role: str, name: str, exact: bool = False):  # noqa: ANN001, ARG002
            if role == "button" and name == "Submit" and exact:
                return self.button_locator
            return _FakeLocator(False)

        def get_by_text(self, text: str, exact: bool = False):  # noqa: ANN001, ARG002
            return _FakeLocator(False)

    adapter = BrowserAdapter()
    page = _FakePage()
    adapter._page = page

    result = await adapter._click({"text": "Submit", "timeout": 1000})
    assert result.success is True
    assert page.button_locator.click_count == 1


def test_should_force_search_when_stale_and_search_input_visible() -> None:
    adapter = BrowserAdapter()
    action_history = [
        {"action": "click_text", "success": False},
        {"action": "wait", "success": True},
    ]
    snapshot = {
        "actions": ["Search", "Login"],
        "inputs": [{"type": "search", "name": "q", "placeholder": "Search products"}],
    }

    should_force = adapter._should_force_search(
        action_name="click_text",
        action_history=action_history,
        snapshot=snapshot,
        stale_url_cycles=1,
    )
    assert should_force is True


def test_error_suggests_overlay_detects_modal_interception() -> None:
    assert BrowserAdapter._error_suggests_overlay(
        "element intercepts pointer events because ReactModal overlay is active",
    )
    assert not BrowserAdapter._error_suggests_overlay("element not found")


def test_is_plausible_action_plan_validates_shape() -> None:
    assert BrowserAdapter._is_plausible_action_plan(
        {"action": "search_query", "parameters": {"query": "Galaxy S25 Ultra"}},
    )
    assert not BrowserAdapter._is_plausible_action_plan(
        {"action": "unknown_action", "parameters": {}},
    )
    assert not BrowserAdapter._is_plausible_action_plan(
        {"action": "click_text", "parameters": "bad"},
    )


def test_should_skip_native_browser_use_for_structured_extract_tasks() -> None:
    instruction = (
        "Collect all visible offers and return JSON only: "
        '{"offers":[{"seller_name":"","price_with_discount":""}]}'
    )
    assert BrowserAdapter._should_skip_native_browser_use(instruction)


def test_native_result_usable_requires_meaningful_payload_for_structured_tasks() -> None:
    adapter = BrowserAdapter()
    instruction = (
        "Extract offers for the same product and return JSON only: "
        '{"offers":[{"seller_name":"","price_with_discount":""}]}'
    )
    assert not adapter._is_native_result_usable(instruction, '{"offers":[]}')
    assert adapter._is_native_result_usable(
        instruction,
        '{"offers":[{"seller_name":"A","price_with_discount":"1,000,000"}]}',
    )


def test_extract_urls_from_text_returns_sanitized_unique_urls() -> None:
    text = (
        "Open https://example.com/path). then go to https://example.com/path and "
        "fallback https://example.org/page?x=1."
    )
    urls = BrowserAdapter._extract_urls_from_text(text)
    assert urls == ["https://example.com/path", "https://example.org/page?x=1"]


def test_coerce_action_plan_avoids_blocked_click_target() -> None:
    snapshot = {"actions": ["Search", "Login"], "inputs": []}
    plan = BrowserAdapter._coerce_action_plan(
        {"action": "click_text", "parameters": {"text": "Search"}, "reason": "try"},
        snapshot,
        instruction="find product",
        blocked_actions=set(),
        blocked_click_targets={"search"},
    )
    assert plan["action"] in {"scroll", "click_text"}
    if plan["action"] == "click_text":
        assert str(plan["parameters"].get("text", "")).casefold() != "search"


def test_coerce_action_plan_does_not_hard_block_login_text() -> None:
    snapshot = {"actions": ["Login", "Search"], "inputs": []}
    plan = BrowserAdapter._coerce_action_plan(
        {"action": "click_text", "parameters": {"text": "Login"}, "reason": "task requests login"},
        snapshot,
        instruction="Go to website and login with my credentials",
        blocked_actions=set(),
        blocked_click_targets=set(),
    )
    assert plan["action"] == "click_text"
    assert str(plan["parameters"].get("text", "")).casefold() == "login"


def test_build_recovery_action_from_drift_respects_brain_recommendation() -> None:
    adapter = BrowserAdapter()
    recovery = adapter._build_recovery_action_from_drift(
        drift={"recommended_action": "search_query"},
        instruction="Find Samsung Galaxy S25 Ultra offers",
        snapshot={"url": "https://example.com", "actions": [], "links": []},
        action_history=[],
        blocked_actions=set(),
        blocked_click_targets=set(),
    )
    assert recovery is not None
    assert recovery["action"] == "search_query"


@pytest.mark.asyncio
async def test_llm_react_fallback_is_disabled() -> None:
    adapter = BrowserAdapter()
    context = ExecutionContext(session_id="sess-react-disabled", domain="job_apply")
    result = await adapter._execute_with_llm_react_fallback("Do something", context)
    assert result["success"] is False
    assert result["error_code"] == "browser_agent_loop_disabled"



@pytest.mark.asyncio
async def test_click_never_retries_when_effect_may_have_happened() -> None:
    class FakeLocator:
        def __init__(self):
            self.first = self
            self.click_count = 0

        async def count(self):
            return 1

        async def click(self, **kwargs):
            self.click_count += 1
            raise TimeoutError("acknowledgment missing")

    class FakePage:
        url = "https://example.com/"

        def __init__(self):
            self.locator = FakeLocator()
            self.second = FakeLocator()

        def get_by_role(self, role, **kwargs):
            return self.locator if role == "button" else self.second

        def get_by_text(self, *args, **kwargs):
            return self.second

    adapter = BrowserAdapter()
    page = FakePage()
    adapter._page = page
    result = await adapter._click({"text": "Submit"})
    assert not result.success
    assert result.data["effect_unknown"] is True
    assert result.data["safety_decision"] == "block"
    assert page.locator.click_count == 1
    assert page.second.click_count == 0


@pytest.mark.asyncio
async def test_explicit_out_of_scope_navigation_is_blocked_before_goto() -> None:
    class FakePage:
        url = "https://example.com/"
        async def goto(self, *args, **kwargs):
            raise AssertionError("out of scope navigation must not reach browser")

    adapter = BrowserAdapter()
    adapter._page = FakePage()
    context = ExecutionContext(
        session_id="scope", domain="test",
        metadata={"approved_domains": ["example.com"], "domain_scope_source": "user_goal"},
    )
    result = await adapter._execute_capability(
        Capability.WEB_NAVIGATE, {"url": "https://linkedin.com/jobs"}, context,
    )
    assert not result.success
    assert result.data["safety_decision"] in {"block", "require_human"}


@pytest.mark.asyncio
async def test_task_scoped_context_installs_network_guards_before_page_creation() -> None:
    from aria.core.task_scope import task_runtime_scope

    class _FakeContext:
        def __init__(self) -> None:
            self.calls: list[str] = []
            self.request_handler = None
            self.websocket_handler = None
            self.closed = False

        async def route(self, pattern: str, handler) -> None:  # noqa: ANN001
            assert pattern == "**/*"
            self.calls.append("request_route")
            self.request_handler = handler

        async def route_web_socket(self, pattern: str, handler) -> None:  # noqa: ANN001
            assert pattern == "**/*"
            self.calls.append("websocket_route")
            self.websocket_handler = handler

        async def new_page(self):
            self.calls.append("new_page")
            return object()

        async def close(self) -> None:
            self.closed = True

    class _FakeBrowser:
        def __init__(self) -> None:
            self.context = _FakeContext()
            self.options = None

        async def new_context(self, **kwargs):
            self.options = kwargs
            return self.context

    adapter = BrowserAdapter()
    browser = _FakeBrowser()
    adapter._browser = browser

    async with task_runtime_scope("session-net-guard", "user-net-guard"):
        context = await adapter._new_context(viewport={"width": 800, "height": 600})
        assert browser.options["service_workers"] == "block"
        assert browser.context.calls == ["request_route", "websocket_route"]
        assert callable(browser.context.request_handler)
        assert callable(browser.context.websocket_handler)
        await context.new_page()
        assert browser.context.calls == ["request_route", "websocket_route", "new_page"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("url", "allowed"),
    [
        ("https://example.com/path", True),
        ("http://127.0.0.1/private", False),
        ("http://169.254.169.254/latest/meta-data/", False),
        ("file:///etc/passwd", False),
        ("https://user:password@example.com/", False),
        ("https://example.com:bad-port/", False),
    ],
)
async def test_task_scoped_request_route_uses_ssrf_guard(url: str, allowed: bool) -> None:
    class _FakeRequest:
        def __init__(self, request_url: str) -> None:
            self.url = request_url

    class _FakeRoute:
        def __init__(self) -> None:
            self.action = None

        async def continue_(self) -> None:
            self.action = "continue"

        async def abort(self, reason: str) -> None:
            self.action = ("abort", reason)

    route = _FakeRoute()
    await BrowserAdapter._guard_scoped_request(route, _FakeRequest(url))

    if allowed:
        assert route.action == "continue"
    else:
        assert route.action == ("abort", "blockedbyclient")


@pytest.mark.asyncio
async def test_task_scoped_websocket_is_closed_without_upstream_connection() -> None:
    class _FakeWebSocketRoute:
        def __init__(self) -> None:
            self.closed = None
            self.forwarded = False

        async def close(self, *, code: int, reason: str) -> None:
            self.closed = (code, reason)

        async def connect_to_server(self):
            self.forwarded = True
            raise AssertionError("scoped WebSocket must never be forwarded")

    websocket = _FakeWebSocketRoute()
    await BrowserAdapter._block_scoped_websocket(websocket)

    assert websocket.closed == (1008, "task_scope_websocket_blocked")
    assert websocket.forwarded is False


@pytest.mark.asyncio
async def test_scoped_context_fails_closed_without_websocket_routing() -> None:
    from aria.core.task_scope import task_runtime_scope

    class _FakeContext:
        def __init__(self) -> None:
            self.closed = False
            self.page_created = False

        async def route(self, _pattern: str, _handler) -> None:  # noqa: ANN001
            return None

        async def new_page(self):
            self.page_created = True
            return object()

        async def close(self) -> None:
            self.closed = True

    class _FakeBrowser:
        def __init__(self) -> None:
            self.context = _FakeContext()

        async def new_context(self, **_kwargs):
            return self.context

    adapter = BrowserAdapter()
    browser = _FakeBrowser()
    adapter._browser = browser

    async with task_runtime_scope("session-no-ws-route", "user-no-ws-route"):
        with pytest.raises(RuntimeError, match="task_browser_network_guard_unavailable"):
            await adapter._new_context(viewport={"width": 800, "height": 600})
    assert browser.context.closed is True
    assert browser.context.page_created is False


@pytest.mark.asyncio
async def test_unscoped_context_preserves_cli_network_configuration() -> None:
    class _FakeContext:
        async def route(self, *_args, **_kwargs) -> None:
            raise AssertionError("CLI context should not install task-only guards")

        async def route_web_socket(self, *_args, **_kwargs) -> None:
            raise AssertionError("CLI context should not install task-only guards")

    class _FakeBrowser:
        def __init__(self) -> None:
            self.options = None

        async def new_context(self, **kwargs):
            self.options = kwargs
            return _FakeContext()

    adapter = BrowserAdapter()
    browser = _FakeBrowser()
    adapter._browser = browser

    await adapter._new_context(viewport={"width": 800, "height": 600})
    assert "service_workers" not in browser.options
