"""The entities a design builds: pieces, panels, edges, hinges, lines, texts."""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field
from typing import Optional

from . import geometry as g
from .geometry import Frame, Seg
from .values import Kind, LStr, OdlError, Pt

_edge_ids = itertools.count(1)


def new_edge_id() -> int:
    return next(_edge_ids)


@dataclass
class EdgeInfo:
    label: Optional[str]
    segs: list[Seg]                 # the edge as declared, in the panel's ccw order


@dataclass
class Panel:
    name: str
    role: Optional[str]
    piece: "Piece"
    outline: list[Seg]
    edges: dict[int, EdgeInfo]
    frame: Frame
    attached: bool = False
    depth: Optional[float] = None
    holes: list[tuple[str, list[Seg]]] = field(default_factory=list)
    attrs: dict = field(default_factory=dict)
    alive: bool = True
    declared_bbox: tuple = (0, 0, 0, 0)

    def area(self) -> float:
        a = abs(g.signed_area(self.outline))
        for _, h in self.holes:
            a -= abs(g.signed_area(h))
        return a

    def split_at(self, pts: list[g.Point]) -> None:
        out = []
        for s in self.outline:
            out.extend(g.split_at_points(s, pts))
        self.outline = out


@dataclass
class EdgeRef:
    """An edge of a panel, or a part of one (`from ... to`, or the edge of a component)."""

    panel: Panel
    edge_id: Optional[int]
    label: str
    segs: list[Seg]                 # in the panel's ccw order, absolute
    part: Optional[tuple[float, float]] = None   # distances from the start, in the frame given

    def chain_ends(self) -> tuple[g.Point, g.Point]:
        return self.segs[0].p0, self.segs[-1].p1

    @property
    def straight(self) -> bool:
        return all(s.type == "line" for s in self.segs) and (
            len(self.segs) == 1 or all(g.collinear(self.segs[0], s) for s in self.segs))

    @property
    def curved(self) -> bool:
        return not self.straight

    def direction(self, fr: Frame) -> tuple[g.Point, g.Point, bool]:
        """(start, end, start_is_ccw_first) of the whole edge, by the hinge direction (5.3)."""
        a, b = self.chain_ends()
        inv = fr.inv()
        la, lb = inv.pt(a), inv.pt(b)
        v = g.sub(lb, la)
        if abs(v[0]) >= abs(v[1]) - 1e-9:
            a_first = la[0] <= lb[0]
        else:
            a_first = la[1] <= lb[1]
        return (a, b, True) if a_first else (b, a, False)

    def full_length(self) -> float:
        return sum(s.length() for s in self.segs)

    def ordered_segs(self, fr: Frame) -> list[Seg]:
        _, _, fwd = self.direction(fr)
        return list(self.segs) if fwd else [s.reversed() for s in reversed(self.segs)]

    def point_at_distance(self, fr: Frame, d: float) -> g.Point:
        segs = self.ordered_segs(fr)
        acc = 0.0
        for s in segs:
            L = s.length()
            if d <= acc + L + 1e-12:
                t = (d - acc) / L if L > 0 else 0.0
                if s.type == "line":
                    return s.at(t)
                return _point_by_length(s, d - acc)
            acc += L
        return segs[-1].p1

    def bounds(self, fr: Frame) -> tuple[float, float]:
        if self.part is None:
            return 0.0, self.full_length()
        return self.part

    def length(self, fr: Frame) -> float:
        a, b = self.bounds(fr)
        return b - a

    def start(self, fr: Frame) -> g.Point:
        return self.point_at_distance(fr, self.bounds(fr)[0])

    def end(self, fr: Frame) -> g.Point:
        return self.point_at_distance(fr, self.bounds(fr)[1])

    def at(self, fr: Frame, d: float) -> g.Point:
        return self.point_at_distance(fr, self.bounds(fr)[0] + d)

    def part_segs(self, fr: Frame) -> list[Seg]:
        """The segments of the (part of the) edge, from its start to its end."""
        lo, hi = self.bounds(fr)
        segs = self.ordered_segs(fr)
        out, acc = [], 0.0
        for s in segs:
            L = s.length()
            s0, s1 = max(lo, acc), min(hi, acc + L)
            if s1 - s0 > 1e-9:
                if s.type == "line":
                    out.append(g.line(s.at((s0 - acc) / L), s.at((s1 - acc) / L), kind=s.kind))
                else:
                    t0, t1 = _param_by_length(s, s0 - acc), _param_by_length(s, s1 - acc)
                    out.append(s.sub_range(t0, t1))
            acc += L
        return out

    def outward(self) -> g.Point:
        """Unit normal of the chord, pointing away from the panel."""
        a, b = self.chain_ends()
        d = g.unit(g.sub(b, a))
        return (d[1], -d[0])


