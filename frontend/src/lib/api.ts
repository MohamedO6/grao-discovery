import type {
  Asset,
  Document,
  Constraint,
  RunLog,
  AgentTraceEvent,
} from "./types";
export interface DashboardState {
  assets: Asset[];
  documents: Document[];
  constraints: Constraint[];
  traces: AgentTraceEvent[];
  power_budget_kw: number;
  solar_enabled: boolean;
  llm_mode: string;
  llm_label: string;
  llm_fallback_reason: string;
  latest_run: RunLog | null;
  baseline_run: RunLog | null;
  latest_discovered_run: RunLog | null;
}
export interface BenchmarkRow {
  mode: string;
  name: string;
  precision: number;
  recall: number;
  trap_rejection_rate: number;
  unapproved_critical_admissions: number;
  executable_first_time_rate: number;
  oracle_hard_constraint_violations: number | null;
  avg_latency_ms: number;
  solver_status: string;
}
export interface Benchmark {
  benchmark_mode: string;
  fixture_count: number;
  rows: BenchmarkRow[];
  methodology: string;
}
export async function request<T>(path: string, body?: unknown): Promise<T> {
  const form = body instanceof FormData;
  const res = await fetch("/api" + path, {
    method: body === undefined ? "GET" : "POST",
    headers:
      body !== undefined && !form
        ? { "Content-Type": "application/json" }
        : undefined,
    body: body === undefined ? undefined : form ? body : JSON.stringify(body),
    cache: "no-store",
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(
      typeof error.detail === "string"
        ? error.detail
        : JSON.stringify(error.detail),
    );
  }
  return res.json();
}
export type Action = (path: string, body?: unknown) => Promise<void>;
export const shortHash = (hash?: string) =>
  hash ? hash.slice(0, 12) : "awaiting snapshot";
export const assetColors = [
  "#38BDF8",
  "#10B981",
  "#F59E0B",
  "#64748B",
  "#A3E635",
  "#14B8A6",
];
