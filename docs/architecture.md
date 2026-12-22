# Architecture — ClaimSphere AI

## System Overview
- **Frontend (`frontend/`):** React 19 + TypeScript + Vite dashboard streaming SSE events (`status`, `evidence`, `guard`, `decision`, `approval_required`, `error`, `done`) and enforcing the human `ApprovalCard`.
- **Backend (`backend/`):** FastAPI REST/SSE API + LangGraph triage agent + Hybrid RAG (BM25 + Dense + RRF + Reranker) + Guardrails.
- **MCP Server (`mcp_server/`):** Streamable HTTP `claims-mcp` enforcing `MCP_READ_TOKEN` vs `MCP_DECIDE_TOKEN` and idempotent append-only writes to `DATA_DIR/outbox/actions.jsonl`.
- **Supporting Infra:** SQLite checkpointer for durable LangGraph interrupt/resume; PostgreSQL for operational audit projections; Redis + Celery for non-critical background tasks.

## LangGraph Topology
```
START -> load_claim -> screen_input -> fraud_check -> retrieve_clauses -> assess -> settle -> validate_output
  ├─ (COVERED / NOT_COVERED) -> approval_gate [interrupt] ─┬─ approved -> act (MCP_DECIDE_TOKEN) -> END
  │                                                        └─ rejected -> END (no write)
  ├─ (NEEDS_INFO / REFER_SIU) -> act (MCP_READ_TOKEN: request_documents / refer_to_siu) -> END
  └─ (budget / validation failure) -> halt (no write) -> END
```
