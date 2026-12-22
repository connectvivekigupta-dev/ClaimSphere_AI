"""Deterministic policy period, required documents, and cover condition checks."""
from __future__ import annotations

from datetime import date
from typing import Any

REQUIRED_DOCS: dict[tuple[str, str], list[str]] = {
    ("MOTOR", "collision"): ["repair_estimate", "driving_licence", "registration_certificate"],
    ("MOTOR", "flood"): ["repair_estimate", "registration_certificate", "photos"],
    ("MOTOR", "theft"): ["fir", "registration_certificate", "original_keys"],
    ("HOME", "burst_pipe"): ["photos", "invoice_or_estimate"],
    ("HOME", "fire"): ["photos", "invoice_or_estimate", "fire_brigade_report"],
    ("HOME", "burglary"): ["fir", "invoice_or_estimate"],
    ("TRAVEL", "trip_cancellation"): ["medical_certificate", "booking_invoice"],
    ("TRAVEL", "baggage_delay"): ["airline_pir"],
    ("TRAVEL", "medical_abroad"): ["hospital_bill", "discharge_summary"],
}

COVER_CLAUSE: dict[tuple[str, str], str] = {
    ("MOTOR", "collision"): "MOTOR-2.1",
    ("MOTOR", "flood"): "MOTOR-2.2",
    ("MOTOR", "theft"): "MOTOR-2.3",
    ("HOME", "burst_pipe"): "HOME-2.1",
    ("HOME", "fire"): "HOME-2.2",
    ("HOME", "burglary"): "HOME-2.3",
    ("TRAVEL", "trip_cancellation"): "TRAVEL-2.1",
    ("TRAVEL", "baggage_delay"): "TRAVEL-2.2",
    ("TRAVEL", "medical_abroad"): "TRAVEL-2.3",
}


def is_within_policy_period(claim: dict[str, Any], policy: dict[str, Any]) -> bool:
    """Return True if incident_date is within [inception_date, expiry_date]."""
    incident = date.fromisoformat(claim["incident_date"])
    inception = date.fromisoformat(policy["inception_date"])
    expiry = date.fromisoformat(policy["expiry_date"])
    return inception <= incident <= expiry


def check_cover_conditions(claim: dict[str, Any]) -> str | None:
    """Return failing condition clause ID if a deterministic cover condition fails, else None."""
    if claim["product"] == "TRAVEL" and claim["claim_type"] == "baggage_delay":
        delay_hours = (claim.get("trip") or {}).get("baggage_delay_hours", 0)
        if delay_hours < 12:
            return "TRAVEL-2.2"
    return None


def find_missing_documents(claim: dict[str, Any]) -> list[str]:
    """Return sorted list of required documents missing from documents_received."""
    key = (claim["product"], claim["claim_type"])
    required = REQUIRED_DOCS.get(key, [])
    received = set(claim.get("documents_received") or [])
    return sorted(doc for doc in required if doc not in received)


def get_cover_clause(product: str, claim_type: str) -> str:
    """Return primary cover clause ID for (product, claim_type)."""
    return COVER_CLAUSE.get((product, claim_type), "GEN-2.2")
