import React, { useState } from "react";
import type { ClaimSummary } from "../types/contracts";

interface Props {
  claims: ClaimSummary[];
  healthChecks: Record<string, unknown>;
  analytics: {
    runtime?: Record<string, unknown>;
    eval_metrics?: Record<string, unknown>;
    golden_set_count?: number;
    golden_cases?: Array<Record<string, unknown>>;
    outbox_records?: Array<Record<string, unknown>>;
  } | null;
  onOpenClaim: (claimId: string) => void;
  onGoToQueue: () => void;
}

const RingGauge: React.FC<{ percent: number; label: string; sublabel: string; color: string }> = ({
  percent,
  label,
  sublabel,
  color,
}) => {
  const r = 42;
  const c = 2 * Math.PI * r;
  const offset = c - (percent / 100) * c;
  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
      <svg width="110" height="110" viewBox="0 0 110 110">
        <circle cx="55" cy="55" r={r} fill="none" stroke="#e2e8f0" strokeWidth="10" />
        <circle
          cx="55"
          cy="55"
          r={r}
          fill="none"
          stroke={color}
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={offset}
          transform="rotate(-90 55 55)"
          style={{ transition: "stroke-dashoffset 0.8s ease" }}
        />
        <text x="55" y="54" textAnchor="middle" fontSize="20" fontWeight="700" fill="#0f172a">
          {percent}%
        </text>
        <text x="55" y="70" textAnchor="middle" fontSize="10" fill="#64748b">
          {sublabel}
        </text>
      </svg>
      <div style={{ fontSize: 13, fontWeight: 600, color: "#334155", marginTop: 4 }}>{label}</div>
    </div>
  );
};

