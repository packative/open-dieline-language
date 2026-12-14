// What the editor knows about ODL draft 0.5: the vocabulary for highlighting and
// completion, and a light scan of a file for the names it declares. The scan reads text
// with regular expressions; the processor stays the judge of what a program means.

/** Reserved words (1.4). A test keeps this list equal to `odl_lang.reserved_words()`. */
export const RESERVED = [
  "about", "along", "and", "arc", "as", "at", "bulge", "ccw", "chamfer", "check", "close", "component",
  "curve", "cw", "design", "dimension", "draw", "drawing", "drawn", "else", "export", "false", "fillet",
  "fit", "fold", "folding", "follow", "for", "free", "from", "group", "hinge", "if", "import", "in", "into",
  "join", "kind", "large", "let", "line", "material", "merge", "meta", "mirror", "mirrored", "move", "nick",
  "not", "odl", "of", "on", "or", "output", "panel", "param", "path", "piece", "process", "radius", "relate",
  "require", "reversed", "rotate", "split", "step", "table", "text", "then", "through", "to", "true", "use",
  "via", "wrap",
] as const;

export const TYPES = ["length", "angle", "time", "number", "int", "bool", "string", "enum"] as const;

export const ROLES = ["wall", "base", "flap", "closure", "tuck", "dust", "glue", "lock", "gusset", "partition", "turn_in"];

export type Doc = { label: string; detail?: string; info: string };

/** Line kinds (chapter 6). A test keeps the names equal to the processor's. */
export const KINDS: Doc[] = [
  { label: "cut", detail: "tooling", info: "Cuts through the board. Free outline edges are `cut`. Args: `bridges`, `bridge_width`." },
  { label: "crease", detail: "tooling", info: "A fold line. `side: inside|outside`, `width`. A hinge is `crease` unless `as KIND` says otherwise." },
  { label: "score", detail: "tooling", info: "A partial cut for folding thick board. `side: inside|outside`." },
  { label: "perf", detail: "tooling", info: "Perforation: `cut`, `tie`, `pattern: straight|zipper`." },
  { label: "perf_crease", detail: "tooling", info: "Perforated crease: `cut`, `crease`." },
  { label: "half_cut", detail: "tooling", info: "Cuts part of the caliper: `side`, `depth: 50%`." },
  { label: "kiss_cut", detail: "tooling", info: "Cuts the top layer only: `side`." },
  { label: "untooled", detail: "tooling", info: "A fold without a tool." },
  { label: "glue_area", detail: "marking", info: "Where glue goes." },
  { label: "grain_mark", detail: "marking", info: "The grain or flute direction." },
  { label: "annotation", detail: "annotation", info: "A note on the drawing; not tooled." },
  { label: "construction", detail: "annotation", info: "A helper line; not tooled." },
];

/** Shapes and functions, with their signatures. */
export const FUNCTIONS: Doc[] = [
  { label: "rect", detail: "rect(w, h, round: r, origin: center)", info: "A rectangle. Origin lower-left unless `origin: center`." },
  { label: "circle", detail: "circle(d)", info: "A circle of diameter `d`, centred on its origin." },
  { label: "ellipse", detail: "ellipse(w, h)", info: "An ellipse, centred on its origin." },
  { label: "slot", detail: "slot(w, h)", info: "A slot with round ends, centred on its origin." },
  { label: "polygon", detail: "polygon(n, d)", info: "A regular polygon of `n` sides, diameter `d`." },
  { label: "extend", detail: "extend(depth, inset: i, taper: a, round: r, chamfer: c)", info: "A flap over the edge given with `on`. A pair is `(left, right)` on a horizontal hinge." },
  { label: "min", detail: "min(a, b, …)", info: "The smallest value." },
  { label: "max", detail: "max(a, b, …)", info: "The largest value." },
  { label: "clamp", detail: "clamp(x, lo, hi)", info: "`x` limited to `lo..hi`." },
  { label: "abs", detail: "abs(x)", info: "The absolute value." },
  { label: "sqrt", detail: "sqrt(x)", info: "The square root." },
  { label: "hypot", detail: "hypot(a, b)", info: "√(a² + b²)." },
  { label: "floor", detail: "floor(x)", info: "Rounded down." },
  { label: "ceil", detail: "ceil(x)", info: "Rounded up." },
  { label: "round", detail: "round(x)", info: "Rounded to the nearest." },
  { label: "mod", detail: "mod(a, b)", info: "The remainder of `a / b`." },
  { label: "sin", detail: "sin(angle)", info: "Sine." },
  { label: "cos", detail: "cos(angle)", info: "Cosine." },
  { label: "tan", detail: "tan(angle)", info: "Tangent." },
  { label: "asin", detail: "asin(x)", info: "Arc sine, an angle." },
  { label: "acos", detail: "acos(x)", info: "Arc cosine, an angle." },
  { label: "atan", detail: "atan(x)", info: "Arc tangent, an angle." },
  { label: "atan2", detail: "atan2(y, x)", info: "The angle of `(x, y)`." },
  { label: "len", detail: "len(list)", info: "The number of items." },
  { label: "distance", detail: "distance(a, b)", info: "The distance between two points." },
  { label: "bounds", detail: "bounds()", info: "The bounding box of the piece: `.width`, `.height`." },
  { label: "min_gap", detail: "min_gap(a, b)", info: "The smallest gap between two entities." },
  { label: "panel_at", detail: "panel_at(point)", info: "The panel at a point." },
  { label: "hinge_at", detail: "hinge_at(point)", info: "The hinge at a point." },
  { label: "axis", detail: "axis(point, angle)", info: "A line through a point, for `mirror … about`." },
];

