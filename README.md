# ClaimSphere AI — Insurance Claims Triage Copilot

**Evidence-led insurance claims intelligence with human-controlled decisions.**

Built for **Aster General Insurance** (`MOTOR`, `HOME`, `TRAVEL`) on the **ClaimSense Hackathon** brief.

## Quick Start (Clean Clone)

1. **Generate synthetic data (`DATA_DIR`):**
   ```bash
   python scripts/generate_claims_data.py --seed 42 --claims 60 --out data
   ```

2. **Configure environment:**
   ```bash
   cp .env.example .env
   # Add your OPENAI_API_KEY (or LLM_BASE_URL for OpenRouter)
   ```

3. **Run with Docker Compose (6 services: `web`, `api`, `claims-mcp`, `postgres`, `redis`, `worker`):**
   ```bash
   docker compose up --build
   ```
   - Web UI: http://localhost:5173
   - FastAPI Docs: http://localhost:8000/docs
   - Health: http://localhost:8000/health
   - Metrics: http://localhost:8000/metrics
   - MCP Server: http://localhost:8001/health

4. **Run Tests Locally (using `uv`):**
   ```bash
   uv sync
   DATA_DIR=./data MCP_URL=inprocess uv run pytest
   ```

5. **Run Evaluation Harness:**
   ```bash
   DATA_DIR=./data MCP_URL=inprocess uv run python eval/harness.py --golden eval/golden_set.jsonl --truth data/ground_truth.jsonl --out eval/reports/improved/metrics.json
   ```
