"""Claims queue, claim detail, and triage (SSE + /triage/run) endpoints."""
from __future__ import annotations

import json
from collections.abc import AsyncGenerator

from fastapi import APIRouter, HTTPException
from sse_starlette.sse import EventSourceResponse

from backend.app.agents.graph import run_triage
from backend.app.agents.mcp_client import ScopedMCPClient
from backend.app.contracts import ClaimDetail, ClaimSummary, TriageResult
from backend.app.guardrails.prompt_injection import screen_claimant_text
from backend.app.observability.metrics import METRICS

router = APIRouter(prefix="/claims", tags=["claims"])


@router.get("", response_model=list[ClaimSummary])
def list_claims() -> list[ClaimSummary]:
    client = ScopedMCPClient(use_decide_token=False)
    raw = client.call_tool("list_open_claims")
    return [ClaimSummary(**item) for item in raw]


@router.get("/{claim_id}", response_model=ClaimDetail)
def get_claim_detail(claim_id: str) -> ClaimDetail:
    client = ScopedMCPClient(use_decide_token=False)
    claim = client.call_tool("get_claim", {"claim_id": claim_id})
    if isinstance(claim, dict) and claim.get("code") == "NOT_FOUND":
        raise HTTPException(status_code=404, detail=claim.get("error", "Claim not found"))

    policy = client.call_tool("get_policy", {"policy_number": claim["policy_number"]})
    screened = screen_claimant_text(claim.get("claimant_statement", ""))

    return ClaimDetail(
        claim_id=claim["claim_id"],
        policy_number=claim["policy_number"],
        customer_id=claim["customer_id"],
        product=claim["product"],
        claim_type=claim["claim_type"],
        incident_date=claim["incident_date"],
        reported_date=claim["reported_date"],
        claimed_amount=claim["claimed_amount"],
        documents_received=claim.get("documents_received", []),
        claimant_statement=screened.text,
        status=claim.get("status", "open"),
        vehicle=claim.get("vehicle"),
        estimate=claim.get("estimate"),
        items=claim.get("items"),
        trip=claim.get("trip"),
        policy=policy if isinstance(policy, dict) and "policy_number" in policy else None,
        guard_codes=screened.codes,
    )


@router.post("/{claim_id}/triage/run", response_model=TriageResult)
def triage_run(claim_id: str) -> TriageResult:
    """Non-streaming triage for evaluation harness; stops before any MCP write."""
    result, _, _ = run_triage(claim_id=claim_id, dry_run=True)
    METRICS.record_run(
        tokens=result.tokens,
        cost_usd=result.cost_usd,
        latency_ms=result.latency_ms,
        guard_codes=result.guard_codes,
        error=result.status == "halted",
    )
    return result


@router.post("/{claim_id}/triage")
async def triage_stream(claim_id: str) -> EventSourceResponse:
    """Start triage and stream SSE events until done or approval_required."""

    async def event_generator() -> AsyncGenerator[dict[str, str], None]:
        try:
            result, events, awaiting = run_triage(claim_id=claim_id, dry_run=False)
            METRICS.record_run(
                tokens=result.tokens,
                cost_usd=result.cost_usd,
                latency_ms=result.latency_ms,
                guard_codes=result.guard_codes,
                error=result.status == "halted",
            )
            for ev in events:
                yield {"event": ev["event"], "data": json.dumps(ev["data"])}

            yield {"event": "decision", "data": result.model_dump_json()}

            if awaiting:
                yield {
                    "event": "approval_required",
                    "data": json.dumps({
                        "thread_id": result.thread_id,
                        "action": "record_decision_and_payout" if result.decision == "COVERED" else "record_decision",
                        "payload": {
                            "claim_id": result.claim_id,
                            "decision": result.decision,
                            "primary_clause": result.primary_clause,
                            "payout_amount": result.payout_amount,
                        },
                    }),
                }
            yield {
                "event": "done",
                "data": json.dumps({
                    "status": result.status,
                    "stop_reason": result.stop_reason,
                    "tokens": result.tokens,
                    "cost_usd": result.cost_usd,
                }),
            }
        except Exception as exc:
            METRICS.record_run(tokens=0, cost_usd=0.0, latency_ms=0, guard_codes=[], error=True)
            yield {"event": "error", "data": json.dumps({"message": str(exc), "retryable": True})}
            yield {
                "event": "done",
                "data": json.dumps({"status": "halted", "stop_reason": str(exc), "tokens": 0, "cost_usd": 0.0}),
            }

    return EventSourceResponse(event_generator())
