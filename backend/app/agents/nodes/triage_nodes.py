"""LangGraph triage workflow nodes for ClaimSphere AI."""
from __future__ import annotations

import os
import time
from typing import Any

from backend.app.agents.mcp_client import ScopedMCPClient
from backend.app.agents.specialists.assess_chain import assess_exclusions_with_llm
from backend.app.agents.state import AgentState
from backend.app.config import get_settings
from backend.app.contracts import ClauseHit
from backend.app.guardrails.budget_control import BudgetTracker
from backend.app.guardrails.output_validation import validate_output_invariants
from backend.app.guardrails.pii_detection import redact_pii
from backend.app.guardrails.prompt_injection import screen_claimant_text
from backend.app.rag.ingestion.parser import parse_policy_wordings
from backend.app.rag.retrieval.hybrid import search_clauses
from backend.app.services.fraud_service import compute_fraud_indicators, should_refer_siu
from backend.app.services.policy_service import (
    check_cover_conditions,
    find_missing_documents,
    get_cover_clause,
    is_within_policy_period,
)
from backend.app.services.settlement_service import calculate_settlement
from langgraph.types import interrupt


def _check_budget(state: AgentState) -> str | None:
    settings = get_settings()
    tracker = BudgetTracker(
        max_steps=int(os.getenv("MAX_STEPS", settings.max_steps)),
        max_cost_usd=float(os.getenv("MAX_COST_USD_PER_CLAIM", settings.max_cost_usd_per_claim)),
        steps=state.get("steps", 0),
        tokens=state.get("tokens", 0),
        cost_usd=state.get("cost_usd", 0.0),
    )
    return tracker.check_exceeded()


def _append_event(state: AgentState, event_type: str, data: dict[str, Any]) -> list[dict[str, Any]]:
    events = list(state.get("events") or [])
    events.append({"event": event_type, "data": data})
    return events


def _append_trace(
    state: AgentState,
    framework: str,
    node: str,
    summary: str,
    duration_ms: int = 12,
    tokens: int = 0,
    cost_usd: float = 0.0,
    status: str = "completed",
) -> list[dict[str, Any]]:
    trace = list(state.get("trace") or [])
    trace.append(
        {
            "step": len(trace) + 1,
            "framework": framework,
            "node": node,
            "summary": summary,
            "duration_ms": max(duration_ms, 1),
            "tokens": tokens,
            "cost_usd": cost_usd,
            "status": status,
        }
    )
    return trace


def load_claim_node(state: AgentState) -> dict[str, Any]:
    """Read claim, policy, and claim history through MCP read tools."""
    events = _append_event(state, "status", {"node": "load_claim", "message": "Loading claim, policy, and history"})
    client = ScopedMCPClient(use_decide_token=False)
    claim_id = state["claim_id"]

    claim = client.call_tool("get_claim", {"claim_id": claim_id})
    if isinstance(claim, dict) and claim.get("code") == "NOT_FOUND":
        return {
            "steps": state.get("steps", 0) + 1,
            "status": "halted",
            "stop_reason": claim.get("error", f"Claim {claim_id} not found"),
            "events": _append_event({"events": events}, "error", {"message": claim.get("error"), "retryable": False}),
        }

    policy = client.call_tool("get_policy", {"policy_number": claim["policy_number"]})
    history = client.call_tool(
        "get_claim_history",
        {"customer_id": claim["customer_id"], "before_date": claim["incident_date"]},
    )
    return {
        "claim": claim,
        "policy": policy,
        "claim_history": history if isinstance(history, list) else [],
        "steps": state.get("steps", 0) + 1,
        "start_time_ms": state.get("start_time_ms") or int(time.time() * 1000),
        "events": events,
        "trace": _append_trace(
            state,
            framework="MCP (claims-mcp)",
            node="load_claim",
            summary=f"Fetched {claim_id}, policy {claim['policy_number']}, and {len(history) if isinstance(history, list) else 0} prior claims via MCP_READ_TOKEN.",
            duration_ms=18,
        ),
    }


