"""Expression evaluation (chapter 3) and selectors (5.8)."""
from __future__ import annotations

import math

from shapely.geometry import Point

from . import kinds as K
from . import shapes as S
from . import values as V
from .diagnostics import OdlError, unsupported
from .geometry import Seg, Xf, canonical_flip, dist, linestring_of, segs_bbox, sub, unit
from .model import (MISSING, Axis, Bounds, ComponentCall, ComponentDef, Defaults, EdgeRef, Face, Hinge,
                    IndexedList, Line, Material, Namespace, OutputRef, Panel, Piece, Row, Table)
from .values import LString, Pt, Q, Word

#: attribute and argument names that take one of a fixed set of words (2.6, case 1)
WORD_KEYS = {"role", "grain", "side", "method", "pattern", "direction", "face", "action", "origin", "anchor",
             "along", "drawn_side", "nicks", "print_face", "grain_axis", "dimensions", "joint"}
DIRECTIONS = {"top": (0.0, 1.0), "bottom": (0.0, -1.0), "left": (-1.0, 0.0), "right": (1.0, 0.0)}
HINGE_PROPS = ("kind", "curved", "chord", "length", "start", "end", "angle")


class LabelPrefix:
    """`panel.instance`, on the way to `panel.instance.label` (edges that came with `follow`)."""

    type_name = "edge prefix"

    def __init__(self, panel, prefix):
        self.panel, self.prefix = panel, prefix


def key_of(value):
    """The index value of an indexed name, as text."""
    if isinstance(value, Q):
        return V.fmt_num(value.v)
    if isinstance(value, Word):
        return value.name
    name = getattr(value, "name", None)
    if isinstance(name, str):
        return name
    if isinstance(value, LString):
        return value.text
    raise OdlError("E203", f"a {V.type_name(value)} cannot be an index")


