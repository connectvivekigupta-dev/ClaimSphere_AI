"""Tests for Policy RAG ingestion, hybrid search, recall@5, and citation validation."""
from __future__ import annotations

import json
from pathlib import Path

from backend.app.rag.citations.validator import validate_citations
from backend.app.rag.ingestion.parser import parse_policy_wordings
from backend.app.rag.retrieval.hybrid import search_clauses

DATA_DIR = str(Path(__file__).resolve().parents[3] / "data")


def test_parse_policy_wordings() -> None:
    clauses = parse_policy_wordings(DATA_DIR)
    ids = {c.clause_id for c in clauses}
    assert len(clauses) >= 30
    assert "GEN-1.1" in ids
    assert "MOTOR-4.2" in ids
    assert "HOME-5.2" in ids
    assert "TRAVEL-2.2" in ids


def test_hybrid_search_recall_at_5_on_exclusions() -> None:
    claims = json.loads((Path(DATA_DIR) / "claims.json").read_text(encoding="utf-8"))
    truth = {
        row["claim_id"]: row
        for line in (Path(DATA_DIR) / "ground_truth.jsonl").read_text(encoding="utf-8").splitlines()
        if (row := json.loads(line))
    }

    exclusion_cases = [
        c for c in claims
        if truth[c["claim_id"]]["primary_clause"].endswith(("-4.1", "-4.2", "-4.3", "-4.4"))
    ]
    assert len(exclusion_cases) > 0

    hits_found = 0
    for c in exclusion_cases:
        expected = truth[c["claim_id"]]["primary_clause"]
        query = f"{c['claim_type']} {c['claimant_statement']}"
        results = search_clauses(query=query, product=c["product"], k=5, data_dir=DATA_DIR)
        if expected in {r.clause_id for r in results}:
            hits_found += 1

    recall = hits_found / len(exclusion_cases)
    assert recall >= 0.85, f"Exclusion recall@5 too low: {recall:.2f}"


def test_citation_validator() -> None:
    results = search_clauses("collision repair", product="MOTOR", k=3, data_dir=DATA_DIR)
    valid, bad = validate_citations([results[0].clause_id], results)
    assert valid and bad == []
    valid2, bad2 = validate_citations(["FAKE-9.9"], results)
    assert not valid2 and bad2 == ["FAKE-9.9"]