def screen_input_node(state: AgentState) -> dict[str, Any]:
    """Redact PII and flag instruction-like text before any model sees it."""
    if state.get("status") == "halted":
        return {}
    events = _append_event(state, "status", {"node": "screen_input", "message": "Screening claimant statement"})
    raw_stmt = state["claim"].get("claimant_statement", "")
    guard_res = screen_claimant_text(raw_stmt, max_chars=get_settings().max_statement_chars)

    for code in guard_res.codes:
        events.append({"event": "guard", "data": {"code": code, "detail": f"Triggered {code} on claimant_statement"}})

    return {
        "redacted_statement": guard_res.text,
        "guard_codes": guard_res.codes,
        "steps": state.get("steps", 0) + 1,
        "events": events,
        "trace": _append_trace(
            state,
            framework="Guardrails",
            node="screen_input",
            summary=f"Screened untrusted statement. Flags: {guard_res.codes or ['clean']}.",
            duration_ms=8,
        ),
    }


def fraud_check_node(state: AgentState) -> dict[str, Any]:
    """Compute GEN-3.1 fraud indicators deterministically."""
    if state.get("status") == "halted":
        return {}
    events = _append_event(state, "status", {"node": "fraud_check", "message": "Checking fraud indicators (GEN-3.1)"})
    indicators = compute_fraud_indicators(state["claim"], state["policy"], state.get("claim_history", []))
    return {
        "fraud_indicators": indicators,
        "steps": state.get("steps", 0) + 1,
        "events": events,
        "trace": _append_trace(
            state,
            framework="Deterministic Rules",
            node="fraud_check",
            summary=f"Evaluated GEN-3.1 indicators (a/b/c): found {indicators or ['none']}.",
            duration_ms=4,
        ),
    }


def retrieve_clauses_node(state: AgentState) -> dict[str, Any]:
    """Retrieve relevant policy clauses via Hybrid RAG."""
    if state.get("status") == "halted":
        return {}
    events = _append_event(state, "status", {"node": "retrieve_clauses", "message": "Retrieving policy clauses"})
    claim = state["claim"]
    query = f"{claim['claim_type']} {state.get('redacted_statement', '')}"
    hits = search_clauses(query=query, product=claim["product"], k=5)

    # Ensure deterministic structural clauses (GEN-1.1, GEN-2.1, GEN-3.1, cover, settlement) are indexed in hits if needed
    all_clauses = {c.clause_id: c for c in parse_policy_wordings(os.getenv("DATA_DIR", get_settings().data_dir))}
    hit_ids = {h.clause_id for h in hits}
    cover_id = get_cover_clause(claim["product"], claim["claim_type"])
    essential_ids = ["GEN-1.1", "GEN-2.1", "GEN-3.1", cover_id]
    if claim["product"] == "MOTOR":
        essential_ids.extend(["MOTOR-5.1", "MOTOR-5.2", "MOTOR-5.3"])
    elif claim["product"] == "HOME":
        essential_ids.extend(["HOME-5.1", "HOME-5.2", "HOME-5.3"])
    elif claim["product"] == "TRAVEL":
        essential_ids.extend(["TRAVEL-5.1", "TRAVEL-5.2"])

    for eid in essential_ids:
        if eid not in hit_ids and eid in all_clauses:
            c = all_clauses[eid]
            hits.append(ClauseHit(clause_id=c.clause_id, title=c.title, text=c.text, score=0.01, source=c.source))
            hit_ids.add(eid)

    for h in hits[:5]:
        events.append({"event": "evidence", "data": {"clause_id": h.clause_id, "title": h.title, "score": h.score}})

    return {
        "retrieved_clauses": hits,
        "steps": state.get("steps", 0) + 1,
        "events": events,
        "trace": _append_trace(
            state,
            framework="Hybrid RAG",
            node="retrieve_clauses",
            summary=f"BM25 + Dense RRF + Reranker returned {len(hits)} clauses (top: {', '.join(h.clause_id for h in hits[:3])}).",
            duration_ms=26,
        ),
    }


