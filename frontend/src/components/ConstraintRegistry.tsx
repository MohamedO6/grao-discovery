import { useMemo, useState, useEffect } from "react";
import { Check, X, LockKeyhole, ExternalLink, Search } from "lucide-react";
import type { Constraint } from "@/lib/types";
import type { Action } from "@/lib/api";
import { ruleTitle, ruleDescription } from "@/lib/rules";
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
  const [filter, setFilter] = useState("all"),
    [search, setSearch] = useState(""),
    [reviewer, setReviewer] = useState("Lead Plant Engineer");
  useEffect(() => {
    const saved = sessionStorage.getItem("grao-reviewer");
    if (saved !== null) setReviewer(saved);
    const savedFilter = sessionStorage.getItem("grao-rule-filter");
    if (
      savedFilter &&
      ["all", "pending", "approved", "excluded"].includes(savedFilter)
    )
      setFilter(savedFilter);
    const savedSearch = sessionStorage.getItem("grao-rule-search");
    if (savedSearch !== null) setSearch(savedSearch);
  }, []);
  const shown = useMemo(
    () =>
      rules.filter(
        (c) =>
          (filter === "all" || filter === "excluded"
            ? filter === "all" ||
              ["rejected", "quarantined"].includes(c.approval_status)
            : c.approval_status === filter) &&
          `${ruleTitle(c)} ${c.exact_quote} ${c.source_doc_title}`
            .toLowerCase()
            .includes(search.toLowerCase()),
      ),
    [rules, filter, search],
  );
  return (
    <section className="panel registry">
      <div className="registry-toolbar">
        <div
          className="registry-filters"
          role="group"
          aria-label="Filter rules"
        >
          {[
            ["all", "All rules"],
            ["pending", "To review"],
            ["approved", "Approved"],
            ["excluded", "Excluded"],
          ].map(([value, label]) => (
            <button
              key={value}
              className={filter === value ? "selected" : ""}
              aria-pressed={filter === value}
              onClick={() => {
                setFilter(value);
                sessionStorage.setItem("grao-rule-filter", value);
              }}
            >
              {label}
              <span>
                {
                  rules.filter((c) =>
                    value === "all" || value === "excluded"
                      ? value === "all" ||
                        ["rejected", "quarantined"].includes(c.approval_status)
                      : c.approval_status === value,
                  ).length
                }
              </span>
            </button>
          ))}
        </div>
        <label className="search-field">
          <Search size={16} />
          <input
            aria-label="Search rules"
            placeholder="Find a rule or source…"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              sessionStorage.setItem("grao-rule-search", e.target.value);
            }}
          />
        </label>
      </div>
      <div className="reviewer-bar">
        <label>
          Reviewed by
          <input
            aria-label="Reviewer name"
            value={reviewer}
            onChange={(e) => {
              setReviewer(e.target.value);
              sessionStorage.setItem("grao-reviewer", e.target.value);
            }}
            maxLength={120}
          />
        </label>
        <span>
          Each review saves a timestamp and recalculates the schedule.
        </span>
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Operating rule & evidence</th>
              <th>Priority</th>
              <th>Review state</th>
              <th>Your decision</th>
            </tr>
          </thead>
          <tbody>
            {shown.map((c) => (
              <tr key={c.id}>
                <td className="rule-title">
                  <strong>{ruleTitle(c)}</strong>
                  <p>{ruleDescription(c)}</p>
                  <button className="source-link" onClick={() => onEvidence(c)}>
                    <ExternalLink size={12} />
                    {c.source_doc_title}, p. {c.page_number}
                  </button>
                  <details className="rule-details">
                    <summary>Evidence & audit</summary>
                    <blockquote>{c.exact_quote}</blockquote>
                    <p>{c.sceptic.sceptic_notes}</p>
                    <dl>
                      <dt>Typed rule</dt>
                      <dd>
                        <code>{c.constraint_type}</code>
                      </dd>
                      <dt>Parameters</dt>
                      <dd>
                        <code>{JSON.stringify(c.params)}</code>
                      </dd>
                    </dl>
                  </details>
                </td>
                <td>
                  <span
                    className={`priority-label ${c.criticality === "safety" ? "safety" : ""}`}
                  >
                    {c.criticality === "safety" && <LockKeyhole size={12} />}{" "}
                    {c.criticality === "safety"
                      ? "Safety critical"
                      : "Operational"}
                  </span>
                </td>
                <td>
                  <span className={`badge ${c.approval_status}`}>
                    {c.approval_status === "pending"
                      ? "Needs review"
                      : c.approval_status === "quarantined"
                        ? "Needs clarity"
                        : c.approval_status}
                  </span>
                  {c.reviewed_by && (
                    <span className="table-secondary">{c.reviewed_by}</span>
                  )}
                </td>
                <td>
                  <div className="review-actions">
                    <button
                      className="approve-button"
                      aria-label={`Approve ${ruleTitle(c)}`}
                      title={
                        c.sceptic.verdict !== "pass"
                          ? "Resolve the evidence audit before approval"
                          : "Approve and recalculate schedule"
                      }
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
                      <Check size={15} />
                      Approve
                    </button>
                    <button
                      aria-label={`Reject ${ruleTitle(c)}`}
                      disabled={
                        !!busy ||
                        c.approval_status === "rejected" ||
                        !reviewer.trim()
                      }
                      onClick={() =>
                        act(`/constraints/${c.id}/review`, {
                          action: "reject",
                          reviewer,
                        })
                      }
                    >
                      Reject
                    </button>
                    <button
                      aria-label={`Hold ${ruleTitle(c)}`}
                      disabled={
                        !!busy ||
                        c.approval_status === "quarantined" ||
                        !reviewer.trim()
                      }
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
        {!shown.length && (
          <div className="empty">
            <h3>
              {rules.length
                ? filter === "pending" &&
                  !search &&
                  !rules.some((c) => c.approval_status === "pending")
                  ? "No rules awaiting review"
                  : "No matching rules"
                : "The register is ready for discovery"}
            </h3>
            <p>
              {rules.length
                ? filter === "pending" &&
                  !search &&
                  !rules.some((c) => c.approval_status === "pending")
                  ? "Inspect approved or excluded rules, or open the shift schedule."
                  : "Try a different search or filter."
                : "Run discovery to extract requirements from the loaded documents."}
            </p>
            {rules.length > 0 && (
              <button
                onClick={() => {
                  setFilter("all");
                  setSearch("");
                  sessionStorage.setItem("grao-rule-filter", "all");
                  sessionStorage.setItem("grao-rule-search", "");
                }}
              >
                Clear filters
              </button>
            )}
          </div>
        )}
      </div>
      <div className="panel-foot">
        Reviewer names are local demo labels. Only approved rules with valid
        evidence reach the solver.
      </div>
    </section>
  );
}
