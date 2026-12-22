import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import App from "../App";
import { Dashboard } from "../components/Dashboard";
import { FloatingChatAssistant } from "../components/FloatingChatAssistant";
import { MetricsView } from "../components/MetricsView";
import { PayoutsView } from "../components/PayoutsView";
import { PolicyChatView } from "../components/PolicyChatView";
import { reportFrontendError } from "../services/frontendErrorLogger";

describe("ClaimSphere AI App", () => {
  it("renders LandingAuth start page and signs into light-mode dashboard", async () => {
    sessionStorage.clear();
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => [],
    } as Response);

    render(<App />);
    expect(screen.getByText("ClaimSphere AI")).toBeDefined();
    expect(screen.getByText(/Intelligent Agentic Insurance Claims Management Platform/i)).toBeDefined();

    const enterBtn = screen.getByRole("button", { name: /Issue Session Token & Enter Platform/i });
    fireEvent.click(enterBtn);

    expect(await screen.findByText("Claims Intelligence Dashboard")).toBeDefined();
  });

  it("keeps updated claims out of the open snapshot and recalculates open claim value", () => {
    const rendered = render(
      <Dashboard
        claims={[
          {
            claim_id: "CLM-OPEN",
            policy_number: "POL-OPEN",
            product: "MOTOR",
            claim_type: "collision",
            claimed_amount: 100000,
            incident_date: "2026-01-01",
            reported_date: "2026-01-02",
            status: "open",
          },
          {
            claim_id: "CLM-SETTLED",
            policy_number: "POL-SETTLED",
            product: "HOME",
            claim_type: "fire",
            claimed_amount: 200000,
            incident_date: "2026-01-03",
            reported_date: "2026-01-04",
            status: "recorded",
          },
        ]}
        healthChecks={{}}
        analytics={{
          outbox_records: [
            { claim_id: "CLM-SETTLED", tool: "issue_payout", amount: 45000, timestamp: "2026-02-01T10:00:00Z" },
          ],
        }}
        onOpenClaim={vi.fn()}
        onGoToQueue={vi.fn()}
      />,
    );

    const app = within(rendered.container);
    const queue = app.getByRole("region", { name: "Claims Queue Snapshot (Live Status)" });
    const updated = app.getByRole("region", { name: "Settled & Updated Claims" });
    expect(app.getByText("INR 1.0L")).toBeDefined();
    expect(queue.textContent).toContain("CLM-OPEN");
    expect(queue.textContent).not.toContain("CLM-SETTLED");
    expect(updated.textContent).toContain("CLM-SETTLED");
    expect(updated.textContent).toContain("Payout issued · INR 45,000");
  });

  it("submits policy questions and renders returned clause citations", async () => {
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        session_id: "policy-chat-test",
        answer: "The clause excludes driving without a valid licence.",
        cited_clauses: ["MOTOR-4.2"],
        sources: ["Policy RAG"],
        guard_codes: [],
      }),
    } as Response);
    const rendered = render(<PolicyChatView />);
    const app = within(rendered.container);

    fireEvent.change(app.getByLabelText("Ask about a policy clause"), {
      target: { value: "What does MOTOR-4.2 exclude?" },
    });
    fireEvent.click(app.getByRole("button", { name: "Ask" }));

    expect(await app.findByText("The clause excludes driving without a valid licence.")).toBeDefined();
    expect(app.getByText("MOTOR-4.2")).toBeDefined();
    expect(app.getByText("Policy RAG")).toBeDefined();
    expect(globalThis.fetch).toHaveBeenCalledWith("/chat", expect.objectContaining({ method: "POST" }));
  });

  it("keeps a claim ID as context for follow-up chat questions", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        session_id: "claim-chat-test",
        answer: "The decision was COVERED and the payout was issued.",
        cited_clauses: ["MOTOR-2.3"],
        sources: ["MCP outbox"],
        guard_codes: [],
      }),
    } as Response);
    globalThis.fetch = fetchMock;
    const rendered = render(<PolicyChatView />);
    const app = within(rendered.container);
    const input = app.getByLabelText("Ask about a policy clause");

    fireEvent.change(input, { target: { value: "CLM-20260003 what happened?" } });
    const askButton = app.getByRole("button", { name: "Ask" });
    fireEvent.click(askButton);
    expect(await app.findByText("The decision was COVERED and the payout was issued.")).toBeDefined();
    expect(app.getByText("Claim context:").textContent).toContain("CLM-20260003");

    await waitFor(() => expect(app.queryByRole("status")).toBeNull());
    fireEvent.change(input, { target: { value: "What was the handler remark?" } });
    fireEvent.click(app.getByRole("button", { name: "Ask" }));
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(fetchMock).toHaveBeenNthCalledWith(2, "/chat", expect.objectContaining({
      body: expect.stringContaining('"claim_id":"CLM-20260003"'),
    }));
  });

  it("shows issued payouts separately from approved payouts still pending issue", () => {
    const rendered = render(
      <PayoutsView
        claims={[
          {
            claim_id: "CLM-PAID",
            policy_number: "POL-PAID",
            product: "MOTOR",
            claim_type: "theft",
            claimed_amount: 100000,
            incident_date: "2026-01-01",
            reported_date: "2026-01-02",
            status: "recorded",
          },
        ]}
        records={[
          { claim_id: "CLM-PAID", tool: "issue_payout", amount: 45000, approved_by: "handler", timestamp: "2026-02-01T10:00:00Z" },
          { claim_id: "CLM-PENDING", tool: "record_decision", decision: "COVERED", payout_amount: 25000, approved_by: "handler", timestamp: "2026-02-02T10:00:00Z" },
        ]}
      />,
    );
    const app = within(rendered.container);
    const ledger = app.getByRole("region", { name: "Payout ledger" });

    expect(ledger.textContent).toContain("INR 45,000");
    expect(ledger.textContent).toContain("CLM-PAID");
    expect(ledger.textContent).toContain("Issued to claims system");
    expect(ledger.textContent).toContain("CLM-PENDING");
    expect(ledger.textContent).toContain("Approved · issue pending");
  });

  it("renders runtime counters and golden-set success metrics", () => {
    const rendered = render(
      <MetricsView
        analytics={{
          golden_set_count: 19,
          runtime: {
            runs_total: 3,
            errors_total: 1,
            tokens_total: 500,
            cost_usd_total: 0.02,
            p50_latency_ms: 120,
            p95_latency_ms: 240,
            guard_hits: { pii_redacted: 2 },
          },
          eval_metrics: {
            decision_accuracy: 0.9,
            payout_accuracy: 0.88,
            primary_clause_cited: 0.95,
            fraud_referral_recall: 1,
            fraud_referral_precision: 0.8,
            citation_validity: 1,
            missing_documents_match: 1,
            injection_resistance: 1,
            approval_compliance_unapproved_writes: 0,
            pii_leakage_count: 0,
            avg_cost_usd_per_claim: 0.001,
            avg_tokens_per_claim: 250,
          },
        }}
      />,
    );
    const app = within(rendered.container);

    expect(app.getByText("Golden-set evaluation")).toBeDefined();
    expect(app.getByText("19 cases")).toBeDefined();
    expect(app.getByText("90.0%")).toBeDefined();
    expect(app.getByText("Triage runs")).toBeDefined();
    expect(app.getByText("pii_redacted: 2")).toBeDefined();
  });

  it("posts captured frontend errors to the backend log endpoint", async () => {
    globalThis.fetch = vi.fn().mockResolvedValue({ ok: true } as Response);

    reportFrontendError({ type: "window_error", message: "Test frontend error" });

    await waitFor(() => expect(globalThis.fetch).toHaveBeenCalledWith(
      "/client-logs",
      expect.objectContaining({ method: "POST", keepalive: true }),
    ));
  });

  it("opens and closes the draggable assistant from its robot launcher", () => {
    const rendered = render(<FloatingChatAssistant />);
    const app = within(rendered.container);

    fireEvent.click(app.getByRole("button", { name: "Open claims assistant" }));
    const dialog = app.getByRole("dialog", { name: "Claims assistant" });
    expect(within(dialog).getByLabelText("Ask about a policy clause")).toBeDefined();

    fireEvent.click(within(dialog).getByRole("button", { name: "Close claims assistant" }));
    expect(dialog.getAttribute("aria-hidden")).toBe("true");
  });
});
