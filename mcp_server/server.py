"""
claims-mcp: Streamable HTTP MCP Server for ClaimSphere AI.

Exposes typed read & write tools over DATA_DIR with scoped bearer token enforcement.
"""
from __future__ import annotations

import json
import os
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

from mcp_server.authentication.tokens import AuthContext, authenticate_bearer
from mcp_server.permissions.scopes import TOOL_REQUIRED_SCOPE, ScopeDeniedError, check_tool_scope
from mcp_server.tools import read_tools, write_tools

app = FastAPI(title="claims-mcp", version="0.1.0")

TOOL_REGISTRY: dict[str, Any] = {
    "list_open_claims": read_tools.list_open_claims,
    "get_claim": read_tools.get_claim,
    "get_policy": read_tools.get_policy,
    "get_claim_history": read_tools.get_claim_history,
    "request_documents": write_tools.request_documents,
    "refer_to_siu": write_tools.refer_to_siu,
    "record_decision": write_tools.record_decision,
    "issue_payout": write_tools.issue_payout,
}


def dispatch_tool_call(
    tool_name: str,
    arguments: dict[str, Any],
    auth: AuthContext,
    data_dir: str | None = None,
) -> dict[str, Any]:
    """Authorize, validate, and execute an MCP tool call, returning structured data."""
    check_tool_scope(auth, tool_name)
    fn = TOOL_REGISTRY[tool_name]
    try:
        kwargs = dict(arguments)
        if data_dir is not None:
            kwargs["data_dir"] = data_dir
        result = fn(**kwargs)
        return {"isError": False, "result": result}
    except Exception as exc:
        return {"isError": True, "error": str(exc), "code": "TOOL_EXECUTION_ERROR"}


@app.get("/health")
def health() -> dict[str, Any]:
    data_dir = os.getenv("DATA_DIR", "./data")
    return {"status": "ok", "service": "claims-mcp", "data_dir": data_dir}


@app.post("/mcp")
async def mcp_endpoint(
    request: Request,
    authorization: str | None = Header(default=None),
) -> JSONResponse:
    """
    Streamable HTTP MCP JSON-RPC 2.0 endpoint.

    Supports:
    - initialize
    - tools/list
    - tools/call
    """
    auth = authenticate_bearer(authorization)
    if auth is None:
        raise HTTPException(status_code=401, detail="Missing or invalid bearer token")

    try:
        body = await request.json()
    except Exception:
        return JSONResponse(
            status_code=400,
            content={"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}},
        )

    req_id = body.get("id")
    method = body.get("method")
    params = body.get("params") or {}

    if method == "initialize":
        return JSONResponse(
            content={
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "serverInfo": {"name": "claims-mcp", "version": "0.1.0"},
                    "capabilities": {"tools": {}},
                },
            }
        )

    if method == "tools/list":
        tools_meta = [
            {
                "name": name,
                "description": fn.__doc__ or "",
                "scope": TOOL_REQUIRED_SCOPE[name],
            }
            for name, fn in TOOL_REGISTRY.items()
        ]
        return JSONResponse(content={"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools_meta}})

    if method == "tools/call":
        tool_name = params.get("name", "")
        arguments = params.get("arguments") or {}
        try:
            outcome = dispatch_tool_call(tool_name, arguments, auth)
        except ScopeDeniedError as exc:
            return JSONResponse(
                status_code=403,
                content={
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32003, "message": str(exc)},
                },
            )
        except ValueError as exc:
            return JSONResponse(
                status_code=404,
                content={
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": str(exc)},
                },
            )

        return JSONResponse(
            content={
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(outcome.get("result") or outcome, ensure_ascii=False)}],
                    "structuredContent": outcome.get("result") if not outcome.get("isError") else outcome,
                    "isError": outcome.get("isError", False),
                },
            }
        )

    return JSONResponse(
        status_code=400,
        content={"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}},
    )
