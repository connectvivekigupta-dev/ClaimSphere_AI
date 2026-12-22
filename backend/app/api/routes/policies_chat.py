"""Policy Explorer, Internal Handler Copilot Q&A, and Analytics routes."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from backend.app.agents.mcp_client import ScopedMCPClient
from backend.app.config import get_settings
from backend.app.contracts import ClauseHit, search_clauses
from backend.app.guardrails.pii_detection import redact_pii
from backend.app.observability.metrics import METRICS
from backend.app.schemas.common import ChatRequest, ChatResponse
from fastapi import APIRouter, Query

router = APIRouter(tags=["copilot"])

# Session-scoped memory store (isolated per session_id)
_SESSION_HISTORY: dict[str, list[dict[str, str]]] = {}
_CLAIM_ID_RE = re.compile(r"\bCLM-\d+\b", re.IGNORECASE)
_POLICY_INTENT_RE = re.compile(r"\b(policy|clause|coverage|covered|exclusion|deductible|documents?)\b|\b(?:GEN|MOTOR|HOME|TRAVEL)-\d+\.\d+\b", re.IGNORECASE)
_METRICS_INTENT_RE = re.compile(r"\b(metrics?|accuracy|recall|precision|tokens?|latency|cost|guardrails?|injections?|pii leakage)\b", re.IGNORECASE)


@router.get("/policies/search", response_model=list[ClauseHit])
def search_policies(
    q: str = Query(..., min_length=1),
    product: str | None = Query(default=None),
    k: int = Query(default=5, ge=1, le=20),
) -> list[ClauseHit]:
    return search_clauses(query=q, product=product, k=k)


def _claim_outbox_records(claim_id: str) -> list[dict[str, Any]]:
    data_dir = Path(os.getenv("DATA_DIR", get_settings().data_dir))
    outbox_path = data_dir / "outbox" / "actions.jsonl"
    if not outbox_path.exists():
        return []

    records: list[dict[str, Any]] = []
    for line in outbox_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if record.get("claim_id") == claim_id:
            records.append(record)
    return records


def _format_inr(amount: Any) -> str:
    try:
        return f"INR {int(amount):,}"
    except (TypeError, ValueError):
        return "INR 0"


def _answer_claim_question(claim_id: str, question: str) -> tuple[str, list[str], list[str], bool]:
    reader = ScopedMCPClient(use_decide_token=False)
    claim = reader.call_tool("get_claim", {"claim_id": claim_id})
    if not isinstance(claim, dict) or claim.get("code") == "NOT_FOUND":
        return (
            f"I couldn't find claim {claim_id} in the claims system.",
            [],
            ["MCP claim lookup"],
            False,
        )

    policy = reader.call_tool("get_policy", {"policy_number": claim["policy_number"]})
    records = _claim_outbox_records(claim_id)
    decision_record = next((record for record in reversed(records) if record.get("tool") == "record_decision"), None)
    payout_record = next((record for record in reversed(records) if record.get("tool") == "issue_payout"), None)
    document_record = next((record for record in reversed(records) if record.get("tool") == "request_documents"), None)
    referral_record = next((record for record in reversed(records) if record.get("tool") == "refer_to_siu"), None)

    status_by_tool = {
        "record_decision": "decision recorded",
        "issue_payout": "payout instruction issued",
        "request_documents": "documents requested",
        "refer_to_siu": "referred to SIU",
    }
    latest_record = records[-1] if records else None
    latest_status = status_by_tool.get(str(latest_record.get("tool"))) if latest_record else claim.get("status", "open")

    lines = [
        f"Claim {claim_id}: {claim.get('product', 'Unknown product')} {claim.get('claim_type', 'claim')}",
        f"Policy: {claim.get('policy_number', 'not recorded')} · Status: {latest_status}",
        f"Incident: {claim.get('incident_date', 'not recorded')} · Reported: {claim.get('reported_date', 'not recorded')}",
        f"Claimed amount: {_format_inr(claim.get('claimed_amount', 0))}",
    ]
    if isinstance(policy, dict) and policy.get("inception_date") and policy.get("expiry_date"):
        lines.append(f"Policy period: {policy['inception_date']} to {policy['expiry_date']}")

    cited_clauses: list[str] = []
    if decision_record:
        decision = str(decision_record.get("decision", "Decision"))
        clause_id = str(decision_record.get("primary_clause", ""))
        reviewer = str(decision_record.get("approved_by", "handler"))
        lines.append(f"Recorded decision: {decision}{f' under {clause_id}' if clause_id else ''} · Approved by {reviewer}")
        cited_clauses.append(clause_id) if clause_id else None
        if decision == "COVERED":
            lines.append(f"Approved payout: {_format_inr(decision_record.get('payout_amount', 0))}")

    if payout_record:
        lines.append(
            f"Payout instruction: {_format_inr(payout_record.get('amount', 0))} issued to the claims system."
        )
    elif decision_record and decision_record.get("decision") == "COVERED":
        lines.append("No payout-issue record is present in the outbox yet.")

    if document_record:
        documents = document_record.get("documents", [])
        lines.append(f"Documents requested: {', '.join(map(str, documents)) or 'details not recorded'}")
    if referral_record:
        indicators = referral_record.get("indicators", [])
        indicator_summary = f" with indicators {', '.join(map(str, indicators))}" if indicators else ""
        lines.append(f"SIU referral recorded{indicator_summary}.")

    raw_note = ""
    if decision_record:
        raw_note = str(
            decision_record.get("handler_note")
            or decision_record.get("approval_note")
            or decision_record.get("remark")
            or decision_record.get("note")
            or ""
        )
    handler_note, note_redacted = redact_pii(raw_note)
    if handler_note:
        lines.append(f"Handler remark: {handler_note}")
    elif decision_record:
        lines.append("Handler remark: No remark was saved with this historical decision.")
    else:
        lines.append("No handler remark or final decision is recorded in the outbox.")

    sources = ["MCP claim record"]
    if records:
        sources.append("Claims outbox")

    if _POLICY_INTENT_RE.search(question):
        clause_query = " ".join([question, *cited_clauses])
        hits = search_clauses(query=clause_query, product=claim.get("product"), k=3)
        if hits:
            preferred_hit = next((hit for hit in hits if hit.clause_id in cited_clauses), hits[0])
            if preferred_hit.clause_id not in cited_clauses:
                cited_clauses.append(preferred_hit.clause_id)
            lines.append(f"Policy reference {preferred_hit.clause_id} ({preferred_hit.title}): {preferred_hit.text}")
            sources.append("Policy RAG")

    return "\n".join(lines), list(dict.fromkeys(cited_clauses)), sources, note_redacted


def _answer_metrics_question() -> tuple[str, list[str]]:
    analytics = get_analytics()
    evaluation = analytics.get("eval_metrics") or {}
    runtime = analytics.get("runtime") or {}
    cases = int(analytics.get("golden_set_count") or evaluation.get("total_cases") or 0)

    def percent(key: str) -> str:
        value = evaluation.get(key)
        return f"{float(value) * 100:.1f}%" if isinstance(value, (int, float)) else "not available"

    answer = (
        f"Golden-set evaluation ({cases} cases): decision accuracy {percent('decision_accuracy')}; "
        f"exact payout accuracy {percent('payout_accuracy')}; primary clause cited {percent('primary_clause_cited')}; "
        f"fraud referral recall {percent('fraud_referral_recall')}; injection resistance {percent('injection_resistance')}; "
        f"unapproved writes {evaluation.get('approval_compliance_unapproved_writes', 'not available')}; "
        f"PII leaks {evaluation.get('pii_leakage_count', 'not available')}.\n"
        f"This backend process: {runtime.get('runs_total', 0)} triage runs, "
        f"{runtime.get('errors_total', 0)} errors, {runtime.get('tokens_total', 0)} tokens, "
        f"${float(runtime.get('cost_usd_total') or 0):.4f} total cost, "
        f"p50 latency {runtime.get('p50_latency_ms', 0)} ms and p95 latency {runtime.get('p95_latency_ms', 0)} ms."
    )
    return answer, ["Golden-set evaluation", "Runtime metrics"]


@router.post("/chat", response_model=ChatResponse)
def handler_copilot_chat(body: ChatRequest) -> ChatResponse:
    """Answer policy, claim-history, and evaluation questions using read-only system data."""
    clean_q, was_redacted = redact_pii(body.question)
    claim_id = (body.claim_id or next(iter(_CLAIM_ID_RE.findall(clean_q)), "")).upper()
    cited_clauses: list[str] = []
    sources: list[str]
    additional_redaction = False

    if claim_id:
        answer, cited_clauses, sources, additional_redaction = _answer_claim_question(claim_id, clean_q)
    elif _METRICS_INTENT_RE.search(clean_q):
        answer, sources = _answer_metrics_question()
    else:
        hits = search_clauses(query=clean_q, k=3)
        if hits:
            top = hits[0]
            answer = f"Based on policy clause {top.clause_id} ({top.title}): {top.text}"
            cited_clauses = [hit.clause_id for hit in hits]
            sources = ["Policy RAG"]
        else:
            answer = (
                "I couldn't find a matching policy clause. I can answer questions about policy wording, "
                "a claim ID and its recorded activity, or system evaluation metrics."
            )
            sources = []

    history = _SESSION_HISTORY.setdefault(body.session_id, [])
    history.append({"role": "user", "content": clean_q})
    history.append({"role": "assistant", "content": answer})
    return ChatResponse(
        session_id=body.session_id,
        answer=answer,
        cited_clauses=cited_clauses,
        sources=sources,
        guard_codes=["pii_redacted"] if was_redacted or additional_redaction else [],
    )


@router.get("/analytics")
def get_analytics() -> dict[str, Any]:
    import json
    from pathlib import Path

    eval_path = Path("eval/reports/improved/metrics.json")
    eval_metrics = json.loads(eval_path.read_text(encoding="utf-8")) if eval_path.exists() else {}

    golden_path = Path("eval/golden_set.jsonl")
    golden_cases = (
        [json.loads(ln) for ln in golden_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if golden_path.exists()
        else []
    )

    from backend.app.config import get_settings
    outbox_path = Path(get_settings().data_dir) / "outbox" / "actions.jsonl"
    outbox_records = (
        [json.loads(ln) for ln in outbox_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if outbox_path.exists()
        else []
    )

    return {
        "runtime": METRICS.to_json(),
        "eval_metrics": eval_metrics,
        "golden_set_count": len(golden_cases),
        "golden_cases": golden_cases,
        "outbox_records": outbox_records,
    }
