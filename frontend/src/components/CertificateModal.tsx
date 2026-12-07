import {
  Download,
  ShieldCheck,
  CheckCircle2,
  AlertTriangle,
  Fingerprint,
} from "lucide-react";
import type { RunLog } from "@/lib/types";
export default function CertificateModal({ run }: { run: RunLog | null }) {
  const c = run?.certificate;
  function download() {
    if (!c) return;
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(c, null, 2)], { type: "application/json" }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = c.certificate_id + ".json";
    a.click();
    URL.revokeObjectURL(url);
  }
  if (!c)
    return (
      <div className="empty">
        Solve a snapshot to issue a decision certificate.
      </div>
    );
  return (
    <>
      <div className="view-heading">
        <div>
          <div className="eyebrow">AUDIT DOSSIER / IMMUTABLE RUN EVIDENCE</div>
          <h1>Decision certificate</h1>
          <p>
            Snapshot-bound evidence, admission history, and independent
            arithmetic checks.
          </p>
        </div>
        <button onClick={download}>
          <Download size={15} />
          Download JSON certificate
        </button>
      </div>
      <section className="certificate panel">
        <div className="certificate-banner">
          <ShieldCheck size={36} />
          <div>
            <span className="micro">GRAO / DETERMINISTIC DECISION RECORD</span>
            <h2>
              {c.verification_report.passed
                ? "Admitted constraints verified"
                : "Execution not verified"}
            </h2>
            <code>{c.certificate_id}</code>
          </div>
          <span
            className={`badge ${c.verification_report.passed ? "approved" : "rejected"}`}
          >
            {c.solver_status}
          </span>
        </div>
        <div className="certificate-facts">
          <div>
            <span className="micro">
              <Fingerprint size={13} />
              SNAPSHOT HASH
            </span>
            <code>{c.snapshot_hash}</code>
          </div>
          <div>
            <span className="micro">PLAN HASH</span>
            <code>{c.plan_hash}</code>
          </div>
          <div>
            <span className="micro">RUN / ISSUED</span>
            <code>{c.run_id}</code>
            <span>
              {new Date(c.issued_at).toLocaleString("en-GB", {
                timeZone: "Africa/Cairo",
              })}{" "}
              Cairo
            </span>
          </div>
          <div>
            <span className="micro">ENGINEER ADMISSION</span>
            <strong className="text-amber">{c.engineer_approval_status}</strong>
            <span>Solver time {run?.plan.solve_time_ms.toFixed(2)} ms</span>
          </div>
        </div>
        <div className="certificate-section">
          <h3>Independent runtime shield</h3>
          <div className="shield-result">
            {c.verification_report.passed ? (
              <CheckCircle2 className="text-green" />
            ) : (
              <AlertTriangle className="text-red" />
            )}
            <strong>
              {c.verification_report.checks_run -
                c.verification_report.violations.length}{" "}
              / {c.verification_report.checks_run} CHECKS PASSED
            </strong>
            <span className="muted">
              Oracle compliance:{" "}
              {run?.verification_against_oracle?.passed ? "PASS" : "FAIL"}
            </span>
          </div>
          {c.verification_report.violations.map((v, i) => (
            <p className="text-red" key={i}>
              {v.message}
            </p>
          ))}
        </div>
        <div className="certificate-section">
          <h3>Admitted evidence / {c.admitted_constraints.length} rules</h3>
          {c.admitted_constraints.map((rule, i) => (
            <article className="certificate-rule" key={i}>
              <div>
                <strong>{String(rule.title)}</strong>
                <span className="badge approved">APPROVED</span>
              </div>
              <blockquote>{String(rule.exact_quote)}</blockquote>
              <span className="micro">
                {String(rule.source_doc_title)} · PAGE{" "}
                {String(rule.page_number)} ·{" "}
                {String(rule.reviewed_by ?? "Engineer oracle")}
              </span>
              <code>{JSON.stringify(rule.params)}</code>
            </article>
          ))}
          {!c.admitted_constraints.length && (
            <p className="muted">
              Baseline targets and physical limits only. No discovered operating
              rules have been admitted.
            </p>
          )}
        </div>
        <div className="certificate-section">
          <h3>Rejected / quarantined evidence</h3>
          {c.rejected_or_quarantined.map((r, i) => (
            <div className="rejection-row" key={i}>
              <span className={`badge ${String(r.approval_status)}`}>
                {String(r.approval_status)}
              </span>
              <p>{String(r.sceptic_notes)}</p>
            </div>
          ))}
        </div>
        {c.uncertainty_flags.length > 0 && (
          <div className="certificate-section text-amber">
            {c.uncertainty_flags.map((t) => (
              <p key={t}>{t}</p>
            ))}
          </div>
        )}
        <div className="attestation">{c.attestation_note}</div>
      </section>
    </>
  );
}
