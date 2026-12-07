import {
  Activity,
  Play,
  ScanLine,
  RotateCcw,
  Sun,
  LoaderCircle,
} from "lucide-react";
import { DashboardState, Action, shortHash } from "@/lib/api";
export default function TopCommandBar({
  state,
  busy,
  act,
  connected,
}: {
  state: DashboardState;
  busy: string;
  act: Action;
  connected: boolean;
}) {
  return (
    <>
      <header className="command-bar">
        <div className="brand">
          <span className="brand-mark">
            <Activity size={21} />
          </span>
          <div>
            GRAO<span className="brand-sub">DISCOVERY</span>
          </div>
          <span className="line-id">LINE / 01</span>
        </div>
        <div className="snapshot">
          <span className="micro">ACTIVE SNAPSHOT</span>
          <code>{shortHash(state.latest_run?.snapshot.snapshot_hash)}</code>
        </div>
        <div className="command-spacer" />
        <div className="grid-value">
          <span className="micro">GRID CEILING</span>
          <strong>
            {state.power_budget_kw}
            <small> kW</small>
          </strong>
        </div>
        <button
          className={`solar ${state.solar_enabled ? "on" : ""}`}
          aria-pressed={state.solar_enabled}
          disabled={!!busy}
          onClick={() =>
            act("/events/inject", {
              event_type: "toggle_solar",
              solar_enabled: !state.solar_enabled,
            })
          }
        >
          <Sun size={16} /> PV{" "}
          <span className="switch">
            <i />
          </span>
        </button>
        <span className="mode-pill">
          {state.llm_mode === "replay"
            ? "REPLAY MODE"
            : state.llm_mode.toUpperCase()}
        </span>
        <span className={`live ${connected ? "" : "offline"}`}>
          <i />
          {connected ? "LIVE" : "CONNECTING"}
        </span>
      </header>
      <div className="action-bar">
        <div>
          <span className="micro">OPERATIONS WORKSPACE</span>
          <span className="muted">
            Cairo facility <span className="slash">/</span> Day shift
            08:00–18:00
          </span>
        </div>
        <div className="actions">
          <button disabled={!!busy} onClick={() => act("/demo/reset", {})}>
            <RotateCcw size={14} />
            Reset demo
          </button>
          <button disabled={!!busy} onClick={() => act("/discover", {})}>
            <ScanLine size={15} />
            Run discovery
          </button>
          <button
            className="primary"
            disabled={!!busy}
            onClick={() => act("/runs", {})}
          >
            {busy ? (
              <LoaderCircle className="spin" size={15} />
            ) : (
              <Play size={14} />
            )}
            Solve & verify
          </button>
        </div>
      </div>
    </>
  );
}
