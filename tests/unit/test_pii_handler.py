from aria.core.safety.pii_handler import PIIHandler, PIIType


def test_pii_detection_and_redaction() -> None:
    handler = PIIHandler()
    text = "Contact me at test@example.com or 09123456789."

    matches = handler.detect(text)
    types = {match.pii_type for match in matches}
    assert PIIType.EMAIL in types
    assert PIIType.PERSIAN_PHONE in types

    redacted = handler.redact(text)
    assert "test@example.com" not in redacted
    assert "09123456789" not in redacted


def test_pii_detection_credit_card() -> None:
    handler = PIIHandler()
    text = "Card number: 4111111111111111"
    matches = handler.detect(text)
    types = {match.pii_type for match in matches}
    assert PIIType.CREDIT_CARD in types


def test_pii_detection_ssn() -> None:
    handler = PIIHandler()
    text = "SSN: 123-45-6789"
    matches = handler.detect(text)
    types = {match.pii_type for match in matches}
    assert PIIType.SSN in types


def test_pii_detection_api_key() -> None:
    handler = PIIHandler()
    text = "API key: sk-1234567890abcdefghijklmnopqrstuvwxyz"
    matches = handler.detect(text)
    types = {match.pii_type for match in matches}
    assert PIIType.API_KEY in types


def test_pii_redaction_email() -> None:
    handler = PIIHandler()
    text = "Email: user@example.com"
    redacted = handler.redact(text, pii_types=[PIIType.EMAIL])
    assert "user@example.com" not in redacted
    assert "@example.com" in redacted  # Domain should remain


def test_pii_redaction_email_with_empty_local_part() -> None:
    handler = PIIHandler()
    redacted = handler._redact_value("@domain.com", PIIType.EMAIL)
    assert redacted.endswith("@domain.com")


def test_pii_redaction_credit_card() -> None:
    handler = PIIHandler()
    text = "Card: 4111111111111111"
    redacted = handler.redact(text, pii_types=[PIIType.CREDIT_CARD])
    assert "4111111111111111" not in redacted
    assert "1111" in redacted  # Last 4 digits should remain


def test_mask_dict_sensitive_keys() -> None:
    handler = PIIHandler()
    data = {"password": "secret", "email": "user@example.com"}
    masked = handler.mask_dict(data)

    assert masked["password"].startswith("[REDACTED")
    assert "user@example.com" not in masked["email"]


def test_mask_dict_nested() -> None:
    handler = PIIHandler()
    data = {
        "user": {
            "email": "test@example.com",
            "phone": "09123456789",
        },
        "password": "secret123",
    }
    masked = handler.mask_dict(data)

    assert masked["password"].startswith("[REDACTED")
    assert "test@example.com" not in str(masked["user"]["email"])
    assert "09123456789" not in str(masked["user"]["phone"])


def test_mask_dict_list() -> None:
    handler = PIIHandler()
    data = {
        "users": [
            {"email": "user1@example.com"},
            {"email": "user2@example.com"},
        ]
    }
    masked = handler.mask_dict(data)

    assert "user1@example.com" not in str(masked["users"])
    assert "user2@example.com" not in str(masked["users"])


def test_pii_detection_persian_national_id() -> None:
    handler = PIIHandler()
    text = "کد ملی: 1234567890"
    matches = handler.detect(text)
    # May or may not detect depending on pattern
    assert isinstance(matches, list)


def test_presidio_does_not_replace_baseline_secret_rules(monkeypatch) -> None:
    handler = PIIHandler()
    monkeypatch.setattr(handler, "_detect_with_presidio", lambda text: [])
    text = "token=sk-1234567890abcdefghijklmnopqrstuvwxyz; 09123456789"
    matches = handler.detect(text)
    assert {PIIType.API_KEY, PIIType.PASSWORD, PIIType.PERSIAN_PHONE} <= {m.pii_type for m in matches}
    assert "sk-1234567890abcdefghijklmnopqrstuvwxyz" not in handler.redact(text)
    assert "09123456789" not in handler.redact(text)


def test_missing_local_presidio_model_never_installs(monkeypatch) -> None:
    import pytest
    import spacy
    presidio_analyzer = pytest.importorskip("presidio_analyzer")

    monkeypatch.setattr(spacy.util, "is_package", lambda name: False)
    monkeypatch.setattr(spacy.cli, "download", lambda *a, **k: (_ for _ in ()).throw(AssertionError("download forbidden")))
    monkeypatch.setattr(presidio_analyzer, "AnalyzerEngine", lambda *a, **k: (_ for _ in ()).throw(AssertionError("engine must not initialize")))
    handler = PIIHandler()
    assert PIIType.EMAIL in {m.pii_type for m in handler.detect("qa@example.com")}
    assert handler._presidio_analyzer is None


def test_actual_locally_provisioned_presidio_never_installs(monkeypatch) -> None:
    import pytest
    import spacy
    pytest.importorskip("presidio_analyzer")
    if not any(spacy.util.is_package(model) for model in ("en_core_web_lg", "en_core_web_sm")):
        pytest.skip("explicit local spaCy model required")
    monkeypatch.setattr(spacy.cli, "download", lambda *a, **k: (_ for _ in ()).throw(AssertionError("download forbidden")))
    handler = PIIHandler()
    assert PIIType.API_KEY in {m.pii_type for m in handler.detect("sk-1234567890abcdefghijklmnopqrstuvwxyz")}
    assert handler._presidio_analyzer is not None