def _param_by_length(s: Seg, d: float) -> float:
    L = s.length()
    if s.type in ("line", "arc") or L == 0:
        return d / L if L else 0.0
    pts = s.flatten(200)
    acc = 0.0
    for i in range(len(pts) - 1):
        step = g.dist(pts[i], pts[i + 1])
        if acc + step >= d:
            return (i + (d - acc) / step) / 200 if step else i / 200
        acc += step
    return 1.0


def _point_by_length(s: Seg, d: float) -> g.Point:
    return s.at(_param_by_length(s, d))


@dataclass
class Hinge:
    name: str
    panels: list[str]
    kind: Kind
    segs: list[Seg]
    piece: "Piece"
    attrs: dict = field(default_factory=dict)

    @property
    def curved(self) -> bool:
        return any(s.type != "line" for s in self.segs)

    def length(self) -> float:
        return sum(s.length() for s in self.segs)


@dataclass
class Line:
    name: str
    kind: Kind
    segs: list[Seg]
    closed: bool
    panel: Optional[str]
    piece: "Piece"
    attrs: dict = field(default_factory=dict)
    removed: bool = False          # a closed cut applied to an outline (hole or notch)


@dataclass
class Text:
    name: str
    string: LStr
    at: g.Point
    piece: "Piece"
    panel: Optional[str] = None
    rotate: float = 0.0
    height: float = 3.0
    anchor: str = "center"
    valign: Optional[str] = None
    mirrored: bool = False
    face: Optional[str] = None
    attrs: dict = field(default_factory=dict)


@dataclass
class Dimension:
    name: str
    p0: g.Point
    p1: g.Point
    piece: "Piece"
    offset: Optional[float] = None
    label: object = None
    along: Optional[str] = None
    decimals: Optional[int] = None
    unit: Optional[str] = None
    attrs: dict = field(default_factory=dict)


@dataclass
class Nick:
    at: g.Point
    width: float
    on: Optional[str]


@dataclass
class Piece:
    name: str
    title: object = None
    material: Optional[str] = None
    covers: Optional[str] = None
    attrs: dict = field(default_factory=dict)
    panels: list[Panel] = field(default_factory=list)
    hinges: list[Hinge] = field(default_factory=list)
    lines: list[Line] = field(default_factory=list)
    texts: list[Text] = field(default_factory=list)
    dims: list[Dimension] = field(default_factory=list)
    nicks: list[Nick] = field(default_factory=list)

    def live_panels(self) -> list[Panel]:
        return [p for p in self.panels if p.alive]

    def bbox(self) -> tuple[float, float, float, float]:
        segs = [s for p in self.live_panels() for s in p.outline]
        segs += [s for ln in self.lines if not ln.removed for s in ln.segs]
        return g.bbox_of(segs)


@dataclass
class Bounds:
    x_min: float
    y_min: float
    x_max: float
    y_max: float


@dataclass
class Axis:
    p: g.Point
    d: g.Point


@dataclass
class Namespace:
    """A group or a component instance: its entities are `<name>.<entity>`."""

    name: str
    kind: str = "group"


@dataclass
class PathVal:
    """An evaluated path: segments in the piece frame, and the frame it was written in."""

    segs: list[Seg]
    closed: bool
    frame: Frame

    def local(self) -> list[Seg]:
        return g.transform_all(self.segs, self.frame.inv())


@dataclass
class ShapeVal:
    """A shape function's result in its own coordinates (origin as 5.4 says)."""

    segs: list[Seg]
    closed: bool = True
    func: str = "path"


@dataclass
class ExtendVal:
    depth: float
    inset: tuple[float, float] = (0.0, 0.0)
    taper: tuple[float, float] = (0.0, 0.0)
    round: tuple[float, float] = (0.0, 0.0)
    chamfer: tuple[float, float] = (0.0, 0.0)


def edge_by_direction(panel: Panel, fr: Frame, which: str) -> EdgeRef:
    want = {"top": (0, 1), "bottom": (0, -1), "left": (-1, 0), "right": (1, 0)}[which]
    inv = fr.inv()
    found = []
    for eid, info in panel.edges.items():
        segs = info.segs
        if not segs or any(s.type != "line" for s in segs):
            continue
        a, b = segs[0].p0, segs[-1].p1
        if g.dist(a, b) <= g.TOL:
            continue
        if len(segs) > 1 and not all(g.collinear(segs[0], s) for s in segs):
            continue
        d = g.unit(g.sub(b, a))
        n = (d[1], -d[0])
        ln = g.unit(inv.vec(n))
        if g.dot(ln, want) >= math.cos(math.radians(1)):
            found.append((eid, info))
    if not found:
        raise OdlError("E220", f"`{panel.name}` has no {which} edge")
    if len(found) > 1:
        raise OdlError("E221", f"`{panel.name}` has {len(found)} {which} edges")
    eid, info = found[0]
    return EdgeRef(panel, eid, info.label or which, list(info.segs))


def edge_by_label(panel: Panel, label: str) -> Optional[EdgeRef]:
    for eid, info in panel.edges.items():
        if info.label == label:
            return EdgeRef(panel, eid, label, list(info.segs))
    return None
