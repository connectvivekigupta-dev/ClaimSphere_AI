"""Scoped MCP client for ClaimSphere AI (supports HTTP and in-process test mode)."""
from __future__ import annotations

import json
import os
from typing import Any

import httpx

from backend.app.config import get_settings


class ScopedMCPClient:
    """Calls claims-mcp over Streamable HTTP JSON-RPC 2.0 (or in-process for local tests)."""

    def __init__(self, use_decide_token: bool = False) -> None:
        settings = get_settings()
        self.mcp_url = os.getenv("MCP_URL", settings.mcp_url)
        self.token = (
            os.getenv("MCP_DECIDE_TOKEN", settings.mcp_decide_token)
            if use_decide_token
            else os.getenv("MCP_READ_TOKEN", settings.mcp_read_token)
        )
        self.use_decide_token = use_decide_token

    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> Any:
        args = arguments or {}
        if self.mcp_url == "inprocess":
            from mcp_server.authentication.tokens import DECIDE_SCOPES, READ_SCOPES, AuthContext
            from mcp_server.server import dispatch_tool_call

            auth = AuthContext(
                token_role="decide" if self.use_decide_token else "read",
                scopes=DECIDE_SCOPES if self.use_decide_token else READ_SCOPES,
            )
            outcome = dispatch_tool_call(
                name,
                args,
                auth,
                data_dir=os.getenv("DATA_DIR", get_settings().data_dir),
            )
            if outcome.get("isError"):
                raise RuntimeError(outcome.get("error", "MCP tool error"))
            return outcome.get("result")

        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": name, "arguments": args},
        }
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(self.mcp_url, json=payload, headers=headers)
            if resp.status_code == 403:
                raise PermissionError(f"MCP scope denied for tool '{name}': {resp.text}")
            resp.raise_for_status()
            data = resp.json()
            if "error" in data:
                raise RuntimeError(data["error"].get("message", "MCP JSON-RPC error"))
            res = data.get("result", {})
            if res.get("isError"):
                raise RuntimeError(str(res.get("structuredContent") or res.get("content")))
            if "structuredContent" in res:
                return res["structuredContent"]
            content = res.get("content", [])
            if content and isinstance(content[0], dict) and "text" in content[0]:
                return json.loads(content[0]["text"])
            return res
