"""Common response and health/metrics schemas."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    checks: dict[str, Any]


class ChatRequest(BaseModel):
    session_id: str
    claim_id: str | None = None
    question: str


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    cited_clauses: list[str]
    sources: list[str] = []
    guard_codes: list[str] = []
