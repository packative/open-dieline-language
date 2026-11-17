"""Exact 2D geometry: affine frames, segments (line, arc, cubic Bezier) and loops.

Segments stay exact. Polylines are made only for boolean operations, containment and
overlap tests, which use shapely on finely flattened copies.
"""
from __future__ import annotations

import math

from shapely.geometry import LineString, Point, Polygon

FLAT = 1e-3          # chord error of flattened curves, mm
EPS = 1e-9
JOIN = 1e-6          # end points closer than this are joined when loops are stitched


def dist(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])


def near(p, q, tol=JOIN):
    return abs(p[0] - q[0]) <= tol and abs(p[1] - q[1]) <= tol and dist(p, q) <= tol


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def scale(a, k):
    return (a[0] * k, a[1] * k)


def unit(v):
    n = math.hypot(v[0], v[1])
    if n < 1e-300:
        return (0.0, 0.0)
    return (v[0] / n, v[1] / n)


def lerp(p, q, t):
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


class Xf:
    """An affine map: x' = a x + c y + e, y' = b x + d y + f."""

    __slots__ = ("a", "b", "c", "d", "e", "f")

    def __init__(self, a=1.0, b=0.0, c=0.0, d=1.0, e=0.0, f=0.0):
        self.a, self.b, self.c, self.d, self.e, self.f = a, b, c, d, e, f

    def apply(self, p):
        return (self.a * p[0] + self.c * p[1] + self.e, self.b * p[0] + self.d * p[1] + self.f)

    def vec(self, v):
        return (self.a * v[0] + self.c * v[1], self.b * v[0] + self.d * v[1])

    def __mul__(self, o):
        """self after o."""
        return Xf(self.a * o.a + self.c * o.b, self.b * o.a + self.d * o.b,
                  self.a * o.c + self.c * o.d, self.b * o.c + self.d * o.d,
                  self.a * o.e + self.c * o.f + self.e, self.b * o.e + self.d * o.f + self.f)

    @property
    def det(self):
        return self.a * self.d - self.b * self.c

    def inverse(self):
        k = self.det
        a, b, c, d = self.d / k, -self.b / k, -self.c / k, self.a / k
        return Xf(a, b, c, d, -(a * self.e + c * self.f), -(b * self.e + d * self.f))

    @property
    def is_identity(self):
        return (abs(self.a - 1) < EPS and abs(self.d - 1) < EPS and abs(self.b) < EPS
                and abs(self.c) < EPS and abs(self.e) < EPS and abs(self.f) < EPS)

    @property
    def rotation_deg(self):
        return math.degrees(math.atan2(self.b, self.a))

    @staticmethod
    def translate(p):
        return Xf(e=p[0], f=p[1])

    @staticmethod
    def rotate(deg):
        r = math.radians(deg)
        c, s = math.cos(r), math.sin(r)
        if abs(c) < 1e-15:
            c = 0.0
        if abs(s) < 1e-15:
            s = 0.0
        return Xf(c, s, -s, c)

    @staticmethod
    def flip_x():
        """x becomes -x: reflection about the y axis."""
        return Xf(a=-1.0)

    @staticmethod
    def flip_y():
        return Xf(d=-1.0)

    @staticmethod
    def frame(origin, xaxis, yaxis):
        return Xf(xaxis[0], xaxis[1], yaxis[0], yaxis[1], origin[0], origin[1])

    @staticmethod
    def reflect(point, direction):
        """Reflection about the line through `point` along `direction`."""
        u = unit(direction)
        a = u[0] * u[0] - u[1] * u[1]
        b = 2 * u[0] * u[1]
        m = Xf(a, b, b, -a)
        q = m.apply(point)
        m.e, m.f = point[0] - q[0], point[1] - q[1]
        return m


