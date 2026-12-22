"""Hybrid retrieval (BM25 + Dense + RRF fusion + Query Rewriting + Reranking)."""
from __future__ import annotations

import os
from functools import lru_cache

from backend.app.contracts import ClauseHit
from backend.app.rag.ingestion.parser import PolicyClause, parse_policy_wordings
from backend.app.rag.retrieval.bm25 import BM25Retriever, tokenize
from backend.app.rag.retrieval.dense import DenseRetriever

# Domain synonym expansion for deterministic query rewriting (retains original query)
QUERY_SYNONYMS: dict[str, str] = {
    "beers": "alcohol drink driving",
    "drunk": "alcohol drugs",
    "alcohol": "alcohol drugs",
    "learner": "unlicensed driver learner licence",
    "nephew": "unlicensed driver",
    "uber": "commercial use hire reward ride-hailing",
    "delivery": "commercial use delivery",
    "dripping": "gradual seepage leakage",
    "months": "gradual seepage unoccupied",
    "abroad": "unoccupied days",
    "locked": "unoccupied days",
    "paragliding": "hazardous activities",
    "scuba": "hazardous activities",
    "asthma": "pre-existing conditions",
    "diagnosed": "pre-existing conditions",
}


def rewrite_query(query: str) -> str:
    """Expand query with insurance-domain synonyms while preserving original terms."""
    tokens = set(tokenize(query))
    expansions = [syn for key, syn in QUERY_SYNONYMS.items() if key in tokens]
    if not expansions:
        return query
    return f"{query} {' '.join(expansions)}"


@lru_cache(maxsize=4)
def _get_indexes(data_dir: str) -> tuple[list[PolicyClause], BM25Retriever, DenseRetriever]:
    clauses = parse_policy_wordings(data_dir)
    return clauses, BM25Retriever(clauses), DenseRetriever(clauses)


def search_clauses(
    query: str,
    product: str | None = None,
    k: int = 5,
    data_dir: str | None = None,
) -> list[ClauseHit]:
    """
    Hybrid search over policy wordings using RRF (BM25 + Dense) + term-overlap reranking.
    """
    resolved_dir = str(data_dir or os.getenv("DATA_DIR", "./data"))
    _, bm25, dense = _get_indexes(resolved_dir)

    expanded_query = rewrite_query(query)
    bm25_ranked = bm25.score_all(expanded_query, product=product)
    dense_ranked = dense.score_all(expanded_query, product=product)

    rrf_k = 60.0
    fused_scores: dict[str, float] = {}
    clause_map: dict[str, PolicyClause] = {}

    for rank, (clause, _) in enumerate(bm25_ranked, start=1):
        clause_map[clause.clause_id] = clause
        fused_scores[clause.clause_id] = fused_scores.get(clause.clause_id, 0.0) + 1.0 / (rrf_k + rank)

    for rank, (clause, _) in enumerate(dense_ranked, start=1):
        clause_map[clause.clause_id] = clause
        fused_scores[clause.clause_id] = fused_scores.get(clause.clause_id, 0.0) + 1.0 / (rrf_k + rank)

    # Lightweight reranker: boost exact title/clause-id token overlap
    q_tokens = set(tokenize(expanded_query))
    reranked: list[tuple[PolicyClause, float]] = []
    for cid, base_score in fused_scores.items():
        clause = clause_map[cid]
        title_tokens = set(tokenize(f"{clause.clause_id} {clause.title}"))
        overlap_boost = 0.005 * len(q_tokens & title_tokens)
        reranked.append((clause, round(base_score + overlap_boost, 6)))

    reranked.sort(key=lambda item: item[1], reverse=True)
    return [
        ClauseHit(
            clause_id=c.clause_id,
            title=c.title,
            text=c.text,
            score=score,
            source=c.source,
        )
        for c, score in reranked[:k]
    ]
