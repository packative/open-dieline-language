// A resolved dieline as drawable primitives in world millimetres (y up). Several pieces
// are laid out left to right with a gap, as the DXF export does.
import { dimensionLabel } from "./dimensionLabel";
import { toolingOfPiece } from "../odl/tooling";
import { textOf, type Piece, type Text, type Point, type Resolved, type Segment } from "../odl/types";
import { customStyle, isCustom, layerOf, type CustomStyles, type Layer } from "./lineStyle";

export type Primitive =
  | { kind: "seg"; layer: Layer; seg: Segment; owner: string }
  | {
      kind: "text";
      layer: Layer;
      at: Point;
      text: string;
      height: number;
      rotate: number;
      anchor: "start" | "middle" | "end";
      valign?: Text["valign"];
      mirrored?: boolean;
    };

export type PanelShape = {
  name: string;
  outline: Segment[];
  holes: Segment[][];
  label: Point;
  /** Width and height of the panel's box, to tell whether its name fits. */
  size: Point;
};

export type BBox = { x_min: number; y_min: number; x_max: number; y_max: number };

export type Scene = {
  primitives: Primitive[];
  /** The styles of the custom kinds (6.5) among the primitives. */
  custom: CustomStyles;
  panels: PanelShape[];
  pieces: { name: string; offset: number; bbox: BBox }[];
  bbox: BBox;
};

export const PIECE_GAP = 20;

function shift(p: Point, dx: number): Point {
  return [p[0] + dx, p[1]];
}

function shiftSeg(s: Segment, dx: number): Segment {
  if (s.type === "line") return { ...s, from: shift(s.from, dx), to: shift(s.to, dx) };
  if (s.type === "arc")
    return { ...s, from: shift(s.from, dx), to: shift(s.to, dx), center: shift(s.center, dx) };
  return {
    ...s,
    from: shift(s.from, dx),
    to: shift(s.to, dx),
    c1: shift(s.c1, dx),
    c2: shift(s.c2, dx),
  };
}

function segPoints(s: Segment): Point[] {
  if (s.type === "line") return [s.from, s.to];
  if (s.type === "bezier") return [s.from, s.c1, s.c2, s.to];
  // Arc: endpoints plus the axis extremes inside the sweep.
  const r = Math.hypot(s.from[0] - s.center[0], s.from[1] - s.center[1]);
  const a0 = Math.atan2(s.from[1] - s.center[1], s.from[0] - s.center[0]);
  const a1 = Math.atan2(s.to[1] - s.center[1], s.to[0] - s.center[0]);
  let sweep = s.ccw ? a1 - a0 : a0 - a1;
  while (sweep <= 1e-12) sweep += 2 * Math.PI;
  const pts: Point[] = [s.from, s.to];
  for (let k = 0; k < 4; k++) {
    const a = (k * Math.PI) / 2;
    let d = s.ccw ? a - a0 : a0 - a;
    while (d < 0) d += 2 * Math.PI;
    while (d >= 2 * Math.PI) d -= 2 * Math.PI;
    if (d <= sweep) pts.push([s.center[0] + r * Math.cos(a), s.center[1] + r * Math.sin(a)]);
  }
  return pts;
}

function bboxOfPoints(points: Point[]): BBox {
  let x_min = Infinity, y_min = Infinity, x_max = -Infinity, y_max = -Infinity;
  for (const [x, y] of points) {
    x_min = Math.min(x_min, x);
    y_min = Math.min(y_min, y);
    x_max = Math.max(x_max, x);
    y_max = Math.max(y_max, y);
  }
  if (!Number.isFinite(x_min)) return { x_min: 0, y_min: 0, x_max: 100, y_max: 100 };
  return { x_min, y_min, x_max, y_max };
}

function pieceBBox(p: Piece): BBox {
  if (p.bbox) {
    const [x_min, y_min, x_max, y_max] = p.bbox;
    return { x_min, y_min, x_max, y_max };
  }
  return bboxOfPoints(p.panels.flatMap((pn) => pn.outline.flatMap(segPoints)));
}

function sizeOf(outline: Segment[]): Point {
  const b = bboxOfPoints(outline.flatMap(segPoints));
  return [b.x_max - b.x_min, b.y_max - b.y_min];
}

/** A point well inside a panel for its name: the centroid of its outline vertices. */
function labelPoint(outline: Segment[]): Point {
  const pts = outline.flatMap((s) => [s.from]);
  const b = bboxOfPoints(pts);
  return [(b.x_min + b.x_max) / 2, (b.y_min + b.y_max) / 2];
}