class Seg:
    """One segment. `type` is 'line', 'arc' or 'bezier'.

    `name` is the label of the edge it belongs to, `kind` an explicit line kind, `edge`
    the index of the declared edge of its panel (edge identity, 5.8).
    """

    __slots__ = ("type", "p0", "p1", "c", "ccw", "c1", "c2", "name", "kind", "edge")

    def __init__(self, type, p0, p1, c=None, ccw=True, c1=None, c2=None, name=None, kind=None, edge=None):
        self.type = type
        self.p0 = (float(p0[0]), float(p0[1]))
        self.p1 = (float(p1[0]), float(p1[1]))
        self.c = c
        self.ccw = ccw
        self.c1 = c1
        self.c2 = c2
        self.name = name
        self.kind = kind
        self.edge = edge

    def __repr__(self):
        return f"<{self.type} {self.p0}->{self.p1}{' ' + self.name if self.name else ''}>"

    # -- construction ------------------------------------------------------------
    @staticmethod
    def line(p0, p1, **kw):
        return Seg("line", p0, p1, **kw)

    @staticmethod
    def arc(p0, p1, c, ccw, **kw):
        return Seg("arc", p0, p1, c=(float(c[0]), float(c[1])), ccw=bool(ccw), **kw)

    @staticmethod
    def bezier(p0, c1, c2, p1, **kw):
        return Seg("bezier", p0, p1, c1=(float(c1[0]), float(c1[1])), c2=(float(c2[0]), float(c2[1])), **kw)

    def copy(self, **kw):
        s = Seg(self.type, self.p0, self.p1, self.c, self.ccw, self.c1, self.c2, self.name, self.kind, self.edge)
        for k, v in kw.items():
            setattr(s, k, v)
        return s

    # -- arcs ---------------------------------------------------------------------
    @property
    def radius(self):
        return dist(self.c, self.p0)

    def _angles(self):
        a0 = math.atan2(self.p0[1] - self.c[1], self.p0[0] - self.c[0])
        a1 = math.atan2(self.p1[1] - self.c[1], self.p1[0] - self.c[0])
        sweep = (a1 - a0) if self.ccw else (a0 - a1)
        sweep %= 2 * math.pi
        if sweep < 1e-12:
            sweep = 2 * math.pi if dist(self.p0, self.p1) < 1e-9 and self.radius > 1e-9 else sweep
        return a0, sweep

    @property
    def sweep(self):
        """Included angle in radians, positive."""
        return self._angles()[1]

    # -- measures ------------------------------------------------------------------
    def length(self):
        if self.type == "line":
            return dist(self.p0, self.p1)
        if self.type == "arc":
            return self.radius * self.sweep
        pts = self.flatten(1e-4)
        return sum(dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))

    def chord(self):
        return dist(self.p0, self.p1)

    def point(self, t):
        if t <= 0:
            return self.p0
        if t >= 1:
            return self.p1
        if self.type == "line":
            return lerp(self.p0, self.p1, t)
        if self.type == "arc":
            a0, sweep = self._angles()
            a = a0 + (t * sweep if self.ccw else -t * sweep)
            r = self.radius
            return (self.c[0] + r * math.cos(a), self.c[1] + r * math.sin(a))
        a, b, c = lerp(self.p0, self.c1, t), lerp(self.c1, self.c2, t), lerp(self.c2, self.p1, t)
        return lerp(lerp(a, b, t), lerp(b, c, t), t)

    def tangent(self, t):
        """Unit direction of travel at parameter t."""
        if self.type == "line":
            return unit(sub(self.p1, self.p0))
        if self.type == "arc":
            p = self.point(t)
            r = sub(p, self.c)
            return unit((-r[1], r[0]) if self.ccw else (r[1], -r[0]))
        if t <= 0:
            v = sub(self.c1, self.p0)
            if math.hypot(*v) < 1e-12:
                v = sub(self.c2, self.p0)
            return unit(v)
        if t >= 1:
            v = sub(self.p1, self.c2)
            if math.hypot(*v) < 1e-12:
                v = sub(self.p1, self.c1)
            return unit(v)
        return unit(sub(self.point(min(1, t + 1e-6)), self.point(max(0, t - 1e-6))))

    def t_at_length(self, s):
        total = self.length()
        if total <= 0:
            return 0.0
        if self.type != "bezier":
            return min(1.0, max(0.0, s / total))
        n = 256
        acc, prev = 0.0, self.p0
        for i in range(1, n + 1):
            p = self.point(i / n)
            d = dist(prev, p)
            if acc + d >= s:
                return (i - 1 + (s - acc) / d if d else i) / n
            acc += d
            prev = p
        return 1.0

    def reversed(self):
        if self.type == "line":
            return self.copy(p0=self.p1, p1=self.p0)
        if self.type == "arc":
            return self.copy(p0=self.p1, p1=self.p0, ccw=not self.ccw)
        return self.copy(p0=self.p1, p1=self.p0, c1=self.c2, c2=self.c1)

    def transformed(self, xf):
        s = self.copy(p0=xf.apply(self.p0), p1=xf.apply(self.p1))
        if self.type == "arc":
            s.c = xf.apply(self.c)
            if xf.det < 0:
                s.ccw = not self.ccw
        elif self.type == "bezier":
            s.c1, s.c2 = xf.apply(self.c1), xf.apply(self.c2)
        return s

    def sub(self, t0, t1):
        """The part between two parameters, t0 < t1."""
        if t0 <= EPS and t1 >= 1 - EPS:
            return self.copy()
        p0 = self.p0 if t0 <= EPS else self.point(t0)
        p1 = self.p1 if t1 >= 1 - EPS else self.point(t1)
        if self.type != "bezier":
            return self.copy(p0=p0, p1=p1)
        # de Casteljau, twice
        def split(seg_pts, t):
            a, b, c, d = seg_pts
            ab, bc, cd = lerp(a, b, t), lerp(b, c, t), lerp(c, d, t)
            abc, bcd = lerp(ab, bc, t), lerp(bc, cd, t)
            m = lerp(abc, bcd, t)
            return (a, ab, abc, m), (m, bcd, cd, d)
        pts = (self.p0, self.c1, self.c2, self.p1)
        if t1 < 1 - EPS:
            pts, _ = split(pts, t1)
        if t0 > EPS:
            _, pts = split(pts, t0 / t1 if t1 > 0 else 0)
        return self.copy(p0=pts[0], c1=pts[1], c2=pts[2], p1=pts[3])

    def flatten(self, tol=FLAT):
        if self.type == "line":
            return [self.p0, self.p1]
        if self.type == "arc":
            r = self.radius
            sweep = self.sweep
            if r <= tol:
                return [self.p0, self.p1]
            step = 2 * math.acos(max(-1.0, 1 - tol / r))
            n = max(2, int(math.ceil(sweep / step)))
            pts = [self.point(i / n) for i in range(n + 1)]
        else:
            ctrl = dist(self.p0, self.c1) + dist(self.c1, self.c2) + dist(self.c2, self.p1)
            n = int(min(256, max(8, math.ceil(math.sqrt(ctrl / max(tol, 1e-6)) * 0.75))))
            pts = [self.point(i / n) for i in range(n + 1)]
        pts[0], pts[-1] = self.p0, self.p1
        return pts

    def bbox(self):
        xs, ys = [self.p0[0], self.p1[0]], [self.p0[1], self.p1[1]]
        if self.type == "arc":
            a0, sweep = self._angles()
            r = self.radius
            for k in range(4):
                a = k * math.pi / 2
                d = ((a - a0) if self.ccw else (a0 - a)) % (2 * math.pi)
                if d < sweep:
                    xs.append(self.c[0] + r * math.cos(a))
                    ys.append(self.c[1] + r * math.sin(a))
        elif self.type == "bezier":
            for p in self.flatten(1e-4):
                xs.append(p[0])
                ys.append(p[1])
        return (min(xs), min(ys), max(xs), max(ys))

    def param_of(self, p, tol=1e-6):
        """Parameter of a point that lies on the segment, or None."""
        if self.type == "line":
            v = sub(self.p1, self.p0)
            ll = dot(v, v)
            if ll < 1e-24:
                return 0.0 if near(p, self.p0, tol) else None
            t = dot(sub(p, self.p0), v) / ll
            if abs(cross(sub(p, self.p0), v)) / math.sqrt(ll) > tol:
                return None
            e = tol / math.sqrt(ll)
            return min(1.0, max(0.0, t)) if -e <= t <= 1 + e else None
        if self.type == "arc":
            r = self.radius
            if abs(dist(p, self.c) - r) > tol:
                return None
            a0, sweep = self._angles()
            a = math.atan2(p[1] - self.c[1], p[0] - self.c[0])
            d = ((a - a0) if self.ccw else (a0 - a)) % (2 * math.pi)
            e = tol / max(r, 1e-12)
            if d <= sweep + e:
                return min(1.0, d / sweep)
            if d >= 2 * math.pi - e:
                return 0.0
            return None
        best, bt = None, None
        n = 400
        for i in range(n + 1):
            q = self.point(i / n)
            d = dist(p, q)
            if best is None or d < best:
                best, bt = d, i / n
        lo, hi = max(0.0, bt - 1 / n), min(1.0, bt + 1 / n)
        for _ in range(40):
            m1, m2 = lo + (hi - lo) / 3, hi - (hi - lo) / 3
            if dist(p, self.point(m1)) < dist(p, self.point(m2)):
                hi = m2
            else:
                lo = m1
        t = (lo + hi) / 2
        return t if dist(p, self.point(t)) <= max(tol, 1e-5) else None

    def area_term(self):
        """Contribution of the segment to the signed area of a loop (Green's theorem)."""
        if self.type == "line":
            return cross(self.p0, self.p1) / 2
        if self.type == "arc":
            th = self.sweep
            seg = self.radius ** 2 * (th - math.sin(th)) / 2
            return cross(self.p0, self.p1) / 2 + (seg if self.ccw else -seg)
        pts = self.flatten(1e-5)
        return sum(cross(pts[i], pts[i + 1]) for i in range(len(pts) - 1)) / 2


