// How each ODL line kind is drawn (chapter 6). Stroke widths and dash patterns are in
// screen pixels; the colours are design tokens (styles.css), so the preview follows the
// app's palette.

export type BuiltinLayer =
  | "cut"
  | "crease"
  | "score"
  | "perf"
  | "perf_crease"
  | "half_cut"
  | "kiss_cut"
  | "untooled"
  | "glue_area"
  | "grain_mark"
  | "nick"
  | "construction"
  | "annotation"
  | "dimension"
  | "text";

/** A custom kind (6.5) is a layer of its own, named like the kind, as in the DXF export. */
export type CustomLayer = `x_${string}`;

export type Layer = BuiltinLayer | CustomLayer;

export type LineStyle = {
  stroke: string;
  dash: number[];
  width: number;
  label: string;
  /** A folding line: the "Folds" quick filter shows these with the cut. */
  fold?: boolean;
};

export const LAYERS: Record<BuiltinLayer, LineStyle> = {
  cut: { stroke: "var(--line-cut)", dash: [], width: 1.6, label: "Cut" },
  crease: { stroke: "var(--line-crease)", dash: [7, 5], width: 1.4, label: "Crease", fold: true },
  score: { stroke: "var(--line-score)", dash: [10, 3], width: 1.4, label: "Score", fold: true },
  perf: { stroke: "var(--line-perf)", dash: [1.5, 3], width: 1.4, label: "Perforation", fold: true },
  perf_crease: {
    stroke: "var(--line-perf-crease)",
    dash: [7, 3, 1.5, 3],
    width: 1.4,
    label: "Perforated crease",
    fold: true,
  },
  half_cut: { stroke: "var(--line-half-cut)", dash: [12, 4], width: 1.6, label: "Half-cut", fold: true },
  kiss_cut: { stroke: "var(--line-kiss-cut)", dash: [4, 2], width: 1.4, label: "Kiss cut" },
  untooled: { stroke: "var(--line-untooled)", dash: [2, 4], width: 1, label: "Untooled", fold: true },
  glue_area: { stroke: "var(--line-glue)", dash: [3, 3], width: 1, label: "Glue area" },
  grain_mark: { stroke: "var(--line-grain)", dash: [], width: 1, label: "Grain" },
  nick: { stroke: "var(--line-nick)", dash: [], width: 1.2, label: "Nicks" },
  construction: { stroke: "var(--line-construction)", dash: [2, 3], width: 1, label: "Construction" },
  annotation: { stroke: "var(--line-annotation)", dash: [], width: 1, label: "Annotation" },
  dimension: { stroke: "var(--line-dimension)", dash: [], width: 1, label: "Dimensions" },
  text: { stroke: "var(--line-annotation)", dash: [], width: 1, label: "Text" },
};

export const LAYER_ORDER = Object.keys(LAYERS) as BuiltinLayer[];

export const isCustom = (layer: string): layer is CustomLayer => layer.startsWith("x_");

/** The layer of a line kind; a kind without a layer falls back by its class. */
export function layerOf(kind: string, kindClass?: string): Layer {
  if (kind in LAYERS) return kind as BuiltinLayer;
  if (isCustom(kind)) return kind;
  if (kindClass === "annotation") return "annotation";
  if (kindClass === "marking") return "glue_area";
  return "cut";
}

/** Dash pattern by what the tool of a custom kind does to the board (`action`, 6.5). */
const CUSTOM_DASH: Record<string, number[]> = {
  cutting: [],
  partial: [10, 3, 2, 3],
  pressing: [6, 4],
  none: [2, 3],
};

/** How a custom kind is drawn: one colour for all of them, the dash by its `action`. */
export function customStyle(name: string, args: Record<string, unknown> = {}): LineStyle {
  const action = typeof args.action === "string" && args.action in CUSTOM_DASH ? args.action : "none";
  const words = name.slice(2).replace(/_/g, " ");
  return {
    stroke: "var(--line-custom)",
    dash: CUSTOM_DASH[action],
    width: action === "none" ? 1 : 1.4,
    label: words ? words[0].toUpperCase() + words.slice(1) : name,
    fold: args.fold === true,
  };
}

/** The styles of the custom kinds a dieline uses, by layer. */
export type CustomStyles = Partial<Record<CustomLayer, LineStyle>>;

export function styleOf(layer: Layer, custom: CustomStyles = {}): LineStyle {
  return isCustom(layer) ? (custom[layer] ?? customStyle(layer)) : LAYERS[layer];
}

/** Legend order: the tooling kinds, then the custom kinds by name, then the other layers. */
export function inLegendOrder(present: Layer[]): Layer[] {
  const afterTooling = LAYER_ORDER.indexOf("untooled") + 0.5;
  const rank = (l: Layer) => (isCustom(l) ? afterTooling : LAYER_ORDER.indexOf(l));
  return [...new Set(present)].sort((a, b) => rank(a) - rank(b) || a.localeCompare(b));
}
