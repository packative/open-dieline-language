"""Shape values: the shape functions of 5.4 and the path builder of 5.5."""
from __future__ import annotations

import math

from .diagnostics import OdlError
from .geometry import (Seg, Xf, add, canonical_flip, chamfer, collinear, cross, dist, fillet, is_closed,
                       loop_area, near, polygon_of, reverse_path, scale, sub, transform_path, unit)

KAPPA = 0.5522847498307936


class Shape:
    """An outline or an open path.

    `segs` is the geometry. `edges` holds the declared extent of every edge, corner to
    corner; a segment points at its edge with `seg.edge`. Fillet arcs belong to no edge.
    """

    type_name = "shape"

    def __init__(self, segs, closed, edges=None, origin_kind="path"):
        self.segs = segs
        self.closed = closed
        if edges is None:
            edges = []
            for i, s in enumerate(segs):
                s.edge = i
                edges.append(s.copy())
        self.edges = edges
        self.origin_kind = origin_kind

    def transformed(self, xf):
        out = Shape(transform_path(self.segs, xf), self.closed, transform_path(self.edges, xf), self.origin_kind)
        return out

    def reversed(self):
        n = len(self.edges)
        segs = reverse_path(self.segs)
        for s in segs:
            if s.edge is not None:
                s.edge = n - 1 - s.edge
        return Shape(segs, self.closed, reverse_path(self.edges), self.origin_kind)

    def ccw(self):
        """The same closed shape in counter-clockwise order."""
        if self.closed and loop_area(self.segs) < 0:
            return self.reversed()
        return self

    def copy(self):
        return Shape([s.copy() for s in self.segs], self.closed, [e.copy() for e in self.edges], self.origin_kind)


class ExtendSpec:
    """The arguments of `extend(...)`; the outline is built when the panel is attached."""

    type_name = "shape"

    def __init__(self, depth, inset, taper, round, chamfer, node=None):
        self.depth, self.inset, self.taper, self.round, self.chamfer, self.node = depth, inset, taper, round, chamfer, node


def _e303(msg, node=None):
    return OdlError("E303", msg, node)


def apply_corners(segs, corners, closed, node=None):
    """Round or cut corners. corners[i] is None or (mode, value) for the corner at the end of segs[i]."""
    cur = [s.copy() for s in segs]
    extra = [None] * len(cur)
    n = len(cur)
    for i, spec in enumerate(corners):
        if not spec or spec[1] <= 1e-12:
            continue
        j = i + 1
        if j >= n:
            if not closed:
                raise _e303("a fillet or chamfer cannot follow the last segment of an open path", node)
            j = 0
        try:
            if spec[0] == "fillet":
                a, mid, b = fillet(cur[i], cur[j], spec[1])
            else:
                a, mid, b = chamfer(cur[i], cur[j], spec[1])
        except ValueError as exc:
            raise _e303(f"{spec[0]} of {spec[1]:g} mm: {exc}", node) from None
        mid.edge, mid.name = None, None
        cur[i], cur[j] = a, b
        extra[i] = mid
    out = []
    for i, s in enumerate(cur):
        if s.length() > 1e-9:
            out.append(s)
        if extra[i] is not None:
            out.append(extra[i])
    return out


def _closed_shape(points, corner=None, node=None, origin_kind="path"):
    segs = [Seg.line(points[i], points[(i + 1) % len(points)]) for i in range(len(points))]
    edges = []
    for i, s in enumerate(segs):
        s.edge = i
        edges.append(s.copy())
    if corner:
        segs = apply_corners(segs, [corner] * len(segs), True, node)
    return Shape(segs, True, edges, origin_kind)


def rect(w, h, round=0.0, chamfer_=0.0, center=False, node=None):
    if w <= 0 or h <= 0:
        raise _e303("a rectangle needs a positive width and height", node)
    if round > 0 and chamfer_ > 0:
        raise _e303("give `round` or `chamfer`, not both", node)
    c = max(round, chamfer_)
    if c > min(w, h) / 2 + 1e-9:
        raise _e303(f"corner of {c:g} mm is more than half the shorter side of the rectangle", node)
    c = min(c, min(w, h) / 2)
    x0, y0 = (-w / 2, -h / 2) if center else (0.0, 0.0)
    pts = [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)]
    corner = ("fillet", c) if round > 0 else ("chamfer", c) if chamfer_ > 0 else None
    return _closed_shape(pts, corner, node, "rect")


def circle(d, node=None):
    if d <= 0:
        raise _e303("a circle needs a positive diameter", node)
    r = d / 2
    segs = [Seg.arc((r, 0), (-r, 0), (0, 0), True), Seg.arc((-r, 0), (r, 0), (0, 0), True)]
    return Shape(segs, True, origin_kind="circle")


