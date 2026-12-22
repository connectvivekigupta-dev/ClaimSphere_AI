import React, { useState } from "react";
import type { ApprovalIn, TriageResult } from "../types/contracts";

interface Props {
  result: TriageResult;
  onSubmit: (approval: ApprovalIn) => Promise<void>;
  submitting: boolean;
}

export const ApprovalCard: React.FC<Props> = ({ result, onSubmit, submitting }) => {
  const [reviewer, setReviewer] = useState("handler_alice");
  const [note, setNote] = useState("");
  const [overrideAmount, setOverrideAmount] = useState<string>("");
  const [error, setError] = useState<string | null>(null);

  const handleAction = async (approve: boolean) => {
    setError(null);
    if (!reviewer.trim()) {
      setError("Reviewer name is required.");
      return;
    }
    if (!approve && !note.trim()) {
      setError("Rejection requires a reason in the note field.");
      return;
    }
    let parsedOverride: number | null = null;
    if (overrideAmount.trim() !== "") {
      parsedOverride = Number(overrideAmount);
      if (Number.isNaN(parsedOverride) || parsedOverride < 0) {
        setError("Payout override must be a non-negative number.");
        return;
      }
      if (!note.trim()) {
        setError("Editing the payout requires a justification note.");
        return;
      }
    }
    await onSubmit({
      approve,
      reviewer: reviewer.trim(),
      note: note.trim(),
      payout_override: parsedOverride,
    });
  };

  return (
    <div style={{ border: "2px solid #2563eb", borderRadius: 8, padding: 16, marginTop: 16, background: "#eff6ff" }}>
      <h3 style={{ marginTop: 0 }}>Human Approval Required</h3>
      <p>
        Proposed action:{" "}
        <strong>
          {result.decision === "COVERED"
            ? `Record COVERED & issue INR ${result.payout_amount.toLocaleString("en-IN")}`
            : `Record ${result.decision} (INR 0)`}
        </strong>{" "}
        under clause <code>{result.primary_clause}</code>.
      </p>

      <div style={{ display: "grid", gap: 8, maxWidth: 480 }}>
        <label>
          Reviewer Name
          <input
            type="text"
            value={reviewer}
            onChange={(e) => setReviewer(e.target.value)}
            style={{ width: "100%", padding: 6, marginTop: 4 }}
          />
        </label>

        {result.decision === "COVERED" && (
          <label>
            Edit Payout INR (optional; requires note)
            <input
              type="number"
              placeholder={String(result.payout_amount)}
              value={overrideAmount}
              onChange={(e) => setOverrideAmount(e.target.value)}
              style={{ width: "100%", padding: 6, marginTop: 4 }}
            />
          </label>
        )}

        <label>
          Note / Justification
          <textarea
            rows={2}
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder="Required for payout edits or rejections"
            style={{ width: "100%", padding: 6, marginTop: 4 }}
          />
        </label>
      </div>

      {error && <p style={{ color: "#dc2626", fontWeight: 600 }}>{error}</p>}

      <div style={{ display: "flex", gap: 10, marginTop: 12 }}>
        <button disabled={submitting} onClick={() => handleAction(true)} style={{ padding: "8px 16px", background: "#16a34a", color: "#fff", border: "none", borderRadius: 6, cursor: "pointer" }}>
          {submitting ? "Submitting..." : "Approve & Record"}
        </button>
        <button disabled={submitting} onClick={() => handleAction(false)} style={{ padding: "8px 16px", background: "#dc2626", color: "#fff", border: "none", borderRadius: 6, cursor: "pointer" }}>
          Reject (No Write)
        </button>
      </div>
    </div>
  );
};
