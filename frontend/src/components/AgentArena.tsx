import {
  BookOpen,
  ShieldCheck,
  ListChecks,
  ChevronDown,
  ScanLine,
} from "lucide-react";
import { DashboardState, Action } from "@/lib/api";
import type { Constraint } from "@/lib/types";
import ConstraintRegistry from "./ConstraintRegistry";
export default function AgentArena({
  state,
  act,
  busy,
  onEvidence,
}: {
  state: DashboardState;
  act: Action;
  busy: string;
  onEvidence: (c: Constraint) => void;
}) {
  const lanes = [
    {
      stage: "reader",
      title: "Reader",
      role: "Extracts statements from source pages",
      icon: BookOpen,
    },
    {
      stage: "sceptic",
      title: "Sceptic",
      role: "Checks quotes, equipment and conflicts",
      icon: ShieldCheck,
    },
    {
      stage: "steward",
      title: "Steward",
      role: "Normalizes rules for your review",
      icon: ListChecks,
    },
  ];
  return (
    <>
      <div className="view-heading">
        <div>
          <h1>Rule review</h1>
          <p>
            Decide what the plant should follow. The source is always one click
            away.
          </p>
        </div>
        <span className="review-total">
          {state.constraints.length}
          <span>candidate rules</span>
        </span>
      </div>
      <div className="discovery-summary">
        <div>
          <span className="summary-count">
            {
              state.constraints.filter((c) => c.approval_status === "pending")
                .length
            }
          </span>
          <span>ready for review</span>
        </div>
        <div>
          <span className="summary-count">
            {
              state.constraints.filter((c) => c.approval_status === "rejected")
                .length
            }
          </span>
          <span>rejected by evidence audit</span>
        </div>
        <div>
          <span className="summary-count">
            {
              state.constraints.filter(
                (c) => c.approval_status === "quarantined",
              ).length
            }
          </span>
          <span>need clarification</span>
        </div>
        <span className="replay-explanation">
          {state.llm_mode === "replay"
            ? "Replay extraction · supported wording, no live LLM"
            : `Live extraction · ${state.llm_mode}`}
        </span>
      </div>
      <ConstraintRegistry
        rules={state.constraints}
        act={act}
        busy={busy}
        onEvidence={onEvidence}
      />
      <details className="discovery-audit">
        <summary>
          <span>
            <ScanLine size={18} />
            <strong>Inside the discovery audit</strong>
            <span>
              {
                state.traces.filter((e) =>
                  ["reader", "sceptic", "steward"].includes(e.stage),
                ).length
              }{" "}
              recorded events
            </span>
          </span>
          <ChevronDown size={17} />
        </summary>
        <div className="agent-grid">
          {lanes.map((lane, i) => (
            <section className="panel agent-lane" key={lane.stage}>
              <div className="agent-heading">
                <lane.icon size={20} />
                <div>
                  <span className="micro">Step {i + 1}</span>
                  <h2>{lane.title}</h2>
                  <p>{lane.role}</p>
                </div>
              </div>
              <div className="agent-feed">
                {state.traces
                  .filter((e) => e.stage === lane.stage)
                  .slice(-30)
                  .map((e) => (
                    <article className={`trace ${e.status}`} key={e.id}>
                      <div>
                        <span className="micro">{e.status}</span>
                        <time>
                          {new Date(e.timestamp).toLocaleTimeString("en-GB", {
                            timeZone: "Africa/Cairo",
                          })}
                        </time>
                      </div>
                      <p>{e.message}</p>
                      {typeof e.details.exact_quote === "string" && (
                        <blockquote>{e.details.exact_quote}</blockquote>
                      )}
                    </article>
                  ))}
                {!state.traces.some((e) => e.stage === lane.stage) && (
                  <div className="empty">
                    Run discovery to inspect this stage.
                  </div>
                )}
              </div>
            </section>
          ))}
        </div>
        <p className="audit-mode-note">
          {state.llm_mode === "replay"
            ? "Deterministic replay is active. Configure a provider to try live extraction."
            : state.llm_label}
        </p>
      </details>
    </>
  );
}
