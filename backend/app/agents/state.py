"""LangGraph AgentState definition for ClaimSphere AI."""
from __future__ import annotations

from typing import Any, TypedDict

from backend.app.contracts import ClauseHit, Decision, FraudIndicator, TriageStatus


class AgentState(TypedDict, total=False):
    """State passed through the LangGraph triage workflow."""

    claim_id: str
    thread_id: str
    claim: dict[str, Any]
    policy: dict[str, Any]
    claim_history: list[dict[str, Any]]

    redacted_statement: str
    guard_codes: list[str]
    fraud_indicators: list[FraudIndicator]

    retrieved_clauses: list[ClauseHit]
    decision: Decision
    primary_clause: str
    cited_clauses: list[str]
    missing_documents: list[str]
    rationale: str

    payout_amount: int
    payout_breakdown: dict[str, Any] | None
    supporting_clauses: list[str]

    human_approval: dict[str, Any] | None
    status: TriageStatus
    stop_reason: str | None

    steps: int
    tokens: int
    cost_usd: float
    start_time_ms: int
    events: list[dict[str, Any]]
    trace: list[dict[str, Any]]
