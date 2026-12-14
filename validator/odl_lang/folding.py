"""Foldings as data (chapter 9): steps, angles, joins, fits. Recorded, not verified."""
from __future__ import annotations

from typing import TYPE_CHECKING

from lark import Token, Tree

from .model import EdgeRef, Hinge, Panel, Piece
from .values import ANG, OdlError, Q, Word, json_value

if TYPE_CHECKING:  # pragma: no cover
    from .evaluate import Evaluator, Scope


def folding_json(ev: "Evaluator", t: Tree, scope: "Scope") -> dict:
    from .evaluate import Face, is_tree, kws, nodes, tok

    ch = nodes(t)
    out: dict = {"name": tok(ch[0])}
    items = ch[1:]
    if items and is_tree(items[0], "lstring"):
        out["title"] = ev.lstring(items[0]).to_json()
        items = items[1:]
    attrs: dict = {}
    steps: list = []
    joins: list = []
    fits: list = []
    named: set = set()
    pending_all: list = []

    def hinges_of(expr) -> list[Hinge]:
        name = ev.syntax_name(expr, scope)
        if name is not None and name in ev.hinges:
            return [ev.hinges[name]]
        try:
            v = ev.ev(expr, scope)
        except OdlError:
            ev.diag("W410", f"the folding `{out['name']}` names `{name or '?'}`, which does not exist", expr)
            return []
        vals = v if isinstance(v, list) else [v]
        found = []
        for x in vals:
            if isinstance(x, Hinge):
                found.append(x)
            elif isinstance(x, Panel) and x.name in ev.hinges:
                found.append(ev.hinges[x.name])
            elif isinstance(x, Panel):
                ev.diag("W410", f"`{x.name}` hangs from no hinge of its own; name the hinge or use `a ~ b`", expr)
        return found

    def with_wraps(h: Hinge) -> list[Hinge]:
        out_ = [h]
        for p in ev.pieces:
            if p.covers == h.piece.name:
                w = ev.hinges.get(f"{p.name}.{h.name}")
                if w is not None:
                    out_.append(w)
        return out_

    def run_step(st: Tree, sc) -> dict:
        sj: dict = {"folds": []}
        parts = nodes(st)
        if parts and is_tree(parts[0], "lstring"):
            sj["label"] = ev.lstring(parts[0]).to_json()
            parts = parts[1:]

        def item(it, sc_):
            if is_tree(it, "fold"):
                fch = nodes(it)
                exprs, target = fch[:-1], fch[-1]
                if len(exprs) == 1 and isinstance(exprs[0], Token) and str(exprs[0]) == "all":
                    pending_all.append((sj, target))
                    return
                for e in exprs:
                    for h in hinges_of(e):
                        for hh in with_wraps(h):
                            named.add(hh.name)
                            ang = ev.ev(target, sc_)
                            if not isinstance(ang, Q) or ang.d != ANG:
                                raise OdlError("E203", "a fold angle is an angle", it)
                            if not -180 - 1e-9 <= ang.v <= 180 + 1e-9:
                                raise OdlError("E402", f"the fold angle {ang.v:g} deg is outside -180..180", it)
                            sj["folds"].append({"hinge": hh.name, "angle": ang.v, "source": "authored"})
            elif is_tree(it, "attr"):
                k = tok(nodes(it)[0])
                v = ev.attr_value(nodes(it)[1], sc_.child(words=True))
                if k == "duration":
                    sj["duration"] = json_value(v)
                else:
                    sj.setdefault("attributes", {})[k] = json_value(v)
            elif is_tree(it, "step_if"):
                ev.eval_if(it, sc_, item)

        for it in parts:
            item(it, sc)
        return sj

    def fold_item(it, sc) -> None:
        if is_tree(it, "attr"):
            k = tok(nodes(it)[0])
            vt = nodes(it)[1]
            if k == "base":
                v = ev.ev(vt, sc)
                vals = v if isinstance(v, list) else [v]
                attrs["base"] = [x.name for x in vals if isinstance(x, Panel)]
            elif k == "defaults":
                attrs["defaults"] = ev.attrs(vt, sc.child(words=True)) if is_tree(vt, "attr_block") else \
                    ev.ev(vt, sc)
            else:
                attrs[k] = ev.attr_value(vt, sc.child(words=True))
        elif is_tree(it, "step"):
            steps.append(run_step(it, sc))
        elif is_tree(it, "join"):
            jc = nodes(it)
            jtype, jname = tok(jc[0]), tok(jc[1])
            form_kw = "through" if "through" in kws(it) else "to"
            a, b = ev.ev(jc[2], sc), ev.ev(jc[3], sc)
            jattrs = ev.attrs(jc[4], sc.child(words=True)) if len(jc) > 4 else {}

            def operand(v):
                if isinstance(v, Face):
                    return {"panel": v.panel, "face": v.face}
                if isinstance(v, EdgeRef):
                    return {"panel": v.panel.name, "edge": v.label}
                if isinstance(v, Panel):
                    return {"panel": v.name}
                if hasattr(v, "panel") and hasattr(v, "kind"):
                    return {"panel": v.panel or "", "line": v.name}
                raise OdlError("E422", "a join takes faces, edges, or a tab and a slot", it)

            oa, ob = operand(a), operand(b)
            form = "slot" if form_kw == "through" else ("face" if "face" in oa else "edge")
            jj = {"name": jname, "type": jtype, "form": form, "operands": [oa, ob], "after_step": len(steps)}
            if jattrs:
                jj["attributes"] = {k: json_value(v) for k, v in jattrs.items()}
            joins.append(jj)
        elif is_tree(it, "fit"):
            fc = nodes(it)
            fj = {"piece": ev.target(fc[0], sc, prefix=False), "relation": tok(fc[1]),
                  "target": ev.target(fc[2], sc, prefix=False)}
            if len(fc) > 3:
                for k, v in ev.attrs(fc[3], sc.child(words=True)).items():
                    fj[k] = json_value(v)
            fits.append(fj)
        elif is_tree(it, "folding_if"):
            ev.eval_if(it, sc, fold_item)

    for it in items:
        fold_item(it, scope)

    if len(pending_all) > 1:
        raise OdlError("E401", "a folding has two `fold all`", t)
    for sj, target in pending_all:
        defaults = attrs.get("defaults") or {}
        single = None
        if not (isinstance(target, Token) and str(target) == "defaults"):
            single = ev.ev(target, scope)
        for h in ev.hinges.values():
            if h.name in named:
                continue
            if single is not None:
                ang = single.v
            else:
                v = defaults.get(h.kind.name)
                if v is None:
                    continue
                ang = v.v if isinstance(v, Q) else float(v)
            sj["folds"].append({"hinge": h.name, "angle": ang, "source": "default"})

    bases = attrs.pop("base", None)
    if not bases:
        bases = [p.live_panels()[0].name for p in ev.pieces if p.live_panels() and not p.covers]
    out["bases"] = bases
    if "tolerance" in attrs:
        out["tolerance"] = json_value(attrs["tolerance"])
    out["steps"] = steps
    if joins:
        out["joins"] = joins
    if fits:
        out["fits"] = fits
    return out
