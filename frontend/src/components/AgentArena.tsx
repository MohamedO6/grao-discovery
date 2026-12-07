import { BookOpen, ShieldCheck, ListChecks, ArrowRight } from "lucide-react";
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
      role: "SOURCE EXTRACTION",
      icon: BookOpen,
    },
    {
      stage: "sceptic",
      title: "Sceptic",
      role: "ADVERSARIAL EVIDENCE AUDIT",
      icon: ShieldCheck,
    },
    {
      stage: "steward",
      title: "Steward",
      role: "TYPING & HUMAN ADMISSION",
      icon: ListChecks,
    },
  ];
  return (
    <>
      <div className="view-heading">
        <div>
          <div className="eyebrow">DISCOVERY PIPELINE / HUMAN CONTROL</div>
          <h1>Discovery arena & HIL gate</h1>
          <p>
            Read the evidence. Challenge the claim. Admit only reviewed rules.
          </p>
        </div>
        <button
          className="primary"
          disabled={!!busy}
          onClick={() => act("/discover", {})}
        >
          Run discovery <ArrowRight size={14} />
        </button>
      </div>
      <div className="mode-notice">
        <span className="status-dot amber" />
        {state.llm_label}
        <span className="muted">{state.llm_fallback_reason}</span>
      </div>
      <div className="agent-grid">
        {lanes.map((lane, i) => (
          <section className="panel agent-lane" key={lane.stage}>
            <div className="agent-heading">
              <lane.icon size={19} />
              <div>
                <span className="micro">
                  0{i + 1} / {lane.role}
                </span>
                <h2>{lane.title}</h2>
              </div>
              <span className="count">
                {state.traces.filter((e) => e.stage === lane.stage).length}
              </span>
            </div>
            <div className="agent-feed">
              {state.traces
                .filter((e) => e.stage === lane.stage)
                .slice(-30)
                .map((e) => (
                  <article className={`trace ${e.status}`} key={e.id}>
                    <div>
                      <span className="micro">{e.status.toUpperCase()}</span>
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
                  Awaiting discovery run
                  <br />
                  <span className="micro">
                    SOURCE DOCUMENTS LOADED: {state.documents.length}
                  </span>
                </div>
              )}
            </div>
          </section>
        ))}
      </div>
      <ConstraintRegistry
        rules={state.constraints}
        act={act}
        busy={busy}
        onEvidence={onEvidence}
      />
    </>
  );
}
