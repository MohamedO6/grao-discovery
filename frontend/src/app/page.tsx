"use client";
import { useCallback, useEffect, useState } from "react";
import {
  Network,
  Files,
  Workflow,
  ChartNoAxesGantt,
  ShieldCheck,
  FlaskConical,
  ChevronRight,
  AlertTriangle,
  X,
} from "lucide-react";
import { request, DashboardState } from "@/lib/api";
import type { AgentTraceEvent, Constraint } from "@/lib/types";
import TopCommandBar from "@/components/TopCommandBar";
import FactoryTopology from "@/components/FactoryTopology";
import DocumentCenter from "@/components/DocumentCenter";
import AgentArena from "@/components/AgentArena";
import ScheduleSimulator from "@/components/ScheduleSimulator";
import CertificateModal from "@/components/CertificateModal";
import AblationLab from "@/components/AblationLab";
const tabs = [
  { name: "Plant overview", icon: Network },
  { name: "Documents & evidence", icon: Files },
  { name: "Discovery & HIL", icon: Workflow },
  { name: "Schedule & chaos", icon: ChartNoAxesGantt },
  { name: "Decision certificate", icon: ShieldCheck },
  { name: "Ablation lab", icon: FlaskConical },
];
export default function Home() {
  const [state, setState] = useState<DashboardState | null>(null),
    [tab, setTab] = useState(0),
    [busy, setBusy] = useState(""),
    [error, setError] = useState(""),
    [connected, setConnected] = useState(false),
    [slot, setSlot] = useState(0),
    [evidence, setEvidence] = useState<Constraint | null>(null);
  const refresh = useCallback(async () => {
    setState(await request<DashboardState>("/state"));
  }, []);
  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "instant" });
  }, [tab]);
  useEffect(() => {
    void refresh().catch((e) => setError(e.message));
    const events = new EventSource("/api/events/stream");
    events.onopen = () => setConnected(true);
    events.onerror = () => setConnected(false);
    events.addEventListener("trace", (e) => {
      const trace: AgentTraceEvent = JSON.parse((e as MessageEvent).data);
      setState((s) =>
        s
          ? {
              ...s,
              traces: [
                ...s.traces.filter((t) => t.id !== trace.id),
                trace,
              ].slice(-300),
            }
          : s,
      );
    });
    const update = () => void refresh().catch((e) => setError(e.message));
    events.addEventListener("run", update);
    events.addEventListener("state", update);
    return () => events.close();
  }, [refresh]);
  const act = useCallback(
    async (path: string, body?: unknown) => {
      setBusy(path);
      setError("");
      try {
        await request(path, body ?? {});
        await refresh();
        if (path === "/discover") setTab(2);
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      } finally {
        setBusy("");
      }
    },
    [refresh],
  );
  function showEvidence(c: Constraint) {
    setEvidence(c);
    setTab(1);
  }
  if (!state)
    return (
      <main className="loading-screen">
        <div className="brand-mark">
          <Network size={30} />
        </div>
        <h1>GRAO DISCOVERY</h1>
        <p>{error || "Connecting to the plant intelligence service…"}</p>
        {error && (
          <button
            onClick={() =>
              void refresh()
                .then(() => setError(""))
                .catch((e) => setError(e.message))
            }
          >
            Retry connection
          </button>
        )}
        <code>Backend: 127.0.0.1:8000</code>
      </main>
    );
  return (
    <div className="app-shell">
      <TopCommandBar
        state={state}
        busy={busy}
        act={act}
        connected={connected}
      />
      <nav className="main-nav" aria-label="Control center views">
        {tabs.map((t, i) => (
          <button
            key={t.name}
            className={tab === i ? "active" : ""}
            onClick={() => setTab(i)}
          >
            <t.icon size={16} />
            {t.name}
            {i === 2 &&
              state.constraints.some(
                (c) => c.approval_status === "pending",
              ) && (
                <span className="nav-count">
                  {
                    state.constraints.filter(
                      (c) => c.approval_status === "pending",
                    ).length
                  }
                </span>
              )}
          </button>
        ))}
      </nav>
      <main className="workspace">
        <div className="breadcrumb">
          OPERATIONS <ChevronRight size={11} />
          <span>{tabs[tab].name.toUpperCase()}</span>
          <span className="workspace-id">WORKSPACE / LINE-01</span>
        </div>
        {error && (
          <div role="alert" className="error-banner">
            <AlertTriangle size={16} />
            {error}
            <button aria-label="Dismiss error" onClick={() => setError("")}>
              <X size={14} />
            </button>
          </div>
        )}
        {busy && (
          <div className="progress-line" role="status">
            {busy === "/discover"
              ? "Discovering source rules and auditing evidence…"
              : "Applying change, solving, and independently verifying…"}
          </div>
        )}
        {tab === 0 && (
          <FactoryTopology state={state} slot={slot} setSlot={setSlot} />
        )}
        {tab === 1 && (
          <DocumentCenter
            state={state}
            act={act}
            busy={busy}
            evidence={evidence}
          />
        )}
        {tab === 2 && (
          <AgentArena
            state={state}
            act={act}
            busy={busy}
            onEvidence={showEvidence}
          />
        )}
        {tab === 3 && <ScheduleSimulator state={state} act={act} busy={busy} />}
        {tab === 4 && <CertificateModal run={state.latest_run} />}
        {tab === 5 && <AblationLab />}
      </main>
      <footer>
        <span>
          <i className="status-dot green" />
          GRAO DISCOVERY{" "}
          <span className="muted">
            / NEURO-SYMBOLIC INDUSTRIAL INTELLIGENCE
          </span>
        </span>
        <span>
          AGENTS DISCOVER <b>→</b> MATH SOLVES <b>→</b> CODE VERIFIES
        </span>
        <span className="muted">LOCAL ENGINEER DEMO / v1.0</span>
      </footer>
    </div>
  );
}
