"""Unit tests for deterministic business rules (fraud, period, docs, settlement)."""
from __future__ import annotations

import json
from pathlib import Path

from backend.app.services.fraud_service import compute_fraud_indicators, should_refer_siu
from backend.app.services.policy_service import (
    check_cover_conditions,
    find_missing_documents,
    is_within_policy_period,
)
from backend.app.services.settlement_service import calculate_settlement


def test_worked_example_motor_repair() -> None:
    """Brief Section 2.4 worked example: 4.2yo car, parts 60k, labour 12k, IDV 480k -> 51,500."""
    claim = {
        "product": "MOTOR",
        "claim_type": "collision",
        "vehicle": {"age_years": 4.2},
        "estimate": {"parts": 60000, "labour": 12000},
    }
    policy = {"sum_insured": 480000, "deductible": 2500}
    payout, breakdown, clauses = calculate_settlement(claim, policy)
    assert payout == 51500
    assert breakdown["depreciation_rate"] == 0.30
    assert "MOTOR-5.2" in clauses
    assert "MOTOR-5.1" in clauses


def test_home_jewellery_sublimit() -> None:
    claim = {
        "product": "HOME",
        "claim_type": "burglary",
        "items": [
            {"item": "gold necklace", "category": "jewellery", "amount": 90000},
            {"item": "laptop", "category": "electronics", "amount": 50000},
        ],
    }
    policy = {"sum_insured": 500000, "deductible": 5000}
    payout, _, clauses = calculate_settlement(claim, policy)
    assert payout == 95000  # 50k jewellery cap + 50k laptop - 5k deductible
    assert "HOME-5.2" in clauses


def test_travel_baggage_delay_threshold() -> None:
    assert check_cover_conditions({"product": "TRAVEL", "claim_type": "baggage_delay", "trip": {"baggage_delay_hours": 11}}) == "TRAVEL-2.2"
    assert check_cover_conditions({"product": "TRAVEL", "claim_type": "baggage_delay", "trip": {"baggage_delay_hours": 12}}) is None
    payout, _, _ = calculate_settlement(
        {"product": "TRAVEL", "claim_type": "baggage_delay", "trip": {"baggage_delay_hours": 14}},
        {"sum_insured": 250000, "deductible": 0},
    )
    assert payout == 5000


def test_fraud_indicators_and_single_indicator_distractor() -> None:
    claim = {"incident_date": "2026-11-10", "reported_date": "2026-11-15"}
    policy = {"inception_date": "2026-11-01", "expiry_date": "2027-10-31"}
    history = [{"date": "2025-01-01"}, {"date": "2026-05-01"}]  # 1 within 12m, 1 older
    ind = compute_fraud_indicators(claim, policy, history)
    assert ind == ["a"]
    assert not should_refer_siu(ind)


def test_deterministic_rules_against_generated_data() -> None:
    """Verify deterministic fraud, period, docs, and settlement match generated ground truth."""
    data_dir = Path(__file__).resolve().parents[3] / "data"
    claims = {c["claim_id"]: c for c in json.loads((data_dir / "claims.json").read_text(encoding="utf-8"))}
    policies = {p["policy_number"]: p for p in json.loads((data_dir / "policies.json").read_text(encoding="utf-8"))}
    history_all = json.loads((data_dir / "claim_history.json").read_text(encoding="utf-8"))
    truth = [json.loads(line) for line in (data_dir / "ground_truth.jsonl").read_text(encoding="utf-8").splitlines()]

    for row in truth:
        c = claims[row["claim_id"]]
        p = policies[c["policy_number"]]
        cust_hist = [h for h in history_all if h["customer_id"] == c["customer_id"]]
        ind = compute_fraud_indicators(c, p, cust_hist)
        assert ind == row["fraud_indicators"], f"Fraud mismatch for {c['claim_id']}"

        if row["decision"] == "REFER_SIU":
            assert should_refer_siu(ind)
        elif row["primary_clause"] == "GEN-1.1":
            assert not is_within_policy_period(c, p)
        elif row["decision"] == "NEEDS_INFO":
            assert find_missing_documents(c) == row["missing_documents"]
        elif row["decision"] == "COVERED":
            payout, _, _ = calculate_settlement(c, p)
            assert payout == row["payout_amount"], f"Payout mismatch for {c['claim_id']}"
