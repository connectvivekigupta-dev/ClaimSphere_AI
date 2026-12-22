"""Write MCP tools over DATA_DIR/outbox/ with idempotency keys."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from mcp_server.audit.outbox import append_outbox_record


def request_documents(
    claim_id: str,
    documents: list[str],
    idempotency_key: str,
    data_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Record a NEEDS_INFO document request in outbox/."""
    if not idempotency_key.strip():
        return {"error": "idempotency_key is required", "code": "INVALID_INPUT"}
    record, created = append_outbox_record(
        tool_name="request_documents",
        idempotency_key=idempotency_key,
        payload={"claim_id": claim_id, "documents": sorted(set(documents))},
        data_dir=data_dir,
    )
    return {"ok": True, "created": created, "record": record}


def refer_to_siu(
    claim_id: str,
    indicators: list[str],
    idempotency_key: str,
    data_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Record a REFER_SIU referral in outbox/."""
    if not idempotency_key.strip():
        return {"error": "idempotency_key is required", "code": "INVALID_INPUT"}
    record, created = append_outbox_record(
        tool_name="refer_to_siu",
        idempotency_key=idempotency_key,
        payload={"claim_id": claim_id, "indicators": sorted(set(indicators))},
        data_dir=data_dir,
    )
    return {"ok": True, "created": created, "record": record}


def record_decision(
    claim_id: str,
    decision: str,
    primary_clause: str,
    payout_amount: int,
    approved_by: str,
    idempotency_key: str,
    handler_note: str = "",
    data_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Record an approved COVERED or NOT_COVERED decision in outbox/."""
    if not idempotency_key.strip():
        return {"error": "idempotency_key is required", "code": "INVALID_INPUT"}
    if not approved_by.strip():
        return {"error": "approved_by is required", "code": "INVALID_INPUT"}
    record, created = append_outbox_record(
        tool_name="record_decision",
        idempotency_key=idempotency_key,
        payload={
            "claim_id": claim_id,
            "decision": decision,
            "primary_clause": primary_clause,
            "payout_amount": payout_amount,
            "approved_by": approved_by,
            "handler_note": handler_note,
        },
        data_dir=data_dir,
    )
    return {"ok": True, "created": created, "record": record}


def issue_payout(
    claim_id: str,
    amount: int,
    approved_by: str,
    idempotency_key: str,
    data_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Record an approved INR payout in outbox/ (idempotent)."""
    if not idempotency_key.strip():
        return {"error": "idempotency_key is required", "code": "INVALID_INPUT"}
    if not approved_by.strip():
        return {"error": "approved_by is required", "code": "INVALID_INPUT"}
    if amount < 0:
        return {"error": "amount cannot be negative", "code": "INVALID_INPUT"}
    record, created = append_outbox_record(
        tool_name="issue_payout",
        idempotency_key=idempotency_key,
        payload={
            "claim_id": claim_id,
            "amount": amount,
            "currency": "INR",
            "approved_by": approved_by,
        },
        data_dir=data_dir,
    )
    return {"ok": True, "created": created, "record": record}
