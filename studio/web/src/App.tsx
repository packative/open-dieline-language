import { useEffect, useRef, useState } from "react";
import { downloadDxf, getExamples, resolve, type Example, type Params } from "./api";
import { textOf, type Parameter, type Resolved } from "./odl/types";
import { Diagnostics } from "./panes/Diagnostics";
import { Editor, type EditorHandle } from "./panes/Editor";
import { FileTabs } from "./panes/FileTabs";
import { Parameters } from "./panes/Parameters";
import { DielineViewer } from "./viewer/DielineViewer";
import { Splitter } from "./Splitter";
import {
  addFile,
  deleteFile,
  parseStored,
  renameFile,
  single,
  type Workspace,
} from "./workspace";

const STORAGE = "odl-studio:workspace";
const OLD_STORAGE = "odl-studio:source";
const EMPTY: Resolved = { valid: false, pieces: [], diagnostics: [] };

function load(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

export function App() {
  const [examples, setExamples] = useState<Example[]>([]);
  const [ws, setWs] = useState<Workspace>(() => parseStored(load(STORAGE)) ?? single(load(OLD_STORAGE) ?? ""));
  const source = ws.files[ws.main] ?? "";
  const [params, setParams] = useState<Params>({});
  // The parameters of the last result that had them, so the fields stay while the program has errors.
  const [lastParameters, setLastParameters] = useState<Record<string, Parameter>>({});
  const [resolved, setResolved] = useState<Resolved | null>(null);
  const [shown, setShown] = useState<Resolved>(EMPTY);
  const [tab, setTab] = useState<"parameters" | "diagnostics">("parameters");
  const [left, setLeft] = useState(40);
  const [notice, setNotice] = useState<string | null>(null);
  const editor = useRef<EditorHandle>(null);

  useEffect(() => {
    getExamples()
      .then((list) => {
        setExamples(list);
        setWs((w) => {
          if (Object.values(w.files).some((t) => t.trim())) return w;
          const ex = list.find((e) => e.file.startsWith("02")) ?? list[0];
          return ex ? single(ex.source) : w;
        });
      })
      .catch(() => setNotice("Could not load the examples. Reload to retry."));
  }, []);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE, JSON.stringify(ws));
    } catch {
      /* the editor works without storage */
    }
  }, [ws]);

  // Resolve 250 ms after the last change; the preview keeps the last drawable result.
  useEffect(() => {
    if (!source.trim()) return;
    const controller = new AbortController();
    setResolved(null);
    const timer = setTimeout(() => {
      resolve({ files: ws.files, main: ws.main }, params, controller.signal)
        .then((r) => {
          setResolved(r);
          if (r.pieces?.length) setShown(r);
          if (r.design?.parameters) setLastParameters(r.design.parameters);
        })
        .catch((e) => {
          if (!controller.signal.aborted) setNotice(String(e.message ?? e));
        });
    }, 250);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [ws.files, ws.main, params]);

  const diagnostics = resolved?.diagnostics ?? [];
  const errors = diagnostics.filter((d) => d.severity === "error").length;
  const design = (resolved ?? shown).design;
  const parameters = resolved?.design?.parameters ?? lastParameters;
  const fail = (e: unknown) => (e instanceof Error ? e.message : String(e));
  const openFile = (path: string) => setWs((w) => (w.files[path] !== undefined ? { ...w, active: path } : w));
  const goToDiagnostic = (d: { file?: string; line?: number; column?: number }) => {
    if (!d.line) return;
    const path = d.file ?? ws.main;
    openFile(path);
    // after the editor has switched files
    requestAnimationFrame(() => editor.current?.goTo(d.line!, d.column));
  };
  const outputs = design?.outputs ?? {};

  return (
    <div className="app" style={{ gridTemplateColumns: `${left}% 6px 1fr` }}>
      <header className="appbar">
        <div className="brand">
          <img src={import.meta.env.BASE_URL + "favicon.svg"} alt="" width={20} height={20} />
          {import.meta.env.MODE === "playground" ? <a href="../">ODL Docs</a> : <span>ODL Studio</span>}
        </div>
        <select
          aria-label="Open an example"
          value=""
          onChange={(e) => {
            const ex = examples.find((x) => x.file === e.target.value);
            if (ex) {
              setWs(ex.files && ex.main ? { files: ex.files, main: ex.main, active: ex.main } : single(ex.source));
              setParams({});
            }
          }}
        >
          <option value="">Open an example…</option>
          {examples.map((e) => (
            <option key={e.file} value={e.file}>
              {e.file.replace(/\.odl$/, "")}
              {e.files ? ` (${Object.keys(e.files).length} files)` : ""}
            </option>
          ))}
        </select>
        <div className="title">{design ? textOf(design.title) || design.name : ""}</div>
        <div className="status">
          {resolved === null ? (
            <span className="badge">{import.meta.env.MODE === "playground" ? "Running locally…" : "Resolving…"}</span>
          ) : resolved.valid ? (
            <span className="badge success">Valid</span>
          ) : (
            <span className="badge destructive">{errors || "Invalid"}{errors ? (errors === 1 ? " error" : " errors") : ""}</span>
          )}
        </div>
        <button
          type="button"
          className="secondary"
          disabled={!resolved?.valid}
          title={resolved?.valid ? "Download the dieline as DXF" : "Only a valid dieline can be exported"}
          onClick={() => downloadDxf({ files: ws.files, main: ws.main }, params).catch((e) => setNotice(e.message))}
        >
          Download DXF
        </button>
      </header>
      {notice && (
        <div className="notice" role="alert">
          {notice}
          <button type="button" className="link" onClick={() => setNotice(null)}>Dismiss</button>
        </div>
      )}
      <div className="left">
        <section className="code" aria-label="Program">
          <header className="pane-header">
            <h2>Program</h2>
          </header>
          <FileTabs
            ws={ws}
            diagnostics={diagnostics}
            onOpen={openFile}
            onAdd={(name) => {
              try {
                setWs(addFile(ws, name));
                return null;
              } catch (e) {
                return fail(e);
              }
            }}
            onRename={(path, name) => {
              try {
                const next = renameFile(ws, path, name);
                setWs(next);
                return null;
              } catch (e) {
                return fail(e);
              }
            }}
            onDelete={(path) => setWs((w) => deleteFile(w, path))}
            onMain={(path) => {
              setWs((w) => ({ ...w, main: path }));
              setParams({});
            }}
          />
          <Editor
            ref={editor}
            path={ws.active}
            main={ws.main}
            files={ws.files}
            onChange={(path, text) =>
              // an external change echoed back by the editor changes nothing: keep the object
              setWs((w) => (w.files[path] === text ? w : { ...w, files: { ...w.files, [path]: text } }))
            }
            onOpenFile={openFile}
            diagnostics={diagnostics}
          />
        </section>
      </div>
      <Splitter direction="column" onDrag={(f) => setLeft(Math.min(70, Math.max(22, f * 100)))} />
      <main className="right">
        <DielineViewer resolved={shown} />
        <section className="inspector">
          <div className="tabs" role="tablist">
            <button type="button" role="tab" aria-selected={tab === "parameters"} onClick={() => setTab("parameters")}>
              Parameters
            </button>
            <button type="button" role="tab" aria-selected={tab === "diagnostics"} onClick={() => setTab("diagnostics")}>
              Diagnostics{diagnostics.length ? ` (${diagnostics.length})` : ""}
            </button>
            {Object.keys(outputs).length > 0 && (
              <div className="outputs tabular">
                {Object.entries(outputs).map(([k, v]) => (
                  <span key={k}>
                    <code>{k}</code> {typeof v.value === "number" ? Math.round(v.value * 100) / 100 : String(v.value)}
                  </span>
                ))}
              </div>
            )}
          </div>
          <div className="tab-body">
            {tab === "parameters" ? (
              <Parameters parameters={parameters} values={params} onChange={setParams} diagnostics={diagnostics} />
            ) : (
              <Diagnostics
                diagnostics={diagnostics}
                valid={resolved ? resolved.valid : null}
                onPick={goToDiagnostic}
              />
            )}
          </div>
        </section>
      </main>
    </div>
  );
}
