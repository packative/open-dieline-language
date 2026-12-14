// ODL in CodeMirror: highlighting, completion, hover help and diagnostics.

import {
  autocompletion,
  closeBrackets,
  closeBracketsKeymap,
  completionKeymap,
  snippetCompletion,
  type Completion,
  type CompletionContext,
  type CompletionResult,
} from "@codemirror/autocomplete";
import { defaultKeymap, history, historyKeymap, indentWithTab } from "@codemirror/commands";
import {
  HighlightStyle,
  StreamLanguage,
  bracketMatching,
  indentOnInput,
  syntaxHighlighting,
  type StreamParser,
} from "@codemirror/language";
import { lintGutter, type Diagnostic as CmDiagnostic } from "@codemirror/lint";
import { highlightSelectionMatches, searchKeymap } from "@codemirror/search";
import { EditorState, type Extension } from "@codemirror/state";
import {
  EditorView,
  drawSelection,
  highlightActiveLine,
  highlightActiveLineGutter,
  hoverTooltip,
  keymap,
  lineNumbers,
} from "@codemirror/view";
import { tags as t } from "@lezer/highlight";
import type { Diagnostic } from "./types";
import {
  FUNCTIONS,
  KINDS,
  RESERVED,
  ROLES,
  SELECTORS,
  SNIPPETS,
  TYPES,
  importTarget,
  relativePath,
  scan,
  visibleComponents,
  type Doc,
} from "./language";

// ---- highlighting ------------------------------------------------------------------------

const KEYWORDS = new Set<string>(RESERVED.filter((w) => w !== "true" && w !== "false"));
const TYPE_SET = new Set<string>(TYPES);
const FUNCTION_SET = new Set(FUNCTIONS.map((f) => f.label));
const KIND_SET = new Set(KINDS.map((k) => k.label));
const ROLE_SET = new Set(ROLES);
const DECLARERS = new Set(["param", "panel", "hinge", "let", "material", "table", "component", "design",
  "group", "output", "piece", "folding", "use", "merge", "split", "mirror", "wrap", "free"]);

type State = { declare: boolean; afterAs: boolean };

