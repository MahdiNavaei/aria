from types import SimpleNamespace

import pytest

from aria.core.eye.vlm import VLMAnalyzer
from aria.core.llm.base import LLMResponse


class FakeLLM:
    def __init__(self, content: str) -> None:
        self._content = content
        self.calls: list[dict] = []
        self._fail_first = False
        self._fail_first_exception: Exception | None = None
        self._fail_model: str | None = None

    def fail_first_call(self) -> None:
        self._fail_first = True

    def fail_first_call_with(self, exc: Exception) -> None:
        self._fail_first_exception = exc

    def fail_for_model(self, model_name: str) -> None:
        self._fail_model = model_name

    async def generate(self, messages, **kwargs):
        self.calls.append(dict(kwargs))
        if self._fail_first_exception is not None:
            exc = self._fail_first_exception
            self._fail_first_exception = None
            raise exc
        if self._fail_first:
            self._fail_first = False
            message = "primary failure"
            raise RuntimeError(message)
        if self._fail_model and kwargs.get("model") == self._fail_model:
            message = "model-specific failure"
            raise RuntimeError(message)
        return LLMResponse(content=self._content, model="fake", tokens_used=1)


class FakeScreenshot:
    def __init__(self) -> None:
        self.base64 = "fake"


def _fake_settings(
    *,
    model: str = "aria-eye",
    fallback_model: str | None = None,
    ocr_model: str | None = None,
):
    fallback = (
        SimpleNamespace(model=fallback_model, model_file=None, mmproj_file=None)
        if fallback_model
        else None
    )
    ocr = SimpleNamespace(model=ocr_model, model_file=None) if ocr_model else None

    return SimpleNamespace(
        eye=SimpleNamespace(
            vlm=SimpleNamespace(
                model=model,
                max_tokens=1000,
                temperature=0.1,
                fallback=fallback,
                ocr_persian=ocr,
            ),
        ),
    )


@pytest.mark.asyncio
async def test_vlm_analyze(monkeypatch) -> None:
    response = """
    Here is the analysis:
    {
        "page_type": "form",
        "title": "Test",
        "elements": [{"type": "button", "text": "Submit"}],
        "state": "ready",
        "blockers": []
    }
    """
    fake_llm = FakeLLM(response)
    monkeypatch.setattr("aria.core.eye.vlm.get_llm_client", lambda: fake_llm)

    analyzer = VLMAnalyzer()
    analysis = await analyzer.analyze(FakeScreenshot())

    assert analysis["page_type"] == "form"
    assert len(analysis["elements"]) == 1


@pytest.mark.asyncio
async def test_vlm_analyze_uses_fallback_model(monkeypatch) -> None:
    response = '{"page_type": "form", "elements": [], "state": "ready", "blockers": []}'
    fake_llm = FakeLLM(response)
    fake_llm.fail_first_call()

    monkeypatch.setattr("aria.core.eye.vlm.get_llm_client", lambda: fake_llm)
    monkeypatch.setattr(
        "aria.core.eye.vlm.get_settings",
        lambda: _fake_settings(model="aria-eye", fallback_model="aria-eye-fallback"),
    )

    analyzer = VLMAnalyzer()
    analysis = await analyzer.analyze(FakeScreenshot())

    assert analysis["page_type"] == "form"
    assert len(fake_llm.calls) == 2
    assert fake_llm.calls[1]["model"] == "aria-eye-fallback"


@pytest.mark.asyncio
async def test_vlm_analyze_fallback_handles_vendor_errors(monkeypatch) -> None:
    class VendorError(Exception):
        pass

    response = '{"page_type": "form", "elements": [], "state": "ready", "blockers": []}'
    fake_llm = FakeLLM(response)
    fake_llm.fail_first_call_with(VendorError("EOF 500 from provider"))

    monkeypatch.setattr("aria.core.eye.vlm.get_llm_client", lambda: fake_llm)
    monkeypatch.setattr(
        "aria.core.eye.vlm.get_settings",
        lambda: _fake_settings(model="aria-eye", fallback_model="aria-eye-fallback"),
    )

    analyzer = VLMAnalyzer()
    analysis = await analyzer.analyze(FakeScreenshot())

    assert analysis["page_type"] == "form"
    assert len(fake_llm.calls) == 2
    assert fake_llm.calls[1]["model"] == "aria-eye-fallback"


@pytest.mark.asyncio
async def test_vlm_locate_element_found(monkeypatch) -> None:
    response = """
    {
        "found": true,
        "element": {"type": "button", "text": "Submit", "confidence": 0.9}
    }
    """
    fake_llm = FakeLLM(response)
    monkeypatch.setattr("aria.core.eye.vlm.get_llm_client", lambda: fake_llm)

    analyzer = VLMAnalyzer()
    element = await analyzer.locate_element(FakeScreenshot(), "Submit button")

    assert element is not None
    assert element["text"] == "Submit"


@pytest.mark.asyncio
async def test_vlm_locate_element_not_found(monkeypatch) -> None:
    response = '{"found": false, "reason": "not visible"}'
    fake_llm = FakeLLM(response)
    monkeypatch.setattr("aria.core.eye.vlm.get_llm_client", lambda: fake_llm)

    analyzer = VLMAnalyzer()
    element = await analyzer.locate_element(FakeScreenshot(), "Submit button")

    assert element is None


