"""The ODL processor: evaluates a design into its resolved dieline (chapter 11).

    from odl_lang import resolve
    result = resolve(source, params={"L": 120})       # a dict in the JSON form of 11.3

The processor implements Level 1: parameters, expressions, materials, panels (free,
attached to an edge or to part of one, paths, shape functions), hinges, splits, merges,
groups and mirror, components on an edge and at a point, loops and conditions, drawn
lines with holes and notches, texts, dimensions, nicks, wraps, requirements, checks,
outputs and foldings as data. Foldings are recorded, not verified (Level 2), and free
values and relations (Level 3) are refused with E264.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Any, Optional
import posixpath
import threading

from lark import Lark, Token, Tree

from . import geometry as g
from .geometry import Frame, Seg
from .model import (Axis, Bounds, Dimension, EdgeInfo, EdgeRef, ExtendVal, Hinge, Line, Namespace, Nick,
                    Panel, PathVal, Piece, ShapeVal, Text, edge_by_direction, edge_by_label, new_edge_id)
from .values import (ANG, AREA, FOLDING_KINDS, LEN, NUM, TIME, UNITS, Kind, LStr, OdlError, Pt, Q, Tup, Word,
                     dim_name, json_value, kind_class, ANNOTATION, MARKING, TOOLING)

VALUE_TOKENS = {"NAME", "NUMBER", "STRING", "CMP_OP", "MUL_OP"}
ROLES = {"wall", "base", "flap", "closure", "tuck", "dust", "glue", "lock", "gusset", "partition", "turn_in"}
KNOWN_KINDS = TOOLING | MARKING | ANNOTATION
MAX_PASSES = 10000


def _parser() -> Lark:
    from . import grammar_text
    global _PARSER
    try:
        return _PARSER
    except NameError:
        _PARSER = Lark(grammar_text(), parser="lalr", lexer="basic", maybe_placeholders=False,
                       propagate_positions=True, keep_all_tokens=True)
        return _PARSER


def nodes(t: Tree) -> list:
    """Children that carry meaning: subtrees and value tokens, no keywords or punctuation."""
    return [c for c in t.children if isinstance(c, Tree) or (isinstance(c, Token) and c.type in VALUE_TOKENS)]


def kws(t: Tree) -> set:
    return {str(c) for c in t.children if isinstance(c, Token) and c.type not in VALUE_TOKENS}


def tok(t) -> str:
    """The text of a NAME-like node: a token, or an any_name / target tree of one token."""
    if isinstance(t, Token):
        return str(t)
    if isinstance(t, Tree) and len(t.children) == 1:
        return tok(t.children[0])
    raise OdlError("E100", "a name was expected", t)


def is_tree(t, data: str) -> bool:
    return isinstance(t, Tree) and t.data == data


@dataclass
class PathExpr:
    """A path not yet placed: its coordinates are read in the frame where it is used."""

    tree: Tree
    scope: "Scope"


@dataclass
class Face:
    panel: str
    face: str


@dataclass
class CompDef:
    name: str
    params: list            # (name, type tree, default tree or None)
    on: Optional[str]
    body: list
    exports: list
    module: str = ""        # the import prefix its body resolves component names in ("" or "alias.")
    file: Optional[str] = None


DEFAULT_TOL = 0.01
_RESOLVE_LOCK = threading.RLock()

# Limits on imports (2.1): the number of files and the size of each.
MAX_IMPORTED_FILES = 64
MAX_IMPORTED_BYTES = 1_000_000


@dataclass
class Scope:
    ev: "Evaluator"
    parent: Optional["Scope"] = None
    vars: dict = field(default_factory=dict)
    prefix: str = ""
    isolated: bool = False
    frame: Frame = g.IDENTITY          # instance frame: directions, extents
    tframe: Frame = g.IDENTITY         # current frame: coordinate tuples
    piece: Optional[Piece] = None
    words: bool = False                # unknown names read as words (attribute values)

    def child(self, **kw) -> "Scope":
        base = dict(ev=self.ev, parent=self, prefix=self.prefix, frame=self.frame, tframe=self.tframe,
                    piece=self.piece, words=self.words)
        base.update(kw)
        return Scope(**base)

    def set(self, name: str, value) -> None:
        self.vars[name] = value


class Evaluator:
    def __init__(self, source: str, params: dict | None = None, materials: dict | None = None,
                 design: str | None = None, files=None, path: str = "main.odl"):
        self.source = source
        # Imported files: a mapping of paths to texts, or a function from a path to its text (None
        # when it cannot be read). Paths are relative to the working directory, with "/".
        self.files = files
        self.path = posixpath.normpath(path)
        self.imported: dict[str, str] = {}       # path -> text of every file read
        self.imported_designs: set[str] = set()  # qualified names of designs of imported files
        self._file_stack: list[Optional[str]] = []
        self.supplied = dict(params or {})
        self.supplied_materials = dict(materials or {})
        self.want_design = design
        self.diagnostics: list[dict] = []
        self.pieces: list[Piece] = []
        self.piece_by_name: dict[str, Piece] = {}
        self.panels: dict[str, Panel] = {}
        self.hinges: dict[str, Hinge] = {}
        self.lines: dict[str, Line] = {}
        self.texts: dict[str, Text] = {}
        self.dims: dict[str, Dimension] = {}
        self.namespaces: dict[str, Namespace] = {}
        self.order: list[str] = []              # declaration order of panels, for families
        self.components: dict[str, CompDef] = {}
        self.materials: dict[str, dict] = {}
        self.tables: dict[str, dict] = {}
        self.meta: dict = {}
        self.drawing = {"units": "mm", "drawn_side": "inside", "precision": 0.001, "tolerance": 0.01}
        self.process: dict = {}
        self.param_info: dict = {}
        self.outputs: dict = {}
        self.words: set = set(KNOWN_KINDS) | ROLES | {"all", "defaults", "inside", "outside", "x", "y", "any",
                                                      "none", "center", "start", "end"}
        self.deferred: list = []                # checks and outputs, evaluated on the finished geometry
        self.foldings_src: list = []
        self.foldings: list = []
        self.passes = 0
        self.design_name = ""
        self.design_title = None
        self.version = "0.6"
        self.failed = False
        self.walls_cuts: list = []

    # ---- diagnostics -------------------------------------------------------------
    def diag(self, code: str, message: str, node=None, severity: str | None = None, entities=None) -> None:
        d = {"code": code, "severity": severity or ("error" if code.startswith("E") else "warning"),
             "message": message}
        line = getattr(getattr(node, "meta", None), "line", None) if node is not None else None
        if line:
            d["line"] = line
            d["column"] = node.meta.column
        file = getattr(getattr(node, "meta", None), "odl_file", None) if node is not None else None
        file = file or (self._file_stack[-1] if self._file_stack else None)
        if file:
            d["file"] = file
        if entities:
            d["entities"] = entities
        self.diagnostics.append(d)

    # ---- entry -------------------------------------------------------------------
    def run(self) -> dict:
        from . import SyntaxProblem, check
        problems = check(self.source)
        if problems:
            p = problems[0]
            self.diagnostics.append({k: v for k, v in {"code": p.code, "severity": "error", "message": p.message,
                                                       "line": p.line, "column": p.column}.items() if v is not None})
            return self.result(valid=False)
        tree = _parser().parse(self.source)
        try:
            self.load(tree)
        except OdlError as err:
            self.failed = True
            d = {"code": err.code, "severity": "error", "message": err.message}
            if err.file:
                d["file"] = err.file
            if err.line:
                d["line"], d["column"] = err.line, err.column
            if err.entities:
                d["entities"] = err.entities
            self.diagnostics.append(d)
        return self.result(valid=not self.failed and not any(d["severity"] == "error" for d in self.diagnostics))

    def load(self, tree: Tree) -> None:
        version = next(tree.find_data("version_decl"))
        self.version = str(nodes(version)[0])
        designs = []
        for item in nodes(tree):
            if is_tree(item, "component"):
                self.define_component(item)
            elif is_tree(item, "design"):
                designs.append(item)
            elif is_tree(item, "import_stmt"):
                self.load_import(item, self.path, "", [self.path])
        if not designs:
            raise OdlError("E204", "the file holds no design")
        design = designs[0]
        if self.want_design:
            for d in designs:
                if tok(nodes(d)[0]) == self.want_design:
                    design = d
        self.eval_design(design)

    # ---- imports (2.1) -----------------------------------------------------------------
    def read_file(self, path: str) -> Optional[str]:
        if self.files is None:
            return None
        if callable(self.files):
            return self.files(path)
        return self.files.get(path)

    def load_import(self, item: Tree, importer: str, prefix: str, chain: list) -> None:
        from . import check
        ch = nodes(item)
        spec, alias = self.string_value(ch[0]), tok(ch[1])
        path = posixpath.normpath(posixpath.join(posixpath.dirname(importer), spec))
        if spec.startswith("/") or path == ".." or path.startswith("../"):
            raise OdlError("E102", f"the import \"{spec}\" is outside the working directory", item)
        if path in chain:
            raise OdlError("E102", "imports form a cycle: " + " -> ".join(chain[chain.index(path):] + [path]), item)
        text = self.imported.get(path)
        if text is None:
            text = self.read_file(path)
            if text is None:
                raise OdlError("E102", f"the import \"{spec}\" cannot be read ({path})", item)
            if len(self.imported) >= MAX_IMPORTED_FILES:
                raise OdlError("E240", f"more than {MAX_IMPORTED_FILES} imported files", item)
            if len(text.encode("utf-8")) > MAX_IMPORTED_BYTES:
                raise OdlError("E240", f"the import \"{spec}\" is larger than {MAX_IMPORTED_BYTES} bytes", item)
            self.imported[path] = text
        problems = check(text)
        if problems:
            p = problems[0]
            err = OdlError(p.code, p.message)
            err.file, err.line, err.column = path, p.line, p.column
            raise err
        tree = _parser().parse(text)
        for st in tree.iter_subtrees():
            st.meta.odl_file = path
        module = prefix + alias + "."
        for sub in nodes(tree):
            if is_tree(sub, "import_stmt"):
                self.load_import(sub, path, module, chain + [path])
            elif is_tree(sub, "component"):
                self.define_component(sub, module, path)
            elif is_tree(sub, "design"):
                self.imported_designs.add(module + tok(nodes(sub)[0]))

    def qualified(self, t) -> str:
        """The dotted name of a component call: `tuck` or `closures.tuck`."""
        if isinstance(t, Token):
            return str(t)
        if is_tree(t, "member"):
            return ".".join(self.qualified(c) for c in nodes(t))
        if isinstance(t, Tree) and len(nodes(t)) == 1:
            return self.qualified(nodes(t)[0])
        raise OdlError("E203", "`use` takes a component call", t)

    def string_value(self, t) -> str:
        return _unquote(str(t))

    # ---- the design ----------------------------------------------------------------
    def eval_design(self, d: Tree) -> None:
        items = nodes(d)
        self.design_name = tok(items[0])
        body = items[1:]
        if body and is_tree(body[0], "lstring"):
            self.design_title = self.lstring(body[0])
            body = body[1:]
        root = Scope(self)
        # meta, drawing and process are read first (2.2)
        for it in body:
            if is_tree(it, "meta"):
                self.meta = self.attrs(nodes(it)[0], root.child(words=True))
            elif is_tree(it, "drawing"):
                self.drawing.update(self.attrs(nodes(it)[0], root.child(words=True)))
                for key in ("precision", "tolerance"):      # lengths, read in millimetres
                    if isinstance(self.drawing.get(key), Q):
                        self.drawing[key] = self.drawing[key].v
                g.TOL = float(self.drawing.get("tolerance", 0.01))
            elif is_tree(it, "process"):
                self.process = self.attrs(nodes(it)[0], root.child(words=True))
        # enum values are words
        for it in body:
            if is_tree(it, "param"):
                ty = next(c for c in nodes(it) if is_tree(c, "type"))
                for e in ty.find_data("enum_item"):
                    self.words.add(tok(nodes(e)[0]))
        self.root = root
        for it in body:
            if is_tree(it, "param"):
                self.eval_param(it, root)
        if self.failed:
            return
        # Materials (and the tables they read) are bound before the drawn values, which may read them (3.3).
        for it in body:
            if is_tree(it, "table"):
                self.eval_table(it, root)
            elif is_tree(it, "material"):
                self.eval_material(it, root)
        self.draw_params(root)
        for name, info in self.param_info.items():
            sw = info.pop("_show_when", None)
            if sw is not None:
                info["shown"] = bool(self.ev(sw, root))
        has_pieces = any(is_tree(it, ("piece")) or is_tree(it, "wrap") for it in body)
        for it in body:
            if is_tree(it, ("meta")) or is_tree(it, "drawing") or is_tree(it, "process") or is_tree(it, "param") \
                    or is_tree(it, "material") or is_tree(it, "table"):
                continue
            self.stmt(it, root, top=True)
        if not self.pieces:
            raise OdlError("E204", "the design resolves to no piece")
        self.verify()
        for kind, tree, scope in self.deferred:
            try:
                if kind == "check":
                    self.eval_check(tree, scope)
                else:
                    self.eval_output(tree, scope)
            except OdlError as err:
                self.diag(err.code, err.message, tree)
        for tree, scope in self.foldings_src:
            try:
                self.foldings.append(self.eval_folding(tree, scope))
            except OdlError as err:
                self.diag(err.code, err.message, tree)

    def current_piece(self, scope: Scope, node=None) -> Piece:
        if scope.piece is not None:
            return scope.piece
        if "blank" not in self.piece_by_name:
            if self.pieces:
                raise OdlError("E205", "geometry beside `piece` blocks: put it in a piece", node)
            p = Piece("blank")
            if len(self.materials) == 1:
                p.material = next(iter(self.materials))
            self.add_piece(p)
        return self.piece_by_name["blank"]

    def add_piece(self, p: Piece) -> None:
        if p.name in self.piece_by_name:
            raise OdlError("E200", f"the piece `{p.name}` is declared twice")
        self.pieces.append(p)
        self.piece_by_name[p.name] = p

    # ---- parameters, materials, tables ------------------------------------------------
    def eval_param(self, t: Tree, scope: Scope) -> None:
        ch = nodes(t)
        name = tok(ch[0])
        ty = ch[1]
        type_name = tok(nodes(ty)[0])
        enum_values = [(tok(nodes(e)[0]), self.lstring(nodes(e)[1]) if len(nodes(e)) > 1 else None)
                       for e in ty.find_data("enum_item")]
        default = self.ev(ch[2], scope)
        rest = ch[3:]
        # `drawn at <expr>` (3.3): the expression after the keywords, evaluated later.
        drawn = None
        raw = t.children
        for i, c in enumerate(raw):
            if isinstance(c, Token) and str(c) == "drawn" and i + 2 < len(raw):
                drawn = raw[i + 2]
        if drawn is not None:
            rest = [c for c in rest if c is not drawn]
        lo = hi = None
        label = None
        attrs = {}
        bounds = [c for c in rest if is_tree(c, "bound")]
        if bounds:
            lo = self.bound(bounds[0], scope)
            hi = self.bound(bounds[1], scope)
        for c in rest:
            if is_tree(c, "lstring"):
                label = self.lstring(c)
            elif is_tree(c, "attr_block"):
                for a in nodes(c):
                    key = tok(nodes(a)[0])
                    if key == "show_when":
                        attrs["_show_when"] = nodes(a)[1]
                    else:
                        attrs[key] = self.attr_value(nodes(a)[1], scope.child(words=True))
        def valid(value):
            if type_name == "int" and isinstance(value, Q) and not value.is_int:
                raise OdlError("E201", f"`{name}` is an int; {value!r} is not", t)
            if type_name == "enum" and isinstance(value, Word) and value.name not in [e[0] for e in enum_values]:
                raise OdlError("E201", f"`{value.name}` is not a value of `{name}`", t)
            tol = float(self.drawing.get("tolerance", 0.01))
            if isinstance(value, Q):
                if lo is not None and value.cmp(lo, tol) < 0 or hi is not None and value.cmp(hi, tol) > 0:
                    lo_s = repr(lo) if lo is not None else "*"
                    hi_s = repr(hi) if hi is not None else "*"
                    raise OdlError("E201", f"`{name}` = {value!r} is outside its range {lo_s}..{hi_s}", t)
            return value

        value = valid(default)
        if name in self.supplied:
            # A wrong override is reported, and the other parameters are still read, so the
            # result lists every parameter with its default; nothing is drawn (11.4).
            try:
                value = valid(self.coerce(self.supplied[name], type_name, enum_values, name, t))
            except OdlError as err:
                self.diag(err.code, err.message, t)
                self.failed = True
        scope.set(name, value)
        info: dict = {"value": json_value(value), "type": type_name}
        if label is not None:
            info["label"] = label.to_json()
        if bounds:
            info["range"] = [json_value(lo) if lo is not None else None, json_value(hi) if hi is not None else None]
        if enum_values:
            info["values"] = [{"name": n, **({"label": l.to_json()} if l else {})} for n, l in enum_values]
        if "role" in attrs:
            info["role"] = json_value(attrs.pop("role"))
        if "group" in attrs:
            info["group"] = json_value(attrs.pop("group"))
        if "step" in attrs:
            info["step"] = json_value(attrs.pop("step"))
        if "_show_when" in attrs:
            info["_show_when"] = attrs.pop("_show_when")
        if attrs:
            info["attributes"] = json_value(attrs)
        info["default"] = json_value(default)
        if drawn is not None:
            info["_drawn"] = (drawn, lo, hi, type_name, t)
        self.param_info[name] = info

    def draw_params(self, scope: Scope) -> None:
        """11.1 step 3: every `drawn at` reads the bound values; then each parameter takes its drawn value."""
        pending = [(n, info.pop("_drawn")) for n, info in self.param_info.items() if "_drawn" in info]
        tol = float(self.drawing.get("tolerance", 0.01))
        drawn_values = {}
        for name, (expr, lo, hi, type_name, node) in pending:
            v = self.ev(expr, scope)
            bound = scope.vars[name]
            if isinstance(bound, Q):
                if not isinstance(v, Q) or v.d != bound.d:
                    raise OdlError("E203", f"`{name}` is drawn at a value of another type", node)
                if type_name == "int" and not v.is_int:
                    raise OdlError("E203", f"`{name}` is an int; it is drawn at {v!r}", node)
                if lo is not None and v.cmp(lo, tol) < 0 or hi is not None and v.cmp(hi, tol) > 0:
                    lo_s = repr(lo) if lo is not None else "*"
                    hi_s = repr(hi) if hi is not None else "*"
                    raise OdlError("E201", f"`{name}` is drawn at {v!r}, outside its range {lo_s}..{hi_s}", node)
                differs = abs(v.v - bound.v) > (tol if v.d == LEN else 1e-9)
            else:
                if type(v) is not type(bound):
                    raise OdlError("E203", f"`{name}` is drawn at a value of another type", node)
                if isinstance(v, Word) and isinstance(bound, Word):
                    values = [x["name"] for x in self.param_info[name].get("values", [])]
                    if values and v.name not in values:
                        raise OdlError("E201", f"`{name}` is drawn at `{v.name}`, which is not one of its values", node)
                    differs = v.name != bound.name
                else:
                    differs = v != bound
            drawn_values[name] = v
            self.param_info[name]["drawn"] = json_value(v)
            if differs:
                self.diag("W201", f"`{name}` is drawn at {self._show(v)} (given {self._show(bound)})", node)
        for name, v in drawn_values.items():
            scope.set(name, v)

    @staticmethod
    def _show(v) -> str:
        if isinstance(v, Word):
            return v.name
        if isinstance(v, bool):
            return "true" if v else "false"
        return repr(v)

    def bound(self, t: Tree, scope: Scope):
        c = t.children[0]
        if isinstance(c, Token) and c.type == "MUL_OP":
            return None
        return self.ev(c, scope)

    def coerce(self, v, type_name: str, enum_values, name: str, node) -> Any:
        if type_name == "bool":
            if isinstance(v, str):
                return v.lower() in ("true", "1", "yes", "on")
            return bool(v)
        if type_name == "enum":
            return Word(str(v))
        if type_name == "string":
            return LStr(str(v))
        if isinstance(v, str):
            # a written value: "120mm", "90deg", or a plain number
            try:
                tok_ = Token("NUMBER", v.strip())
                return self.number(tok_)
            except Exception:
                raise OdlError("E201", f"`{name}`: cannot read `{v}`", node) from None
        d = {"length": LEN, "angle": ANG, "time": TIME}.get(type_name, NUM)
        return Q(float(v), d)

    def eval_material(self, t: Tree, scope: Scope) -> None:
        ch = nodes(t)
        name, label = tok(ch[0]), tok(ch[1])
        attrs = self.attrs(ch[2], scope.child(words=True)) if len(ch) > 2 else {}
        attrs_q = {}
        if len(ch) > 2:
            for a in nodes(ch[2]):
                attrs_q[tok(nodes(a)[0])] = self.attr_value(nodes(a)[1], scope.child(words=True))
        for k, v in (self.supplied_materials.get(name) or {}).items():
            attrs_q[k] = Q(float(v), LEN) if isinstance(v, (int, float)) and k in ("caliper", "bend_radius") else (
                Word(v) if isinstance(v, str) else v)
        cal = attrs_q.get("caliper")
        if isinstance(cal, Q) and cal.v < 0:
            raise OdlError("E201", f"the caliper of `{name}` is {cal!r}; it must be at least 0mm", t)
        mat = {"_name": name, "_class": label, **attrs_q}
        self.materials[name] = mat
        scope.set(name, mat)

    def eval_table(self, t: Tree, scope: Scope) -> None:
        ch = nodes(t)
        name = tok(ch[0])
        rows = {}
        for a in nodes(ch[1]):
            key = tok(nodes(a)[0])
            val = nodes(a)[1]
            rows[key] = self.attrs(val, scope.child(words=True)) if is_tree(val, "attr_block") else self.ev(val, scope)
        self.tables[name] = rows
        scope.set(name, rows)

    # ---- attributes and strings -----------------------------------------------------
    def attrs(self, block: Tree, scope: Scope, fixed=()) -> dict:
        out = {}
        for a in nodes(block):
            ch = nodes(a)
            key, value = tok(ch[0]), ch[1]
            # A fixed word wins over a declaration of the same name (2.6).
            if key in fixed and isinstance(value, Token) and value.type == "NAME":
                out[key] = Word(str(value))
            else:
                out[key] = self.attr_value(value, scope)
        return out

    def attr_value(self, t, scope: Scope):
        if is_tree(t, "attr_block"):
            return self.attrs(t, scope)
        return self.ev(t, scope.child(words=True) if not scope.words else scope)

    def lstring(self, t: Tree) -> LStr:
        ch = t.children
        s = LStr(_unquote(next(c for c in ch if isinstance(c, Token) and c.type == "STRING")))
        for lang in t.find_data("lang"):
            parts = nodes(lang)
            tag_tree = parts[0]
            tag = "".join(str(x) for x in tag_tree.scan_values(lambda v: isinstance(v, Token)))
            tag = _unquote(tag) if tag.startswith('"') else tag
            s.translations[tag] = _unquote(str(parts[1]))
        return s

    # ---- statements -------------------------------------------------------------------
    def stmt(self, t: Tree, scope: Scope, top: bool = False) -> None:
        data = t.data
        if data == "let":
            ch = nodes(t)
            v = self.ev(ch[1], scope)
            if isinstance(v, PathExpr):
                v = self.realize_path(v.tree, v.scope, scope.tframe)
            scope.set(tok(ch[0]), v)
        elif data == "material":
            self.eval_material(t, scope)
        elif data == "table":
            self.eval_table(t, scope)
        elif data == "require":
            ch = nodes(t)
            ok = self.cond(ch[0], scope)
            if not ok:
                msg = self.lstring(ch[1]).text if len(ch) > 1 else "a requirement is not met"
                raise OdlError("E202", msg, t)
        elif data == "check":
            self.deferred.append(("check", t, scope))
        elif data == "output":
            self.deferred.append(("output", t, scope))
        elif data == "piece":
            self.eval_piece(t, scope)
        elif data == "wrap":
            self.eval_wrap(t, scope)
        elif data == "panel":
            self.eval_panel(t, scope)
        elif data == "hinge":
            self.eval_hinge(t, scope)
        elif data == "split":
            self.eval_split(t, scope)
        elif data == "merge":
            self.eval_merge(t, scope)
        elif data == "draw":
            self.eval_draw(t, scope)
        elif data == "text":
            self.eval_text(t, scope)
        elif data == "dimension":
            self.eval_dimension(t, scope)
        elif data == "nick":
            self.eval_nick(t, scope)
        elif data == "group":
            self.eval_group(t, scope)
        elif data == "mirror":
            self.eval_mirror(t, scope)
        elif data == "use":
            self.eval_use(t, scope)
        elif data == "for_stmt":
            self.eval_for(t, scope, lambda item, sc: self.stmt(item, sc))
        elif data == "if_stmt":
            self.eval_if(t, scope, lambda item, sc: self.stmt(item, sc))
        elif data == "folding":
            self.foldings_src.append((t, scope))
        elif data in ("free", "relate"):
            raise OdlError("E264", "free values and relations need a Level 3 processor; this one is Level 1", t)
        elif data in ("meta", "drawing", "process", "param"):
            pass
        else:
            raise OdlError("E205", f"`{data}` is not allowed here", t)

    def eval_for(self, t: Tree, scope: Scope, body_fn) -> None:
        ch = nodes(t)
        var = tok(ch[0])
        if "in" in kws(t) and len([c for c in t.children if isinstance(c, Token) and str(c) == ".."]) == 1:
            lo = self.ev(ch[1], scope)
            hi = self.ev(ch[2], scope)
            body = ch[3:]
            if not (isinstance(lo, Q) and isinstance(hi, Q) and lo.is_int and hi.is_int):
                raise OdlError("E203", "the bounds of a loop are integers", t)
            items = [Q(float(i)) for i in range(int(round(lo.v)), int(round(hi.v)) + 1)]
        else:
            seq = self.ev(ch[1], scope)
            if not isinstance(seq, list):
                raise OdlError("E203", "a loop runs over a range or a list", t)
            items = seq
            body = ch[2:]
        for item in items:
            self.passes += 1
            if self.passes > MAX_PASSES:
                raise OdlError("E240", f"more than {MAX_PASSES} loop passes", t)
            inner = scope.child()
            inner.set(var, item)
            for b in body:
                body_fn(b, inner)

    def eval_if(self, t: Tree, scope: Scope, body_fn) -> None:
        ch = nodes(t)
        cond = self.cond(ch[0], scope)
        children = list(t.children)
        # split the children at the `else` keyword
        else_idx = next((i for i, c in enumerate(children) if isinstance(c, Token) and str(c) == "else"), None)
        then_part = [c for c in (children[:else_idx] if else_idx is not None else children)[1:]
                     if isinstance(c, Tree)]
        then_part = then_part[1:] if then_part and then_part[0] is ch[0] else then_part
        if cond:
            for b in then_part:
                body_fn(b, scope)
        elif else_idx is not None:
            for b in [c for c in children[else_idx + 1:] if isinstance(c, Tree)]:
                if b.data == t.data:
                    self.eval_if(b, scope, body_fn)
                else:
                    body_fn(b, scope)

    def eval_piece(self, t: Tree, scope: Scope) -> None:
        ch = nodes(t)
        name = tok(ch[0])
        p = Piece(name)
        rest = ch[1:]
        if rest and is_tree(rest[0], "lstring"):
            p.title = self.lstring(rest[0]).to_json()
            rest = rest[1:]
        if "of" in kws(t):
            p.material = tok(rest[0])
            rest = rest[1:]
        elif len(self.materials) == 1:
            p.material = next(iter(self.materials))
        self.add_piece(p)
        inner = scope.child(piece=p)
        for it in rest:
            if is_tree(it, "attr"):
                k = tok(nodes(it)[0])
                p.attrs[k] = self.attr_value(nodes(it)[1], inner.child(words=True))
            else:
                self.stmt(it, inner)

    # ---- names --------------------------------------------------------------------------
    def target(self, t: Tree, scope: Scope, prefix: bool = True) -> str:
        parts = t.children
        out = ""
        i = 0
        while i < len(parts):
            c = parts[i]
            if isinstance(c, Token) and c.type == "NAME":
                out += str(c)
            elif isinstance(c, Token) and str(c) == ".":
                out += "."
            elif isinstance(c, Token) and str(c) == "[":
                out += "[" + self.key(self.ev(parts[i + 1], scope)) + "]"
                i += 2
            i += 1
        return (scope.prefix + out) if prefix else out

    def key(self, v) -> str:
        if isinstance(v, Q):
            return str(int(round(v.v))) if v.is_int else f"{v.v:g}"
        if isinstance(v, (Panel, Hinge, Line, Piece, Namespace)):
            return v.name.rsplit(".", 1)[-1] if False else _short(v.name)
        if isinstance(v, Word):
            return v.name
        if isinstance(v, LStr):
            return v.text
        if isinstance(v, bool):
            return "true" if v else "false"
        return str(json_value(v))

    def declare_check(self, name: str, node) -> None:
        if name in self.panels and self.panels[name].alive or name in self.lines or name in self.texts \
                or name in self.dims or name in self.namespaces:
            raise OdlError("E200", f"`{name}` is declared twice", node)

    def find_entity(self, qname: str):
        p = self.panels.get(qname)
        if p is not None:
            if not p.alive:
                return _Dead(qname)
            return p
        if qname in self.namespaces:
            return self.namespaces[qname]
        if qname in self.lines:
            return self.lines[qname]
        if qname in self.hinges:
            return self.hinges[qname]
        if qname in self.texts:
            return self.texts[qname]
        if qname in self.dims:
            return self.dims[qname]
        if qname in self.piece_by_name:
            return self.piece_by_name[qname]
        if qname in self._exported_values:
            return self._exported_values[qname]
        fam =[n for n in self.order if n.startswith(qname + "[") and "]" in n[len(qname):]
               and n.index("]", len(qname)) == len(n) - 1 and self.panels[n].alive]
        if fam:
            return [self.panels[n] for n in fam]
        return None

    def lookup(self, name: str, scope: Scope, node=None):
        s = scope
        while s is not None:
            if name in s.vars:
                return s.vars[name]
            ent = self.find_entity(s.prefix + name)
            if ent is not None:
                if isinstance(ent, _Dead):
                    raise OdlError("E200", f"`{ent.name}` is no longer a panel (split or merged)", node)
                return ent
            if s.isolated:
                break
            s = s.parent
        else:
            ent = self.find_entity(name)
            if ent is not None and not isinstance(ent, _Dead):
                return ent
        if name in self.piece_by_name:
            return self.piece_by_name[name]
        if scope.words or name in self.words:
            return Word(name)
        raise OdlError("E200", f"`{name}` is not declared", node)

    # ---- expressions --------------------------------------------------------------------
    def number(self, t: Token) -> Q:
        s = str(t)
        for u in ("mm", "cm", "deg", "rad", "pt", "in", "m", "s", "%"):
            if s.endswith(u) and s[: -len(u)].replace(".", "").isdigit():
                f, d = UNITS[u]
                return Q(float(s[: -len(u)]) * f, d)
        v = float(s)
        return Q(v, NUM, literal_zero=(v == 0))

    def cond(self, t, scope: Scope) -> bool:
        v = self.ev(t, scope)
        if not isinstance(v, bool):
            raise OdlError("E203", "a condition must be a bool", t)
        return v

    def ev(self, t, scope: Scope):
        if isinstance(t, Token):
            if t.type == "NUMBER":
                return self.number(t)
            if t.type == "NAME":
                return self.lookup(str(t), scope, t)
            if t.type == "STRING":
                return LStr(_unquote(str(t)))
            raise OdlError("E100", f"unexpected `{t}`", t)
        d = t.data
        ch = nodes(t)
        if d == "lstring":
            return self.lstring(t)
        if d == "atom":
            return self.ev(ch[0], scope)
        if d == "true":
            return True
        if d == "false":
            return False
        if d == "any_name":
            return self.lookup(tok(t), scope, t)
        if d == "if_expr":
            return self.ev(ch[1], scope) if self.cond(ch[0], scope) else self.ev(ch[2], scope)
        if d == "or_expr":
            return any(self.cond(c, scope) for c in ch)
        if d == "and_expr":
            return all(self.cond(c, scope) for c in ch)
        if d == "not_op":
            return not self.cond(ch[0], scope)
        if d == "cmp":
            return self.compare(self.ev(ch[0], scope), str(ch[1]), self.ev(ch[2], scope), t)
        if d == "sum":
            acc = self.ev(t.children[0], scope)
            i = 1
            while i < len(t.children):
                op = str(t.children[i])
                rhs = self.ev(t.children[i + 1], scope)
                acc = self.arith(acc, op, rhs, t, scope)
                i += 2
            return acc
        if d == "term":
            acc = self.ev(t.children[0], scope)
            i = 1
            while i < len(t.children):
                op = str(t.children[i])
                rhs = self.ev(t.children[i + 1], scope)
                acc = self.arith(acc, op, rhs, t, scope)
                i += 2
            return acc
        if d == "neg":
            v = self.ev(ch[0], scope)
            if isinstance(v, Q):
                return -v
            if isinstance(v, Tup):
                return Tup([-x for x in v.items])
            raise OdlError("E203", "only a number or a tuple can be negated", t)
        if d == "pair":
            a, b = self.ev(ch[0], scope), self.ev(ch[1], scope)
            return self.hinges_between(a, b, t)
        if d == "at_expr":
            e = self.ev(ch[0], scope)
            pos = self.ev(ch[1], scope)
            return self.at_position(e, pos, scope, t)
        if d == "member":
            base = self.ev(ch[0], scope)
            return self.member(base, tok(ch[1]), scope, t, ch[0])
        if d == "index":
            return self.index(ch[0], ch[1], scope, t)
        if d == "call":
            return self.call(t, scope)
        if d == "tuple":
            return Tup([self.ev(c, scope) for c in ch])
        if d == "list":
            return [self.ev(c, scope) for c in ch]
        if d == "path":
            return PathExpr(t, scope)
        if d in ("bound",):
            return self.bound(t, scope)
        raise OdlError("E100", f"cannot evaluate `{d}`", t)

    def compare(self, a, op: str, b, node) -> bool:
        if isinstance(a, Q) and isinstance(b, Q):
            try:
                c = a.cmp(b, float(self.drawing.get("tolerance", 0.01)))
            except OdlError as e:
                raise OdlError(e.code, e.message, node) from None
            return {"==": c == 0, "!=": c != 0, "<": c < 0, ">": c > 0, "<=": c <= 0, ">=": c >= 0}[op]
        if op in ("==", "!="):
            eq = _same_value(a, b)
            return eq if op == "==" else not eq
        raise OdlError("E203", f"cannot compare these values with `{op}`", node)

    def arith(self, a, op: str, b, node, scope: Scope):
        try:
            if isinstance(a, Q) and isinstance(b, Q):
                return {"+": a.__add__, "-": a.__sub__, "*": a.__mul__, "/": a.__truediv__}[op](b)
            if isinstance(a, Pt) and isinstance(b, Tup) and op in "+-":
                v = scope.tframe.vec(self.xy(b, node))
                k = 1 if op == "+" else -1
                return Pt(a.x + k * v[0], a.y + k * v[1])
            if isinstance(a, Tup) and isinstance(b, Pt) and op == "+":
                v = scope.tframe.vec(self.xy(a, node))
                return Pt(b.x + v[0], b.y + v[1])
            if isinstance(a, Pt) and isinstance(b, Pt) and op == "-":
                v = scope.tframe.inv().vec((a.x - b.x, a.y - b.y))
                return Tup([Q(v[0], LEN), Q(v[1], LEN)])
            if isinstance(a, Tup) and isinstance(b, Tup) and op in "+-":
                return Tup([self.arith(x, op, y, node, scope) for x, y in zip(a.items, b.items)])
            if isinstance(a, Tup) and isinstance(b, Q) and op in "*/":
                return Tup([self.arith(x, op, b, node, scope) for x in a.items])
            if isinstance(a, Q) and isinstance(b, Tup) and op == "*":
                return Tup([self.arith(a, op, x, node, scope) for x in b.items])
        except OdlError as e:
            raise OdlError(e.code, e.message, node) from None
        raise OdlError("E203", f"`{op}` cannot combine these values", node)

    def xy(self, v, node=None) -> g.Point:
        """Coordinates of a tuple in millimetres (plain numbers are millimetres, as in the solved profile)."""
        if isinstance(v, Tup) and len(v.items) == 2:
            out = []
            for x in v.items:
                if not isinstance(x, Q) or x.d not in (LEN, NUM):
                    raise OdlError("E203", "a point is a pair of lengths", node)
                out.append(x.v)
            return (out[0], out[1])
        raise OdlError("E203", "a point was expected", node)

    def point(self, v, frame: Frame, node=None) -> g.Point:
        """A value as a position in the piece frame; a tuple is read in `frame`."""
        if isinstance(v, Pt):
            return v.xy
        if isinstance(v, Tup):
            return frame.pt(self.xy(v, node))
        raise OdlError("E203", "a point was expected", node)

    def local_point(self, v, frame: Frame, node=None) -> g.Point:
        """A value as coordinates in `frame`."""
        if isinstance(v, Pt):
            return frame.inv().pt(v.xy)
        return self.xy(v, node)

    def length(self, v, node=None, allow_num: bool = True) -> float:
        if isinstance(v, Q) and (v.d == LEN or (allow_num and v.d == NUM)):
            return v.v
        raise OdlError("E203", f"a length was expected, found {v!r}", node)

    def angle(self, v, node=None) -> float:
        if isinstance(v, Q) and (v.d == ANG or (v.d == NUM and v.v == 0)):
            return v.v
        raise OdlError("E203", f"an angle was expected, found {v!r}", node)

    def at_position(self, e, pos, scope: Scope, node) -> Pt:
        if isinstance(e, EdgeRef):
            L = e.length(scope.frame)
            d = self._pos_along(pos, L, node)
            return Pt(*e.at(scope.frame, d))
        if isinstance(e, Hinge):
            segs = e.segs
            L = e.length()
            d = self._pos_along(pos, L, node)
            acc = 0.0
            for s in segs:
                if d <= acc + s.length() + 1e-12:
                    return Pt(*s.at((d - acc) / s.length()))
                acc += s.length()
            return Pt(*segs[-1].p1)
        if isinstance(e, Line):
            L = sum(s.length() for s in e.segs)
            d = self._pos_along(pos, L, node)
            acc = 0.0
            for s in e.segs:
                if d <= acc + s.length() + 1e-12:
                    return Pt(*s.at((d - acc) / s.length()))
                acc += s.length()
        raise OdlError("E203", "`@` measures along an edge, a hinge or a line", node)

    def _pos_along(self, pos, L: float, node) -> float:
        if isinstance(pos, Q) and pos.d == LEN:
            return pos.v
        if isinstance(pos, Q) and pos.d == NUM:
            return pos.v * L
        raise OdlError("E203", "a position along an edge is a length, a number or a percentage", node)

    def hinges_between(self, a, b, node) -> list:
        if not isinstance(a, Panel) or not isinstance(b, Panel):
            raise OdlError("E203", "`~` takes two panels", node)
        hs = [h for h in self.hinges.values() if set(h.panels) == {a.name, b.name}]
        if not hs:
            raise OdlError("E220", f"no hinge joins `{a.name}` and `{b.name}`", node)
        return hs

    def index(self, base_t, idx_t, scope: Scope, node):
        key_v = self.ev(idx_t, scope)
        # a family of indexed entities: name[key]
        name = self.syntax_name(base_t, scope)
        if name is not None:
            k = self.key(key_v)
            s = scope
            while s is not None:
                ent = self.find_entity(f"{s.prefix}{name}[{k}]")
                if ent is not None and not isinstance(ent, _Dead):
                    return ent
                if s.isolated:
                    break
                s = s.parent
            ent = self.find_entity(f"{name}[{k}]")
            if ent is not None and not isinstance(ent, _Dead):
                return ent
        base = self.ev(base_t, scope)
        if isinstance(base, dict):
            k = self.key(key_v)
            if k in base:
                return base[k]
            raise OdlError("E220", f"`{k}` is not a row of the table", node)
        if isinstance(base, list) and isinstance(key_v, Q) and key_v.is_int:
            i = int(round(key_v.v))
            if 0 <= i < len(base):
                return base[i]
        raise OdlError("E220", f"`{name or 'value'}[{self.key(key_v)}]` matches nothing", node)

    def syntax_name(self, t, scope: Scope) -> Optional[str]:
        """The qualified name a syntax tree spells, when it spells one: a, a.b, a[k].b."""
        if isinstance(t, Token) and t.type == "NAME":
            return str(t)
        if is_tree(t, "any_name"):
            return tok(t)
        if is_tree(t, "member"):
            ch = nodes(t)
            base = self.syntax_name(ch[0], scope)
            if base is None:
                return None
            # the base may be a namespace written bare inside a group or instance
            return f"{self._ns_name(base, scope)}.{tok(ch[1])}"
        if is_tree(t, "index"):
            ch = nodes(t)
            base = self.syntax_name(ch[0], scope)
            if base is None:
                return None
            return f"{base}[{self.key(self.ev(ch[1], scope))}]"
        return None

    def _ns_name(self, name: str, scope: Scope) -> str:
        try:
            v = self.lookup(name.split(".")[0].split("[")[0], scope)
        except OdlError:
            return name
        if isinstance(v, Namespace) and "." not in name:
            return v.name
        return name

    def member(self, base, name: str, scope: Scope, node, base_t=None):
        fr = scope.frame
        if isinstance(base, Namespace):
            ent = self.find_entity(f"{base.name}.{name}")
            if ent is None or isinstance(ent, _Dead):
                raise OdlError("E220", f"`{base.name}.{name}` matches nothing", node)
            return ent
        if isinstance(base, Panel):
            return self.panel_member(base, name, scope, node)
        if isinstance(base, (EdgeRef,)):
            if name == "length":
                return Q(base.length(fr), LEN)
            if name == "chord":
                return Q(g.dist(base.start(fr), base.end(fr)), LEN)
            if name == "start":
                return Pt(*base.start(fr))
            if name == "end":
                return Pt(*base.end(fr))
            if name == "mid":
                return Pt(*base.at(fr, base.length(fr) / 2))
            if name == "curved":
                return base.curved
            if name == "turn_in":
                ent = self.find_entity(f"{base.panel.name}.{base.label}.turn_in")
                if ent is not None:
                    return ent
            raise OdlError("E220", f"an edge has no `{name}`", node)
        if isinstance(base, list) and base and all(isinstance(h, Hinge) for h in base) and len(base) == 1:
            base = base[0]
        if isinstance(base, Hinge):
            if name == "length":
                return Q(base.length(), LEN)
            if name == "chord":
                return Q(g.dist(base.segs[0].p0, base.segs[-1].p1), LEN)
            if name == "start":
                return Pt(*base.segs[0].p0)
            if name == "end":
                return Pt(*base.segs[-1].p1)
            if name == "curved":
                return base.curved
            if name == "kind":
                return Word(base.kind.name)
            raise OdlError("E220", f"a hinge has no `{name}`", node)
        if isinstance(base, Line):
            if name == "length":
                return Q(sum(s.length() for s in base.segs), LEN)
            if name == "start":
                return Pt(*base.segs[0].p0)
            if name == "end":
                return Pt(*base.segs[-1].p1)
            if name == "kind":
                return Word(base.kind.name)
            if name == "area" and base.closed:
                return Q(abs(g.signed_area(base.segs)), AREA)
            raise OdlError("E220", f"a line has no `{name}`", node)
        if isinstance(base, dict):
            if name in base:
                return base[name]
            if "_class" in base:
                if name == "caliper":
                    raise OdlError("E204", f"the material `{base['_name']}` has no caliper", node)
                if name == "name":
                    return LStr(base["_name"])
            raise OdlError("E220", f"no attribute `{name}`", node)
        if isinstance(base, Bounds):
            vals = {"width": base.x_max - base.x_min, "height": base.y_max - base.y_min, "x_min": base.x_min,
                    "y_min": base.y_min, "x_max": base.x_max, "y_max": base.y_max}
            if name in vals:
                return Q(vals[name], LEN)
            if name == "center":
                return Pt((base.x_min + base.x_max) / 2, (base.y_min + base.y_max) / 2)
            raise OdlError("E220", f"bounds have no `{name}`", node)
        if isinstance(base, Pt):
            lp = scope.tframe.inv().pt(base.xy)
            if name == "x":
                return Q(lp[0], LEN)
            if name == "y":
                return Q(lp[1], LEN)
        if isinstance(base, Tup) and name in ("x", "y"):
            return base.items[0 if name == "x" else 1]
        if isinstance(base, list) and base and isinstance(base[0], Panel):
            # a family name followed by a member: the member of every item
            return [self.member(b, name, scope, node) for b in base]
        if isinstance(base, Piece):
            if name == "name":
                return LStr(base.name)
            b = base.bbox()
            return self.member(Bounds(*b), name, scope, node)
        raise OdlError("E220", f"`.{name}` matches nothing here", node)

    def panel_member(self, p: Panel, name: str, scope: Scope, node):
        fr = scope.frame
        e = edge_by_label(p, name)
        if e is not None:
            return e
        if name in ("top", "bottom", "left", "right"):
            try:
                return edge_by_direction(p, fr, name)
            except OdlError as err:
                raise OdlError(err.code, err.message, node) from None
        if name in ("width", "height", "center"):
            declared = [s for info in p.edges.values() for s in info.segs]
            loc = g.bbox_of(g.transform_all(declared, fr.inv()))
            if name == "width":
                return Q(loc[2] - loc[0], LEN)
            if name == "height":
                return Q(loc[3] - loc[1], LEN)
            return Pt(*fr.pt(((loc[0] + loc[2]) / 2, (loc[1] + loc[3]) / 2)))
        if name == "origin":
            return Pt(*p.frame.origin)
        if name == "depth":
            if p.depth is None:
                raise OdlError("E220", f"`{p.name}` is not an attached panel and has no depth", node)
            return Q(p.depth, LEN)
        if name == "area":
            return Q(p.area(), AREA)
        if name in ("inside", "outside"):
            return Face(p.name, name)
        if name == "piece":
            return p.piece
        if name == "role":
            return Word(p.role or "")
        if name == "name":
            return LStr(p.name)
        ent = self.find_entity(f"{p.name}.{name}")
        if ent is not None:
            return ent
        raise OdlError("E220", f"`{p.name}` has no edge or property `{name}`", node)

    # ---- function calls --------------------------------------------------------------------
    def call_args(self, t: Tree, scope: Scope) -> tuple[list, dict, list]:
        pos, named, nodes_ = [], {}, []
        for a in nodes(t)[1:]:
            ach = nodes(a)
            if len(ach) == 2:
                named[tok(ach[0])] = self.ev(ach[1], scope)
            else:
                pos.append(self.ev(ach[0], scope))
                nodes_.append(ach[0])
        return pos, named, nodes_

    def call(self, t: Tree, scope: Scope):
        fn_t = nodes(t)[0]
        name = tok(fn_t) if isinstance(fn_t, Token) or is_tree(fn_t, "any_name") else None
        if name is None:
            raise OdlError("E203", "only functions and shapes can be called", t)
        if name in self.components:
            raise OdlError("E205", f"the component `{name}` is placed with `use`", t)
        pos, named, _ = self.call_args(t, scope)
        tol = float(self.drawing.get("tolerance", 0.01))

        def q(i):
            v = pos[i]
            if not isinstance(v, Q):
                raise OdlError("E203", f"`{name}` takes numbers", t)
            return v

        if name in ("min", "max"):
            vals = pos[0] if len(pos) == 1 and isinstance(pos[0], list) else pos
            best = vals[0]
            for v in vals[1:]:
                c = v.cmp(best, tol)
                if (name == "min" and c < 0) or (name == "max" and c > 0):
                    best = v
            return best
        if name == "clamp":
            x, lo, hi = q(0), q(1), q(2)
            if x.cmp(lo, tol) < 0:
                return lo
            if x.cmp(hi, tol) > 0:
                return hi
            return x
        if name == "abs":
            return Q(abs(q(0).v), q(0).d)
        if name == "sqrt":
            x = q(0)
            if x.v < 0:
                raise OdlError("E210", "sqrt of a negative value", t)
            return Q(math.sqrt(x.v), tuple(c // 2 for c in x.d))
        if name == "hypot":
            a, b = q(0), q(1)
            return Q(math.hypot(a.v, b.v), a.d)
        if name in ("floor", "ceil", "round"):
            x = q(0)
            f = {"floor": math.floor, "ceil": math.ceil, "round": round}[name]
            if len(pos) > 1:
                step = q(1).v
                return Q(f(x.v / step) * step, x.d)
            return Q(float(f(x.v)), x.d)
        if name == "mod":
            a, b = q(0), q(1)
            if b.v == 0:
                raise OdlError("E210", "mod by zero", t)
            return Q(math.fmod(a.v, b.v), a.d)
        if name in ("sin", "cos", "tan"):
            x = q(0)
            rad = math.radians(x.v) if x.d == ANG else x.v
            return Q(getattr(math, name)(rad))
        if name in ("asin", "acos", "atan"):
            x = q(0)
            try:
                return Q(math.degrees(getattr(math, name)(x.v)), ANG)
            except ValueError:
                raise OdlError("E210", f"`{name}` outside its domain", t) from None
        if name == "atan2":
            return Q(math.degrees(math.atan2(q(0).v, q(1).v)), ANG)
        if name == "len":
            v = pos[0]
            if isinstance(v, list):
                return Q(float(len(v)))
            if isinstance(v, LStr):
                return Q(float(len(v.text)))
            raise OdlError("E203", "`len` takes a list or a string", t)
        if name == "distance":
            a = self.point(pos[0], scope.tframe, t)
            b = self.point(pos[1], scope.tframe, t)
            return Q(g.dist(a, b), LEN)
        if name == "bounds":
            if pos:
                p = pos[0]
                if isinstance(p, Piece):
                    return Bounds(*p.bbox())
                if isinstance(p, Panel):
                    return Bounds(*g.bbox_of(p.outline))
                raise OdlError("E203", "`bounds` takes a piece", t)
            piece = scope.piece or (self.pieces[0] if len(self.pieces) == 1 else None)
            if piece is None:
                if "blank" in self.piece_by_name:
                    piece = self.piece_by_name["blank"]
                else:
                    raise OdlError("E221", "`bounds()` without a piece in a design with several pieces", t)
            return Bounds(*piece.bbox())
        if name == "axis":
            p = self.point(pos[0], scope.tframe, t)
            a = self.angle(pos[1], t)
            d = scope.tframe.vec((math.cos(math.radians(a)), math.sin(math.radians(a))))
            return Axis(p, d)
        if name == "min_gap":
            return self.min_gap(pos, t)
        if name in ("panel_at", "hinge_at"):
            p = self.point(pos[0], scope.tframe, t)
            if name == "panel_at":
                for pn in self.panels.values():
                    if pn.alive and g.point_in_loop(p, pn.outline):
                        return pn
            else:
                for h in self.hinges.values():
                    if any(g.on_seg(p, s) for s in h.segs):
                        return h
            raise OdlError("E220", f"`{name}` finds nothing at that point", t)
        if name in ("rect", "circle", "ellipse", "slot", "polygon"):
            return self.shape(name, pos, named, t)
        if name == "extend":
            return self.extend(pos, named, t)
        raise OdlError("E200", f"`{name}` is not a function", t)

    def pair(self, v, node, kind="length") -> tuple[float, float]:
        if v is None:
            return (0.0, 0.0)
        conv = self.length if kind == "length" else self.angle
        if isinstance(v, Tup):
            return (conv(v.items[0], node), conv(v.items[1], node))
        x = conv(v, node)
        return (x, x)

    def extend(self, pos, named, node) -> ExtendVal:
        if not pos:
            raise OdlError("E204", "`extend` needs a depth", node)
        return ExtendVal(
            depth=self.length(pos[0], node),
            inset=self.pair(named.get("inset"), node),
            taper=self.pair(named.get("taper"), node, "angle"),
            round=self.pair(named.get("round"), node),
            chamfer=self.pair(named.get("chamfer"), node),
        )

    def shape(self, name: str, pos, named, node) -> ShapeVal:
        L = lambda i: self.length(pos[i], node)
        if name == "rect":
            w, h = L(0), L(1)
            if w <= 0 or h <= 0:
                raise OdlError("E303", "a rectangle needs a positive width and height", node)
            origin = named.get("origin")
            ox, oy = (-w / 2, -h / 2) if isinstance(origin, Word) and origin.name == "center" else (0.0, 0.0)
            pts = [(ox, oy), (ox + w, oy), (ox + w, oy + h), (ox, oy + h)]
            segs = [g.line(pts[i], pts[(i + 1) % 4]) for i in range(4)]
            r = self.length(named["round"], node) if "round" in named else 0.0
            c = self.length(named["chamfer"], node) if "chamfer" in named else 0.0
            if r > min(w, h) / 2 + g.TOL or c > min(w, h) / 2 + g.TOL:
                raise OdlError("E303", "a corner of a rectangle is larger than half its shorter side", node)
            if r > 0 or c > 0:
                segs = _round_closed(segs, [r] * 4 if r > 0 else [0] * 4, [c] * 4 if c > 0 and r == 0 else [0] * 4)
            return ShapeVal(segs, True, "rect")
        if name == "circle":
            d = L(0)
            return ShapeVal(g.full_circle((0.0, 0.0), d / 2), True, "circle")
        if name == "ellipse":
            w, h = L(0), L(1)
            k = 0.5522847498
            a, b = w / 2, h / 2
            segs = [g.bezier((a, 0), (a, b * k), (a * k, b), (0, b)),
                    g.bezier((0, b), (-a * k, b), (-a, b * k), (-a, 0)),
                    g.bezier((-a, 0), (-a, -b * k), (-a * k, -b), (0, -b)),
                    g.bezier((0, -b), (a * k, -b), (a, -b * k), (a, 0))]
            return ShapeVal(segs, True, "ellipse")
        if name == "slot":
            w, h = L(0), L(1)
            if abs(w - h) <= g.TOL:
                return ShapeVal(g.full_circle((0.0, 0.0), w / 2), True, "slot")
            if w > h:
                r = h / 2
                x = w / 2 - r
                segs = [g.line((-x, -r), (x, -r)), g.Seg("arc", (x, -r), (x, r), center=(x, 0.0), ccw=True),
                        g.line((x, r), (-x, r)), g.Seg("arc", (-x, r), (-x, -r), center=(-x, 0.0), ccw=True)]
            else:
                r = w / 2
                y = h / 2 - r
                segs = [g.Seg("arc", (r, y), (-r, y), center=(0.0, y), ccw=True), g.line((-r, y), (-r, -y)),
                        g.Seg("arc", (-r, -y), (r, -y), center=(0.0, -y), ccw=True), g.line((r, -y), (r, y))]
            return ShapeVal(segs, True, "slot")
        if name == "polygon":
            n = pos[0]
            if not (isinstance(n, Q) and n.is_int and n.v >= 3):
                raise OdlError("E303", "a polygon has at least 3 sides", node)
            n = int(n.v)
            r = L(1) / 2
            pts = [(r * math.cos(math.pi / 2 + 2 * math.pi * i / n), r * math.sin(math.pi / 2 + 2 * math.pi * i / n))
                   for i in range(n)]
            return ShapeVal([g.line(pts[i], pts[(i + 1) % n]) for i in range(n)], True, "polygon")
        raise OdlError("E200", f"`{name}` is not a shape", node)

    def kind(self, t, scope: Scope, default: str | None = None) -> Kind:
        if t is None:
            return Kind(default or "crease")
        ch = nodes(t)
        name = tok(ch[0])
        args = {}
        for a in ch[1:]:
            ach = nodes(a)
            if len(ach) == 2:
                v = self.ev(ach[1], scope.child(words=True))
                args[tok(ach[0])] = json_value(v)
            else:
                raise OdlError("E230", f"arguments of the kind `{name}` are named", a)
        if name not in KNOWN_KINDS and not name.startswith("x_"):
            raise OdlError("E230", f"unknown line kind `{name}`", t)
        if name == "perf":
            args.setdefault("cut", json_value(self.process.get("perf_cut")) if "perf_cut" in self.process else None)
            args.setdefault("tie", json_value(self.process.get("perf_tie")) if "perf_tie" in self.process else None)
            if args["cut"] is None or args["tie"] is None:
                raise OdlError("E204", "a `perf` needs `cut` and `tie`, or `perf_cut` and `perf_tie` in the process", t)
        if name == "perf_crease":
            args.setdefault("cut", json_value(self.process.get("perf_cut")) if "perf_cut" in self.process else None)
            args.setdefault("crease", json_value(self.process.get("perf_crease")) if "perf_crease" in self.process else None)
            if args["cut"] is None or args["crease"] is None:
                raise OdlError("E204", "a `perf_crease` needs `cut` and `crease`", t)
        if name in ("crease", "score", "half_cut", "kiss_cut", "perf_crease"):
            args.setdefault("side", "outside")
        if name == "half_cut":
            args.setdefault("depth", 0.5)
        return Kind(name, args)

    # ---- paths -------------------------------------------------------------------------------
    def realize_path(self, t: Tree, scope: Scope, frame: Frame) -> PathVal:
        """Evaluate a path whose coordinates are read in `frame`. Returns piece-frame segments."""
        segs, closed = self.path_local(t, scope, frame)
        return PathVal(g.transform_all(segs, frame), closed, frame)

    def path_local(self, t: Tree, scope: Scope, frame: Frame) -> tuple[list[Seg], bool]:
        inner = scope.child(tframe=frame)
        items = nodes(t)
        move = items[0]
        start = self.local_point(self.ev(nodes(move)[0], inner), frame, move)
        state = {"cur": start, "segs": [], "corners": {}}
        closed = False
        for it in items[1:]:
            if is_tree(it, "close"):
                closed = True
                opts = self.seg_opts(nodes(it)[0] if nodes(it) else None, inner)
                if not g.same(state["cur"], start):
                    s = g.line(state["cur"], start, name=opts["name"], kind=opts["kind"])
                    state["segs"].append(s)
                if opts["corner"]:
                    state["corners"][len(state["segs"]) - 1] = opts["corner"]
            else:
                self.path_item(it, inner, frame, state)
        segs = state["segs"]
        if not segs:
            raise OdlError("E303", "a path needs at least one segment", t)
        if closed and not g.same(segs[-1].p1, segs[0].p0):
            raise OdlError("E301", "the path does not close", t)
        segs = self.apply_corners(segs, state["corners"], closed, t)
        return segs, closed

    def apply_corners(self, segs: list[Seg], corners: dict, closed: bool, node) -> list[Seg]:
        if not corners:
            return segs
        n = len(segs)
        # corner i sits between segs[i] and segs[i+1]
        parts: list[list[Seg]] = [[s] for s in segs]
        for i in sorted(corners):
            kind, val = corners[i]
            if val <= 1e-12:
                continue
            j = i + 1
            if j >= n:
                if not closed:
                    raise OdlError("E303", "the last segment of an open path has no corner to round", node)
                j = 0
            a, b = parts[i][-1], parts[j][0]
            try:
                fn = g.fillet_lines if kind == "fillet" else g.chamfer_lines
                a2, mid, b2 = fn(a, b, val)
            except ValueError as err:
                raise OdlError("E303", str(err), node) from None
            mid.edge = None
            mid.name = None
            parts[i][-1] = a2
            parts[i].append(mid)
            parts[j][0] = b2
        return [s for p in parts for s in p]

    def seg_opts(self, t, scope: Scope) -> dict:
        out = {"name": None, "kind": None, "corner": None}
        if t is None:
            return out
        children = t.children
        for i, c in enumerate(children):
            if is_tree(c, "target"):
                out["name"] = self.target(c, scope, prefix=False)
            elif is_tree(c, "kind_spec"):
                out["kind"] = self.kind(c, scope)
            elif is_tree(c, "corner"):
                kw = next(str(x) for x in c.children if isinstance(x, Token) and x.type not in VALUE_TOKENS)
                out["corner"] = (kw, self.length(self.ev(nodes(c)[0], scope), c))
        return out

    def path_item(self, it: Tree, scope: Scope, frame: Frame, state: dict) -> None:
        d = it.data
        ch = nodes(it)
        cur = state["cur"]
        if d == "line_to":
            p = self.local_point(self.ev(ch[0], scope), frame, it)
            opts = self.seg_opts(ch[1] if len(ch) > 1 else None, scope)
            state["segs"].append(g.line(cur, p, name=opts["name"], kind=opts["kind"]))
        elif d == "arc_to":
            p = self.local_point(self.ev(ch[0], scope), frame, it)
            shape = ch[1]
            how = next(str(x) for x in shape.children if isinstance(x, Token) and x.type not in VALUE_TOKENS)
            val = self.ev(nodes(shape)[0], scope)
            direction = next((tok(c) for c in ch if is_tree(c, "arc_dir")), None)
            large = any(is_tree(c, "large") for c in ch)
            opts = self.seg_opts(next((c for c in ch if is_tree(c, "seg_opts")), None), scope)
            try:
                if how == "radius":
                    if frame.mirrored:
                        pass
                    s = g.arc_radius(cur, p, self.length(val, it), ccw=(direction != "cw"), large=large)
                else:
                    if direction or large:
                        raise OdlError("E303", "an arc with `bulge` takes no `cw`, `ccw` or `large`", it)
                    if not isinstance(val, Q) or val.d != NUM:
                        raise OdlError("E203", "a bulge is a number", it)
                    s = g.arc_bulge(cur, p, val.v)
            except ValueError as err:
                raise OdlError("E303", str(err), it) from None
            s.name, s.kind = opts["name"], opts["kind"]
            state["segs"].append(s)
            p = s.p1
        elif d == "curve_to":
            p = self.local_point(self.ev(ch[0], scope), frame, it)
            c1 = self.local_point(self.ev(ch[1], scope), frame, it)
            c2 = self.local_point(self.ev(ch[2], scope), frame, it)
            opts = self.seg_opts(ch[3] if len(ch) > 3 else None, scope)
            s = g.bezier(cur, c1, c2, p)
            s.name, s.kind = opts["name"], opts["kind"]
            state["segs"].append(s)
        elif d == "follow":
            v = self.ev(ch[0], scope)
            if isinstance(v, PathExpr):
                v = self.realize_path(v.tree, v.scope, frame)
            if not isinstance(v, PathVal):
                raise OdlError("E203", "`follow` takes a path", it)
            segs = [replace(s) for s in v.local()]
            opts = [c for c in ch[1:] if is_tree(c, "follow_opt")]
            for o in opts:
                w = next(str(x) for x in o.children if isinstance(x, Token))
                if w == "reversed":
                    segs = [s.reversed() for s in reversed(segs)]
            for o in opts:
                w = next(str(x) for x in o.children if isinstance(x, Token))
                if w == "mirrored":
                    a, b = segs[0].p0, segs[-1].p1
                    segs = g.transform_all(segs, Frame.reflect_line(a, g.sub(b, a)))
            for o in opts:
                w = next(str(x) for x in o.children if isinstance(x, Token))
                if w == "rotate":
                    ang = self.angle(self.ev(nodes(o)[0], scope), o)
                    a = segs[0].p0
                    segs = g.transform_all(segs, Frame.translate(*a) @ Frame.rotate(ang) @ Frame.translate(-a[0], -a[1]))
            off = g.sub(cur, segs[0].p0)
            segs = g.transform_all(segs, Frame.translate(*off))
            state["segs"].extend(segs)
            p = segs[-1].p1
        elif d == "path_if":
            self.eval_if(it, scope, lambda b, sc: self.path_item(b, sc, frame, state))
            return
        elif d == "path_for":
            self.eval_for(it, scope, lambda b, sc: self.path_item(b, sc, frame, state))
            return
        else:
            raise OdlError("E100", f"unexpected `{d}` in a path", it)
        opts_tree = next((c for c in ch if is_tree(c, "seg_opts")), None)
        if d != "follow":
            corner = self.seg_opts(opts_tree, scope)["corner"] if opts_tree is not None else None
            if corner:
                state["corners"][len(state["segs"]) - 1] = corner
        state["cur"] = state["segs"][-1].p1

    # ---- panels ----------------------------------------------------------------------------
    def make_panel(self, name: str, role, segs: list[Seg], frame: Frame, piece: Piece, node,
                   attached=False, keep_labels=True) -> Panel:
        segs = g.make_ccw([replace(s) for s in segs])
        segs = g.merge_collinear(segs)
        edges = {}
        for s in segs:
            eid = new_edge_id()
            s.edge = eid
            if not keep_labels:
                s.name = None
            edges[eid] = EdgeInfo(s.name, [replace(s)])
        p = Panel(name, role, piece, segs, edges, frame, attached=attached)
        p.declared_bbox = g.bbox_of(segs)
        self.check_simple(p, node)
        return p

    def check_simple(self, p: Panel, node) -> None:
        segs = p.outline
        n = len(segs)
        if n < 2:
            if n == 1 and g.same(segs[0].p0, segs[0].p1) and segs[0].type != "line":
                return
            raise OdlError("E301", f"the outline of `{p.name}` is not closed", node)
        if not g.same(segs[-1].p1, segs[0].p0):
            raise OdlError("E301", f"the outline of `{p.name}` is not closed", node)
        for i in range(n):
            for j in range(i + 1, n):
                if j == i + 1 or (i == 0 and j == n - 1):
                    continue
                for q in g.intersections(segs[i], segs[j]):
                    raise OdlError("E301", f"the outline of `{p.name}` crosses itself near "
                                           f"({q[0]:.2f}, {q[1]:.2f})", node)

    def register_panel(self, p: Panel, node) -> None:
        self.declare_check(p.name, node)
        self.panels[p.name] = p
        if p.name in self.order:
            self.order.remove(p.name)
        self.order.append(p.name)
        p.piece.panels.append(p)

    def eval_panel(self, t: Tree, scope: Scope) -> None:
        ch = nodes(t)
        name = self.target(ch[0], scope)
        rest = ch[1:]
        role = None
        mods = [c for c in rest if is_tree(c, "attach") or is_tree(c, "placement") or is_tree(c, "attr_block")]
        exprs = [c for c in rest if c not in mods]
        if len(exprs) == 2:
            role = tok(exprs[0])
            shape_t = exprs[1]
        else:
            shape_t = exprs[0]
        attach = next((c for c in mods if is_tree(c, "attach")), None)
        placement = next((c for c in mods if is_tree(c, "placement")), None)
        attrs_t = next((c for c in mods if is_tree(c, "attr_block")), None)
        attrs = self.attrs(attrs_t, scope.child(words=True)) if attrs_t is not None else {}
        piece = self.current_piece(scope, t)
        shape = self.ev(shape_t, scope)
        if attach is not None:
            ach = nodes(attach)
            edge = self.ev(ach[0], scope)
            if not isinstance(edge, EdgeRef):
                raise OdlError("E203", "`on` takes an edge", attach)
            kw = [str(c) for c in attach.children if isinstance(c, Token) and c.type not in VALUE_TOKENS]
            rng = None
            i = 1
            if "from" in kw:
                rng = (self.ev(ach[1], scope), self.ev(ach[2], scope))
                i = 3
            kind_t = ach[i] if len(ach) > i else None
            kind = self.kind(kind_t, scope) if kind_t is not None else Kind("crease", {"side": "outside"})
            if kind.name not in FOLDING_KINDS and not kind.name.startswith("x_"):
                raise OdlError("E231", f"a `{kind.name}` cannot be a hinge", attach)
            edge = self.narrow(edge, rng, scope, attach)
            self.attach_panel(name, role, shape, edge, kind, scope, piece, t, attrs)
            return
        if isinstance(shape, ExtendVal):
            raise OdlError("E303", "`extend` needs `on`", t)
        fr = scope.frame
        if placement is not None:
            fr = self.placement_frame(placement, scope)
        if isinstance(shape, PathExpr):
            pv = self.realize_path(shape.tree, shape.scope, fr)
            segs = pv.segs
            if not pv.closed:
                raise OdlError("E301", f"the outline of `{name}` is an open path: add `close`", t)
        elif isinstance(shape, PathVal):
            segs = shape.segs
        elif isinstance(shape, ShapeVal):
            segs = g.transform_all(shape.segs, fr)
        else:
            raise OdlError("E203", "a panel needs a shape", t)
        p = self.make_panel(name, role, segs, fr, piece, t)
        p.attrs = attrs
        self.register_panel(p, t)

    def placement_frame(self, placement: Tree, scope: Scope, base: Frame | None = None) -> Frame:
        base = scope.frame if base is None else base
        ch = nodes(placement)
        at = self.local_point(self.ev(ch[0], scope.child(tframe=base)), base, placement)
        fr = base @ Frame.translate(*at)
        kw = kws(placement)
        if "rotate" in kw:
            fr = fr @ Frame.rotate(self.angle(self.ev(ch[1], scope), placement))
        if any(is_tree(c, "mirrored") for c in ch):
            fr = fr @ Frame.mirror_y()
        return fr

    def narrow(self, edge: EdgeRef, rng, scope: Scope, node) -> EdgeRef:
        if rng is None:
            return edge
        L = edge.length(scope.frame)
        a = self._pos_along(rng[0], L, node)
        b = self._pos_along(rng[1], L, node)
        if not (-g.TOL <= a < b <= L + g.TOL):
            raise OdlError("E312", f"`from {a:g} to {b:g}` is outside the edge (length {L:g} mm)", node)
        lo, _ = edge.bounds(scope.frame)
        return EdgeRef(edge.panel, edge.edge_id, edge.label, edge.segs, (lo + a, lo + b))

    def attach_panel(self, name: str, role, shape, edge: EdgeRef, kind: Kind, scope: Scope, piece: Piece,
                     node, attrs=None) -> Panel:
        fr = scope.frame
        parent = edge.panel
        hinge_segs = edge.part_segs(fr)                 # start -> end
        if not hinge_segs:
            raise OdlError("E312", "the part of the edge is empty", node)
        start, end = hinge_segs[0].p0, hinge_segs[-1].p1
        b = g.dist(start, end)
        if b <= g.TOL:
            raise OdlError("E307", "the edge has no length", node)
        u = g.unit(g.sub(end, start))
        n = edge.outward()
        # is start -> end the parent's ccw direction?
        a_ccw, b_ccw = edge.chain_ends()
        ccw_dir = g.unit(g.sub(b_ccw, a_ccw))
        start_first = g.dot(ccw_dir, u) > 0
        labels = {}
        if isinstance(shape, ExtendVal):
            if edge.curved:
                raise OdlError("E303", "`extend` needs a straight edge", node)
            e = shape
            d = e.depth
            i1, i2 = e.inset
            a1, a2 = e.taper
            P = lambda s, v: g.add(g.add(start, g.mul(u, s)), g.mul(n, v))
            q0, q1 = P(i1, 0), P(b - i2, 0)
            q2 = P(b - i2 - d * math.tan(math.radians(a2)), d)
            q3 = P(i1 + d * math.tan(math.radians(a1)), d)
            if g.dist(q0, q1) <= g.TOL or d <= 0:
                raise OdlError("E303", "the flap has no base or no depth", node)
            segs = [g.line(q0, q1, name="base"), g.line(q1, q2, name="side_b"),
                    g.line(q2, q3, name="outer"), g.line(q3, q0, name="side_a")]
            if any(e.round) or any(e.chamfer):
                if any(e.round) and any(e.chamfer):
                    raise OdlError("E303", "`round` and `chamfer` cannot both be given", node)
                rr = [0.0, e.round[1], e.round[0], 0.0]
                cc = [0.0, e.chamfer[1], e.chamfer[0], 0.0]
                segs = _round_closed(segs, rr, cc)
            hinge = [g.line(q0, q1)]
            depth = d
            # the parent's edge is split where the flap's base ends
            fr_child = None
        else:
            # a path outline in the hinge frame (5.5)
            if isinstance(shape, PathExpr):
                # origin: the end of the hinge in the parent's ccw order, read in the
                # instance frame (a mirrored frame runs the other way)
                ccw_end_is_end = start_first != fr.mirrored
                origin, other = (end, start) if ccw_end_is_end else (start, end)
                x_ax = g.unit(g.sub(other, origin))
                hframe = Frame.from_axes(origin, x_ax, n)
                local, closed = self.path_local(shape.tree, shape.scope, hframe)
                if closed:
                    raise OdlError("E310", "the outline of an attached panel has no `close`", node)
                if not (g.same(local[0].p0, (b, 0.0), g.TOL * 10) and g.same(local[-1].p1, (0.0, 0.0), g.TOL * 10)):
                    raise OdlError("E310", f"the outline of `{name}` must run from ({b:g}, 0) to (0, 0); it runs "
                                           f"from ({local[0].p0[0]:g}, {local[0].p0[1]:g}) to "
                                           f"({local[-1].p1[0]:g}, {local[-1].p1[1]:g})", node)
                segs = g.transform_all(local, hframe)
                segs[0] = replace(segs[0], p0=other)
                segs[-1] = replace(segs[-1], p1=origin)
                # close along the parent's edge, from origin back to the path start
                closing = hinge_segs if g.same(hinge_segs[0].p0, origin) else [s.reversed() for s in reversed(hinge_segs)]
                segs = segs + [replace(s, name=None, kind=None) for s in closing]
                hinge = [replace(s, name=None, kind=None) for s in hinge_segs]
                depth = max(abs(g.dot(g.sub(p, start), n)) for s in segs for p in s.flatten())
            elif isinstance(shape, PathVal):
                raise OdlError("E303", "an attached outline is written as a path in place", node)
            else:
                raise OdlError("E303", "only `extend` and `path` can be attached to an edge", node)
        child = self.make_panel(name, role, segs, Frame(), piece, node, attached=True)
        # frame: the instance frame moved to the lower-left of the declared outline
        loc = g.bbox_of(g.transform_all(child.outline, fr.inv()))
        child.frame = fr @ Frame.translate(loc[0], loc[1])
        child.depth = depth
        child.attrs = attrs or {}
        pts = [hinge[0].p0, hinge[-1].p1]
        parent.split_at(pts)
        # check overlap with other attachments on the same part of the edge
        for h in self.hinges.values():
            if parent.name in h.panels and h.kind is not None:
                for hs in h.segs:
                    for ns in hinge:
                        if hs.type == "line" and ns.type == "line" and g.collinear(hs, ns):
                            ov = _overlap_len(hs, ns)
                            if ov > g.TOL:
                                raise OdlError("E312", f"`{name}` and `{h.name}` hang from the same part of an edge",
                                               node)
        self.register_panel(child, node)
        self.add_hinge(Hinge(name, [parent.name, child.name], kind, hinge, piece), node)
        return child

    def add_hinge(self, h: Hinge, node) -> None:
        if h.name in self.hinges:
            raise OdlError("E200", f"the hinge `{h.name}` is declared twice", node)
        self.hinges[h.name] = h
        h.piece.hinges.append(h)

    def eval_hinge(self, t: Tree, scope: Scope) -> None:
        ch = nodes(t)
        name = self.target(ch[0], scope)
        pair = ch[1]
        if not is_tree(pair, "pair"):
            raise OdlError("E203", "a hinge is declared between two panels: `a ~ b`", t)
        a = self.ev(nodes(pair)[0], scope)
        b = self.ev(nodes(pair)[1], scope)
        if not isinstance(a, Panel) or not isinstance(b, Panel):
            raise OdlError("E203", "`~` takes two panels", t)
        kw = [str(c) for c in t.children if isinstance(c, Token) and c.type not in VALUE_TOKENS]
        rest = ch[2:]
        along = None
        kind_t = None
        attrs = {}
        for c in rest:
            if is_tree(c, "kind_spec"):
                kind_t = c
            elif is_tree(c, "attr_block"):
                attrs = self.attrs(c, scope.child(words=True))
            else:
                along = c
        kind = self.kind(kind_t, scope) if kind_t is not None else Kind("crease", {"side": "outside"})
        if along is not None:
            v = self.ev(along, scope)
            if isinstance(v, PathExpr):
                v = self.realize_path(v.tree, v.scope, scope.tframe)
            segs = v.segs
        else:
            segs = shared_boundary(a, b)
            if not segs:
                raise OdlError("E304", f"`{a.name}` and `{b.name}` share no boundary", t)
        pts = [p for s in segs for p in (s.p0, s.p1)]
        a.split_at(pts)
        b.split_at(pts)
        segs = _hinge_direction(segs, scope.frame)
        h = Hinge(name, [a.name, b.name], kind, segs, a.piece, attrs=attrs)
        self.add_hinge(h, t)

    def eval_split(self, t: Tree, scope: Scope) -> None:
        ch = nodes(t)
        name = self.target(ch[0], scope)
        panel = self.ev(ch[1], scope)
        if not isinstance(panel, Panel):
            raise OdlError("E203", "`split` divides a panel", t)
        path_v = self.ev(ch[2], scope)
        kind_t = next((c for c in ch[3:] if is_tree(c, "kind_spec")), None)
        targets = [c for c in ch[3:] if is_tree(c, "target")]
        right_name, left_name = self.target(targets[0], scope), self.target(targets[1], scope)
        kind = self.kind(kind_t, scope) if kind_t is not None else Kind("crease", {"side": "outside"})
        if isinstance(path_v, PathExpr):
            path_v = self.realize_path(path_v.tree, path_v.scope, panel.frame)
        if not isinstance(path_v, PathVal):
            raise OdlError("E203", "`split` needs a path", t)
        path = path_v.segs
        ps, pe = path[0].p0, path[-1].p1
        outline = []
        for s in panel.outline:
            outline.extend(g.split_at_points(s, [ps, pe]))
        i_s = next((i for i, s in enumerate(outline) if g.same(s.p0, ps, g.TOL * 5)), None)
        i_e = next((i for i, s in enumerate(outline) if g.same(s.p0, pe, g.TOL * 5)), None)
        if i_s is None or i_e is None:
            raise OdlError("E304", "the split path does not run from boundary to boundary", t)
        n = len(outline)

        def walk(i, j):
            out = []
            k = i
            while k != j:
                out.append(outline[k])
                k = (k + 1) % n
            return out

        left = walk(i_e, i_s) + [replace(s, name=None, kind=None) for s in path]
        right = walk(i_s, i_e) + [replace(s, name=None, kind=None).reversed() for s in reversed(path)]
        panel.alive = False
        parts = []
        for nm, segs in ((right_name, right), (left_name, left)):
            p = Panel(nm, panel.role, panel.piece, [], {}, panel.frame)
            segs = g.make_ccw([replace(s) for s in segs])
            for s in segs:
                if s.edge is None or s.edge not in panel.edges:
                    eid = new_edge_id()
                    s.edge = eid
                    p.edges[eid] = EdgeInfo(None, [replace(s)])
                else:
                    info = panel.edges[s.edge]
                    p.edges.setdefault(s.edge, EdgeInfo(info.label, []))
                    p.edges[s.edge].segs.append(replace(s))
            for info in p.edges.values():
                info.segs = g.merge_collinear([replace(x, name=None) for x in info.segs], closed=False)
            p.outline = segs
            p.declared_bbox = g.bbox_of(segs)
            p.attrs = dict(panel.attrs)
            parts.append(p)
            self.register_panel(p, t)
        # holes, lines and hinges go to the part they lie in
        for hn, hole in panel.holes:
            tgt = parts[0] if g.point_in_loop(hole[0].p0, parts[0].outline) else parts[1]
            tgt.holes.append((hn, hole))
        for ln in self.lines.values():
            if ln.panel == panel.name:
                ln.panel = parts[0].name if g.point_in_loop(ln.segs[0].mid(), parts[0].outline) else parts[1].name
        for h in self.hinges.values():
            if panel.name in h.panels:
                mid = h.segs[0].mid()
                tgt = parts[0] if any(g.on_seg(mid, s) for s in parts[0].outline) else parts[1]
                h.panels = [tgt.name if x == panel.name else x for x in h.panels]
        self.add_hinge(Hinge(name, [right_name, left_name], kind, _hinge_direction(path, scope.frame),
                             panel.piece), t)

    def eval_merge(self, t: Tree, scope: Scope) -> None:
        ch = nodes(t)
        name = self.target(ch[0], scope)
        rest = ch[1:]
        role = None
        attrs_t = rest[-1] if rest and is_tree(rest[-1], "attr_block") else None
        if attrs_t is not None:
            rest = rest[:-1]
        children = list(t.children)
        from_idx = next(i for i, c in enumerate(children) if isinstance(c, Token) and str(c) == "from")
        colon = any(isinstance(c, Token) and str(c) == ":" for c in children[:from_idx])
        if colon:
            role = tok(rest[0])
            rest = rest[1:]
        panels = [self.ev(c, scope) for c in rest]
        if not all(isinstance(p, Panel) for p in panels):
            raise OdlError("E315", "`merge` takes panels", t)
        names = [p.name for p in panels]
        if len(set(names)) != len(names):
            raise OdlError("E315", "a panel is named twice in `merge`", t)
        if len({id(p.piece) for p in panels}) != 1:
            raise OdlError("E315", "merged panels belong to one piece", t)
        for h in self.hinges.values():
            if len(set(h.panels) & set(names)) == 2:
                raise OdlError("E315", f"the hinge `{h.name}` joins two of the merged panels", t)
        # split collinear overlapping lines at each other's end points, then drop shared parts
        allsegs = []
        for p in panels:
            for s in p.outline:
                allsegs.append((p.name, replace(s)))
        pts = [x for _, s in allsegs for x in (s.p0, s.p1)]
        pieces_ = []
        for owner, s in allsegs:
            for part in g.split_at_points(s, pts):
                pieces_.append((owner, part))
        keep = []
        for i, (o, s) in enumerate(pieces_):
            shared = any(o2 != o and g.same_seg(s, s2) for j, (o2, s2) in enumerate(pieces_) if j != i)
            if not shared:
                keep.append(s)
        loops = g.chain(keep)
        loops = [lp for lp in loops if g.same(lp[-1].p1, lp[0].p0)]
        if len(loops) != 1:
            raise OdlError("E315" if len(loops) == 0 or len(loops) > 1 else "E301",
                           "the merged panels are not one region with one outline", t)
        segs = g.make_ccw(loops[0])
        first = panels[0]
        # edge names: kept when the whole edge lies on the new outline and is unique
        label_count: dict = {}
        for p in panels:
            for info in p.edges.values():
                if info.label:
                    label_count[info.label] = label_count.get(info.label, 0) + 1
        for s in segs:
            if s.name and (label_count.get(s.name, 0) > 1):
                s.name = None
        merged = []
        for s in segs:
            src = next((p for p in panels if s.edge in p.edges), None)
            keep_label = False
            if src is not None and s.name:
                info = src.edges[s.edge]
                keep_label = all(any(g.seg_covered_by(x, y) for y in segs) for x in info.segs)
            merged.append(replace(s, name=s.name if keep_label else None, edge=None))
        merged = g.merge_collinear(merged)
        for p in panels:
            p.alive = False
        newp = Panel(name, role or first.role, first.piece, [], {}, first.frame)
        for s in merged:
            eid = new_edge_id()
            s.edge = eid
            newp.edges[eid] = EdgeInfo(s.name, [replace(s)])
        newp.outline = merged
        newp.declared_bbox = g.bbox_of(merged)
        newp.attrs = self.attrs(attrs_t, scope.child(words=True)) if attrs_t is not None else {}
        for p in panels:
            newp.holes.extend(p.holes)
        self.register_panel(newp, t)
        for ln in self.lines.values():
            if ln.panel in names:
                ln.panel = name
        for tx in self.texts.values():
            if tx.panel in names:
                tx.panel = name
        for h in self.hinges.values():
            h.panels = [name if x in names else x for x in h.panels]
        # re-split the new outline at the hinge end points
        for h in self.hinges.values():
            if name in h.panels:
                newp.split_at([x for s in h.segs for x in (s.p0, s.p1)])

    # ---- linework -----------------------------------------------------------------------------
    def eval_draw(self, t: Tree, scope: Scope) -> None:
        ch = nodes(t)
        kind = self.kind(ch[0], scope)
        name = self.target(ch[1], scope)
        rest = ch[2:]
        panel = None
        has_in = any(isinstance(c, Token) and str(c) == "in" for c in t.children)
        if has_in:
            panel = self.ev(rest[0], scope)
            if not isinstance(panel, Panel):
                raise OdlError("E203", "`in` names a panel", t)
            rest = rest[1:]
        shape_t = rest[0]
        placement = next((c for c in rest[1:] if is_tree(c, "placement")), None)
        attrs_t = next((c for c in rest[1:] if is_tree(c, "attr_block")), None)
        attrs = self.attrs(attrs_t, scope.child(words=True)) if attrs_t is not None else {}
        base = panel.frame if panel is not None else scope.frame
        fr = self.placement_frame(placement, scope, base) if placement is not None else base
        inner = scope.child(tframe=base)
        shape = self.ev(shape_t, inner)
        if isinstance(shape, PathExpr):
            pv = self.realize_path(shape.tree, shape.scope, fr)
            segs, closed = pv.segs, pv.closed
        elif isinstance(shape, PathVal):
            segs, closed = shape.segs, shape.closed
        elif isinstance(shape, ShapeVal):
            segs, closed = g.transform_all(shape.segs, fr), shape.closed
        else:
            raise OdlError("E203", "`draw` needs a shape", t)
        piece = panel.piece if panel is not None else self.current_piece(scope, t)
        if name in self.lines:
            raise OdlError("E200", f"`{name}` is declared twice", t)
        ln = Line(name, kind, segs, closed, panel.name if panel is not None else None, piece, attrs)
        self.lines[name] = ln
        piece.lines.append(ln)
        if closed and kind.name == "cut":
            ln.removed = True
            loop = g.make_ccw(segs)
            targets = [panel] if panel is not None else [p for p in piece.live_panels()]
            removed_any = False
            for p in targets:
                if self.cut_panel(p, name, loop, t):
                    removed_any = True
            if not removed_any:
                self.diag("W310", f"the closed cut `{name}` removes nothing", t)
        elif kind.name == "cut" and panel is not None:
            for s in segs:
                for q in s.flatten(8):
                    if not g.point_in_loop(q, panel.outline) and not any(g.on_seg(q, o) for o in panel.outline):
                        raise OdlError("E311", f"the slit `{name}` leaves its panel", t)

    def cut_panel(self, p: Panel, name: str, loop: list[Seg], node) -> bool:
        outline = p.outline
        pts = []
        for a in outline:
            for b in loop:
                pts.extend(g.intersections(a, b))
        # touching at a single point does not cut
        if len(pts) < 2:
            inside = all(g.point_in_loop(s.mid(), outline) for s in loop)
            if inside:
                p.holes.append((name, [replace(s, kind=None, name=None, edge=None) for s in loop]))
                return True
            return False
        new_out = []
        for s in outline:
            new_out.extend(g.split_at_points(s, pts))
        new_loop = []
        for s in loop:
            new_loop.extend(g.split_at_points(s, pts))
        keep = [s for s in new_out if not g.point_in_loop(s.mid(), loop)]
        cuts = [replace(s, name=None, kind=None, edge=None).reversed() for s in new_loop
                if g.point_in_loop(s.mid(), outline) and not any(g.on_seg(s.mid(), o) for o in outline)]
        # protect hinges (E304)
        for h in self.hinges.values():
            if p.name in h.panels:
                for hs in h.segs:
                    for q in hs.flatten(8)[1:-1]:
                        if g.point_in_loop(q, loop):
                            raise OdlError("E304", f"the cut `{name}` removes part of the hinge `{h.name}`", node)
        loops = [lp for lp in g.chain(keep + cuts) if g.same(lp[-1].p1, lp[0].p0, g.TOL * 2)]
        if not loops:
            raise OdlError("E306", f"the cut `{name}` removes all of `{p.name}`", node)
        if len(loops) > 1:
            raise OdlError("E306", f"the cut `{name}` separates `{p.name}` into {len(loops)} regions", node)
        p.outline = g.make_ccw(loops[0])
        return True

    @property
    def annotation_format(self) -> bool:
        return int(self.version.split(".")[1]) >= 6

    def eval_text(self, t: Tree, scope: Scope) -> None:
        ch = nodes(t)
        name = self.target(ch[0], scope)
        rest = ch[1:]
        panel = None
        if any(isinstance(c, Token) and str(c) == "in" for c in t.children):
            panel = self.ev(rest[0], scope)
            rest = rest[1:]
        s = self.ev(rest[0], scope)
        if not isinstance(s, LStr):
            raise OdlError("E203", "a text needs a string", t)
        placement = next((c for c in rest[1:] if is_tree(c, "placement")), None)
        attrs_t = next((c for c in rest[1:] if is_tree(c, "attr_block")), None)
        modern = self.annotation_format
        fixed = ("anchor", "valign") if modern else ()
        attrs = self.attrs(attrs_t, scope.child(words=True), fixed) if attrs_t is not None else {}
        valign = attrs.pop("valign", None) if modern else None
        if valign is not None and (not isinstance(valign, Word) or valign.name not in ("bottom", "middle", "top")):
            raise OdlError("E203", "`valign` must be bottom, middle or top", t)
        base = panel.frame if isinstance(panel, Panel) else scope.frame
        fr = self.placement_frame(placement, scope, base) if placement is not None else base
        piece = panel.piece if isinstance(panel, Panel) else self.current_piece(scope, t)
        rot = fr.rotation
        tx = Text(name, s, fr.origin, piece, panel.name if isinstance(panel, Panel) else None, rotate=rot,
                  height=self.length(attrs.pop("height"), t) if "height" in attrs else 3.0,
                  anchor=json_value(attrs.pop("anchor", Word("center"))),
                  valign=valign.name if valign else None, mirrored=modern and fr.mirrored,
                  face=json_value(attrs.pop("face")) if "face" in attrs else None, attrs=attrs)
        self.declare_check(name, t)
        self.texts[name] = tx
        piece.texts.append(tx)

    def eval_dimension(self, t: Tree, scope: Scope) -> None:
        ch = nodes(t)
        name = self.target(ch[0], scope)
        p0 = self.point(self.ev(ch[1], scope), scope.tframe, t)
        p1 = self.point(self.ev(ch[2], scope), scope.tframe, t)
        modern = self.annotation_format
        fixed = ("along",) if modern else ()
        attrs = self.attrs(ch[3], scope.child(words=True), fixed) if len(ch) > 3 else {}
        unit = attrs.pop("unit", None) if modern else None
        digits = attrs.pop("decimals", None) if modern else None
        if unit is not None and (not isinstance(unit, LStr) or unit.text not in UNITS or UNITS[unit.text][1] != LEN
                                 or unit.translations):
            raise OdlError("E203", "`unit` must be a length unit string", t)
        if digits is not None:
            if not isinstance(digits, Q) or digits.d != NUM or not float(digits.v).is_integer():
                raise OdlError("E203", "`decimals` must be an integer", t)
            if not 0 <= digits.v <= 9:
                raise OdlError("E210", "`decimals` must be between 0 and 9", t)
        piece = self.current_piece(scope, t)
        dm = Dimension(name, p0, p1, piece,
                       decimals=int(digits.v) if digits is not None else None, unit=unit.text if unit else None,
                       offset=self.length(attrs.pop("offset"), t) if "offset" in attrs else None,
                       label=json_value(attrs.pop("label")) if "label" in attrs else None,
                       along=json_value(attrs.pop("along")) if "along" in attrs else None, attrs=attrs)
        self.declare_check(name, t)
        self.dims[name] = dm
        piece.dims.append(dm)

    def eval_nick(self, t: Tree, scope: Scope) -> None:
        ch = nodes(t)
        if json_value(self.process.get("nicks")) == "none":
            raise OdlError("E205", "the process says `nicks: none`", t)
        pos_t = ch[0]
        p = self.ev(pos_t, scope)
        on = None
        if is_tree(pos_t, "at_expr"):
            base = self.ev(nodes(pos_t)[0], scope)
            if isinstance(base, EdgeRef):
                on = f"{base.panel.name}.{base.label}"
        if not isinstance(p, Pt):
            raise OdlError("E203", "a nick sits at a point on an edge: `edge @ 50%`", t)
        attrs = self.attrs(ch[1], scope.child(words=True)) if len(ch) > 1 else {}
        w = attrs.get("width", self.process.get("nick_width"))
        if w is None:
            raise OdlError("E204", "a nick needs a width, or `nick_width` in the process", t)
        piece = self.current_piece(scope, t)
        piece.nicks.append(Nick(p.xy, self.length(w, t), on))

    # ---- groups, mirror ------------------------------------------------------------------------
    def eval_group(self, t: Tree, scope: Scope) -> None:
        ch = nodes(t)
        name = self.target(ch[0], scope)
        self.declare_check(name, t)
        self.namespaces[name] = Namespace(name, "group")
        inner = scope.child(prefix=name + ".")
        for it in ch[1:]:
            if is_tree(it, "split"):
                raise OdlError("E205", "`split` is not allowed in a group", it)
            self.stmt(it, inner)

    def eval_mirror(self, t: Tree, scope: Scope) -> None:
        ch = nodes(t)
        name = self.target(ch[0], scope)
        src = self.ev(ch[1], scope)
        if not isinstance(src, Namespace):
            raise OdlError("E203", "`mirror` reflects a group", t)
        ax = self.ev(ch[2], scope)
        if isinstance(ax, EdgeRef):
            a, b = ax.chain_ends()
            refl = Frame.reflect_line(a, g.sub(b, a))
        elif isinstance(ax, Axis):
            refl = Frame.reflect_line(ax.p, ax.d)
        else:
            raise OdlError("E203", "`about` takes an edge or `axis(point, angle)`", t)
        self.declare_check(name, t)
        self.namespaces[name] = Namespace(name, "group")
        self.reflect_namespace(src.name, name, refl, t)

    def reflect_namespace(self, old: str, new: str, refl: Frame, node) -> None:
        pre = old + "."
        ren = lambda n: new + "." + n[len(pre):] if n.startswith(pre) else n
        for ns in [n for n in self.namespaces if n.startswith(pre)]:
            self.namespaces[ren(ns)] = Namespace(ren(ns), self.namespaces[ns].kind)
        for pn in [n for n in self.order if n.startswith(pre)]:
            p = self.panels[pn]
            if not p.alive:
                continue
            segs = g.make_ccw(g.transform_all(p.outline, refl))
            q = Panel(ren(pn), p.role, p.piece, segs, {}, refl @ p.frame, attached=p.attached, depth=p.depth,
                      attrs=dict(p.attrs))
            for eid, info in p.edges.items():
                q.edges[eid] = EdgeInfo(info.label, g.make_ccw(g.transform_all(info.segs, refl))
                                        if len(info.segs) > 1 else [s.reversed() for s in
                                                                    g.transform_all(info.segs, refl)])
            q.holes = [(ren(hn), g.make_ccw(g.transform_all(h, refl))) for hn, h in p.holes]
            q.declared_bbox = g.bbox_of(q.outline)
            _relabel_sides(q)
            self.register_panel(q, node)
        for hn in [n for n in list(self.hinges) if n.startswith(pre)]:
            h = self.hinges[hn]
            segs = _hinge_direction(g.transform_all(h.segs, refl), g.IDENTITY)
            nh = Hinge(ren(hn), [ren(x) for x in h.panels], h.kind, segs, h.piece, dict(h.attrs))
            for pn in nh.panels:
                if not pn.startswith(new + "."):
                    outside = self.panels[pn]
                    if not any(g.seg_covered_by(s, o) for s in segs for o in
                               [x for info in outside.edges.values() for x in info.segs]):
                        raise OdlError("E313", f"the reflection of `{hn}` does not lie on an edge of `{pn}`", node)
                    outside.split_at([x for s in segs for x in (s.p0, s.p1)])
            self.add_hinge(nh, node)
        for ln_name in [n for n in list(self.lines) if n.startswith(pre)]:
            ln = self.lines[ln_name]
            nl = Line(ren(ln_name), ln.kind, g.transform_all(ln.segs, refl), ln.closed,
                      ren(ln.panel) if ln.panel else None, ln.piece, dict(ln.attrs))
            self.lines[nl.name] = nl
            ln.piece.lines.append(nl)
            if nl.removed or (nl.closed and nl.kind.name == "cut"):
                nl.removed = True
                if nl.panel and not nl.panel.startswith(new + "."):
                    self.cut_panel(self.panels[nl.panel], nl.name, g.make_ccw(nl.segs), node)
        for tn in [n for n in list(self.texts) if n.startswith(pre)]:
            tx = self.texts[tn]
            nt = replace(tx, name=ren(tn), at=refl.pt(tx.at), panel=ren(tx.panel) if tx.panel else None)
            if self.annotation_format:
                frame = refl @ Frame.rotate(tx.rotate)
                if tx.mirrored:
                    frame = frame @ Frame.mirror_y()
                nt.rotate, nt.mirrored = frame.rotation, frame.mirrored
            self.texts[nt.name] = nt
            tx.piece.texts.append(nt)
        for dn in [n for n in list(self.dims) if n.startswith(pre)]:
            dm = self.dims[dn]
            nd = replace(dm, name=ren(dn), p0=refl.pt(dm.p0), p1=refl.pt(dm.p1),
                         offset=-dm.offset if dm.offset is not None else None)
            self.dims[nd.name] = nd
            dm.piece.dims.append(nd)

    # ---- components ----------------------------------------------------------------------------
    def define_component(self, t: Tree, module: str = "", file: Optional[str] = None) -> None:
        ch = nodes(t)
        name = tok(ch[0])
        params, body, exports = [], [], []
        on = None
        children = list(t.children)
        rpar = next(i for i, c in enumerate(children) if isinstance(c, Token) and str(c) == ")")
        if rpar + 1 < len(children) and isinstance(children[rpar + 1], Token) and str(children[rpar + 1]) == "on":
            on = str(children[rpar + 2])
        for c in ch[1:]:
            if is_tree(c, "cparam"):
                cc = nodes(c)
                params.append((tok(cc[0]), cc[1], cc[2] if len(cc) > 2 else None))
            elif is_tree(c, "export"):
                exports.extend(tok(x) for x in nodes(c))
            elif isinstance(c, Tree):
                body.append(c)
        for ty in t.find_data("enum_item"):
            self.words.add(tok(nodes(ty)[0]))
        if module + name in self.components:
            raise OdlError("E200", f"the component `{name}` is declared twice", t)
        self.components[module + name] = CompDef(module + name, params, on, body, exports, module, file)

    def eval_use(self, t: Tree, scope: Scope, depth: int = 0) -> None:
        ch = nodes(t)
        name = self.target(ch[0], scope)
        call_t = ch[1]
        # a conditional choice of component
        while is_tree(call_t, "if_expr"):
            cc = nodes(call_t)
            call_t = cc[1] if self.cond(cc[0], scope) else cc[2]
        if not is_tree(call_t, "call"):
            raise OdlError("E203", "`use` takes a component call", t)
        cname_t = nodes(call_t)[0]
        cname = self.qualified(cname_t)
        module = self._module_stack[-1] if getattr(self, "_module_stack", None) else ""
        comp = self.components.get(module + cname)
        if comp is None:
            if module + cname in self.imported_designs:
                raise OdlError("E240", f"`{cname}` is a design: this processor does not use designs as "
                                       "components yet (7.5); declare it as a `component`", t)
            raise OdlError("E200", f"`{cname}` is not a component", t)
        if depth > 64:
            raise OdlError("E241", "components use each other without end", t)
        pos, named, _ = self.call_args(call_t, scope)
        inner_scope = Scope(self, parent=scope, prefix=name + ".", isolated=True, frame=scope.frame,
                            tframe=scope.frame, piece=scope.piece or self.current_piece(scope, t))
        for i, (pname, ptype, pdef) in enumerate(comp.params):
            if i < len(pos):
                v = pos[i]
            elif pname in named:
                v = named[pname]
            elif pdef is not None:
                v = self.ev(pdef, inner_scope)
            else:
                raise OdlError("E204", f"`{cname}` needs the argument `{pname}`", t)
            inner_scope.set(pname, v)
        rest = ch[2:]
        attach = next((c for c in rest if is_tree(c, "use_attach")), None)
        placement = next((c for c in rest if is_tree(c, "placement")), None)
        if comp.on:
            if attach is None:
                raise OdlError("E205", f"`{cname}` is an edge component: place it with `on`", t)
            ach = nodes(attach)
            edge = self.ev(ach[0], scope)
            if not isinstance(edge, EdgeRef):
                raise OdlError("E203", "`on` takes an edge", attach)
            if any(isinstance(c, Token) and str(c) == "from" for c in attach.children):
                edge = self.narrow(edge, (self.ev(ach[1], scope), self.ev(ach[2], scope)), scope, attach)
            if any(is_tree(c, "mirrored") for c in ach):
                raise OdlError("E240", "a mirrored edge component is not supported by this processor", attach)
            inner_scope.set(comp.on, edge)
        else:
            if placement is not None:
                fr = self.placement_frame(placement, scope)
                inner_scope.frame = fr
                inner_scope.tframe = fr
        self.declare_check(name, t)
        self.namespaces[name] = Namespace(name, "instance")
        self._use_stack = getattr(self, "_use_stack", [])
        if comp.name in self._use_stack:
            raise OdlError("E241", f"`{cname}` uses itself", t)
        self._use_stack.append(comp.name)
        self._module_stack = getattr(self, "_module_stack", [])
        self._module_stack.append(comp.module)
        self._file_stack.append(comp.file)
        try:
            for b in comp.body:
                self.stmt(b, inner_scope)
        except OdlError as err:
            if err.file is None and err.line is not None and comp.file is not None and \
                    not getattr(err, "_placed", False):
                err.file = comp.file
            err._placed = True
            raise
        finally:
            self._use_stack.pop()
            self._module_stack.pop()
            self._file_stack.pop()
        # exported lets (paths, values) become readable as <instance>.<name>
        for ex in comp.exports:
            if ex in inner_scope.vars and self.find_entity(f"{name}.{ex}") is None:
                v = inner_scope.vars[ex]
                self.namespaces.setdefault(name, Namespace(name, "instance"))
                self._exported_values[f"{name}.{ex}"] = v

    @property
    def _exported_values(self) -> dict:
        if not hasattr(self, "_xv"):
            self._xv = {}
        return self._xv

    # ---- wraps -----------------------------------------------------------------------------------
    def eval_wrap(self, t: Tree, scope: Scope) -> None:
        from .wrap import build_wrap
        build_wrap(self, t, scope)

    # ---- verification, checks, outputs ---------------------------------------------------------------
    def verify(self) -> None:
        for piece in self.pieces:
            live = piece.live_panels()
            # E305: connected fold graph
            if len(live) > 1:
                names = {p.name for p in live}
                adj = {n: set() for n in names}
                for h in piece.hinges:
                    a, b = h.panels
                    if a in adj and b in adj:
                        adj[a].add(b)
                        adj[b].add(a)
                seen, stack = set(), [live[0].name]
                while stack:
                    n = stack.pop()
                    if n in seen:
                        continue
                    seen.add(n)
                    stack.extend(adj[n] - seen)
                if seen != names:
                    loose = sorted(names - seen)
                    raise OdlError("E305", f"the fold graph of `{piece.name}` is not connected: "
                                           f"{', '.join(loose[:5])} not reached", entities=loose)
            # E302: overlapping panels (sampled)
            for i, a in enumerate(live):
                ba = g.bbox_of(a.outline)
                for b in live[i + 1:]:
                    bb = g.bbox_of(b.outline)
                    if ba[2] <= bb[0] + g.TOL or bb[2] <= ba[0] + g.TOL or ba[3] <= bb[1] + g.TOL or bb[3] <= ba[1] + g.TOL:
                        continue
                    if _overlap(a, b):
                        raise OdlError("E302", f"`{a.name}` and `{b.name}` overlap in the flat",
                                       entities=[a.name, b.name])

    def eval_check(self, t: Tree, scope: Scope) -> None:
        ch = nodes(t)
        ok = self.cond(ch[0], scope)
        if not ok:
            msg = self.lstring(ch[1]).text if len(ch) > 1 else "a check failed"
            self.diag("E250", msg, t)

    def eval_output(self, t: Tree, scope: Scope) -> None:
        ch = nodes(t)
        name = tok(ch[0])
        v = self.ev(ch[1], scope)
        out = {"value": json_value(v)}
        if isinstance(v, Q):
            out["type"] = {LEN: "length", ANG: "angle", NUM: "number", TIME: "time", AREA: "area"}.get(v.d, "number")
        elif isinstance(v, bool):
            out["type"] = "bool"
        for c in ch[2:]:
            if is_tree(c, "lstring"):
                out["label"] = self.lstring(c).to_json()
        self.outputs[name] = out
        scope.set(name, v)

    def min_gap(self, pos, node) -> Q:
        """Smallest distance between a chain of one kind and a chain of the other that do not touch (8.3)."""
        from .resolved import piece_json
        from .tooling import tooling_of_piece
        kinds = [p.name if isinstance(p, Word) else None for p in pos[:2]]
        if None in kinds:
            raise OdlError("E203", "`min_gap` takes two line kinds", node)
        pieces = [pos[2]] if len(pos) > 2 and isinstance(pos[2], Piece) else self.pieces

        def match(kind: str, want: str) -> bool:
            return kind == want or (want == "fold_line" and kind in FOLDING_KINDS)

        best = math.inf
        for piece in pieces:
            items = tooling_of_piece(piece_json(self, piece, rounding=False))
            A = _chains([s for k, s in items if match(k, kinds[0])])
            B = _chains([s for k, s in items if match(k, kinds[1])])
            for ca in A:
                for cb in B:
                    if ca is cb:
                        continue
                    d = min(g.seg_distance(a, b) for a in ca for b in cb)
                    if d <= g.TOL * 2:
                        continue
                    best = min(best, d)
        return Q(best, LEN)

    # ---- foldings -------------------------------------------------------------------------------------
    def eval_folding(self, t: Tree, scope: Scope) -> dict:
        from .folding import folding_json
        return folding_json(self, t, scope)

    def result(self, valid: bool) -> dict:
        from .resolved import result_json
        return result_json(self, valid)


class _Dead:
    def __init__(self, name):
        self.name = name


def _unquote(s: str) -> str:
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return s[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    return s


def _short(name: str) -> str:
    return name.split(".")[-1] if "[" not in name.split(".")[-1] else name.split(".")[-1]


def _same_value(a, b) -> bool:
    if isinstance(a, Word) and isinstance(b, Word):
        return a.name == b.name
    if isinstance(a, LStr) and isinstance(b, LStr):
        return a.text == b.text
    if isinstance(a, bool) and isinstance(b, bool):
        return a == b
    if isinstance(a, (Panel, Hinge)) and isinstance(b, (Panel, Hinge)):
        return a.name == b.name
    return a is b or a == b


def _round_closed(segs: list[Seg], radii: list[float], chamfers: list[float]) -> list[Seg]:
    """Round or chamfer the corner at the end of segs[i] of a closed outline."""
    n = len(segs)
    parts = [[s] for s in segs]
    for i in range(n):
        r, c = radii[i], chamfers[i]
        if r <= 1e-12 and c <= 1e-12:
            continue
        j = (i + 1) % n
        a, b = parts[i][-1], parts[j][0]
        try:
            a2, mid, b2 = (g.fillet_lines(a, b, r) if r > 1e-12 else g.chamfer_lines(a, b, c))
        except ValueError as err:
            raise OdlError("E303", str(err)) from None
        mid.name = None
        parts[i][-1] = a2
        parts[i].append(mid)
        parts[j][0] = b2
    return [s for p in parts for s in p]


def _chains(segs: list[Seg]) -> list[list[Seg]]:
    """Group segments into chains: linework connected end to end."""
    parent = list(range(len(segs)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, a in enumerate(segs):
        for j in range(i + 1, len(segs)):
            b = segs[j]
            if any(g.same(p, q, g.TOL * 2) for p in (a.p0, a.p1) for q in (b.p0, b.p1)):
                parent[find(i)] = find(j)
    groups: dict = {}
    for i, s in enumerate(segs):
        groups.setdefault(find(i), []).append(s)
    return list(groups.values())


def _overlap_len(a: Seg, b: Seg) -> float:
    d = g.unit(g.sub(a.p1, a.p0))
    ta = sorted([0.0, g.dot(g.sub(a.p1, a.p0), d)])
    tb = sorted([g.dot(g.sub(b.p0, a.p0), d), g.dot(g.sub(b.p1, a.p0), d)])
    return min(ta[1], tb[1]) - max(ta[0], tb[0])


def _within(x: Seg, segs: list[Seg]) -> bool:
    return any(g.seg_covered_by(x, s) or g.seg_covered_by(s, x) for s in segs)


def _hinge_direction(segs: list[Seg], fr: Frame) -> list[Seg]:
    a, b = segs[0].p0, segs[-1].p1
    inv = fr.inv()
    la, lb = inv.pt(a), inv.pt(b)
    v = g.sub(lb, la)
    fwd = la[0] <= lb[0] if abs(v[0]) >= abs(v[1]) - 1e-9 else la[1] <= lb[1]
    segs = [replace(s, name=None, kind=None, edge=None) for s in segs]
    return segs if fwd else [s.reversed() for s in reversed(segs)]


def shared_boundary(a: Panel, b: Panel) -> list[Seg]:
    out = []
    for sa in a.outline:
        for sb in b.outline:
            if sa.type == "line" and sb.type == "line" and g.collinear(sa, sb):
                d = g.unit(g.sub(sa.p1, sa.p0))
                t0, t1 = 0.0, g.dot(g.sub(sa.p1, sa.p0), d)
                u0, u1 = sorted([g.dot(g.sub(sb.p0, sa.p0), d), g.dot(g.sub(sb.p1, sa.p0), d)])
                lo, hi = max(t0, u0), min(t1, u1)
                if hi - lo > g.TOL:
                    out.append(g.line(g.add(sa.p0, g.mul(d, lo)), g.add(sa.p0, g.mul(d, hi))))
            elif sa.type != "line" and g.same_seg(sa, sb):
                out.append(replace(sa))
    # join consecutive pieces
    out.sort(key=lambda s: (round(s.p0[0], 6), round(s.p0[1], 6)))
    return out


def _relabel_sides(p: Panel) -> None:
    """After a reflection, `side_a` is again the side at the start of the hinge (5.11)."""
    base = next((i for i in p.edges.values() if i.label == "base"), None)
    sa = next((i for i in p.edges.values() if i.label == "side_a"), None)
    sb = next((i for i in p.edges.values() if i.label == "side_b"), None)
    if not (base and sa and sb):
        return
    s = _hinge_direction(base.segs, g.IDENTITY)[0].p0
    touches_a = any(g.same(s, x, g.TOL * 5) for seg in sa.segs for x in (seg.p0, seg.p1))
    if not touches_a:
        sa.label, sb.label = "side_b", "side_a"
        for seg in p.outline:
            if seg.edge is not None and p.edges.get(seg.edge) is sa:
                seg.name = "side_b"
            elif seg.edge is not None and p.edges.get(seg.edge) is sb:
                seg.name = "side_a"


def _overlap(a: Panel, b: Panel) -> bool:
    """Do the interiors of two panels share area? Sampled at a grid inside the smaller one."""
    small, big = (a, b) if a.area() < b.area() else (b, a)
    x0, y0, x1, y1 = g.bbox_of(small.outline)
    n = 9
    tol = max(g.TOL * 20, 0.2)
    for i in range(1, n):
        for j in range(1, n):
            p = (x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * j / n)
            if g.point_in_loop(p, small.outline) and g.point_in_loop(p, big.outline):
                if all(g.point_seg_distance(p, s) > tol for s in small.outline + big.outline):
                    return True
    return False


def resolve(source: str, params: dict | None = None, materials: dict | None = None,
            design: str | None = None, files=None, path: str = "main.odl") -> dict:
    """Evaluate a design and return its resolved dieline in the JSON form of 11.3.

    The drawing tolerance is module state (`geometry.TOL`): every resolve starts from the
    default, and resolves are serialised so concurrent callers cannot read each other's.
    """
    with _RESOLVE_LOCK:
        g.TOL = DEFAULT_TOL
        try:
            return Evaluator(source, params, materials, design, files, path).run()
        finally:
            g.TOL = DEFAULT_TOL
