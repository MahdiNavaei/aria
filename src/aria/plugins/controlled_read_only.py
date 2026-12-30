"""Explicit read-only extraction contracts for the controlled public demo.

Site-specific extraction belongs to a named plugin, not the general vision-first
browser adapter. This plugin only reads the exact Python downloads document;
it never performs navigation, clicks, uploads, downloads, or submissions.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

from aria.core.hand.capability import CapabilityResult

_MODES = frozenset({
    "python_downloads_structured",
    "python_downloads_multi_field",
    "python_downloads_richer_private",
})


async def extract_registered_read_only(page: Any, mode: str) -> CapabilityResult | None:
    if mode not in _MODES:
        return None
    return await _extract_python_downloads_structured(
        page,
        include_multi_field=mode in {"python_downloads_multi_field", "python_downloads_richer_private"},
        include_richer_private=mode == "python_downloads_richer_private",
    )


async def _extract_python_downloads_structured(
    page: Any,
    *,
    include_multi_field: bool = False,
    include_richer_private: bool = False,
) -> CapabilityResult:
    """Extract only the exact visible Python downloads demo fields."""
    current_url = str(page.url or "").strip()
    try:
        parsed = urlparse(current_url)
        port = parsed.port
    except ValueError:
        return CapabilityResult.fail("controlled_structured_extraction_wrong_url")
    if not (
        parsed.scheme == "https"
        and str(parsed.hostname or "").casefold() == "www.python.org"
        and port is None
        and not parsed.username
        and not parsed.password
        and parsed.path == "/downloads/"
        and not parsed.query
        and not parsed.fragment
    ):
        return CapabilityResult.fail("controlled_structured_extraction_wrong_url")

    try:
        page_title = str(await page.title() or "").strip()
        visible_fields = await page.evaluate(
            """() => {
                const normalize = (value) => String(value || '').replace(/\\s+/g, ' ').trim();
                const visible = (element) => {
                    const style = window.getComputedStyle(element);
                    return style.display !== 'none' &&
                        style.visibility !== 'hidden' &&
                        element.getClientRects().length > 0;
                };
                const texts = Array.from(document.querySelectorAll(
                    '.download-for-current-os .button, .download-buttons .button'
                )).filter(visible).map((element) => normalize(element.innerText)).filter(Boolean);
                const headings = Array.from(document.querySelectorAll('h1, h2'))
                    .filter(visible)
                    .map((element) => normalize(element.innerText))
                    .filter(Boolean);
                const primary = texts.find((text) => /^Download Python\\b/i.test(text)) || '';
                const bodyText = normalize(document.body ? document.body.innerText : '');
                const version = (bodyText.match(/Python 3(?:\\.\\d+){1,2}/i) || [''])[0];
                const header = headings.find((text) => /download/i.test(text)) || '';
                const visibleTexts = Array.from(document.querySelectorAll('p, li, a, h2, h3'))
                    .filter(visible)
                    .map((element) => normalize(element.innerText))
                    .filter(Boolean);
                const findVisibleText = (pattern) => visibleTexts.find((text) => pattern.test(text)) || '';
                let releaseDate = '';
                let releaseNotesLabel = '';
                if (version) {
                    const rows = Array.from(document.querySelectorAll('ol.list-row-container li'));
                    const releaseRow = rows.find((row) => {
                        const number = row.querySelector('.release-number');
                        return number && normalize(number.innerText).includes(version);
                    });
                    const dateElement = releaseRow ? releaseRow.querySelector('.release-date') : null;
                    releaseDate = dateElement && visible(dateElement)
                        ? normalize(dateElement.innerText)
                        : '';
                    const releaseNotesElement = releaseRow
                        ? releaseRow.querySelector('.release-enhancements a')
                        : null;
                    releaseNotesLabel = releaseNotesElement && visible(releaseNotesElement)
                        ? normalize(releaseNotesElement.innerText)
                        : '';
                }
                const standaloneInstallerText = findVisibleText(/standalone installer/i);
                const alternateOsLinksText = findVisibleText(/different OS\\?/i);
                const testingReleaseLinksText = findVisibleText(/development versions/i);
                return {
                    page_header: normalize(header),
                    release_or_version_text: normalize(version),
                    primary_download_text: normalize(primary),
                    release_date: normalize(releaseDate),
                    standalone_installer_text: normalize(standaloneInstallerText),
                    alternate_os_links_text: normalize(alternateOsLinksText),
                    testing_release_links_text: normalize(testingReleaseLinksText),
                    release_notes_label: normalize(releaseNotesLabel),
                };
            }""",
        )
    except Exception as exc:  # noqa: BLE001
        return CapabilityResult.fail(str(exc))

    fields = dict(visible_fields) if isinstance(visible_fields, dict) else {}
    payload = {
        "page_title": page_title,
        "release_or_version_text": str(fields.get("release_or_version_text") or "").strip(),
        "primary_download_text": str(fields.get("primary_download_text") or "").strip(),
    }
    if include_multi_field:
        payload["page_header"] = str(fields.get("page_header") or "").strip()
        release_date = str(fields.get("release_date") or "").strip()
        if release_date:
            payload["release_date"] = release_date
    if include_richer_private:
        for key in (
            "standalone_installer_text",
            "alternate_os_links_text",
            "testing_release_links_text",
            "release_notes_label",
        ):
            payload[key] = str(fields.get(key) or "").strip()
    if not all(payload.values()):
        return CapabilityResult.fail(
            "controlled_structured_extraction_incomplete",
            data=payload,
        )
    return CapabilityResult.ok(payload)
