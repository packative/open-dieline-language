"""Evaluation of a design (11.1): parameters, body statements, built-in rules, checks."""
from __future__ import annotations

import copy
import math
from contextlib import contextmanager

from shapely.geometry import LineString, MultiLineString, Point, Polygon
from shapely.ops import unary_union

from . import kinds as K
from . import shapes as S
from . import values as V
from .diagnostics import Diagnostic, OdlError, unsupported
from .expr import ExprMixin, key_of
from .folding import FoldingMixin
from .geometry import (Seg, Xf, _overlap, canonical_flip, dist, is_closed, linestring_of, loop_area,
                       loop_difference, loop_points, near, point_on_path, polygon_of, reverse_path, segs_bbox,
                       shared_boundary, split_at, sub, transform_path, unit)
from .model import (MISSING, ComponentCall, ComponentDef, Dimension, EdgeRef, FoldingRef, Hinge, IndexedList,
                    Line, Material, Namespace, Nick, OutputRef, Panel, Piece, Scope, Table, Text, Axis)
from .model import Panel  # noqa: F811
from .values import LString, Pt, Q, Word

GEOM = {"panel", "hinge", "split", "draw", "text", "dimension", "nick", "group", "mirror", "use", "for_stmt",
        "if_stmt"}
CLASSES = ("folding_boxboard", "solid_board", "corrugated", "paper", "plastic", "other")
MAX_PASSES = 10000
MAX_ENTITIES = 100000
MAX_DEPTH = 64