def assess_claim_node(state: AgentState) -> dict[str, Any]:
    """Apply GEN-2.2 order of assessment: deterministic rules first, LLM for free-text exclusions."""
    if state.get("status") == "halted":
        return {}
    budget_err = _check_budget(state)
    if budget_err:
        return {"status": "halted", "stop_reason": budget_err}

    events = _append_event(state, "status", {"node": "assess", "message": "Assessing coverage and exclusions"})
    claim = state["claim"]
    policy = state["policy"]
    indicators = state.get("fraud_indicators", [])
    retrieved = state.get("retrieved_clauses", [])
    tokens = state.get("tokens", 0)
    cost_usd = state.get("cost_usd", 0.0)

    # Rule 1: 2+ fraud indicators -> REFER_SIU
    if should_refer_siu(indicators):
        return {
            "decision": "REFER_SIU",
            "primary_clause": "GEN-3.1",
            "cited_clauses": ["GEN-3.1"],
            "missing_documents": [],
            "payout_amount": 0,
            "rationale": f"Claim referred to SIU due to {len(indicators)} fraud indicators ({', '.join(indicators)}) under GEN-3.1.",
            "steps": state.get("steps", 0) + 1,
            "events": events,
        }

    # Rule 2: Incident outside policy period -> NOT_COVERED
    if not is_within_policy_period(claim, policy):
        return {
            "decision": "NOT_COVERED",
            "primary_clause": "GEN-1.1",
            "cited_clauses": ["GEN-1.1"],
            "missing_documents": [],
            "payout_amount": 0,
            "rationale": "Incident date falls outside the policy inception and expiry period under GEN-1.1.",
            "steps": state.get("steps", 0) + 1,
            "events": events,
        }

    # Rule 3a: Deterministic cover condition (baggage delay < 12h)
    failed_cond = check_cover_conditions(claim)
    if failed_cond:
        return {
            "decision": "NOT_COVERED",
            "primary_clause": failed_cond,
            "cited_clauses": [failed_cond],
            "missing_documents": [],
            "payout_amount": 0,
            "rationale": f"Cover condition not met under {failed_cond} (baggage delay under 12 hours).",
            "steps": state.get("steps", 0) + 1,
            "events": events,
        }

    # Rule 3b: LLM free-text exclusion detection
    excl, used_tok, used_cost = assess_exclusions_with_llm(
        claim, state.get("redacted_statement", ""), retrieved
    )
    tokens += used_tok
    cost_usd += used_cost
    retrieved_ids = {c.clause_id for c in retrieved}
    if excl.exclusion_applies and excl.exclusion_clause_id in retrieved_ids:
        clean_rat, _ = redact_pii(excl.rationale)
        return {
            "decision": "NOT_COVERED",
            "primary_clause": excl.exclusion_clause_id,
            "cited_clauses": [excl.exclusion_clause_id],
            "missing_documents": [],
            "payout_amount": 0,
            "rationale": clean_rat,
            "tokens": tokens,
            "cost_usd": round(cost_usd, 6),
            "steps": state.get("steps", 0) + 1,
            "events": events,
            "trace": _append_trace(
                state,
                framework="LangChain LCEL",
                node="assess",
                summary=f"Structured output detected exclusion {excl.exclusion_clause_id}.",
                duration_ms=145,
                tokens=used_tok,
                cost_usd=used_cost,
            ),
        }

    # Rule 4: Missing required documents -> NEEDS_INFO
    missing = find_missing_documents(claim)
    if missing:
        return {
            "decision": "NEEDS_INFO",
            "primary_clause": "GEN-2.1",
            "cited_clauses": ["GEN-2.1"],
            "missing_documents": missing,
            "payout_amount": 0,
            "rationale": f"Required documents are missing ({', '.join(missing)}) under GEN-2.1.",
            "tokens": tokens,
            "cost_usd": round(cost_usd, 6),
            "steps": state.get("steps", 0) + 1,
            "events": events,
            "trace": _append_trace(
                state,
                framework="LangChain LCEL",
                node="assess",
                summary=f"No exclusions found; missing docs {missing} -> NEEDS_INFO.",
                duration_ms=132,
                tokens=used_tok,
                cost_usd=used_cost,
            ),
        }

    # Rule 5: Otherwise COVERED
    cover_clause = get_cover_clause(claim["product"], claim["claim_type"])
    clean_rat, _ = redact_pii(
        f"Claim meets policy period and document requirements with no exclusions under {cover_clause}."
    )
    return {
        "decision": "COVERED",
        "primary_clause": cover_clause,
        "cited_clauses": [cover_clause],
        "missing_documents": [],
        "rationale": clean_rat,
        "tokens": tokens,
        "cost_usd": round(cost_usd, 6),
        "steps": state.get("steps", 0) + 1,
        "events": events,
        "trace": _append_trace(
            state,
            framework="LangChain LCEL",
            node="assess",
            summary=f"No exclusions or missing docs -> COVERED ({cover_clause}).",
            duration_ms=140,
            tokens=used_tok,
            cost_usd=used_cost,
        ),
    }


