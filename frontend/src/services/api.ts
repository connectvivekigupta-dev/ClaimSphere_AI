import type {
  ApprovalIn,
  ClaimDetail,
  ClaimSphereAnalytics,
  ClaimSummary,
  ClauseHit,
  PolicyChatResponse,
  SSEEvent,
} from "../types/contracts";

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "";

export async function fetchClaims(): Promise<ClaimSummary[]> {
  const res = await fetch(`${BASE_URL}/claims`);
  if (!res.ok) throw new Error(`Failed to fetch claims: ${res.status}`);
  return res.json();
}

export async function fetchHealth(): Promise<{ status: string; checks: Record<string, unknown> }> {
  const res = await fetch(`${BASE_URL}/health`);
  if (!res.ok) throw new Error(`Health check failed: ${res.status}`);
  return res.json();
}

export async function setBrainMode(llm_mode: string, llm_model?: string): Promise<{ status: string; checks: Record<string, unknown> }> {
  const res = await fetch(`${BASE_URL}/settings/brain`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ llm_mode, llm_model }),
  });
  if (!res.ok) throw new Error(`Failed to switch brain mode: ${res.status}`);
  return res.json();
}

export async function fetchAnalytics(): Promise<ClaimSphereAnalytics> {
  const res = await fetch(`${BASE_URL}/analytics`);
  if (!res.ok) throw new Error(`Analytics fetch failed: ${res.status}`);
  return res.json();
}

export async function askPolicyQuestion(
  question: string,
  sessionId: string,
  claimId?: string,
): Promise<PolicyChatResponse> {
  const res = await fetch(`${BASE_URL}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, session_id: sessionId, claim_id: claimId }),
  });
  if (!res.ok) throw new Error(`Policy chat failed: ${res.status}`);
  return res.json();
}

export async function fetchClaimDetail(claimId: string): Promise<ClaimDetail> {
  const res = await fetch(`${BASE_URL}/claims/${claimId}`);
  if (!res.ok) throw new Error(`Failed to fetch claim ${claimId}: ${res.status}`);
  return res.json();
}

export async function searchPolicies(query: string, product?: string): Promise<ClauseHit[]> {
  const params = new URLSearchParams({ q: query });
  if (product) params.set("product", product);
  const res = await fetch(`${BASE_URL}/policies/search?${params.toString()}`);
  if (!res.ok) throw new Error(`Policy search failed: ${res.status}`);
  return res.json();
}

export async function streamPostSSE(
  path: string,
  body: unknown,
  onEvent: (ev: SSEEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  const res = await fetch(`${BASE_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
    signal,
  });
  if (!res.ok || !res.body) {
    throw new Error(`Stream request failed (${res.status})`);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, "\n");
    const frames = buffer.split("\n\n");
    buffer = frames.pop() ?? "";
    for (const frame of frames) {
      let eventName = "message";
      const dataLines: string[] = [];
      for (const line of frame.split("\n")) {
        if (line.startsWith("event:")) eventName = line.slice(6).trim();
        else if (line.startsWith("data:")) dataLines.push(line.slice(5).trim());
      }
      const dataLine = dataLines.join("\n");
      if (dataLine) {
        try {
          onEvent({ event: eventName, data: JSON.parse(dataLine) });
        } catch {
          onEvent({ event: eventName, data: { raw: dataLine } });
        }
      }
    }
  }
}

export function startTriageStream(
  claimId: string,
  onEvent: (ev: SSEEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  return streamPostSSE(`/claims/${claimId}/triage`, null, onEvent, signal);
}

export function submitApprovalStream(
  threadId: string,
  approval: ApprovalIn,
  onEvent: (ev: SSEEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  return streamPostSSE(`/approvals/${threadId}`, approval, onEvent, signal);
}
