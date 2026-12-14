import { setDiagnostics } from "@codemirror/lint";
import { Compartment, EditorSelection, EditorState } from "@codemirror/state";
import { EditorView } from "@codemirror/view";
import { forwardRef, useEffect, useImperativeHandle, useRef } from "react";
import { odlExtensions, toCmDiagnostics, type Workspace } from "../odl/codemirror";
import type { Diagnostic } from "../odl/types";

export type EditorHandle = { goTo(line: number, column?: number): void };

/**
 * The ODL editor (CodeMirror): highlighting, completion, hover help and the processor's
 * diagnostics. Each file keeps its own state, so undo history survives switching tabs.
 */
export const Editor = forwardRef<
  EditorHandle,
  {
    path: string;
    main: string;
    files: Record<string, string>;
    onChange(path: string, text: string): void;
    onOpenFile(path: string): void;
    diagnostics: Diagnostic[];
    readOnly?: boolean;
  }
>(function Editor({ path, main, files, onChange, onOpenFile, diagnostics, readOnly }, ref) {
  const host = useRef<HTMLDivElement>(null);
  const view = useRef<EditorView | null>(null);
  const states = useRef(new Map<string, EditorState>());
  const readOnlyConf = useRef(new Compartment());
  // The latest props, read by the extensions without rebuilding them.
  const live = useRef({ path, files, onChange, onOpenFile });
  live.current = { path, files, onChange, onOpenFile };

  const make = (text: string) =>
    EditorState.create({
      doc: text,
      extensions: odlExtensions({
        workspace: (): Workspace => ({ path: live.current.path, files: live.current.files }),
        onChange: (t) => live.current.onChange(live.current.path, t),
        onOpenFile: (target) => live.current.onOpenFile(target),
        readOnly: readOnlyConf.current.of(EditorState.readOnly.of(!!readOnly)),
      }),
    });

  useEffect(() => {
    if (!host.current) return;
    const v = new EditorView({ parent: host.current, state: make(files[path] ?? "") });
    view.current = v;
    return () => {
      v.destroy();
      view.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Switch files: keep the old file's state, restore or create the new one's.
  const shown = useRef(path);
  useEffect(() => {
    const v = view.current;
    if (!v || shown.current === path) return;
    states.current.set(shown.current, v.state);
    shown.current = path;
    const kept = states.current.get(path);
    v.setState(kept && kept.doc.toString() === (files[path] ?? "") ? kept : make(files[path] ?? ""));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path]);

  // Text changed outside the editor (an example, a renamed file): replace it, keeping undo.
  const text = files[path] ?? "";
  useEffect(() => {
    const v = view.current;
    if (!v || v.state.doc.toString() === text) return;
    v.dispatch({ changes: { from: 0, to: v.state.doc.length, insert: text } });
  }, [text]);

  // Drop the kept states of files that are gone.
  useEffect(() => {
    for (const p of [...states.current.keys()]) if (!(p in files)) states.current.delete(p);
  }, [files]);

  useEffect(() => {
    view.current?.dispatch({ effects: readOnlyConf.current.reconfigure(EditorState.readOnly.of(!!readOnly)) });
  }, [readOnly, path]);

  useEffect(() => {
    const v = view.current;
    if (!v) return;
    v.dispatch(setDiagnostics(v.state, toCmDiagnostics(v.state.doc, diagnostics, path, main)));
  }, [diagnostics, path, main, text]);

  useImperativeHandle(ref, () => ({
    goTo(line, column = 1) {
      const v = view.current;
      if (!v) return;
      const l = v.state.doc.line(Math.min(Math.max(1, line), v.state.doc.lines));
      const at = Math.min(l.to, l.from + Math.max(0, column - 1));
      v.dispatch({ selection: EditorSelection.cursor(at), effects: EditorView.scrollIntoView(at, { y: "center" }) });
      v.focus();
    },
  }));

  return <div className={`editor${readOnly ? " readonly" : ""}`} ref={host} aria-label={`ODL source: ${path}`} />;
});