/** Selectors after a panel or edge name (`front.right`, `lid.outer.length`). */
export const SELECTORS: Doc[] = [
  { label: "top", info: "The straight edge facing up on the flat blank." },
  { label: "bottom", info: "The straight edge facing down." },
  { label: "left", info: "The straight edge facing left." },
  { label: "right", info: "The straight edge facing right." },
  { label: "base", info: "The hinge edge of an `extend` panel." },
  { label: "outer", info: "The edge of an `extend` panel opposite its hinge." },
  { label: "side_a", info: "The side of an `extend` panel at its left or bottom end." },
  { label: "side_b", info: "The side of an `extend` panel at its right or top end." },
  { label: "width", info: "The panel's width as it lies on the blank." },
  { label: "height", info: "The panel's height as it lies on the blank." },
  { label: "center", info: "The panel's centre." },
  { label: "area", info: "The panel's area." },
  { label: "depth", info: "The extent of an attached panel away from its hinge." },
  { label: "inside", info: "The inside face, for joins." },
  { label: "outside", info: "The outside face, for joins." },
  { label: "length", info: "An edge's length." },
  { label: "chord", info: "The straight distance between an edge's ends." },
  { label: "start", info: "An edge's start point." },
  { label: "end", info: "An edge's end point." },
  { label: "mid", info: "An edge's midpoint." },
];

export const UNITS = ["mm", "cm", "m", "in", "pt", "deg", "rad", "s", "%"];

/** Statement templates offered at the start of a line; `${…}` are the fields to fill in. */
export const SNIPPETS: { label: string; detail: string; template: string }[] = [
  { label: "param", detail: "parameter", template: "param ${L}: length = ${100mm} in ${20mm}..${500mm} \"${Label}\"" },
  { label: "panel", detail: "attached panel", template: "panel ${name}: ${wall} = extend(${30mm}) on ${front.right}" },
  { label: "panel", detail: "free panel", template: "panel ${name}: ${wall} = rect(${L}, ${H})" },
  { label: "hinge", detail: "between panels", template: "hinge ${name}: ${a} ~ ${b}" },
  { label: "let", detail: "value", template: "let ${name} = ${value}" },
  { label: "material", detail: "board", template: "material ${board} = ${folding_boxboard} { caliper: ${0.4mm}  grain: ${x} }" },
  { label: "draw", detail: "linework", template: "draw ${cut} ${name} in ${panel} = ${circle(10mm)} at ${panel.center}" },
  { label: "use", detail: "component on an edge", template: "use ${name}: ${component}(${}) on ${edge}" },
  { label: "import", detail: "components of a file", template: "import \"${parts/closures.odl}\" as ${closures}" },
  { label: "component", detail: "edge component", template: "component ${name}(${depth}: length = ${20mm}) on edge {\n  panel ${flap}: ${flap} = extend(${depth}) on edge\n  export ${flap}\n}" },
  { label: "require", detail: "input check", template: "require ${condition} \"${message}\"" },
  { label: "check", detail: "result check", template: "check ${condition} \"${message}\"" },
  { label: "output", detail: "shown value", template: "output ${name} = ${expr} \"${Label}\"" },
  { label: "if", detail: "condition", template: "if ${condition} {\n  ${}\n}" },
  { label: "for", detail: "loop", template: "for ${i} in ${0}..${3} {\n  ${}\n}" },
  { label: "folding", detail: "fold sequence", template: "folding ${erect} {\n  base: ${front}\n  step \"${Label}\" { fold ${panel} to ${90deg} }\n}" },
  { label: "design", detail: "new design", template: "design ${name} \"${Title}\" {\n  ${}\n}" },
];

// ---- scanning a file ------------------------------------------------------------------

export type ComponentSig = {
  name: string;
  params: { name: string; type: string; default?: string }[];
  on?: string;
  line: number;
};

export type Symbols = {
  imports: { path: string; alias: string; line: number }[];
  components: ComponentSig[];
  params: { name: string; type: string; label?: string; line: number }[];
  /** Panels, hinges, lets, materials, tables, instances, groups: every other declared name. */
  names: { name: string; kind: string; line: number }[];
};

const NAME = "[A-Za-z_][A-Za-z_0-9]*";

/** Remove comments and the text of strings, keeping offsets and line numbers. */
export function blankComments(text: string): string {
  return text.replace(/"(?:[^"\\\n]|\\.)*"|#[^\n]*/g, (m) => (m[0] === "#" ? " ".repeat(m.length) : m));
}

