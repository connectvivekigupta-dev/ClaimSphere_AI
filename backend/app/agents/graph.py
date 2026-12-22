"""LangGraph workflow definition, SQLite checkpointer, and run/resume helpers."""
from __future__ import annotations

import os
import sqlite3
import time
import uuid
from typing import Any

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

from backend.app.agents.nodes.triage_nodes import (
    approval_gate_node,
    assess_claim_node,
    calculate_settlement_node,
    execute_action_node,
    fraud_check_node,
    halt_node,
    load_claim_node,
    retrieve_clauses_node,
    screen_input_node,
    validate_output_node,
)
from backend.app.agents.state import AgentState
from backend.app.config import get_settings
from backend.app.contracts import ApprovalIn, TriageResult


def _route_after_validate(state: AgentState) -> str:
    if state.get("status") == "halted":
        return "halt"
    if state.get("decision") in ("COVERED", "NOT_COVERED"):
        return "approval_gate"
    return "act"


def _route_after_approval(state: AgentState) -> str:
    if state.get("status") == "rejected":
        return END
    if state.get("status") == "halted":
        return "halt"
    return "act"


def _route_if_halted(next_node: str):
    def _router(state: AgentState) -> str:
        return "halt" if state.get("status") == "halted" else next_node
    return _router


def build_triage_graph(checkpointer: Any = None):
    """Build and compile the ClaimSphere AI LangGraph workflow."""
    builder = StateGraph(AgentState)

    builder.add_node("load_claim", load_claim_node)
    builder.add_node("screen_input", screen_input_node)
    builder.add_node("fraud_check", fraud_check_node)
    builder.add_node("retrieve_clauses", retrieve_clauses_node)
    builder.add_node("assess", assess_claim_node)
    builder.add_node("settle", calculate_settlement_node)
    builder.add_node("validate_output", validate_output_node)
    builder.add_node("approval_gate", approval_gate_node)
    builder.add_node("act", execute_action_node)
    builder.add_node("halt", halt_node)

    builder.add_edge(START, "load_claim")
    builder.add_conditional_edges("load_claim", _route_if_halted("screen_input"))
    builder.add_edge("screen_input", "fraud_check")
    builder.add_edge("fraud_check", "retrieve_clauses")
    builder.add_edge("retrieve_clauses", "assess")
    builder.add_conditional_edges("assess", _route_if_halted("settle"))
    builder.add_edge("settle", "validate_output")
    builder.add_conditional_edges("validate_output", _route_after_validate)
    builder.add_conditional_edges("approval_gate", _route_after_approval)
    builder.add_edge("act", END)
    builder.add_edge("halt", END)

    return builder.compile(checkpointer=checkpointer)


def _get_checkpointer(db_path: str | None = None) -> SqliteSaver:
    path = db_path or os.getenv("CHECKPOINT_DB", get_settings().checkpoint_db)
    conn = sqlite3.connect(path, check_same_thread=False)
    return SqliteSaver(conn)


def state_to_triage_result(state: AgentState, thread_id: str) -> TriageResult:
    """Convert AgentState into frozen TriageResult contract."""
    now_ms = int(time.time() * 1000)
    start_ms = state.get("start_time_ms") or now_ms
    return TriageResult(
        claim_id=state["claim_id"],
        decision=state.get("decision", "NOT_COVERED"),
        payout_amount=int(state.get("payout_amount", 0)),
        primary_clause=state.get("primary_clause", "GEN-2.2"),
        cited_clauses=state.get("cited_clauses", []),
        missing_documents=state.get("missing_documents", []),
        fraud_indicators=state.get("fraud_indicators", []),
        rationale=state.get("rationale", "Processing halted."),
        status=state.get("status", "halted"),
        stop_reason=state.get("stop_reason"),
        thread_id=thread_id,
        tokens=int(state.get("tokens", 0)),
        cost_usd=float(state.get("cost_usd", 0.0)),
        latency_ms=max(now_ms - start_ms, 1),
        payout_breakdown=state.get("payout_breakdown"),
        guard_codes=state.get("guard_codes", []),
        trace=state.get("trace", []),
    )


def run_triage(
    claim_id: str,
    thread_id: str | None = None,
    dry_run: bool = False,
    checkpoint_db: str | None = None,
) -> tuple[TriageResult, list[dict[str, Any]], bool]:
    """
    Execute triage for a single claim.

    If dry_run=True (used by /triage/run evaluation harness), halts before any MCP write
    even for NEEDS_INFO / REFER_SIU.
    Returns (TriageResult, events, awaiting_approval).
    """
    tid = thread_id or str(uuid.uuid4())
    checkpointer = _get_checkpointer(checkpoint_db)
    graph = build_triage_graph(checkpointer=checkpointer)
    config = {"configurable": {"thread_id": tid}}

    initial_state: AgentState = {
        "claim_id": claim_id,
        "thread_id": tid,
        "steps": 0,
        "tokens": 0,
        "cost_usd": 0.0,
        "start_time_ms": int(time.time() * 1000),
        "events": [],
    }

    if dry_run:
        # Stream node-by-node and stop before 'act' so evaluation never writes to outbox/
        last_state: AgentState = initial_state
        for chunk in graph.stream(initial_state, config=config, interrupt_before=["act", "approval_gate"]):
            for node_update in chunk.values():
                if isinstance(node_update, dict):
                    last_state = {**last_state, **node_update}
        snap = graph.get_state(config)
        final_state: AgentState = snap.values if snap and snap.values else last_state
        return state_to_triage_result(final_state, tid), final_state.get("events", []), False

    graph.invoke(initial_state, config=config)
    snap = graph.get_state(config)
    final_state = snap.values
    awaiting = bool(snap.next and "approval_gate" in snap.next)
    return state_to_triage_result(final_state, tid), final_state.get("events", []), awaiting


def resume_triage(
    thread_id: str,
    approval: ApprovalIn,
    checkpoint_db: str | None = None,
) -> tuple[TriageResult, list[dict[str, Any]]]:
    """Resume a paused run at approval_gate with the handler's ApprovalIn decision."""
    checkpointer = _get_checkpointer(checkpoint_db)
    graph = build_triage_graph(checkpointer=checkpointer)
    config = {"configurable": {"thread_id": thread_id}}

    graph.invoke(
        Command(resume=approval.model_dump()),
        config=config,
    )
    snap = graph.get_state(config)
    final_state: AgentState = snap.values
    return state_to_triage_result(final_state, thread_id), final_state.get("events", [])
