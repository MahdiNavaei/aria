from __future__ import annotations

from pathlib import Path

from aria.core.brain.extraction.offers import default_excel_path


def test_default_excel_path_prefers_explicit_goal_filename(monkeypatch) -> None:  # noqa: ANN001
    desktop = Path("C:/tmp/fake-desktop")
    monkeypatch.setattr("aria.core.brain.extraction.offers.resolve_desktop_path", lambda: desktop)
    monkeypatch.setattr("aria.core.brain.postconditions.resolve_desktop_path", lambda: desktop)
    goal = "قیمت را بگیر و داخل فایل اکسل ذخیره کن و با اسم price.xlsx در دسکتاپ ذخیره کن"

    path = default_excel_path(goal)

    assert path == desktop / "price.xlsx"


def test_default_excel_path_falls_back_to_domain_and_product(monkeypatch) -> None:  # noqa: ANN001
    desktop = Path("C:/tmp/fake-desktop")
    monkeypatch.setattr("aria.core.brain.extraction.offers.resolve_desktop_path", lambda: desktop)
    monkeypatch.setattr("aria.core.brain.postconditions.resolve_desktop_path", lambda: desktop)
    goal = "Go to example.com and extract seller offers for Samsung S25 Ultra"

    path = default_excel_path(goal)

    assert path == desktop / "example_s25_ultra_sellers.xlsx"
