import React, { useState } from "react";
import { askPolicyQuestion } from "../services/api";
import type { PolicyChatResponse } from "../types/contracts";

interface Message {
  id: string;
  role: "user" | "assistant";
  text: string;
  citations?: string[];
  sources?: string[];
  guardCodes?: string[];
}

const suggestedQuestions = [
  "What does MOTOR-4.2 exclude?",
  "What happens when claim documents are missing?",
  "When should a claim be referred to SIU?",
  "CLM-20260003: what happened, and is there a handler remark?",
  "What are our decision accuracy and exact payout accuracy?",
];

interface Props {
  embedded?: boolean;
}

export const PolicyChatView: React.FC<Props> = ({ embedded = false }) => {
  const [sessionId] = useState(() => `policy-chat-${Date.now()}-${Math.random().toString(36).slice(2)}`);
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [claimContext, setClaimContext] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submitQuestion = async (event: React.FormEvent) => {
    event.preventDefault();
    const cleanQuestion = question.trim();
    if (!cleanQuestion || pending) return;
    const explicitClaimId = cleanQuestion.match(/\bCLM-\d+\b/i)?.[0].toUpperCase() ?? null;
    const activeClaimId = explicitClaimId ?? claimContext ?? undefined;
    if (explicitClaimId) setClaimContext(explicitClaimId);

    setMessages((current) => [...current, {
      id: `${Date.now()}-${Math.random().toString(36).slice(2)}-user`,
      role: "user",
      text: cleanQuestion,
    }]);
    setQuestion("");
    setPending(true);
    setError(null);

    try {
      const response: PolicyChatResponse = await askPolicyQuestion(cleanQuestion, sessionId, activeClaimId);
      setMessages((current) => [...current, {
        id: `${Date.now()}-${Math.random().toString(36).slice(2)}-assistant`,
        role: "assistant",
        text: response.answer,
        citations: response.cited_clauses,
        sources: response.sources,
        guardCodes: response.guard_codes,
      }]);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Unable to answer this question.");
    } finally {
      setPending(false);
    }
  };

  return (
    <section
      className={embedded ? "" : "glass-card animate-in"}
      aria-labelledby={embedded ? undefined : "policy-chat-heading"}
      style={{ padding: embedded ? 14 : 24, display: "grid", gap: embedded ? 10 : 14, minHeight: 0, height: embedded ? "100%" : undefined }}
    >
      {!embedded && (
        <header>
          <h2 id="policy-chat-heading" style={{ margin: 0, fontSize: 20 }}>Claims & Policy Assistant</h2>
          <p style={{ margin: "5px 0 0", color: "#64748b", fontSize: 13 }}>
            Ask about policy clauses, claim history, handler remarks, payouts, or evaluation metrics.
          </p>
        </header>
      )}

      {messages.length === 0 ? (
          <div style={{ padding: embedded ? "18px 12px" : "30px 20px", textAlign: "center", border: "1px dashed #cbd5e1", borderRadius: 12, color: "#64748b" }}>
          Start with a policy question, a claim ID, or a metrics question. Answers show the records they used.
        </div>
      ) : (
        <div aria-live="polite" style={{ display: "grid", gap: 12, maxHeight: embedded ? 280 : 420, overflowY: "auto", padding: 2 }}>
          {messages.map((message) => (
            <article key={message.id} style={{ justifySelf: message.role === "user" ? "end" : "start", maxWidth: "min(760px, 92%)", padding: 14, borderRadius: 12, background: message.role === "user" ? "#e8f1ff" : "#ffffff", border: "1px solid #e2e8f0" }}>
              <div style={{ color: "#64748b", fontSize: 11, fontWeight: 700, textTransform: "uppercase", marginBottom: 5 }}>
                {message.role === "user" ? "You" : "Claims & policy assistant"}
              </div>
              <div style={{ color: "#1e293b", fontSize: 14, lineHeight: 1.6, whiteSpace: "pre-wrap" }}>{message.text}</div>
              {Boolean(message.citations?.length) && (
                <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginTop: 10 }}>
                  {message.citations?.map((clause) => (
                    <span key={clause} className="badge-pill" style={{ background: "#e8f5ee", color: "#17633a" }}>{clause}</span>
                  ))}
                </div>
              )}
              {Boolean(message.sources?.length) && (
                <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginTop: 8 }}>
                  {message.sources?.map((source) => (
                    <span key={source} className="badge-pill" style={{ background: "#f1f5f9", color: "#475569" }}>{source}</span>
                  ))}
                </div>
              )}
              {message.guardCodes?.includes("pii_redacted") && (
                <div style={{ color: "#64748b", fontSize: 11, marginTop: 8 }}>Personal information was redacted before retrieval.</div>
              )}
            </article>
          ))}
          {pending && <div role="status" style={{ color: "#64748b", fontSize: 13 }}>Searching policy wording…</div>}
        </div>
      )}

      {error && <div role="alert" style={{ color: "#b91c1c", fontSize: 13 }}>{error}</div>}

      <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
        {suggestedQuestions.map((suggestion) => (
          <button key={suggestion} type="button" className="gloss-btn-secondary" style={{ padding: "7px 10px", fontSize: 12 }} onClick={() => setQuestion(suggestion)}>
            {suggestion}
          </button>
        ))}
      </div>

      {claimContext && (
        <div style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 12, color: "#475569" }}>
          <span>Claim context: <strong>{claimContext}</strong></span>
          <button type="button" className="gloss-btn-secondary" style={{ padding: "4px 8px", fontSize: 11 }} onClick={() => setClaimContext(null)}>
            Clear
          </button>
        </div>
      )}

      <form onSubmit={submitQuestion} style={{ display: "flex", gap: 10, alignItems: "stretch" }}>
        <input
          aria-label="Ask about a policy clause"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="Ask a question about a clause or claim rule…"
          style={{ flex: 1, minWidth: 0, padding: "11px 12px", borderRadius: 10, border: "1px solid #cbd5e1", font: "inherit" }}
        />
        <button type="submit" className="gloss-btn" disabled={pending || !question.trim()}>
          {pending ? "Searching…" : "Ask"}
        </button>
      </form>
    </section>
  );
};
