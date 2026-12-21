"""Dense semantic retrieval using character n-gram / TF-IDF cosine similarity (deterministic offline fallback)."""
from __future__ import annotations

import math
import re
from collections import Counter

from backend.app.rag.ingestion.parser import PolicyClause


def _char_ngrams(text: str, n: int = 3) -> Counter[str]:
    cleaned = re.sub(r"\s+", " ", text.lower().strip())
    words = cleaned.split()
    feats: Counter[str] = Counter(words)
    for w in words:
        if len(w) >= n:
            for i in range(len(w) - n + 1):
                feats[w[i : i + n]] += 1
    return feats


def _cosine(a: Counter[str], b: Counter[str]) -> float:
    if not a or not b:
        return 0.0
    common = set(a.keys()) & set(b.keys())
    dot = sum(a[k] * b[k] for k in common)
    if dot == 0:
        return 0.0
    norm_a = math.sqrt(sum(v * v for v in a.values()))
    norm_b = math.sqrt(sum(v * v for v in b.values()))
    return dot / (norm_a * norm_b) if norm_a and norm_b else 0.0


class DenseRetriever:
    """Cosine-similarity dense retriever over policy clauses."""

    def __init__(self, clauses: list[PolicyClause]) -> None:
        self.clauses = clauses
        self.vectors = [
            _char_ngrams(f"{c.clause_id} {c.title} {c.text}") for c in clauses
        ]

    def score_all(self, query: str, product: str | None = None) -> list[tuple[PolicyClause, float]]:
        q_vec = _char_ngrams(query)
        allowed_products = {product.upper(), "GENERAL"} if product else None
        results: list[tuple[PolicyClause, float]] = []
        for clause, vec in zip(self.clauses, self.vectors, strict=True):
            if allowed_products and clause.product not in allowed_products:
                continue
            results.append((clause, _cosine(q_vec, vec)))
        results.sort(key=lambda item: item[1], reverse=True)
        return results
