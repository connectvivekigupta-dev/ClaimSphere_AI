# Operations & Rollback Note — ClaimSphere AI

## Monitoring
- `GET /health`: Checks `mcp_reachable`, `data_loaded`, `llm_key_present`.
- `GET /metrics`: Exposes `claimsphere_runs_total`, `claimsphere_errors_total`, `claimsphere_tokens_total`, `claimsphere_cost_usd_total`, `claimsphere_latency_ms_avg`, and `claimsphere_guard_hits_total`.

## Rollback Procedure
1. Tag `v1.0` on `main` is the known-good release.
2. To roll back: `git checkout v1.0 && docker compose up -d --build`.
3. `checkpoints.sqlite` and `data/outbox/actions.jsonl` are volume-mounted and preserved across restarts.