class Evaluator(ExprMixin, FoldingMixin):
    def __init__(self, root, source="", params=None, design=None, filename=None):
        self.root, self.source, self.overrides, self.design_name, self.filename = \
            root, source, dict(params or {}), design, filename
        self.diags = []
        self.components = {}
        self.scope = Scope()
        self.frame = Xf()
        self.piece = None
        self.prefix = ""
        self.prefix_floor = ""
        self.ns_stack = []
        self.pieces, self.panels, self.hinges, self.materials = [], {}, {}, {}
        self.tol, self.precision, self.drawn_side = 0.01, 0.001, "inside"
        self.process, self.process_out, self.meta = {}, {}, {}
        self.deferred, self.fold_nodes = [], []
        self.params_out, self.outputs_out, self.foldings_out = {}, {}, []
        self.in_loop = 0
        self.in_check = False
        self.passes = 0
        self.entities = 0
        self.comp_stack = []
        self.explicit_pieces = False
        self.design = None
        self.version = "0.3"
        self.last_gap = None
        self.failed = False

    # ---- small helpers -----------------------------------------------------------
    def rnd(self, x):
        nd = max(0, int(round(-math.log10(self.precision)))) if self.precision < 1 else 0
        v = round(round(x / self.precision) * self.precision, nd + 2)
        return 0.0 if v == 0 else v

    def warn(self, code, message, node=None, **kw):
        self.diags.append(Diagnostic(code, message, node, **kw))

    @contextmanager
    def framed(self, xf):
        old = self.frame
        self.frame = xf
        try:
            yield
        finally:
            self.frame = old

    @contextmanager
    def scoped(self, scope):
        old = self.scope
        self.scope = scope
        try:
            yield
        finally:
            self.scope = old

    def text_of(self, node):
        if node is None or node.pos is None:
            return ""
        return " ".join(self.source[node.pos:node.end].split())

    def register(self, ent):
        self.entities += 1
        if self.entities > MAX_ENTITIES:
            self.fail("E240", "the design has more than 100 000 entities", getattr(ent, "node", None))
        for ns in self.ns_stack:
            ns.created.append(ent)

    # ---- entry -------------------------------------------------------------------
    def run(self):
        try:
            self._run()
        except OdlError as exc:
            self.diags.append(exc.diagnostic)
            self.failed = True
        except Exception as exc:                         # a defect of the processor, reported as a diagnostic
            self.diags.append(Diagnostic("X-INTERNAL", f"internal error of the processor: {type(exc).__name__}: {exc}",
                                         self.design))
            self.failed = True
        for d in self.diags:
            d.file = self.filename
        return self

    def _run(self):
        root = self.root
        ver = root.ch[0].ch[0].ch
        parts = ver.split(".")
        if len(parts) != 2 or not parts[1].isdigit() or not parts[0].isdigit():
            self.fail("E101", f"`{ver}` is not a version of the form major.minor", root.ch[0])
        if int(parts[0]) != 0 or int(parts[1]) > 3:
            self.fail("E101", f"version {ver} is not supported; this processor reads ODL 0.3", root.ch[0])
        self.version = ver
        designs = []
        for item in root.ch[1:]:
            if item.kind == "import_stmt":
                raise unsupported("import", item)
            if item.kind == "component":
                name, params, on, body = item.ch
                if name in self.components:
                    self.fail("E200", f"component `{name}` is declared twice", item)
                self.components[name] = ComponentDef(name, params, on, body, item)
            elif item.kind == "design":
                designs.append(item)
        if self.design_name is not None:
            designs = [d for d in designs if d.ch[0] == self.design_name]
            if not designs:
                self.fail("E200", f"the file has no design `{self.design_name}`", root)
        if not designs:
            self.fail("E200", "the file has no design", root)
        self.design = designs[0]
        self.run_design(self.design)

    # ---- design ------------------------------------------------------------------
    def run_design(self, d):
        name, title, items = d.ch
        self.title = self.ev(title) if title is not None else None
        for kind in ("meta", "drawing", "process"):
            if sum(1 for i in items if i.kind == kind) > 1:
                self.fail("E205", f"a design has at most one `{kind}` block", d)
        for i in items:
            if i.kind == "param":
                self.bind_param(i)
        unknown = [k for k in self.overrides if k not in self.params_out]
        if unknown:
            self.fail("E200", f"the design has no parameter `{unknown[0]}`", d)
        for i in items:
            if i.kind == "drawing":
                self.read_drawing(i)
        for i in items:
            if i.kind == "process":
                self.read_process(i)
            elif i.kind == "meta":
                self.meta = self.to_json(self.attrs(i.ch[0]))
        self.fill_process()
        self.explicit_pieces = any(i.kind == "piece" for i in items)
        if self.explicit_pieces:
            for i in items:
                if i.kind in GEOM:
                    self.fail("E205", "geometry outside a piece cannot stand beside `piece` blocks", i)
        for i in items:
            k = i.kind
            if k in ("param", "meta", "drawing", "process"):
                continue
            if k == "output":
                self.declare_simple(i.ch[0], OutputRef(i.ch[0]), i)
                self.defer("output", i)
            elif k == "table":
                self.stmt_table(i)
            elif k == "material":
                self.stmt_material(i)
            elif k == "piece":
                self.stmt_piece(i)
            elif k == "folding":
                self.declare_simple(i.ch[0], FoldingRef(i.ch[0]), i)
                if i.ch[0] == "default":
                    self.fail("E200", "the name `default` is taken by the implicit folding", i)
                self.fold_nodes.append((i, self.scope.snapshot()))
            else:
                self.stmt(i)
        for p in self.pieces:
            if p.material is None and p.name == "blank" and not self.explicit_pieces:
                if len(self.materials) == 1:
                    p.material = next(iter(self.materials.values()))
                elif len(self.materials) > 1:
                    self.fail("E204", "the design has several materials: put the geometry in a `piece ... of <material>`", d)
        self.verify_rules()
        self.run_deferred()
        self.run_foldings()

    def declare_simple(self, name, value, node):
        if name in ("all", "defaults"):
            self.fail("E200", f"`{name}` has a meaning in a folding and cannot be declared", node)
        if self.scope.lookup(name) is not MISSING:
            self.fail("E242" if self.in_loop else "E200", f"`{name}` is declared twice", node)
        self.scope.vars[name] = value

    # ---- parameters --------------------------------------------------------------
    def coerce(self, v, tnode, what, node, code="E203"):
        t, items = tnode.ch
        bad = lambda: self.fail(code, f"{what} must be of type {t}, got {V.type_name(v)}", node)  # noqa: E731
        if t in ("length", "angle", "time"):
            if isinstance(v, Q) and (v.dim == t or v.dim == "number"):
                return Q(v.v, t)
            bad()
        if t == "number":
            if isinstance(v, Q) and v.dim == "number":
                return Q(v.v)
            bad()
        if t == "int":
            if isinstance(v, Q) and v.dim == "number" and abs(v.v - round(v.v)) < 1e-9:
                return Q(round(v.v), is_int=True)
            bad()
        if t == "bool":
            if isinstance(v, bool):
                return v
            bad()
        if t == "string":
            if isinstance(v, LString):
                return v
            bad()
        if t == "enum":
            names = [e.ch[0] for e in (items or [])]
            if isinstance(v, Word) and v.name in names:
                return v
            if isinstance(v, (Word, LString)):
                got = v.name if isinstance(v, Word) else v.text
                self.fail(code, f"{what} must be one of {', '.join(names)}; got `{got}`", node)
            bad()
        if t == "point":
            if isinstance(v, Pt):
                return v
            bad()
        expect = {"panel": Panel, "edge": EdgeRef, "material": Material}.get(t)
        if expect is None:
            self.fail("E203", f"unknown type `{t}`", tnode)
        if isinstance(v, expect):
            return v
        bad()

    def override_value(self, raw, tnode, node):
        t = tnode.ch[0]
        if isinstance(raw, bool):
            return raw
        if isinstance(raw, (int, float)):
            if t in ("length", "angle", "time"):
                return Q(raw, t)
            return Q(raw, is_int=isinstance(raw, int))
        if isinstance(raw, str):
            if t == "string":
                return LString(raw)
            if t == "enum":
                return Word(raw)
            if t == "bool" and raw in ("true", "false"):
                return raw == "true"
            try:
                neg = raw.strip().startswith("-")
                q = V.parse_number(raw.strip().lstrip("-"))
                return V.neg(q) if neg else q
            except ValueError:
                self.fail("E201", f"`{raw}` is not a value of type {t}", node)
        self.fail("E201", f"a {type(raw).__name__} cannot be the value of a parameter", node)

    def bind_param(self, node):
        name, tnode, default, lo, hi, label, attrs = node.ch
        t = tnode.ch[0]
        is_enum = t == "enum"
        if name in self.overrides:
            value = self.override_value(self.overrides[name], tnode, node)
        else:
            value = self.ev(default, words=is_enum)
        value = self.coerce(value, tnode, f"parameter `{name}`", node, "E201")
        entry = {"type": t}
        if lo is not None:
            def bound(b):
                # a bound is an expression, or `*` for an open side (3.3)
                inner = b.ch[0] if b.kind == "bound" else b
                if inner.kind == "op":
                    if inner.ch != "*":
                        self.fail("E100", "an open side of a range is written `*`", b)
                    return None
                return self.coerce(self.ev(inner), tnode, f"the range of `{name}`", inner, "E203")
            lo_v, hi_v = bound(lo), bound(hi)
            if not isinstance(value, Q):
                self.fail("E203", f"a parameter of type {t} has no range", node)
            if (lo_v is not None and V.compare("<", value, lo_v, self.tol)) or \
                    (hi_v is not None and V.compare(">", value, hi_v, self.tol)):
                shown = f"{lo_v!r}" if lo_v is not None else "*", f"{hi_v!r}" if hi_v is not None else "*"
                self.fail("E201", f"parameter `{name}` = {value!r} is outside its range {shown[0]}..{shown[1]}", node,
                          values={"value": self.to_json(value),
                                  "range": [None if lo_v is None else self.to_json(lo_v), None if hi_v is None else self.to_json(hi_v)]})
            entry["range"] = [None if lo_v is None else self.to_json(lo_v), None if hi_v is None else self.to_json(hi_v)]
        self.declare_simple(name, value, node)
        entry["value"] = self.to_json(value)
        if label is not None:
            entry["label"] = self.ev(label).to_json()
        if is_enum:
            entry["values"] = [dict(name=e.ch[0], **({"label": self.ev(e.ch[1]).to_json()} if e.ch[1] else {}))
                               for e in tnode.ch[1] or []]
        extra = {}
        if attrs is not None:
            for a in attrs.ch:
                key, val = a.ch
                if key == "role":
                    entry["role"] = V.as_word(self.ev_word_or(key, val), "`role`", val,
                                              ("length", "width", "height", "caliper"))
                elif key == "group":
                    entry["group"] = self.to_json(self.ev(val))
                elif key == "show_when":
                    entry["shown"] = self.ev_bool(val, "`show_when`")
                elif key == "step":
                    entry["step"] = self.to_json(self.coerce(self.ev(val), tnode, "`step`", val))
                else:
                    extra[key] = self.to_json(self.ev(val, words=True))
        if extra:
            entry["attributes"] = extra
        self.params_out[name] = entry

    def read_drawing(self, node):
        a = self.attrs(node.ch[0])
        if "drawn_side" in a:
            self.drawn_side = V.as_word(a["drawn_side"], "`drawn_side`", node, ("inside", "outside"))
        if "precision" in a:
            self.precision = V.as_len(a["precision"], "`precision`", node)
        if "tolerance" in a:
            self.tol = V.as_len(a["tolerance"], "`tolerance`", node)
        if self.precision <= 0 or self.tol <= 0:
            self.fail("E210", "`precision` and `tolerance` are more than 0", node)
        self.drawing_extra = {k: self.to_json(v) for k, v in a.items()
                              if k not in ("drawn_side", "precision", "tolerance")}

    def read_process(self, node):
        a = self.attrs(node.ch[0])
        lengths = ("rule", "crease_width", "kerf", "tolerance", "perf_cut", "perf_tie", "perf_crease_cut",
                   "perf_crease_crease", "nick_width", "min_cut_fold_gap", "bleed", "safety")
        words = {"method": None, "nicks": ("auto", "manual", "none"),
                 "print_face": ("outside", "inside", "both", "none")}
        for key, val in a.items():
            if key in lengths:
                self.process[key] = V.as_len(val, f"`{key}`", node)
            elif key in words:
                self.process[key] = V.as_word(val, f"`{key}`", node, words[key])
            else:
                self.process[key] = self.to_json(val)

    def fill_process(self):
        self.process.setdefault("kerf", 0.0)
        self.process.setdefault("nicks", "manual")
        self.process.setdefault("print_face", "outside")

    # ---- statements --------------------------------------------------------------
    def block(self, node):
        for s in node.ch:
            self.stmt(s)

    def stmt(self, node):
        try:
            fn = getattr(self, "stmt_" + node.kind, None)
            if fn is None:
                raise unsupported(node.kind, node)
            fn(node)
        except OdlError as exc:
            if exc.diagnostic.line is None:
                exc.diagnostic.line, exc.diagnostic.column = node.line, node.col
            raise

    def stmt_split(self, node):
        raise unsupported("split", node)

    def stmt_let(self, node):
        name, expr = node.ch
        if self.scope.lookup(name) is not MISSING:
            self.fail("E200", f"`{name}` is declared twice", node)
        if name in ("all", "defaults"):
            self.fail("E200", f"`{name}` has a meaning in a folding and cannot be declared", node)
        self.scope.vars[name] = self.ev(expr)

    def stmt_require(self, node):
        cond, msg = node.ch
        if not self.ev_bool(cond, "the condition of `require`"):
            text = self.ev(msg).text if msg is not None else self.text_of(cond)
            self.fail("E202", f"requirement not met: {text}", node, values=self.sides(cond))

    def sides(self, cond):
        if cond.kind != "cmp":
            return None
        try:
            return {"left": self.describe(self.ev(cond.ch[0], True)), "right": self.describe(self.ev(cond.ch[2], True)),
                    "condition": self.text_of(cond)}
        except OdlError:
            return None

    def defer(self, what, node):
        self.deferred.append((what, node, self.scope.snapshot(), self.piece, self.frame, self.prefix,
                              self.prefix_floor))

    def stmt_check(self, node):
        self.defer("check", node)

    def stmt_table(self, node):
        name, block = node.ch
        rows = {}
        for a in block.ch:
            key, val = a.ch
            if val.kind != "attr_block":
                self.fail("E203", f"row `{key}` of table `{name}` is a block of named values", a)
            rows[key] = {x.ch[0]: self.ev(x.ch[1], words=True) for x in val.ch}
        self.declare_simple(name, Table(name, rows), node)

    def stmt_material(self, node):
        name, klass, block = node.ch
        a = self.attrs(block)
        if klass not in CLASSES:
            self.warn("W401", f"unknown material class `{klass}`; treated as `other`", node)
        if "caliper" not in a:
            self.fail("E204", f"material `{name}` needs a `caliper`", node)
        cal = V.as_len(a["caliper"], "`caliper`", node)
        if cal <= 0:
            self.fail("E210", "`caliper` is more than 0", node)
        a["caliper"] = Q(cal, "length")
        grain = V.as_word(a.get("grain", Word("none")), "`grain`", node, ("x", "y", "none"))
        a["grain"] = Word(grain)
        if klass == "corrugated":
            walls = V.as_int(a.get("walls", Q(1, is_int=True)), "`walls`", node)
            a["walls"] = Q(walls, is_int=True)
        if "bend_radius" in a:
            a["bend_radius"] = Q(V.as_len(a["bend_radius"], "`bend_radius`", node), "length")
        else:
            factor = 0.5
            if klass == "corrugated":
                factor = 1.0 if V.as_int(a["walls"]) <= 1 else 1.25
            a["bend_radius"] = Q(cal * factor, "length")
        for key in ("inside_loss", "outside_gain"):
            if key in a:
                a[key] = Q(V.as_len(a[key], f"`{key}`", node), "length")
        m = Material(name, klass, a, node)
        self.declare_simple(name, m, node)
        self.materials[name] = m

    def stmt_piece(self, node):
        name, title, of, body = node.ch
        mat = None
        if of is not None:
            mat = self.scope.lookup(of)
            if not isinstance(mat, Material):
                self.fail("E200", f"`{of}` is not a material", node)
        elif len(self.materials) == 1:
            mat = next(iter(self.materials.values()))
        elif len(self.materials) > 1:
            self.fail("E204", f"piece `{name}` needs `of <material>`: the design has several materials", node)
        piece = Piece(name, self.ev(title) if title is not None else None, mat, node)
        self.declare_simple(name, piece, node)
        self.pieces.append(piece)
        self.piece = piece
        try:
            for s in body:
                if s.kind == "attr":
                    key, val = s.ch
                    if key == "count":
                        piece.count = V.as_int(self.ev(val), "`count`", val)
                        if piece.count < 1:
                            self.fail("E210", "`count` is at least 1", val)
                    elif key == "grain_axis":
                        piece.grain_axis = V.as_word(self.ev_word_or(key, val), "`grain_axis`", val, ("x", "y", "any"))
                    else:
                        piece.attrs[key] = self.to_json(self.ev(val, words=True))
                else:
                    self.stmt(s)
        finally:
            self.piece = None

    def cur_piece(self, node):
        if self.piece is not None:
            return self.piece
        if self.explicit_pieces:
            self.fail("E205", "geometry outside a piece cannot stand beside `piece` blocks", node)
        for p in self.pieces:
            if p.name == "blank":
                self.piece = p
                return p
        if self.scope.lookup("blank") is not MISSING and not isinstance(self.scope.lookup("blank"), Piece):
            self.fail("E200", "`blank` is the name of the implicit piece and cannot be declared", node)
        p = Piece("blank", None, None, node)
        self.pieces.append(p)
        self.piece = p
        root = self.scope
        while root.parent is not None:
            root = root.parent
        root.vars.setdefault("blank", p)
        return p

    # ---- targets -----------------------------------------------------------------
    def target_name(self, node):
        out = self.prefix
        for i, (kind, val) in enumerate(node.ch):
            if kind == "name":
                out += ("." if i else "") + val
            else:
                out += f"[{key_of(self.ev(val))}]"
        return out

    def target(self, node):
        """Resolve a declared name. Returns (full name, commit function)."""
        parts = node.ch
        first = parts[0][1]
        if first in ("all", "defaults"):
            self.fail("E200", f"`{first}` has a meaning in a folding and cannot be declared", node)
        scope = self.scope.entity
        container, key, gname = scope.vars, first, self.prefix + first
        simple = len(parts) == 1
        for kind, val in parts[1:]:
            cur = container.get(key)
            if kind == "name":
                if cur is None:
                    if container is scope.vars and self.scope.lookup(key) is not MISSING:
                        self.fail("E200", f"`{key}` is declared and cannot be the prefix of a name", node)
                    cur = Namespace(gname, "implicit")
                    container[key] = cur
                elif not (isinstance(cur, Namespace) and cur.kind == "implicit"):
                    self.fail("E200", f"`{key}` is declared and cannot be the prefix of a name", node)
                container, key = cur.members, val
                gname += "." + val
            else:
                if cur is None:
                    if container is scope.vars and self.scope.lookup(key) is not MISSING:
                        self.fail("E200", f"`{key}` is declared twice", node)
                    cur = IndexedList(gname)
                    container[key] = cur
                elif not isinstance(cur, IndexedList):
                    self.fail("E200", f"`{key}` is declared twice", node)
                k = key_of(self.ev(val))
                container, key = cur.items, k
                gname += f"[{k}]"
        exists = key in container or (simple and self.scope.lookup(key) is not MISSING)
        if exists:
            self.fail("E242" if self.in_loop else "E200", f"`{gname}` is declared twice", node)

        def commit(value):
            container[key] = value
        return gname, commit

    # ---- panels ------------------------------------------------------------------
    def placement(self, node):
        """(at, rotate, mirrored) of a placement, `at` in the piece frame terms of the current frame."""
        if node is None:
            return (0.0, 0.0), 0.0, False
        at_node, rot, mirrored = node.ch
        at = V.as_point(self.ev(at_node), "`at`", at_node)
        return at, (self.ev_angle(rot, "`rotate`") if rot is not None else 0.0), mirrored

    def make_panel(self, name, role, shape, frame, free, node, piece):
        if not shape.closed or not is_closed(shape.segs, max(self.tol, 1e-6)):
            self.fail("E301", f"the outline of panel `{name}` is not closed", node, entities=[name])
        shape = shape.ccw()
        for i, s in enumerate(shape.segs):
            shape.segs[(i + 1) % len(shape.segs)].p0 = s.p1
        poly = polygon_of(shape.segs)
        if not poly.is_valid or poly.area <= self.tol * self.tol:
            self.fail("E301", f"the outline of panel `{name}` crosses itself", node, entities=[name])
        p = Panel(name, role, piece, shape, frame, free, node)
        p.shape0 = shape.copy()
        piece.panels.append(p)
        self.panels[name] = p
        self.register(p)
        return p

    def stmt_panel(self, node):
        tgt, role, shape_node, place, attrs = node.ch
        name, commit = self.target(tgt)
        a = self.attrs(attrs)
        if place is not None and place.kind == "attach":
            eref = self.ev(place.ch[0])
            kind = self.make_kind(place.ch[3]) if place.ch[3] is not None else K.make("crease", {}, self.process)
            p = self.attach(name, role, shape_node, eref, place.ch[1], place.ch[2], kind, node, a)
        else:
            piece = self.cur_piece(node)
            at, rot, mirrored = self.placement(place)
            pframe = self.frame * Xf.translate(at) * Xf.rotate(rot)
            with self.framed(pframe):
                shape = self.ev(shape_node)
            if isinstance(shape, S.ExtendSpec):
                self.fail("E303", "`extend` is valid only with `on <edge>`", node)
            if not isinstance(shape, S.Shape):
                self.fail("E203", f"a panel needs a shape, got {V.type_name(shape)}", node)
            if mirrored:
                shape = shape.transformed(Xf.flip_x())
            p = self.make_panel(name, role, shape.transformed(pframe), pframe, True, node, piece)
        p.attrs = {k: self.to_json(v) for k, v in a.items() if k not in ("angle", "relief")}
        commit(p)

    def edge_pos(self, node, eref):
        v = self.ev(node)
        if not isinstance(v, Q) or v.dim not in ("length", "number"):
            self.fail("E203", "a position on an edge is a length or a fraction", node)
        return v.v if (v.dim == "length") else v.v * eref.length

    def attach(self, name, role, shape_node, eref, frm, to, kind, node, attrs=None):
        if not isinstance(eref, EdgeRef):
            self.fail("E203", f"`on` needs an edge, got {V.type_name(eref)}", node)
        if not kind.can_fold:
            self.fail("E231", f"`{kind.name}` cannot be the kind of a hinge", node)
        parent, idx = eref.panel, eref.idx
        ext = parent.edges[idx]
        if ext.chord() <= self.tol:
            self.fail("E307", "an edge whose end points coincide cannot be a hinge", node)
        base_lo, base_hi = eref.range
        tlo, thi = parent.edge_trim(idx)
        if frm is not None:
            a, b = self.edge_pos(frm, eref), self.edge_pos(to, eref)
            if not (-self.tol <= a and a < b - self.tol and b <= eref.length + self.tol):
                self.fail("E312", f"`from {V.fmt_num(a)} to {V.fmt_num(b)}` is not a part of an edge of length "
                          f"{V.fmt_num(eref.length)} mm", node)
            lo, hi = base_lo + max(a, 0.0), base_lo + min(b, eref.length)
            explicit = True
        else:
            lo, hi = base_lo, base_hi
            explicit = eref.lo is not None
        if not explicit:
            lo, hi = max(lo, tlo), min(hi, thi)
        elif lo < tlo - self.tol or hi > thi + self.tol:
            self.fail("E312", "the part of the edge reaches into a rounded or chamfered corner", node)
        if hi - lo <= self.tol:
            self.fail("E312", "the edge has no straight part to attach to", node)
        ref = EdgeRef(parent, idx, lo, hi, eref.label)
        hs = ref.seg()                                   # along the hinge direction
        ccw_seg = hs.reversed() if ref.flip else hs      # in the parent's counter-clockwise order
        n = ref.outward()
        d = unit(sub(ccw_seg.p1, ccw_seg.p0))
        n = (d[1], -d[0])
        hf = Xf.frame(ccw_seg.p1, (-d[0], -d[1]), n)
        with self.framed(hf):
            sv = self.ev(shape_node)
        occupied = (lo, hi)
        depth = None
        if isinstance(sv, S.ExtendSpec):
            if ext.type != "line":
                self.fail("E303", "`extend` needs a straight hinge", node)
            u = unit(sub(hs.p1, hs.p0))
            shape, base = S.build_extend(sv, hs.p0, u, n, hi - lo, self.tol, node)
            hseg = base.reversed() if canonical_flip(base.p0, base.p1) else base.copy()
            occupied = (lo + sv.inset[0], hi - sv.inset[1])
            depth = sv.depth
        elif isinstance(sv, S.Shape):
            b = dist(ccw_seg.p0, ccw_seg.p1)
            if sv.closed or not sv.segs:
                self.fail("E310", "the outline of an attached panel is an open path from (b, 0) to (0, 0), "
                          "or `extend`", node)
            if dist(sv.segs[0].p0, (b, 0.0)) > self.tol or dist(sv.segs[-1].p1, (0.0, 0.0)) > self.tol:
                s0, s1 = sv.segs[0].p0, sv.segs[-1].p1
                self.fail("E310", f"the outline path of an attached panel runs from ({V.fmt_num(b)}, 0) to (0, 0); "
                          f"this one runs from ({V.fmt_num(s0[0])}, {V.fmt_num(s0[1])}) to "
                          f"({V.fmt_num(s1[0])}, {V.fmt_num(s1[1])})", node)
            if ext.type == "bezier":
                self.check_curved(ext, node)
            depth = segs_bbox(sv.segs)[3]
            body = sv.transformed(hf)
            closing = ccw_seg.reversed()
            closing.name, closing.kind = "base", None
            closing.edge = len(body.edges)
            body.segs[0].p0, body.segs[-1].p1 = closing.p1, closing.p0
            shape = S.Shape(body.segs + [closing], True, body.edges + [closing.copy()], "path")
            hseg = hs.copy()
        else:
            self.fail("E203", f"a panel needs a shape, got {V.type_name(sv)}", node)
        for (olo, ohi, oname) in parent.attached.get(idx, []):
            if min(hi, ohi) - max(lo, olo) > self.tol:
                self.fail("E312", f"the part of the edge overlaps the part `{oname}` is attached to", node,
                          entities=[name, oname])
        if name in self.hinges:
            self.fail("E200", f"hinge `{name}` is declared twice", node)
        bb = segs_bbox(shape.segs)
        child = self.make_panel(name, role, shape, Xf.translate((bb[0], bb[1])), False, node, parent.piece)
        child.depth = depth
        parent.attached.setdefault(idx, []).append((occupied[0], occupied[1], name))
        hseg.name = hseg.kind = hseg.edge = None
        h = Hinge(name, parent, child, kind, [hseg], node)
        h.full = [hseg.copy()]
        h.parent_edge = idx
        self.hinge_attrs(h, attrs or {}, node)
        child.hinge = h
        self.hinges[name] = h
        parent.piece.hinges.append(h)
        return child

    def check_curved(self, seg, node):
        if seg.type != "bezier":
            return
        ch = sub(seg.p1, seg.p0)
        s1 = ch[0] * (seg.c1[1] - seg.p0[1]) - ch[1] * (seg.c1[0] - seg.p0[0])
        s2 = ch[0] * (seg.c2[1] - seg.p0[1]) - ch[1] * (seg.c2[0] - seg.p0[0])
        e1, e2, e3 = sub(seg.c1, seg.p0), sub(seg.c2, seg.c1), sub(seg.p1, seg.c2)
        c1 = e1[0] * e2[1] - e1[1] * e2[0]
        c2 = e2[0] * e3[1] - e2[1] * e3[0]
        if s1 * s2 < -1e-9 or c1 * c2 < -1e-9:
            self.fail("E307", "a curved hinge does not cross its chord and has no inflection", node)

    def hinge_attrs(self, h, a, node):
        if "angle" in a:
            h.angle = V.as_angle(a["angle"], "`angle`", node)
            if not -180 - 1e-9 <= h.angle <= 180 + 1e-9:
                self.fail("E402", "a fold angle is in -180deg..180deg", node)
        if "relief" in a:
            r = V.as_len(a["relief"], "`relief`", node)
            if r < 0 or len(h.segs) != 1 or 2 * r >= h.segs[0].length() - self.tol:
                self.fail("E303", "`relief` does not fit on the hinge", node)
            if r > 0:
                s = h.segs[0]
                h.segs = [s.sub(s.t_at_length(r), s.t_at_length(s.length() - r))]
                h.relief = r
        h.attrs = {k: self.to_json(v) for k, v in a.items() if k not in ("angle", "relief")}

    def stmt_hinge(self, node):
        tgt, expr, along, kind_node, attrs = node.ch
        name = self.target_name(tgt)
        if name in self.hinges:
            self.fail("E200", f"hinge `{name}` is declared twice", node)
        if expr.kind != "pair":
            self.fail("E203", "a hinge is declared between two panels: `hinge name: a ~ b`", node)
        a, b = self.ev(expr.ch[0]), self.ev(expr.ch[1])
        if not isinstance(a, Panel) or not isinstance(b, Panel) or a is b:
            self.fail("E203", "a hinge is declared between two different panels", node)
        if a.piece is not b.piece:
            self.fail("E304", f"`{a.name}` and `{b.name}` are panels of different pieces", node)
        if self.hinge_between(a, b) is not None:
            self.fail("E200", f"`{a.name}` and `{b.name}` already share a hinge", node)
        kind = self.make_kind(kind_node) if kind_node is not None else K.make("crease", {}, self.process)
        if not kind.can_fold:
            self.fail("E231", f"`{kind.name}` cannot be the kind of a hinge", node)
        shared = shared_boundary(a.outline, b.outline, self.tol)
        if not shared:
            self.fail("E304", f"`{a.name}` and `{b.name}` share no boundary", node, entities=[a.name, b.name])
        if along is not None:
            path = self.ev(along)
            if not isinstance(path, S.Shape) or path.closed:
                self.fail("E203", "`along` needs an open path", along)
            segs = transform_path(path.segs, self.frame)
            for s in segs:
                for t in (0.0, 0.25, 0.5, 0.75, 1.0):
                    if not point_on_path(shared, s.point(t), self.tol):
                        self.fail("E304", f"the `along` path of hinge `{name}` does not lie on the boundary that "
                                  f"`{a.name}` and `{b.name}` share", node, entities=[a.name, b.name])
        else:
            segs = shared
        curved = [s for s in segs if s.type != "line"]
        if curved and len(segs) != 1:
            self.fail("E307", f"the boundary that `{a.name}` and `{b.name}` share is curved and has more than one "
                      "segment", node)
        if not curved:
            d0 = unit(sub(segs[0].p1, segs[0].p0))
            for s in segs[1:]:
                for p in (s.p0, s.p1):
                    off = sub(p, segs[0].p0)
                    if abs(d0[0] * off[1] - d0[1] * off[0]) > self.tol:
                        self.fail("E304", f"`{a.name}` and `{b.name}` share boundary along more than one line; "
                                  "state the hinge with `along`", node, entities=[a.name, b.name])
            segs = sorted(segs, key=lambda s: min(s.p0[0] * d0[0] + s.p0[1] * d0[1], s.p1[0] * d0[0] + s.p1[1] * d0[1]))
            segs = [s if (s.p1[0] - s.p0[0]) * d0[0] + (s.p1[1] - s.p0[1]) * d0[1] > 0 else s.reversed() for s in segs]
            if canonical_flip(segs[0].p0, segs[-1].p1):
                segs = reverse_path(segs)
        else:
            self.check_curved(segs[0], node)
            if canonical_flip(segs[0].p0, segs[0].p1):
                segs = [segs[0].reversed()]
        for s in segs:
            s.name = s.kind = s.edge = None
        h = Hinge(name, a, b, kind, segs, node)
        h.full = [s.copy() for s in shared]
        h.parent_edge = None
        h.declared = True
        self.hinge_attrs(h, self.attrs(attrs), node)
        self.hinges[name] = h
        a.piece.hinges.append(h)
        for ns in self.ns_stack:
            ns.hinges.append(h)

    # ---- drawn lines -------------------------------------------------------------
    def owner_of(self, in_node):
        if in_node is None:
            return None
        owner = self.ev(in_node)
        if not isinstance(owner, Panel):
            self.fail("E203", f"`in` needs a panel, got {V.type_name(owner)}", in_node)
        return owner

    def stmt_draw(self, node):
        kind_node, tgt, in_node, shape_node, place, attrs = node.ch
        kind = self.make_kind(kind_node)
        name, commit = self.target(tgt)
        owner = self.owner_of(in_node)
        piece = owner.piece if owner else self.cur_piece(node)
        frame0 = owner.frame if owner else self.frame
        with self.framed(frame0):
            at, rot, mirrored = self.placement(place)
            shape = self.ev(shape_node)
        if not isinstance(shape, S.Shape):
            if isinstance(shape, S.ExtendSpec):
                self.fail("E303", "`extend` is valid only for a panel with `on <edge>`", node)
            self.fail("E203", f"`draw` needs a shape, got {V.type_name(shape)}", node)
        xf = frame0 * Xf.translate(at) * Xf.rotate(rot)
        if mirrored:
            xf = xf * Xf.flip_x()
        segs = transform_path(shape.segs, xf)
        if kind.name == "emboss" and not shape.closed:
            self.fail("E231", "`emboss` is drawn as a closed shape", node)
        line = Line(name, kind, owner, piece, segs, shape.closed, node)
        line.attrs = self.to_json(self.attrs(attrs))
        self.add_line(line)
        commit(line)

    def add_line(self, line):
        line.piece.lines.append(line)
        self.register(line)
        if line.kind.is_cut and line.closed:
            self.apply_cut(line)
        elif line.kind.is_cut and line.panel is not None:
            ls = linestring_of(line.segs)
            if not line.panel.poly().buffer(self.tol).contains(ls):
                self.fail("E311", f"slit `{line.name}` leaves panel `{line.panel.name}`", line.node,
                          entities=[line.name, line.panel.name])

    def apply_cut(self, line):
        loop = line.segs if loop_area(line.segs) >= 0 else reverse_path(line.segs)
        targets = [line.panel] if line.panel is not None else list(line.piece.panels)
        results = [self.subtract(p, loop, line) for p in targets]
        results = [r for r in results if r]
        if "notch" in results:
            line.removed = "notch"
        elif results:
            line.removed = "hole"
        else:
            line.removed = "none"
            self.warn("W310", f"cut `{line.name}` removes nothing: it lies outside "
                      + (f"panel `{line.panel.name}`" if line.panel else "every panel of the piece"), line.node,
                      entities=[line.name])

    def subtract(self, panel, loop, line):
        tol = self.tol
        cutpoly = polygon_of(loop)
        if not cutpoly.is_valid:
            self.fail("E301", f"the closed cut `{line.name}` crosses itself", line.node)
        full = panel.poly()
        if full.intersection(cutpoly).area <= tol * tol:
            return None
        core = cutpoly.buffer(-tol)
        if not core.is_empty:
            for h in panel.piece.hinges:
                if h.a is panel or h.b is panel:
                    if linestring_of(h.segs).intersection(core).length > tol:
                        self.fail("E304", f"cut `{line.name}` removes part of hinge `{h.name}`", line.node,
                                  entities=[line.name, h.name])
        ext = Polygon(loop_points(panel.outline))
        hits_hole = any(polygon_of(hh).intersects(cutpoly) for hh in panel.holes)
        if ext.contains(cutpoly) and cutpoly.boundary.distance(ext.exterior) > tol and not hits_hole:
            panel.holes.append([s.copy(name=None, edge=None) for s in loop])
            panel.hole_names.append(line.name)
            panel.touch()
            return "hole"
        expected = full.difference(cutpoly)
        parts = [g for g in getattr(expected, "geoms", [expected]) if g.area > tol * tol]
        if len(parts) != 1:
            self.fail("E306", f"cut `{line.name}` " + ("removes the whole of" if not parts else "separates")
                      + f" panel `{panel.name}`" + ("" if not parts else " into two regions"), line.node,
                      entities=[line.name, panel.name])
        exact = None
        if not hits_hole:
            loops = loop_difference(panel.outline, loop,
                                    lambda p: cutpoly.contains(Point(p)), lambda p: ext.contains(Point(p)))
            if loops is not None and len(loops) == 1:
                cand = loops[0] if loop_area(loops[0]) > 0 else reverse_path(loops[0])
                want = Polygon(parts[0].exterior).area
                if abs(abs(loop_area(cand)) - want) <= 1e-3 * (1 + parts[0].exterior.length):
                    exact = cand
        if exact is not None:
            panel.outline = exact
        else:                                            # polyline fallback
            def ring(coords):
                pts = list(coords)[:-1]
                return [Seg.line(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]
            out = ring(parts[0].exterior.coords)
            if loop_area(out) < 0:
                out = reverse_path(out)
            for s in out:
                for i, e in enumerate(panel.edges):
                    if e.param_of(s.p0, tol) is not None and e.param_of(s.p1, tol) is not None:
                        s.edge, s.name = i, e.name
                        break
            panel.outline = out
            panel.holes = [ring(r.coords) for r in parts[0].interiors]
            panel.hole_names = [None] * len(panel.holes)
        panel.touch()
        return "notch"

    def stmt_text(self, node):
        _, tgt, in_node, expr, place, attrs = node.ch
        name, commit = self.target(tgt)
        owner = self.owner_of(in_node)
        piece = owner.piece if owner else self.cur_piece(node)
        frame0 = owner.frame if owner else self.frame
        string = self.ev(expr)
        if not isinstance(string, LString):
            self.fail("E203", "`text` needs a string", node)
        with self.framed(frame0):
            at, rot, _ = self.placement(place)
        a = self.attrs(attrs)
        t = Text(name, string, owner, piece, frame0.apply(at), rot + frame0.rotation_deg, node)
        if "height" in a:
            t.height = V.as_len(a["height"], "`height`", node)
            if t.height <= 0:
                self.fail("E210", "`height` is more than 0", node)
        if "anchor" in a:
            t.anchor = V.as_word(a["anchor"], "`anchor`", node, ("center", "start", "end"))
        t.face = V.as_word(a["face"], "`face`", node, ("inside", "outside")) if "face" in a else self.drawn_side
        t.attrs = {k: self.to_json(v) for k, v in a.items() if k not in ("height", "anchor", "face")}
        piece.texts.append(t)
        self.register(t)
        commit(t)

    def stmt_dimension(self, node):
        tgt, p0, p1, attrs = node.ch
        name, commit = self.target(tgt)
        piece = self.cur_piece(node)
        d = Dimension(name, piece, self.ev_point(p0), self.ev_point(p1), node)
        a = self.attrs(attrs)
        if "offset" in a:
            d.offset = V.as_len(a["offset"], "`offset`", node)
        if "label" in a:
            d.label = a["label"] if isinstance(a["label"], LString) else LString(str(self.to_json(a["label"])))
        if "along" in a:
            d.along = V.as_word(a["along"], "`along`", node, ("x", "y", "direct"))
        d.attrs = {k: self.to_json(v) for k, v in a.items() if k not in ("offset", "label", "along")}
        piece.dims.append(d)
        self.register(d)
        commit(d)

    def stmt_nick(self, node):
        expr, attrs = node.ch
        if self.process.get("nicks") == "none":
            self.fail("E205", "the process says `nicks: none`; a `nick` is not allowed", node)
        piece = self.cur_piece(node)
        at = self.ev_point(expr)
        a = self.attrs(attrs)
        width = a.get("width")
        width = V.as_len(width, "`width`", node) if width is not None else self.process.get("nick_width")
        if width is None:
            self.fail("E204", "a nick needs a `width`, here or as `nick_width` in the process", node)
        if width <= 0:
            self.fail("E210", "the width of a nick is more than 0", node)
        nk = Nick(piece, at, width, node)
        piece.nicks.append(nk)
        self.register(nk)

    # ---- control flow ------------------------------------------------------------
    def stmt_for_stmt(self, node):
        var, lo, hi, body = node.ch
        if hi is not None:
            a, b = V.as_int(self.ev(lo), "a loop bound", lo), V.as_int(self.ev(hi), "a loop bound", hi)
            items = [Q(i, is_int=True) for i in range(a, b + 1)]
        else:
            seq = self.ev(lo)
            if isinstance(seq, IndexedList):
                items = seq.values()
            elif isinstance(seq, (list, tuple)):
                items = list(seq)
            else:
                self.fail("E203", f"`for` runs over a range or a list, got {V.type_name(seq)}", lo)
        if self.scope.lookup(var.ch) is not MISSING:
            self.fail("E200", f"`{var.ch}` is declared twice", var)
        self.in_loop += 1
        try:
            for item in items:
                self.passes += 1
                if self.passes > MAX_PASSES:
                    self.fail("E240", "the design runs more than 10 000 loop passes", node)
                sc = Scope(self.scope)
                sc.vars[var.ch] = item
                with self.scoped(sc):
                    self.block(body)
        finally:
            self.in_loop -= 1

    def stmt_if_stmt(self, node):
        cond, then, other = node.ch
        branch = then if self.ev_bool(cond, "the condition of `if`") else other
        if branch is None:
            return
        if branch.kind == "if_stmt":
            return self.stmt_if_stmt(branch)
        with self.scoped(Scope(self.scope)):
            self.block(branch)

    # ---- groups and mirror -------------------------------------------------------
    def stmt_group(self, node):
        tgt, body = node.ch
        name, commit = self.target(tgt)
        self.cur_piece(node)
        ns = Namespace(name, "group")
        sc = Scope(self.scope, own_entities=True)
        ns.members = sc.vars
        old = self.prefix
        self.prefix = name + "."
        self.ns_stack.append(ns)
        try:
            with self.scoped(sc):
                for s in body.ch:
                    if s.kind == "split":
                        self.fail("E205", "`split` is not allowed in a group", s)
                    self.stmt(s)
        finally:
            self.ns_stack.pop()
            self.prefix = old
        commit(ns)

    def stmt_mirror(self, node):
        tgt, src_node, line_node = node.ch
        name, commit = self.target(tgt)
        src = self.ev(src_node)
        if not isinstance(src, Namespace) or src.kind != "group":
            self.fail("E203", "`mirror` reflects a group", src_node)
        line = self.ev(line_node)
        if isinstance(line, Axis):
            g = Xf.reflect(line.point, line.direction)
        elif isinstance(line, EdgeRef):
            g = Xf.reflect(line.start, sub(line.end, line.start))
        else:
            self.fail("E203", "`about` needs an edge or `axis(point, angle)`", line_node)
        commit(self.reflect_ns(src, g, name, node))

    def reflect_ns(self, src, g, new_name, node, outside=None):
        outside = outside or (lambda p: p)
        old_prefix, new_prefix = src.name + ".", new_name + "."
        emap = {}

        def rename(n):
            return new_prefix + n[len(old_prefix):] if n.startswith(old_prefix) else new_prefix + n

        def mapped(p):
            return emap[id(p)] if id(p) in emap else outside(p)

        top = Namespace(new_name, src.kind)
        self.ns_stack.append(top)
        try:
            for ent in src.created:
                if isinstance(ent, Panel):
                    emap[id(ent)] = self.reflect_panel(ent, g, rename(ent.name), mapped, emap, node)
                elif isinstance(ent, Line):
                    segs = transform_path(ent.segs, g)
                    owner = mapped(ent.panel) if ent.panel is not None else None
                    ln = Line(rename(ent.name), ent.kind, owner, owner.piece if owner else self.cur_piece(node),
                              segs, ent.closed, node)
                    ln.attrs = dict(ent.attrs)
                    self.add_line(ln)
                    emap[id(ent)] = ln
                elif isinstance(ent, Text):
                    t = Text(rename(ent.name), ent.string, mapped(ent.panel) if ent.panel else None,
                             self.cur_piece(node), g.apply(ent.at), ent.rotate, node)
                    t.height, t.anchor, t.face, t.attrs = ent.height, ent.anchor, ent.face, dict(ent.attrs)
                    t.piece.texts.append(t)
                    self.register(t)
                    emap[id(ent)] = t
                elif isinstance(ent, Dimension):
                    d = Dimension(rename(ent.name), self.cur_piece(node), g.apply(ent.p0), g.apply(ent.p1), node)
                    d.offset, d.label, d.along, d.attrs = ent.offset, ent.label, ent.along, dict(ent.attrs)
                    d.piece.dims.append(d)
                    self.register(d)
                    emap[id(ent)] = d
                elif isinstance(ent, Nick):
                    nk = Nick(self.cur_piece(node), g.apply(ent.at), ent.width, node)
                    nk.piece.nicks.append(nk)
                    self.register(nk)
            for h in src.hinges:
                a, b = mapped(h.a), mapped(h.b)
                nm = rename(h.name)
                if nm in self.hinges:
                    self.fail("E200", f"hinge `{nm}` is declared twice", node)
                segs = transform_path(h.segs, g)
                if canonical_flip(segs[0].p0, segs[-1].p1):
                    segs = reverse_path(segs)
                nh = Hinge(nm, a, b, h.kind, segs, node)
                nh.full = transform_path(h.full, g)
                nh.parent_edge, nh.declared = None, True
                nh.angle, nh.relief, nh.attrs = h.angle, h.relief, dict(h.attrs)
                self.hinges[nm] = nh
                a.piece.hinges.append(nh)
                top.hinges.append(nh)
        finally:
            self.ns_stack.pop()

        def map_value(v):
            if id(v) in emap:
                return emap[id(v)]
            if isinstance(v, Namespace):
                ns = Namespace(rename(v.name), v.kind)
                ns.exports = v.exports
                ns.members = {k: map_value(x) for k, x in v.members.items()}
                return ns
            if isinstance(v, IndexedList):
                il = IndexedList(rename(v.name))
                il.items = {k: map_value(x) for k, x in v.items.items()}
                return il
            if isinstance(v, S.Shape):
                return v.transformed(g)
            if isinstance(v, (Panel, Line, Text, Dimension)):
                return outside(v) if isinstance(v, Panel) else v
            return v

        top.exports = src.exports
        top.members = {k: map_value(v) for k, v in src.members.items()}
        return top

    def reflect_panel(self, ent, g, name, mapped, emap, node):
        shape = ent.shape0.transformed(g).reversed()
        h = ent.hinge
        if h is None:
            frame = g * ent.frame
            p = self.make_panel(name, ent.role, shape, frame, True, node, ent.piece if id(ent.piece) else ent.piece)
            p.attrs = dict(ent.attrs)
            return p
        parent = mapped(h.a)
        segs = transform_path(h.segs, g)
        full = transform_path(h.full, g)
        if canonical_flip(segs[0].p0, segs[-1].p1):
            segs = reverse_path(segs)
        a_pt, b_pt = full[0].p0, full[-1].p1
        if id(h.a) in emap:
            idx = len(parent.edges) - 1 - h.parent_edge
        else:
            hits = [i for i, e in enumerate(parent.edges)
                    if e.param_of(a_pt, self.tol) is not None and e.param_of(b_pt, self.tol) is not None
                    and e.param_of(full[0].point(0.5), self.tol) is not None]
            if len(hits) != 1:
                self.fail("E313", f"the reflection of hinge `{h.name}` does not lie on one edge of panel "
                          f"`{parent.name}`", node, entities=[name, parent.name])
            idx = hits[0]
        ref = EdgeRef(parent, idx)
        c = ref.canonical()
        total = c.length()
        ts = sorted(((c.param_of(a_pt, self.tol * 2) or 0.0) * total, (c.param_of(b_pt, self.tol * 2) or 0.0) * total))
        for (olo, ohi, oname) in parent.attached.get(idx, []):
            if min(ts[1], ohi) - max(ts[0], olo) > self.tol:
                self.fail("E312", f"the mirrored panel `{name}` overlaps the part `{oname}` is attached to", node,
                          entities=[name, oname])
        if name in self.hinges:
            self.fail("E200", f"hinge `{name}` is declared twice", node)
        if ent.is_extend:
            old_start = g.apply(h.ends()[0])
            new_start = (segs[0].p0, segs[-1].p1)[1] if canonical_flip(segs[0].p0, segs[-1].p1) else segs[0].p0
            if not near(old_start, new_start, self.tol):
                swap = {"side_a": "side_b", "side_b": "side_a"}
                for s in shape.segs + shape.edges:
                    s.name = swap.get(s.name, s.name)
        bb = segs_bbox(shape.segs)
        p = self.make_panel(name, ent.role, shape, Xf.translate((bb[0], bb[1])), False, node, parent.piece)
        p.depth, p.is_extend, p.attrs = ent.depth, ent.is_extend, dict(ent.attrs)
        parent.attached.setdefault(idx, []).append((ts[0], ts[1], name))
        nh = Hinge(name, parent, p, h.kind, segs, node)
        nh.full = full
        nh.parent_edge = idx
        nh.angle, nh.relief, nh.attrs = h.angle, h.relief, dict(h.attrs)
        p.hinge = nh
        self.hinges[name] = nh
        parent.piece.hinges.append(nh)
        return p

    # ---- components --------------------------------------------------------------
    def resolve_call(self, node):
        if node.kind == "if_expr":
            return self.resolve_call(node.ch[1] if self.ev_bool(node.ch[0]) else node.ch[2])
        v = self.ev(node)
        if not isinstance(v, ComponentCall):
            self.fail("E203", f"`use` needs a component call, got {V.type_name(v)}", node)
        return v

    def placements_of(self, node):
        """Every alternative of a conditional call: whether it attaches to an edge (E243)."""
        if node.kind == "if_expr":
            return self.placements_of(node.ch[1]) | self.placements_of(node.ch[2])
        if node.kind == "call" and node.ch[0].kind == "name" and node.ch[0].ch in self.components:
            return {self.components[node.ch[0].ch].on is not None}
        return set()

    def stmt_use(self, node, staged=False):
        tgt, call_node, place, attrs = node.ch
        if len(self.placements_of(call_node)) > 1:
            self.fail("E243", "the alternatives of a conditional `use` are not placed the same way", node)
        call = self.resolve_call(call_node)
        comp = call.comp
        mirrored = bool(place is not None and place.ch[-1] is True)
        if comp.on is not None and (place is None or place.kind != "use_attach"):
            self.fail("E243", f"component `{comp.name}` attaches to an edge: use it with `on <edge>`", node)
        if comp.on is None and place is not None and place.kind == "use_attach":
            self.fail("E243", f"component `{comp.name}` does not attach to an edge: use it with `at` or alone", node)
        if mirrored and not staged:
            clone = copy.deepcopy(self)
            n0 = len(clone.diags)
            name, _ = clone.target(tgt)
            staged_ns, eref, frame = clone.instantiate(name, call_node, place, node)
            self.diags.extend(clone.diags[n0:])
            if eref is not None:
                mid = eref.point_at(eref.length / 2)
                g = Xf.reflect(mid, eref.outward())
            else:
                g = frame * Xf.flip_x() * frame.inverse()
            name, commit = self.target(tgt)
            self.cur_piece(node)

            def outside(p):
                return self.panels[p.name]
            commit(self.reflect_ns(staged_ns, g, name, node, outside))
            return
        name, commit = self.target(tgt)
        ns, _, _ = self.instantiate(name, call_node, place, node)
        commit(ns)

    def instantiate(self, name, call_node, place, node):
        call = self.resolve_call(call_node)
        comp = call.comp
        if comp.name in self.comp_stack:
            self.fail("E241", f"component `{comp.name}` uses itself", node)
        if len(self.comp_stack) >= MAX_DEPTH:
            self.fail("E240", "more than 64 levels of component use", node)
        sc = Scope()
        given = {}
        pos = 0
        pnames = [p.ch[0] for p in comp.params]
        for a in call.args:
            key, expr = a.ch
            if key is None:
                if pos >= len(pnames):
                    self.fail("E203", f"component `{comp.name}` takes {len(pnames)} arguments", a)
                key = pnames[pos]
                pos += 1
            elif key not in pnames:
                self.fail("E203", f"component `{comp.name}` has no parameter `{key}`", a)
            if key in given:
                self.fail("E203", f"argument `{key}` is given twice", a)
            tnode = comp.params[pnames.index(key)].ch[1]
            given[key] = self.ev(expr, words=tnode.ch[0] == "enum")
        eref, frame = None, self.frame
        if place is not None and place.kind == "use_attach":
            eref = self.ev(place.ch[0])
            if not isinstance(eref, EdgeRef):
                self.fail("E203", f"`on` needs an edge, got {V.type_name(eref)}", place)
            if place.ch[1] is not None:
                a, b = self.edge_pos(place.ch[1], eref), self.edge_pos(place.ch[2], eref)
                if not (-self.tol <= a and a < b - self.tol and b <= eref.length + self.tol):
                    self.fail("E312", f"`from {V.fmt_num(a)} to {V.fmt_num(b)}` is not a part of an edge of length "
                              f"{V.fmt_num(eref.length)} mm", place)
                lo = eref.range[0]
                eref = EdgeRef(eref.panel, eref.idx, lo + max(a, 0.0), lo + min(b, eref.length), eref.label)
        elif place is not None:
            at, rot, _ = self.placement(place)
            frame = self.frame * Xf.translate(at) * Xf.rotate(rot)
        self.cur_piece(node) if eref is None else None
        ns = Namespace(name, "instance")
        ns.exports = set()
        ns.members = sc.vars
        saved = (self.scope, self.prefix, self.prefix_floor, self.frame, self.in_loop, self.piece)
        self.scope, self.prefix, self.prefix_floor, self.frame, self.in_loop = sc, name + ".", name + ".", frame, 0
        if eref is not None:
            self.piece = eref.panel.piece
        self.comp_stack.append(comp.name)
        self.ns_stack.append(ns)
        try:
            for p in comp.params:
                pname, tnode, default = p.ch
                if pname in given:
                    v = given[pname]
                elif default is not None:
                    v = self.ev(default, words=tnode.ch[0] == "enum")
                else:
                    self.fail("E204", f"component `{comp.name}` needs the argument `{pname}`", node)
                sc.vars[pname] = self.coerce(v, tnode, f"argument `{pname}` of `{comp.name}`", node)
            if comp.on is not None:
                if comp.on in sc.vars:
                    self.fail("E200", f"`{comp.on}` is declared twice", comp.node)
                sc.vars[comp.on] = eref
            for s in comp.body:
                if s.kind == "export":
                    ns.exports.update(s.ch)
                else:
                    self.stmt(s)
        finally:
            self.ns_stack.pop()
            self.comp_stack.pop()
            self.scope, self.prefix, self.prefix_floor, self.frame, self.in_loop, self.piece = saved
        return ns, eref, frame

    def component_default(self, comp, name, node):
        for p in comp.params:
            if p.ch[0] == name:
                if p.ch[2] is None:
                    self.fail("E220", f"parameter `{name}` of `{comp.name}` has no default", node)
                with self.scoped(Scope()):
                    try:
                        return self.coerce(self.ev(p.ch[2], words=p.ch[1].ch[0] == "enum"), p.ch[1], "default", node)
                    except OdlError as exc:
                        if exc.code == "E200":
                            self.fail("E220", f"the default of `{name}` uses another parameter", node)
                        raise
        self.fail("E220", f"component `{comp.name}` has no parameter `{name}`", node)

    # ---- linework of a piece -----------------------------------------------------
    def outline_parts(self, panel):
        """The outline split at hinge ends: a list of (segment, hinge or None, tooled)."""
        tol = self.tol
        hs = [h for h in panel.piece.hinges if h.a is panel or h.b is panel]
        out = []
        for s in panel.outline:
            cuts = []
            for h in hs:
                for g in list(h.segs) + list(h.full):
                    part = _overlap(s, g, tol)
                    if part is not None:
                        for p in (part.p0, part.p1):
                            t = s.param_of(p, tol)
                            if t is not None:
                                cuts.append(t)
            for part in split_at(s, cuts):
                if part.length() <= 1e-9:
                    continue
                mid = part.point(0.5)
                on = next((h for h in hs if point_on_path(h.segs, mid, tol)), None)
                untooled = on is None and any(point_on_path(h.full, mid, tol) for h in hs)
                out.append((part, on, not untooled))
        return out

    def linework(self, piece):
        """Every tooled line of a piece as (kind name, segments, label)."""
        items = []
        for p in piece.panels:
            for seg, on, tooled in self.outline_parts(p):
                if on is None and tooled:
                    items.append(((seg.kind or K.CUT).name, [seg], f"the outline of `{p.name}`"))
            for hole, hname in zip(p.holes, p.hole_names):
                items.append(("cut", hole, f"`{hname}`" if hname else f"a hole in `{p.name}`"))
        for h in piece.hinges:
            items.append((h.kind.name, h.segs, f"hinge `{h.name}`"))
        for ln in piece.lines:
            if ln.removed in ("hole", "notch"):
                continue
            items.append((ln.kind.name, ln.segs, f"`{ln.name}`"))
        return items

    def chains(self, items, kind):
        """Group the lines of one kind that connect end to end."""
        # `fold_line` stands for every kind that can be a hinge (3.6)
        wanted = K.FOLDING if kind == "fold_line" else (kind,)
        mine = [it for it in items if it[0] in wanted]
        parent = list(range(len(mine)))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        ends = [(it[1][0].p0, it[1][-1].p1) for it in mine]
        grid = {}
        cell = max(self.tol * 4, 1e-6)
        for i, (a, b) in enumerate(ends):
            for p in (a, b):
                kx, ky = int(math.floor(p[0] / cell)), int(math.floor(p[1] / cell))
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        for j, q in grid.get((kx + dx, ky + dy), []):
                            if dist(p, q) <= self.tol:
                                parent[find(i)] = find(j)
                grid.setdefault((kx, ky), []).append((i, p))
        groups = {}
        for i, it in enumerate(mine):
            groups.setdefault(find(i), []).append(it)
        out = []
        for g in groups.values():
            geom = MultiLineString([linestring_of(it[1]) for it in g])
            labels = sorted({it[2] for it in g})
            out.append((geom, labels))
        return out

    def min_gap(self, piece, ka, kb):
        items = self.linework(piece)
        ca, cb = self.chains(items, ka), self.chains(items, kb)
        best, pair = math.inf, None
        for i, (ga, la) in enumerate(ca):
            for j, (gb, lb) in enumerate(cb):
                if ka == kb and j <= i:
                    continue
                d = ga.distance(gb)
                if d <= self.tol:
                    continue
                if d < best:
                    best, pair = d, (la[0] if len(la) == 1 else la[0] + " and others",
                                     lb[0] if len(lb) == 1 else lb[0] + " and others")
        return best, pair

    # ---- built-in rules (5.9) ----------------------------------------------------
    def verify_rules(self):
        tol = self.tol
        for piece in self.pieces:
            panels = piece.panels
            # connected fold graph
            idx = {id(p): i for i, p in enumerate(panels)}
            root = list(range(len(panels)))

            def find(i):
                while root[i] != i:
                    root[i] = root[root[i]]
                    i = root[i]
                return i
            for h in piece.hinges:
                root[find(idx[id(h.a)])] = find(idx[id(h.b)])
            # overlap
            boxes = [p.poly().bounds for p in panels]
            for i in range(len(panels)):
                for j in range(i + 1, len(panels)):
                    a, b = boxes[i], boxes[j]
                    if a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1]:
                        continue
                    pa, pb = panels[i].poly(), panels[j].poly()
                    area = pa.intersection(pb).area
                    if area > tol * min(pa.length, pb.length) * 0.5 + tol * tol:
                        self.fail("E302", f"panels `{panels[i].name}` and `{panels[j].name}` overlap in the flat "
                                  f"({V.fmt_num(area, 3)} mm2)", panels[j].node,
                                  entities=[panels[i].name, panels[j].name], values={"area": round(area, 3)})
            for h in piece.hinges:
                for s in h.segs:
                    for t in (0.0, 0.25, 0.5, 0.75, 1.0):
                        pt = s.point(t)
                        for pan in (h.a, h.b):
                            if not point_on_path(pan.outline, pt, tol * 2):
                                self.fail("E304", f"hinge `{h.name}` does not lie on the boundary of panel "
                                          f"`{pan.name}`", h.node, entities=[h.name, pan.name])
            groups = {find(i) for i in range(len(panels))}
            if len(groups) > 1:
                first = find(0)
                loose = [p.name for i, p in enumerate(panels) if find(i) != first]
                self.fail("E305", f"the fold graph of piece `{piece.name}` is not connected: no hinge leads to "
                          f"`{loose[0]}`", self.panels[loose[0]].node, entities=loose)
        for piece in self.pieces:
            items = self.linework(piece)
            cuts = [linestring_of(it[1]) for it in items if it[0] == "cut"]
            cut_geom = unary_union(cuts) if cuts else None
            for p in piece.panels:
                for seg, on, tooled in self.outline_parts(p):
                    if on is None and tooled and seg.kind is not None and not seg.kind.is_cut:
                        self.warn("W320", f"a free outline segment of `{p.name}` has the kind `{seg.kind.name}`",
                                  p.node, entities=[p.name])
                        break
            region = unary_union([Polygon(loop_points(p.shape0.segs)) for p in piece.panels]).buffer(tol) \
                if piece.panels else None
            for ln in piece.lines:
                if ln.removed is not None:
                    continue
                ls = linestring_of(ln.segs)
                if ln.panel is not None and region is not None and not region.contains(ls):
                    self.warn("W310", f"line `{ln.name}` drawn in `{ln.panel.name}` leaves the piece", ln.node,
                              entities=[ln.name])
                if ln.kind.can_fold and cut_geom is not None:
                    hit = ls.intersection(cut_geom)
                    a, b = Point(ln.segs[0].p0), Point(ln.segs[-1].p1)
                    pts = [g for g in getattr(hit, "geoms", [hit]) if not g.is_empty]
                    if any((g.distance(a) > tol and g.distance(b) > tol) or g.length > tol for g in pts) \
                            and not ln.closed:
                        self.warn("W321", f"line `{ln.name}` of kind `{ln.kind.name}` crosses a cut line", ln.node,
                                  entities=[ln.name])
            for nk in piece.nicks:
                best = None
                pt = Point(nk.at)
                for kind, segs, label in items:
                    if kind == "cut" and linestring_of(segs).distance(pt) <= tol:
                        best = label
                        break
                if best is None:
                    self.fail("E330", f"the nick at ({V.fmt_num(nk.at[0])}, {V.fmt_num(nk.at[1])}) is not on a "
                              "`cut` line", nk.node)
                nk.on = self.nick_owner(piece, nk.at)

    def nick_owner(self, piece, at):
        for p in piece.panels:
            for s in p.outline:
                if s.param_of(at, self.tol) is not None:
                    if s.edge is not None:
                        e = p.edges[s.edge]
                        if e.name:
                            return f"{p.name}.{e.name}"
                        if e.type == "line":
                            d = unit(sub(e.p1, e.p0))
                            n = (d[1], -d[0])
                            for nm, w in (("top", (0, 1)), ("bottom", (0, -1)), ("left", (-1, 0)), ("right", (1, 0))):
                                if n[0] * w[0] + n[1] * w[1] >= math.cos(math.radians(1.0)):
                                    return f"{p.name}.{nm}"
                    return p.name
        for ln in piece.lines:
            if ln.kind.is_cut and any(s.param_of(at, self.tol) is not None for s in ln.segs):
                return ln.name
        return None

    # ---- checks and outputs ------------------------------------------------------
    def run_deferred(self):
        saved = (self.scope, self.piece, self.frame, self.prefix, self.prefix_floor)
        self.in_check = True
        for what, node, scope, piece, frame, prefix, floor in self.deferred:
            self.scope, self.piece, self.frame, self.prefix, self.prefix_floor = scope, piece, frame, prefix, floor
            if piece is None and len(self.pieces) == 1:
                self.piece = self.pieces[0]
            for s in (scope,):
                # outputs evaluated so far are visible through the shared OutputRef objects
                pass
            try:
                if what == "check":
                    self.run_check(node)
                else:
                    self.run_output(node)
            except OdlError as exc:
                if exc.diagnostic.line is None:
                    exc.diagnostic.line, exc.diagnostic.column = node.line, node.col
                self.diags.append(exc.diagnostic)
                self.failed = True
        gap = self.process.get("min_cut_fold_gap")
        if gap is not None:
            for piece in self.pieces:
                d, pair = self.min_gap(piece, "cut", "fold_line")
                if d < gap - self.tol:
                    self.diags.append(Diagnostic(
                        "E250", f"check failed: min_gap(cut, fold_line) >= {V.fmt_num(gap)}mm in piece `{piece.name}` "
                        f"(process `min_cut_fold_gap`): {V.fmt_num(d, 3)}mm"
                        + (f" between {pair[0]} and {pair[1]}" if pair else ""), piece.node,
                        values={"left": f"{V.fmt_num(d, 3)}mm", "right": f"{V.fmt_num(gap)}mm"}))
                    self.failed = True
        self.in_check = False
        self.scope, self.piece, self.frame, self.prefix, self.prefix_floor = saved

    def run_check(self, node):
        cond, msg = node.ch
        self.last_gap = None
        ok = self.ev_bool(cond, "the condition of `check`")
        if ok:
            return
        text = self.ev(msg).text if msg is not None else self.text_of(cond)
        values = self.sides(cond) or {"condition": self.text_of(cond)}
        detail = ""
        if "left" in values:
            detail = f" (left side: {values['left']}, right side: {values['right']})"
        if self.last_gap:
            values["between"] = list(self.last_gap)
            detail += f" between {self.last_gap[0]} and {self.last_gap[1]}"
        self.diags.append(Diagnostic("E250", f"check failed: {text}{detail}", node, values=values))
        self.failed = True

    def run_output(self, node):
        name, expr, label, attrs = node.ch
        v = self.ev(expr)
        ref = self.scope.lookup(name)
        if isinstance(ref, OutputRef):
            ref.value = v
        if not isinstance(v, (Q, bool, LString, Word)):
            self.fail("E203", f"an output is a number, a quantity, a bool or a string, got {V.type_name(v)}", node)
        entry = {"value": self.to_json(v), "type": V.type_name(v) if not isinstance(v, Word) else "string"}
        if label is not None:
            entry["label"] = self.ev(label).to_json()
        self.outputs_out[name] = entry
