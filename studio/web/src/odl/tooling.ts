// Every physical line of a resolved piece, once (11.2): hinges first, then the outline
// segments no hinge covers, then holes, then drawn lines. The same rule as the Python
// processor's `tooling_of_piece`, so the preview shows what an export writes.
import type { Piece, Point, Segment } from "./types";

export const TOL = 0.01;

export type Item = {
  /** Line kind name: cut, crease, perf, construction, ... */
  kind: string;
  /** tooling | marking | annotation */
  kindClass: string;
  /** Arguments of the kind; a custom kind is drawn by them. */
  args?: Record<string, unknown>;
  seg: Segment;
  /** Where it came from, for tooltips and tests. */
  source: "hinge" | "outline" | "hole" | "line";
  owner: string;
};

const MARKING = new Set(["glue_area", "grain_mark"]);
const ANNOTATION = new Set(["annotation", "construction"]);

export function kindClass(name: string, given?: string): string {
  if (given) return given;
  if (MARKING.has(name)) return "marking";
  if (ANNOTATION.has(name)) return "annotation";
  return "tooling";
}

const sub = (a: Point, b: Point): Point => [a[0] - b[0], a[1] - b[1]];
const len = (a: Point) => Math.hypot(a[0], a[1]);
const same = (a: Point, b: Point, tol: number) => len(sub(a, b)) <= tol;
const cross = (a: Point, b: Point) => a[0] * b[1] - a[1] * b[0];
const dot = (a: Point, b: Point) => a[0] * b[0] + a[1] * b[1];

function arcSweep(s: Extract<Segment, { type: "arc" }>): number {
  const a0 = Math.atan2(s.from[1] - s.center[1], s.from[0] - s.center[0]);
  const a1 = Math.atan2(s.to[1] - s.center[1], s.to[0] - s.center[0]);
  let d = s.ccw ? a1 - a0 : a0 - a1;
  while (d <= 1e-12) d += 2 * Math.PI;
  return d;
}

export function midpoint(s: Segment): Point {
  if (s.type === "line")
    return [(s.from[0] + s.to[0]) / 2, (s.from[1] + s.to[1]) / 2];
  if (s.type === "arc") {
    const r = len(sub(s.from, s.center));
    const a0 = Math.atan2(s.from[1] - s.center[1], s.from[0] - s.center[0]);
    const a = a0 + ((s.ccw ? 1 : -1) * arcSweep(s)) / 2;
    return [s.center[0] + r * Math.cos(a), s.center[1] + r * Math.sin(a)];
  }
  const t = 0.5;
  const u = 1 - t;
  const f = (i: 0 | 1) =>
    u * u * u * s.from[i] +
    3 * u * u * t * s.c1[i] +
    3 * u * t * t * s.c2[i] +
    t * t * t * s.to[i];
  return [f(0), f(1)];
}

function pointSegDistance(p: Point, s: Segment): number {
  if (s.type === "line") {
    const d = sub(s.to, s.from);
    const l2 = dot(d, d);
    const t = l2 ? Math.max(0, Math.min(1, dot(sub(p, s.from), d) / l2)) : 0;
    return len(sub(p, [s.from[0] + t * d[0], s.from[1] + t * d[1]]));
  }
  if (s.type === "arc") {
    const r = len(sub(s.from, s.center));
    const a0 = Math.atan2(s.from[1] - s.center[1], s.from[0] - s.center[0]);
    const ap = Math.atan2(p[1] - s.center[1], p[0] - s.center[0]);
    let d = s.ccw ? ap - a0 : a0 - ap;
    while (d < 0) d += 2 * Math.PI;
    while (d >= 2 * Math.PI) d -= 2 * Math.PI;
    if (d <= arcSweep(s) + 1e-9) return Math.abs(len(sub(p, s.center)) - r);
    return Math.min(len(sub(p, s.from)), len(sub(p, s.to)));
  }
  // Bezier: distance to a polyline of 32 steps.
  let best = Infinity;
  let prev = s.from;
  for (let i = 1; i <= 32; i++) {
    const t = i / 32;
    const u = 1 - t;
    const f = (k: 0 | 1) =>
      u * u * u * s.from[k] +
      3 * u * u * t * s.c1[k] +
      3 * u * t * t * s.c2[k] +
      t * t * t * s.to[k];
    const q: Point = [f(0), f(1)];
    best = Math.min(best, pointSegDistance(p, { type: "line", from: prev, to: q }));
    prev = q;
  }
  return best;
}

