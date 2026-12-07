import { useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";
import { FlaskConical, Play } from "lucide-react";
import { request, Benchmark } from "@/lib/api";
export default function AblationLab() {
  const [result, setResult] = useState<Benchmark | null>(null),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  async function run() {
    setBusy(true);
    setError("");
    try {
      setResult(await request<Benchmark>("/benchmarks/ablation"));
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  const data = result?.rows.map((r) => ({
    name: r.mode === "single" ? "Single extractor" : r.name,
    Precision: r.precision * 100,
    Recall: r.recall * 100,
    "Trap rejection": r.trap_rejection_rate,
  }));
  return (
    <>
      <div className="view-heading">
        <div>
          <div className="eyebrow">ABLATION LAB / MEASURED EVIDENCE</div>
          <h1>What does each gate contribute?</h1>
          <p>
            Same labelled corpus. Four admission configurations. Independent
            plant oracle.
          </p>
        </div>
        <button className="primary" onClick={run} disabled={busy}>
          <Play size={14} />
          {busy ? "Running benchmark…" : "Run ablation benchmark"}
        </button>
      </div>
      <div className="mode-notice">
        <FlaskConical size={16} />
        SYNTHETIC REPLAY EVALUATION · 18 LABELLED SCENARIOS
        <span className="muted">
          6 clean / 4 model variants / 3 superseded / 3 contradictory / 2
          ambiguous
        </span>
      </div>
      {error && (
        <div role="alert" className="error-banner">
          {error}
        </div>
      )}
      {!result ? (
        <section className="panel empty benchmark-empty">
          <FlaskConical size={38} />
          <h2>Make the comparison reproducible</h2>
          <p>
            Run the labelled extraction fixtures and a full plant solve for each
            configuration.
          </p>
          <button onClick={run} disabled={busy}>
            Execute benchmark
          </button>
        </section>
      ) : (
        <>
          <section className="panel">
            <div className="panel-header">
              <span>ADMISSION QUALITY / %</span>
              <span className="micro">
                {result.fixture_count} LABELLED CASES
              </span>
            </div>
            <div className="benchmark-chart">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={data}
                  margin={{ top: 25, right: 30, left: 0, bottom: 10 }}
                >
                  <CartesianGrid stroke="#232A35" vertical={false} />
                  <XAxis
                    dataKey="name"
                    stroke="#8B949E"
                    tick={{ fontSize: 11 }}
                  />
                  <YAxis
                    domain={[0, 100]}
                    stroke="#8B949E"
                    tick={{ fontSize: 11 }}
                  />
                  <Tooltip
                    contentStyle={{
                      background: "#161B22",
                      border: "1px solid #3B4659",
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Bar dataKey="Precision" fill="#38BDF8" maxBarSize={45} />
                  <Bar dataKey="Recall" fill="#10B981" maxBarSize={45} />
                  <Bar
                    dataKey="Trap rejection"
                    fill="#F59E0B"
                    maxBarSize={45}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </section>
          <section className="panel">
            <div className="panel-header">
              <span>EXACT METRICS / NO EXECUTABLE PLAN ≠ ZERO VIOLATIONS</span>
            </div>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>CONFIGURATION</th>
                    <th>PRECISION</th>
                    <th>RECALL</th>
                    <th>TRAP REJECTION</th>
                    <th>UNAPPROVED CRITICAL</th>
                    <th>EXECUTABLE</th>
                    <th>ORACLE VIOLATIONS</th>
                    <th>AVG MS</th>
                  </tr>
                </thead>
                <tbody>
                  {result.rows.map((r) => (
                    <tr
                      key={r.mode}
                      className={r.mode === "grao" ? "highlight-row" : ""}
                    >
                      <td>
                        <strong>{r.name}</strong>
                        <span className="table-secondary">
                          {r.solver_status}
                        </span>
                      </td>
                      <td className="mono">
                        {(r.precision * 100).toFixed(1)}%
                      </td>
                      <td className="mono">{(r.recall * 100).toFixed(1)}%</td>
                      <td className="mono">{r.trap_rejection_rate}%</td>
                      <td
                        className={
                          r.unapproved_critical_admissions
                            ? "text-red mono"
                            : "text-green mono"
                        }
                      >
                        {r.unapproved_critical_admissions}
                      </td>
                      <td className="mono">{r.executable_first_time_rate}%</td>
                      <td className="mono">
                        {r.oracle_hard_constraint_violations ?? "NO PLAN"}
                      </td>
                      <td className="mono">{r.avg_latency_ms}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
          <section className="methodology">
            <h3>Methodology & limits</h3>
            <p>{result.methodology}</p>
            <p>
              Baseline trap rejection reflects rejecting everything; its recall
              is zero. Precision is reported as zero when no rules are admitted.
            </p>
          </section>
        </>
      )}
    </>
  );
}