class ExprMixin:
    # ---- helpers ---------------------------------------------------------------
    def fail(self, code, message, node=None, **kw):
        raise OdlError(code, message, node, **kw)

    def out_pt(self, p):
        """A position of the piece frame, as a point of the current frame."""
        q = self.frame.inverse().apply(p) if not self.frame.is_identity else p
        return Pt(q[0], q[1])

    def in_pt(self, v, what="point", node=None):
        """A point value of the current frame, as a position of the piece frame."""
        p = V.as_point(v, what, node)
        return self.frame.apply(p)

    def ev(self, node, words=False):
        try:
            return getattr(self, "_e_" + node.kind)(node, words)
        except OdlError as exc:
            if exc.diagnostic.line is None:
                exc.diagnostic.line, exc.diagnostic.column = node.line, node.col
            raise

    def ev_len(self, node, what="value"):
        return V.as_len(self.ev(node), what, node)

    def ev_angle(self, node, what="value"):
        return V.as_angle(self.ev(node), what, node)

    def ev_bool(self, node, what="condition"):
        return V.as_bool(self.ev(node), what, node)

    def ev_point(self, node, what="point"):
        """Evaluate a point expression; the result is in the piece frame."""
        return self.in_pt(self.ev(node), what, node)

    def ev_word_or(self, key, node):
        """Value of an attribute or named argument: a fixed-word position takes the bare name."""
        if key in WORD_KEYS and node.kind == "name":
            return Word(node.ch)
        return self.ev(node, words=True)

    def lookup_hinge(self, name):
        prefix = self.prefix
        while True:
            h = self.hinges.get(prefix + name)
            if h is not None:
                return h
            if len(prefix) <= len(self.prefix_floor):
                return None
            prefix = prefix[:-1]
            prefix = prefix[:prefix.rfind(".") + 1] if "." in prefix else ""

    # ---- atoms -------------------------------------------------------------------
    def _e_num(self, node, words):
        return V.parse_number(node.ch)

    def _e_lstring(self, node, words):
        return LString(node.ch[0], node.ch[1])

    def _e_true(self, node, words):
        return True

    def _e_false(self, node, words):
        return False

    def _e_name(self, node, words):
        name = node.ch
        v = self.scope.lookup(name)
        if v is MISSING:
            h = self.lookup_hinge(name)
            if h is not None:
                return h
            if words:
                return Word(name)
            self.fail("E200", f"unknown name `{name}`", node)
        if isinstance(v, OutputRef):
            if not self.in_check:
                self.fail("E200", f"output `{name}` may be named only by a check or another output", node)
            if v.value is MISSING:
                self.fail("E200", f"output `{name}` has no value yet", node)
            return v.value
        return v

    def _e_tuple(self, node, words):
        vals = [self.ev(c) for c in node.ch]
        if len(vals) == 2 and all(isinstance(v, Q) and (v.dim in ("length", "number")) for v in vals):
            return Pt(vals[0].v, vals[1].v)
        return tuple(vals)

    def _e_list(self, node, words):
        return [self.ev(c, words) for c in node.ch]

    # ---- operators ---------------------------------------------------------------
    def _e_if_expr(self, node, words):
        cond = self.ev_bool(node.ch[0])
        return self.ev(node.ch[1] if cond else node.ch[2], words)

    def _e_or_expr(self, node, words):
        for c in node.ch:
            if self.ev_bool(c, "operand of `or`"):
                return True
        return False

    def _e_and_expr(self, node, words):
        for c in node.ch:
            if not self.ev_bool(c, "operand of `and`"):
                return False
        return True

    def _e_not_op(self, node, words):
        return not self.ev_bool(node.ch[0], "operand of `not`")

    def _e_cmp(self, node, words):
        a_node, op, b_node = node.ch
        a, b = self.ev(a_node, words=True), self.ev(b_node, words=True)

        def bare(v, n):
            return isinstance(v, Word) and n.kind == "name" and self.scope.lookup(n.ch) is MISSING
        for x, y, xn, yn in ((a, b, a_node, b_node), (b, a, b_node, a_node)):
            # an undeclared name is a word only next to a value of an enumeration (2.6)
            if bare(x, xn) and (op not in ("==", "!=") or not isinstance(y, (Word, LString)) or bare(y, yn)):
                self.fail("E200", f"unknown name `{xn.ch}`", xn)
        return V.compare(op, a, b, self.tol, node)

    def _e_sum(self, node, words):
        acc = self.ev(node.ch[0])
        for i in range(1, len(node.ch), 2):
            acc = V.add(acc, self.ev(node.ch[i + 1]), 1 if node.ch[i] == "+" else -1, node)
        return acc

    def _e_term(self, node, words):
        acc = self.ev(node.ch[0])
        for i in range(1, len(node.ch), 2):
            rhs = self.ev(node.ch[i + 1])
            acc = V.mul(acc, rhs, node) if node.ch[i] == "*" else V.div(acc, rhs, node)
        return acc

    def _e_neg(self, node, words):
        return V.neg(self.ev(node.ch[0]), node)

    def _e_pair(self, node, words):
        a, b = self.ev(node.ch[0]), self.ev(node.ch[1])
        if not isinstance(a, Panel) or not isinstance(b, Panel):
            self.fail("E203", "`~` needs two panels", node)
        h = self.hinge_between(a, b)
        if h is None:
            self.fail("E220", f"there is no hinge between `{a.name}` and `{b.name}`", node)
        return h

    def hinge_between(self, a, b):
        for h in self.hinges.values():
            if (h.a is a and h.b is b) or (h.a is b and h.b is a):
                return h
        return None

    def _e_at_expr(self, node, words):
        e, t = self.ev(node.ch[0]), self.ev(node.ch[1])
        if not isinstance(t, Q) or t.dim not in ("length", "number"):
            self.fail("E203", "the position after `@` is a length or a fraction", node)
        if isinstance(e, EdgeRef):
            total = e.length
            s = t.v if t.dim == "length" and not t.zero else t.v * total
            if s < -self.tol or s > total + self.tol:
                self.fail("E210", f"position {V.fmt_num(s)} mm is not on the edge (length {V.fmt_num(total)} mm)", node)
            return self.out_pt(e.point_at(min(max(s, 0.0), total)))
        if isinstance(e, (Hinge, Line)):
            segs = e.segs
            if isinstance(e, Hinge) and canonical_flip(segs[0].p0, segs[-1].p1):
                segs = [x.reversed() for x in reversed(segs)]
            total = sum(x.length() for x in segs)
            s = t.v if t.dim == "length" and not t.zero else t.v * total
            if s < -self.tol or s > total + self.tol:
                self.fail("E210", "the position after `@` is not on the line", node)
            for x in segs:
                if s <= x.length() + 1e-12:
                    return self.out_pt(x.point(x.t_at_length(max(s, 0.0))))
                s -= x.length()
            return self.out_pt(segs[-1].p1)
        self.fail("E203", f"`@` needs an edge, got {V.type_name(e)}", node)

    # ---- member ------------------------------------------------------------------
    def _e_member(self, node, words):
        base_node, name = node.ch
        if base_node.kind == "name" and self.scope.lookup(base_node.ch) is MISSING:
            base = self.lookup_hinge(base_node.ch)
            if base is None:
                base = self.components.get(base_node.ch)
            if base is None:
                self.fail("E200", f"unknown name `{base_node.ch}`", base_node)
        else:
            base = self.ev(base_node)
        return self.member(base, name, node)

    def member(self, base, name, node):
        if isinstance(base, Panel):
            return self.panel_member(base, name, node)
        if isinstance(base, EdgeRef):
            if name == "length":
                return Q(base.length, "length")
            if name == "chord":
                return Q(dist(base.start, base.end), "length")
            if name == "start":
                return self.out_pt(base.start)
            if name == "end":
                return self.out_pt(base.end)
            if name == "mid":
                return self.out_pt(base.point_at(base.length / 2))
            if name == "panel":
                return base.panel
        elif isinstance(base, Hinge):
            return self.hinge_member(base, name, node)
        elif isinstance(base, Line):
            if name == "length":
                return Q(base.length(), "length")
            if name == "start":
                return self.out_pt(base.segs[0].p0)
            if name == "end":
                return self.out_pt(base.segs[-1].p1)
            if name == "kind":
                return Word(base.kind.name)
            if name == "area" and base.closed:
                from .geometry import loop_area
                return Q(abs(loop_area(base.segs)), "area")
        elif isinstance(base, Material):
            if name in base.attrs:
                return base.attrs[name]
            if name == "name":
                return LString(base.name)
            self.fail("E220", f"material `{base.name}` has no attribute `{name}`", node)
        elif isinstance(base, Bounds):
            x0, y0, x1, y1 = base.box
            if name == "width":
                return Q(x1 - x0, "length")
            if name == "height":
                return Q(y1 - y0, "length")
            if name == "min":
                return self.out_pt((x0, y0))
            if name == "max":
                return self.out_pt((x1, y1))
        elif isinstance(base, Namespace):
            if base.exports is not None and name not in base.exports:
                if name in base.members:
                    self.fail("E220", f"`{name}` is not exported by `{base.name}`", node)
                self.fail("E200", f"`{base.name}` has no member `{name}`", node)
            if name not in base.members:
                self.fail("E200", f"`{base.name}.{name}` does not exist for the current parameter values", node)
            v = base.members[name]
            if isinstance(v, S.Shape) and base.kind == "instance":
                v = v.copy()
                short = base.name.rsplit(".", 1)[-1]
                for e in v.edges:
                    if e.name:
                        e.name = f"{short}.{e.name}"
                for s in v.segs:
                    if s.name:
                        s.name = f"{short}.{s.name}"
            return v
        elif isinstance(base, ComponentDef):
            if name == "defaults":
                return Defaults(base)
        elif isinstance(base, Defaults):
            return self.component_default(base.comp, name, node)
        elif isinstance(base, Row):
            if name in base.entries:
                return base.entries[name]
            self.fail("E220", f"row `{base.key}` of table `{base.table.name}` has no entry `{name}`", node)
        elif isinstance(base, Piece):
            if name == "count":
                return Q(base.count, "number", is_int=True)
            if name == "material" and base.material is not None:
                return base.material
        elif isinstance(base, LabelPrefix):
            full = f"{base.prefix}.{name}"
            hits = [i for i, e in enumerate(base.panel.edges) if e.name == full]
            if len(hits) == 1:
                return EdgeRef(base.panel, hits[0], label=full)
            if len(hits) > 1:
                self.fail("E221", f"`{base.panel.name}.{full}` matches {len(hits)} edges", node)
            if any(e.name and e.name.startswith(full + ".") for e in base.panel.edges):
                return LabelPrefix(base.panel, full)
        self.fail("E220", f"a {V.type_name(base)} has no `{name}`", node)

    def panel_member(self, p, name, node):
        hits = [i for i, e in enumerate(p.edges) if e.name == name]
        if len(hits) == 1:
            return EdgeRef(p, hits[0], label=name)
        if len(hits) > 1:
            self.fail("E221", f"`{p.name}.{name}` matches {len(hits)} edges", node)
        if any(e.name and e.name.startswith(name + ".") for e in p.edges):
            return LabelPrefix(p, name)
        if name in DIRECTIONS:
            want = DIRECTIONS[name]
            hits = []
            for i, e in enumerate(p.edges):
                if e.type != "line" or e.length() <= self.tol:
                    continue
                d = unit(sub(e.p1, e.p0))
                n = (d[1], -d[0])
                if n[0] * want[0] + n[1] * want[1] >= math.cos(math.radians(1.0)):
                    hits.append(i)
            if not hits:
                self.fail("E220", f"panel `{p.name}` has no straight edge facing {name}", node, entities=[p.name])
            if len(hits) > 1:
                self.fail("E221", f"panel `{p.name}` has {len(hits)} straight edges facing {name}", node,
                          entities=[p.name])
            return EdgeRef(p, hits[0], label=name)
        x0, y0, x1, y1 = p.bbox0
        if name == "width":
            return Q(x1 - x0, "length")
        if name == "height":
            return Q(y1 - y0, "length")
        if name == "center":
            return self.out_pt(((x0 + x1) / 2, (y0 + y1) / 2))
        if name == "origin":
            return self.out_pt(p.frame.apply((0.0, 0.0)))
        if name == "area":
            return Q(p.area(), "area")
        if name == "depth":
            if p.depth is None:
                self.fail("E220", f"`depth` is not defined for the free panel `{p.name}`", node)
            return Q(p.depth, "length")
        if name in ("inside", "outside"):
            return Face(p, name)
        if name == "piece":
            return p.piece
        if name == "role":
            return Word(p.role or "none")
        if name in HINGE_PROPS:
            h = p.hinge or self.hinges.get(p.name)
            if h is not None:
                return self.hinge_member(h, name, node)
        if name in ("base", "outer", "side_a", "side_b"):
            self.fail("E220", f"panel `{p.name}` has no edge `{name}`: it was not made with `extend`", node)
        self.fail("E220", f"panel `{p.name}` has no edge or property `{name}`", node, entities=[p.name])

    def hinge_member(self, h, name, node):
        if name == "length":
            return Q(h.length(), "length")
        if name == "chord":
            return Q(h.chord(), "length")
        if name == "start":
            return self.out_pt(h.ends()[0])
        if name == "end":
            return self.out_pt(h.ends()[1])
        if name == "kind":
            return Word(h.kind.name)
        if name == "curved":
            return h.curved
        if name == "angle" and h.angle is not None:
            return Q(h.angle, "angle")
        self.fail("E220", f"a hinge has no `{name}`", node)

    # ---- index -------------------------------------------------------------------
    def _e_index(self, node, words):
        base = self.ev(node.ch[0])
        idx_node = node.ch[1]
        if isinstance(base, Table):
            key = self.ev(idx_node, words=True)
            k = key_of(key)
            if k not in base.rows:
                self.fail("E220", f"table `{base.name}` has no row `{k}`", node)
            return Row(base, k, base.rows[k])
        idx = self.ev(idx_node)
        if isinstance(base, IndexedList):
            k = key_of(idx)
            if k not in base.items:
                self.fail("E200", f"`{base.name}[{k}]` is not declared", node)
            return base.items[k]
        if isinstance(base, (list, tuple)):
            i = V.as_int(idx, "index", node)
            if not 0 <= i < len(base):
                self.fail("E220", f"index {i} is outside the list", node)
            return base[i]
        if isinstance(base, Piece):
            raise unsupported("an index on a counted piece", node)
        self.fail("E203", f"a {V.type_name(base)} cannot be indexed", node)

    # ---- calls -------------------------------------------------------------------
    def _e_call(self, node, words):
        callee = node.ch[0]
        args = node.ch[1:]
        if callee.kind != "name":
            if callee.kind == "member":
                raise unsupported("a call of an imported component (`import`)", node)
            self.fail("E203", "only a function or a component can be called", node)
        name = callee.ch
        fn = getattr(self, "_f_" + name, None)
        if fn is not None:
            return fn(node, args)
        comp = self.components.get(name)
        if comp is not None:
            return ComponentCall(comp, args, node)
        self.fail("E200", f"unknown function or component `{name}`", node)

    def bind_args(self, node, args, positional, named=()):
        """Evaluate call arguments into a dict. Positional first, then named (3.6)."""
        out = {}
        pos = 0
        seen_named = False
        for a in args:
            key, expr = a.ch
            if key is None:
                if seen_named:
                    self.fail("E203", "a positional argument cannot follow a named one", a)
                if pos >= len(positional):
                    self.fail("E203", f"too many arguments (at most {len(positional)} positional)", a)
                key = positional[pos]
                pos += 1
                out[key] = self.ev(expr)
            else:
                seen_named = True
                if key in out:
                    self.fail("E203", f"argument `{key}` is given twice", a)
                if key not in positional and key not in named:
                    self.fail("E203", f"unknown argument `{key}`", a)
                out[key] = self.ev_word_or(key, expr)
        return out

    def need(self, vals, key, node):
        if key not in vals:
            self.fail("E204", f"argument `{key}` is missing", node)
        return vals[key]

    def _pair(self, v, conv, what, node):
        if v is None:
            return None
        if isinstance(v, Pt):
            return (v.x, v.y)
        if isinstance(v, tuple):
            if len(v) != 2:
                self.fail("E203", f"{what} takes one value or a pair", node)
            return (conv(v[0], what, node), conv(v[1], what, node))
        x = conv(v, what, node)
        return (x, x)

    def _f_rect(self, node, args):
        a = self.bind_args(node, args, ("w", "h"), ("round", "chamfer", "origin"))
        w, h = V.as_len(self.need(a, "w", node), "width", node), V.as_len(self.need(a, "h", node), "height", node)
        origin = V.as_word(a["origin"], "`origin`", node, ("corner", "center")) if "origin" in a else "corner"
        return S.rect(w, h, V.as_len(a.get("round", Q(0, zero=True)), "`round`", node),
                      V.as_len(a.get("chamfer", Q(0, zero=True)), "`chamfer`", node), origin == "center", node)

    def _f_circle(self, node, args):
        a = self.bind_args(node, args, ("d",))
        return S.circle(V.as_len(self.need(a, "d", node), "diameter", node), node)

    def _f_ellipse(self, node, args):
        a = self.bind_args(node, args, ("w", "h"))
        return S.ellipse(V.as_len(self.need(a, "w", node), "width", node),
                         V.as_len(self.need(a, "h", node), "height", node), node)

    def _f_slot(self, node, args):
        a = self.bind_args(node, args, ("w", "h"))
        return S.slot(V.as_len(self.need(a, "w", node), "width", node),
                      V.as_len(self.need(a, "h", node), "height", node), node)

    def _f_polygon(self, node, args):
        a = self.bind_args(node, args, ("n", "d"))
        return S.polygon(V.as_int(self.need(a, "n", node), "number of sides", node),
                         V.as_len(self.need(a, "d", node), "diameter", node), node)

    def _f_extend(self, node, args):
        a = self.bind_args(node, args, ("depth",), ("inset", "taper", "round", "chamfer"))
        depth = V.as_len(self.need(a, "depth", node), "depth", node)
        return S.ExtendSpec(depth,
                            self._pair(a.get("inset"), V.as_len, "`inset`", node) or (0.0, 0.0),
                            self._pair(a.get("taper"), V.as_angle, "`taper`", node) or (0.0, 0.0),
                            self._pair(a.get("round"), V.as_len, "`round`", node),
                            self._pair(a.get("chamfer"), V.as_len, "`chamfer`", node), node)

    # numeric functions
    def _nums(self, node, args, n=None):
        vals = [self.ev(a.ch[1]) for a in args]
        if any(a.ch[0] is not None for a in args):
            self.fail("E203", "this function takes positional arguments only", node)
        if n is not None and len(vals) != n:
            self.fail("E203", f"this function takes {n} argument{'s' if n != 1 else ''}", node)
        for v in vals:
            if not isinstance(v, Q):
                self.fail("E203", f"a number or a quantity is expected, got {V.type_name(v)}", node)
        return vals

    def _one_dim(self, vals, node):
        dim = None
        for v in vals:
            if v.zero:
                continue
            if dim is None:
                dim = v.dim
            elif v.dim != dim:
                self.fail("E203", "all arguments must have the same dimension", node)
        return dim or "number"

    def _f_min(self, node, args):
        vals = self._nums(node, args)
        if not vals:
            self.fail("E204", "`min` needs at least one argument", node)
        dim = self._one_dim(vals, node)
        return Q(min(v.v for v in vals), dim, is_int=all(v.is_int for v in vals))

    def _f_max(self, node, args):
        vals = self._nums(node, args)
        if not vals:
            self.fail("E204", "`max` needs at least one argument", node)
        dim = self._one_dim(vals, node)
        return Q(max(v.v for v in vals), dim, is_int=all(v.is_int for v in vals))

    def _f_clamp(self, node, args):
        x, lo, hi = self._nums(node, args, 3)
        dim = self._one_dim([x, lo, hi], node)
        return Q(min(max(x.v, lo.v), hi.v), dim)

    def _f_abs(self, node, args):
        (x,) = self._nums(node, args, 1)
        return Q(abs(x.v), x.dim, is_int=x.is_int)

    def _f_sqrt(self, node, args):
        (x,) = self._nums(node, args, 1)
        if x.v < 0:
            self.fail("E210", "`sqrt` of a negative value", node)
        if x.dim == "area":
            return Q(math.sqrt(x.v), "length")
        if x.dim == "number":
            return Q(math.sqrt(x.v))
        self.fail("E203", f"`sqrt` takes a number or an area, got {x.dim}", node)

    def _f_hypot(self, node, args):
        a, b = self._nums(node, args, 2)
        return Q(math.hypot(a.v, b.v), self._one_dim([a, b], node))

    def _round(self, node, args, fn):
        (x,) = self._nums(node, args, 1)
        if x.dim != "number":
            self.fail("E203", f"a number is expected, got {x.dim}", node)
        return Q(fn(x.v), is_int=True)

    def _f_floor(self, node, args):
        return self._round(node, args, math.floor)

    def _f_ceil(self, node, args):
        return self._round(node, args, math.ceil)

    def _f_round(self, node, args):
        return self._round(node, args, lambda v: math.floor(v + 0.5))

    def _f_mod(self, node, args):
        a, b = self._nums(node, args, 2)
        dim = self._one_dim([a, b], node)
        if b.v == 0:
            self.fail("E210", "`mod` by zero", node)
        return Q(math.fmod(math.fmod(a.v, b.v) + b.v, b.v), dim, is_int=a.is_int and b.is_int)

    def _trig(self, node, args, fn):
        (x,) = self._nums(node, args, 1)
        return Q(fn(math.radians(V.as_angle(x, "argument", node))))

    def _f_sin(self, node, args):
        return self._trig(node, args, math.sin)

    def _f_cos(self, node, args):
        return self._trig(node, args, math.cos)

    def _f_tan(self, node, args):
        return self._trig(node, args, math.tan)

    def _atrig(self, node, args, fn, bounded):
        (x,) = self._nums(node, args, 1)
        if x.dim != "number":
            self.fail("E203", f"a number is expected, got {x.dim}", node)
        if bounded and not -1 - 1e-12 <= x.v <= 1 + 1e-12:
            self.fail("E210", "argument outside -1..1", node)
        return Q(math.degrees(fn(min(1.0, max(-1.0, x.v)) if bounded else x.v)), "angle")

    def _f_asin(self, node, args):
        return self._atrig(node, args, math.asin, True)

    def _f_acos(self, node, args):
        return self._atrig(node, args, math.acos, True)

    def _f_atan(self, node, args):
        return self._atrig(node, args, math.atan, False)

    def _f_atan2(self, node, args):
        y, x = self._nums(node, args, 2)
        self._one_dim([y, x], node)
        return Q(math.degrees(math.atan2(y.v, x.v)), "angle")

    def _f_len(self, node, args):
        if len(args) != 1:
            self.fail("E203", "`len` takes one argument", node)
        v = self.ev(args[0].ch[1])
        if isinstance(v, IndexedList):
            return Q(len(v.items), is_int=True)
        if isinstance(v, (list, tuple)):
            return Q(len(v), is_int=True)
        self.fail("E203", f"`len` takes a list, got {V.type_name(v)}", node)

    def _f_distance(self, node, args):
        if len(args) != 2:
            self.fail("E203", "`distance` takes two points", node)
        p, q = (V.as_point(self.ev(a.ch[1]), "argument", node) for a in args)
        return Q(dist(p, q), "length")

    def _f_axis(self, node, args):
        if len(args) != 2:
            self.fail("E203", "`axis` takes a point and an angle", node)
        p = self.ev_point(args[0].ch[1])
        ang = math.radians(self.ev_angle(args[1].ch[1], "angle"))
        return Axis(p, self.frame.vec((math.cos(ang), math.sin(ang))))

    def piece_arg(self, node, args, at, fname):
        if len(args) > at:
            v = self.ev(args[at].ch[1])
            if not isinstance(v, Piece):
                self.fail("E203", f"`{fname}` takes a piece here, got {V.type_name(v)}", node)
            return v
        if self.piece is not None:
            return self.piece
        if len(self.pieces) == 1:
            return self.pieces[0]
        if not self.pieces:
            self.fail("E220", f"`{fname}`: the design has no piece yet", node)
        self.fail("E204", f"`{fname}` needs a piece argument outside a piece", node)

    def _f_bounds(self, node, args):
        piece = self.piece_arg(node, args, 0, "bounds")
        box = piece.bbox()
        if box is None:
            self.fail("E220", f"piece `{piece.name}` has no panels yet", node)
        return Bounds(box)

    def _f_panel_at(self, node, args):
        if not args:
            self.fail("E204", "`panel_at` needs a point", node)
        p = self.ev_point(args[0].ch[1])
        piece = self.piece_arg(node, args, 1, "panel_at")
        hits = [pan for pan in piece.panels if pan.poly().contains(Point(p))
                and pan.poly().boundary.distance(Point(p)) > self.tol]
        if not hits:
            self.fail("E220", f"no panel contains the point ({V.fmt_num(p[0])}, {V.fmt_num(p[1])})", node)
        if len(hits) > 1:
            self.fail("E221", "several panels contain the point", node, entities=[h.name for h in hits])
        return hits[0]

    def _f_hinge_at(self, node, args):
        if not args:
            self.fail("E204", "`hinge_at` needs a point", node)
        p = self.ev_point(args[0].ch[1])
        piece = self.piece_arg(node, args, 1, "hinge_at")
        hits = [h for h in piece.hinges if linestring_of(h.segs).distance(Point(p)) <= self.tol]
        if not hits:
            self.fail("E220", f"no hinge lies at the point ({V.fmt_num(p[0])}, {V.fmt_num(p[1])})", node)
        if len(hits) > 1:
            self.fail("E221", "several hinges lie at the point", node, entities=[h.name for h in hits])
        return hits[0]

    def _f_min_gap(self, node, args):
        if len(args) < 2 or args[0].ch[1].kind != "name" or args[1].ch[1].kind != "name":
            self.fail("E203", "`min_gap` takes two line kinds", node)
        ka, kb = args[0].ch[1].ch, args[1].ch[1].ch
        for k in (ka, kb):
            if k != "fold_line" and not K.is_known(k):
                self.fail("E230", f"unknown line kind `{k}`", node)
        piece = self.piece_arg(node, args, 2, "min_gap")
        gap, pair = self.min_gap(piece, ka, kb)
        self.last_gap = pair
        return Q(gap, "length")

    # ---- paths -------------------------------------------------------------------
    def _seg_opts(self, opts):
        if opts is None:
            return None, None, None
        name, kind_node, corner = opts.ch
        kind = self.make_kind(kind_node) if kind_node is not None else None
        spec = None
        if corner is not None:
            val = self.ev_len(corner.ch[1], corner.ch[0])
            if val < 0:
                self.fail("E303", f"a {corner.ch[0]} cannot be negative", corner)
            spec = (corner.ch[0], val)
        return name, kind, spec

    def _e_path(self, node, words):
        move = node.ch[0]
        raw = lambda n: V.as_point(self.ev(n), "point", n)   # noqa: E731  (path points stay in the current frame)
        pb = S.PathBuilder(raw(move.ch[0]), node)
        if len(node.ch) > 10001:
            self.fail("E240", "a path has more than 10 000 segments", node)
        for c in node.ch[1:]:
            if pb.closed:
                self.fail("E100", "nothing may follow `close` in a path", c)
            if c.kind == "line_to":
                name, kind, corner = self._seg_opts(c.ch[1])
                pb.add(Seg.line(pb.cur, raw(c.ch[0]), name=name, kind=kind), corner)
            elif c.kind == "arc_to":
                pt_node, shape, direction, large, opts = c.ch
                name, kind, corner = self._seg_opts(opts)
                end = raw(pt_node)
                if shape.ch[0] == "radius":
                    seg = S.arc_by_radius(pb.cur, end, self.ev_len(shape.ch[1], "radius"), direction != "cw", large,
                                          self.tol, c)
                else:
                    if direction is not None or large:
                        self.fail("E303", "`cw`, `ccw` and `large` cannot be given with `bulge`", c)
                    seg = S.arc_by_bulge(pb.cur, end, V.as_num(self.ev(shape.ch[1]), "bulge", c), c)
                seg.name, seg.kind = name, kind
                pb.add(seg, corner)
            elif c.kind == "curve_to":
                name, kind, corner = self._seg_opts(c.ch[3])
                if corner:
                    self.fail("E303", "a fillet or chamfer is defined between a line and a line or an arc", c)
                pb.add(Seg.bezier(pb.cur, raw(c.ch[1]), raw(c.ch[2]), raw(c.ch[0]), name=name, kind=kind))
            elif c.kind == "follow":
                shape = self.ev(c.ch[0])
                if not isinstance(shape, S.Shape):
                    self.fail("E203", f"`follow` needs a path, got {V.type_name(shape)}", c)
                opts = {}
                for o in c.ch[1]:
                    if o.ch[0] in opts:
                        self.fail("E205", f"`{o.ch[0]}` is given twice", o)
                    opts[o.ch[0]] = self.ev_angle(o.ch[1], "rotate") if o.ch[0] == "rotate" else True
                pb.follow(shape, opts.get("reversed", False), opts.get("mirrored", False), opts.get("rotate", 0.0), c)
            elif c.kind == "close":
                name, kind, corner = self._seg_opts(c.ch[0] if c.ch else None)
                pb.close(corner, name, kind)
        return pb.build()

    # ---- kinds and attributes ----------------------------------------------------
    def make_kind(self, node):
        name, args = node.ch
        raw = {}
        for a in args:
            key, expr = a.ch
            if key is None:
                self.fail("E230", f"arguments of `{name}` are named", a)
            if key in raw:
                self.fail("E205", f"argument `{key}` is given twice", a)
            if key in K.WORD_ARGS and expr.kind == "name":
                raw[key] = Word(expr.ch)
            else:
                raw[key] = self.ev(expr, words=True)
        return K.make(name, raw, self.process, node, self.to_json)

    def attrs(self, node):
        """Evaluate an attribute block into a dict of values."""
        out = {}
        if node is None:
            return out
        for a in node.ch:
            key, val = a.ch
            if key in out:
                self.fail("E205", f"attribute `{key}` is given twice", a)
            out[key] = self.attrs(val) if val.kind == "attr_block" else self.ev_word_or(key, val)
        return out

    def to_json(self, v):
        if isinstance(v, bool) or v is None or isinstance(v, str):
            return v
        if isinstance(v, Q):
            if v.v != v.v or abs(v.v) == math.inf:
                return "infinity" if v.v > 0 else "-infinity" if v.v < 0 else "nan"
            if v.dim == "number" and v.is_int:
                return int(round(v.v))
            return self.rnd(v.v) if v.dim in ("length",) else round(v.v, 9)
        if isinstance(v, (int, float)):
            return v
        if isinstance(v, Pt):
            p = self.frame.apply((v.x, v.y))
            return [self.rnd(p[0]), self.rnd(p[1])]
        if isinstance(v, Word):
            return v.name
        if isinstance(v, LString):
            return v.to_json()
        if isinstance(v, (list, tuple)):
            return [self.to_json(x) for x in v]
        if isinstance(v, IndexedList):
            return [self.to_json(x) for x in v.values()]
        if isinstance(v, dict):
            return {k: self.to_json(x) for k, x in v.items()}
        if isinstance(v, K.Kind):
            return v.to_json()
        if isinstance(v, EdgeRef):
            return f"{v.panel.name}.{v.name}"
        if isinstance(v, Face):
            return f"{v.panel.name}.{v.side}"
        name = getattr(v, "name", None)
        if isinstance(name, str):
            return name
        return str(v)

    def describe(self, v):
        """A value as text, for diagnostics."""
        if isinstance(v, Q):
            return repr(v)
        if isinstance(v, bool):
            return "true" if v else "false"
        j = self.to_json(v)
        return j if isinstance(j, str) else repr(j)