export function sameSeg(a: Segment, b: Segment, tol = TOL): boolean {
  if (a.type !== b.type) return false;
  const fwd = same(a.from, b.from, tol) && same(a.to, b.to, tol);
  const rev = same(a.from, b.to, tol) && same(a.to, b.from, tol);
  if (!fwd && !rev) return false;
  if (a.type === "line") return true;
  if (a.type === "arc" && b.type === "arc")
    return same(a.center, b.center, tol * 10) && (a.ccw === b.ccw) === fwd;
  return same(midpoint(a), midpoint(b), tol * 10);
}

/** Is all of `a` part of `b`? */
export function covered(a: Segment, b: Segment, tol = TOL): boolean {
  if (sameSeg(a, b, tol)) return true;
  if (a.type === "line" && b.type === "line") {
    const d = sub(b.to, b.from);
    const l = len(d);
    if (!l) return false;
    const u: Point = [d[0] / l, d[1] / l];
    const colinear =
      Math.abs(cross(u, sub(a.from, b.from))) <= tol &&
      Math.abs(cross(u, sub(a.to, b.from))) <= tol;
    return (
      colinear &&
      pointSegDistance(a.from, b) <= tol &&
      pointSegDistance(a.to, b) <= tol
    );
  }
  if (a.type === "arc" && b.type === "arc") {
    const ra = len(sub(a.from, a.center));
    const rb = len(sub(b.from, b.center));
    return (
      same(a.center, b.center, tol * 10) &&
      Math.abs(ra - rb) <= tol &&
      pointSegDistance(a.from, b) <= tol &&
      pointSegDistance(a.to, b) <= tol &&
      pointSegDistance(midpoint(a), b) <= tol
    );
  }
  return false;
}

export function toolingOfPiece(piece: Piece, tol = TOL): Item[] {
  const out: Item[] = [];
  const hingeSegs: Segment[] = [];
  for (const h of piece.hinges ?? []) {
    for (const s of h.segments) {
      hingeSegs.push(s);
      out.push({
        kind: h.kind.name,
        kindClass: kindClass(h.kind.name, h.kind.class),
        args: h.kind.args,
        seg: s,
        source: "hinge",
        owner: h.name,
      });
    }
  }
  const emitted: Segment[] = [];
  const taken = (s: Segment) =>
    hingeSegs.some((h) => covered(s, h, tol)) ||
    emitted.some((e) => sameSeg(s, e, tol));
  for (const p of piece.panels) {
    for (const s of p.outline) {
      if (taken(s)) continue;
      const kind = s.kind?.name ?? "cut";
      emitted.push(s);
      out.push({
        kind,
        kindClass: kindClass(kind, s.kind?.class),
        args: s.kind?.args,
        seg: s,
        source: "outline",
        owner: p.name,
      });
    }
    for (const hole of p.holes ?? [])
      for (const s of hole) {
        if (taken(s)) continue;
        emitted.push(s);
        out.push({
          kind: "cut",
          kindClass: "tooling",
          seg: s,
          source: "hole",
          owner: p.name,
        });
      }
  }
  for (const ln of piece.lines ?? [])
    for (const s of ln.segments) {
      if (emitted.some((e) => sameSeg(s, e, tol))) continue;
      emitted.push(s);
      out.push({
        kind: ln.kind.name,
        kindClass: kindClass(ln.kind.name, ln.kind.class),
        args: ln.kind.args,
        seg: s,
        source: "line",
        owner: ln.name,
      });
    }
  return out;
}
