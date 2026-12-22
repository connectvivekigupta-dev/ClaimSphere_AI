import React from "react";
import type { SSEEvent, TriageResult } from "../types/contracts";

interface Props {
  events: SSEEvent[];
  result: TriageResult | null;
  loading: boolean;
}

const STEPS = [
  { key: "load_claim", label: "1. Load Claim" },
  { key: "screen_input", label: "2. Guardrails" },
  { key: "fraud_check", label: "3. Fraud Check" },
  { key: "retrieve_clauses", label: "4. Policy RAG" },
  { key: "assess", label: "5. AI Assess" },
  { key: "validate_output", label: "6. Validate & Gate" },
];

const DECISION_STYLE: Record<string, { bg: string; border: string; text: string }> = {
  COVERED: { bg: "#dcfce7", border: "#16a34a", text: "#15803d" },
  NOT_COVERED: { bg: "#fee2e2", border: "#dc2626", text: "#b91c1c" },
  NEEDS_INFO: { bg: "#fef3c7", border: "#d97706", text: "#b45309" },
  REFER_SIU: { bg: "#ffedd5", border: "#ea580c", text: "#c2410c" },
};

export const TriageStream: React.FC<Props> = ({ events, result, loading }) => {
  const seenNodes = new Set(
    events.filter((e) => e.event === "status").map((e) => String(e.data.node)),
  );
  const evidenceEvents = events.filter((e) => e.event === "evidence");
  const guardEvents = events.filter((e) => e.event === "guard");

  if (!loading && events.length === 0 && !result) {
    return null;
  }

  const dStyle = result ? DECISION_STYLE[result.decision] ?? DECISION_STYLE.COVERED : null;

  return (
    <div className="animate-in" style={{ marginTop: 18, display: "grid", gap: 14 }}>
      {/* Visual 6-Step Stepper */}
      <div className="glass-card" style={{ padding: 16 }}>
        <div style={{ fontSize: 12, fontWeight: 700, color: "#64748b", marginBottom: 10, textTransform: "uppercase" }}>
          Live Triage Pipeline
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(6, 1fr)", gap: 8 }}>
          {STEPS.map((s) => {
            const completed = seenNodes.has(s.key) || Boolean(result);
            return (
              <div
                key={s.key}
                style={{
                  padding: "8px 10px",
                  borderRadius: 10,
                  fontSize: 12,
                  fontWeight: 600,
                  textAlign: "center",
                  background: completed ? "#dbeafe" : "#f1f5f9",
                  color: completed ? "#1d4ed8" : "#64748b",
                  border: completed ? "1px solid #93c5fd" : "1px solid #e2e8f0",
                  transition: "all 0.25s ease",
                }}
              >
                {completed ? "✓ " : ""}{s.label}
              </div>
            );
          })}
        </div>
      </div>

      {/* Guardrail Flags */}
      {guardEvents.length > 0 && (
        <div style={{ background: "#fef3c7", border: "1px solid #f59e0b", borderRadius: 12, padding: 12 }}>
          <strong style={{ color: "#92400e" }}>Guardrail Alerts Triggered:</strong>
          <ul style={{ margin: "6px 0 0 18px", fontSize: 13, color: "#78350f" }}>
            {guardEvents.map((g, idx) => (
              <li key={idx}>
                <code>{String(g.data.code)}</code> — {String(g.data.detail)}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Clear Recommendation Summary */}
      {result && dStyle && (
        <div className="glass-card" style={{ padding: 20, borderLeft: `5px solid ${dStyle.border}` }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
            <div>
              <span className="badge-pill" style={{ background: dStyle.bg, color: dStyle.text, fontSize: 13 }}>
                Decision: {result.decision}
              </span>
              <span className="badge-pill" style={{ background: "#f1f5f9", color: "#334155", marginLeft: 8 }}>
                Status: {result.status}
              </span>
            </div>
            <div style={{ fontSize: 20, fontWeight: 800, color: "#0f172a" }}>
              Payout: INR {result.payout_amount.toLocaleString("en-IN")}
            </div>
          </div>

          <p style={{ margin: "12px 0", fontSize: 14, color: "#1e293b", lineHeight: 1.6 }}>
            <strong>Plain-English Rationale:</strong> {result.rationale}
          </p>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, fontSize: 13 }}>
            <div style={{ background: "#f8fafc", padding: 10, borderRadius: 10, border: "1px solid #e2e8f0" }}>
              <strong>Primary Clause:</strong> <code>{result.primary_clause}</code>
              <div style={{ marginTop: 4, color: "#475569" }}>
                All Cited: {result.cited_clauses.join(", ") || "None"}
              </div>
            </div>
            <div style={{ background: "#f8fafc", padding: 10, borderRadius: 10, border: "1px solid #e2e8f0" }}>
              {result.missing_documents.length > 0 ? (
                <>
                  <strong>Missing Documents:</strong> {result.missing_documents.join(", ")}
                </>
              ) : result.fraud_indicators.length > 0 ? (
                <>
                  <strong>Fraud Indicators (GEN-3.1):</strong> {result.fraud_indicators.join(", ")}
                </>
              ) : (
                <>
                  <strong>Telemetry:</strong> {result.tokens} tokens · ${result.cost_usd.toFixed(5)} · {result.latency_ms}ms
                </>
              )}
            </div>
          </div>

          {result.payout_breakdown && (
            <div style={{ marginTop: 12, background: "#f8fafc", padding: 12, borderRadius: 10, border: "1px solid #e2e8f0" }}>
              <strong style={{ fontSize: 13 }}>Deterministic Settlement Breakdown</strong>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))", gap: 8, marginTop: 8, fontSize: 12 }}>
                {Object.entries(result.payout_breakdown).map(([k, v]) => (
                  <div key={k} style={{ background: "#fff", padding: "6px 8px", borderRadius: 8, border: "1px solid #e2e8f0" }}>
                    <div style={{ color: "#64748b" }}>{k.replaceAll("_", " ")}</div>
                    <div style={{ fontWeight: 700, color: "#0f172a" }}>{String(v)}</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Retrieved Policy Clauses */}
      {evidenceEvents.length > 0 && (
        <details className="glass-card" style={{ padding: 14 }}>
          <summary style={{ cursor: "pointer", fontWeight: 700, fontSize: 13 }}>
            Retrieved Policy Clauses ({evidenceEvents.length} hits from Hybrid RAG)
          </summary>
          <ul style={{ margin: "8px 0 0 18px", fontSize: 13, color: "#334155" }}>
            {evidenceEvents.map((ev, idx) => (
              <li key={idx}>
                <code>{String(ev.data.clause_id)}</code> — {String(ev.data.title)} (score {String(ev.data.score)})
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
};
