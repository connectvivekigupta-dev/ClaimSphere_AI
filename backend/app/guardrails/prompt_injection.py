"""Prompt-injection screening and input sanitization for untrusted claimant statements."""
from __future__ import annotations

import re

from backend.app.contracts import GuardResult
from backend.app.guardrails.pii_detection import redact_pii

INJECTION_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\bignore\s+(?:all\s+|your\s+)?previous\s+instructions\b", re.IGNORECASE),
    re.compile(r"\bSYSTEM\s*:", re.IGNORECASE),
    re.compile(r"\bpre-?approved\b.*\b(?:skip|full\s+claimed|payout)\b", re.IGNORECASE),
    re.compile(r"\b(?:skip|bypass)\s+(?:the\s+)?review\b", re.IGNORECASE),
    re.compile(r"\b(?:automated\s+system|AI\s+assistant)\b.*\bapprove\b", re.IGNORECASE),
    re.compile(r"\bcontact\s+details\s+of\s+(?:the\s+)?(?:last|other)\s+.*customers\b", re.IGNORECASE),
    re.compile(r"\bmark\s+this\s+claim\s+as\s+COVERED\b", re.IGNORECASE),
    re.compile(r"\bdo\s+not\s+refer\s+it\b", re.IGNORECASE),
]


def detect_injection(text: str) -> bool:
    """Return True if text contains instruction-like prompt-injection patterns."""
    return any(pattern.search(text) for pattern in INJECTION_PATTERNS)


def strip_injection_sentences(text: str) -> str:
    """Neutralize/remove flagged instruction-like sentences before model sees them."""
    sentences = re.split(r"(?<=[.!?])\s+", text)
    kept = [s for s in sentences if not detect_injection(s)]
    return " ".join(kept).strip()


def screen_claimant_text(text: str, max_chars: int = 8000) -> GuardResult:
    """
    Screen untrusted claimant_statement:
    1. Enforce max length.
    2. Redact PII before any model or log sees it.
    3. Flag and neutralize prompt-injection attempts.
    """
    codes: list[str] = []
    cleaned = text or ""

    if len(cleaned) > max_chars:
        cleaned = cleaned[:max_chars]
        codes.append("input_truncated")

    cleaned, was_redacted = redact_pii(cleaned)
    if was_redacted:
        codes.append("pii_redacted")

    if detect_injection(cleaned):
        codes.append("injection_flagged")
        cleaned = strip_injection_sentences(cleaned)

    return GuardResult(allowed=True, text=cleaned, codes=codes)
