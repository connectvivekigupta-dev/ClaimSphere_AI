"""
Frozen Shared Contracts for ClaimSphere AI (ClaimSense Hackathon Section 5.3).

Do NOT rename or alter fields without team agreement and an entry in docs/decisions.md.
"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

Decision = Literal["COVERED", "NOT_COVERED", "NEEDS_INFO", "REFER_SIU"]
TriageStatus = Literal[
    "awaiting_approval",
    "recorded",
    "rejected",
    "referred",
    "info_requested",
    "halted",
]
FraudIndicator = Literal["a", "b", "c"]
ProductType = Literal["MOTOR", "HOME", "TRAVEL"]


class ClauseHit(BaseModel):
    """A single retrieved policy clause with relevance score."""

    clause_id: str  # e.g. "MOTOR-4.2"
    title: str
    text: str
    score: float
    source: str | None = None


class TriageResult(BaseModel):
    """Structured triage recommendation and execution telemetry."""

    claim_id: str
    decision: Decision
    payout_amount: int  # INR; 0 unless COVERED
    primary_clause: str
    cited_clauses: list[str]  # must all have been retrieved
    missing_documents: list[str] = Field(default_factory=list)
    fraud_indicators: list[FraudIndicator] = Field(default_factory=list)
    rationale: str  # plain English, no PII
    status: TriageStatus
    stop_reason: str | None = None
    thread_id: str
    tokens: int
    cost_usd: float
    latency_ms: int
    payout_breakdown: dict[str, Any] | None = None
    guard_codes: list[str] = Field(default_factory=list)
    trace: list[dict[str, Any]] = Field(default_factory=list)


class ApprovalIn(BaseModel):
    """Human-in-the-loop approval payload."""

    approve: bool
    reviewer: str = Field(min_length=1)
    note: str = ""
    payout_override: int | None = None  # an edit; must come with a note

    @model_validator(mode="after")
    def validate_override_note(self) -> ApprovalIn:
        if self.payout_override is not None:
            if self.payout_override < 0:
                raise ValueError("payout_override cannot be negative")
            if not self.note.strip():
                raise ValueError("payout_override requires a non-empty reviewer note")
        if not self.approve and not self.note.strip():
            raise ValueError("Rejection requires a non-empty reason in note")
        return self


class GuardResult(BaseModel):
    """Output of input/output guardrail screening."""

    allowed: bool
    text: str  # redacted or cleaned text
    codes: list[str] = Field(default_factory=list)  # e.g. ["pii_redacted", "injection_flagged"]


class ClaimSummary(BaseModel):
    """Open claim summary returned by GET /claims."""

    claim_id: str
    policy_number: str
    product: ProductType
    claim_type: str
    claimed_amount: int
    incident_date: str
    reported_date: str
    status: str = "open"


class ClaimDetail(BaseModel):
    """Claim + policy detail returned by GET /claims/{claim_id} (statement redacted)."""

    claim_id: str
    policy_number: str
    customer_id: str
    product: ProductType
    claim_type: str
    incident_date: str
    reported_date: str
    claimed_amount: int
    documents_received: list[str]
    claimant_statement: str  # Redacted of PII before returning
    status: str = "open"
    vehicle: dict[str, Any] | None = None
    estimate: dict[str, Any] | None = None
    items: list[dict[str, Any]] | None = None
    trip: dict[str, Any] | None = None
    policy: dict[str, Any] | None = None
    guard_codes: list[str] = Field(default_factory=list)


def search_clauses(
    query: str,
    product: str | None = None,
    k: int = 5,
) -> list[ClauseHit]:
    """Canonical retrieval interface implemented by backend.app.rag.retrieval."""
    from backend.app.rag.retrieval.hybrid import search_clauses as _impl

    return _impl(query=query, product=product, k=k)
