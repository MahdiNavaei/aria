"""
Email Parser for ARIA Outcome Tracking.

Multi-signal confidence scoring for detecting interview/rejection/offer from emails.
"""

from __future__ import annotations

import email as email_lib
import logging
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from email.header import decode_header
from typing import Iterator

from aria.core.outcomes.schema import OutcomeStatus, StatusSource
from aria.core.outcomes.tracker import get_outcome_tracker

logger = logging.getLogger(__name__)

# Common email-provider domains to skip for company extraction
_GENERIC_DOMAINS = {"gmail", "yahoo", "outlook", "hotmail", "icloud", "aol", "protonmail"}


@dataclass
class ParsedEmail:
    subject: str
    sender: str
    body: str
    received_at: datetime
    detected_status: OutcomeStatus | None
    confidence: float
    matched_keywords: list[str]


class EmailParser:
    """Multi-signal email parser for job application outcomes."""

    def __init__(self) -> None:
        self.offer_keywords = [
            "offer letter", "job offer", "pleased to offer",
            "extend an offer", "compensation package",
        ]
        self.onsite_keywords = [
            "on-site", "onsite", "final interview", "meet the team", "office visit",
        ]
        self.technical_keywords = [
            "technical interview", "coding interview", "technical assessment",
            "take-home", "coding challenge",
        ]
        self.phone_keywords = [
            "phone screen", "phone call", "phone interview", "brief call", "initial call",
        ]
        self.interview_keywords = [
            "schedule a call", "interview", "speak with you", "next steps",
        ]
        self.rejection_keywords = [
            "unfortunately", "not moving forward", "decided to pursue",
            "other candidates", "not a fit", "position has been filled",
        ]
        # Try to load from config
        try:
            from aria.config.settings import get_settings
            cfg = get_settings().outcome_tracking.email
            self.interview_keywords = cfg.interview_keywords
            self.rejection_keywords = cfg.rejection_keywords
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to load outcome email keyword config, using defaults: %s", exc)

    def parse_email(self, subject: str, body: str, sender: str) -> ParsedEmail:
        text = f"{subject} {body}".lower()
        matched: list[str] = []
        detected: OutcomeStatus | None = None
        confidence = 0.0

        # Priority: offer > onsite > technical > phone > generic interview > rejection
        for kw in self.offer_keywords:
            if kw in text:
                matched.append(kw)
                detected = OutcomeStatus.OFFER
                confidence = 0.9
                break
        if not detected:
            for kw in self.onsite_keywords:
                if kw in text:
                    matched.append(kw)
                    detected = OutcomeStatus.INTERVIEW_ONSITE
                    confidence = 0.85
                    break
        if not detected:
            for kw in self.technical_keywords:
                if kw in text:
                    matched.append(kw)
                    detected = OutcomeStatus.INTERVIEW_TECHNICAL
                    confidence = 0.85
                    break
        if not detected:
            for kw in self.phone_keywords:
                if kw in text:
                    matched.append(kw)
                    detected = OutcomeStatus.INTERVIEW_PHONE
                    confidence = 0.8
                    break
        if not detected:
            for kw in self.interview_keywords:
                if kw in text:
                    matched.append(kw)
                    detected = OutcomeStatus.INTERVIEW_PHONE
                    confidence = 0.7
                    break
        if not detected:
            for kw in self.rejection_keywords:
                if kw in text:
                    matched.append(kw)
                    detected = OutcomeStatus.REJECTED_HUMAN
                    confidence = 0.8
                    break

        # Multi-signal boost: sender domain matches a non-generic company
        sender_domain = self.extract_company_from_email(sender, "")
        if sender_domain and detected:
            confidence = min(1.0, confidence + 0.05)

        return ParsedEmail(
            subject=subject, sender=sender, body=body[:500],
            received_at=datetime.now(UTC),
            detected_status=detected, confidence=confidence,
            matched_keywords=matched,
        )

    def extract_company_from_email(self, sender: str, body: str) -> str | None:
        match = re.search(r"@([a-zA-Z0-9.-]+)\.", sender)
        if match:
            domain = match.group(1).lower()
            if domain not in _GENERIC_DOMAINS:
                return domain.replace("-", " ").title()
        patterns = [
            r"at\s+([A-Z][A-Za-z0-9\s]+(?:Inc|LLC|Ltd|Corp)?)",
            r"from\s+([A-Z][A-Za-z0-9\s]+(?:Inc|LLC|Ltd|Corp)?)",
        ]
        for pat in patterns:
            m = re.search(pat, body)
            if m:
                return m.group(1).strip()
        return None


