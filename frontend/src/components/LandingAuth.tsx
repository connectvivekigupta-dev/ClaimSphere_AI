import React, { useState } from "react";
import { Logo } from "./Logo";

export type UserRole = "admin" | "claims_handler" | "siu_auditor";

export interface AuthSession {
  name: string;
  role: UserRole;
  roleLabel: string;
  token: string;
  scopes: string[];
}

const ROLE_CONFIG: Record<UserRole, { label: string; desc: string; scopes: string[] }> = {
  admin: {
    label: "Admin / Senior Approver",
    desc: "Full access: triage claims, approve/edit/reject payouts, view traces & analytics.",
    scopes: ["claims:read", "policies:read", "claims:write", "claims:decide", "payments:write"],
  },
  claims_handler: {
    label: "Licensed Claims Handler",
    desc: "Review open claims, run AI triage, approve or reject settlements.",
    scopes: ["claims:read", "policies:read", "claims:decide", "payments:write"],
  },
  siu_auditor: {
    label: "SIU Investigator / Auditor",
    desc: "Inspect fraud referrals, audit outbox logs, and review LangGraph/LangChain traces.",
    scopes: ["claims:read", "policies:read", "audit:read"],
  },
};

interface Props {
  onLogin: (session: AuthSession) => void;
}

const TEAM_MEMBERS = ["Vivek Gupta", "Mahesh Shrigiri", "Pranjal Gajbhiye", "Rahul Kumar", "Gaurav Raut", "Custom..."];

