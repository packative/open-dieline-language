import { useState } from "react";
import type { Diagnostic } from "../odl/types";
import { tabOrder, type Workspace } from "../workspace";

/**
 * The workspace's files as tabs: open, add (+), rename (double-click), delete (×) and
 * make a file the main file (the one drawn). A dot marks a file with errors.
 */
export function FileTabs({
  ws,
  diagnostics,
  disabled,
  onOpen,
  onAdd,
  onRename,
  onDelete,
  onMain,
}: {
  ws: Workspace;
  diagnostics: Diagnostic[];
  disabled?: boolean;
  onOpen(path: string): void;
  onAdd(name: string): string | null;
  onRename(path: string, name: string): string | null;
  onDelete(path: string): void;
  onMain(path: string): void;
}) {
  const [editing, setEditing] = useState<{ path: string | null; value: string } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const withErrors = new Set(diagnostics.filter((d) => d.severity === "error").map((d) => d.file ?? ws.main));

  const commit = () => {
    if (!editing) return;
    const value = editing.value.trim();
    const problem = !value ? null : editing.path === null ? onAdd(value) : onRename(editing.path, value);
    if (problem) setError(problem);
    else {
      setEditing(null);
      setError(null);
    }
  };

  const input = (
    <input
      autoFocus
      aria-label={editing?.path ? `Rename ${editing.path}` : "New file name"}
      value={editing?.value ?? ""}
      onChange={(e) => setEditing((x) => (x ? { ...x, value: e.target.value } : x))}
      onBlur={commit}
      onKeyDown={(e) => {
        if (e.key === "Enter") commit();
        if (e.key === "Escape") {
          setEditing(null);
          setError(null);
        }
      }}
      onFocus={(e) => {
        const dot = e.target.value.lastIndexOf(".odl");
        e.target.setSelectionRange(e.target.value.lastIndexOf("/") + 1, dot > 0 ? dot : e.target.value.length);
      }}
    />
  );

  return (
    <div className="files-bar">
      <div className="files" role="tablist" aria-label="Files">
        {tabOrder(ws).map((path) =>
          editing?.path === path ? (
            <span key={path} className="file" aria-selected="true">
              {input}
            </span>
          ) : (
            <span
              key={path}
              role="tab"
              tabIndex={0}
              className="file"
              aria-selected={path === ws.active}
              title={`${path}${path === ws.main ? " — the main file: its design is drawn" : ""}\nDouble-click to rename`}
              onClick={() => onOpen(path)}
              onKeyDown={(e) => e.key === "Enter" && onOpen(path)}
              onDoubleClick={() => !disabled && setEditing({ path, value: path })}
            >
              {withErrors.has(path) && <span className="dot" aria-label="has errors" />}
              {path}
              {path === ws.main && <span className="main">main</span>}
              {path !== ws.main && !disabled && (
                <button
                  type="button"
                  className="close"
                  aria-label={`Delete ${path}`}
                  title="Delete this file"
                  onClick={(e) => {
                    e.stopPropagation();
                    if (confirm(`Delete ${path}? This cannot be undone.`)) onDelete(path);
                  }}
                >
                  ×
                </button>
              )}
            </span>
          ),
        )}
        {editing?.path === null ? (
          <span className="file" aria-selected="true">
            {input}
          </span>
        ) : (
          <button
            type="button"
            className="add"
            disabled={disabled}
            title="Add a file, for example for components"
            aria-label="Add a file"
            onClick={() => setEditing({ path: null, value: "parts/components.odl" })}
          >
            +
          </button>
        )}
        {ws.active !== ws.main && !disabled && (
          <button type="button" className="link make-main" onClick={() => onMain(ws.active)} title="Draw this file's design">
            Make main
          </button>
        )}
      </div>
      {error && (
        <div className="files-error" role="alert">
          {error}
        </div>
      )}
    </div>
  );
}
