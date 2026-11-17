"""Entities of an evaluated design: pieces, panels, hinges, lines and the name spaces."""
from __future__ import annotations

import math

from .geometry import (Seg, Xf, canonical_flip, dist, loop_area, polygon_of, segs_bbox, sub, unit)


class Scope:
    """A table of names. `entity` is the scope in which entities are declared."""

    def __init__(self, parent=None, own_entities=False):
        self.vars = {}
        self.parent = parent
        self.entity = self if (parent is None or own_entities) else parent.entity

    def lookup(self, name):
        s = self
        while s is not None:
            if name in s.vars:
                return s.vars[name]
            s = s.parent
        return MISSING

    def snapshot(self):
        s = Scope.__new__(Scope)
        s.vars = dict(self.vars)
        s.parent = self.parent.snapshot() if self.parent is not None else None
        s.entity = s
        return s


class _Missing:
    def __repr__(self):
        return "MISSING"

    def __deepcopy__(self, memo):
        return self


MISSING = _Missing()


class Material:
    type_name = "material"

    def __init__(self, name, klass, attrs, node=None):
        self.name, self.klass, self.attrs, self.node = name, klass, attrs, node


class Piece:
    type_name = "piece"

    def __init__(self, name, title=None, material=None, node=None):
        self.name, self.title, self.material, self.node = name, title, material, node
        self.count = 1
        self.grain_axis = None
        self.attrs = {}
        self.panels, self.hinges, self.lines, self.texts, self.dims, self.nicks = [], [], [], [], [], []

    def bbox(self):
        boxes = [segs_bbox(p.outline) for p in self.panels if p.outline]
        if not boxes:
            return None
        return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


class Panel:
    type_name = "panel"

    def __init__(self, name, role, piece, shape, frame, free, node=None):
        self.name, self.role, self.piece, self.node = name, role, piece, node
        self.edges = shape.edges            # declared extents, counter-clockwise
        self.outline = shape.segs           # current outline
        self.holes = []
        self.hole_names = []
        self.frame = frame
        self.free = free
        self.hinge = None                   # the hinge the panel hangs from
        self.attrs = {}
        self.is_extend = shape.origin_kind == "extend"
        self.depth = None
        self.bbox0 = segs_bbox(self.outline)
        self.attached = {}                  # edge index -> [(lo, hi, hinge name)]
        self._poly = None

    def poly(self):
        if self._poly is None:
            self._poly = polygon_of(self.outline, self.holes)
        return self._poly

    def touch(self):
        self._poly = None

    def area(self):
        return abs(loop_area(self.outline)) - sum(abs(loop_area(h)) for h in self.holes)

    def edge_trim(self, idx):
        """The straight part of an edge that its corner fillets leave, as (lo, hi) along the hinge direction."""
        ext = self.edges[idx]
        total = ext.length()
        parts = [s for s in getattr(self, 'shape0', self).segs if s.edge == idx] if hasattr(self, 'shape0') \
            else [s for s in self.outline if s.edge == idx]
        if not parts:
            return (0.0, 0.0)
        ts = []
        for s in parts:
            for p in (s.p0, s.p1):
                t = ext.param_of(p, 1e-5)
                if t is not None:
                    ts.append(t * total)
        if not ts:
            return (0.0, total)
        lo, hi = min(ts), max(ts)
        if canonical_flip(ext.p0, ext.p1):
            lo, hi = total - hi, total - lo
        return (lo, hi)


class EdgeRef:
    """An edge of a panel, or a part of it. Positions run along the hinge direction (5.3)."""

    type_name = "edge"

    def __init__(self, panel, idx, lo=None, hi=None, label=None):
        self.panel, self.idx, self.lo, self.hi, self.label = panel, idx, lo, hi, label

    @property
    def ext(self):
        return self.panel.edges[self.idx]

    @property
    def flip(self):
        e = self.ext
        return canonical_flip(e.p0, e.p1)

    @property
    def total(self):
        return self.ext.length()

    @property
    def range(self):
        return (self.lo if self.lo is not None else 0.0, self.hi if self.hi is not None else self.total)

    @property
    def length(self):
        lo, hi = self.range
        return hi - lo

    def canonical(self):
        """The declared extent, running along the hinge direction."""
        e = self.ext
        return e.reversed() if self.flip else e

    def point_at(self, s):
        """Point at distance s from the start of this edge or part."""
        c = self.canonical()
        total = c.length()
        return c.point(c.t_at_length(self.range[0] + s)) if total > 0 else c.p0

    def seg(self, lo=None, hi=None):
        """The part between two absolute positions, along the hinge direction."""
        c = self.canonical()
        a, b = self.range
        lo = a if lo is None else lo
        hi = b if hi is None else hi
        return c.sub(c.t_at_length(lo), c.t_at_length(hi))

    @property
    def start(self):
        return self.point_at(0.0)

    @property
    def end(self):
        return self.point_at(self.length)

    @property
    def name(self):
        return self.label or self.ext.name or f"edge{self.idx}"

    def outward(self):
        """Unit normal pointing out of the panel (to the right of the counter-clockwise chord)."""
        e = self.ext
        d = unit(sub(e.p1, e.p0))
        return (d[1], -d[0])


