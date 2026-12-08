"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  Network,
  Files,
  Workflow,
  CalendarRange,
  FileCheck2,
  FlaskConical,
  ArrowRight,
  AlertTriangle,
  Check,
  BookOpen,
  RotateCcw,
  X,
  Download,
  LoaderCircle,
} from "lucide-react";
import { request, DashboardState, shortHash } from "@/lib/api";
import type { AgentTraceEvent, Constraint } from "@/lib/types";
import BrandMark from "@/components/BrandMark";
import WorkspaceDialogs from "@/components/WorkspaceDialogs";
import TopCommandBar from "@/components/TopCommandBar";
import FactoryTopology from "@/components/FactoryTopology";
import DocumentCenter from "@/components/DocumentCenter";
import AgentArena from "@/components/AgentArena";
import ScheduleSimulator from "@/components/ScheduleSimulator";
import CertificateModal from "@/components/CertificateModal";
import AblationLab from "@/components/AblationLab";
const tabs = [
  {
    key: "overview",
    name: "Plant overview",
    icon: Network,
    group: "Workspace",
  },
  { key: "documents", name: "Documents & evidence", icon: Files },
  { key: "review", name: "Rule review", icon: Workflow },
  { key: "schedule", name: "Shift schedule", icon: CalendarRange },
  {
    key: "certificate",
    name: "Decision record",
    icon: FileCheck2,
    group: "Assurance",
  },
  { key: "benchmarks", name: "Benchmark lab", icon: FlaskConical },
];
export default function Home() {
  const [state, setState] = useState<DashboardState | null>(null),
    [tab, setTab] = useState("overview"),
    [busy, setBusy] = useState(""),
    [error, setError] = useState(""),
    [connected, setConnected] = useState(false),
    [slot, setSlot] = useState(0),
    [evidence, setEvidence] = useState<Constraint | null>(null),
    [menu, setMenu] = useState(false),
    [dialog, setDialog] = useState<"help" | "reset" | null>(null),
    [notice, setNotice] = useState("");
  const errorRef = useRef<HTMLDivElement>(null),
    mutation = useRef(false),
    menuRef = useRef<HTMLDivElement>(null);
  const refresh = useCallback(async () => {
    setState(await request<DashboardState>("/state"));
  }, []);
  const navigate = useCallback((key: string) => {
    if (tabs.some((t) => t.key === key)) {
      window.location.hash = key;
      setTab(key);
      setMenu(false);
    }
  }, []);
  useEffect(() => {
    const sync = () =>
      setTab(
        tabs.some((t) => t.key === window.location.hash.slice(1))
          ? window.location.hash.slice(1)
          : "overview",
      );
    sync();
    window.addEventListener("hashchange", sync);
    return () => window.removeEventListener("hashchange", sync);
  }, []);
  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "instant" });
  }, [tab]);
  useEffect(() => {
    if (error) errorRef.current?.focus();
  }, [error]);
  useEffect(() => {
    if (!notice) return;
    const timer = setTimeout(() => setNotice(""), 6000);
    return () => clearTimeout(timer);
  }, [notice]);
  useEffect(() => {
    if (!menu) return;
    const opener = document.activeElement as HTMLElement | null;
    const panel = menuRef.current;
    panel?.querySelector<HTMLElement>("button,a")?.focus();
    function keys(e: KeyboardEvent) {
      if (e.key === "Escape") {
        setMenu(false);
        return;
      }
      if (e.key === "Tab" && panel) {
        const items = Array.from(
          panel.querySelectorAll<HTMLElement>("button,a[href]"),
        );
        const first = items[0],
          last = items[items.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last?.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first?.focus();
        }
      }
    }
    document.addEventListener("keydown", keys);
    return () => {
      document.removeEventListener("keydown", keys);
      opener?.focus();
    };
  }, [menu]);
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
      if (mutation.current) return;
      mutation.current = true;
      setBusy(path);
      setError("");
      setNotice("");
      try {
        await request(path, body ?? {});
        await refresh();
        if (path === "/discover") {
          navigate("review");
          setNotice(
            "Discovery finished. Review the evidence before approving rules.",
          );
        } else if (path.includes("/review"))
          setNotice("Review saved. The schedule has been recalculated.");
        else if (path === "/documents")
          setNotice(
            "PDF added to the document register. Run discovery to extract its rules.",
          );
        else if (path === "/demo/reset") {
          setEvidence(null);
          setSlot(0);
          navigate("overview");
          setNotice("Demo reset. The starting plan is ready.");
        } else if (path === "/runs")
          setNotice(
            "A new decision record is ready. Check its verification results.",
          );
        else
          setNotice("Plant conditions updated and the schedule recalculated.");
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      } finally {
        setBusy("");
        mutation.current = false;
      }
    },
    [refresh, navigate],
  );
  const closeDialog = useCallback(() => setDialog(null), []);
  function showEvidence(c: Constraint) {
    setEvidence(c);
    navigate("documents");
  }
  if (!state)
    return (
      <main className="loading-screen">
        <BrandMark />
        <h1>Your shift, in focus.</h1>
        <p>
          {error
            ? "The workspace could not connect. Check that the local service is running, then try again."
            : "Connecting to the plant workspace…"}
        </p>
        {error ? (
          <button
            className="primary"
            onClick={() =>
              void refresh()
                .then(() => setError(""))
                .catch((e) => setError(e.message))
            }
          >
            Retry connection
          </button>
        ) : (
          <LoaderCircle className="spin" size={24} />
        )}
      </main>
    );
  const pending = state.constraints.filter(
      (c) => c.approval_status === "pending",
    ).length,
    approved = state.constraints.filter(
      (c) => c.approval_status === "approved",
    ).length;
  const run = state.latest_run,
    infeasible = run?.plan.solver_status === "INFEASIBLE",
    compliant = !!run?.verification_against_oracle?.passed;
  const next = !state.constraints.length
    ? {
        title: "The starting plan is missing plant rules.",
        detail:
          "Read the source documents, then discover the operating requirements.",
        button: "Discover plant rules",
        action: () => void act("/discover", {}),
        kind: "initial",
      }
    : pending
      ? {
          title: `${pending} ${pending === 1 ? "rule needs" : "rules need"} your review.`,
          detail:
            "Inspect the source evidence. Each approval recalculates the schedule.",
          button: "Review pending rules",
          action: () => navigate("review"),
          kind: "pending",
        }
      : infeasible
        ? {
            title: "This shift cannot run under the current limits.",
            detail: "Open the diagnosis and inspect the tested repair options.",
            button: "Inspect diagnosis",
            action: () => {
              navigate("schedule");
              window.setTimeout(() => {
                const panel = document.querySelector<HTMLElement>(".diagnosis");
                panel?.scrollIntoView({ block: "center" });
                panel?.focus({ preventScroll: true });
              }, 0);
            },
            kind: "blocked",
          }
        : compliant
          ? {
              title: "The current plan meets all known plant rules.",
              detail: `${approved} reviewed rules. ${run?.verification_against_approved.checks_run} independent checks passed.`,
              button: "Open shift schedule",
              action: () => navigate("schedule"),
              kind: "complete",
            }
          : {
              title: "The current plan still misses plant requirements.",
              detail:
                "Review excluded evidence and the schedule violations before proceeding.",
              button: "Inspect the schedule",
              action: () => navigate("schedule"),
              kind: "blocked",
            };
  return (
    <div className="app-shell">
      <a
        className="skip-link"
        href="#workspace-content"
        onClick={(e) => {
          e.preventDefault();
          document.getElementById("workspace-content")?.focus();
        }}
      >
        Skip to workspace
      </a>
      {menu && (
        <button
          className="nav-scrim"
          aria-label="Close navigation"
          onClick={() => setMenu(false)}
        />
      )}
      <aside
        ref={menuRef}
        className={`sidebar ${menu ? "open" : ""}`}
        aria-label="Main navigation"
        {...(menu ? { role: "dialog", "aria-modal": true } : {})}
      >
        <div className="sidebar-brand">
          <BrandMark />
          <button
            className="icon-button mobile-close"
            aria-label="Close navigation"
            onClick={() => setMenu(false)}
          >
            <X size={18} />
          </button>
        </div>
        <div className="plant-identity">
          <span className="plant-emblem">
            <span />
            <span />
            <span />
          </span>
          <div>
            <strong>Cairo facility</strong>
            <span>Line 01 · Production planning</span>
          </div>
        </div>
        <nav aria-label="Workspace views">
          {tabs.map((t) => (
            <div key={t.key}>
              {t.group && <div className="nav-group">{t.group}</div>}
              <a
                href={"#" + t.key}
                onClick={() => {
                  setTab(t.key);
                  setMenu(false);
                }}
                className={`nav-item ${tab === t.key ? "active" : ""}`}
                aria-current={tab === t.key ? "page" : undefined}
              >
                <t.icon size={18} strokeWidth={1.65} />
                <span>{t.name}</span>
                {t.key === "review" && pending > 0 && (
                  <span className="nav-count">{pending}</span>
                )}
              </a>
            </div>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="field-guide-card">
            <BookOpen size={19} />
            <strong>A good place to start.</strong>
            <p>Take a five-minute walk through the plant.</p>
            <button
              onClick={() => {
                setMenu(false);
                setDialog("help");
              }}
            >
              Open quick start <ArrowRight size={14} />
            </button>
          </div>
          <a
            className="sidebar-download"
            href="/grao-user-guide-ar.pdf"
            download
          >
            <Download size={15} />
            User guide <span>PDF / عربي</span>
          </a>
          <button
            className="reset-link"
            disabled={!!busy}
            onClick={() => {
              setMenu(false);
              setDialog("reset");
            }}
          >
            <RotateCcw size={14} />
            Reset demo
          </button>
          <div className="sidebar-foot">
            <i className="status-dot green" />
            Local plant simulation<span>v1.1</span>
          </div>
        </div>
      </aside>
      <div className="workspace-body" inert={menu}>
        <TopCommandBar
          state={state}
          busy={busy}
          act={act}
          connected={connected}
          title={tabs.find((t) => t.key === tab)?.name || "Plant overview"}
          onMenu={() => setMenu(true)}
          onHelp={() => setDialog("help")}
        />
        <main id="workspace-content" className="workspace" tabIndex={-1}>
          {error && (
            <div
              ref={errorRef}
              tabIndex={-1}
              role="alert"
              className="error-banner"
            >
              <AlertTriangle size={18} />
              <div>
                <strong>The action could not be completed.</strong>
                <p>{error}</p>
              </div>
              <button aria-label="Dismiss error" onClick={() => setError("")}>
                <X size={16} />
              </button>
            </div>
          )}
          <div className={`next-step ${next.kind}`}>
            <span className="next-step-symbol">
              {compliant && !pending ? (
                <Check size={18} />
              ) : infeasible ? (
                <AlertTriangle size={18} />
              ) : (
                <span>
                  {!state.constraints.length ? "1" : pending ? "2" : "3"}
                </span>
              )}
            </span>
            <div>
              <strong>{next.title}</strong>
              <p>{next.detail}</p>
            </div>
            <button disabled={!!busy} onClick={next.action}>
              {next.button}
              <ArrowRight size={15} />
            </button>
          </div>
          {busy && (
            <div className="progress-line" role="status">
              <LoaderCircle className="spin" size={15} />
              {busy === "/discover"
                ? "Reading documents and auditing candidate rules…"
                : "Saving the change, solving and checking the new plan…"}
            </div>
          )}
          {tab === "overview" && (
            <FactoryTopology state={state} slot={slot} setSlot={setSlot} />
          )}
          {tab === "documents" && (
            <DocumentCenter
              state={state}
              act={act}
              busy={busy}
              evidence={evidence}
            />
          )}
          {tab === "review" && (
            <AgentArena
              state={state}
              act={act}
              busy={busy}
              onEvidence={showEvidence}
            />
          )}
          {tab === "schedule" && (
            <ScheduleSimulator state={state} act={act} busy={busy} />
          )}
          {tab === "certificate" && <CertificateModal run={state.latest_run} />}
          {tab === "benchmarks" && <AblationLab />}
        </main>
        <footer className="workspace-footer">
          <span>
            GRAO Discovery<span className="footer-divider">/</span>Engineering
            decisions, with evidence.
          </span>
          <span>
            Snapshot <code>{shortHash(run?.snapshot.snapshot_hash)}</code>
          </span>
        </footer>
      </div>
      {notice && (
        <div className="notice-toast" role="status">
          <Check size={17} />
          <span>{notice}</span>
          <button
            className="icon-button"
            aria-label="Dismiss notification"
            onClick={() => setNotice("")}
          >
            <X size={15} />
          </button>
        </div>
      )}
      <WorkspaceDialogs
        dialog={dialog}
        onClose={closeDialog}
        onReset={() => {
          setDialog(null);
          void act("/demo/reset", {});
        }}
        navigate={navigate}
        busy={!!busy}
      />
    </div>
  );
}
