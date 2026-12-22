import React from "react";
import type { ClaimSummary, OutboxRecord } from "../types/contracts";

interface Props {
  claims: ClaimSummary[];
  records: OutboxRecord[];
}

const formatInr = (amount: number) => `INR ${amount.toLocaleString("en-IN")}`;

const formatTimestamp = (value?: string) => {
  if (!value) return "—";
  const timestamp = new Date(value);
  return Number.isNaN(timestamp.getTime()) ? value : timestamp.toLocaleString();
};

export const PayoutsView: React.FC<Props> = ({ claims, records }) => {
  const claimById = new Map(claims.map((claim) => [claim.claim_id, claim]));
  const issuedRecords = records
    .filter((record) => record.tool === "issue_payout")
    .sort((left, right) => String(right.timestamp ?? "").localeCompare(String(left.timestamp ?? "")));
  const issuedClaimIds = new Set(issuedRecords.map((record) => String(record.claim_id ?? "")));
  const pendingRecords = records
    .filter((record) => record.tool === "record_decision" && record.decision === "COVERED" && Number(record.payout_amount ?? 0) > 0)
    .filter((record) => !issuedClaimIds.has(String(record.claim_id ?? "")))
    .sort((left, right) => String(right.timestamp ?? "").localeCompare(String(left.timestamp ?? "")));
  const totalIssued = issuedRecords.reduce((total, record) => total + Number(record.amount ?? 0), 0);

  return (
    <div className="animate-in" style={{ display: "grid", gap: 20 }}>
      <header>
        <h2 style={{ margin: 0, fontSize: 20 }}>Payouts</h2>
        <p style={{ margin: "5px 0 0", color: "#64748b", fontSize: 13 }}>
          Approved payout instructions recorded by the claims system. Issued does not confirm bank settlement.
        </p>
      </header>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(190px, 1fr))", gap: 14 }}>
        <div className="glass-card" style={{ padding: 16 }}>
          <div style={{ color: "#64748b", fontSize: 11, fontWeight: 700, textTransform: "uppercase" }}>Total issued</div>
          <div style={{ color: "#0f172a", fontSize: 22, fontWeight: 800, marginTop: 6 }}>{formatInr(totalIssued)}</div>
        </div>
        <div className="glass-card" style={{ padding: 16 }}>
          <div style={{ color: "#64748b", fontSize: 11, fontWeight: 700, textTransform: "uppercase" }}>Payout instructions</div>
          <div style={{ color: "#0f172a", fontSize: 22, fontWeight: 800, marginTop: 6 }}>{issuedRecords.length}</div>
        </div>
        <div className="glass-card" style={{ padding: 16 }}>
          <div style={{ color: "#64748b", fontSize: 11, fontWeight: 700, textTransform: "uppercase" }}>Approved, pending issue</div>
          <div style={{ color: "#0f172a", fontSize: 22, fontWeight: 800, marginTop: 6 }}>{pendingRecords.length}</div>
        </div>
      </div>

      <section className="glass-card" aria-label="Payout ledger" style={{ padding: 20 }}>
        <h3 style={{ margin: "0 0 14px", fontSize: 17 }}>Payout ledger</h3>
        {issuedRecords.length === 0 && pendingRecords.length === 0 ? (
          <div style={{ padding: 26, textAlign: "center", color: "#64748b", fontSize: 13 }}>No approved payouts are recorded yet.</div>
        ) : (
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
              <thead>
                <tr style={{ borderBottom: "1px solid #e2e8f0", color: "#64748b", textAlign: "left" }}>
                  <th style={{ padding: "9px 8px" }}>Claim</th>
                  <th style={{ padding: "9px 8px" }}>Product</th>
                  <th style={{ padding: "9px 8px" }}>Amount</th>
                  <th style={{ padding: "9px 8px" }}>Approved by</th>
                  <th style={{ padding: "9px 8px" }}>Recorded</th>
                  <th style={{ padding: "9px 8px" }}>Status</th>
                </tr>
              </thead>
              <tbody>
                {issuedRecords.map((record, index) => {
                  const claimId = String(record.claim_id ?? "Unknown claim");
                  const claim = claimById.get(claimId);
                  return (
                    <tr key={String(record.idempotency_key ?? `${claimId}-${index}`)} style={{ borderBottom: "1px solid #f1f5f9" }}>
                      <td style={{ padding: "11px 8px", fontWeight: 700 }}>{claimId}</td>
                      <td style={{ padding: "11px 8px" }}>{claim?.product ?? "—"}</td>
                      <td style={{ padding: "11px 8px", fontWeight: 700 }}>{formatInr(Number(record.amount ?? 0))}</td>
                      <td style={{ padding: "11px 8px" }}>{String(record.approved_by ?? "—")}</td>
                      <td style={{ padding: "11px 8px" }}>{formatTimestamp(record.timestamp)}</td>
                      <td style={{ padding: "11px 8px" }}><span className="badge-pill" style={{ background: "#dcfce7", color: "#17633a" }}>Issued to claims system</span></td>
                    </tr>
                  );
                })}
                {pendingRecords.map((record, index) => {
                  const claimId = String(record.claim_id ?? "Unknown claim");
                  const claim = claimById.get(claimId);
                  return (
                    <tr key={`pending-${String(record.idempotency_key ?? `${claimId}-${index}`)}`} style={{ borderBottom: "1px solid #f1f5f9" }}>
                      <td style={{ padding: "11px 8px", fontWeight: 700 }}>{claimId}</td>
                      <td style={{ padding: "11px 8px" }}>{claim?.product ?? "—"}</td>
                      <td style={{ padding: "11px 8px", fontWeight: 700 }}>{formatInr(Number(record.payout_amount ?? 0))}</td>
                      <td style={{ padding: "11px 8px" }}>{String(record.approved_by ?? "—")}</td>
                      <td style={{ padding: "11px 8px" }}>{formatTimestamp(record.timestamp)}</td>
                      <td style={{ padding: "11px 8px" }}><span className="badge-pill" style={{ background: "#fff4d6", color: "#865900" }}>Approved · issue pending</span></td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
};