@pytest.mark.asyncio
async def test_extract_text_uses_ocr_model_for_persian(monkeypatch) -> None:
    fake_llm = FakeLLM("سلام دنیا")
    monkeypatch.setattr("aria.core.eye.vlm.get_llm_client", lambda: fake_llm)
    monkeypatch.setattr(
        "aria.core.eye.vlm.get_settings",
        lambda: _fake_settings(model="aria-eye", ocr_model="aria-eye-ocr"),
    )

    analyzer = VLMAnalyzer()
    text = await analyzer.extract_text(FakeScreenshot(), language="fa")

    assert text == "سلام دنیا"
    assert fake_llm.calls[0]["model"] == "aria-eye-ocr"


@pytest.mark.asyncio
async def test_extract_text_falls_back_to_primary_model(monkeypatch) -> None:
    fake_llm = FakeLLM("fallback output")
    fake_llm.fail_for_model("aria-eye-ocr")
    monkeypatch.setattr("aria.core.eye.vlm.get_llm_client", lambda: fake_llm)
    monkeypatch.setattr(
        "aria.core.eye.vlm.get_settings",
        lambda: _fake_settings(model="aria-eye", ocr_model="aria-eye-ocr"),
    )

    analyzer = VLMAnalyzer()
    text = await analyzer.extract_text(FakeScreenshot(), language="fa")

    assert text == "fallback output"
    assert len(fake_llm.calls) == 2
    assert fake_llm.calls[0]["model"] == "aria-eye-ocr"
    assert "model" not in fake_llm.calls[1]


@pytest.mark.asyncio
async def test_extract_text_handles_vendor_errors(monkeypatch) -> None:
    class VendorError(Exception):
        pass

    fake_llm = FakeLLM("fallback output")
    fake_llm.fail_first_call_with(VendorError("provider returned EOF"))
    monkeypatch.setattr("aria.core.eye.vlm.get_llm_client", lambda: fake_llm)
    monkeypatch.setattr(
        "aria.core.eye.vlm.get_settings",
        lambda: _fake_settings(model="aria-eye", ocr_model="aria-eye-ocr"),
    )

    analyzer = VLMAnalyzer()
    text = await analyzer.extract_text(FakeScreenshot(), language="fa")

    assert text == "fallback output"
    assert len(fake_llm.calls) == 2
    assert fake_llm.calls[0]["model"] == "aria-eye-ocr"
    assert "model" not in fake_llm.calls[1]


@pytest.mark.asyncio
@pytest.mark.parametrize("response", [
    "not JSON", '{"state":"ready","page_type":"form","elements":null,"blockers":[]}',
    '{"state":"ready","page_type":"form","elements":[{"text":[]}],"blockers":[]}',
    '{"state":"mystery","page_type":"form","elements":[],"blockers":[]}',
])
async def test_invalid_analysis_returns_explicit_error(monkeypatch, response):
    fake_llm = FakeLLM(response)
    monkeypatch.setattr("aria.core.eye.vlm.get_llm_client", lambda: fake_llm)
    monkeypatch.setattr("aria.core.eye.vlm.get_settings", lambda: _fake_settings())
    analysis = await VLMAnalyzer().analyze(FakeScreenshot())
    assert analysis["state"] == "error"
    assert analysis["blockers"]
    assert fake_llm.calls[0]["format"] == "json"
    assert fake_llm.calls[0]["think"] is False


@pytest.mark.asyncio
async def test_locate_rejects_missing_found_flag(monkeypatch):
    fake_llm = FakeLLM('{"element":{"type":"button","text":"Submit"}}')
    monkeypatch.setattr("aria.core.eye.vlm.get_llm_client", lambda: fake_llm)
    assert await VLMAnalyzer().locate_element(FakeScreenshot(), "Submit") is None


@pytest.mark.asyncio
async def test_truncated_vision_output_never_becomes_ready(monkeypatch):
    class TruncatedLLM:
        async def generate(self, messages, **kwargs):
            return LLMResponse(
                content='{"state":"ready","page_type":"form","elements":[],"blockers":[]}',
                model="fake", tokens_used=5, finish_reason="length",
            )
    monkeypatch.setattr("aria.core.eye.vlm.get_llm_client", lambda: TruncatedLLM())
    monkeypatch.setattr("aria.core.eye.vlm.get_settings", lambda: _fake_settings())
    analysis = await VLMAnalyzer().analyze(FakeScreenshot())
    assert analysis["state"] == "error"
    assert analysis["blockers"]


@pytest.mark.asyncio
async def test_declared_error_cannot_omit_blocker(monkeypatch):
    fake_llm = FakeLLM('{"state":"error","page_type":"unknown","elements":[],"blockers":[]}')
    monkeypatch.setattr("aria.core.eye.vlm.get_llm_client", lambda: fake_llm)
    analysis = await VLMAnalyzer().analyze(FakeScreenshot())
    assert analysis["state"] == "error"
    assert analysis["blockers"]
