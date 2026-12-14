"""Plane geometry for the ODL processor: segments, affine frames, outlines.

All coordinates are millimetres in the piece frame unless a function says otherwise.
A segment is a straight line, a circular arc or a cubic Bezier curve (11.3).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Iterable, Optional

TOL = 0.01  # the drawing tolerance (5.10); the evaluator may change it per design

Point = tuple[float, float]


# ---- vectors -----------------------------------------------------------------

def add(a: Point, b: Point) -> Point:
    return (a[0] + b[0], a[1] + b[1])


def sub(a: Point, b: Point) -> Point:
    return (a[0] - b[0], a[1] - b[1])


def mul(a: Point, k: float) -> Point:
    return (a[0] * k, a[1] * k)


def dot(a: Point, b: Point) -> float:
    return a[0] * b[0] + a[1] * b[1]


def cross(a: Point, b: Point) -> float:
    return a[0] * b[1] - a[1] * b[0]


def norm(a: Point) -> float:
    return math.hypot(a[0], a[1])


def unit(a: Point) -> Point:
    n = norm(a)
    return (a[0] / n, a[1] / n) if n > 1e-15 else (0.0, 0.0)


def dist(a: Point, b: Point) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def same(a: Point, b: Point, tol: float | None = None) -> bool:
    return dist(a, b) <= (TOL if tol is None else tol)


def perp(a: Point) -> Point:
    """Turned 90 degrees counter-clockwise."""
    return (-a[1], a[0])


def lerp(a: Point, b: Point, t: float) -> Point:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


# ---- affine frames -------------------------------------------------------------

@dataclass(frozen=True)
class Frame:
    """x' = a*x + b*y + e ; y' = c*x + d*y + f. Maps local coordinates to the piece frame."""

    a: float = 1.0
    b: float = 0.0
    c: float = 0.0
    d: float = 1.0
    e: float = 0.0
    f: float = 0.0

    @staticmethod
    def translate(x: float, y: float) -> "Frame":
        return Frame(e=x, f=y)

    @staticmethod
    def rotate(deg: float) -> "Frame":
        r = math.radians(deg)
        c, s = math.cos(r), math.sin(r)
        return Frame(c, -s, s, c, 0.0, 0.0)

    @staticmethod
    def mirror_y() -> "Frame":
        """Reflect about the local y axis: x becomes -x."""
        return Frame(-1.0, 0.0, 0.0, 1.0, 0.0, 0.0)

    @staticmethod
    def from_axes(origin: Point, x_axis: Point, y_axis: Point) -> "Frame":
        return Frame(x_axis[0], y_axis[0], x_axis[1], y_axis[1], origin[0], origin[1])

    @staticmethod
    def reflect_line(p: Point, direction: Point) -> "Frame":
        ux, uy = unit(direction)
        a, b, c, d = ux * ux - uy * uy, 2 * ux * uy, 2 * ux * uy, uy * uy - ux * ux
        e = p[0] - (a * p[0] + b * p[1])
        f = p[1] - (c * p[0] + d * p[1])
        return Frame(a, b, c, d, e, f)

    def __matmul__(self, o: "Frame") -> "Frame":
        """self @ o: apply o first, then self."""
        return Frame(
            self.a * o.a + self.b * o.c, self.a * o.b + self.b * o.d,
            self.c * o.a + self.d * o.c, self.c * o.b + self.d * o.d,
            self.a * o.e + self.b * o.f + self.e, self.c * o.e + self.d * o.f + self.f,
        )

    def pt(self, p: Point) -> Point:
        return (self.a * p[0] + self.b * p[1] + self.e, self.c * p[0] + self.d * p[1] + self.f)

    def vec(self, v: Point) -> Point:
        return (self.a * v[0] + self.b * v[1], self.c * v[0] + self.d * v[1])

    @property
    def det(self) -> float:
        return self.a * self.d - self.b * self.c

    @property
    def origin(self) -> Point:
        return (self.e, self.f)

    @property
    def mirrored(self) -> bool:
        return self.det < 0

    @property
    def rotation(self) -> float:
        """Angle of the local x axis, in degrees (of the unmirrored part)."""
        x = (self.a, self.c) if not self.mirrored else (-self.a, -self.c)
        return math.degrees(math.atan2(x[1], x[0]))

    def inv(self) -> "Frame":
        det = self.det
        a, b, c, d = self.d / det, -self.b / det, -self.c / det, self.a / det
        return Frame(a, b, c, d, -(a * self.e + b * self.f), -(c * self.e + d * self.f))


IDENTITY = Frame()


# ---- segments ------------------------------------------------------------------

@dataclass
class Seg:
    type: str                      # line | arc | bezier
    p0: Point
    p1: Point
    center: Optional[Point] = None  # arc
    ccw: bool = True                # arc
    c1: Optional[Point] = None      # bezier
    c2: Optional[Point] = None
    name: Optional[str] = None      # edge label (`as`)
    kind: object = None             # a Kind, or None for the default of its position
    edge: Optional[int] = None      # identity of the declared edge it belongs to
    large: bool = False             # construction only

    # -- basic properties --
    @property
    def radius(self) -> float:
        return dist(self.center, self.p0)

    def sweep(self) -> float:
        """Signed sweep of an arc in radians (positive counter-clockwise)."""
        a0 = math.atan2(self.p0[1] - self.center[1], self.p0[0] - self.center[0])
        a1 = math.atan2(self.p1[1] - self.center[1], self.p1[0] - self.center[0])
        s = a1 - a0
        if self.ccw:
            while s <= 1e-12:
                s += 2 * math.pi
        else:
            while s >= -1e-12:
                s -= 2 * math.pi
        return s

    def start_angle(self) -> float:
        return math.atan2(self.p0[1] - self.center[1], self.p0[0] - self.center[0])

    def length(self) -> float:
        if self.type == "line":
            return dist(self.p0, self.p1)
        if self.type == "arc":
            return abs(self.sweep()) * self.radius
        pts = self.flatten(64)
        return sum(dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))

    def at(self, t: float) -> Point:
        """Point at parameter t in [0, 1]."""
        if self.type == "line":
            return lerp(self.p0, self.p1, t)
        if self.type == "arc":
            a = self.start_angle() + self.sweep() * t
            r = self.radius
            return (self.center[0] + r * math.cos(a), self.center[1] + r * math.sin(a))
        u = 1 - t
        p0, c1, c2, p1 = self.p0, self.c1, self.c2, self.p1
        return (
            u ** 3 * p0[0] + 3 * u * u * t * c1[0] + 3 * u * t * t * c2[0] + t ** 3 * p1[0],
            u ** 3 * p0[1] + 3 * u * u * t * c1[1] + 3 * u * t * t * c2[1] + t ** 3 * p1[1],
        )

    def tangent(self, t: float) -> Point:
        if self.type == "line":
            return unit(sub(self.p1, self.p0))
        if self.type == "arc":
            p = self.at(t)
            r = sub(p, self.center)
            return unit(perp(r) if self.sweep() > 0 else mul(perp(r), -1))
        u = 1 - t
        p0, c1, c2, p1 = self.p0, self.c1, self.c2, self.p1
        d = (
            3 * u * u * (c1[0] - p0[0]) + 6 * u * t * (c2[0] - c1[0]) + 3 * t * t * (p1[0] - c2[0]),
            3 * u * u * (c1[1] - p0[1]) + 6 * u * t * (c2[1] - c1[1]) + 3 * t * t * (p1[1] - c2[1]),
        )
        return unit(d)

    def flatten(self, n: int | None = None) -> list[Point]:
        if self.type == "line":
            return [self.p0, self.p1]
        if n is None:
            if self.type == "arc":
                n = max(4, int(abs(self.sweep()) / (math.pi / 64)) + 1)
            else:
                n = 48
        return [self.at(i / n) for i in range(n + 1)]

    def param_of(self, p: Point) -> float:
        """Parameter of a point that lies on the segment (projected)."""
        if self.type == "line":
            d = sub(self.p1, self.p0)
            L2 = dot(d, d)
            return dot(sub(p, self.p0), d) / L2 if L2 > 0 else 0.0
        if self.type == "arc":
            a = math.atan2(p[1] - self.center[1], p[0] - self.center[0]) - self.start_angle()
            s = self.sweep()
            if s > 0:
                a %= 2 * math.pi
                if a > s + (2 * math.pi - s) / 2:
                    a -= 2 * math.pi
            else:
                a = -((-a) % (2 * math.pi))
                if a < s - (2 * math.pi + s) / 2:
                    a += 2 * math.pi
            return a / s
        best, bt = 1e18, 0.0
        for i in range(201):
            t = i / 200
            dd = dist(self.at(t), p)
            if dd < best:
                best, bt = dd, t
        return bt

    def split(self, t: float) -> tuple["Seg", "Seg"]:
        p = self.at(t)
        if self.type == "line":
            return replace(self, p1=p), replace(self, p0=p)
        if self.type == "arc":
            return replace(self, p1=p), replace(self, p0=p)
        # de Casteljau
        p0, c1, c2, p1 = self.p0, self.c1, self.c2, self.p1
        a, b, c = lerp(p0, c1, t), lerp(c1, c2, t), lerp(c2, p1, t)
        d, e = lerp(a, b, t), lerp(b, c, t)
        return replace(self, c1=a, c2=d, p1=p), replace(self, p0=p, c1=e, c2=c)

    def sub_range(self, t0: float, t1: float) -> "Seg":
        """The part of the segment between two parameters (t0 < t1)."""
        s = self
        if t1 < 1 - 1e-12:
            s = s.split(t1)[0]
            t0 = t0 / t1 if t1 > 0 else 0
        if t0 > 1e-12:
            s = s.split(t0)[1]
        return s

    def reversed(self) -> "Seg":
        if self.type == "line":
            return replace(self, p0=self.p1, p1=self.p0)
        if self.type == "arc":
            return replace(self, p0=self.p1, p1=self.p0, ccw=not self.ccw)
        return replace(self, p0=self.p1, p1=self.p0, c1=self.c2, c2=self.c1)

    def transformed(self, fr: Frame) -> "Seg":
        s = replace(self, p0=fr.pt(self.p0), p1=fr.pt(self.p1))
        if self.type == "arc":
            s.center = fr.pt(self.center)
            if fr.mirrored:
                s.ccw = not self.ccw
        elif self.type == "bezier":
            s.c1, s.c2 = fr.pt(self.c1), fr.pt(self.c2)
        return s

    def bbox(self) -> tuple[float, float, float, float]:
        if self.type == "line":
            xs, ys = (self.p0[0], self.p1[0]), (self.p0[1], self.p1[1])
            return min(xs), min(ys), max(xs), max(ys)
        if self.type == "arc":
            pts = [self.p0, self.p1]
            a0, s, r, c = self.start_angle(), self.sweep(), self.radius, self.center
            for k in range(-8, 9):
                ang = k * math.pi / 2
                rel = (ang - a0) / s if s else -1
                if 0 < rel < 1:
                    pts.append((c[0] + r * math.cos(ang), c[1] + r * math.sin(ang)))
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            return min(xs), min(ys), max(xs), max(ys)
        pts = self.flatten(64)
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)

    def mid(self) -> Point:
        return self.at(0.5)


def line(p0: Point, p1: Point, **kw) -> Seg:
    return Seg("line", p0, p1, **kw)


def arc_radius(p0: Point, p1: Point, r: float, ccw: bool = True, large: bool = False) -> Seg:
    """Arc from p0 to p1 with radius r. The shorter one unless `large`."""
    c = dist(p0, p1)
    if c < 1e-12:
        raise ValueError("an arc needs two different end points")
    if c > 2 * r + TOL:
        raise ValueError(f"the chord {c:.3f} mm is longer than the diameter {2 * r:.3f} mm")
    h = math.sqrt(max(r * r - (c / 2) ** 2, 0.0))
    m = lerp(p0, p1, 0.5)
    d = unit(sub(p1, p0))
    left = perp(d)
    # centre on the left of travel for ccw (short arc), on the right for cw
    side = 1 if ccw else -1
    if large:
        side = -side
    center = add(m, mul(left, side * h))
    return Seg("arc", p0, p1, center=center, ccw=ccw)


def arc_bulge(p0: Point, p1: Point, bulge: float) -> Seg:
    if abs(bulge) < 1e-12:
        return line(p0, p1)
    c = dist(p0, p1)
    theta = 4 * math.atan(bulge)          # included angle, signed (ccw positive)
    r = c / (2 * math.sin(abs(theta) / 2))
    m = lerp(p0, p1, 0.5)
    d = unit(sub(p1, p0))
    # the centre lies left of the travel direction for a ccw arc of less than 180 degrees;
    # cos turns negative beyond 180 degrees and moves it to the other side
    sgn = 1 if bulge > 0 else -1
    center = add(m, mul(perp(d), sgn * r * math.cos(abs(theta) / 2)))
    return Seg("arc", p0, p1, center=center, ccw=bulge > 0)


def bezier(p0: Point, c1: Point, c2: Point, p1: Point) -> Seg:
    return Seg("bezier", p0, p1, c1=c1, c2=c2)


def full_circle(center: Point, r: float) -> list[Seg]:
    a = (center[0] + r, center[1])
    b = (center[0] - r, center[1])
    return [Seg("arc", a, b, center=center, ccw=True), Seg("arc", b, a, center=center, ccw=True)]


def transform_all(segs: Iterable[Seg], fr: Frame) -> list[Seg]:
    return [s.transformed(fr) for s in segs]


# ---- loops ---------------------------------------------------------------------

def loop_points(segs: list[Seg]) -> list[Point]:
    pts: list[Point] = []
    for s in segs:
        f = s.flatten()
        pts.extend(f[:-1])
    return pts


def signed_area(segs: list[Seg]) -> float:
    pts = loop_points(segs)
    a = 0.0
    for i in range(len(pts)):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % len(pts)]
        a += x0 * y1 - x1 * y0
    # exact correction for arcs: the flattened polygon misses the circular segments
    for s in segs:
        if s.type == "arc":
            n = max(4, int(abs(s.sweep()) / (math.pi / 64)) + 1)
            r = s.radius
            dphi = abs(s.sweep()) / n
            seg_area = 0.5 * r * r * (dphi - math.sin(dphi)) * n
            a += 2 * seg_area * (1 if s.sweep() > 0 else -1)
    return a / 2


def bbox_of(segs: Iterable[Seg]) -> tuple[float, float, float, float]:
    xs0, ys0, xs1, ys1 = [], [], [], []
    for s in segs:
        b = s.bbox()
        xs0.append(b[0]); ys0.append(b[1]); xs1.append(b[2]); ys1.append(b[3])
    if not xs0:
        return (0.0, 0.0, 0.0, 0.0)
    return min(xs0), min(ys0), max(xs1), max(ys1)


def make_ccw(segs: list[Seg]) -> list[Seg]:
    if signed_area(segs) < 0:
        return [s.reversed() for s in reversed(segs)]
    return segs


def point_in_loop(p: Point, segs: list[Seg]) -> bool:
    pts = []
    for s in segs:
        pts.extend(s.flatten(None if s.type != "arc" else max(8, int(abs(s.sweep()) / (math.pi / 180)) + 1))[:-1])
    inside = False
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        if (y0 > p[1]) != (y1 > p[1]):
            x = x0 + (p[1] - y0) * (x1 - x0) / (y1 - y0)
            if x > p[0]:
                inside = not inside
    return inside


def point_seg_distance(p: Point, s: Seg) -> float:
    if s.type == "line":
        t = max(0.0, min(1.0, s.param_of(p)))
        return dist(p, s.at(t))
    if s.type == "arc":
        t = s.param_of(p)
        if 0 <= t <= 1:
            return abs(dist(p, s.center) - s.radius)
        return min(dist(p, s.p0), dist(p, s.p1))
    pts = s.flatten(64)
    return min(point_seg_distance(p, line(pts[i], pts[i + 1])) for i in range(len(pts) - 1))


def on_seg(p: Point, s: Seg, tol: float | None = None) -> bool:
    return point_seg_distance(p, s) <= (TOL if tol is None else tol)


def collinear(a: Seg, b: Seg, tol: float | None = None) -> bool:
    tol = TOL if tol is None else tol
    if a.type != "line" or b.type != "line":
        return False
    da = unit(sub(a.p1, a.p0))
    return (abs(cross(da, sub(b.p0, a.p0))) <= tol and abs(cross(da, sub(b.p1, a.p0))) <= tol)


def same_seg(a: Seg, b: Seg, tol: float | None = None) -> bool:
    """Same geometry, either direction."""
    tol = TOL if tol is None else tol
    if a.type != b.type:
        return False
    fwd = same(a.p0, b.p0, tol) and same(a.p1, b.p1, tol)
    rev = same(a.p0, b.p1, tol) and same(a.p1, b.p0, tol)
    if not (fwd or rev):
        return False
    if a.type == "line":
        return True
    if a.type == "arc":
        return same(a.center, b.center, tol * 10) and (a.ccw == b.ccw) == fwd
    return same(a.mid(), b.mid(), tol * 10)


def seg_covered_by(a: Seg, b: Seg, tol: float | None = None) -> bool:
    """Is all of `a` part of `b`?"""
    tol = TOL if tol is None else tol
    if same_seg(a, b, tol):
        return True
    if a.type == "line" and b.type == "line":
        return collinear(b, a, tol) and on_seg(a.p0, b, tol) and on_seg(a.p1, b, tol)
    if a.type == "arc" and b.type == "arc":
        return (same(a.center, b.center, tol * 10) and abs(a.radius - b.radius) <= tol
                and on_seg(a.p0, b, tol) and on_seg(a.p1, b, tol) and on_seg(a.mid(), b, tol))
    return False


# ---- intersections ---------------------------------------------------------------

def _line_line(a: Seg, b: Seg) -> list[Point]:
    d1, d2 = sub(a.p1, a.p0), sub(b.p1, b.p0)
    den = cross(d1, d2)
    if abs(den) < 1e-12:
        return []
    t = cross(sub(b.p0, a.p0), d2) / den
    u = cross(sub(b.p0, a.p0), d1) / den
    eps = 1e-9
    if -eps <= t <= 1 + eps and -eps <= u <= 1 + eps:
        return [add(a.p0, mul(d1, t))]
    return []


def _line_circle(a: Seg, c: Point, r: float) -> list[Point]:
    d = sub(a.p1, a.p0)
    f = sub(a.p0, c)
    A, B, C = dot(d, d), 2 * dot(f, d), dot(f, f) - r * r
    disc = B * B - 4 * A * C
    if disc < -1e-9 or A == 0:
        return []
    disc = math.sqrt(max(disc, 0))
    out = []
    for t in {(-B - disc) / (2 * A), (-B + disc) / (2 * A)}:
        if -1e-9 <= t <= 1 + 1e-9:
            out.append(add(a.p0, mul(d, t)))
    return out


def _circle_circle(c0: Point, r0: float, c1: Point, r1: float) -> list[Point]:
    d = dist(c0, c1)
    if d < 1e-12 or d > r0 + r1 + 1e-9 or d < abs(r0 - r1) - 1e-9:
        return []
    a = (r0 * r0 - r1 * r1 + d * d) / (2 * d)
    h = math.sqrt(max(r0 * r0 - a * a, 0))
    m = add(c0, mul(sub(c1, c0), a / d))
    off = mul(perp(unit(sub(c1, c0))), h)
    pts = [add(m, off), sub(m, off)]
    return pts if h > 1e-9 else pts[:1]


def _on_arc(p: Point, s: Seg) -> bool:
    t = s.param_of(p)
    return -1e-9 <= t <= 1 + 1e-9


def intersections(a: Seg, b: Seg) -> list[Point]:
    if a.type == "bezier" or b.type == "bezier":
        out = []
        pa, pb = a.flatten(), b.flatten()
        for i in range(len(pa) - 1):
            for j in range(len(pb) - 1):
                out.extend(_line_line(line(pa[i], pa[i + 1]), line(pb[j], pb[j + 1])))
        return out
    if a.type == "line" and b.type == "line":
        return _line_line(a, b)
    if a.type == "line" and b.type == "arc":
        return [p for p in _line_circle(a, b.center, b.radius) if _on_arc(p, b)]
    if a.type == "arc" and b.type == "line":
        return [p for p in _line_circle(b, a.center, a.radius) if _on_arc(p, a)]
    return [p for p in _circle_circle(a.center, a.radius, b.center, b.radius) if _on_arc(p, a) and _on_arc(p, b)]


def split_at_points(s: Seg, pts: Iterable[Point], tol: float | None = None) -> list[Seg]:
    """Split a segment at the given points (those that lie inside it)."""
    tol = TOL if tol is None else tol
    ts = sorted({round(s.param_of(p), 12) for p in pts
                 if on_seg(p, s, tol * 2) and not same(p, s.p0, tol) and not same(p, s.p1, tol)})
    ts = [t for t in ts if 1e-9 < t < 1 - 1e-9]
    if not ts:
        return [s]
    out, prev = [], 0.0
    for t in ts + [1.0]:
        part = s.sub_range(prev, t)
        out.append(part)
        prev = t
    # snap end points exactly
    for i in range(len(out) - 1):
        out[i + 1].p0 = out[i].p1
    out[0].p0, out[-1].p1 = s.p0, s.p1
    return out


def seg_distance(a: Seg, b: Seg) -> float:
    if intersections(a, b):
        return 0.0
    pa = a.flatten(24) if a.type != "line" else [a.p0, a.p1]
    pb = b.flatten(24) if b.type != "line" else [b.p0, b.p1]
    d = min(point_seg_distance(p, b) for p in pa)
    return min(d, min(point_seg_distance(p, a) for p in pb))


# ---- corners ---------------------------------------------------------------------

def fillet_lines(a: Seg, b: Seg, r: float) -> tuple[Seg, Seg, Seg]:
    """Round the corner between line a (ending at the corner) and line b (starting there)."""
    if a.type != "line" or b.type != "line":
        raise ValueError("a fillet needs two straight segments in this processor")
    p = a.p1
    u1 = unit(sub(a.p0, p))
    u2 = unit(sub(b.p1, p))
    cosang = max(-1.0, min(1.0, dot(u1, u2)))
    ang = math.acos(cosang)
    if ang < 1e-9 or abs(ang - math.pi) < 1e-9:
        raise ValueError("a fillet needs a corner")
    t = r / math.tan(ang / 2)
    if t > a.length() + TOL or t > b.length() + TOL:
        raise ValueError(f"a fillet of {r:g} mm does not fit on its segments")
    q1 = add(p, mul(u1, t))
    q2 = add(p, mul(u2, t))
    turn = cross(sub(p, a.p0), sub(b.p1, p))
    bis = unit(add(u1, u2))
    center = add(p, mul(bis, r / math.sin(ang / 2)))
    arc = Seg("arc", q1, q2, center=center, ccw=turn > 0, kind=a.kind)
    return replace(a, p1=q1), arc, replace(b, p0=q2)


def chamfer_lines(a: Seg, b: Seg, c: float) -> tuple[Seg, Seg, Seg]:
    if a.type != "line" or b.type != "line":
        raise ValueError("a chamfer needs two straight segments in this processor")
    p = a.p1
    q1 = add(p, mul(unit(sub(a.p0, p)), c))
    q2 = add(p, mul(unit(sub(b.p1, p)), c))
    return replace(a, p1=q1), line(q1, q2, kind=a.kind), replace(b, p0=q2)


def merge_collinear(segs: list[Seg], closed: bool = True) -> list[Seg]:
    """Merge consecutive straight segments on one line that carry no name and one kind."""
    if len(segs) < 2:
        return segs

    def can(x: Seg, y: Seg) -> bool:
        return (x.type == "line" and y.type == "line" and not x.name and not y.name
                and x.kind == y.kind and same(x.p1, y.p0)
                and abs(cross(unit(sub(x.p1, x.p0)), unit(sub(y.p1, y.p0)))) < 1e-9
                and dot(sub(x.p1, x.p0), sub(y.p1, y.p0)) > 0)

    out = [segs[0]]
    for s in segs[1:]:
        if can(out[-1], s):
            out[-1] = replace(out[-1], p1=s.p1)
        else:
            out.append(s)
    if closed and len(out) > 1 and can(out[-1], out[0]):
        out[0] = replace(out[-1], p1=out[0].p1)
        out.pop()
    return out


def chain(segs: list[Seg], tol: float | None = None) -> list[list[Seg]]:
    """Order loose segments into closed loops by their end points."""
    tol = TOL if tol is None else tol * 2
    rest = list(segs)
    loops = []
    while rest:
        cur = [rest.pop(0)]
        guard = 0
        while not same(cur[-1].p1, cur[0].p0, tol) and guard < 100000:
            guard += 1
            for i, s in enumerate(rest):
                if same(s.p0, cur[-1].p1, tol):
                    cur.append(rest.pop(i))
                    break
                if same(s.p1, cur[-1].p1, tol):
                    cur.append(rest.pop(i).reversed())
                    break
            else:
                break
        loops.append(cur)
    return loops