function lineAt(text: string, index: number): number {
  let n = 1;
  for (let i = 0; i < index; i++) if (text.charCodeAt(i) === 10) n++;
  return n;
}

/** Split a parameter list at top-level commas. */
function splitTop(s: string): string[] {
  const out: string[] = [];
  let depth = 0;
  let cur = "";
  for (const ch of s) {
    if ("([{".includes(ch)) depth++;
    if (")]}".includes(ch)) depth--;
    if (ch === "," && depth === 0) {
      out.push(cur);
      cur = "";
    } else cur += ch;
  }
  if (cur.trim()) out.push(cur);
  return out;
}

export function scan(text: string): Symbols {
  const src = blankComments(text);
  const out: Symbols = { imports: [], components: [], params: [], names: [] };
  for (const m of src.matchAll(new RegExp(`\\bimport\\s+"([^"]*)"\\s+as\\s+(${NAME})`, "g")))
    out.imports.push({ path: m[1], alias: m[2], line: lineAt(src, m.index ?? 0) });
  for (const m of src.matchAll(new RegExp(`\\bcomponent\\s+(${NAME})\\s*\\(([^)]*)\\)\\s*(?:on\\s+(${NAME}))?`, "g"))) {
    const params = splitTop(m[2]).map((p) => {
      const pm = new RegExp(`^\\s*(${NAME})\\s*:\\s*([^=]+?)\\s*(?:=\\s*(.+?))?\\s*$`, "s").exec(p);
      return pm ? { name: pm[1], type: pm[2].trim(), default: pm[3]?.trim() } : { name: p.trim(), type: "" };
    });
    out.components.push({ name: m[1], params, on: m[3], line: lineAt(src, m.index ?? 0) });
  }
  for (const m of src.matchAll(new RegExp(`\\bparam\\s+(${NAME})\\s*:\\s*(${NAME})`, "g"))) {
    const rest = text.slice((m.index ?? 0) + m[0].length).split("\n")[0];
    const label = /"((?:[^"\\]|\\.)*)"/.exec(rest)?.[1];
    out.params.push({ name: m[1], type: m[2], label, line: lineAt(src, m.index ?? 0) });
  }
  const decl: [RegExp, string][] = [
    [new RegExp(`\\bpanel\\s+(${NAME})`, "g"), "panel"],
    [new RegExp(`\\bhinge\\s+(${NAME})`, "g"), "hinge"],
    [new RegExp(`\\blet\\s+(${NAME})`, "g"), "value"],
    [new RegExp(`\\bmaterial\\s+(${NAME})`, "g"), "material"],
    [new RegExp(`\\btable\\s+(${NAME})`, "g"), "table"],
    [new RegExp(`\\buse\\s+(${NAME})\\s*:`, "g"), "instance"],
    [new RegExp(`\\bgroup\\s+(${NAME})`, "g"), "group"],
    [new RegExp(`\\boutput\\s+(${NAME})`, "g"), "output"],
    [new RegExp(`\\bmerge\\s+(${NAME})`, "g"), "panel"],
    [new RegExp(`\\bdraw\\s+${NAME}(?:\\([^)]*\\))?\\s+(${NAME})`, "g"), "line"],
    [new RegExp(`\\binto\\s+(${NAME})\\s*,\\s*(${NAME})`, "g"), "panel"],
  ];
  for (const [re, kind] of decl)
    for (const m of src.matchAll(re))
      for (const name of m.slice(1).filter(Boolean))
        out.names.push({ name, kind, line: lineAt(src, m.index ?? 0) });
  return out;
}

/** The workspace path an import names, relative to the importing file; null when it leaves the workspace. */
export function importTarget(from: string, spec: string): string | null {
  if (spec.startsWith("/")) return null;
  const parts = from.split("/").slice(0, -1);
  for (const p of spec.split("/")) {
    if (p === "" || p === ".") continue;
    if (p === "..") {
      if (!parts.length) return null;
      parts.pop();
    } else parts.push(p);
  }
  return parts.join("/");
}

/** A path relative to the importing file, for completing `import "…"`. */
export function relativePath(from: string, to: string): string {
  const a = from.split("/").slice(0, -1);
  const b = to.split("/");
  let i = 0;
  while (i < a.length && i < b.length - 1 && a[i] === b[i]) i++;
  return [...Array(a.length - i).fill(".."), ...b.slice(i)].join("/");
}

/** The components a file can use: its own, and `alias.name` for each import (one level). */
export function visibleComponents(
  path: string,
  files: Record<string, string>,
): { qualified: string; sig: ComponentSig; file: string }[] {
  const own = scan(files[path] ?? "");
  const out = own.components.map((sig) => ({ qualified: sig.name, sig, file: path }));
  for (const imp of own.imports) {
    const target = importTarget(path, imp.path);
    if (target === null || files[target] === undefined) continue;
    for (const sig of scan(files[target]).components)
      out.push({ qualified: `${imp.alias}.${sig.name}`, sig, file: target });
  }
  return out;
}