export const odlParser: StreamParser<State> = {
  name: "odl",
  startState: () => ({ declare: false, afterAs: false }),
  token(stream, state) {
    if (stream.eatSpace()) return null;
    if (stream.match("#")) {
      stream.skipToEnd();
      return "comment";
    }
    if (stream.match(/^"(?:[^"\\]|\\.)*"?/)) return "string";
    if (stream.match(/^\d+(?:\.\d+)?(?:mm|cm|m|in|pt|deg|rad|s|%)?(?![A-Za-z_0-9])/)) return "number";
    const word = stream.match(/^[A-Za-z_][A-Za-z_0-9]*/) as RegExpMatchArray | null;
    if (word) {
      const w = word[0];
      const declare = state.declare;
      const afterAs = state.afterAs;
      state.declare = DECLARERS.has(w);
      state.afterAs = w === "as" || w === "kind" || w === "draw";
      if (w === "true" || w === "false") return "bool";
      if (KEYWORDS.has(w)) return "keyword";
      if (declare) return "variableName.definition";
      if (TYPE_SET.has(w)) return "typeName";
      if (afterAs && (KIND_SET.has(w) || w.startsWith("x_"))) return "atom";
      if (stream.match(/^\s*\(/, false))
        return FUNCTION_SET.has(w) ? "variableName.function.standard" : "variableName.function";
      if (stream.match(/^\s*:(?!:)/, false)) return "propertyName";
      if (KIND_SET.has(w) || ROLE_SET.has(w)) return "atom";
      return "variableName";
    }
    state.declare = false;
    state.afterAs = false;
    if (stream.match(/^(?:\.\.|==|!=|<=|>=|[<>+\-*/=~@])/)) return "operator";
    if (stream.match(/^[{}()[\]]/)) return "bracket";
    stream.next();
    return "punctuation";
  },
  languageData: { commentTokens: { line: "#" }, closeBrackets: { brackets: ["(", "[", "{", '"'] } },
};

export const odlLanguage = StreamLanguage.define(odlParser);

/** Colours from the design tokens in styles.css, so the editor follows the theme. */
export const odlHighlight = HighlightStyle.define([
  { tag: t.keyword, color: "var(--code-keyword)", fontWeight: "600" },
  { tag: t.comment, color: "var(--code-comment)", fontStyle: "italic" },
  { tag: t.string, color: "var(--code-string)" },
  { tag: t.number, color: "var(--code-number)" },
  { tag: t.bool, color: "var(--code-number)" },
  { tag: t.typeName, color: "var(--code-type)" },
  { tag: t.atom, color: "var(--code-atom)" },
  { tag: [t.function(t.variableName), t.standard(t.function(t.variableName))], color: "var(--code-function)" },
  { tag: t.definition(t.variableName), color: "var(--code-definition)", fontWeight: "600" },
  { tag: t.propertyName, color: "var(--code-property)" },
  { tag: t.operator, color: "var(--code-operator)" },
]);

// ---- completion ----------------------------------------------------------------------------

export type Workspace = { path: string; files: Record<string, string> };

function docInfo(d: Doc): Completion["info"] {
  return () => {
    const el = document.createElement("div");
    el.className = "cm-odl-doc";
    el.innerHTML = renderDoc(d.info);
    return el;
  };
}

/** Text made safe for innerHTML: source text in a tooltip must never become markup. */
export function escapeHtml(text: string): string {
  return text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function renderDoc(text: string): string {
  return escapeHtml(text).replace(/`([^`]+)`/g, "<code>$1</code>");
}

/** The completions at a position; `workspace()` gives the open file and every file. */
export function odlCompletions(workspace: () => Workspace) {
  return (ctx: CompletionContext): CompletionResult | null => {
    const { path, files } = workspace();
    const line = ctx.state.doc.lineAt(ctx.pos);
    const before = line.text.slice(0, ctx.pos - line.from);
    if (/#/.test(before.replace(/"(?:[^"\\]|\\.)*"/g, ""))) return null;

    // import "…": the other files, relative to this one
    const imp = /\bimport\s+"([^"]*)$/.exec(before);
    if (imp) {
      const options = Object.keys(files)
        .filter((p) => p !== path)
        .map((p) => ({ label: relativePath(path, p), type: "text", detail: "file" }));
      return { from: ctx.pos - imp[1].length, options, validFor: /^[^"]*$/ };
    }
    if (/"(?:[^"\\]|\\.)*$/.test(before.replace(/"(?:[^"\\]|\\.)*"/g, ""))) return null; // in a string

    const word = ctx.matchBefore(/[A-Za-z_][A-Za-z_0-9]*$/) ?? (ctx.explicit ? { from: ctx.pos, text: "" } : null);
    const from = word?.from ?? ctx.pos;
    const head = before.slice(0, before.length - (word?.text.length ?? 0));

    const components = visibleComponents(path, files);
    const own = scan(ctx.state.doc.toString());
    const kinds = (): CompletionResult => ({
      from,
      options: KINDS.map((k) => ({ label: k.label, type: "enum", detail: k.detail, info: docInfo(k) })),
    });

    // alias.component, or panel.selector
    const dotted = /([A-Za-z_][A-Za-z_0-9]*)\.$/.exec(head);
    if (dotted) {
      const alias = dotted[1];
      const fromImport = components.filter((c) => c.qualified.startsWith(alias + "."));
      if (fromImport.length)
        return {
          from,
          options: fromImport.map((c) => ({
            label: c.sig.name,
            type: "class",
            detail: signature(c.sig),
            info: `Component from ${c.file}`,
          })),
        };
      return {
        from,
        options: SELECTORS.map((s) => ({ label: s.label, type: "property", info: docInfo(s) })),
      };
    }
    if (!word && !ctx.explicit) return null;

    // line kinds after `as`, `kind`, `draw`
    if (/\b(as|kind|draw)\s+$/.test(head)) return kinds();
    // types after `param NAME:` or in a component's parameter list
    if (/\bparam\s+[A-Za-z_]\w*\s*:\s*$/.test(head) || /\bcomponent\s+\w+\s*\([^)]*\b\w+\s*:\s*$/.test(head))
      return { from, options: TYPES.map((x) => ({ label: x, type: "type" })) };
    // roles after `panel NAME:`
    if (/\b(panel|merge)\s+[A-Za-z_][\w[\]]*\s*:\s*$/.test(head))
      return { from, options: ROLES.map((r) => ({ label: r, type: "enum", detail: "role" })) };
    // components after `use NAME:`
    if (/\buse\s+[A-Za-z_][\w[\]]*\s*:\s*$/.test(head))
      return {
        from,
        options: [
          ...components.map((c) => ({
            label: c.qualified,
            type: "class",
            detail: signature(c.sig),
            apply: c.qualified + "(",
          })),
          ...own.imports.map((i) => ({ label: i.alias, type: "namespace", detail: i.path })),
        ],
      };
    // named arguments inside a call of a component or shape
    const call = openCall(head);
    const argOptions: Completion[] = [];
    if (call && /(?:\(|,)\s*$/.test(head)) {
      const comp = components.find((c) => c.qualified === call);
      if (comp)
        for (const p of comp.sig.params)
          argOptions.push({
            label: p.name + ": ",
            displayLabel: p.name,
            type: "property",
            detail: p.type + (p.default ? ` = ${p.default}` : ""),
            boost: 10,
          });
    }

    const atLineStart = /^\s*$/.test(head);
    const options: Completion[] = [...argOptions];
    if (atLineStart)
      for (const s of SNIPPETS)
        options.push(snippetCompletion(s.template, { label: s.label, detail: s.detail, type: "keyword", boost: 5 }));
    for (const k of KEYWORDS) options.push({ label: k, type: "keyword", boost: -2 });
    for (const f of FUNCTIONS)
      options.push({ label: f.label, type: "function", detail: f.detail, info: docInfo(f), apply: f.label + "(" });
    for (const p of own.params)
      options.push({ label: p.name, type: "variable", detail: `param ${p.type}`, info: p.label, boost: 3 });
    const seen = new Set(own.params.map((p) => p.name));
    for (const n of own.names)
      if (!seen.has(n.name)) {
        seen.add(n.name);
        options.push({ label: n.name, type: n.kind === "value" ? "variable" : "constant", detail: n.kind, boost: 2 });
      }
    for (const i of own.imports) options.push({ label: i.alias, type: "namespace", detail: `import ${i.path}` });
    return { from, options, validFor: /^[A-Za-z_][A-Za-z_0-9]*$/ };
  };
}

function signature(sig: { name: string; params: { name: string; type: string; default?: string }[]; on?: string }) {
  const ps = sig.params.map((p) => `${p.name}: ${p.type}${p.default ? ` = ${p.default}` : ""}`).join(", ");
  return `(${ps})${sig.on ? ` on ${sig.on}` : ""}`;
}

/** The dotted name of the innermost call still open in `text`, or null. */
export function openCall(text: string): string | null {
  let depth = 0;
  for (let i = text.length - 1; i >= 0; i--) {
    const ch = text[i];
    if (ch === ")") depth++;
    else if (ch === "(") {
      if (depth === 0) {
        const m = /([A-Za-z_][A-Za-z_0-9.]*)\s*$/.exec(text.slice(0, i));
        return m ? m[1] : null;
      }
      depth--;
    }
  }
  return null;
}

// ---- hover ------------------------------------------------------------------------------------

export function odlHover(workspace: () => Workspace) {
  return hoverTooltip((view, pos) => {
    const line = view.state.doc.lineAt(pos);
    const text = line.text;
    let s = pos - line.from;
    let e = s;
    while (s > 0 && /[\w.]/.test(text[s - 1])) s--;
    while (e < text.length && /[\w]/.test(text[e])) e++;
    if (s === e) return null;
    const full = text.slice(s, e);
    const word = full.split(".").pop() ?? full;
    const { path, files } = workspace();
    let html: string | null = null;
    const comp = visibleComponents(path, files).find((c) => c.qualified === full || c.qualified === word);
    const fn = FUNCTIONS.find((f) => f.label === word);
    const kind = KINDS.find((k) => k.label === word);
    const param = scan(view.state.doc.toString()).params.find((p) => p.name === word);
    if (comp)
      html = `<code>component ${escapeHtml(comp.qualified + signature(comp.sig))}</code><div class="muted">${escapeHtml(comp.file)}:${comp.sig.line}</div>`;
    else if (fn && text.slice(e).trimStart().startsWith("("))
      html = `<code>${renderDoc(fn.detail ?? fn.label)}</code><div>${renderDoc(fn.info)}</div>`;
    else if (kind)
      html = `<code>${escapeHtml(kind.label)}</code> <span class="muted">${escapeHtml(kind.detail ?? "")}</span><div>${renderDoc(kind.info)}</div>`;
    else if (param && full === word)
      html = `<code>param ${escapeHtml(`${param.name}: ${param.type}`)}</code>${param.label ? `<div>${renderDoc(param.label)}</div>` : ""}`;
    if (!html) return null;
    return {
      pos: line.from + s,
      end: line.from + e,
      above: true,
      create: () => {
        const dom = document.createElement("div");
        dom.className = "cm-odl-doc";
        dom.innerHTML = html!;
        return { dom };
      },
    };
  });
}

// ---- diagnostics ------------------------------------------------------------------------------

/** The processor's diagnostics for one file as CodeMirror diagnostics. */
export function toCmDiagnostics(doc: EditorState["doc"], diagnostics: Diagnostic[], path: string, main: string) {
  const out: CmDiagnostic[] = [];
  for (const d of diagnostics) {
    if ((d.file ?? main) !== path || !d.line || d.line > doc.lines) continue;
    const line = doc.line(d.line);
    const from = Math.min(line.to, line.from + Math.max(0, (d.column ?? 1) - 1));
    const rest = line.text.slice(from - line.from);
    const token = /^[\w.]+/.exec(rest)?.[0].length ?? 0;
    out.push({
      from,
      to: token ? from + token : line.to,
      severity: d.severity === "error" ? "error" : d.severity === "warning" ? "warning" : "info",
      message: `${d.code} ${d.message}`,
    });
  }
  return out;
}

/** Everything the editor needs, except the document and the diagnostics. */
export function odlExtensions(opts: {
  workspace: () => Workspace;
  onChange: (text: string) => void;
  readOnly: Extension;
  onOpenFile?: (path: string) => void;
}): Extension[] {
  return [
    lineNumbers(),
    highlightActiveLineGutter(),
    lintGutter(),
    history(),
    drawSelection(),
    indentOnInput(),
    bracketMatching(),
    closeBrackets(),
    highlightActiveLine(),
    highlightSelectionMatches(),
    odlLanguage,
    syntaxHighlighting(odlHighlight),
    autocompletion({ override: [odlCompletions(opts.workspace)], icons: true }),
    odlHover(opts.workspace),
    EditorState.tabSize.of(2),
    keymap.of([
      ...closeBracketsKeymap,
      ...completionKeymap,
      ...searchKeymap,
      ...historyKeymap,
      indentWithTab,
      ...defaultKeymap,
    ]),
    opts.readOnly,
    EditorView.updateListener.of((u) => {
      if (u.docChanged) opts.onChange(u.state.doc.toString());
    }),
    // Ctrl/Cmd-click on an import path or a component opens its file.
    EditorView.domEventHandlers({
      mousedown(event, view) {
        if (!(event.ctrlKey || event.metaKey) || !opts.onOpenFile) return false;
        const pos = view.posAtCoords({ x: event.clientX, y: event.clientY });
        if (pos === null) return false;
        const target = definitionFile(view.state, pos, opts.workspace());
        if (!target) return false;
        event.preventDefault();
        opts.onOpenFile(target);
        return true;
      },
    }),
  ];
}

/** The file an import path or an imported component at `pos` comes from. */
export function definitionFile(state: EditorState, pos: number, ws: Workspace): string | null {
  const line = state.doc.lineAt(pos);
  const imp = /\bimport\s+"([^"]*)"/.exec(line.text);
  if (imp) {
    const target = importTarget(ws.path, imp[1]);
    return target !== null && ws.files[target] !== undefined ? target : null;
  }
  let s = pos - line.from;
  let e = s;
  while (s > 0 && /[\w.]/.test(line.text[s - 1])) s--;
  while (e < line.text.length && /\w/.test(line.text[e])) e++;
  const name = line.text.slice(s, e);
  const comp = visibleComponents(ws.path, ws.files).find((c) => c.qualified === name);
  return comp && comp.file !== ws.path ? comp.file : null;
}
