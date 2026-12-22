"""Tests for claims-mcp read tools over generated data."""
from __future__ import annotations

from pathlib import Path

from mcp_server.authentication.tokens import READ_SCOPES, AuthContext
from mcp_server.server import TOOL_REGISTRY, dispatch_tool_call

DATA_DIR = str(Path(__file__).resolve().parents[2] / "data")


def test_no_customer_pii_tool_registered() -> None:
    assert "get_customer" not in TOOL_REGISTRY
    assert "list_customers" not in TOOL_REGISTRY


def test_list_open_claims_and_get_claim_and_policy() -> None:
    auth = AuthContext(token_role="read", scopes=READ_SCOPES)
    res = dispatch_tool_call("list_open_claims", {}, auth, data_dir=DATA_DIR)
    assert not res["isError"]
    claims = res["result"]
    assert len(claims) == 60
    assert "claimant_statement" not in claims[0]

    first_id = claims[0]["claim_id"]
    claim_res = dispatch_tool_call("get_claim", {"claim_id": first_id}, auth, data_dir=DATA_DIR)
    assert not claim_res["isError"]
    claim = claim_res["result"]
    assert claim["claim_id"] == first_id
    assert "claimant_statement" in claim

    policy_res = dispatch_tool_call("get_policy", {"policy_number": claim["policy_number"]}, auth, data_dir=DATA_DIR)
    assert not policy_res["isError"]
    assert policy_res["result"]["policy_number"] == claim["policy_number"]


def test_missing_claim_returns_structured_error() -> None:
    auth = AuthContext(token_role="read", scopes=READ_SCOPES)
    res = dispatch_tool_call("get_claim", {"claim_id": "CLM-DOES-NOT-EXIST"}, auth, data_dir=DATA_DIR)
    assert not res["isError"]
    assert res["result"]["code"] == "NOT_FOUND"
