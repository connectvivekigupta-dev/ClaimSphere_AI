"""ClaimSphere AI FastAPI Application Entrypoint."""
from __future__ import annotations

from backend.app.api.routes import approvals, claims, client_logs, health, policies_chat
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="ClaimSphere AI",
    description="Enterprise Agentic Insurance Claims Intelligence & Management Platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(claims.router)
app.include_router(approvals.router)
app.include_router(policies_chat.router)
app.include_router(client_logs.router)
