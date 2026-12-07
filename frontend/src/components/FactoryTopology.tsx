import { useMemo } from "react";
import {
  ReactFlow,
  Background,
  Controls,
  Handle,
  Position,
  MarkerType,
  NodeProps,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import {
  Factory,
  Zap,
  Sun,
  Wind,
  Snowflake,
  Droplets,
  Box,
  Settings2,
  CheckCircle2,
  ShieldAlert,
} from "lucide-react";
import { DashboardState, assetColors, shortHash } from "@/lib/api";
const icons = [Factory, Box, Settings2, Wind, Snowflake, Droplets];
function Equipment({ data }: NodeProps) {
  const d = data as {
    title: string;
    subtitle: string;
    power: string;
    active: boolean;
    fault: boolean;
    kind: number;
    source: boolean;
  };
  const Icon = d.source ? (d.kind === 1 ? Sun : Zap) : icons[d.kind % 6];
  return (
    <div
      className={`equipment ${d.source ? "source" : ""} ${d.active ? "energized" : ""} ${d.fault ? "faulted" : ""}`}
    >
      {!d.source && <Handle type="target" position={Position.Top} />}
      <div className="equipment-top">
        <Icon size={17} />
        <span
          className={`status-dot ${d.fault ? "red" : d.active ? "green" : ""}`}
        />
      </div>
      <strong>{d.title}</strong>
      <span className="equipment-name">{d.subtitle}</span>
      <div className="equipment-bottom">
        <code>{d.power}</code>
        <span>
          {d.fault ? "FAULT / ISOLATED" : d.active ? "ENERGIZED" : "STANDBY"}
        </span>
      </div>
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
  const run = state.latest_run,
    plan = run?.plan,
    oracle = run?.verification_against_oracle;
  const { nodes, edges } = useMemo(() => {
    const nodes = [
      {
        id: "grid",
        type: "equipment",
        position: { x: 150, y: 0 },
        data: {
          title: "GRID INCOMER",
          subtitle: "Main utility supply",
          power: `${state.power_budget_kw} kW`,
          source: true,
          active: true,
          fault: false,
          kind: 0,
        },
      },
      {
        id: "solar",
        type: "equipment",
        position: { x: 500, y: 0 },
        data: {
          title: "SOLAR ARRAY",
          subtitle: "On-site photovoltaic",
          power: `${state.solar_enabled ? run?.snapshot.solar_profile_kw[slot] || 0 : 0} kW`,
          source: true,
          active: state.solar_enabled,
          fault: false,
          kind: 1,
        },
      },
      {
        id: "bus",
        position: { x: 290, y: 205 },
        data: { label: "SITE POWER BUS  /  400 V  /  3-PHASE" },
        style: {
          width: 400,
          background: "#161B22",
          border: "1px solid #38BDF866",
          borderRadius: 3,
          color: "#38BDF8",
          fontSize: 11,
          fontFamily: "monospace",
          padding: 12,
        },
      },
    ];
    state.assets.forEach((a, i) =>
      nodes.push({
        id: a.id,
        type: "equipment",
        position: { x: (i % 3) * 300 + 20, y: 330 + Math.floor(i / 3) * 205 },
        data: {
          title: a.model_code,
          subtitle: a.name,
          power: `${plan?.schedule[a.id]?.[slot] ? a.power_kw : 0} / ${a.power_kw} kW`,
          source: false,
          active: !!plan?.schedule[a.id]?.[slot],
          fault: a.fault_slots.includes(slot),
          kind: i,
        },
      }),
    );
    const edges = [
      {
        id: "grid_bus",
        source: "grid",
        target: "bus",
        animated: true,
        style: { stroke: "#38BDF8", strokeWidth: 2 },
        markerEnd: { type: MarkerType.ArrowClosed, color: "#38BDF8" },
      },
      {
        id: "solar_bus",
        source: "solar",
        target: "bus",
        animated: state.solar_enabled,
        style: {
          stroke: state.solar_enabled ? "#F59E0B" : "#3B4659",
          strokeWidth: 2,
        },
        markerEnd: { type: MarkerType.ArrowClosed, color: "#3B4659" },
      },
    ];
    state.assets.forEach((a, i) =>
      edges.push({
        id: "bus_" + a.id,
        source: "bus",
        target: a.id,
        animated: !!plan?.schedule[a.id]?.[slot],
        style: {
          stroke: plan?.schedule[a.id]?.[slot] ? assetColors[i] : "#3B4659",
          strokeWidth: 1.5,
        },
        markerEnd: { type: MarkerType.ArrowClosed, color: "#3B4659" },
      }),
    );
    return { nodes, edges };
  }, [state, plan, slot, run]);
  const pending = state.constraints.filter(
    (c) => c.approval_status === "pending",
  ).length;
  return (
    <>
      <div className="view-heading">
        <div>
          <div className="eyebrow">PLANT INTELLIGENCE / OVERVIEW</div>
          <h1>
            Plant topology & status
            <span className="heading-dot" />
          </h1>
          <p>
            Power distribution, operating state, and independently checked
            decisions.
          </p>
        </div>
        <div className="shift-tag">
          <span className="status-dot green" />
          DIGITAL TWIN / SIMULATION
        </div>
      </div>
      <div className="overview-layout">
        <section className="panel topology-panel">
          <div className="panel-header">
            <span>
              <Factory size={15} />
              LIVE POWER NETWORK
            </span>
            <div className="legend">
              <i className="status-dot green" />
              ENERGIZED
              <i className="status-dot" />
              STANDBY
              <i className="status-dot red" />
              FAULT
            </div>
          </div>
          <div className="topology-canvas">
            <ReactFlow
              nodes={nodes}
              edges={edges}
              nodeTypes={nodeTypes}
              fitView
              fitViewOptions={{ padding: 0.12 }}
              minZoom={0.4}
              maxZoom={1.5}
              nodesDraggable
              nodesConnectable={false}
            >
              <Background color="#29313C" gap={22} size={1} />
              <Controls showInteractive={false} />
            </ReactFlow>
            <span className="canvas-tag">SINGLE-LINE DIAGRAM / REV 03</span>
          </div>
          <div className="slot-control">
            <span className="micro">SIMULATION TIME</span>
            <input
              aria-label="Simulation hour"
              type="range"
              min="0"
              max="9"
              value={slot}
              onChange={(e) => setSlot(+e.target.value)}
            />
            <code>{String(slot + 8).padStart(2, "0")}:00</code>
            <span className="muted">
              {plan?.power_profile_kw[slot] ?? 0} kW total draw
            </span>
          </div>
        </section>
        <aside className="kpi-column">
          <div
            className={`kpi ${run?.verification_against_approved.passed ? "good" : "bad"}`}
          >
            <span className="micro">RUNTIME SHIELD</span>
            <div className="kpi-title">
              {run?.verification_against_approved.passed ? (
                <CheckCircle2 size={20} />
              ) : (
                <ShieldAlert size={20} />
              )}{" "}
              {run?.verification_against_approved.passed
                ? "CHECKS PASSED"
                : "NOT VERIFIED"}
            </div>
            <p>
              {run?.verification_against_approved.checks_run || 0} checks
              against admitted constraints
            </p>
          </div>
          <div className={`kpi ${oracle?.passed ? "good" : "bad"}`}>
            <span className="micro">ENGINEER ORACLE</span>
            <div className="kpi-title">
              {oracle?.passed
                ? "COMPLIANT"
                : `${oracle?.violations.length || 0} VIOLATIONS`}
            </div>
            <p>
              {oracle?.passed
                ? "All known plant rules satisfied"
                : "Missing plant rules expose operational risk"}
            </p>
          </div>
          <div className="kpi">
            <span className="micro">PEAK LOAD</span>
            <div className="kpi-number">
              {plan?.objective.peak_demand_kw ?? "—"}
              <small>kW</small>
            </div>
            <div className="meter">
              <i
                style={{
                  width:
                    Math.min(
                      100,
                      ((plan?.objective.peak_demand_kw || 0) /
                        Math.max(1, state.power_budget_kw)) *
                        100,
                    ) + "%",
                }}
              />
            </div>
            <p>
              Grid allocation {state.power_budget_kw} kW
              {state.solar_enabled ? " + available solar" : ""}
            </p>
          </div>
          <div className="kpi">
            <span className="micro">SHIFT ENERGY COST</span>
            <div className="kpi-number">
              {plan?.objective.energy_cost_egp.toFixed(2) ?? "—"}
              <small>EGP</small>
            </div>
            <p>
              {plan?.objective.total_energy_kwh || 0} kWh /{" "}
              {plan?.objective.switching_count || 0} starts
            </p>
          </div>
          <div className="review-note">
            <span className="micro">CONSTRAINT ADMISSION</span>
            <strong>
              {
                state.constraints.filter(
                  (c) => c.approval_status === "approved",
                ).length
              }
              <small> approved</small>
              <span>{pending} pending</span>
            </strong>
            <p>Only engineer-approved typed rules reach the solver.</p>
          </div>
        </aside>
      </div>
      <section className="panel dispatch">
        <div className="panel-header">
          <span>ASSET DISPATCH REGISTER</span>
          <code>SNAPSHOT {shortHash(run?.snapshot.snapshot_hash)}</code>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>ASSET / MODEL</th>
                <th>STATE AT {slot + 8}:00</th>
                <th>RATED LOAD</th>
                <th>PRODUCTION TARGET</th>
                <th>DISPATCHED</th>
                <th>FAULT WINDOW</th>
              </tr>
            </thead>
            <tbody>
              {state.assets.map((a, i) => (
                <tr key={a.id}>
                  <td>
                    <i
                      className="asset-color"
                      style={{ background: assetColors[i] }}
                    />
                    <strong>{a.model_code}</strong>
                    <span className="table-secondary">{a.name}</span>
                  </td>
                  <td>
                    <span
                      className={`badge ${a.fault_slots.includes(slot) ? "rejected" : plan?.schedule[a.id]?.[slot] ? "approved" : "standby"}`}
                    >
                      {a.fault_slots.includes(slot)
                        ? "ISOLATED"
                        : plan?.schedule[a.id]?.[slot]
                          ? "RUNNING"
                          : "STANDBY"}
                    </span>
                  </td>
                  <td className="mono">{a.power_kw} kW</td>
                  <td className="mono">
                    {a.role === "production"
                      ? `${a.required_slots} h`
                      : "ON DEMAND"}
                  </td>
                  <td className="mono">
                    {plan?.schedule[a.id]?.reduce((a, b) => a + b, 0) ?? "—"} h
                  </td>
                  <td className="mono muted">
                    {a.fault_slots.length
                      ? a.fault_slots.map((t) => `${t + 8}:00`).join(", ")
                      : "NONE"}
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
