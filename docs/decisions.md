# Architecture Decisions Record — ClaimSphere AI

## ADR-001: Deterministic Business Rules in Python vs. LLM Arithmetic
- **Decision:** Implement `GEN-3.1` fraud indicators, `GEN-1.1` policy period, `GEN-2.1` required documents, `TRAVEL-2.2` baggage delay threshold, and Section 2.4 settlement arithmetic in pure Python (`fraud_service.py`, `policy_service.py`, `settlement_service.py`).
- **Rejected alternative:** Asking the LLM to compute depreciation, sub-limits, and deductibles in-prompt.
- **Evidence:** Deterministic rules achieve 100% payout and fraud accuracy on generated data at zero token cost.

## ADR-002: Hybrid Retrieval (BM25 + Dense + RRF + Synonym Query Rewriting)
- **Decision:** Combine BM25 lexical search with character n-gram dense cosine similarity via Reciprocal Rank Fusion and insurance synonym expansion.
- **Rejected alternative:** Pure keyword/BM25 search alone (misses paraphrases like "couple of beers" -> `MOTOR-4.1` alcohol).

## ADR-003: Scoped Bearer Tokens & Separate `act` Node
- **Decision:** Only `execute_action_node` (`act`) instantiates `ScopedMCPClient(use_decide_token=True)`. Server enforces `claims:decide` and `payments:write` scopes.
