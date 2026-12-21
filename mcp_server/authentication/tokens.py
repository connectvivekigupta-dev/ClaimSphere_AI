"""Scoped bearer token authentication for claims-mcp."""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class AuthContext:
    """Authenticated caller identity and granted scopes."""

    token_role: str
    scopes: frozenset[str]


READ_SCOPES = frozenset({"claims:read", "policies:read", "claims:write"})
DECIDE_SCOPES = frozenset({"claims:read", "policies:read", "claims:write", "claims:decide", "payments:write"})


def authenticate_bearer(authorization: str | None) -> AuthContext | None:
    """Validate Authorization: Bearer <token> against configured tokens."""
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        return None

    read_token = os.getenv("MCP_READ_TOKEN", "dev-read-token-change-in-prod")
    decide_token = os.getenv("MCP_DECIDE_TOKEN", "dev-decide-token-change-in-prod")

    if token == decide_token:
        return AuthContext(token_role="decide", scopes=DECIDE_SCOPES)
    if token == read_token:
        return AuthContext(token_role="read", scopes=READ_SCOPES)
    return None