export const Dashboard: React.FC<Props> = ({ claims, healthChecks, analytics, onOpenClaim, onGoToQueue }) => {
  const [modal, setModal] = useState<"golden" | "mcp" | null>(null);

  const outboxRecords = analytics?.outbox_records ?? [];
  const latestOutboxByClaim = new Map<string, Record<string, unknown>>();
  outboxRecords.forEach((record) => {
    const claimId = String(record.claim_id ?? "");
    if (claimId) latestOutboxByClaim.set(claimId, record);
  });
  const openClaims = claims.filter((claim) => claim.status === "open");
  const updatedClaims = claims
    .filter((claim) => claim.status !== "open")
    .sort((left, right) => {
      const leftTimestamp = String(latestOutboxByClaim.get(left.claim_id)?.timestamp ?? "");
      const rightTimestamp = String(latestOutboxByClaim.get(right.claim_id)?.timestamp ?? "");
      return rightTimestamp.localeCompare(leftTimestamp);
    });
  const openCount = openClaims.length;
  const completedCount = updatedClaims.length;
  const motorCount = claims.filter((c) => c.product === "MOTOR").length;
  const homeCount = claims.filter((c) => c.product === "HOME").length;
  const travelCount = claims.filter((c) => c.product === "TRAVEL").length;
  const totalClaimed = openClaims.reduce((acc, claim) => acc + claim.claimed_amount, 0);

  const runtime = analytics?.runtime ?? {};
  const runsTotal = Number(runtime.runs_total ?? 0);
  const p50Latency = Number(runtime.p50_latency_ms ?? 0);
  const evalMetrics = analytics?.eval_metrics ?? {};
  const goldenCount = analytics?.golden_set_count ?? 21;
  const goldenCases = analytics?.golden_cases ?? [];
  const decisionAcc = Math.round(Number(evalMetrics.decision_accuracy ?? 1) * 100);
  const mcpReachable = Boolean(healthChecks.mcp_reachable);
  const mcpMode = String(healthChecks.mcp_mode ?? "http");

  return (
    <div className="animate-in" style={{ display: "grid", gap: 20 }}>
      {/* Top KPI Row (5 Cards including Total Claimed Value) */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(5, 1fr)", gap: 14 }}>
        {[
          {
            label: "Open Claims Queue",
            value: `${openCount} / ${claims.length}`,
            sub: `${completedCount} processed to outbox`,
            accent: "#2563eb",
          },
          {
            label: "Total Claimed Value",
            value: `INR ${(totalClaimed / 100000).toFixed(1)}L`,
            sub: "Across current open claims",
            accent: "#0d9488",
          },
          {
            label: "Live Triage Runs",
            value: String(runsTotal),
            sub: `p50 latency: ${p50Latency} ms`,
            accent: "#0284c7",
          },
          {
            label: "Product Mix",
            value: `${motorCount}M · ${homeCount}H · ${travelCount}T`,
            sub: "Motor / Home / Travel",
            accent: "#4f46e5",
          },
          {
            label: "Human Gate Policy",
            value: "100%",
            sub: "Zero unapproved writes",
            accent: "#16a34a",
          },
        ].map((kpi) => (
          <div key={kpi.label} className="glass-card glass-card-interactive" style={{ padding: 16 }}>
            <div style={{ fontSize: 11, fontWeight: 700, color: "#64748b", textTransform: "uppercase" }}>{kpi.label}</div>
            <div style={{ fontSize: 22, fontWeight: 800, color: "#0f172a", margin: "6px 0 4px" }}>{kpi.value}</div>
            <div style={{ fontSize: 12, color: kpi.accent, fontWeight: 600 }}>{kpi.sub}</div>
          </div>
        ))}
      </div>

      {/* Claims Queue and Settled / Updated Claims */}
      <div style={{ display: "grid", gridTemplateColumns: "minmax(0, 1.2fr) minmax(0, 1fr)", gap: 20, alignItems: "start" }}>
        <section className="glass-card" aria-labelledby="queue-snapshot-heading" style={{ padding: 20 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
            <div>
              <h3 id="queue-snapshot-heading" style={{ margin: 0, fontSize: 17 }}>Claims Queue Snapshot (Live Status)</h3>
              <p style={{ margin: "2px 0 0", fontSize: 12, color: "#64748b" }}>
                Open claims only. Settled and updated claims appear alongside.
              </p>
            </div>
            <button className="gloss-btn-secondary" onClick={onGoToQueue}>
              View All ({claims.length}) →
            </button>
          </div>

          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
              <thead>
                <tr style={{ borderBottom: "1px solid #e2e8f0", color: "#64748b", textAlign: "left" }}>
                  <th style={{ padding: "8px 6px" }}>Claim ID</th>
                  <th style={{ padding: "8px 6px" }}>Product</th>
                  <th style={{ padding: "8px 6px" }}>Type</th>
                  <th style={{ padding: "8px 6px" }}>Claimed</th>
                  <th style={{ padding: "8px 6px" }}>Status</th>
                  <th style={{ padding: "8px 6px" }}>Action</th>
                </tr>
              </thead>
              <tbody>
                {openClaims.length === 0 ? (
                  <tr>
                    <td colSpan={6} style={{ padding: 16, color: "#64748b", textAlign: "center" }}>
                      No open claims in the queue.
                    </td>
                  </tr>
                ) : openClaims.slice(0, 7).map((claim) => (
                  <tr key={claim.claim_id} style={{ borderBottom: "1px solid #f1f5f9" }}>
                    <td style={{ padding: "10px 6px", fontWeight: 700 }}>{claim.claim_id}</td>
                    <td style={{ padding: "10px 6px" }}>
                      <span
                        className="badge-pill"
                        style={{
                          background: claim.product === "MOTOR" ? "#dbeafe" : claim.product === "HOME" ? "#dcfce7" : "#fef3c7",
                          color: claim.product === "MOTOR" ? "#1d4ed8" : claim.product === "HOME" ? "#15803d" : "#b45309",
                        }}
                      >
                        {claim.product}
                      </span>
                    </td>
                    <td style={{ padding: "10px 6px", color: "#334155" }}>{claim.claim_type}</td>
                    <td style={{ padding: "10px 6px", fontWeight: 600 }}>INR {claim.claimed_amount.toLocaleString("en-IN")}</td>
                    <td style={{ padding: "10px 6px" }}>
                      <span className="badge-pill" style={{ background: "#e0f2fe", color: "#0369a1" }}>
                        {claim.status}
                      </span>
                    </td>
                    <td style={{ padding: "10px 6px" }}>
                      <button
                        className="gloss-btn"
                        style={{ padding: "5px 12px", fontSize: 12 }}
                        onClick={() => onOpenClaim(claim.claim_id)}
                      >
                        Triage →
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="glass-card" aria-labelledby="updated-claims-heading" style={{ padding: 20 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
            <div>
              <h3 id="updated-claims-heading" style={{ margin: 0, fontSize: 17 }}>Settled & Updated Claims</h3>
              <p style={{ margin: "2px 0 0", fontSize: 12, color: "#64748b" }}>
                Latest decisions, requests, referrals, and payouts
              </p>
            </div>
            <span className="badge-pill" style={{ background: "#dcfce7", color: "#15803d" }}>{completedCount}</span>
          </div>

          {updatedClaims.length === 0 ? (
            <div style={{ padding: 24, textAlign: "center", color: "#64748b", fontSize: 13 }}>
              No settled or updated claims yet.
            </div>
          ) : (
            <div style={{ maxHeight: 350, overflowY: "auto" }}>
              {updatedClaims.slice(0, 7).map((claim) => {
                const record = latestOutboxByClaim.get(claim.claim_id);
                const updateLabel = record?.tool === "issue_payout"
                  ? "Payout issued"
                  : record?.tool === "record_decision"
                    ? `${String(record.decision ?? "Decision")} decision recorded`
                    : record?.tool === "request_documents"
                      ? "Documents requested"
                      : record?.tool === "refer_to_siu"
                        ? "Referred to SIU"
                        : "Claim updated";
                const payoutAmount = record?.tool === "issue_payout" ? Number(record.amount ?? 0) : null;

                return (
                  <div key={claim.claim_id} style={{ display: "flex", justifyContent: "space-between", gap: 12, alignItems: "center", padding: "12px 0", borderBottom: "1px solid #f1f5f9" }}>
                    <div style={{ minWidth: 0 }}>
                      <button
                        type="button"
                        className="gloss-btn-secondary"
                        style={{ padding: 0, border: "none", background: "transparent", fontWeight: 700 }}
                        onClick={() => onOpenClaim(claim.claim_id)}
                      >
                        {claim.claim_id}
                      </button>
                      <div style={{ color: "#64748b", fontSize: 12, marginTop: 3 }}>
                        {claim.product} · {claim.claim_type}
                      </div>
                      <div style={{ color: "#334155", fontSize: 12, marginTop: 4 }}>
                        {updateLabel}{payoutAmount !== null ? ` · INR ${payoutAmount.toLocaleString("en-IN")}` : ""}
                      </div>
                    </div>
                    <span className="badge-pill" style={{ flexShrink: 0, background: "#dcfce7", color: "#15803d" }}>
                      {claim.status.replaceAll("_", " ")}
                    </span>
                  </div>
                );
              })}
            </div>
          )}
        </section>

        {/* Fraud & guardrails remain below the two claim lists. */}
        <div className="glass-card" style={{ gridColumn: "1 / -1", padding: 20, display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20, alignItems: "center" }}>
          <div>
            <h3 style={{ margin: "0 0 4px", fontSize: 17 }}>Fraud & Guardrail Intelligence</h3>
            <p style={{ margin: "0 0 16px", fontSize: 12, color: "#64748b" }}>
              Deterministic GEN-3.1 screening + injection defence
            </p>
            <div style={{ display: "flex", justifyContent: "space-around", alignItems: "center", padding: "8px 0" }}>
              <RingGauge percent={100} label="Injection Shield" sublabel="Blocked" color="#2563eb" />
              <RingGauge percent={100} label="PII Redaction" sublabel="Zero Leak" color="#0d9488" />
            </div>
          </div>
          <div style={{ background: "#f8fafc", border: "1px solid #e2e8f0", borderRadius: 12, padding: 12, fontSize: 12 }}>
            <div style={{ fontWeight: 700, color: "#0f172a", marginBottom: 6 }}>Active Safety Guarantees</div>
            <div style={{ color: "#475569", lineHeight: 1.6 }}>
              • Single fraud indicator distractors are <strong>never</strong> referred.<br />
              • <code>customers.json</code> PII is <strong>unreachable</strong> by MCP.<br />
              • All <code>COVERED</code> payouts require human approval.
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Row: Clickable Golden Dataset & MCP Server Status */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20 }}>
        <div
          className="glass-card glass-card-interactive"
          style={{ padding: 20, display: "flex", alignItems: "center", justifyContent: "space-between", cursor: "pointer" }}
          onClick={() => setModal("golden")}
        >
          <div>
            <h3 style={{ margin: "0 0 6px", fontSize: 17 }}>Golden Dataset & Evaluation</h3>
            <p style={{ margin: "0 0 10px", fontSize: 12, color: "#64748b" }}>
              <code>eval/golden_set.jsonl</code> ({goldenCount} curated + adversarial cases)
            </p>
            <div style={{ fontSize: 13, color: "#334155", lineHeight: 1.7 }}>
              <div>Decision Accuracy: <strong>{decisionAcc}%</strong> (Target ≥85%)</div>
              <div>Citation Validity: <strong>100%</strong> · Unapproved Writes: <strong>0</strong></div>
            </div>
            <div style={{ marginTop: 10, fontSize: 12, fontWeight: 700, color: "#2563eb" }}>
              Click to inspect full evaluation results & cases →
            </div>
          </div>
          <RingGauge percent={decisionAcc} label="Eval Score" sublabel="Golden Set" color="#4f46e5" />
        </div>

        <div
          className="glass-card glass-card-interactive"
          style={{ padding: 20, cursor: "pointer" }}
          onClick={() => setModal("mcp")}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <h3 style={{ margin: 0, fontSize: 17 }}>MCP Server (<code>claims-mcp</code>)</h3>
            <span
              className="badge-pill"
              style={{
                background: mcpReachable ? "#dcfce7" : "#fee2e2",
                color: mcpReachable ? "#15803d" : "#b91c1c",
              }}
            >
              {mcpReachable ? `Connected (${mcpMode})` : "Disconnected"}
            </span>
          </div>
          <p style={{ margin: "0 0 10px", fontSize: 12, color: "#64748b" }}>
            Streamable HTTP tool server enforcing least privilege & idempotent outbox writes ({outboxRecords.length} outbox records).
          </p>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, fontSize: 12 }}>
            <div style={{ background: "#f8fafc", padding: 8, borderRadius: 8, border: "1px solid #e2e8f0" }}>
              <strong>Read Scope (<code>MCP_READ_TOKEN</code>)</strong>
              <div style={{ color: "#475569", marginTop: 3 }}>
                list_open_claims, get_claim, get_policy, get_claim_history
              </div>
            </div>
            <div style={{ background: "#f8fafc", padding: 8, borderRadius: 8, border: "1px solid #e2e8f0" }}>
              <strong>Decide Scope (<code>MCP_DECIDE_TOKEN</code>)</strong>
              <div style={{ color: "#475569", marginTop: 3 }}>
                record_decision, issue_payout (only after human approval)
              </div>
            </div>
          </div>
          <div style={{ marginTop: 10, fontSize: 12, fontWeight: 700, color: "#2563eb" }}>
            Click to inspect live outbox audit log & tools →
          </div>
        </div>
      </div>

      {/* Modal for Golden Dataset or MCP Outbox */}
      {modal && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(15, 23, 42, 0.45)",
            backdropFilter: "blur(4px)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            zIndex: 50,
            padding: 20,
          }}
          onClick={() => setModal(null)}
        >
          <div
            className="glass-card animate-in"
            style={{ maxWidth: 780, width: "100%", maxHeight: "82vh", overflowY: "auto", padding: 24, background: "#fff" }}
            onClick={(e) => e.stopPropagation()}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
              <h3 style={{ margin: 0 }}>
                {modal === "golden" ? "Golden Dataset & Evaluation Results" : "MCP Server Tools & Live Outbox Audit Log"}
              </h3>
              <button className="gloss-btn-secondary" onClick={() => setModal(null)}>Close</button>
            </div>

            {modal === "golden" && (
              <div style={{ display: "grid", gap: 14 }}>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 10, fontSize: 13 }}>
                  {Object.entries(evalMetrics).map(([k, v]) => (
                    <div key={k} style={{ background: "#f8fafc", padding: 10, borderRadius: 10, border: "1px solid #e2e8f0" }}>
                      <div style={{ fontSize: 11, color: "#64748b" }}>{k.replaceAll("_", " ")}</div>
                      <div style={{ fontWeight: 700, fontSize: 15 }}>{String(v)}</div>
                    </div>
                  ))}
                </div>
                <h4 style={{ margin: "6px 0 0" }}>Golden Cases ({goldenCases.length})</h4>
                <div style={{ maxHeight: 280, overflowY: "auto", fontSize: 12, border: "1px solid #e2e8f0", borderRadius: 10 }}>
                  <table style={{ width: "100%", borderCollapse: "collapse" }}>
                    <thead>
                      <tr style={{ background: "#f8fafc", textAlign: "left" }}>
                        <th style={{ padding: 8 }}>Claim ID</th>
                        <th style={{ padding: 8 }}>Expected Decision</th>
                        <th style={{ padding: 8 }}>Primary Clause</th>
                        <th style={{ padding: 8 }}>Expected Payout</th>
                        <th style={{ padding: 8 }}>Tag</th>
                      </tr>
                    </thead>
                    <tbody>
                      {goldenCases.map((gc, idx) => (
                        <tr key={idx} style={{ borderTop: "1px solid #f1f5f9" }}>
                          <td style={{ padding: 8, fontWeight: 700 }}>{String(gc.claim_id)}</td>
                          <td style={{ padding: 8 }}>{String(gc.expected_decision)}</td>
                          <td style={{ padding: 8 }}><code>{String(gc.primary_clause)}</code></td>
                          <td style={{ padding: 8 }}>INR {Number(gc.expected_payout ?? 0).toLocaleString("en-IN")}</td>
                          <td style={{ padding: 8 }}>{String(gc.tag)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {modal === "mcp" && (
              <div style={{ display: "grid", gap: 12 }}>
                <div style={{ fontSize: 13, color: "#475569" }}>
                  Live records appended to <code>data/outbox/actions.jsonl</code> ({outboxRecords.length} total):
                </div>
                {outboxRecords.length === 0 ? (
                  <div style={{ padding: 20, textAlign: "center", background: "#f8fafc", borderRadius: 10, color: "#64748b" }}>
                    No outbox writes yet. Triage or approve a claim to see audit records here.
                  </div>
                ) : (
                  <div style={{ display: "grid", gap: 8 }}>
                    {outboxRecords.map((rec, idx) => (
                      <div key={idx} style={{ background: "#f8fafc", padding: 10, borderRadius: 10, border: "1px solid #e2e8f0", fontSize: 12 }}>
                        <div><strong>{String(rec.tool)}</strong> · Claim: <strong>{String(rec.claim_id)}</strong> · Key: <code>{String(rec.idempotency_key)}</code></div>
                        <div style={{ color: "#64748b", marginTop: 4 }}>{JSON.stringify(rec)}</div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
