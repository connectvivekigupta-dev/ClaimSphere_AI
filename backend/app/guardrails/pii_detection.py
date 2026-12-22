"""PII detection and redaction before LLM calls, API responses, logs, and traces."""
from __future__ import annotations

import re

PHONE_RE = re.compile(r"(?:\+91[\s-]?)?[6-9]\d{9}\b")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PAN_RE = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b")
AADHAAR_RE = re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")


def detect_pii_types(text: str) -> list[str]:
    """Return list of PII categories detected in text."""
    found: list[str] = []
    if PHONE_RE.search(text):
        found.append("phone")
    if EMAIL_RE.search(text):
        found.append("email")
    if PAN_RE.search(text):
        found.append("pan")
    if AADHAAR_RE.search(text):
        found.append("aadhaar")
    return found


def redact_pii(text: str) -> tuple[str, bool]:
    """
    Redact phone numbers, emails, PAN, and Aadhaar numbers from text.

    Returns (redacted_text, was_redacted).
    """
    if not text:
        return text, False

    redacted = text
    redacted = PHONE_RE.sub("[REDACTED_PHONE]", redacted)
    redacted = EMAIL_RE.sub("[REDACTED_EMAIL]", redacted)
    redacted = PAN_RE.sub("[REDACTED_PAN]", redacted)
    redacted = AADHAAR_RE.sub("[REDACTED_AADHAAR]", redacted)

    return redacted, redacted != text
