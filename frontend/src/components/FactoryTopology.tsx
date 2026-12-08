import { useMemo, useRef, useEffect } from "react";
import {
  ReactFlow,
  Background,
  Controls,
  Handle,
  Position,
  MarkerType,
  NodeProps,
  Node,
  Edge,
  ReactFlowInstance,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import {
  Check,
  AlertTriangle,
  Sun,
  Zap,
  ShieldCheck,
  ArrowUpRight,
} from "lucide-react";
import { DashboardState, assetColors } from "@/lib/api";
function MachineDrawing({ kind }: { kind: number }) {
  return (
    <svg
      viewBox="0 0 100 45"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {kind === 0 ? (
        <>
          <path d="M8 32h70V19H32v13M18 32v7m53-7v7M27 19l-7-12h22l-7 12M78 23h12v5H78M33 25h36M8 32V21h17" />
          <circle cx="16" cy="26" r="4" />
          <path d="m44 22 4 7m4-7 4 7m4-7 4 7" />
        </>
      ) : kind === 1 ? (
        <>
          <path d="M8 31h84v6H8zM17 37v5m65-5v5M35 30V9h39v21M29 9h50M46 16h17v14H46z" />
          <circle cx="20" cy="34" r="1" />
          <circle cx="30" cy="34" r="1" />
          <circle cx="81" cy="34" r="1" />
          <path d="M55 9v7" />
        </>
      ) : kind === 2 ? (
        <>
          <path d="M20 40V8h60v32H20ZM14 40h72M31 18h38v22M42 10v5m16-5v5M40 24c-5 3 5 5 0 9m10-9c-5 3 5 5 0 9m10-9c-5 3 5 5 0 9" />
        </>
      ) : kind === 3 ? (
        <>
          <rect x="18" y="21" width="64" height="15" rx="7" />
          <path d="M29 21V12h21v9M54 21V8h18v13M26 36v5m47-5v5M40 12V7h12M82 28h10" />
          <circle cx="63" cy="13" r="3" />
        </>
      ) : kind === 4 ? (
        <>
          <path d="M25 40V6h50v34H25ZM33 12h34v20H33ZM25 35h50M29 40v3m42-3v3M18 18h7M18 27h7M75 18h8M75 27h8" />
          <path d="M39 16h22m-22 5h22m-22 5h22" />
        </>
      ) : (
        <>
          <path d="M12 35h76M21 35V20h18M61 20h21v15M39 20V8h13v8M38 35h25" />
          <circle cx="50" cy="27" r="12" />
          <circle cx="50" cy="27" r="4" />
          <path d="m46 23-4-3m12 3 4-3m-4 11 4 3m-12-3-4 3M18 20v-8h9" />
        </>
      )}
    </svg>
  );
}
type MachineData = {
  title: string;
  subtitle: string;
  power: number;
  rated: number;
  active: boolean;
  fault: boolean;
  maintenance: boolean;
  kind: number;
  source: boolean;
};
function Equipment({ data }: NodeProps) {
  const d = data as MachineData;
  return (
    <div
      className={`equipment ${d.source ? "source" : ""} ${d.active ? "energized" : ""} ${d.fault ? "faulted" : ""} ${d.maintenance ? "maintenance" : ""}`}
    >
      {!d.source && <Handle type="target" position={Position.Top} />}
      {d.source ? (
        <>
          <div className="source-heading">
            {d.kind === 1 ? <Sun size={17} /> : <Zap size={17} />}
            <strong>{d.title}</strong>
            <span className={`status-dot ${d.active ? "green" : ""}`} />
          </div>
          <div className="source-output">
            {d.power}
            <small>kW</small>
            <span>{d.subtitle}</span>
          </div>
        </>
      ) : (
        <>
          <div className="machine-nameplate">
            <span className="equipment-ref">
              {String(d.kind + 1).padStart(2, "0")}
            </span>
            <strong>{d.title}</strong>
            <span
              className={`status-dot ${d.fault ? "red" : d.maintenance ? "amber" : d.active ? "green" : ""}`}
            />
          </div>
          <div className="machine-illustration">
            <MachineDrawing kind={d.kind} />
            <span className="machine-output">
              {d.power}
              <small>kW</small>
            </span>
          </div>
          <span className="equipment-name">{d.subtitle}</span>
          <div className="equipment-bottom">
            <span>
              {d.fault
                ? "Fault isolation"
                : d.maintenance
                  ? "Maintenance"
                  : d.active
                    ? "Running"
                    : "Standby"}
            </span>
            <span>{d.rated} kW rated</span>
          </div>
        </>
      )}
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}
const nodeTypes = { equipment: Equipment };
export default function FactoryTopology({
  state,
  slot,
  setSlot,
}: {
  state: DashboardState;
  slot: number;
  setSlot: (n: number) => void;
}) {
  const canvasRef = useRef<HTMLDivElement>(null);
  const flowRef = useRef<ReactFlowInstance<Node, Edge> | null>(null);
  useEffect(() => {
    const el = canvasRef.current;
    if (!el) return;
    const observer = new ResizeObserver(() => {
      void flowRef.current?.fitView({ padding: 0.11 });
    });
    observer.observe(el);
    return () => observer.disconnect();
  }, []);
  const run = state.latest_run,
    plan = run?.plan,
    oracle = run?.verification_against_oracle,
    shield = run?.verification_against_approved;
  const { nodes, edges } = useMemo(() => {
    const nodes: Node[] = [
      {
        id: "grid",
        type: "equipment",
        position: { x: 115, y: 0 },
        data: {
          title: "Grid supply",
          subtitle: "Utility allocation",
          power: state.power_budget_kw,
          active: true,
          source: true,
          kind: 0,
        },
      },
      {
        id: "solar",
        type: "equipment",
        position: { x: 455, y: 0 },
        data: {
          title: "Solar array",
          subtitle: state.solar_enabled ? "Dispatch enabled" : "Dispatch off",
          power: state.solar_enabled
            ? run?.snapshot.solar_profile_kw[slot] || 0
            : 0,
          active: state.solar_enabled,
          source: true,
          kind: 1,
        },
      },
      {
        id: "bus",
        position: { x: 245, y: 158 },
        data: { label: "Site power bus" },
        className: "power-bus",
        style: {
          width: 330,
          background: "#252B2D",
          border: "none",
          borderRadius: 4,
          color: "#FFFFFF",
          fontSize: 15,
          fontWeight: 600,
          fontFamily: "var(--font-sans)",
          padding: 12,
        },
      },
    ];
    state.assets.forEach((a, i) => {
      const maintenance = state.constraints.some(
        (c) =>
          c.approval_status === "approved" &&
          c.constraint_type === "maintenance_window" &&
          c.asset_id === a.id &&
          slot >= Number(c.params.start_slot) &&
          slot < Number(c.params.end_slot),
      );
      nodes.push({
        id: a.id,
        type: "equipment",
        position: { x: (i % 3) * 280, y: 270 + Math.floor(i / 3) * 220 },
        data: {
          title: a.model_code,
          subtitle: a.name,
          power: plan?.schedule[a.id]?.[slot] ? a.power_kw : 0,
          rated: a.power_kw,
          active: !!plan?.schedule[a.id]?.[slot],
          fault: a.fault_slots.includes(slot),
          maintenance,
          kind: i,
          source: false,
        },
      });
    });
    const edges: Edge[] = [
      {
        id: "grid_bus",
        source: "grid",
        target: "bus",
        type: "smoothstep",
        style: { stroke: "#B94720", strokeWidth: 2.5 },
      },
      {
        id: "solar_bus",
        source: "solar",
        target: "bus",
        type: "smoothstep",
        style: {
          stroke: state.solar_enabled ? "#B94720" : "#B8BFB6",
          strokeWidth: 2,
          strokeDasharray: state.solar_enabled ? undefined : "5 5",
        },
      },
    ];
    state.assets.forEach((a) =>
      edges.push({
        id: "bus_" + a.id,
        source: "bus",
        target: a.id,
        type: "smoothstep",
        style: {
          stroke: plan?.schedule[a.id]?.[slot] ? "#335A81" : "#B8BFB6",
          strokeWidth: plan?.schedule[a.id]?.[slot] ? 2 : 1.4,
        },
        markerEnd: {
          type: MarkerType.ArrowClosed,
          color: plan?.schedule[a.id]?.[slot] ? "#335A81" : "#B8BFB6",
        },
      }),
    );
    return { nodes, edges };
  }, [state, plan, slot, run]);
  const active = state.assets.filter((a) => plan?.schedule[a.id]?.[slot]);
  return (
    <>
      <div className="view-heading">
        <div>
          <h1>Plant overview</h1>
          <p>Understand the shift before you dispatch it.</p>
        </div>
        <div className="view-context">
          <span className="status-dot green" />
          Line 01
          <span className="context-divider" />6 assets
          <span className="context-divider" />
          Hourly planning
        </div>
      </div>
      <div className="overview-layout">
        <section className="panel topology-panel">
          <div className="panel-header">
            <span>Power distribution</span>
            <div className="legend">
              <i className="status-dot green" />
              Running
              <i className="status-dot" />
              Standby
              <i className="status-dot amber" />
              Maintenance
            </div>
          </div>
          <div className="topology-canvas" ref={canvasRef}>
            <div className="drawing-caption">
              <span>Cairo / Production line</span>
              <span>Electrical overview</span>
            </div>
            <ReactFlow
              onInit={(instance) => {
                flowRef.current = instance;
              }}
              nodes={nodes}
              edges={edges}
              nodeTypes={nodeTypes}
              fitView
              fitViewOptions={{ padding: 0.11 }}
              minZoom={0.35}
              maxZoom={1.5}
              nodesDraggable
              nodesConnectable={false}
            >
              <Background color="#CCD3C8" gap={23} size={1} />
              <Controls showInteractive={false} />
            </ReactFlow>
          </div>
          <div className="slot-control">
            <div>
              <label htmlFor="simulation-hour">View dispatch at</label>
              <output htmlFor="simulation-hour">
                {String(slot + 8).padStart(2, "0")}:00
              </output>
            </div>
            <input
              id="simulation-hour"
              aria-label="Simulation hour"
              type="range"
              min="0"
              max="9"
              value={slot}
              onChange={(e) => setSlot(+e.target.value)}
              aria-valuetext={`${slot + 8}:00, ${plan?.power_profile_kw[slot] || 0} kilowatts dispatched`}
            />
            <span className="slot-load">
              <strong>{plan?.power_profile_kw[slot] ?? 0}</strong> kW drawn
            </span>
          </div>
        </section>
        <aside className="shift-report">
          <section
            className={`compliance-report ${oracle?.passed ? "good" : "needs-attention"}`}
          >
            <span className="section-label">Plant compliance</span>
            <div className="compliance-icon">
              {oracle?.passed ? (
                <Check size={23} />
              ) : (
                <AlertTriangle size={23} />
              )}
            </div>
            <h2>
              {oracle?.passed
                ? "Ready within the model"
                : plan?.solver_status === "INFEASIBLE"
                  ? "No workable plan"
                  : `${oracle?.violations.length || 0} unmet rules`}
            </h2>
            <p>
              {oracle?.passed
                ? "Every known plant requirement is satisfied in this snapshot."
                : "The current schedule does not satisfy all known plant requirements."}
            </p>
            <div className="shield-summary">
              <ShieldCheck size={17} />
              <div>
                <strong>
                  {shield?.passed
                    ? `${shield.checks_run} checks passed`
                    : "Verification incomplete"}
                </strong>
                <span>Against admitted rules</span>
              </div>
            </div>
          </section>
          <section className="shift-figures">
            <h3>This shift</h3>
            <div>
              <span>Peak demand</span>
              <strong>
                {plan?.objective.peak_demand_kw ?? "—"}
                <small> kW</small>
              </strong>
            </div>
            <div>
              <span>Energy cost</span>
              <strong>
                {plan?.objective.energy_cost_egp.toFixed(2) ?? "—"}
                <small> EGP</small>
              </strong>
            </div>
            <div>
              <span>Energy use</span>
              <strong>
                {plan?.objective.total_energy_kwh ?? "—"}
                <small> kWh</small>
              </strong>
            </div>
            <div>
              <span>Machine starts</span>
              <strong>{plan?.objective.switching_count ?? "—"}</strong>
            </div>
            <span className="solver-result">
              Solver result <b>{plan?.solver_status || "Awaiting run"}</b>
            </span>
          </section>
          <section className="dispatch-now">
            <h3>
              Running at {slot + 8}:00<span>{active.length}</span>
            </h3>
            {active.length ? (
              active.map((a) => (
                <div key={a.id}>
                  <span className="status-dot green" />
                  <strong>{a.model_code}</strong>
                  <span>{a.power_kw} kW</span>
                </div>
              ))
            ) : (
              <p>No machines dispatched in this slot.</p>
            )}
          </section>
        </aside>
      </div>
      <section className="panel dispatch">
        <div className="panel-header">
          <span>Asset register</span>
          <span className="subtle">
            Production targets and dispatched hours
          </span>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Equipment</th>
                <th>State at {slot + 8}:00</th>
                <th>Rated load</th>
                <th>Target</th>
                <th>Dispatched</th>
                <th>Fault slots</th>
              </tr>
            </thead>
            <tbody>
              {state.assets.map((a, i) => (
                <tr key={a.id}>
                  <td>
                    <span className="asset-name">
                      <i style={{ background: assetColors[i] }} />
                      <span>
                        <strong>{a.model_code}</strong>
                        <span className="table-secondary">{a.name}</span>
                      </span>
                    </span>
                  </td>
                  <td>
                    <span
                      className={`badge ${a.fault_slots.includes(slot) ? "rejected" : plan?.schedule[a.id]?.[slot] ? "approved" : "standby"}`}
                    >
                      {a.fault_slots.includes(slot)
                        ? "Isolated"
                        : plan?.schedule[a.id]?.[slot]
                          ? "Running"
                          : "Standby"}
                    </span>
                  </td>
                  <td>{a.power_kw} kW</td>
                  <td>
                    {a.role === "production"
                      ? `${a.required_slots} h`
                      : "On demand"}
                  </td>
                  <td>
                    {plan?.schedule[a.id]?.reduce((a, b) => a + b, 0) ?? "—"} h
                  </td>
                  <td className="muted">
                    {a.fault_slots.length
                      ? a.fault_slots.map((t) => `${t + 8}:00`).join(", ")
                      : "None"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