def ellipse(w, h, node=None):
    if w <= 0 or h <= 0:
        raise _e303("an ellipse needs a positive width and height", node)
    a, b = w / 2, h / 2
    k = KAPPA
    segs = [
        Seg.bezier((a, 0), (a, k * b), (k * a, b), (0, b)),
        Seg.bezier((0, b), (-k * a, b), (-a, k * b), (-a, 0)),
        Seg.bezier((-a, 0), (-a, -k * b), (-k * a, -b), (0, -b)),
        Seg.bezier((0, -b), (k * a, -b), (a, -k * b), (a, 0)),
    ]
    return Shape(segs, True, origin_kind="ellipse")


def slot(w, h, node=None):
    """Obround of overall size w x h, semicircular ends on the shorter sides."""
    if w <= 0 or h <= 0:
        raise _e303("a slot needs a positive width and height", node)
    if abs(w - h) < 1e-9:
        return circle(w, node)
    if w > h:
        r, s = h / 2, w / 2 - h / 2
        segs = [Seg.line((-s, -r), (s, -r)), Seg.arc((s, -r), (s, r), (s, 0), True),
                Seg.line((s, r), (-s, r)), Seg.arc((-s, r), (-s, -r), (-s, 0), True)]
    else:
        r, s = w / 2, h / 2 - w / 2
        segs = [Seg.line((r, -s), (r, s)), Seg.arc((r, s), (-r, s), (0, s), True),
                Seg.line((-r, s), (-r, -s)), Seg.arc((-r, -s), (r, -s), (0, -s), True)]
    return Shape(segs, True, origin_kind="slot")


def polygon(n, d, node=None):
    if n < 3 or d <= 0:
        raise _e303("a polygon needs at least 3 sides and a positive diameter", node)
    r = d / 2
    pts = [(r * math.cos(math.pi / 2 + 2 * math.pi * i / n), r * math.sin(math.pi / 2 + 2 * math.pi * i / n))
           for i in range(n)]
    return _closed_shape(pts, None, node, "polygon")


def arc_by_radius(p0, p1, r, ccw, large, tol, node=None):
    c = dist(p0, p1)
    if c < 1e-12:
        raise _e303("an arc needs two different end points", node)
    if r <= 0:
        raise _e303("an arc needs a positive radius", node)
    if c > 2 * r + max(tol, 1e-9):
        raise _e303(f"the chord ({c:g} mm) is longer than twice the radius ({r:g} mm)", node)
    h = math.sqrt(max(0.0, r * r - c * c / 4))
    d = unit(sub(p1, p0))
    left = (-d[1], d[0])
    mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    side = 1.0 if (ccw != large) else -1.0
    return Seg.arc(p0, p1, add(mid, scale(left, side * h)), ccw)


def arc_by_bulge(p0, p1, bulge, node=None):
    if abs(bulge) < 1e-12:
        return Seg.line(p0, p1)
    c = dist(p0, p1)
    if c < 1e-12:
        raise _e303("an arc needs two different end points", node)
    d = unit(sub(p1, p0))
    left = (-d[1], d[0])
    mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    off = (c / 2) * (1 - bulge * bulge) / (2 * bulge)
    return Seg.arc(p0, p1, add(mid, scale(left, off)), bulge > 0)


def bulge_of(seg):
    """The bulge of an arc segment: tan of a quarter of the included angle, positive for ccw."""
    b = math.tan(seg.sweep / 4)
    return b if seg.ccw else -b


