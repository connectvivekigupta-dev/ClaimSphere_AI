export type Decision = "COVERED" | "NOT_COVERED" | "NEEDS_INFO" | "REFER_SIU";
export type TriageStatus =
  | "awaiting_approval"
  | "recorded"
  | "rejected"
  | "referred"
  | "info_requested"
  | "halted";

export interface ClauseHit {
  clause_id: string;
  title: string;
  text: string;
  score: number;
  source?: string | null;
}

export interface ClaimSummary {
  claim_id: string;
  policy_number: string;
  product: "MOTOR" | "HOME" | "TRAVEL";
  claim_type: string;
  claimed_amount: number;
  incident_date: string;
  reported_date: string;
  status: string;
}

export interface ClaimDetail extends ClaimSummary {
  customer_id: string;
  documents_received: string[];
  claimant_statement: string;
  vehicle?: Record<string, unknown> | null;
  estimate?: Record<string, unknown> | null;
  items?: Array<Record<string, unknown>> | null;
  trip?: Record<string, unknown> | null;
  policy?: Record<string, unknown> | null;
  guard_codes: string[];
}

export interface TraceSpan {
  step: number;
  framework: string;
  node: string;
  summary: string;
  duration_ms: number;
  tokens: number;
  cost_usd: number;
  status: string;
}

export interface TriageResult {
  claim_id: string;
  decision: Decision;
  payout_amount: number;
  primary_clause: string;
  cited_clauses: string[];
  missing_documents: string[];
  fraud_indicators: Array<"a" | "b" | "c">;
  rationale: string;
  status: TriageStatus;
  stop_reason?: string | null;
  thread_id: string;
  tokens: number;
  cost_usd: number;
  latency_ms: number;
  payout_breakdown?: Record<string, unknown> | null;
  guard_codes: string[];
  trace?: TraceSpan[];
}

export interface ApprovalIn {
  approve: boolean;
  reviewer: string;
  note: string;
  payout_override?: number | null;
}

export interface SSEEvent {
  event: string;
  data: Record<string, unknown>;
}