export function buildScene(resolved: Resolved): Scene {
  const primitives: Primitive[] = [];
  const custom: CustomStyles = {};
  const panels: PanelShape[] = [];
  const pieces: Scene["pieces"] = [];
  let cursor = 0;
  resolved.pieces.forEach((piece, index) => {
    const bb = pieceBBox(piece);
    const dx = index === 0 ? 0 : cursor - bb.x_min;
    cursor = bb.x_max + dx + PIECE_GAP;
    pieces.push({
      name: piece.name,
      offset: dx,
      bbox: { ...bb, x_min: bb.x_min + dx, x_max: bb.x_max + dx },
    });
    for (const p of piece.panels)
      panels.push({
        name: p.name,
        outline: p.outline.map((s) => shiftSeg(s, dx)),
        holes: (p.holes ?? []).map((h) => h.map((s) => shiftSeg(s, dx))),
        label: shift(labelPoint(p.outline), dx),
        size: sizeOf(p.outline),
      });
    for (const item of toolingOfPiece(piece)) {
      const layer = layerOf(item.kind, item.kindClass);
      if (isCustom(layer)) {
        const style = (custom[layer] ??= customStyle(layer, item.args));
        // a custom kind on a hinge folds, whatever its arguments say
        if (item.source === "hinge") style.fold = true;
      }
      primitives.push({ kind: "seg", layer, seg: shiftSeg(item.seg, dx), owner: item.owner });
    }
    for (const n of piece.nicks ?? []) {
      const r = Math.max(n.width, 0.4);
      primitives.push({
        kind: "seg",
        layer: "nick",
        seg: {
          type: "arc",
          from: shift([n.at[0] + r, n.at[1]], dx),
          to: shift([n.at[0] + r, n.at[1]], dx),
          center: shift(n.at, dx),
          ccw: true,
        },
        owner: n.on ?? "nick",
      });
    }
    for (const d of piece.dimensions ?? []) dimension(primitives, d, dx, resolved.odl === "0.6");
    for (const t of piece.texts ?? [])
      primitives.push({
        kind: "text",
        layer: "text",
        at: shift(t.at, dx),
        text: textOf(t.string),
        height: t.height ?? 5,
        rotate: t.rotate ?? 0,
        valign: t.valign,
        mirrored: t.mirrored,
        anchor: t.anchor === "start" ? "start" : t.anchor === "end" ? "end" : "middle",
      });
  });
  const all = pieces.map((p) => p.bbox);
  const bbox = all.length
    ? {
        x_min: Math.min(...all.map((b) => b.x_min)),
        y_min: Math.min(...all.map((b) => b.y_min)),
        x_max: Math.max(...all.map((b) => b.x_max)),
        y_max: Math.max(...all.map((b) => b.y_max)),
      }
    : { x_min: 0, y_min: 0, x_max: 100, y_max: 100 };
  return { primitives, custom, panels, pieces, bbox };
}

/** A dimension: extension lines, the dimension line with ticks and its value. */
function dimension(out: Primitive[], d: NonNullable<Piece["dimensions"]>[number], dx: number, styled: boolean) {
  const a = shift(d.from, dx);
  const b = shift(d.to, dx);
  const along = d.along ?? "direct";
  // 7.x: the dimension line runs `offset` from the measured line, positive to its left.
  const off = d.offset ?? 10;
  let dir: Point;
  let q0: Point;
  if (along === "x") {
    dir = [Math.sign(b[0] - a[0]) || 1, 0];
    q0 = [b[0], a[1]];
  } else if (along === "y") {
    dir = [0, Math.sign(b[1] - a[1]) || 1];
    q0 = [a[0], b[1]];
  } else {
    const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    dir = [(b[0] - a[0]) / l, (b[1] - a[1]) / l];
    q0 = b;
  }
  const normal: Point = [-dir[1], dir[0]];
  const p: Point = [a[0] + normal[0] * off, a[1] + normal[1] * off];
  const q: Point = [q0[0] + normal[0] * off, q0[1] + normal[1] * off];
  const value = Math.hypot(q0[0] - a[0], q0[1] - a[1]);
  const seg = (from: Point, to: Point): Primitive => ({
    kind: "seg",
    layer: "dimension",
    seg: { type: "line", from, to },
    owner: d.name,
  });
  out.push(seg(a, p), seg(b, q), seg(p, q));
  const angle = (Math.atan2(dir[1], dir[0]) * 180) / Math.PI;
  const upright = angle > 90 || angle <= -90 ? angle + 180 : angle;
  out.push({
    kind: "text",
    layer: "dimension",
    at: [(p[0] + q[0]) / 2 + normal[0] * 2 * Math.sign(off || 1), (p[1] + q[1]) / 2 + normal[1] * 2 * Math.sign(off || 1)],
    text: dimensionLabel(d, value, styled),
    height: 3.5,
    rotate: upright,
    anchor: "middle",
  });
}