# ---- loops and paths ---------------------------------------------------------------

def path_length(segs):
    return sum(s.length() for s in segs)


def loop_area(segs):
    return sum(s.area_term() for s in segs)


def segs_bbox(segs):
    boxes = [s.bbox() for s in segs]
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def reverse_path(segs):
    return [s.reversed() for s in reversed(segs)]


def transform_path(segs, xf):
    return [s.transformed(xf) for s in segs]


def flatten_path(segs, tol=FLAT):
    pts = []
    for s in segs:
        f = s.flatten(tol)
        if pts and near(pts[-1], f[0], 1e-9):
            pts.extend(f[1:])
        else:
            pts.extend(f)
    return pts


def loop_points(segs, tol=FLAT):
    pts = flatten_path(segs, tol)
    if len(pts) > 1 and near(pts[0], pts[-1], 1e-9):
        pts.pop()
    return pts


def is_closed(segs, tol=JOIN):
    if not segs:
        return False
    for i, s in enumerate(segs):
        if not near(s.p1, segs[(i + 1) % len(segs)].p0, tol):
            return False
    return True


def polygon_of(outline, holes=()):
    return Polygon(loop_points(outline), [loop_points(h) for h in holes])


def linestring_of(segs):
    pts = flatten_path(segs)
    return LineString(pts)