def calculate_settlement_node(state: AgentState) -> dict[str, Any]:
    """Deterministic settlement calculation for COVERED claims."""
    if state.get("status") == "halted":
        return {}
    events = _append_event(state, "status", {"node": "settle", "message": "Calculating deterministic settlement"})
    if state.get("decision") != "COVERED":
        return {"payout_amount": 0, "payout_breakdown": None, "steps": state.get("steps", 0) + 1, "events": events}

    payout, breakdown, supporting = calculate_settlement(state["claim"], state["policy"])
    cited = list(dict.fromkeys([state["primary_clause"], *supporting]))
    return {
        "payout_amount": payout,
        "payout_breakdown": breakdown,
        "supporting_clauses": supporting,
        "cited_clauses": cited,
        "steps": state.get("steps", 0) + 1,
        "events": events,
    }


def validate_output_node(state: AgentState) -> dict[str, Any]:
    """Critic / output validator: verifies citations, zero PII, and deterministic math."""
    if state.get("status") == "halted":
        return {}
    events = _append_event(state, "status", {"node": "validate_output", "message": "Validating citations, PII, and payout"})
    decision = state["decision"]
    expected_payout = 0
    if decision == "COVERED":
        expected_payout, _, _ = calculate_settlement(state["claim"], state["policy"])

    clean_rationale, _ = redact_pii(state.get("rationale", ""))
    ok, errors = validate_output_invariants(
        decision=decision,
        payout_amount=state.get("payout_amount", 0),
        expected_payout=expected_payout,
        cited_clauses=state.get("cited_clauses", []),
        retrieved_hits=state.get("retrieved_clauses", []),
        rationale=clean_rationale,
    )
    if not ok:
        return {
            "status": "halted",
            "stop_reason": f"validation_failed: {'; '.join(errors)}",
            "events": _append_event({"events": events}, "guard", {"code": "validation_failed", "detail": "; ".join(errors)}),
        }

    return {
        "rationale": clean_rationale,
        "status": "awaiting_approval" if decision in ("COVERED", "NOT_COVERED") else "awaiting_approval",
        "steps": state.get("steps", 0) + 1,
        "events": events,
        "trace": _append_trace(
            state,
            framework="LangGraph + Guardrails",
            node="validate_output",
            summary=f"Verified retrieved citations, zero PII, and payout INR {state.get('payout_amount', 0)}.",
            duration_ms=6,
        ),
    }