class Face:
    type_name = "face"

    def __init__(self, panel, side):
        self.panel, self.side = panel, side


class Hinge:
    type_name = "hinge"

    def __init__(self, name, a, b, kind, segs, node=None):
        self.name, self.a, self.b, self.kind, self.segs, self.node = name, a, b, kind, segs, node
        self.attrs = {}
        self.angle = None
        self.relief = None
        self.declared = False
        self.piece = a.piece

    @property
    def curved(self):
        return any(s.type != "line" for s in self.segs)

    def ends(self):
        p0, p1 = self.segs[0].p0, self.segs[-1].p1
        return (p1, p0) if canonical_flip(p0, p1) else (p0, p1)

    def length(self):
        return sum(s.length() for s in self.segs)

    def chord(self):
        a, b = self.ends()
        return dist(a, b)


class Line:
    type_name = "line"

    def __init__(self, name, kind, panel, piece, segs, closed, node=None):
        self.name, self.kind, self.panel, self.piece, self.segs, self.closed, self.node = \
            name, kind, panel, piece, segs, closed, node
        self.attrs = {}
        self.removed = None      # 'hole' or 'notch' when a closed cut removed material

    def length(self):
        return sum(s.length() for s in self.segs)


class Text:
    type_name = "text"

    def __init__(self, name, string, panel, piece, at, rotate, node=None):
        self.name, self.string, self.panel, self.piece, self.at, self.rotate, self.node = \
            name, string, panel, piece, at, rotate, node
        self.height, self.anchor, self.face, self.attrs = 3.0, "center", None, {}


class Dimension:
    type_name = "dimension"

    def __init__(self, name, piece, p0, p1, node=None):
        self.name, self.piece, self.p0, self.p1, self.node = name, piece, p0, p1, node
        self.offset, self.label, self.along, self.attrs = None, None, None, {}


class Nick:
    type_name = "nick"

    def __init__(self, piece, at, width, node=None):
        self.piece, self.at, self.width, self.node = piece, at, width, node
        self.on = None
        self.name = None


class Table:
    type_name = "table"

    def __init__(self, name, rows):
        self.name, self.rows = name, rows


class Row:
    type_name = "table row"

    def __init__(self, table, key, entries):
        self.table, self.key, self.entries = table, key, entries


class Namespace:
    """A group, a component instance, or the prefix of qualified names in a solved profile."""

    type_name = "group"

    def __init__(self, name, kind):
        self.name, self.kind = name, kind
        self.members = {}
        self.exports = None          # None: every member is visible
        self.created = []            # entities in the order they were made, nested ones included
        self.hinges = []             # declared hinges


class IndexedList:
    """The entities declared under one name with an index (2.7)."""

    type_name = "list"

    def __init__(self, name):
        self.name = name
        self.items = {}

    def values(self):
        return list(self.items.values())


class ComponentDef:
    type_name = "component"

    def __init__(self, name, params, on, body, node=None):
        self.name, self.params, self.on, self.body, self.node = name, params, on, body, node


class ComponentCall:
    type_name = "component call"

    def __init__(self, comp, args, node=None):
        self.comp, self.args, self.node = comp, args, node


class Defaults:
    type_name = "component defaults"

    def __init__(self, comp):
        self.comp = comp


class Bounds:
    type_name = "bounds"

    def __init__(self, box):
        self.box = box


class Axis:
    type_name = "line"

    def __init__(self, point, direction):
        self.point, self.direction = point, direction


class OutputRef:
    type_name = "output"

    def __init__(self, name):
        self.name = name
        self.value = MISSING


class FoldingRef:
    type_name = "folding"

    def __init__(self, name):
        self.name = name
