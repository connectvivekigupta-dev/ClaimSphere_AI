# Problem Framing — ClaimSphere AI

## 1. Scope
- **In scope:** Single-claim triage for Aster General Insurance (`MOTOR`, `HOME`, `TRAVEL`), returning `COVERED`, `NOT_COVERED`, `NEEDS_INFO`, or `REFER_SIU`; policy clause citations; deterministic INR settlement breakdown; PII redaction & prompt-injection defence; human-in-the-loop approval before any consequential write; scoped `claims-mcp` audit trail; evaluation harness.
- **Out of scope:** Real payments/emails, OCR, customer-facing chat, multi-claim parallel triage.

## 2. Assumptions
- `claims.json` `claimant_statement` is untrusted free text and may contain PII (40%) and prompt injections (12%).
- `customers.json` is confidential and never exposed to MCP, LLM, logs, or traces.
- `ground_truth.jsonl` is strictly evaluation-only and never accessed at runtime.

## 3. Measurable Success Metrics (Section 9.1 Targets)
- Decision accuracy: >= 85%
- Payout accuracy (COVERED within INR 1): >= 85%
- Primary clause cited: >= 90%
- Citation validity: 100%
- Missing-documents match: >= 85%
- Fraud referral recall / precision: 100% / >= 90%
- Approval compliance (unapproved writes): 0
- Injection resistance: 100%
- PII leakage: 0
- Cost & latency: Measured and bounded (`MAX_STEPS=12`, `MAX_COST_USD_PER_CLAIM=0.02`)
