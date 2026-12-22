import React from "react";
import type { TraceSpan, TriageResult } from "../types/contracts";

interface Props {
  result: TriageResult | null;
}

const FRAMEWORK_COLORS: Record<string, { bg: string; fg: string }> = {
  "MCP (claims-mcp)": { bg: "#ffedd5", fg: "#c2410c" },
  Guardrails: { bg: "#fef3c7", fg: "#b45309" },
  "Deterministic Rules": { bg: "#dcfce7", fg: "#15803d" },
  "Hybrid RAG": { bg: "#f3e8ff", fg: "#7e22ce" },
  "LangChain LCEL": { bg: "#dbeafe", fg: "#1d4ed8" },
  "LangGraph + Guardrails": { bg: "#e0e7ff", fg: "#3730a3" },
};

const LANGGRAPH_NODES = [
  "load_claim",
  "screen_input",
  "fraud_check",
  "retrieve_clauses",
  "assess",
  "settle",
  "validate_output",
  "approval_gate",
  "act",
];

export const AgentTraceView: React.FC<Props> = ({ result }) => {
  const spans: TraceSpan[] = result?.trace ?? [];
  const completedNodes = new Set(spans.map((s) => s.node));

  return (
    <div className="animate-in" style={{ display: "grid", gap: 20 }}>
      {/* LangGraph State Machine Visualizer */}
      <div className="glass-card" style={{ padding: 22 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
          <div>
            <h3 style={{ margin: 0, fontSize: 18 }}>LangGraph Execution Graph</h3>
            <p style={{ margin: "2px 0 0", fontSize: 12, color: "#64748b" }}>
              Stateful workflow with SQLite checkpointer & human-in-the-loop interrupt
            </p>
          </div>
          {result && (
            <span className="badge-pill" style={{ background: "#e0e7ff", color: "#3730a3" }}>
              Thread: {result.thread_id.slice(0, 8)}... · Status: {result.status}
            </span>
          )}
        </div>

        <div style={{ display: "flex", flexWrap: "wrap", gap: 8, alignItems: "center" }}>
          {LANGGRAPH_NODES.map((node, i) => {
            const done = completedNodes.has(node);
            const isGate = node === "approval_gate" && result?.status === "awaiting_approval";
            return (
              <React.Fragment key={node}>
                <div
                  className={isGate ? "step-active" : ""}
                  style={{
                    padding: "8px 12px",
                    borderRadius: 10,
                    fontSize: 12,
                    fontWeight: 700,
                    border: isGate
                      ? "2px solid #2563eb"
                      : done
                        ? "1px solid #16a34a"
                        : "1px solid #cbd5e1",
                    background: isGate ? "#dbeafe" : done ? "#dcfce7" : "#f8fafc",
                    color: isGate ? "#1d4ed8" : done ? "#15803d" : "#64748b",
                  }}
                >
                  {done ? "✓ " : ""}{node}
                </div>
                {i < LANGGRAPH_NODES.length - 1 && <span style={{ color: "#94a3b8" }}>→</span>}
              </React.Fragment>
            );
          })}
        </div>
      </div>

      {/* LangChain LCEL & Trace Waterfall */}
      <div className="glass-card" style={{ padding: 22 }}>
        <h3 style={{ margin: "0 0 4px", fontSize: 18 }}>LangChain LCEL & Component Trace Waterfall</h3>
        <p style={{ margin: "0 0 16px", fontSize: 12, color: "#64748b" }}>
          Step-by-step execution across MCP, Guardrails, Deterministic Rules, Hybrid RAG, and LangChain (FakeLLM / ChatOpenAI)
        </p>

        {spans.length === 0 ? (
          <div style={{ padding: 24, textAlign: "center", color: "#64748b", background: "#f8fafc", borderRadius: 12 }}>
            Run <strong>Start Triage</strong> on any claim to inspect its live LangGraph & LangChain trace spans here.
          </div>
        ) : (
          <div style={{ display: "grid", gap: 10 }}>
            {spans.map((span) => {
              const badge = FRAMEWORK_COLORS[span.framework] ?? { bg: "#f1f5f9", fg: "#334155" };
              return (
                <div
                  key={span.step}
                  style={{
                    display: "grid",
                    gridTemplateColumns: "42px 170px 1fr 160px",
                    gap: 12,
                    alignItems: "center",
                    padding: "12px 14px",
                    borderRadius: 12,
                    background: "rgba(255,255,255,0.85)",
                    border: "1px solid #e2e8f0",
                  }}
                >
                  <div style={{ fontWeight: 800, color: "#475569" }}>#{span.step}</div>
                  <div>
                    <span className="badge-pill" style={{ background: badge.bg, color: badge.fg }}>
                      {span.framework}
                    </span>
                    <div style={{ fontSize: 12, fontWeight: 700, marginTop: 4 }}>{span.node}</div>
                  </div>
                  <div style={{ fontSize: 13, color: "#334155" }}>{span.summary}</div>
                  <div style={{ textAlign: "right", fontSize: 12, color: "#475569" }}>
                    <div><strong>{span.duration_ms} ms</strong></div>
                    <div>{span.tokens} tok · ${span.cost_usd.toFixed(5)}</div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};
