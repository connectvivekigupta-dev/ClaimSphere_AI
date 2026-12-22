"""FastAPI route & SSE contract tests."""
from __future__ import annotations

import json
from pathlib import Path

from backend.app.main import app
from fastapi.testclient import TestClient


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


def test_chat_combines_claim_history_policy_and_redacted_handler_remark(
    tmp_path: Path,
    monkeypatch,
) -> None:
    repo_data = Path(__file__).resolve().parents[3] / "data"
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "claims.json").write_text((repo_data / "claims.json").read_text(encoding="utf-8"), encoding="utf-8")
    (data_dir / "policies.json").write_text((repo_data / "policies.json").read_text(encoding="utf-8"), encoding="utf-8")
    (data_dir / "policy_wordings").mkdir()
    for wording in (repo_data / "policy_wordings").glob("*.md"):
        (data_dir / "policy_wordings" / wording.name).write_text(wording.read_text(encoding="utf-8"), encoding="utf-8")
    outbox_dir = data_dir / "outbox"
    outbox_dir.mkdir()
    outbox_records = [
        {
            "timestamp": "2026-12-22T05:35:20+00:00",
            "tool": "record_decision",
            "claim_id": "CLM-20260003",
            "decision": "COVERED",
            "primary_clause": "MOTOR-2.3",
            "payout_amount": 1097500,
            "approved_by": "handler_pranjal",
            "handler_note": "Approved after review; call +91 9876543210.",
        },
        {
            "timestamp": "2026-12-22T05:35:21+00:00",
            "tool": "issue_payout",
            "claim_id": "CLM-20260003",
            "amount": 1097500,
            "currency": "INR",
            "approved_by": "handler_pranjal",
        },
    ]
    (outbox_dir / "actions.jsonl").write_text(
        "".join(json.dumps(record) + "\n" for record in outbox_records),
        encoding="utf-8",
    )
    monkeypatch.setenv("DATA_DIR", str(data_dir))
    monkeypatch.setenv("MCP_URL", "inprocess")
    monkeypatch.setenv("OPENAI_API_KEY", "")

    response = TestClient(app).post(
        "/chat",
        json={
            "session_id": "claim-history-test",
            "question": "CLM-20260003 what happened with this policy and what are the handler remarks?",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert "CLM-20260003" in body["answer"]
    assert "COVERED" in body["answer"]
    assert "MOTOR-2.3" in body["answer"]
    assert "INR 1,097,500" in body["answer"]
    assert "Payout instruction: INR 1,097,500 issued" in body["answer"]
    assert "INR 1,097,500 INR" not in body["answer"]
    assert "Approved after review" in body["answer"]
    assert "9876543210" not in body["answer"]
    assert "MOTOR-2.3" in body["cited_clauses"]
    assert "pii_redacted" in body["guard_codes"]


def test_chat_answers_metrics_questions_from_evaluation_and_runtime_data() -> None:
    response = TestClient(app).post(
        "/chat",
        json={
            "session_id": "metrics-chat-test",
            "question": "What are our decision accuracy and exact payout accuracy?",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert "Golden-set evaluation" in body["answer"]
    assert "decision accuracy" in body["answer"]
    assert "exact payout accuracy" in body["answer"]
    assert "Golden-set evaluation" in body["sources"]
    assert "Runtime metrics" in body["sources"]


def test_frontend_error_endpoint_writes_redacted_jsonl(tmp_path: Path, monkeypatch) -> None:
    log_path = tmp_path / "logs.txt"
    monkeypatch.setenv("FRONTEND_ERROR_LOG", str(log_path))
    response = TestClient(app).post(
        "/client-logs",
        json={
            "type": "window_error",
            "message": "Fetch failed for +91 9876543210; token=top-secret-value",
            "stack": "Error: sk-proj-abcdefghijklmnopqrstuvwxyz0123456789",
            "source": "/claims",
            "line": 12,
            "column": 4,
        },
    )

    assert response.status_code == 201
    assert response.json()["log_file"] == "logs.txt"
    log_contents = log_path.read_text(encoding="utf-8")
    assert "window_error" in log_contents
    assert "[REDACTED_PHONE]" in log_contents
    assert "[REDACTED_SECRET]" in log_contents
    assert "9876543210" not in log_contents
    assert "sk-proj-" not in log_contents
    assert "PII redacted: yes" in log_contents
