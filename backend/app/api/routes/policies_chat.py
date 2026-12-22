"""Policy Explorer, Internal Handler Copilot Q&A, and Analytics routes."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query

from backend.app.contracts import ClauseHit, search_clauses
from backend.app.guardrails.pii_detection import redact_pii
from backend.app.observability.metrics import METRICS
from backend.app.schemas.common import ChatRequest, ChatResponse

router = APIRouter(tags=["copilot"])

# Session-scoped memory store (isolated per session_id)
_SESSION_HISTORY: dict[str, list[dict[str, str]]] = {}


@router.get("/policies/search", response_model=list[ClauseHit])
def search_policies(
    q: str = Query(..., min_length=1),
    product: str | None = Query(default=None),
    k: int = Query(default=5, ge=1, le=20),
) -> list[ClauseHit]:
    return search_clauses(query=q, product=product, k=k)


@router.post("/chat", response_model=ChatResponse)
def handler_copilot_chat(body: ChatRequest) -> ChatResponse:
    """Internal claims-handler Q&A over policy clauses (never customer-facing, never writes)."""
    clean_q, was_redacted = redact_pii(body.question)
    hits = search_clauses(query=clean_q, k=3)
    history = _SESSION_HISTORY.setdefault(body.session_id, [])
    history.append({"role": "user", "content": clean_q})

    if hits:
        top = hits[0]
        answer = (
            f"Based on policy clause {top.clause_id} ({top.title}): {top.text}"
        )
    else:
        answer = "No matching policy clauses were found for your question."

    history.append({"role": "assistant", "content": answer})
    return ChatResponse(
        session_id=body.session_id,
        answer=answer,
        cited_clauses=[h.clause_id for h in hits],
        guard_codes=["pii_redacted"] if was_redacted else [],
    )


@router.get("/analytics")
def get_analytics() -> dict[str, Any]:
    import json
    from pathlib import Path

    eval_path = Path("eval/reports/improved/metrics.json")
    eval_metrics = json.loads(eval_path.read_text(encoding="utf-8")) if eval_path.exists() else {}

    golden_path = Path("eval/golden_set.jsonl")
    golden_cases = (
        [json.loads(ln) for ln in golden_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if golden_path.exists()
        else []
    )

    from backend.app.config import get_settings
    outbox_path = Path(get_settings().data_dir) / "outbox" / "actions.jsonl"
    outbox_records = (
        [json.loads(ln) for ln in outbox_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if outbox_path.exists()
        else []
    )

    return {
        "runtime": METRICS.to_json(),
        "eval_metrics": eval_metrics,
        "golden_set_count": len(golden_cases),
        "golden_cases": golden_cases,
        "outbox_records": outbox_records,
    }
