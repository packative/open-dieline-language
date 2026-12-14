"""Wraps (5.12): the sheet glued onto a board piece, derived from it, with turn-ins."""
from __future__ import annotations

import math
from dataclasses import replace
from typing import TYPE_CHECKING

from lark import Token, Tree

from . import geometry as g
from .geometry import Frame, Seg
from .model import Hinge, Piece, edge_by_direction
from .values import Kind, OdlError, Q, Word, json_value

if TYPE_CHECKING:  # pragma: no cover
    from .evaluate import Evaluator, Scope


def _line_intersect(p: g.Point, d: g.Point, q: g.Point, e: g.Point):
    den = g.cross(d, e)
    if abs(den) < 1e-12:
        return None
    t = g.cross(g.sub(q, p), e) / den
    return g.add(p, g.mul(d, t))


def build_wrap(ev: "Evaluator", t: Tree, scope: "Scope") -> None:
    from .evaluate import is_tree, nodes, tok

    children = t.children
    name = str(children[1])
    title = None
    material = None
    covered_name = None
    i = 2
    while i < len(children):
        c = children[i]
        if is_tree(c, "lstring") and title is None:
            title = ev.lstring(c).to_json()
        elif isinstance(c, Token) and str(c) == "of":
            material = str(children[i + 1])
            i += 1
        elif isinstance(c, Token) and str(c) == "on":
            covered_name = str(children[i + 1])
            i += 1
        elif isinstance(c, Token) and str(c) == "{":
            break
        i += 1
    body = [c for c in children[i + 1:] if isinstance(c, Tree)]
    covered = ev.piece_by_name.get(covered_name)
    if covered is None:
        raise OdlError("E314", f"`{covered_name}` is not a piece declared before the wrap", t)
    if covered.covers:
        raise OdlError("E314", "a wrap cannot cover another wrap", t)
    attrs = {}
    rest = []
    for c in body:
        if is_tree(c, "attr"):
            attrs[tok(nodes(c)[0])] = ev.attr_value(nodes(c)[1], scope.child(words=True))
        else:
            rest.append(c)
    if "turn_in" not in attrs:
        raise OdlError("E204", "a wrap needs `turn_in`", t)
    face = json_value(attrs.get("face", Word("outside")))
    turn = ev.length(attrs["turn_in"], t)
    corner = json_value(attrs.get("corner", Word("mitre")))
    board_mat = ev.materials.get(covered.material or "", {})
    cal = board_mat.get("caliper")
    caliper = cal.v if isinstance(cal, Q) else 0.0
    gap = ev.length(attrs["corner_gap"], t) if "corner_gap" in attrs else 1.5 * caliper
    allowance = ev.length(attrs["allowance"], t) if "allowance" in attrs else (caliper if face == "outside" else 0.0)
    hk = attrs.get("hinge_kind", Word("score"))
    hinge_kind = Kind(hk.name if isinstance(hk, Word) else str(json_value(hk)), {"side": "outside"})
    edges_sel = attrs.get("edges", Word("all"))

    piece = Piece(name, title=title, material=material, covers=covered.name)
    ev.add_piece(piece)
    live = covered.live_panels()
    if not live:
        raise OdlError("E314", "the covered piece has no panels", t)
    ref = live[0]
    # breadth-first over the hinges: the path of hinges from the reference to every panel
    path = {ref.name: []}
    queue = [ref.name]
    while queue:
        cur = queue.pop(0)
        for h in covered.hinges:
            if cur in h.panels:
                other = h.panels[1] if h.panels[0] == cur else h.panels[0]
                if other not in path:
                    if h.curved and allowance > 0:
                        raise OdlError("E240", "an allowance on a curved hinge is not supported", t)
                    path[other] = path[cur] + [(h, cur, other)]
                    queue.append(other)
    by_name = {p.name: p for p in live}

    def normal(h: Hinge, near: str, far: str) -> g.Point:
        s = h.segs[0]
        d = g.unit(g.sub(h.segs[-1].p1, s.p0))
        n = (d[1], -d[0])
        fb = g.bbox_of(by_name[far].outline)
        c = ((fb[0] + fb[2]) / 2, (fb[1] + fb[3]) / 2)
        return n if g.dot(g.sub(c, s.p0), n) > 0 else g.mul(n, -1)

    def shift_of(pname: str):
        hs = path[pname]
        base = (0.0, 0.0)
        for h, near, far in hs[:-1]:
            base = g.add(base, g.mul(normal(h, near, far), allowance))
        if not hs:
            return lambda p: p
        h, near, far = hs[-1]
        n = normal(h, near, far)
        a0 = h.segs[0].p0

        def f(p):
            q = g.add(p, base)
            if abs(g.dot(g.sub(p, a0), n)) > g.TOL:
                q = g.add(q, g.mul(n, allowance))
            return q
        return f

    prefix = name + "."
    for p in live:
        f = shift_of(p.name)
        segs = []
        for s in p.outline:
            if s.type == "line":
                segs.append(replace(s, p0=f(s.p0), p1=f(s.p1), kind=None))
            else:
                d0, d1 = g.sub(f(s.p0), s.p0), g.sub(f(s.p1), s.p1)
                if not g.same(d0, d1):
                    raise OdlError("E240", "an allowance across a curved edge is not supported", t)
                segs.append(s.transformed(Frame.translate(*d0)))
        wp = ev.make_panel(prefix + p.name, p.role, segs, p.frame, piece, t)
        # keep the board's edge names
        for s in wp.outline:
            for bs in p.outline:
                if bs.name and g.same(f(bs.p0), s.p0) and g.same(f(bs.p1), s.p1):
                    s.name = bs.name
                    wp.edges[s.edge].label = bs.name
        ev.register_panel(wp, t)
    for h in covered.hinges:
        if h.panels[0] not in path or h.panels[1] not in path:
            continue
        near, far = (h.panels[0], h.panels[1]) if len(path[h.panels[0]]) <= len(path[h.panels[1]]) else \
            (h.panels[1], h.panels[0])
        f = shift_of(near)
        segs = [replace(s, p0=f(s.p0), p1=f(s.p1)) if s.type == "line" else s.transformed(
            Frame.translate(*g.sub(f(s.p0), s.p0))) for s in h.segs]
        wh = Hinge(prefix + h.name, [prefix + h.panels[0], prefix + h.panels[1]], hinge_kind, segs, piece)
        for pn in wh.panels:
            ev.panels[pn].split_at([x for s in segs for x in (s.p0, s.p1)])
        ev.add_hinge(wh, t)

    # the free boundary of the wrap, counter-clockwise
    wpanels = piece.live_panels()
    hsegs = [s for h in piece.hinges for s in h.segs]
    free = []
    owner = {}
    for wp in wpanels:
        for s in wp.outline:
            if any(g.seg_covered_by(s, x) for x in hsegs):
                continue
            free.append(s)
            owner[id(s)] = wp
    loops = g.chain(list(free))
    if turn <= 0 or not loops:
        _body(ev, rest, scope, piece, prefix)
        return
    loop = max(loops, key=lambda lp: abs(g.signed_area(lp)))
    # chain() may reverse segments; map back to owners by geometry
    def owner_of(s: Seg):
        for wp in wpanels:
            for o in wp.outline:
                if g.same_seg(o, s):
                    return wp, o
        return None, None

    loop = g.make_ccw(loop)
    n = len(loop)
    angle = 180.0 if face == "outside" else -180.0
    count = 0
    for i, e in enumerate(loop):
        if e.type != "line":
            continue
        wp, orig = owner_of(e)
        if wp is None:
            continue
        edge_name = _edge_name(wp, orig, scope)
        if not _listed(edges_sel, wp, edge_name):
            continue
        prev, nxt = loop[i - 1], loop[(i + 1) % n]
        d = g.unit(g.sub(e.p1, e.p0))
        ne = (d[1], -d[0])

        def cut_line(pt, other: Seg, at_start: bool):
            od = g.unit(g.sub(other.p1, other.p0)) if other.type == "line" else other.tangent(1 if at_start else 0)
            no = (od[1], -od[0])
            turn_ = g.cross(od, d) if at_start else g.cross(d, od)
            convex = turn_ > 1e-9
            b = g.unit(g.add(no, ne))
            if not convex:
                return pt, b
            if corner == "square":
                return pt, ne
            # mitre: the cut runs across the bisector of the corner, half the corner gap in
            # from the corner point, so both turn-ins end on one line
            return g.sub(pt, g.mul(b, gap / 2)), g.perp(b)

        c0, b0 = cut_line(e.p0, prev, True)
        c1, b1 = cut_line(e.p1, nxt, False)
        outer0 = g.add(e.p0, g.mul(ne, turn))
        hs = _line_intersect(c0, b0, e.p0, d)
        he = _line_intersect(c1, b1, e.p0, d)
        os_ = _line_intersect(c0, b0, outer0, d)
        oe = _line_intersect(c1, b1, outer0, d)
        if None in (hs, he, os_, oe) or g.dot(g.sub(he, hs), d) <= g.TOL or g.dot(g.sub(oe, os_), d) < -g.TOL:
            continue
        segs = [g.line(hs, he), g.line(he, oe), g.line(oe, os_), g.line(os_, hs)]
        if g.dist(oe, os_) <= g.TOL:
            segs = [g.line(hs, he), g.line(he, oe), g.line(oe, hs)]
        tname = f"{wp.name}.{edge_name}.turn_in"
        tp = ev.make_panel(tname, "turn_in", segs, Frame.translate(*hs), piece, t, attached=True)
        tp.depth = turn
        ev.register_panel(tp, t)
        wp.split_at([hs, he])
        ev.add_hinge(Hinge(tname, [wp.name, tname], hinge_kind, [g.line(hs, he)], piece, {"angle": Q(angle)}), t)
        count += 1
        if turn > min(wp.declared_bbox[2] - wp.declared_bbox[0], wp.declared_bbox[3] - wp.declared_bbox[1]):
            ev.diag("W314", f"the turn-in `{tname}` is deeper than the panel it folds onto", t)
    _body(ev, rest, scope, piece, prefix)


def _edge_name(wp, seg: Seg, scope) -> str:
    info = wp.edges.get(seg.edge)
    if info is not None and info.label:
        return info.label
    for d in ("top", "bottom", "left", "right"):
        try:
            e = edge_by_direction(wp, g.IDENTITY, d)
        except OdlError:
            continue
        if e.edge_id == seg.edge:
            return d
    idx = list(wp.edges).index(seg.edge) + 1 if seg.edge in wp.edges else 0
    return f"edge{idx}"


def _listed(sel, wp, edge_name: str) -> bool:
    if isinstance(sel, Word) and sel.name == "all":
        return True
    vals = sel if isinstance(sel, list) else [sel]
    for v in vals:
        label = getattr(v, "label", None)
        panel = getattr(getattr(v, "panel", None), "name", None)
        if label == edge_name and panel and wp.name.endswith("." + panel):
            return True
    return False


def _body(ev, rest, scope, piece, prefix) -> None:
    inner = scope.child(piece=piece, prefix=prefix)
    for st in rest:
        ev.stmt(st, inner)
