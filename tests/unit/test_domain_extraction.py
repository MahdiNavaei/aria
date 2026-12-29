from __future__ import annotations

from aria.utils.net import extract_domains


def test_extract_domains_persian_bare_domain() -> None:
    text = "لطفا برو توی سایت digikala.com و قیمت رو بگیر"
    assert extract_domains(text) == ["digikala.com"]


def test_extract_domains_strips_persian_comma() -> None:
    text = "برو توی سایت digikala.com، بعدش برگرد"
    assert extract_domains(text) == ["digikala.com"]


def test_extract_domains_dedupes_url_and_bare() -> None:
    text = "Go to https://WWW.Example.com/path then also example.com"
    assert extract_domains(text) == ["example.com"]


def test_extract_domains_rejects_email_domains() -> None:
    assert extract_domains("Contact me at foo@bar.com") == []
    assert extract_domains("foo@bar.com and bar.com") == ["bar.com"]


def test_extract_domains_drops_port() -> None:
    assert extract_domains("use example.com:8080") == ["example.com"]


def test_extract_domains_ignores_windows_file_path() -> None:
    text = (
        "خروجی را در C:\\Users\\paran\\Desktop\\Digikala.xlsx ذخیره کن "
        "و بعد به digikala.com برو."
    )
    assert extract_domains(text) == ["digikala.com"]


def test_extract_domains_handles_bare_domain_with_path() -> None:
    text = "لطفا برو به digikala.com/search?q=phone"
    assert extract_domains(text) == ["digikala.com"]