export const LandingAuth: React.FC<Props> = ({ onLogin }) => {
  const [selectedMember, setSelectedMember] = useState("Vivek Gupta");
  const [customName, setCustomName] = useState("");
  const [role, setRole] = useState<UserRole>("admin");

  const handleEnter = (e: React.FormEvent) => {
    e.preventDefault();
    const cleanName =
      selectedMember === "Custom..." ? customName.trim() || "Operator" : selectedMember;
    const cfg = ROLE_CONFIG[role];
    const tokenPayload = btoa(
      JSON.stringify({ sub: cleanName, role, scopes: cfg.scopes, iat: Date.now() }),
    ).slice(0, 32);
    onLogin({
      name: cleanName,
      role,
      roleLabel: cfg.label,
      token: `cs_tok_${role}_${tokenPayload}`,
      scopes: cfg.scopes,
    });
  };

  return (
    <div
      style={{
        minHeight: "100vh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: 24,
      }}
    >
      <div
        className="animate-in"
        style={{
          maxWidth: 1040,
          width: "100%",
          display: "grid",
          gridTemplateColumns: "1.15fr 0.85fr",
          gap: 28,
          alignItems: "stretch",
        }}
      >
        {/* Left: Project Identity & Brief */}
        <div className="glass-card" style={{ padding: 36, display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 14, marginBottom: 20 }}>
              <Logo size={48} />
              <div>
                <span className="badge-pill" style={{ background: "#dbeafe", color: "#1d4ed8", marginBottom: 4 }}>
                  Aster General Insurance · Techademy Capstone
                </span>
                <h1 style={{ margin: 0, fontSize: 30, letterSpacing: "-0.02em" }}>ClaimSphere AI</h1>
              </div>
            </div>

            <h2 style={{ fontSize: 19, fontWeight: 600, color: "#1e293b", margin: "0 0 12px" }}>
              Intelligent Agentic Insurance Claims Management Platform
            </h2>
            <p style={{ color: "#475569", lineHeight: 1.65, fontSize: 15, margin: "0 0 24px" }}>
              A complete platform for intelligent claim assessment, policy research, fraud detection and automated
              workflows with human oversight. Powered by <strong>LangGraph</strong>, <strong>LangChain</strong>,{" "}
              <strong>Hybrid RAG</strong>, and scoped <strong>MCP</strong> tools.
            </p>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
              {[
                { title: "Deterministic Rules", desc: "GEN-3.1 fraud & INR settlement math in code" },
                { title: "Hybrid Policy RAG", desc: "BM25 + Dense RRF + citation validation" },
                { title: "Human-in-the-Loop", desc: "Zero payouts without explicit approval" },
                { title: "Guardrails & Traces", desc: "PII redaction, injection shield & LangGraph trace" },
              ].map((item) => (
                <div
                  key={item.title}
                  style={{
                    background: "rgba(248, 250, 252, 0.85)",
                    border: "1px solid #e2e8f0",
                    borderRadius: 12,
                    padding: 12,
                  }}
                >
                  <div style={{ fontWeight: 700, fontSize: 13, color: "#0f172a" }}>{item.title}</div>
                  <div style={{ fontSize: 12, color: "#64748b", marginTop: 3 }}>{item.desc}</div>
                </div>
              ))}
            </div>
          </div>

          <div style={{ marginTop: 24, paddingTop: 16, borderTop: "1px solid #e2e8f0", fontSize: 12, color: "#64748b" }}>
            Products covered: <strong>MOTOR</strong> · <strong>HOME</strong> · <strong>TRAVEL</strong> · Mode:{" "}
            <strong>Light Enterprise UI</strong>
          </div>
        </div>

        {/* Right: Role-Based Token Sign-In */}
        <form className="glass-card" onSubmit={handleEnter} style={{ padding: 32, display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
          <div>
            <h2 style={{ margin: "0 0 6px", fontSize: 20 }}>Session Sign-In</h2>
            <p style={{ margin: "0 0 20px", fontSize: 13, color: "#64748b" }}>
              Select your operational role to issue a scoped session token.
            </p>

            <label style={{ display: "block", fontSize: 13, fontWeight: 600, marginBottom: 14 }}>
              Operator / Team Member
              <select
                value={selectedMember}
                onChange={(e) => setSelectedMember(e.target.value)}
                style={{
                  width: "100%",
                  marginTop: 6,
                  padding: "10px 12px",
                  borderRadius: 10,
                  border: "1px solid #cbd5e1",
                  fontSize: 14,
                  background: "#fff",
                }}
              >
                {TEAM_MEMBERS.map((m) => (
                  <option key={m} value={m}>
                    {m}
                  </option>
                ))}
              </select>
            </label>

            {selectedMember === "Custom..." && (
              <label style={{ display: "block", fontSize: 13, fontWeight: 600, marginBottom: 14 }}>
                Custom Operator Name
                <input
                  type="text"
                  value={customName}
                  onChange={(e) => setCustomName(e.target.value)}
                  placeholder="Enter your name"
                  required
                  style={{
                    width: "100%",
                    marginTop: 6,
                    padding: "10px 12px",
                    borderRadius: 10,
                    border: "1px solid #cbd5e1",
                    fontSize: 14,
                    background: "#fff",
                  }}
                />
              </label>
            )}

            <div style={{ fontSize: 13, fontWeight: 600, marginBottom: 8 }}>Select Role & Token Scope</div>
            <div style={{ display: "grid", gap: 10 }}>
              {(Object.keys(ROLE_CONFIG) as UserRole[]).map((r) => {
                const cfg = ROLE_CONFIG[r];
                const selected = role === r;
                return (
                  <button
                    type="button"
                    key={r}
                    onClick={() => setRole(r)}
                    style={{
                      textAlign: "left",
                      padding: 12,
                      borderRadius: 12,
                      border: selected ? "2px solid #2563eb" : "1px solid #e2e8f0",
                      background: selected ? "rgba(239, 246, 255, 0.9)" : "rgba(255, 255, 255, 0.8)",
                      cursor: "pointer",
                      transition: "all 0.15s ease",
                    }}
                  >
                    <div style={{ fontWeight: 700, fontSize: 14, color: selected ? "#1d4ed8" : "#0f172a" }}>
                      {cfg.label}
                    </div>
                    <div style={{ fontSize: 12, color: "#64748b", marginTop: 3 }}>{cfg.desc}</div>
                  </button>
                );
              })}
            </div>
          </div>

          <button type="submit" className="gloss-btn" style={{ width: "100%", marginTop: 22, padding: "12px 18px" }}>
            Issue Session Token & Enter Platform →
          </button>
        </form>
      </div>
    </div>
  );
};