class IMAPEmailClient:
    """IMAP client for fetching emails."""

    def __init__(self, server: str = "", port: int = 993, email_addr: str = "", password: str = "", folder: str = "INBOX") -> None:
        self.server = server
        self.port = port
        self.email_addr = email_addr
        self.password = password
        self.folder = folder
        self._client = None

    def connect(self) -> bool:
        try:
            import imapclient
            self._client = imapclient.IMAPClient(self.server, port=self.port, ssl=True)
            self._client.login(self.email_addr, self.password)
            self._client.select_folder(self.folder)
            return True
        except Exception as exc:  # noqa: BLE001
            logger.error("IMAP connection failed: %s", exc)
            return False

    def disconnect(self) -> None:
        if self._client:
            try:
                self._client.logout()
            except Exception as exc:  # noqa: BLE001
                logger.warning("IMAP logout failed: %s", exc)
            self._client = None

    def fetch_unread(self) -> Iterator[tuple[str, str, str, datetime]]:
        if not self._client:
            return
        try:
            messages = self._client.search(["UNSEEN"])
            for uid in messages:
                try:
                    raw = self._client.fetch([uid], ["RFC822", "INTERNALDATE"])
                    msg_data = raw[uid]
                    msg = email_lib.message_from_bytes(msg_data[b"RFC822"])
                    received_at = msg_data[b"INTERNALDATE"]
                    subj = ""
                    if msg["subject"]:
                        decoded = decode_header(msg["subject"])
                        subj = "".join(
                            part.decode(charset or "utf-8") if isinstance(part, bytes) else str(part)
                            for part, charset in decoded
                        )
                    sender = msg.get("from", "")
                    body = ""
                    if msg.is_multipart():
                        for part in msg.walk():
                            if part.get_content_type() == "text/plain":
                                payload = part.get_payload(decode=True)
                                if payload:
                                    body = payload.decode("utf-8", errors="ignore")
                                break
                    else:
                        payload = msg.get_payload(decode=True)
                        if payload:
                            body = payload.decode("utf-8", errors="ignore")
                    yield subj, sender, body, received_at
                except Exception as exc:  # noqa: BLE001
                    logger.error("Error processing email %s: %s", uid, exc)
        except Exception as exc:  # noqa: BLE001
            logger.error("Error fetching emails: %s", exc)


async def check_emails_for_outcomes() -> int:
    """Check emails and update outcomes. Returns count of updates."""
    parser = EmailParser()
    tracker = get_outcome_tracker()

    try:
        from aria.config.settings import get_settings
        cfg = get_settings().outcome_tracking.email
        if not cfg.enabled:
            return 0
        client = IMAPEmailClient(cfg.imap_server, cfg.imap_port, cfg.address, cfg.password, cfg.check_folder)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to load email outcome settings: %s", exc)
        return 0

    updated = 0
    if not client.connect():
        return 0
    try:
        for subject, sender, body, _ in client.fetch_unread():
            parsed = parser.parse_email(subject, body, sender)
            if parsed.detected_status and parsed.confidence >= 0.7:
                company = parser.extract_company_from_email(sender, body)
                if company:
                    for outcome in tracker.list_pending():
                        if outcome.company_name and company.lower() in outcome.company_name.lower():
                            tracker.update(outcome.outcome_id, parsed.detected_status, StatusSource.EMAIL_PARSE, f"Email: {parsed.matched_keywords}")
                            updated += 1
                            break
    finally:
        client.disconnect()
    return updated
