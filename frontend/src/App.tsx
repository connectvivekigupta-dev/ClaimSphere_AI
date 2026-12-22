import React, { useEffect, useRef, useState } from "react";
import { AgentTraceView } from "./components/AgentTraceView";
import { ApprovalCard } from "./components/ApprovalCard";
import { ArchitectureFlow } from "./components/ArchitectureFlow";
import { Dashboard } from "./components/Dashboard";
import { FloatingChatAssistant } from "./components/FloatingChatAssistant";
import { LandingAuth, type AuthSession } from "./components/LandingAuth";
import { Logo } from "./components/Logo";
import { MetricsView } from "./components/MetricsView";
import { PayoutsView } from "./components/PayoutsView";
import { PolicyChatView } from "./components/PolicyChatView";
import { TriageStream } from "./components/TriageStream";
import {
  fetchAnalytics,
  fetchClaimDetail,
  fetchClaims,
  fetchHealth,
  searchPolicies,
  setBrainMode,
  startTriageStream,
  submitApprovalStream,
} from "./services/api";
import type { ApprovalIn, ClaimDetail, ClaimSphereAnalytics, ClaimSummary, ClauseHit, SSEEvent, TriageResult } from "./types/contracts";

type TabId = "dashboard" | "claims" | "payouts" | "chat" | "metrics" | "flow" | "traces" | "policies";

