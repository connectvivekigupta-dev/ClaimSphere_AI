"""Sanitized client-side error logging endpoint."""
from __future__ import annotations

import os
import re
import threading
import time
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from backend.app.guardrails.pii_detection import redact_pii
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter(tags=["client-logs"])
_SECRET_RE = re.compile(r"(?i)\b(api[_-]?key|authorization|bearer|token|password)(\s*[:=]\s*|\s+)[^\s,;]+")
_OPENAI_KEY_RE = re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{16,}")
_RATE_LIMIT = 60
_RATE_WINDOW_SECONDS = 60
_REQUEST_TIMES: dict[str, deque[float]] = {}
_RATE_LOCK = threading.Lock()
_FILE_LOCK = threading.Lock()


class FrontendErrorEvent(BaseModel):
    type: Literal["window_error", "unhandled_rejection", "react_error", "react_recoverable"]
    message: str = Field(min_length=1, max_length=2000)
    stack: str | None = Field(default=None, max_length=8000)
    component_stack: str | None = Field(default=None, max_length=8000)
    source: str | None = Field(default=None, max_length=500)
    line: int | None = Field(default=None, ge=0)
    column: int | None = Field(default=None, ge=0)


def _sanitize(value: str | None) -> tuple[str | None, bool]:
    if value is None:
        return None, False
    safe_value, pii_redacted = redact_pii(value)
    safe_value = _OPENAI_KEY_RE.sub("[REDACTED_SECRET]", safe_value)
    safe_value = _SECRET_RE.sub(r"\1\2[REDACTED_SECRET]", safe_value)
    return safe_value, pii_redacted or safe_value != value


def _check_rate_limit(client_host: str) -> None:
    now = time.monotonic()
    with _RATE_LOCK:
        requests = _REQUEST_TIMES.setdefault(client_host, deque())
        while requests and requests[0] <= now - _RATE_WINDOW_SECONDS:
            requests.popleft()
        if len(requests) >= _RATE_LIMIT:
            raise HTTPException(status_code=429, detail="Too many frontend error reports")
        requests.append(now)


@router.post("/client-logs", status_code=201)
def log_frontend_error(event: FrontendErrorEvent, request: Request) -> dict[str, Any]:
    """Append one redacted browser error to the local JSONL log."""
    _check_rate_limit(request.client.host if request.client else "unknown")

    message, message_redacted = _sanitize(event.message)
    stack, stack_redacted = _sanitize(event.stack)
    component_stack, component_stack_redacted = _sanitize(event.component_stack)
    source, source_redacted = _sanitize(event.source)

    timestamp = datetime.now(timezone.utc).isoformat()
    pii_redacted = message_redacted or stack_redacted or component_stack_redacted or source_redacted
    entry_lines = [
        f"[{timestamp}] {event.type}",
        f"Message: {message}",
        f"Source: {source or 'unknown'}",
    ]
    if event.line is not None or event.column is not None:
        entry_lines.append(f"Location: line {event.line or 0}, column {event.column or 0}")
    entry_lines.append(f"PII redacted: {'yes' if pii_redacted else 'no'}")
    if stack:
        entry_lines.extend(["Stack:", stack])
    if component_stack:
        entry_lines.extend(["Component stack:", component_stack])
    entry_lines.append("-" * 72)

    default_log_path = Path(__file__).resolve().parents[4] / "logs.txt"
    log_path = Path(os.getenv("FRONTEND_ERROR_LOG", str(default_log_path)))
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with _FILE_LOCK, log_path.open("a", encoding="utf-8") as log_file:
        log_file.write("\n".join(entry_lines) + "\n\n")

    return {"status": "recorded", "log_file": "logs.txt"}
