import { useState } from "react";
import {
  ComposedChart,
  Bar,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";
import { AlertTriangle, Zap, Activity, ArrowRight } from "lucide-react";
import { DashboardState, Action, assetColors } from "@/lib/api";
import type { RunLog, Asset } from "@/lib/types";
function Gantt({
  run,
  assets,
  title,
}: {
  run: RunLog | null;
  assets: Asset[];
  title: string;
}) {
  const oracle = run?.verification_against_oracle;
  const hasPlan =
    run && ["OPTIMAL", "FEASIBLE"].includes(run.plan.solver_status);
  return (
    <section className="panel gantt-panel">
      <div className="panel-header">
        <span>{title}</span>
        <span className={`badge ${oracle?.passed ? "approved" : "rejected"}`}>
          {!run
            ? "NOT SOLVED"
            : !hasPlan
              ? run.plan.solver_status
              : oracle?.passed
                ? "ORACLE COMPLIANT"
                : `${oracle?.violations.length} VIOLATIONS`}
        </span>
      </div>
      <div className="gantt-grid">
        <div className="gantt-row hours">
          <span>ASSET</span>
          {Array.from({ length: 10 }, (_, t) => (
            <span key={t}>{t + 8}:00</span>
          ))}
        </div>
        {assets.map((a, i) => {
          const related = oracle?.violations.some((v) =>
            v.asset_ids.includes(a.id),
          );
          return (
            <div className="gantt-row" key={a.id}>
              <span title={a.name}>{a.model_code}</span>
              {Array.from({ length: 10 }, (_, t) => {
                const active = !!run?.plan.schedule[a.id]?.[t];
                const faulty = run?.snapshot.assets
                  .find((item) => item.id === a.id)
                  ?.fault_slots.includes(t);
                return (
                  <span
                    key={t}
                    title={`${a.name}, ${t + 8}:00: ${faulty ? "fault isolation" : active ? "running" : "off"}`}
                    className={`gantt-cell ${active ? "active" : ""} ${active && related ? "violation" : ""} ${faulty ? "fault" : ""}`}
                    style={
                      active
                        ? {
                            background: related
                              ? "#EF444433"
                              : assetColors[i] + "55",
                            borderColor: related ? "#EF4444" : assetColors[i],
                          }
                        : undefined
                    }
                  >
                    {faulty ? "×" : active ? "RUN" : ""}
                  </span>
                );
              })}
            </div>
          );
        })}
      </div>
      {oracle && !oracle.passed && hasPlan && (
        <div className="gantt-violations">
          {oracle.violations.map((v, i) => (
            <span key={i}>
              <AlertTriangle size={11} />
              {v.constraint_title}
            </span>
          ))}
        </div>
      )}
      {!hasPlan && (
        <div className="empty">
          {run
            ? "No executable dispatch. Review the diagnosis below."
            : "Approve discovered rules, then solve to compare."}
        </div>
      )}
    </section>
  );
}
export default function ScheduleSimulator({
  state,
  act,
  busy,
}: {
  state: DashboardState;
  act: Action;
  busy: string;
}) {
  const [compare, setCompare] = useState(true);
  const run = state.latest_discovered_run;
  const chartRun = run || state.baseline_run;
  const data = Array.from({ length: 10 }, (_, t) => ({
    hour: `${t + 8}:00`,
    ceiling: chartRun?.plan.available_power_kw[t] ?? state.power_budget_kw,
    ...Object.fromEntries(
      state.assets.map((a) => [
        a.id,
        (chartRun?.plan.schedule[a.id]?.[t] || 0) * a.power_kw,
      ]),
    ),
  }));
  return (
    <>
      <div className="view-heading">
        <div>
          <div className="eyebrow">SCHEDULE SIMULATOR / RESILIENCE TEST</div>
          <h1>Dispatch, verify, adapt</h1>
          <p>
            Compare mathematical optimality with plant reality. Stress the
            current operating envelope.
          </p>
        </div>
        <button aria-pressed={compare} onClick={() => setCompare(!compare)}>
          {compare ? "Show current only" : "Compare with baseline"}
        </button>
      </div>
      <div className={`gantt-layout ${compare ? "compare" : ""}`}>
        {compare && (
          <Gantt
            run={state.baseline_run}
            assets={state.assets}
            title="01 / FIXED BASELINE"
          />
        )}
        <Gantt
          run={run}
          assets={state.assets}
          title="02 / GRAO DISCOVERED PLAN"
        />
      </div>
      <section className="panel power-chart">
        <div className="panel-header">
          <span>
            <Zap size={14} />
            HOURLY POWER ENVELOPE
          </span>
          <span className="micro">
            STACKED DISPATCH / kW / {chartRun?.plan.solver_status}
          </span>
        </div>
        <div className="chart-container">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart
              data={data}
              margin={{ top: 20, right: 25, left: 0, bottom: 5 }}
            >
              <CartesianGrid stroke="#232A35" vertical={false} />
              <XAxis dataKey="hour" stroke="#8B949E" tick={{ fontSize: 11 }} />
              <YAxis stroke="#8B949E" tick={{ fontSize: 11 }} />
              <Tooltip
                contentStyle={{
                  background: "#161B22",
                  border: "1px solid #3B4659",
                  fontSize: 12,
                }}
              />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              {state.assets.map((a, i) => (
                <Bar
                  key={a.id}
                  dataKey={a.id}
                  name={a.model_code}
                  fill={assetColors[i]}
                  stackId="load"
                  maxBarSize={45}
                />
              ))}
              <Line
                type="stepAfter"
                dataKey="ceiling"
                name="Available ceiling"
                stroke="#EF4444"
                strokeDasharray="6 4"
                strokeWidth={2}
                dot={false}
              />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </section>
      <section className="panel chaos-panel">
        <div className="panel-header">
          <span>
            <Activity size={15} />
            JUDGE CHAOS INJECTOR
          </span>
          <span className="micro">
            EVERY EVENT FREEZES A NEW SNAPSHOT & REPLANS
          </span>
        </div>
        <div className="chaos-actions">
          <button
            disabled={!!busy}
            onClick={() =>
              act("/events/inject", {
                event_type: "machine_fault",
                asset_id: "machine_b",
                fault_slots: [3, 4],
              })
            }
          >
            <AlertTriangle size={17} />
            <div>
              <strong>Machine B fault</strong>
              <span>11:00–13:00 / physical isolation</span>
            </div>
            <ArrowRight size={15} />
          </button>
          <button
            disabled={!!busy || state.power_budget_kw <= 80}
            onClick={() =>
              act("/events/inject", {
                event_type: "power_drop",
                new_power_budget_kw: 80,
              })
            }
          >
            <Zap size={17} />
            <div>
              <strong>Grid drop to 80 kW</strong>
              <span>Reduced utility allocation</span>
            </div>
            <ArrowRight size={15} />
          </button>
          <button
            disabled={!!busy || state.power_budget_kw <= 65}
            onClick={() =>
              act("/events/inject", {
                event_type: "power_drop",
                new_power_budget_kw: 65,
              })
            }
          >
            <Zap size={17} />
            <div>
              <strong>Severe drop to 65 kW</strong>
              <span>Exercise infeasibility diagnosis</span>
            </div>
            <ArrowRight size={15} />
          </button>
          <button
            disabled={!!busy}
            onClick={() =>
              act("/events/inject", {
                event_type: "rush_order",
                asset_id: "machine_a",
                extra_required_slots: 1,
              })
            }
          >
            <FactoryIcon />
            <div>
              <strong>Rush order A +1h</strong>
              <span>Increase production demand</span>
            </div>
            <ArrowRight size={15} />
          </button>
        </div>
      </section>
      {state.latest_run?.diagnosis?.infeasible && (
        <section className="diagnosis">
          <div className="eyebrow text-red">INFEASIBLE / EXECUTION BLOCKED</div>
          <h2>Operating targets exceed the feasible envelope</h2>
          <p>{state.latest_run.diagnosis.summary}</p>
          <ul>
            {state.latest_run.diagnosis.conflicting_titles.map((t) => (
              <li key={t}>{t}</li>
            ))}
          </ul>
          <div className="repair-actions">
            {state.latest_run.diagnosis.proposals.map((p) => (
              <button
                disabled={!!busy}
                key={p.id}
                onClick={() =>
                  act("/events/inject", {
                    event_type: "apply_soft_repair",
                    soft_repair_id: p.id,
                  })
                }
              >
                <strong>{p.title}</strong>
                <span>{p.description}</span>
                <span className="text-green">APPLY SAFE REPAIR →</span>
              </button>
            ))}
            {!state.latest_run.diagnosis.proposals.length && (
              <p>
                No tested single-action repair is feasible. Keep the plant
                isolated and revise production targets with engineering.
              </p>
            )}
          </div>
        </section>
      )}
    </>
  );
}
function FactoryIcon() {
  return <Activity size={17} />;
}
