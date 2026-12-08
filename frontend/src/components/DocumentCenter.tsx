import { useState, useEffect, useRef } from "react";
import { FileText, Upload, ArrowUpRight } from "lucide-react";
import { DashboardState, Action } from "@/lib/api";
import type { Constraint } from "@/lib/types";
import { ruleTitle } from "@/lib/rules";
export default function DocumentCenter({
  state,
  act,
  busy,
  evidence,
}: {
  state: DashboardState;
  act: Action;
  busy: string;
  evidence: Constraint | null;
}) {
  const [selected, setSelected] = useState(
    evidence?.source_doc_id || state.documents[0]?.id,
  );
  const [quote, setQuote] = useState(evidence);
  const knownIds = useRef(new Set(state.documents.map((d) => d.id)));
  useEffect(() => {
    const added = state.documents.find((d) => !knownIds.current.has(d.id));
    knownIds.current = new Set(state.documents.map((d) => d.id));
    if (added) {
      setSelected(added.id);
      setQuote(null);
    }
  }, [state.documents]);
  useEffect(() => {
    if (evidence) {
      setSelected(evidence.source_doc_id);
      setQuote(evidence);
    }
  }, [evidence]);
  const doc =
    state.documents.find((d) => d.id === selected) || state.documents[0];
  const [drag, setDrag] = useState(false);
  async function upload(file?: File) {
    if (!file) return;
    const form = new FormData();
    form.append("file", file);
    await act("/documents", form);
  }
  return (
    <>
      <div className="view-heading">
        <div>
          <div className="eyebrow">SOURCE OF TRUTH / DOCUMENT CONTROL</div>
          <h1>Documents & evidence</h1>
          <p>The operating instructions behind every decision.</p>
        </div>
        <span className="shift-tag">
          {state.documents.length} source documents
        </span>
      </div>
      <div className="document-layout">
        <aside className="panel document-list">
          <div className="panel-header">
            <span>Document register</span>
          </div>
          {state.documents.map((d) => (
            <button
              className={`document-item ${d.id === doc?.id ? "selected" : ""}`}
              key={d.id}
              onClick={() => {
                setSelected(d.id);
                setQuote(null);
              }}
            >
              <FileText size={19} />
              <div>
                <strong>{d.title}</strong>
                <span className="micro">
                  {d.doc_type} · v{d.version} · {d.pages.length}{" "}
                  {d.pages.length === 1 ? "page" : "pages"}
                </span>
                <code>{d.sha256.slice(0, 18)}</code>
              </div>
            </button>
          ))}
          <label
            className={`upload-zone ${drag ? "dragging" : ""}`}
            onDragOver={(e) => {
              e.preventDefault();
              setDrag(true);
            }}
            onDragLeave={() => setDrag(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDrag(false);
              if (!busy) void upload(e.dataTransfer.files[0]);
            }}
          >
            <Upload size={22} />
            <strong>Upload a source PDF</strong>
            <span>Drop here or browse · text layer · up to 20 MB</span>
            <input
              aria-label="Upload PDF"
              type="file"
              accept="application/pdf"
              disabled={!!busy}
              onChange={(e) => {
                void upload(e.target.files?.[0]);
                e.target.value = "";
              }}
            />
          </label>
        </aside>
        <section className="panel document-view">
          <div className="panel-header">
            <span>
              <FileText size={15} />
              {doc?.title}
            </span>
            {doc && (
              <a
                href={`/api/documents/${doc.id}/pdf`}
                target="_blank"
                rel="noreferrer"
              >
                Open PDF <ArrowUpRight size={14} />
              </a>
            )}
          </div>
          <div className="document-meta">
            <span>
              <b>Version</b>
              {doc?.version}
            </span>
            <span>
              <b>Effective</b>
              {doc?.effective_date}
            </span>
            <span className="hash-full">
              <b>SHA-256</b>
              <code>{doc?.sha256}</code>
            </span>
          </div>
          <div className="pdf-text">
            {doc?.pages.map((p) => {
              const text = p.text.replace(/\s+/g, " ").trim();
              const q =
                quote?.page_number === p.page_number
                  ? quote.exact_quote.replace(/\s+/g, " ").trim()
                  : "";
              const index = q ? text.indexOf(q) : -1;
              return (
                <article className="document-page" key={p.page_number}>
                  <span className="page-label">
                    PAGE {String(p.page_number).padStart(2, "0")} / EXTRACTED
                    TEXT LAYER
                  </span>
                  <div>
                    {p.text.split("\n\n").map((paragraph, i) => {
                      const clean = paragraph.replace(/\s+/g, " ").trim();
                      const match = q ? clean.indexOf(q) : -1;
                      return (
                        <p key={i}>
                          {match >= 0 ? (
                            <>
                              {clean.slice(0, match)}
                              <mark>{q}</mark>
                              {clean.slice(match + q.length)}
                            </>
                          ) : (
                            paragraph
                          )}
                        </p>
                      );
                    })}
                  </div>
                </article>
              );
            })}
          </div>
        </section>
        <aside className="panel evidence-list">
          <div className="panel-header">
            <span>Linked rules</span>
          </div>
          {state.constraints
            .filter((c) => c.source_doc_id === doc?.id)
            .map((c) => (
              <button
                key={c.id}
                className={`evidence-item ${quote?.id === c.id ? "selected" : ""}`}
                onClick={() => setQuote(c)}
              >
                <span className={`badge ${c.approval_status}`}>
                  {c.approval_status}
                </span>
                <strong>{ruleTitle(c)}</strong>
                <span className="micro">
                  Page {c.page_number} ·{" "}
                  {c.criticality === "safety"
                    ? "Safety critical"
                    : "Operational"}
                </span>
              </button>
            ))}
          {!state.constraints.some((c) => c.source_doc_id === doc?.id) && (
            <div className="empty">
              Run discovery to link source evidence to typed rules.
            </div>
          )}
        </aside>
      </div>
    </>
  );
}
