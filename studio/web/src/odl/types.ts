// The resolved dieline of chapter 11, as `schema/odl-resolved.schema.json` defines it.

export type Point = [number, number];

export type Kind = {
  name: string;
  class?: "tooling" | "marking" | "annotation";
  args?: Record<string, unknown>;
};

export type Segment =
  | { type: "line"; from: Point; to: Point; name?: string; kind?: Kind }
  | {
      type: "arc";
      from: Point;
      to: Point;
      center: Point;
      ccw: boolean;
      name?: string;
      kind?: Kind;
    }
  | {
      type: "bezier";
      from: Point;
      c1: Point;
      c2: Point;
      to: Point;
      name?: string;
      kind?: Kind;
    };

export type LText = string | { text: string; translations?: Record<string, string> };

export type Panel = {
  name: string;
  role?: string;
  outline: Segment[];
  holes?: Segment[][];
  area?: number;
};

export type Hinge = {
  name: string;
  panels: [string, string];
  kind: Kind;
  segments: Segment[];
  curved?: boolean;
  angle?: number;
};

export type Line = {
  name: string;
  kind: Kind;
  panel?: string;
  closed: boolean;
  segments: Segment[];
};

export type Text = {
  name: string;
  string: LText;
  at: Point;
  panel?: string;
  rotate?: number;
  height?: number;
  anchor?: "center" | "start" | "end";
  valign?: "bottom" | "middle" | "top";
  mirrored?: boolean;
};

export type Dimension = {
  name: string;
  from: Point;
  to: Point;
  offset?: number;
  label?: LText;
  along?: "x" | "y" | "direct";
  decimals?: number;
  unit?: "mm" | "cm" | "m" | "in" | "pt";
};

export type Nick = { at: Point; width: number; on?: string };

export type Piece = {
  name: string;
  title?: LText;
  material?: string;
  covers?: string;
  bbox?: [number, number, number, number];
  panels: Panel[];
  hinges?: Hinge[];
  lines?: Line[];
  texts?: Text[];
  dimensions?: Dimension[];
  nicks?: Nick[];
};

export type Diagnostic = {
  code: string;
  severity: "error" | "warning" | "info";
  message: string;
  /** The imported file the position is in; absent for the main file. */
  file?: string;
  line?: number;
  column?: number;
};

export type Parameter = {
  value: unknown;
  /** The value the design was drawn with, for a parameter with `drawn at` (3.3). */
  drawn?: unknown;
  type: string;
  label?: LText;
  range?: [number, number];
  default?: unknown;
  values?: { name: string; label?: LText }[];
  unit?: string;
};

export type Resolved = {
  odl?: string;
  valid: boolean;
  design?: {
    name: string;
    title?: LText;
    parameters?: Record<string, Parameter>;
    outputs?: Record<string, { value: unknown; label?: LText }>;
  };
  pieces: Piece[];
  diagnostics: Diagnostic[];
};

export function textOf(t: LText | undefined): string {
  if (t === undefined) return "";
  return typeof t === "string" ? t : t.text;
}
