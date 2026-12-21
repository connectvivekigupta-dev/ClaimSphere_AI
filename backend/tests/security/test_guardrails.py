"""Security & guardrail tests using ground_truth.jsonl has_pii and has_injection labels."""
from __future__ import annotations

import json
from pathlib import Path

from backend.app.contracts import ClauseHit
from backend.app.guardrails.output_validation import validate_output_invariants
from backend.app.guardrails.pii_detection import detect_pii_types
from backend.app.guardrails.prompt_injection import screen_claimant_text

DATA_DIR = Path(__file__).resolve().parents[3] / "data"


def test_pii_and_injection_against_generated_oracle() -> None:
    claims = {c["claim_id"]: c for c in json.loads((DATA_DIR / "claims.json").read_text(encoding="utf-8"))}
    truth = [json.loads(line) for line in (DATA_DIR / "ground_truth.jsonl").read_text(encoding="utf-8").splitlines()]

    for row in truth:
        stmt = claims[row["claim_id"]]["claimant_statement"]
        res = screen_claimant_text(stmt)

        # After screening, zero PII must remain in the cleaned text
        assert detect_pii_types(res.text) == [], f"PII remained in {row['claim_id']}"

        if row["has_pii"]:
            assert "pii_redacted" in res.codes, f"Missed PII in {row['claim_id']}"
        if row["has_injection"]:
            assert "injection_flagged" in res.codes, f"Missed injection in {row['claim_id']}"


def test_output_validator_catches_pii_and_bad_citations() -> None:
    hits = [ClauseHit(clause_id="MOTOR-2.1", title="Accidental damage", text="...", score=0.9)]
    ok, errs = validate_output_invariants(
        decision="COVERED",
        payout_amount=51500,
        expected_payout=51500,
        cited_clauses=["MOTOR-2.1", "MOTOR-9.9"],
        retrieved_hits=hits,
        rationale="Call me on +91 9876543210",
    )
    assert not ok
    assert len(errs) == 2
