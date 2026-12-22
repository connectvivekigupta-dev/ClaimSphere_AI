import React, { useState } from "react";

interface FlowNode {
  id: string;
  title: string;
  layer: string;
  owner: string;
  color: string;
  summary: string;
  details: string[];
}

const FLOW_NODES: FlowNode[] = [
  {
    id: "ui",
    title: "1. React 19 UI + Auth Token",
    layer: "Frontend (Vite + TS)",
    owner: "R4 Full-Stack",
    color: "#2563eb",
    summary: "Role-tokenized claims handler workspace streaming real-time SSE events.",
    details: [
      "Issues scoped handler session token on sign-in",
      "Streams status, evidence, guard, decision, and approval_required SSE events",
      "Enforces human ApprovalCard (Approve / Edit + Note / Reject)",
    ],
  },
  {
    id: "api",
    title: "2. FastAPI + Guardrails",
    layer: "API & Security Layer",
    owner: "R4 / R6",
    color: "#0d9488",
    summary: "Screens untrusted claimant statements before any model sees them.",
    details: [
      "Redacts Phone, Email, PAN, Aadhaar before LLM/logs/traces",
      "Flags & strips prompt-injection instructions",
      "Enforces MAX_STEPS=12 and MAX_COST_USD_PER_CLAIM=0.02",
    ],
  },
  {
    id: "langgraph",
    title: "3. LangGraph State Machine",
    layer: "Orchestration + SQLite Checkpointer",
    owner: "R1 Agent",
    color: "#4f46e5",
    summary: "Explicit 10-node stateful graph with durable interrupt() at approval_gate.",
    details: [
      "Deterministic GEN-3.1 fraud_check & GEN-1.1 policy period first",
      "Structured LangChain LCEL assess node for free-text exclusions",
      "Deterministic Section 2.4 INR payout math (depreciation, sub-limits, deductibles)",
    ],
  },
  {
    id: "rag",
    title: "4. Hybrid Policy RAG",
    layer: "BM25 + Dense + RRF + Reranker",
    owner: "R2 Retrieval",
    color: "#7c3aed",
    summary: "Indexes ~40 policy clauses across GENERAL, MOTOR, HOME, and TRAVEL.",
    details: [
      "Domain synonym query rewriting (retains original query)",
      "Product-filtered Reciprocal Rank Fusion + title reranking",
      "Citation validator guarantees every cited clause was retrieved",
    ],
  },
  {
    id: "mcp",
    title: "5. claims-mcp (Scoped MCP)",
    layer: "Streamable HTTP Tool Server",
    owner: "R3 MCP",
    color: "#ea580c",
    summary: "Separates MCP_READ_TOKEN from MCP_DECIDE_TOKEN with idempotency.",
    details: [
      "No tool exposes customers.json PII (least privilege)",
      "record_decision & issue_payout require MCP_DECIDE_TOKEN (held only by act node)",
      "Appends idempotent audit records to DATA_DIR/outbox/actions.jsonl",
    ],
  },
];

export const ArchitectureFlow: React.FC = () => {
  const [activeId, setActiveId] = useState<string>("langgraph");
  const active = FLOW_NODES.find((n) => n.id === activeId) ?? FLOW_NODES[0];

  return (
    <div className="animate-in" style={{ display: "grid", gap: 20 }}>
      <div className="glass-card" style={{ padding: 24 }}>
        <h2 style={{ margin: "0 0 6px", fontSize: 20 }}>End-to-End ClaimSphere AI Architecture Flow</h2>
        <p style={{ margin: "0 0 20px", fontSize: 13, color: "#64748b" }}>
          Interactive system diagram for walkthrough & presentation defence. Click any stage to inspect its contracts and security boundaries.
        </p>

        {/* Horizontal Flow Diagram */}
        <div style={{ display: "flex", alignItems: "center", gap: 10, overflowX: "auto", paddingBottom: 8 }}>
          {FLOW_NODES.map((node, idx) => {
            const isSelected = node.id === activeId;
            return (
              <React.Fragment key={node.id}>
                <button
                  onClick={() => setActiveId(node.id)}
                  className="glass-card-interactive"
                  style={{
                    minWidth: 195,
                    textAlign: "left",
                    padding: 16,
                    borderRadius: 14,
                    border: isSelected ? `2px solid ${node.color}` : "1px solid #cbd5e1",
                    background: isSelected ? "#ffffff" : "rgba(255,255,255,0.72)",
                    cursor: "pointer",
                  }}
                >
                  <div style={{ fontSize: 11, fontWeight: 700, color: node.color, textTransform: "uppercase" }}>
                    {node.layer}
                  </div>
                  <div style={{ fontSize: 14, fontWeight: 700, color: "#0f172a", margin: "6px 0 4px" }}>
                    {node.title}
                  </div>
                  <div style={{ fontSize: 12, color: "#64748b" }}>Owner: {node.owner}</div>
                </button>
                {idx < FLOW_NODES.length - 1 && (
                  <div style={{ fontSize: 20, fontWeight: 800, color: "#94a3b8", flexShrink: 0 }}>→</div>
                )}
              </React.Fragment>
            );
          })}
        </div>
      </div>

      {/* Selected Stage Inspector + LangGraph GEN-2.2 Decision Order */}
      <div style={{ display: "grid", gridTemplateColumns: "1.2fr 1fr", gap: 20 }}>
        <div className="glass-card" style={{ padding: 24 }}>
          <span className="badge-pill" style={{ background: "#eff6ff", color: active.color, marginBottom: 8 }}>
            {active.layer} · {active.owner}
          </span>
          <h3 style={{ margin: "0 0 8px", fontSize: 19 }}>{active.title}</h3>
          <p style={{ color: "#334155", fontSize: 14, lineHeight: 1.6 }}>{active.summary}</p>
          <ul style={{ color: "#475569", fontSize: 14, lineHeight: 1.7, paddingLeft: 20 }}>
            {active.details.map((d) => (
              <li key={d}>{d}</li>
            ))}
          </ul>
        </div>

        <div className="glass-card" style={{ padding: 24 }}>
          <h3 style={{ margin: "0 0 10px", fontSize: 17 }}>GEN-2.2 Strict Assessment Order</h3>
          <div style={{ display: "grid", gap: 8, fontSize: 13 }}>
            {[
              { step: "1. Fraud (GEN-3.1)", out: "REFER_SIU", desc: "2+ indicators (a/b/c). 1 indicator does NOT refer." },
              { step: "2. Policy Period (GEN-1.1)", out: "NOT_COVERED", desc: "Incident outside inception–expiry window." },
              { step: "3. Exclusions / Condition", out: "NOT_COVERED", desc: "LLM free-text exclusion or baggage < 12h." },
              { step: "4. Missing Docs (GEN-2.1)", out: "NEEDS_INFO", desc: "Exact missing documents requested." },
              { step: "5. Eligible & Complete", out: "COVERED", desc: "Deterministic INR settlement + human approval." },
            ].map((rule) => (
              <div
                key={rule.step}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  padding: "8px 12px",
                  borderRadius: 10,
                  background: "#f8fafc",
                  border: "1px solid #e2e8f0",
                }}
              >
                <div>
                  <strong>{rule.step}</strong>
                  <div style={{ fontSize: 11, color: "#64748b" }}>{rule.desc}</div>
                </div>
                <span className="badge-pill" style={{ background: "#e0e7ff", color: "#3730a3" }}>
                  {rule.out}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
