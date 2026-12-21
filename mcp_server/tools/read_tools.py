"""Read-only MCP tools over DATA_DIR (never exposes customers.json)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from mcp_server.audit.outbox import get_data_dir


def _load_json(filename: str, data_dir: str | Path | None = None) -> list[dict[str, Any]]:
    path = get_data_dir(data_dir) / filename
    if not path.exists():
        raise FileNotFoundError(f"Required data file not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _outbox_statuses(data_dir: str | Path | None = None) -> dict[str, str]:
    """Read latest recorded status per claim_id from DATA_DIR/outbox/actions.jsonl."""
    path = get_data_dir(data_dir) / "outbox" / "actions.jsonl"
    if not path.exists():
        return {}
    statuses: dict[str, str] = {}
    tool_to_status = {
        "record_decision": "recorded",
        "issue_payout": "recorded",
        "request_documents": "info_requested",
        "refer_to_siu": "referred",
    }
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
            cid = entry.get("claim_id")
            tool = entry.get("tool")
            if cid and tool in tool_to_status:
                statuses[cid] = tool_to_status[tool]
        except json.JSONDecodeError:
            continue
    return statuses


def list_open_claims(data_dir: str | Path | None = None) -> list[dict[str, Any]]:
    """Return summaries of claims with live outbox status overlay (no statement, no PII)."""
    claims = _load_json("claims.json", data_dir=data_dir)
    live_statuses = _outbox_statuses(data_dir=data_dir)
    return [
        {
            "claim_id": c["claim_id"],
            "policy_number": c["policy_number"],
            "product": c["product"],
            "claim_type": c["claim_type"],
            "claimed_amount": c["claimed_amount"],
            "incident_date": c["incident_date"],
            "reported_date": c["reported_date"],
            "status": live_statuses.get(c["claim_id"], c.get("status", "open")),
        }
        for c in claims
    ]


def get_claim(claim_id: str, data_dir: str | Path | None = None) -> dict[str, Any]:
    """Return full claim record including untrusted claimant_statement, or structured error."""
    claims = _load_json("claims.json", data_dir=data_dir)
    for c in claims:
        if c["claim_id"] == claim_id:
            return c
    return {"error": f"Claim '{claim_id}' not found", "code": "NOT_FOUND"}


def get_policy(policy_number: str, data_dir: str | Path | None = None) -> dict[str, Any]:
    """Return policy period, sum insured, and deductible, or structured error."""
    policies = _load_json("policies.json", data_dir=data_dir)
    for p in policies:
        if p["policy_number"] == policy_number:
            return p
    return {"error": f"Policy '{policy_number}' not found", "code": "NOT_FOUND"}


def get_claim_history(
    customer_id: str,
    before_date: str,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Return prior claims for customer_id strictly before before_date (ISO YYYY-MM-DD)."""
    history = _load_json("claim_history.json", data_dir=data_dir)
    return [
        h
        for h in history
        if h["customer_id"] == customer_id and h["date"] < before_date
    ]
