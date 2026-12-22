"""Health and metrics endpoints."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import httpx
from backend.app.config import get_settings
from backend.app.observability.metrics import METRICS
from fastapi import APIRouter, Header
from fastapi.responses import JSONResponse, PlainTextResponse

router = APIRouter()


@router.get("/health")
def health() -> dict[str, Any]:
    settings = get_settings()
    data_dir = Path(os.getenv("DATA_DIR", settings.data_dir))
    data_loaded = (data_dir / "claims.json").exists() and (data_dir / "policy_wordings").exists()
    llm_key_present = bool(os.getenv("OPENAI_API_KEY", settings.openai_api_key).strip())

    mcp_url = os.getenv("MCP_URL", settings.mcp_url)
    mcp_reachable = False
    if mcp_url == "inprocess":
        mcp_reachable = True
    else:
        try:
            health_url = mcp_url.removesuffix("/mcp") + "/health"
            r = httpx.get(health_url, timeout=2.0)
            mcp_reachable = r.status_code == 200
        except Exception:
            mcp_reachable = False

    all_ok = data_loaded and mcp_reachable
    llm_mode_env = (os.getenv("LLM_MODE") or settings.llm_mode).strip().lower()
    llm_mode = "live" if (llm_mode_env == "live" and llm_key_present) else "fake"
    llm_model = os.getenv("LLM_MODEL") or settings.llm_model

    return {
        "status": "ok" if all_ok else "degraded",
        "checks": {
            "mcp_reachable": mcp_reachable,
            "mcp_mode": "inprocess" if mcp_url == "inprocess" else "http",
            "data_loaded": data_loaded,
            "llm_key_present": llm_key_present,
            "llm_mode": llm_mode,
            "llm_model": llm_model,
        },
    }


@router.post("/settings/brain")
def set_brain_mode(body: dict[str, str]) -> dict[str, Any]:
    """Toggle LLM_MODE (fake vs live) at runtime from the UI."""
    mode = body.get("llm_mode", "fake").strip().lower()
    if mode not in ("fake", "live"):
        mode = "fake"
    os.environ["LLM_MODE"] = mode
    if body.get("llm_model"):
        os.environ["LLM_MODEL"] = body["llm_model"].strip()
    return health()


@router.get("/metrics")
def metrics(accept: str | None = Header(default=None)):
    if accept and "application/json" in accept:
        return JSONResponse(content=METRICS.to_json())
    return PlainTextResponse(content=METRICS.to_prometheus_text(), media_type="text/plain")