def collinear(s1, s2, tol=1e-7):
    if s1.type != "line" or s2.type != "line":
        return False
    d1, d2 = unit(sub(s1.p1, s1.p0)), unit(sub(s2.p1, s2.p0))
    return abs(cross(d1, d2)) < 1e-9 and dot(d1, d2) > 0 and abs(cross(d1, sub(s2.p1, s1.p0))) < tol


def merge_collinear(segs, closed=True):
    """Merge consecutive collinear lines that carry no name and the same kind."""
    out = []
    for s in segs:
        if s.length() < 1e-9:
            continue
        if out and out[-1].name is None and s.name is None and out[-1].kind == s.kind \
                and out[-1].edge == s.edge and collinear(out[-1], s):
            out[-1] = out[-1].copy(p1=s.p1)
        else:
            out.append(s)
    if closed and len(out) > 2 and out[-1].name is None and out[0].name is None \
            and out[-1].kind == out[0].kind and out[-1].edge == out[0].edge and collinear(out[-1], out[0]):
        out[0] = out[0].copy(p0=out[-1].p0)
        out.pop()
    return out


def canonical_flip(p0, p1):
    """True when the hinge direction (5.3) runs from p1 to p0."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    if abs(dx) >= abs(dy) - 1e-9:
        return dx < 0
    return dy < 0


# ---- intersections -----------------------------------------------------------------

def _line_line(a, b):
    r, s = sub(a.p1, a.p0), sub(b.p1, b.p0)
    den = cross(r, s)
    if abs(den) < 1e-12 * max(1.0, math.hypot(*r) * math.hypot(*s)):
        return []
    qp = sub(b.p0, a.p0)
    t, u = cross(qp, s) / den, cross(qp, r) / den
    ea, eb = 1e-9 / max(math.hypot(*r), 1e-12), 1e-9 / max(math.hypot(*s), 1e-12)
    if -ea <= t <= 1 + ea and -eb <= u <= 1 + eb:
        return [(min(1, max(0, t)), min(1, max(0, u)), lerp(a.p0, a.p1, t))]
    return []


def _circle_points_line(line, c, r):
    d = sub(line.p1, line.p0)
    f = sub(line.p0, c)
    a = dot(d, d)
    if a < 1e-24:
        return []
    b = 2 * dot(f, d)
    cc = dot(f, f) - r * r
    disc = b * b - 4 * a * cc
    if disc < -1e-9 * max(1.0, a * r * r):
        return []
    disc = math.sqrt(max(0.0, disc))
    ts = {(-b - disc) / (2 * a), (-b + disc) / (2 * a)}
    return [lerp(line.p0, line.p1, t) for t in sorted(ts)]


def _circle_circle(c1, r1, c2, r2):
    d = dist(c1, c2)
    if d < 1e-12 or d > r1 + r2 + 1e-9 or d < abs(r1 - r2) - 1e-9:
        return []
    a = (r1 * r1 - r2 * r2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, r1 * r1 - a * a))
    u = unit(sub(c2, c1))
    m = add(c1, scale(u, a))
    if h < 1e-9:
        return [m]
    return [(m[0] - u[1] * h, m[1] + u[0] * h), (m[0] + u[1] * h, m[1] - u[0] * h)]


def intersect(a, b):
    """Crossing points of two segments: a list of (t_a, t_b, point)."""
    if a.type == "bezier" or b.type == "bezier":
        out = []
        pa = a.flatten(1e-4) if a.type == "bezier" else None
        pb = b.flatten(1e-4) if b.type == "bezier" else None
        parts_a = [Seg.line(pa[i], pa[i + 1]) for i in range(len(pa) - 1)] if pa else [a]
        parts_b = [Seg.line(pb[i], pb[i + 1]) for i in range(len(pb) - 1)] if pb else [b]
        for x in parts_a:
            for y in parts_b:
                for _, _, p in intersect(x, y):
                    ta, tb = a.param_of(p, 1e-4), b.param_of(p, 1e-4)
                    if ta is not None and tb is not None and not any(near(p, q[2], 1e-5) for q in out):
                        out.append((ta, tb, p))
        return out
    if a.type == "line" and b.type == "line":
        return _line_line(a, b)
    if a.type == "line":
        pts = _circle_points_line(a, b.c, b.radius)
    elif b.type == "line":
        pts = _circle_points_line(b, a.c, a.radius)
    else:
        pts = _circle_circle(a.c, a.radius, b.c, b.radius)
    out = []
    for p in pts:
        ta, tb = a.param_of(p, 1e-7), b.param_of(p, 1e-7)
        if ta is not None and tb is not None:
            out.append((ta, tb, p))
    return out


def split_at(seg, ts):
    """Split a segment at the given parameters; returns the parts in order."""
    cuts = sorted(t for t in ts if 1e-9 < t < 1 - 1e-9)
    uniq = []
    for t in cuts:
        if not uniq or abs(t - uniq[-1]) * max(seg.length(), 1e-9) > 1e-7:
            uniq.append(t)
    if not uniq:
        return [seg.copy()]
    bounds = [0.0] + uniq + [1.0]
    return [seg.sub(bounds[i], bounds[i + 1]) for i in range(len(bounds) - 1)]


def stitch(pieces, tol=1e-5):
    """Join pieces end to end into closed loops. Returns (loops, leftover)."""
    left = list(pieces)
    loops = []
    while left:
        cur = [left.pop(0)]
        closed = False
        while True:
            if near(cur[-1].p1, cur[0].p0, tol) and (len(cur) > 1 or cur[0].type != "line"):
                closed = True
                break
            best, bd = None, tol
            for i, s in enumerate(left):
                d = dist(cur[-1].p1, s.p0)
                if d <= bd:
                    best, bd = i, d
            if best is None:
                break
            cur.append(left.pop(best))
        if not closed:
            return loops, cur + left
        for i, s in enumerate(cur):          # snap joints
            cur[(i + 1) % len(cur)].p0 = s.p1
        loops.append(cur)
    return loops, []


def loop_difference(outline, cut, inside_cut, inside_panel):
    """Exact outline of `outline` minus the closed loop `cut` (both counter-clockwise).

    `inside_cut(p)` and `inside_panel(p)` classify a point. Returns a list of loops, or
    None when the pieces do not close (the caller then falls back to a polyline).
    """
    cuts_a = [[] for _ in outline]
    cuts_b = [[] for _ in cut]
    found = False
    for i, a in enumerate(outline):
        for j, b in enumerate(cut):
            for ta, tb, _ in intersect(a, b):
                cuts_a[i].append(ta)
                cuts_b[j].append(tb)
                found = True
    if not found:
        return None
    pieces = []
    for i, a in enumerate(outline):
        for part in split_at(a, cuts_a[i]):
            if part.length() > 1e-9 and not inside_cut(part.point(0.5)):
                pieces.append(part)
    for j, b in enumerate(cut):
        for part in split_at(b, cuts_b[j]):
            if part.length() > 1e-9 and inside_panel(part.point(0.5)):
                r = part.reversed()
                r.name, r.edge, r.kind = None, None, None
                pieces.append(r)
    loops, leftover = stitch(pieces)
    if leftover or not loops:
        return None
    return loops


# ---- corners -----------------------------------------------------------------------

def _offset_locus(seg, at_end, r, left):
    """Points at distance r on one side of a segment: ('line', p, d) or ('circle', c, R)."""
    if seg.type == "line":
        d = unit(sub(seg.p1, seg.p0))
        n = (-d[1], d[0]) if left else (d[1], -d[0])
        return ("line", add(seg.p0, scale(n, r)), d)
    toward_centre = (seg.ccw == left)
    rad = seg.radius - r if toward_centre else seg.radius + r
    if rad <= 0:
        raise ValueError("the radius does not fit")
    return ("circle", seg.c, rad)


def _locus_meet(a, b):
    if a[0] == "line" and b[0] == "line":
        den = cross(a[2], b[2])
        if abs(den) < 1e-12:
            return []
        t = cross(sub(b[1], a[1]), b[2]) / den
        return [add(a[1], scale(a[2], t))]
    if a[0] == "line":
        far = Seg.line(add(a[1], scale(a[2], -1e6)), add(a[1], scale(a[2], 1e6)))
        return _circle_points_line(far, b[1], b[2])
    if b[0] == "line":
        return _locus_meet(b, a)
    return _circle_circle(a[1], a[2], b[1], b[2])


def _foot(seg, c):
    if seg.type == "line":
        d = unit(sub(seg.p1, seg.p0))
        return add(seg.p0, scale(d, dot(sub(c, seg.p0), d)))
    u = unit(sub(c, seg.c))
    return add(seg.c, scale(u, seg.radius))


def fillet(s1, s2, r):
    """Round the corner where s1 ends and s2 starts. Returns (s1', arc, s2')."""
    if s1.type == "bezier" or s2.type == "bezier" or (s1.type == "arc" and s2.type == "arc"):
        raise ValueError("a fillet is defined between a line and a line or an arc")
    d1, d2 = s1.tangent(1.0), s2.tangent(0.0)
    turn = cross(d1, d2)
    if abs(turn) < 1e-9:
        raise ValueError("the two segments are tangent; there is no corner to round")
    left = turn > 0
    centres = _locus_meet(_offset_locus(s1, True, r, left), _offset_locus(s2, False, r, left))
    if not centres:
        raise ValueError("the radius does not fit")
    corner = s1.p1
    c = min(centres, key=lambda p: dist(p, corner))
    q1, q2 = _foot(s1, c), _foot(s2, c)
    t1, t2 = s1.param_of(q1, 1e-6), s2.param_of(q2, 1e-6)
    if t1 is None or t2 is None:
        raise ValueError("the radius does not fit on both segments")
    a = s1.sub(0.0, t1) if t1 < 1 - 1e-12 else s1.copy()
    b = s2.sub(t2, 1.0) if t2 > 1e-12 else s2.copy()
    arc = Seg.arc(q1, q2, c, left, kind=s1.kind)
    a.p1, b.p0 = q1, q2
    return a, arc, b


def chamfer(s1, s2, c):
    l1, l2 = s1.length(), s2.length()
    if c > l1 + 1e-9 or c > l2 + 1e-9:
        raise ValueError("the chamfer does not fit on both segments")
    t1 = s1.t_at_length(l1 - c)
    t2 = s2.t_at_length(c)
    a, b = s1.sub(0.0, t1), s2.sub(t2, 1.0)
    return a, Seg.line(a.p1, b.p0, kind=s1.kind), b


# ---- shared boundaries ---------------------------------------------------------------

def _overlap(a, b, tol):
    """The part of segment a that segment b also covers, or None."""
    if a.type != b.type:
        return None
    if a.type == "line":
        d = unit(sub(a.p1, a.p0))
        la = a.length()
        if la < tol:
            return None
        if abs(cross(d, sub(b.p0, a.p0))) > tol or abs(cross(d, sub(b.p1, a.p0))) > tol:
            return None
        u0, u1 = dot(sub(b.p0, a.p0), d), dot(sub(b.p1, a.p0), d)
        lo, hi = max(0.0, min(u0, u1)), min(la, max(u0, u1))
        if hi - lo <= tol:
            return None
        return a.sub(lo / la, hi / la)
    if a.type == "arc":
        if dist(a.c, b.c) > tol or abs(a.radius - b.radius) > tol:
            return None
        t0, t1 = a.param_of(b.p0, tol), a.param_of(b.p1, tol)
        ts = []
        if t0 is not None:
            ts.append(t0)
        if t1 is not None:
            ts.append(t1)
        if b.param_of(a.p0, tol) is not None:
            ts.append(0.0)
        if b.param_of(a.p1, tol) is not None:
            ts.append(1.0)
        if len(ts) < 2:
            return None
        lo, hi = min(ts), max(ts)
        if (hi - lo) * a.length() <= tol:
            return None
        mid = a.point((lo + hi) / 2)
        if b.param_of(mid, tol) is None:
            return None
        return a.sub(lo, hi)
    same = near(a.p0, b.p0, tol) and near(a.p1, b.p1, tol) and near(a.c1, b.c1, tol) and near(a.c2, b.c2, tol)
    rev = near(a.p0, b.p1, tol) and near(a.p1, b.p0, tol) and near(a.c1, b.c2, tol) and near(a.c2, b.c1, tol)
    return a.copy() if (same or rev) else None


def shared_boundary(loop_a, loop_b, tol):
    """Parts of loop_a that also lie on loop_b, in the order and direction of loop_a."""
    out = []
    for a in loop_a:
        for b in loop_b:
            part = _overlap(a, b, tol)
            if part is not None:
                part.name, part.kind = None, None
                out.append(part)
    merged = []
    for s in out:
        if merged and collinear(merged[-1], s) and near(merged[-1].p1, s.p0, tol):
            merged[-1] = merged[-1].copy(p1=s.p1)
        else:
            merged.append(s)
    return merged


def point_on_path(segs, p, tol):
    for s in segs:
        if s.param_of(p, tol) is not None:
            return True
    return False


def dist_point_segs(segs, p):
    return linestring_of(segs).distance(Point(p))
