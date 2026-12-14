// How each ODL line kind is drawn (chapter 6). Stroke widths and dash patterns are in
// screen pixels; the colours are design tokens (styles.css), so the preview follows the
// app's palette.

export type Layer =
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

export type LineStyle = {
  stroke: string;
  dash: number[];
  width: number;
  label: string;
  /** A folding line: the "Folds" quick filter shows these with the cut. */
  fold?: boolean;
};

export const LAYERS: Record<Layer, LineStyle> = {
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

export const LAYER_ORDER = Object.keys(LAYERS) as Layer[];

/** The layer of a line kind; an unknown kind falls back by its class. */
export function layerOf(kind: string, kindClass?: string): Layer {
  if (kind in LAYERS) return kind as Layer;
  if (kindClass === "annotation") return "annotation";
  if (kindClass === "marking") return "glue_area";
  return "cut";
}
