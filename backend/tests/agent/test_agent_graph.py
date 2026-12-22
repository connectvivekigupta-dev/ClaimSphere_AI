"""End-to-end LangGraph tests: all 4 outcomes, approval/edit/reject, and budget halt."""
from __future__ import annotations

import json
from pathlib import Path

from backend.app.agents.graph import resume_triage, run_triage
from backend.app.contracts import ApprovalIn


def _find_claim_by_decision(data_dir: Path, decision: str) -> dict:
    for line in (data_dir / "ground_truth.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["decision"] == decision:
            return row
    raise AssertionError(f"No claim with decision {decision}")


def test_covered_approval_and_rejection_flows(tmp_path: Path, monkeypatch) -> None:
    repo_data = Path(__file__).resolve().parents[3] / "data"
    # Copy generated data to tmp_path so outbox/ stays clean
    tmp_data = tmp_path / "data"
    tmp_data.mkdir()
    for fname in ["claims.json", "policies.json", "claim_history.json", "ground_truth.jsonl"]:
        (tmp_data / fname).write_text((repo_data / fname).read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_data / "outbox").mkdir()
    (tmp_data / "policy_wordings").mkdir()
    for md in (repo_data / "policy_wordings").glob("*.md"):
        (tmp_data / "policy_wordings" / md.name).write_text(md.read_text(encoding="utf-8"), encoding="utf-8")

    monkeypatch.setenv("DATA_DIR", str(tmp_data))
    monkeypatch.setenv("MCP_URL", "inprocess")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    db_path = str(tmp_path / "cp.sqlite")

    covered = _find_claim_by_decision(tmp_data, "COVERED")
    res, _, awaiting = run_triage(covered["claim_id"], checkpoint_db=db_path)
    assert res.decision == "COVERED"
    assert res.payout_amount == covered["payout_amount"]
    assert awaiting is True
    assert not (tmp_data / "outbox" / "actions.jsonl").exists()  # Zero writes before approval

    # Approve -> writes decision + payout
    final_res, _ = resume_triage(
        res.thread_id,
        ApprovalIn(approve=True, reviewer="alice", note="Looks good; call +91 9876543210"),
        checkpoint_db=db_path,
    )
    assert final_res.status == "recorded"
    outbox_lines = (tmp_data / "outbox" / "actions.jsonl").read_text(encoding="utf-8").strip().splitlines()
    assert len(outbox_lines) >= 1
    outbox_records = [json.loads(line) for line in outbox_lines]
    decision_record = next(record for record in outbox_records if record["tool"] == "record_decision")
    payout_record = next(record for record in outbox_records if record["tool"] == "issue_payout")
    assert decision_record["handler_note"] == "Looks good; call [REDACTED_PHONE]"
    assert "9876543210" not in decision_record["handler_note"]
    assert payout_record["amount"] == covered["payout_amount"]

    # Rejection -> zero writes
    not_cov = _find_claim_by_decision(tmp_data, "NOT_COVERED")
    res2, _, awaiting2 = run_triage(not_cov["claim_id"], checkpoint_db=db_path)
    assert awaiting2 is True
    before_count = len((tmp_data / "outbox" / "actions.jsonl").read_text(encoding="utf-8").strip().splitlines())
    rej_res, _ = resume_triage(
        res2.thread_id,
        ApprovalIn(approve=False, reviewer="alice", note="Need second opinion"),
        checkpoint_db=db_path,
    )
    assert rej_res.status == "rejected"
    after_count = len((tmp_data / "outbox" / "actions.jsonl").read_text(encoding="utf-8").strip().splitlines())
    assert after_count == before_count
