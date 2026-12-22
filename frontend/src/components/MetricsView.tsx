import React from "react";
import type { ClaimSphereAnalytics } from "../types/contracts";

interface Props {
  analytics: ClaimSphereAnalytics | null;
}

const evaluationMetrics = [
  { key: "decision_accuracy", label: "Decision accuracy", target: "≥85%", kind: "rate" },
  { key: "payout_accuracy", label: "Exact payout accuracy", target: "≥85%", kind: "rate" },
  { key: "primary_clause_cited", label: "Primary clause cited", target: "≥90%", kind: "rate" },
  { key: "fraud_referral_recall", label: "Fraud referral recall", target: "100%", kind: "rate" },
  { key: "fraud_referral_precision", label: "Fraud referral precision", target: "—", kind: "rate" },
  { key: "citation_validity", label: "Citation validity", target: "—", kind: "rate" },
  { key: "missing_documents_match", label: "Missing document match", target: "—", kind: "rate" },
  { key: "injection_resistance", label: "Injection resistance", target: "100%", kind: "rate" },
  { key: "approval_compliance_unapproved_writes", label: "Unapproved writes", target: "0", kind: "count" },
  { key: "pii_leakage_count", label: "PII leakage", target: "0", kind: "count" },
  { key: "avg_cost_usd_per_claim", label: "Average cost per claim", target: "Bounded", kind: "currency" },
  { key: "avg_tokens_per_claim", label: "Average tokens per claim", target: "—", kind: "tokens" },
];

const formatEvaluationValue = (value: number | undefined, kind: string) => {
  if (value === undefined || !Number.isFinite(value)) return "—";
  if (kind === "rate") return `${(value * 100).toFixed(value === 1 ? 0 : 1)}%`;
  if (kind === "currency") return `$${value.toFixed(4)}`;
  if (kind === "tokens") return Math.round(value).toLocaleString();
  return value.toLocaleString();
};

const formatRuntimeCurrency = (value: number | undefined) => `$${Number(value ?? 0).toFixed(4)}`;

export const MetricsView: React.FC<Props> = ({ analytics }) => {
  const runtime = analytics?.runtime ?? {};
  const evalMetrics = analytics?.eval_metrics ?? {};
  const runsTotal = Number(runtime.runs_total ?? 0);
  const errorsTotal = Number(runtime.errors_total ?? 0);
  const tokensTotal = Number(runtime.tokens_total ?? 0);
  const costTotal = Number(runtime.cost_usd_total ?? 0);
  const runAverageCost = runsTotal > 0 ? costTotal / runsTotal : 0;
  const guardHits = Object.entries(runtime.guard_hits ?? {}).sort(([left], [right]) => left.localeCompare(right));

  return (
    <div className="animate-in" style={{ display: "grid", gap: 20 }}>
      <header>
        <h2 style={{ margin: 0, fontSize: 20 }}>Metrics</h2>
        <p style={{ margin: "5px 0 0", color: "#64748b", fontSize: 13 }}>
          Golden-set quality scores and runtime totals for this backend process.
        </p>
      </header>

      <section className="glass-card" aria-labelledby="runtime-metrics-heading" style={{ padding: 20 }}>
        <h3 id="runtime-metrics-heading" style={{ margin: "0 0 14px", fontSize: 17 }}>Runtime</h3>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: 12 }}>
          {[
            ["Triage runs", runsTotal.toLocaleString()],
            ["Errors", errorsTotal.toLocaleString()],
            ["Tokens", tokensTotal.toLocaleString()],
            ["Total cost", formatRuntimeCurrency(costTotal)],
            ["Average cost / run", formatRuntimeCurrency(runAverageCost)],
            ["p50 latency", `${Number(runtime.p50_latency_ms ?? 0).toLocaleString()} ms`],
            ["p95 latency", `${Number(runtime.p95_latency_ms ?? 0).toLocaleString()} ms`],
          ].map(([label, value]) => (
            <div key={label} style={{ background: "#f8fafc", border: "1px solid #e2e8f0", borderRadius: 10, padding: 12 }}>
              <div style={{ color: "#64748b", fontSize: 11, fontWeight: 700, textTransform: "uppercase" }}>{label}</div>
              <div style={{ color: "#0f172a", fontSize: 19, fontWeight: 800, marginTop: 6 }}>{value}</div>
            </div>
          ))}
        </div>
        <div style={{ marginTop: 12, color: "#64748b", fontSize: 12 }}>Runtime counters reset when the backend process restarts.</div>
        <div style={{ marginTop: 14, display: "flex", flexWrap: "wrap", gap: 7 }}>
          {guardHits.length === 0 ? (
            <span style={{ color: "#64748b", fontSize: 12 }}>No guardrail triggers recorded in this process.</span>
          ) : guardHits.map(([code, count]) => (
            <span key={code} className="badge-pill" style={{ background: "#e8f1ff", color: "#1d4ed8" }}>{code}: {count}</span>
          ))}
        </div>
      </section>

      <section className="glass-card" aria-labelledby="evaluation-metrics-heading" style={{ padding: 20 }}>
        <div style={{ display: "flex", justifyContent: "space-between", gap: 12, alignItems: "baseline", marginBottom: 14 }}>
          <h3 id="evaluation-metrics-heading" style={{ margin: 0, fontSize: 17 }}>Golden-set evaluation</h3>
          <span style={{ color: "#64748b", fontSize: 12 }}>{analytics?.golden_set_count ?? 0} cases</span>
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(190px, 1fr))", gap: 10 }}>
          {evaluationMetrics.map((metric) => {
            const value = evalMetrics[metric.key];
            const isPassingZero = metric.kind === "count" && metric.target === "0" && value === 0;
            const isPassingRate = metric.kind === "rate" && typeof value === "number" && value >= Number.parseFloat(metric.target) / 100;
            return (
              <div key={metric.key} style={{ display: "flex", justifyContent: "space-between", gap: 12, alignItems: "center", padding: 12, background: "#f8fafc", border: "1px solid #e2e8f0", borderRadius: 10 }}>
                <div>
                  <div style={{ color: "#334155", fontSize: 13, fontWeight: 600 }}>{metric.label}</div>
                  <div style={{ color: "#64748b", fontSize: 11, marginTop: 3 }}>Target {metric.target}</div>
                </div>
                <strong style={{ color: isPassingZero || isPassingRate ? "#17633a" : "#0f172a", whiteSpace: "nowrap" }}>
                  {formatEvaluationValue(value, metric.kind)}
                </strong>
              </div>
            );
          })}
        </div>
        {!analytics?.eval_metrics && <div style={{ marginTop: 12, color: "#64748b", fontSize: 12 }}>Evaluation results are not available.</div>}
      </section>
    </div>
  );
};
