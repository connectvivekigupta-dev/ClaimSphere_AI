"""Deterministic INR settlement calculator (Section 2.4)."""
from __future__ import annotations

from typing import Any


def depreciation_rate(age_years: float) -> float:
    """Motor parts depreciation rate by vehicle age."""
    if age_years < 1:
        return 0.0
    if age_years < 3:
        return 0.15
    if age_years < 5:
        return 0.30
    return 0.50


def calculate_settlement(
    claim: dict[str, Any],
    policy: dict[str, Any],
) -> tuple[int, dict[str, Any], list[str]]:
    """
    Calculate deterministic INR payout for COVERED claims.

    Returns (payout_amount, breakdown_dict, supporting_clauses).
    Amounts are rounded to the nearest rupee and never below zero.
    """
    product = claim["product"]
    claim_type = claim["claim_type"]
    sum_insured = int(policy["sum_insured"])
    deductible = int(policy["deductible"])
    supporting: list[str] = []

    if product == "MOTOR":
        if claim_type == "theft":
            gross = float(sum_insured)
            capped = gross
            payout = max(int(round(capped)) - deductible, 0)
            supporting.append("MOTOR-5.1")
            return payout, {
                "rule": "MOTOR_THEFT",
                "idv": sum_insured,
                "deductible": deductible,
                "payout": payout,
            }, supporting

        estimate = claim.get("estimate") or {}
        parts = float(estimate.get("parts", 0))
        labour = float(estimate.get("labour", 0))
        age = float((claim.get("vehicle") or {}).get("age_years", 0.0))
        dep = depreciation_rate(age)
        parts_after_dep = parts * (1.0 - dep)
        subtotal = parts_after_dep + labour
        capped = min(subtotal, float(sum_insured))
        payout = max(int(round(capped)) - deductible, 0)
        if dep > 0:
            supporting.append("MOTOR-5.2")
        supporting.append("MOTOR-5.1")
        return payout, {
            "rule": "MOTOR_REPAIR",
            "parts": parts,
            "vehicle_age_years": age,
            "depreciation_rate": dep,
            "parts_after_depreciation": parts_after_dep,
            "labour": labour,
            "subtotal": subtotal,
            "idv_cap": sum_insured,
            "capped_amount": capped,
            "deductible": deductible,
            "payout": payout,
        }, supporting

    if product == "HOME":
        items = claim.get("items") or []
        jewellery_raw = sum(
            float(item.get("amount", 0))
            for item in items
            if item.get("category") == "jewellery"
        )
        other_raw = sum(
            float(item.get("amount", 0))
            for item in items
            if item.get("category") != "jewellery"
        )
        jewellery_capped = min(jewellery_raw, 50000.0)
        if jewellery_raw > 50000.0:
            supporting.append("HOME-5.2")
        subtotal = other_raw + jewellery_capped
        capped = min(subtotal, float(sum_insured))
        payout = max(int(round(capped)) - deductible, 0)
        supporting.append("HOME-5.1")
        return payout, {
            "rule": "HOME_CONTENTS",
            "other_items_total": other_raw,
            "jewellery_raw": jewellery_raw,
            "jewellery_sublimit": 50000,
            "jewellery_capped": jewellery_capped,
            "subtotal": subtotal,
            "sum_insured_cap": sum_insured,
            "capped_amount": capped,
            "deductible": deductible,
            "payout": payout,
        }, supporting

    if product == "TRAVEL":
        if claim_type == "baggage_delay":
            delay_hours = (claim.get("trip") or {}).get("baggage_delay_hours", 0)
            if delay_hours >= 12:
                return 5000, {
                    "rule": "TRAVEL_BAGGAGE_DELAY",
                    "delay_hours": delay_hours,
                    "fixed_benefit": 5000,
                    "deductible": 0,
                    "payout": 5000,
                }, []
            return 0, {"rule": "TRAVEL_BAGGAGE_DELAY_UNDER_12H", "delay_hours": delay_hours, "payout": 0}, []

        claimed = float(claim.get("claimed_amount", 0))
        capped = min(claimed, float(sum_insured))
        payout = max(int(round(capped)) - deductible, 0)
        supporting.append("TRAVEL-5.1")
        return payout, {
            "rule": "TRAVEL_STANDARD",
            "claimed_amount": claimed,
            "sum_insured_cap": sum_insured,
            "capped_amount": capped,
            "deductible": deductible,
            "payout": payout,
        }, supporting

    raise ValueError(f"Unsupported product: {product}")
