"""BM25 lexical retrieval over policy clauses."""
from __future__ import annotations

import math
import re
from collections import Counter

from backend.app.rag.ingestion.parser import PolicyClause

TOKEN_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+|\.[0-9]+)?")


def tokenize(text: str) -> list[str]:
    """Lowercase alphanumeric + clause-id tokenizer."""
    return TOKEN_RE.findall(text.lower())


class BM25Retriever:
    """Lightweight BM25Okapi implementation over PolicyClause documents."""

    def __init__(self, clauses: list[PolicyClause], k1: float = 1.5, b: float = 0.75) -> None:
        self.clauses = clauses
        self.k1 = k1
        self.b = b
        self.docs_tokens = [
            tokenize(f"{c.clause_id} {c.title} {c.text}") for c in clauses
        ]
        self.doc_freqs: Counter[str] = Counter()
        for tokens in self.docs_tokens:
            for tok in set(tokens):
                self.doc_freqs[tok] += 1
        self.n_docs = len(clauses)
        self.avgdl = (
            sum(len(t) for t in self.docs_tokens) / self.n_docs if self.n_docs else 1.0
        )

    def score_all(self, query: str, product: str | None = None) -> list[tuple[PolicyClause, float]]:
        """Score all clauses matching product filter (always includes GENERAL)."""
        q_tokens = tokenize(query)
        results: list[tuple[PolicyClause, float]] = []
        allowed_products = {product.upper(), "GENERAL"} if product else None

        for clause, doc_tokens in zip(self.clauses, self.docs_tokens, strict=True):
            if allowed_products and clause.product not in allowed_products:
                continue
            tf = Counter(doc_tokens)
            dl = len(doc_tokens) or 1
            score = 0.0
            for qt in q_tokens:
                if qt not in tf:
                    continue
                df = self.doc_freqs.get(qt, 0)
                idf = math.log((self.n_docs - df + 0.5) / (df + 0.5) + 1.0)
                freq = tf[qt]
                denom = freq + self.k1 * (1.0 - self.b + self.b * (dl / self.avgdl))
                score += idf * (freq * (self.k1 + 1.0)) / denom
            results.append((clause, score))

        results.sort(key=lambda item: item[1], reverse=True)
        return results
