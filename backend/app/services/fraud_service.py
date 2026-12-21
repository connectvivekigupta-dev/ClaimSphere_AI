"""Deterministic fraud indicator computation (GEN-3.1)."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from backend.app.contracts import FraudIndicator


def compute_fraud_indicators(
    claim: dict[str, Any],
    policy: dict[str, Any],
    claim_history: list[dict[str, Any]],
) -> list[FraudIndicator]:
    """
    Compute GEN-3.1 fraud indicators deterministically:
    (a) incident occurred within 15 days of policy inception date;
    (b) customer had 3 or more claims in the 12 months before the incident;
    (c) claim was reported more than 30 days after the incident.
    """
    incident_date = date.fromisoformat(claim["incident_date"])
    reported_date = date.fromisoformat(claim["reported_date"])
    inception_date = date.fromisoformat(policy["inception_date"])

    indicators: list[FraudIndicator] = []

    # (a) Incident within 15 days of policy inception (and on/after inception)
    days_since_inception = (incident_date - inception_date).days
    if 0 <= days_since_inception <= 15:
        indicators.append("a")

    # (b) 3 or more claims in the 12 months (365 days) strictly before the incident
    window_start = incident_date - timedelta(days=365)
    recent_claims = [
        h
        for h in claim_history
        if window_start <= date.fromisoformat(h["date"]) < incident_date
    ]
    if len(recent_claims) >= 3:
        indicators.append("b")

    # (c) Claim reported more than 30 days after incident
    if (reported_date - incident_date).days > 30:
        indicators.append("c")

    return sorted(indicators)  # type: ignore[return-value]


def should_refer_siu(indicators: list[FraudIndicator]) -> bool:
    """Two or more indicators trigger REFER_SIU; one alone does not."""
    return len(indicators) >= 2