class PathBuilder:
    """Collects the segments of a `path { ... }`."""

    def __init__(self, start, node=None):
        self.start = start
        self.cur = start
        self.items = []          # [seg, corner, ext]  ext: declared extent or None (fillet arc)
        self.closed = False
        self.node = node

    def add(self, seg, corner=None):
        seg.edge = None
        self.items.append([seg, corner, "own"])
        self.cur = seg.p1

    def follow(self, shape, reversed_=False, mirrored=False, rotate=0.0, node=None):
        if shape.closed:
            raise _e303("`follow` needs an open path", node)
        if self.items and self.items[-1][1]:
            raise _e303("a fillet or chamfer cannot stand directly before `follow`", node)
        sh = shape.reversed() if reversed_ else shape.copy()
        if not sh.segs:
            return
        if mirrored:
            a, b = sh.segs[0].p0, sh.segs[-1].p1
            if near(a, b, 1e-9):
                raise _e303("`follow ... mirrored` needs a path whose ends differ", node)
            sh = sh.transformed(Xf.reflect(a, sub(b, a)))
        if rotate:
            sh = sh.transformed(Xf.rotate(rotate))
        sh = sh.transformed(Xf.translate(sub(self.cur, sh.segs[0].p0)))
        for s in sh.segs:
            ext = sh.edges[s.edge] if s.edge is not None else None
            s.edge = None
            self.items.append([s, None, ext])
        self.cur = sh.segs[-1].p1

    def close(self, corner=None, name=None, kind=None):
        if not near(self.cur, self.start, 1e-7):
            seg = Seg.line(self.cur, self.start, name=name, kind=kind)
            self.add(seg, corner)
        elif corner and self.items:
            self.items[-1][1] = corner
        elif self.items:
            self.items[-1][0].p1 = self.start
        self.closed = True

    def build(self):
        items = self.items
        # merge consecutive collinear unnamed lines into one edge (5.2)
        merged = []
        for seg, corner, ext in items:
            if seg.length() < 1e-9:
                continue
            if merged:
                pseg, pcorner, pext = merged[-1]
                if (pext == "own" and ext == "own" and not pcorner and pseg.name is None and seg.name is None
                        and pseg.kind == seg.kind and collinear(pseg, seg)):
                    merged[-1] = [pseg.copy(p1=seg.p1), corner, "own"]
                    continue
            merged.append([seg, corner, ext])
        if self.closed and len(merged) > 2:
            fseg, fcorner, fext = merged[0]
            lseg, lcorner, lext = merged[-1]
            if (fext == "own" and lext == "own" and not lcorner and fseg.name is None and lseg.name is None
                    and fseg.kind == lseg.kind and collinear(lseg, fseg)):
                merged[0] = [fseg.copy(p0=lseg.p0), fcorner, "own"]
                merged.pop()
        edges, index = [], {}
        segs = []
        for seg, corner, ext in merged:
            if ext == "own":
                seg.edge = len(edges)
                edges.append(seg.copy())
            elif ext is None:
                seg.edge = None
            else:
                key = id(ext)
                if key not in index:
                    index[key] = len(edges)
                    edges.append(ext)
                seg.edge = index[key]
            segs.append(seg)
        corners = [c for _, c, _ in merged]
        if any(corners):
            segs = apply_corners(segs, corners, self.closed, self.node)
        return Shape(segs, self.closed, edges, "path")


def build_extend(spec, start, u, n, b, tol, node=None):
    """Outline of an `extend` flap (5.4) in the piece frame.

    `start` is the start of the hinge part, `u` the hinge direction, `n` the direction
    away from the parent, `b` the length of the part.
    """
    d = spec.depth
    i1, i2 = spec.inset
    a1, a2 = spec.taper
    if d <= tol:
        raise _e303("`extend` needs a positive depth", node)
    if abs(a1) >= 89.999 or abs(a2) >= 89.999:
        raise _e303("a taper must be less than 90 degrees", node)
    base = b - i1 - i2
    if base <= tol:
        raise _e303(f"the base of the flap ({base:g} mm) is not longer than the tolerance", node)
    t1, t2 = math.tan(math.radians(a1)), math.tan(math.radians(a2))
    pa, pb = (i1, 0.0), (b - i2, 0.0)
    pc, pd = (b - i2 - d * t2, d), (i1 + d * t1, d)
    if pc[0] - pd[0] < -1e-9:
        raise _e303("the sides of the flap cross: the tapers are too large for its depth", node)
    segs = [Seg.line(pa, pb, name="base"), Seg.line(pb, pc, name="side_b"),
            Seg.line(pc, pd, name="outer"), Seg.line(pd, pa, name="side_a")]
    edges = []
    for i, s in enumerate(segs):
        s.edge = i
        edges.append(s.copy())
    if spec.round and spec.chamfer and (max(spec.round) > 0 and max(spec.chamfer) > 0):
        raise _e303("give `round` or `chamfer`, not both", node)
    mode, vals = ("fillet", spec.round) if spec.round and max(spec.round) > 0 else ("chamfer", spec.chamfer)
    if vals and max(vals) > 0:
        if segs[2].length() < 1e-9:
            raise _e303("a flap that ends in a point has no outer corners to round", node)
        corners = [None, (mode, vals[1]), (mode, vals[0]), None]
        segs = apply_corners(segs, corners, True, node)
    else:
        segs = [s for s in segs if s.length() > 1e-9]
    xf = Xf.frame(start, u, n)
    shape = Shape(segs, True, edges, "extend").transformed(xf)
    if xf.det < 0:
        shape = shape.reversed()
    poly = polygon_of(shape.segs)
    if not poly.is_valid or poly.area <= 0:
        raise _e303("the outline of the flap is not simple", node)
    base_seg = next(e for e in shape.edges if e.name == "base")
    return shape, base_seg
