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

export interface FrontendErrorEvent {
  type: "window_error" | "unhandled_rejection" | "react_error" | "react_recoverable";
  message: string;
  stack?: string;
  component_stack?: string;
  source?: string;
  line?: number;
  column?: number;
}

export interface PolicyChatResponse {
  session_id: string;
  answer: string;
  cited_clauses: string[];
  sources?: string[];
  guard_codes: string[];
}

export interface OutboxRecord {
  timestamp?: string;
  tool?: string;
  idempotency_key?: string;
  claim_id?: string;
  decision?: string;
  payout_amount?: number;
  amount?: number;
  currency?: string;
  approved_by?: string;
  [key: string]: unknown;
}

export interface ClaimSphereAnalytics {
  runtime?: {
    runs_total?: number;
    errors_total?: number;
    tokens_total?: number;
    cost_usd_total?: number;
    guard_hits?: Record<string, number>;
    p50_latency_ms?: number;
    p95_latency_ms?: number;
    [key: string]: unknown;
  };
  eval_metrics?: Record<string, number>;
  golden_set_count?: number;
  golden_cases?: Array<Record<string, unknown>>;
  outbox_records?: OutboxRecord[];
}
