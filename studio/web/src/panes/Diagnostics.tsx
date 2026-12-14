import type { Diagnostic } from "../odl/types";

export function Diagnostics({
  diagnostics,
  valid,
  onPick,
}: {
  diagnostics: Diagnostic[];
  valid: boolean | null;
  onPick(d: Diagnostic): void;
}) {
  if (valid === null) return <div className="diagnostics muted">Resolving…</div>;
  if (!diagnostics.length)
    return (
      <div className="diagnostics">
        <span className="badge success">Valid</span>
        <span className="muted">No diagnostics.</span>
      </div>
    );
  return (
    <ul className="diagnostics list">
      {diagnostics.map((d, i) => (
        <li key={i}>
          <button type="button" onClick={() => onPick(d)} disabled={!d.line}>
            <span className={`badge ${d.severity === "error" ? "destructive" : d.severity === "warning" ? "warning" : "info"}`}>
              {d.code}
            </span>
            <span className="message">{d.message}</span>
            {d.line && (
              <span className="where tabular">
                {d.file ? `${d.file}:` : ""}
                {d.line}:{d.column ?? 1}
              </span>
            )}
          </button>
        </li>
      ))}
    </ul>
  );
}
