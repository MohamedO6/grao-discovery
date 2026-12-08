import {
  Play,
  ScanLine,
  Sun,
  LoaderCircle,
  Menu,
  HelpCircle,
} from "lucide-react";
import { DashboardState, Action } from "@/lib/api";
export default function TopCommandBar({
  state,
  busy,
  act,
  connected,
  title,
  onMenu,
  onHelp,
}: {
  state: DashboardState;
  busy: string;
  act: Action;
  connected: boolean;
  title: string;
  onMenu: () => void;
  onHelp: () => void;
}) {
  return (
    <header className="workspace-header">
      <div className="workspace-location">
        <button
          className="icon-button mobile-menu"
          aria-label="Open navigation"
          onClick={onMenu}
        >
          <Menu size={20} />
        </button>
        <span>
          Cairo plant<span className="location-divider">/</span>
          <strong>{title}</strong>
        </span>
      </div>
      <div className="header-tools">
        <span
          className="mode-label"
          title={
            state.llm_mode === "replay"
              ? "Deterministic replay. No live language model is being called."
              : `Live extraction with ${state.llm_mode}`
          }
        >
          <i />
          {state.llm_mode === "replay"
            ? "Replay workspace"
            : state.llm_mode.toUpperCase()}
        </span>
        <span className={`connection ${connected ? "connected" : ""}`}>
          <i />
          {connected ? "Connected" : "Reconnecting"}
        </span>
        <button className="icon-button" aria-label="Open help" onClick={onHelp}>
          <HelpCircle size={18} />
        </button>
      </div>
      <div className="operating-controls">
        <span className="shift-label">
          Day shift <b>08:00—18:00</b>
        </span>
        <span className="ceiling-label">
          Grid <strong>{state.power_budget_kw}</strong> kW
        </span>
        <button
          className={`solar ${state.solar_enabled ? "on" : ""}`}
          aria-label="Solar dispatch"
          aria-pressed={state.solar_enabled}
          disabled={!!busy}
          onClick={() =>
            act("/events/inject", {
              event_type: "toggle_solar",
              solar_enabled: !state.solar_enabled,
            })
          }
        >
          <Sun size={16} />
          <span>Solar</span>
          <span className="switch">
            <i />
          </span>
        </button>
        <div className="toolbar-actions">
          <button disabled={!!busy} onClick={() => act("/discover", {})}>
            {busy === "/discover" ? (
              <LoaderCircle className="spin" size={15} />
            ) : (
              <ScanLine size={15} />
            )}
            Run discovery
          </button>
          <button
            className="primary"
            disabled={!!busy}
            onClick={() => act("/runs", {})}
          >
            {busy && busy !== "/discover" ? (
              <LoaderCircle className="spin" size={15} />
            ) : (
              <Play size={14} />
            )}
            Solve & verify
          </button>
        </div>
      </div>
    </header>
  );
}
