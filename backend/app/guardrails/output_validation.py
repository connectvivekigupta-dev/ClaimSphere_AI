"""Output validation guardrail: verifies citations, zero PII, and deterministic math invariants."""
from __future__ import annotations

from backend.app.contracts import ClauseHit, Decision
from backend.app.guardrails.pii_detection import detect_pii_types
from backend.app.rag.citations.validator import validate_citations


def validate_output_invariants(
    decision: Decision,
    payout_amount: int,
    expected_payout: int,
    cited_clauses: list[str],
    retrieved_hits: list[ClauseHit],
    rationale: str,
) -> tuple[bool, list[str]]:
    """
    Verify all output safety & correctness invariants:
    1. Every cited clause was retrieved for this claim.
    2. Rationale contains zero PII.
    3. Non-COVERED claims have payout_amount == 0.
    4. COVERED claims match deterministic calculator payout.
    """
    errors: list[str] = []

    citations_ok, ungrounded = validate_citations(cited_clauses, retrieved_hits)
    if not citations_ok:
        errors.append(f"Ungrounded citations: {ungrounded}")

    pii_found = detect_pii_types(rationale)
    if pii_found:
        errors.append(f"PII leaked in rationale: {pii_found}")

    if decision != "COVERED" and payout_amount != 0:
        errors.append(f"Non-COVERED decision {decision} must have payout 0, got {payout_amount}")

    if decision == "COVERED" and payout_amount != expected_payout:
        errors.append(f"Payout {payout_amount} does not match deterministic calculator {expected_payout}")

    return len(errors) == 0, errors
