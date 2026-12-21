"""Tests for claims-mcp scope enforcement, write refusals, and idempotency."""
from __future__ import annotations

from pathlib import Path

import pytest

from mcp_server.authentication.tokens import DECIDE_SCOPES, READ_SCOPES, AuthContext
from mcp_server.permissions.scopes import ScopeDeniedError
from mcp_server.server import dispatch_tool_call


def test_read_token_refused_on_record_decision_and_issue_payout(tmp_path: Path) -> None:
    read_auth = AuthContext(token_role="read", scopes=READ_SCOPES)

    with pytest.raises(ScopeDeniedError):
        dispatch_tool_call(
            "record_decision",
            {
                "claim_id": "CLM-1",
                "decision": "COVERED",
                "primary_clause": "MOTOR-2.1",
                "payout_amount": 50000,
                "approved_by": "handler_1",
                "idempotency_key": "k1",
            },
            read_auth,
            data_dir=str(tmp_path),
        )

    with pytest.raises(ScopeDeniedError):
        dispatch_tool_call(
            "issue_payout",
            {
                "claim_id": "CLM-1",
                "amount": 50000,
                "approved_by": "handler_1",
                "idempotency_key": "k2",
            },
            read_auth,
            data_dir=str(tmp_path),
        )


def test_decide_token_write_and_idempotency(tmp_path: Path) -> None:
    decide_auth = AuthContext(token_role="decide", scopes=DECIDE_SCOPES)

    r1 = dispatch_tool_call(
        "issue_payout",
        {
            "claim_id": "CLM-1",
            "amount": 51500,
            "approved_by": "handler_1",
            "idempotency_key": "pay-CLM-1",
        },
        decide_auth,
        data_dir=str(tmp_path),
    )
    assert r1["result"]["created"] is True

    # Replay with same idempotency_key must NOT create a second outbox entry
    r2 = dispatch_tool_call(
        "issue_payout",
        {
            "claim_id": "CLM-1",
            "amount": 51500,
            "approved_by": "handler_1",
            "idempotency_key": "pay-CLM-1",
        },
        decide_auth,
        data_dir=str(tmp_path),
    )
    assert r2["result"]["created"] is False

    outbox_lines = (tmp_path / "outbox" / "actions.jsonl").read_text(encoding="utf-8").strip().splitlines()
    assert len(outbox_lines) == 1
