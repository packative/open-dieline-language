"""Foldings (chapter 9): steps, bases, joins and fits, recorded; joins verified (9.4, 9.6)."""
from __future__ import annotations

import math

from . import values as V
from .diagnostics import Diagnostic, OdlError
from .expr import key_of
from .model import EdgeRef, Face, Hinge, IndexedList, Line, Panel, Piece
from .values import LString, Q, Word

RELATIONS = ("sits_on", "slides_into", "inside", "laminated_onto", "next_to", "crosses")


class FoldingMixin:
    def run_foldings(self):
        saved = self.scope
        for node, scope in self.fold_nodes:
            self.scope = scope
            self.piece = None
            try:
                self.foldings_out.append(self.eval_folding(node))
            except OdlError as exc:
                if exc.diagnostic.line is None:
                    exc.diagnostic.line, exc.diagnostic.column = node.line, node.col
                self.diags.append(exc.diagnostic)
                self.failed = True
        self.scope = saved
        if not self.fold_nodes and self.hinges:
            folds = [{"hinge": h.name, "angle": round(h.angle or 0.0, 6), "source": "default"}
                     for h in self.hinges.values()]
            closing = self.closing_hinges({p.name: p.panels[0] for p in self.pieces if p.panels})
            for f in folds:
                if f["hinge"] in closing:
                    f["closing"] = True
            self.foldings_out.append({"name": "default", "bases": [p.panels[0].name for p in self.pieces if p.panels],
                                      "tolerance": self.default_fold_tol(), "steps": [{"duration": 1.0, "folds": folds}],
                                      "joins": [], "fits": []})

    def default_fold_tol(self):
        cal = max([V.as_len(m.attrs["caliper"]) for m in self.materials.values()] or [0.0])
        return round(cal + 0.2, 6)

    # ---- structure ---------------------------------------------------------------
    def flat_items(self, items, if_kind):
        out = []
        for it in items:
            if it.kind == if_kind:
                node = it
                while node is not None and node.kind == if_kind:
                    cond, then, other = node.ch
                    if self.ev_bool(cond, "the condition of `if`"):
                        node = then
                        break
                    node = other
                if node is not None:
                    out.extend(self.flat_items(node.ch, if_kind))
            else:
                out.append(it)
        return out

    def all_fold_nodes(self, items):
        """Every `fold` statement of a folding, taken or not."""
        out = []
        for it in items:
            if it is None:
                continue
            if it.kind == "fold":
                out.append(it)
            elif it.kind == "step":
                out.extend(self.all_fold_nodes(it.ch[1]))
            elif it.kind in ("folding_if", "step_if"):
                out.extend(self.all_fold_nodes([it.ch[1], it.ch[2]]))
            elif it.kind == "block":
                out.extend(self.all_fold_nodes(it.ch))
        return out

    def ast_name(self, n):
        if n.kind == "name":
            return n.ch
        if n.kind == "member":
            base = self.ast_name(n.ch[0])
            return None if base is None else f"{base}.{n.ch[1]}"
        if n.kind == "index":
            base = self.ast_name(n.ch[0])
            if base is None:
                return None
            try:
                return f"{base}[{key_of(self.ev(n.ch[1]))}]"
            except OdlError:
                return None
        return None

    def fold_hinges(self, expr, quiet=False):
        """The hinges a `fold` operand names. Unknown names give W410 and an empty list."""
        name = self.ast_name(expr)
        if name is not None and name in self.hinges:
            return [self.hinges[name]]
        try:
            v = self.ev(expr)
        except OdlError as exc:
            if exc.code in ("E200", "E220"):
                if not quiet:
                    self.warn("W410", f"the folding names `{self.text_of(expr)}`, which does not exist for the "
                              "current parameter values", expr)
                return []
            raise
        return self.hinges_of(v, expr, quiet)

    def hinges_of(self, v, node, quiet=False):
        if isinstance(v, Hinge):
            return [v]
        if isinstance(v, Panel):
            h = v.hinge or self.hinges.get(v.name)
            if h is None:
                if quiet:
                    return []
                self.fail("E220", f"panel `{v.name}` hangs from no hinge; name the hinge as `a ~ b`", node)
            return [h]
        if isinstance(v, IndexedList):
            v = v.values()
        if isinstance(v, (list, tuple)):
            out = []
            for x in v:
                out.extend(self.hinges_of(x, node, quiet))
            return out
        if quiet:
            return []
        self.fail("E203", f"`fold` needs a hinge, got {V.type_name(v)}", node)

    def closing_hinges(self, bases):
        """Names of the hinges that are not in the fold tree (9.4)."""
        closing = set()
        self.fold_trees = {}
        for piece in self.pieces:
            if not piece.panels:
                continue
            base = bases.get(piece.name, piece.panels[0])
            seen = {id(base)}
            queue = [base]
            tree = []
            used = set()
            while queue:
                p = queue.pop(0)
                for h in piece.hinges:
                    if h.name in used:
                        continue
                    other = h.b if h.a is p else h.a if h.b is p else None
                    if other is None:
                        continue
                    if id(other) in seen:
                        continue
                    seen.add(id(other))
                    used.add(h.name)
                    tree.append((h, p, other))
                    queue.append(other)
            self.fold_trees[piece.name] = (base, tree)
            closing.update(h.name for h in piece.hinges if h.name not in used)
        return closing

    # ---- one folding -------------------------------------------------------------
    def eval_folding(self, node):
        name, title, raw_items = node.ch
        items = self.flat_items(raw_items, "folding_if")
        out = {"name": name}
        if title is not None:
            out["title"] = self.ev(title).to_json()
        attrs, defaults, bases = {}, None, {}
        tol = self.default_fold_tol()
        for it in items:
            if it.kind != "attr":
                continue
            key, val = it.ch
            if key == "base":
                v = self.ev(val)
                for p in (v.values() if isinstance(v, IndexedList) else v if isinstance(v, (list, tuple)) else [v]):
                    if not isinstance(p, Panel):
                        self.fail("E403", f"a base is a panel, got {V.type_name(p)}", val)
                    if p.piece.name in bases:
                        self.fail("E403", f"piece `{p.piece.name}` has two base panels", val)
                    bases[p.piece.name] = p
            elif key == "tolerance":
                tol = V.as_len(self.ev(val), "`tolerance`", val)
            elif key == "defaults":
                if val.kind != "attr_block":
                    self.fail("E203", "`defaults` is a block of angles by line kind", val)
                defaults = {a.ch[0]: self.ev_angle(a.ch[1], f"the angle of `{a.ch[0]}`") for a in val.ch}
            else:
                attrs[key] = self.to_json(self.attrs(val) if val.kind == "attr_block" else self.ev(val, words=True))
        for piece in self.pieces:
            if piece.panels:
                bases.setdefault(piece.name, piece.panels[0])
        closing = self.closing_hinges(bases)
        out["bases"] = [bases[p.name].name for p in self.pieces if p.panels]
        out["tolerance"] = round(tol, 6)

        fold_nodes = self.all_fold_nodes(raw_items)
        is_all = lambda f: any(e.kind == "name" and e.ch == "all" for e in f.ch[0])   # noqa: E731
        named = set()
        for f in fold_nodes:
            if not is_all(f):
                for e in f.ch[0]:
                    named.update(h.name for h in self.fold_hinges(e, quiet=True))
        seen_all = 0
        steps, joins, fits = [], [], []
        states = []
        state = {h: 0.0 for h in self.hinges}
        for it in items:
            if it.kind == "step":
                label, sitems = it.ch
                step = {}
                if label is not None:
                    step["label"] = self.ev(label).to_json()
                step["duration"] = 1.0
                folds, in_step, extra = [], set(), {}
                for s in self.flat_items(sitems, "step_if"):
                    if s.kind == "attr":
                        key, val = s.ch
                        if key == "duration":
                            step["duration"] = V.as_dim(self.ev(val), "time", "`duration`", val)
                            if step["duration"] <= 0:
                                self.fail("E210", "`duration` is more than 0", val)
                        else:
                            extra[key] = self.to_json(self.ev(val, words=True))
                        continue
                    exprs, target = s.ch
                    by_kind = target.kind == "name" and target.ch == "defaults"
                    if is_all(s):
                        if len(exprs) != 1:
                            self.fail("E401", "`all` stands alone in a `fold`", s)
                        seen_all += 1
                        if seen_all > 1:
                            self.fail("E401", "a folding has at most one `fold all`", s)
                        hs = [h for h in self.hinges.values() if h.name not in named]
                        if by_kind and defaults is None:
                            self.fail("E204", "`fold all to defaults` needs a `defaults` block in the folding", s)
                    else:
                        if by_kind:
                            self.fail("E203", "`defaults` is a target only with `fold all`", s)
                        hs = []
                        for e in exprs:
                            hs.extend(self.fold_hinges(e))
                    angle = None if by_kind else self.ev_angle(target, "a fold angle")
                    for h in hs:
                        a = defaults.get(h.kind.name, 0.0) if by_kind else angle
                        if not -180.0 - 1e-9 <= a <= 180.0 + 1e-9:
                            self.fail("E402", f"the fold angle {V.fmt_num(a)}deg is outside -180deg..180deg", s)
                        if h.name in in_step:
                            self.fail("E401", f"hinge `{h.name}` is folded twice in one step", s, entities=[h.name])
                        in_step.add(h.name)
                        entry = {"hinge": h.name, "angle": round(a, 6), "source": "authored"}
                        if h.name in closing:
                            entry["closing"] = True
                        folds.append(entry)
                        state[h.name] = a
                        side = h.kind.args.get("side", "outside")
                        if (a > 15 and side == "inside") or (a < -15 and side == "outside"):
                            self.warn("W420", f"hinge `{h.name}` ({h.kind.name}, side: {side}) folds to "
                                      f"{V.fmt_num(a)}deg, against the direction its kind is made for", s,
                                      entities=[h.name])
                step["folds"] = folds
                if extra:
                    step["attributes"] = extra
                steps.append(step)
                states.append(dict(state))
            elif it.kind == "join":
                j = self.eval_join(it, len(steps))
                if j is not None:
                    joins.append(j)
            elif it.kind == "fit":
                fits.append(self.eval_fit(it))
        movers = [f["piece"] for f in fits if f["relation"] != "crosses"]
        if len(movers) != len(set(movers)):
            self.fail("E405", "a piece moves in more than one fit", node)
        edges = {f["piece"]: f["target"] for f in fits if f["relation"] != "crosses"}
        for start in edges:
            cur, hops = start, 0
            while cur in edges:
                cur = edges[cur]
                hops += 1
                if cur == start or hops > len(edges):
                    self.fail("E405", "fits form a cycle", node)
        out["steps"] = steps
        if not states:
            states.append(dict(state))
        self.verify_folding(out, joins, states, bases, closing, tol, node)
        out["joins"] = [{k: v for k, v in j.items() if not k.startswith("_")} for j in joins]
        out["fits"] = fits
        if attrs:
            out["attributes"] = attrs
        return out

    def eval_join(self, node, after):
        jtype, name, a_node, op, b_node, attrs = node.ch
        try:
            a, b = self.ev(a_node), self.ev(b_node)
        except OdlError as exc:
            if exc.code in ("E200", "E220"):
                self.warn("W410", f"join `{name}` names something that does not exist for the current parameter "
                          f"values: {exc.diagnostic.message}", node)
                return None
            raise
        j = {"name": name, "type": jtype}
        if op == "to" and isinstance(a, Face) and isinstance(b, Face):
            if a.panel is b.panel:
                self.fail("E422", f"join `{name}` joins a panel to itself", node)
            j["form"] = "face"
            j["operands"] = [{"panel": a.panel.name, "face": a.side}, {"panel": b.panel.name, "face": b.side}]
        elif op == "to" and isinstance(a, EdgeRef) and isinstance(b, EdgeRef):
            if a.panel is b.panel:
                self.fail("E422", f"join `{name}` joins a panel to itself", node)
            j["form"] = "edge"
            j["operands"] = [{"panel": a.panel.name, "edge": a.name}, {"panel": b.panel.name, "edge": b.name}]
        elif op == "through" and isinstance(a, Panel) and isinstance(b, Line) and b.kind.is_cut and b.panel is not None:
            j["form"] = "slot"
            j["operands"] = [{"panel": a.name}, {"panel": b.panel.name, "line": b.name}]
        else:
            self.fail("E422", f"join `{name}`: the operands are a {V.type_name(a)} and a {V.type_name(b)}; a join is "
                      "face to face, edge to edge, or a panel through a cut line drawn in a panel", node)
        j["after_step"] = after
        j["_operands"] = (a, b)
        j["_node"] = node
        at = self.attrs(attrs)
        j["_tol"] = V.as_len(at["tolerance"], "`tolerance`", node) if "tolerance" in at else None
        j["_clearance"] = V.as_len(at["clearance"], "`clearance`", node) if "clearance" in at else 0.0
        ja = self.to_json(at)
        ja.setdefault("permanent", jtype == "glue")
        j["attributes"] = ja
        return j

    def eval_fit(self, node):
        a_node, rel, b_node, attrs = node.ch
        if rel not in RELATIONS:
            self.fail("E203", f"unknown fit relation `{rel}`", node)
        names = []
        for t in (a_node, b_node):
            nm = t.ch[0][1]
            piece = self.scope.lookup(nm)
            if not isinstance(piece, Piece):
                self.fail("E200", f"`{nm}` is not a piece", t)
            if len(t.ch) > 1:
                idx = V.as_int(self.ev(t.ch[1][1]), "the index of a piece", t)
                if not 0 <= idx < piece.count:
                    self.fail("E220", f"piece `{nm}` has no blank [{idx}]", t)
                nm = f"{nm}[{idx}]"
            elif piece.count > 1 and rel != "next_to":
                self.fail("E205", f"piece `{nm}` has count {piece.count}: a `fit` names one blank by its index", t)
            names.append(nm)
        if names[0] == names[1]:
            self.fail("E405", "a piece cannot be fitted to itself", node)
        a = self.attrs(attrs)
        f = {"piece": names[0], "relation": rel, "target": names[1]}
        extra = {}
        for key, val in a.items():
            if key == "open":
                f["open"] = V.as_num(val, "`open`", node)
                if not 0 <= f["open"] <= 1:
                    self.fail("E210", "`open` is between 0 and 1", node)
            elif key in ("travel", "gap"):
                f[key] = V.as_len(val, f"`{key}`", node)
            elif key == "offset":
                f["offset"] = list(V.as_point(val, "`offset`", node))
            elif key in ("turn", "angle"):
                f[key] = V.as_angle(val, f"`{key}`", node)
            elif key == "along":
                f["along"] = V.as_word(val, "`along`", node, ("x", "y"))
            elif key == "face":
                f["face"] = V.as_word(val, "`face`", node, ("outside", "inside"))
            elif key == "flush":
                f["flush"] = V.as_bool(val, "`flush`", node)
            elif key == "at":
                if not isinstance(val, (list, tuple)) or len(val) != 2 or not all(isinstance(x, Line) for x in val):
                    self.fail("E422", "`at` of a `crosses` fit is a list of two slits", node)
                f["at"] = [val[0].name, val[1].name]
            else:
                extra[key] = self.to_json(val)
        f.setdefault("open", 0)
        if rel == "crosses" and "at" not in f:
            self.fail("E204", "a `crosses` fit needs `at: [slit, slit]`", node)
        if extra:
            f["attributes"] = extra
        return f

    def verify_folding(self, out, joins, states, bases, closing, tol, node):
        """Level 2 hook; replaced by the kinematics module when it is present."""
        from . import kinematics
        kinematics.verify(self, out, joins, states, bases, closing, tol, node)