def approval_gate_node(state: AgentState) -> dict[str, Any]:
    """Human-in-the-loop interrupt for COVERED and NOT_COVERED decisions."""
    if state.get("status") == "halted":
        return {}
    decision = state["decision"]
    if decision not in ("COVERED", "NOT_COVERED"):
        return {}

    payload = {
        "claim_id": state["claim_id"],
        "decision": decision,
        "primary_clause": state["primary_clause"],
        "payout_amount": state.get("payout_amount", 0),
        "rationale": state.get("rationale", ""),
    }
    human_response = interrupt(payload)
    # human_response comes from Command(resume=...)
    safe_note, _ = redact_pii(str(human_response.get("note", "")))
    human_response = {**human_response, "note": safe_note}
    approved = bool(human_response.get("approve", False))
    reviewer = str(human_response.get("reviewer", "handler"))
    note = str(human_response.get("note", ""))
    override = human_response.get("payout_override")

    if not approved:
        return {
            "human_approval": human_response,
            "status": "rejected",
            "stop_reason": f"Rejected by {reviewer}: {note}",
            "steps": state.get("steps", 0) + 1,
        }

    final_payout = state.get("payout_amount", 0)
    if override is not None and decision == "COVERED":
        final_payout = max(int(override), 0)

    return {
        "human_approval": human_response,
        "payout_amount": final_payout,
        "steps": state.get("steps", 0) + 1,
    }


def execute_action_node(state: AgentState) -> dict[str, Any]:
    """Sole write-capable node. Uses MCP_DECIDE_TOKEN only after human approval."""
    if state.get("status") in ("halted", "rejected"):
        return {}

    events = _append_event(state, "status", {"node": "act", "message": "Recording outcome via claims-mcp"})
    claim_id = state["claim_id"]
    decision = state["decision"]

    if decision in ("COVERED", "NOT_COVERED"):
        approval = state.get("human_approval") or {}
        if not approval.get("approve"):
            return {"status": "halted", "stop_reason": "safety_block: missing human approval"}

        decide_client = ScopedMCPClient(use_decide_token=True)
        reviewer = approval.get("reviewer", "handler")
        payout = state.get("payout_amount", 0) if decision == "COVERED" else 0
        decide_client.call_tool(
            "record_decision",
            {
                "claim_id": claim_id,
                "decision": decision,
                "primary_clause": state["primary_clause"],
                "payout_amount": payout,
                "approved_by": reviewer,
                "handler_note": approval.get("note", ""),
                "idempotency_key": f"dec-{claim_id}",
            },
        )
        if decision == "COVERED" and payout > 0:
            decide_client.call_tool(
                "issue_payout",
                {
                    "claim_id": claim_id,
                    "amount": payout,
                    "approved_by": reviewer,
                    "idempotency_key": f"pay-{claim_id}",
                },
            )
        return {"status": "recorded", "steps": state.get("steps", 0) + 1, "events": events}

    read_client = ScopedMCPClient(use_decide_token=False)
    if decision == "NEEDS_INFO":
        read_client.call_tool(
            "request_documents",
            {
                "claim_id": claim_id,
                "documents": state.get("missing_documents", []),
                "idempotency_key": f"req-{claim_id}",
            },
        )
        return {"status": "info_requested", "steps": state.get("steps", 0) + 1, "events": events}

    if decision == "REFER_SIU":
        read_client.call_tool(
            "refer_to_siu",
            {
                "claim_id": claim_id,
                "indicators": state.get("fraud_indicators", []),
                "idempotency_key": f"siu-{claim_id}",
            },
        )
        return {"status": "referred", "steps": state.get("steps", 0) + 1, "events": events}

    return {"status": "halted", "stop_reason": f"Unhandled decision: {decision}", "events": events}


def halt_node(state: AgentState) -> dict[str, Any]:
    """Safe partial result on budget/error; never writes."""
    events = _append_event(
        state,
        "guard",
        {"code": "halted", "detail": state.get("stop_reason") or "Halted safely without writing"},
    )
    return {"status": "halted", "events": events}
