"""FastAPI route & SSE contract tests."""
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.main import app


def test_health_claims_and_triage_run(tmp_path: Path, monkeypatch) -> None:
    repo_data = Path(__file__).resolve().parents[3] / "data"
    monkeypatch.setenv("DATA_DIR", str(repo_data))
    monkeypatch.setenv("MCP_URL", "inprocess")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("CHECKPOINT_DB", str(tmp_path / "cp.sqlite"))

    client = TestClient(app)

    h = client.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    claims_resp = client.get("/claims")
    assert claims_resp.status_code == 200
    claims = claims_resp.json()
    assert len(claims) == 60

    first_id = claims[0]["claim_id"]
    detail_resp = client.get(f"/claims/{first_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["claim_id"] == first_id

    run_resp = client.post(f"/claims/{first_id}/triage/run")
    assert run_resp.status_code == 200
    body = run_resp.json()
    assert body["claim_id"] == first_id
    assert body["decision"] in ("COVERED", "NOT_COVERED", "NEEDS_INFO", "REFER_SIU")

    m = client.get("/metrics")
    assert m.status_code == 200
    assert "claimsphere_runs_total" in m.text
