import { useState } from "react";
import { Check, X, LockKeyhole, ExternalLink } from "lucide-react";
import type { Constraint } from "@/lib/types";
import type { Action } from "@/lib/api";
export default function ConstraintRegistry({
  rules,
  act,
  busy,
  onEvidence,
}: {
  rules: Constraint[];
  act: Action;
  busy: string;
  onEvidence: (c: Constraint) => void;
}) {
  const [filter, setFilter] = useState("all");
  const [reviewer, setReviewer] = useState("Lead Plant Engineer");
  return (
    <section className="panel registry">
      <div className="panel-header">
        <span>
          VERSIONED CONSTRAINT REGISTRY <b className="count">{rules.length}</b>
        </span>
        <div className="filters">
          <label className="micro">
            REVIEWER{" "}
            <input
              aria-label="Reviewer name"
              value={reviewer}
              onChange={(e) => setReviewer(e.target.value)}
              maxLength={120}
            />
          </label>
          <select
            aria-label="Filter constraints"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
          >
            {["all", "pending", "approved", "rejected", "quarantined"].map(
              (v) => (
                <option key={v}>{v}</option>
              ),
            )}
          </select>
        </div>
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>RULE / EVIDENCE</th>
              <th>TYPE & PARAMETERS</th>
              <th>CRITICALITY</th>
              <th>ADMISSION</th>
              <th>ENGINEER REVIEW</th>
            </tr>
          </thead>
          <tbody>
            {rules
              .filter((c) => filter === "all" || c.approval_status === filter)
              .map((c) => (
                <tr key={c.id}>
                  <td className="rule-title">
                    <strong>{c.title}</strong>
                    <button
                      className="source-link"
                      onClick={() => onEvidence(c)}
                    >
                      <ExternalLink size={11} />
                      {c.source_doc_title} · p.{c.page_number}
                    </button>
                    <span className="table-secondary">
                      {c.sceptic.sceptic_notes}
                    </span>
                  </td>
                  <td>
                    <code className="type-name">{c.constraint_type}</code>
                    <pre className="params">{JSON.stringify(c.params)}</pre>
                  </td>
                  <td>
                    <span
                      className={
                        c.criticality === "safety" ? "text-amber" : "muted"
                      }
                    >
                      {c.criticality === "safety" && <LockKeyhole size={11} />}{" "}
                      {c.criticality.toUpperCase()}
                    </span>
                  </td>
                  <td>
                    <span className={`badge ${c.approval_status}`}>
                      {c.approval_status}
                    </span>
                    {c.reviewed_by && (
                      <span className="table-secondary">
                        {c.reviewed_by} / v{c.version}
                      </span>
                    )}
                  </td>
                  <td>
                    <div className="review-actions">
                      <button
                        title="Approve rule and replan"
                        aria-label={`Approve ${c.title}`}
                        disabled={
                          !!busy ||
                          c.sceptic.verdict !== "pass" ||
                          c.constraint_type === "unsupported" ||
                          c.approval_status === "approved" ||
                          !reviewer.trim()
                        }
                        onClick={() =>
                          act(`/constraints/${c.id}/review`, {
                            action: "approve",
                            reviewer,
                          })
                        }
                      >
                        <Check size={13} />
                        Approve
                      </button>
                      <button
                        title="Reject rule and replan"
                        aria-label={`Reject ${c.title}`}
                        disabled={!!busy || c.approval_status === "rejected"}
                        onClick={() =>
                          act(`/constraints/${c.id}/review`, {
                            action: "reject",
                            reviewer,
                          })
                        }
                      >
                        <X size={13} />
                      </button>
                      <button
                        title="Quarantine rule and replan"
                        aria-label={`Quarantine ${c.title}`}
                        disabled={!!busy || c.approval_status === "quarantined"}
                        onClick={() =>
                          act(`/constraints/${c.id}/review`, {
                            action: "quarantine",
                            reviewer,
                          })
                        }
                      >
                        Hold
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
          </tbody>
        </table>
        {!rules.length && (
          <div className="empty">
            Run discovery to populate the evidence-linked registry.
          </div>
        )}
      </div>
      <div className="panel-foot">
        LOCAL ENGINEER DEMO · Every review is timestamped and immediately
        recompiles the schedule. Reviewer names are audit labels.
      </div>
    </section>
  );
}