export function App() {
  const [session, setSession] = useState<AuthSession | null>(() => {
    try {
      const saved = sessionStorage.getItem("claimsphere_session");
      return saved ? (JSON.parse(saved) as AuthSession) : null;
    } catch {
      return null;
    }
  });
  const [activeTab, setActiveTab] = useState<TabId>("dashboard");

  const [claims, setClaims] = useState<ClaimSummary[]>([]);
  const [healthChecks, setHealthChecks] = useState<Record<string, unknown>>({});
  const [analytics, setAnalytics] = useState<ClaimSphereAnalytics | null>(null);
  const [showToken, setShowToken] = useState(false);
  const [productFilter, setProductFilter] = useState<string>("ALL");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<ClaimDetail | null>(null);
  const [events, setEvents] = useState<SSEEvent[]>([]);
  const [triageResult, setTriageResult] = useState<TriageResult | null>(null);
  const [awaitingThreadId, setAwaitingThreadId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [submittingApproval, setSubmittingApproval] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [policyQuery, setPolicyQuery] = useState("");
  const [policyHits, setPolicyHits] = useState<ClauseHit[]>([]);
  const abortRef = useRef<AbortController | null>(null);

  const refreshWorkspace = () => {
    fetchClaims()
      .then(setClaims)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load claims"));
    fetchHealth()
      .then((h) => setHealthChecks(h.checks ?? {}))
      .catch(() => {});
    fetchAnalytics()
      .then(setAnalytics)
      .catch(() => {});
  };

  useEffect(() => {
    if (!session) return;
    refreshWorkspace();
  }, [session]);

  const handleLogin = (newSession: AuthSession) => {
    sessionStorage.setItem("claimsphere_session", JSON.stringify(newSession));
    setSession(newSession);
    setActiveTab("dashboard");
  };

  const handleLogout = () => {
    sessionStorage.removeItem("claimsphere_session");
    setSession(null);
  };

  const handleSelectClaim = async (claimId: string) => {
    setActiveTab("claims");
    setSelectedId(claimId);
    setEvents([]);
    setTriageResult(null);
    setAwaitingThreadId(null);
    setError(null);
    try {
      const d = await fetchClaimDetail(claimId);
      setDetail(d);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load claim detail");
    }
  };

  const handleStartTriage = async () => {
    if (!selectedId) return;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setLoading(true);
    setEvents([]);
    setTriageResult(null);
    setAwaitingThreadId(null);
    setError(null);

    try {
      await startTriageStream(
        selectedId,
        (ev) => {
          setEvents((prev) => [...prev, ev]);
          if (ev.event === "decision") {
            setTriageResult(ev.data as unknown as TriageResult);
          } else if (ev.event === "approval_required") {
            setAwaitingThreadId(String(ev.data.thread_id));
          } else if (ev.event === "error") {
            setError(String(ev.data.message));
          }
        },
        controller.signal,
      );
    } catch (err) {
      if ((err as Error).name !== "AbortError") {
        setError(err instanceof Error ? err.message : "Triage stream error");
      }
    } finally {
      setLoading(false);
      refreshWorkspace();
    }
  };

  const handleStopTriage = () => {
    abortRef.current?.abort();
    setLoading(false);
  };

  const handleApproval = async (approval: ApprovalIn) => {
    if (!awaitingThreadId) return;
    setSubmittingApproval(true);
    setError(null);
    try {
      await submitApprovalStream(awaitingThreadId, approval, (ev) => {
        setEvents((prev) => [...prev, ev]);
        if (ev.event === "decision") {
          setTriageResult(ev.data as unknown as TriageResult);
          setAwaitingThreadId(null);
        } else if (ev.event === "error") {
          setError(String(ev.data.message));
        }
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Approval failed");
    } finally {
      setSubmittingApproval(false);
      refreshWorkspace();
    }
  };

  const handlePolicySearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!policyQuery.trim()) return;
    const hits = await searchPolicies(policyQuery);
    setPolicyHits(hits);
  };

  if (!session) {
    return <LandingAuth onLogin={handleLogin} />;
  }

  const filteredClaims = productFilter === "ALL" ? claims : claims.filter((c) => c.product === productFilter);

  return (
    <div style={{ display: "grid", gridTemplateColumns: "250px 1fr", minHeight: "100vh" }}>
      {/* Left Sidebar Navigation */}
      <aside
        style={{
          background: "rgba(255, 255, 255, 0.85)",
          backdropFilter: "blur(16px)",
          borderRight: "1px solid #e2e8f0",
          padding: 20,
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
        }}
      >
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 28 }}>
            <Logo size={36} />
            <div>
              <div style={{ fontWeight: 800, fontSize: 16 }}>ClaimSphere AI</div>
              <div style={{ fontSize: 11, color: "#64748b" }}>Aster General Insurance</div>
            </div>
          </div>

          <nav style={{ display: "grid", gap: 6 }}>
            {[
              { id: "dashboard", label: "Dashboard", icon: "📊" },
              { id: "claims", label: `Claims & Triage (${claims.length})`, icon: "📋" },
              { id: "payouts", label: "Payouts", icon: "💸" },
              { id: "chat", label: "Policy Chat", icon: "💬" },
              { id: "metrics", label: "Metrics", icon: "📈" },
              { id: "flow", label: "Project Flow Diagram", icon: "🔀" },
              { id: "traces", label: "LangGraph & Traces", icon: "🧠" },
              { id: "policies", label: "Policy Explorer", icon: "📚" },
            ].map((item) => (
              <button
                key={item.id}
                className={`nav-pill ${activeTab === item.id ? "active" : ""}`}
                onClick={() => setActiveTab(item.id as TabId)}
              >
                <span aria-hidden="true">{item.icon}</span>
                <span>{item.label}</span>
              </button>
            ))}
          </nav>
        </div>

        <div style={{ background: "#f8fafc", border: "1px solid #e2e8f0", borderRadius: 12, padding: 12, fontSize: 12 }}>
          <div style={{ fontWeight: 700, color: "#0f172a" }}>{session.name}</div>
          <div style={{ color: "#2563eb", fontWeight: 600, marginTop: 2 }}>{session.roleLabel}</div>
          <div style={{ color: "#64748b", marginTop: 6, fontSize: 11, wordBreak: "break-all" }}>
            Token:{" "}
            <code>{showToken ? session.token : `${session.token.slice(0, 18)}...`}</code>
            <button
              type="button"
              onClick={() => setShowToken((v) => !v)}
              style={{ marginLeft: 6, border: "none", background: "transparent", color: "#2563eb", cursor: "pointer", fontSize: 11, padding: 0 }}
            >
              {showToken ? "Hide" : "View"}
            </button>
          </div>
          <button
            onClick={handleLogout}
            className="gloss-btn-secondary"
            style={{ width: "100%", marginTop: 10, padding: "6px 10px", fontSize: 12 }}
          >
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div style={{ padding: "22px 28px", overflowY: "auto" }}>
        <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
          <div>
            <h1 style={{ margin: 0, fontSize: 22 }}>
              {activeTab === "dashboard" && "Claims Intelligence Dashboard"}
              {activeTab === "claims" && "Guided Claims Triage Workspace"}
              {activeTab === "payouts" && "Payouts"}
              {activeTab === "chat" && "Policy Chat"}
              {activeTab === "metrics" && "Claims Metrics"}
              {activeTab === "flow" && "System Architecture & End-to-End Flow"}
              {activeTab === "traces" && "LangGraph, LangChain & MCP Traces"}
              {activeTab === "policies" && "Policy Wording Explorer (Hybrid RAG)"}
            </h1>
          </div>
          <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
            <label
              className="badge-pill"
              style={{ background: "#f3e8ff", color: "#6b21a8", gap: 6 }}
            >
              <span>🧠 Brain:</span>
              <select
                aria-label="Brain Mode"
                value={String(healthChecks.llm_mode ?? "fake")}
                onChange={async (e) => {
                  const res = await setBrainMode(e.target.value, String(healthChecks.llm_model ?? "gpt-4o-mini"));
                  setHealthChecks(res.checks ?? {});
                }}
                style={{
                  border: "none",
                  background: "transparent",
                  color: "#6b21a8",
                  fontWeight: 700,
                  fontSize: 12,
                  cursor: "pointer",
                  outline: "none",
                }}
              >
                <option value="fake">FakeLLM ({String(healthChecks.llm_model ?? "gpt-4o-mini")})</option>
                <option value="live">Live LLM ({String(healthChecks.llm_model ?? "gpt-4o-mini")})</option>
              </select>
            </label>
            <span className="badge-pill" style={{ background: "#dcfce7", color: "#15803d" }}>
              Light Mode · Guardrails Active
            </span>
            <span className="badge-pill" style={{ background: "#eff6ff", color: "#1d4ed8" }}>
              Role: {session.role}
            </span>
          </div>
        </header>

        {error && (
          <div style={{ background: "#fee2e2", border: "1px solid #ef4444", padding: 12, borderRadius: 12, marginBottom: 16 }}>
            <strong>Error:</strong> {error}{" "}
            {selectedId && (
              <button className="gloss-btn-secondary" onClick={handleStartTriage} style={{ marginLeft: 10, padding: "4px 10px" }}>
                Retry
              </button>
            )}
          </div>
        )}

        {activeTab === "dashboard" && (
          <Dashboard
            claims={claims}
            healthChecks={healthChecks}
            analytics={analytics}
            onOpenClaim={handleSelectClaim}
            onGoToQueue={() => setActiveTab("claims")}
          />
        )}

        {activeTab === "payouts" && (
          <PayoutsView claims={claims} records={analytics?.outbox_records ?? []} />
        )}

        {activeTab === "chat" && <PolicyChatView />}

        {activeTab === "metrics" && <MetricsView analytics={analytics} />}

        {activeTab === "flow" && <ArchitectureFlow />}

        {activeTab === "traces" && <AgentTraceView result={triageResult} />}

        {activeTab === "policies" && (
          <div className="glass-card animate-in" style={{ padding: 24 }}>
            <h3 style={{ marginTop: 0 }}>Search Aster General Policy Clauses</h3>
            <form onSubmit={handlePolicySearch} style={{ display: "flex", gap: 10, marginBottom: 16 }}>
              <input
                type="text"
                value={policyQuery}
                onChange={(e) => setPolicyQuery(e.target.value)}
                placeholder="e.g. learner licence, jewellery sub-limit, baggage delay, alcohol..."
                style={{ flex: 1, padding: "10px 12px", borderRadius: 10, border: "1px solid #cbd5e1" }}
              />
              <button type="submit" className="gloss-btn">Search Clauses</button>
            </form>
            <div style={{ display: "grid", gap: 10 }}>
              {policyHits.map((h) => (
                <div key={h.clause_id} style={{ padding: 14, background: "#f8fafc", borderRadius: 12, border: "1px solid #e2e8f0" }}>
                  <div style={{ display: "flex", justifyContent: "space-between" }}>
                    <strong>{h.clause_id} — {h.title}</strong>
                    <span className="badge-pill" style={{ background: "#e0e7ff", color: "#3730a3" }}>Score: {h.score}</span>
                  </div>
                  <p style={{ margin: "6px 0 0", fontSize: 13, color: "#334155" }}>{h.text}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === "claims" && (
          <div className="animate-in" style={{ display: "grid", gridTemplateColumns: "340px 1fr", gap: 20 }}>
            <div className="glass-card" style={{ padding: 16 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
                <strong>Open Claims ({filteredClaims.length})</strong>
                <select
                  value={productFilter}
                  onChange={(e) => setProductFilter(e.target.value)}
                  style={{ padding: "4px 8px", borderRadius: 8, border: "1px solid #cbd5e1", fontSize: 12 }}
                >
                  <option value="ALL">All Products</option>
                  <option value="MOTOR">MOTOR</option>
                  <option value="HOME">HOME</option>
                  <option value="TRAVEL">TRAVEL</option>
                </select>
              </div>

              <div style={{ maxHeight: 560, overflowY: "auto", display: "grid", gap: 8 }}>
                {filteredClaims.map((c) => (
                  <button
                    key={c.claim_id}
                    onClick={() => handleSelectClaim(c.claim_id)}
                    style={{
                      textAlign: "left",
                      padding: 12,
                      borderRadius: 12,
                      border: selectedId === c.claim_id ? "2px solid #2563eb" : "1px solid #e2e8f0",
                      background: selectedId === c.claim_id ? "#eff6ff" : "#fff",
                      cursor: "pointer",
                    }}
                  >
                    <div style={{ fontWeight: 700, fontSize: 13 }}>{c.claim_id} · {c.product}</div>
                    <div style={{ fontSize: 12, color: "#475569", marginTop: 2 }}>
                      {c.claim_type} · INR {c.claimed_amount.toLocaleString("en-IN")}
                    </div>
                  </button>
                ))}
              </div>
            </div>

            <div className="glass-card" style={{ padding: 22 }}>
              {!detail ? (
                <div style={{ textAlign: "center", padding: 40, color: "#64748b" }}>
                  Select a claim on the left to inspect its policy details, redacted statement, and run AI triage.
                </div>
              ) : (
                <div>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 12 }}>
                    <div>
                      <h2 style={{ margin: 0 }}>{detail.claim_id} — {detail.product} ({detail.claim_type})</h2>
                      <p style={{ margin: "4px 0 0", fontSize: 13, color: "#475569" }}>
                        Policy: <strong>{detail.policy_number}</strong> · Incident: {detail.incident_date} · Reported: {detail.reported_date}
                      </p>
                    </div>
                    <div style={{ display: "flex", gap: 8 }}>
                      <button className="gloss-btn" disabled={loading} onClick={handleStartTriage}>
                        {loading ? "Running Triage..." : "Start Triage"}
                      </button>
                      {loading && (
                        <button className="gloss-btn-secondary" onClick={handleStopTriage}>
                          Stop
                        </button>
                      )}
                      {triageResult && (
                        <button className="gloss-btn-secondary" onClick={() => setActiveTab("traces")}>
                          View Trace →
                        </button>
                      )}
                    </div>
                  </div>

                  <div style={{ marginTop: 14, display: "flex", flexWrap: "wrap", gap: 6 }}>
                    <span style={{ fontSize: 12, fontWeight: 600, color: "#64748b", alignSelf: "center" }}>Documents:</span>
                    {detail.documents_received.map((doc) => (
                      <span key={doc} className="badge-pill" style={{ background: "#f1f5f9", color: "#334155" }}>
                        {doc}
                      </span>
                    ))}
                  </div>

                  {/* Structured Claim, Policy, Vehicle/Items/Trip & Estimate Details */}
                  <div style={{ marginTop: 14, display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 10, fontSize: 13 }}>
                    <div style={{ background: "#f8fafc", padding: 10, borderRadius: 10, border: "1px solid #e2e8f0" }}>
                      <strong>Claimed Amount:</strong>
                      <div style={{ fontWeight: 700, color: "#0f172a", marginTop: 2 }}>
                        INR {detail.claimed_amount.toLocaleString("en-IN")}
                      </div>
                    </div>
                    {detail.policy && (
                      <>
                        <div style={{ background: "#f8fafc", padding: 10, borderRadius: 10, border: "1px solid #e2e8f0" }}>
                          <strong>Policy Period:</strong>
                          <div style={{ color: "#334155", marginTop: 2 }}>
                            {String(detail.policy.inception_date)} → {String(detail.policy.expiry_date)}
                          </div>
                        </div>
                        <div style={{ background: "#f8fafc", padding: 10, borderRadius: 10, border: "1px solid #e2e8f0" }}>
                          <strong>Sum Insured / IDV:</strong>
                          <div style={{ color: "#334155", marginTop: 2 }}>
                            INR {Number(detail.policy.sum_insured ?? 0).toLocaleString("en-IN")} (Deductible: INR{" "}
                            {Number(detail.policy.deductible ?? 0).toLocaleString("en-IN")})
                          </div>
                        </div>
                      </>
                    )}
                    {detail.vehicle && (
                      <div style={{ background: "#f8fafc", padding: 10, borderRadius: 10, border: "1px solid #e2e8f0" }}>
                        <strong>Vehicle:</strong>
                        <div style={{ color: "#334155", marginTop: 2 }}>
                          {String(detail.vehicle.make_model)} · {String(detail.vehicle.registration)} ({String(detail.vehicle.age_years)} yrs)
                        </div>
                      </div>
                    )}
                    {detail.estimate && (
                      <div style={{ background: "#f8fafc", padding: 10, borderRadius: 10, border: "1px solid #e2e8f0" }}>
                        <strong>Estimate Breakdown:</strong>
                        <div style={{ color: "#334155", marginTop: 2 }}>
                          Parts: INR {Number(detail.estimate.parts ?? 0).toLocaleString("en-IN")} · Labour: INR{" "}
                          {Number(detail.estimate.labour ?? 0).toLocaleString("en-IN")}
                        </div>
                      </div>
                    )}
                    {detail.trip && (
                      <div style={{ background: "#f8fafc", padding: 10, borderRadius: 10, border: "1px solid #e2e8f0" }}>
                        <strong>Trip Details:</strong>
                        <div style={{ color: "#334155", marginTop: 2 }}>
                          {String(detail.trip.destination)}
                          {detail.trip.baggage_delay_hours !== undefined
                            ? ` · Delay: ${String(detail.trip.baggage_delay_hours)} hrs`
                            : ""}
                        </div>
                      </div>
                    )}
                    {detail.items && detail.items.length > 0 && (
                      <div style={{ background: "#f8fafc", padding: 10, borderRadius: 10, border: "1px solid #e2e8f0", gridColumn: "1 / -1" }}>
                        <strong>Claimed Items:</strong>{" "}
                        {detail.items
                          .map((it) => `${String(it.item)} (${String(it.category)}: INR ${Number(it.amount ?? 0).toLocaleString("en-IN")})`)
                          .join(", ")}
                      </div>
                    )}
                  </div>

                  <div style={{ marginTop: 14, background: "#f8fafc", padding: 14, borderRadius: 12, border: "1px solid #e2e8f0" }}>
                    <div style={{ fontSize: 12, fontWeight: 700, color: "#64748b", marginBottom: 4 }}>
                      CLAIMANT STATEMENT (PII-REDACTED & SCREENED)
                    </div>
                    <p style={{ margin: 0, fontSize: 14, lineHeight: 1.6, color: "#1e293b" }}>
                      {detail.claimant_statement}
                    </p>
                  </div>

                  <TriageStream events={events} result={triageResult} loading={loading} />

                  {awaitingThreadId && triageResult && (
                    <ApprovalCard result={triageResult} onSubmit={handleApproval} submitting={submittingApproval} />
                  )}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
      <FloatingChatAssistant />
    </div>
  );
}

export default App;
