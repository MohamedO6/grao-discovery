import { useEffect, useRef } from "react";
import { X, Download, ArrowUpRight, RotateCcw } from "lucide-react";
export default function WorkspaceDialogs({
  dialog,
  onClose,
  onReset,
  navigate,
  busy,
}: {
  dialog: "help" | "reset" | null;
  onClose: () => void;
  onReset: () => void;
  navigate: (key: string) => void;
  busy: boolean;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const opener = document.activeElement as HTMLElement | null;
    if (dialog && !el.open) el.showModal();
    if (!dialog && el.open) el.close();
    return () => {
      if (el.open) el.close();
      opener?.focus();
    };
  }, [dialog]);
  return (
    <dialog
      ref={ref}
      className={`workspace-dialog ${dialog === "reset" ? "compact-dialog" : ""}`}
      onCancel={onClose}
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
      aria-labelledby="dialog-title"
    >
      <div className="dialog-heading">
        <span className="dialog-kicker">
          {dialog === "reset" ? "Workspace controls" : "GRAO field guide"}
        </span>
        <button
          className="icon-button"
          aria-label="Close dialog"
          onClick={onClose}
        >
          <X size={18} />
        </button>
      </div>
      {dialog === "reset" ? (
        <>
          <h2 id="dialog-title">Start a fresh demo?</h2>
          <p>
            This clears the current reviews, plans and added documents from this
            workspace, and restores the six sample machines. Your code and
            exported files stay available.
          </p>
          <div className="dialog-actions">
            <button onClick={onClose}>Keep this workspace</button>
            <button className="danger-button" disabled={busy} onClick={onReset}>
              <RotateCcw size={15} />
              Reset demo
            </button>
          </div>
        </>
      ) : (
        <>
          <h2 id="dialog-title">From documents to a workable shift.</h2>
          <p className="dialog-intro">
            Five steps to try the plant. Use the sample documents already
            loaded; no API key is needed for replay mode.
          </p>
          <ol className="help-steps">
            {[
              [
                "Inspect the starting plan",
                "overview",
                "The baseline meets production targets but misses operating rules.",
              ],
              [
                "Read the source documents",
                "documents",
                "Open a manual, SOP, change notice or maintenance work order.",
              ],
              [
                "Discover and review rules",
                "review",
                "Run discovery, inspect the evidence, and approve the seven valid rules.",
              ],
              [
                "Compare and stress the schedule",
                "schedule",
                "Try a power drop, inspect the conflict and apply an available safe repair.",
              ],
              [
                "Export the decision record",
                "certificate",
                "Download the evidence-linked JSON certificate for the current run.",
              ],
            ].map(([label, key, description]) => (
              <li key={key}>
                <button
                  onClick={() => {
                    onClose();
                    navigate(key);
                  }}
                >
                  <span>
                    <strong>{label}</strong>
                    <small>{description}</small>
                  </span>
                  <ArrowUpRight size={17} />
                </button>
              </li>
            ))}
          </ol>
          <div className="guide-download">
            <div>
              <strong>دليل الاستخدام الكامل</strong>
              <span>
                Arabic PDF · all features, examples and troubleshooting
              </span>
            </div>
            <a
              className="button primary"
              href="/grao-user-guide-ar.pdf"
              download
            >
              <Download size={16} />
              Download guide
            </a>
          </div>
          <p className="help-mode">
            Replay extracts supported wording with deterministic rules. Live
            Gemini, Groq or Ollama can be configured by the person running the
            service.
          </p>
        </>
      )}
    </dialog>
  );
}
