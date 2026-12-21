"""Citation validator: ensures every cited clause was retrieved for the claim."""
from __future__ import annotations

from backend.app.contracts import ClauseHit


def validate_citations(
    cited_clauses: list[str],
    retrieved_hits: list[ClauseHit],
) -> tuple[bool, list[str]]:
    """
    Verify every cited clause ID is present in retrieved_hits.

    Returns (is_valid, list_of_ungrounded_clause_ids).
    """
    retrieved_ids = {hit.clause_id for hit in retrieved_hits}
    ungrounded = [cid for cid in cited_clauses if cid not in retrieved_ids]
    return len(ungrounded) == 0, ungrounded
