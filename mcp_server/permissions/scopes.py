"""Scope enforcement for claims-mcp tools."""
from __future__ import annotations

from mcp_server.authentication.tokens import AuthContext

TOOL_REQUIRED_SCOPE: dict[str, str] = {
    "list_open_claims": "claims:read",
    "get_claim": "claims:read",
    "get_policy": "policies:read",
    "get_claim_history": "claims:read",
    "request_documents": "claims:write",
    "refer_to_siu": "claims:write",
    "record_decision": "claims:decide",
    "issue_payout": "payments:write",
}


class ScopeDeniedError(PermissionError):
    """Raised when a caller's token lacks the required scope for a tool."""

    def __init__(self, tool_name: str, required_scope: str, role: str) -> None:
        self.tool_name = tool_name
        self.required_scope = required_scope
        self.role = role
        super().__init__(
            f"Access denied: tool '{tool_name}' requires scope '{required_scope}' (token role: '{role}')"
        )


def check_tool_scope(auth: AuthContext, tool_name: str) -> None:
    """Enforce that auth.scopes includes the scope required by tool_name."""
    required = TOOL_REQUIRED_SCOPE.get(tool_name)
    if required is None:
        raise ValueError(f"Unknown MCP tool: {tool_name}")
    if required not in auth.scopes:
        raise ScopeDeniedError(tool_name=tool_name, required_scope=required, role=auth.token_role)
