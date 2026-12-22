"""Human-in-the-loop approval resume endpoint (SSE)."""
from __future__ import annotations

import json
from collections.abc import AsyncGenerator

from fastapi import APIRouter
from sse_starlette.sse import EventSourceResponse

from backend.app.agents.graph import resume_triage
from backend.app.contracts import ApprovalIn

router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.post("/{thread_id}")
async def submit_approval(thread_id: str, body: ApprovalIn) -> EventSourceResponse:
    """Resume a paused LangGraph run with the handler's approval, edit, or rejection."""

    async def event_generator() -> AsyncGenerator[dict[str, str], None]:
        try:
            result, events = resume_triage(thread_id=thread_id, approval=body)
            for ev in events[-3:]:
                yield {"event": ev["event"], "data": json.dumps(ev["data"])}
            yield {"event": "decision", "data": result.model_dump_json()}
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
            yield {"event": "error", "data": json.dumps({"message": str(exc), "retryable": True})}
            yield {
                "event": "done",
                "data": json.dumps({"status": "halted", "stop_reason": str(exc), "tokens": 0, "cost_usd": 0.0}),
            }

    return EventSourceResponse(event_generator())
