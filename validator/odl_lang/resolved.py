"""The resolved dieline in its JSON form (11.3)."""
from __future__ import annotations

from typing import TYPE_CHECKING

from . import geometry as g
from .geometry import Seg
from .values import Kind, json_value, kind_class

if TYPE_CHECKING:  # pragma: no cover
    from .evaluate import Evaluator
    from .model import Piece


def _r(x: float, prec: float, rounding: bool) -> float:
    if not rounding:
        return x
    v = round(round(x / prec) * prec, 9)
    return 0.0 if v == 0 else v


def kind_json(k: Kind) -> dict:
    out = {"name": k.name, "class": kind_class(k)}
    if k.args:
        out["args"] = {a: v for a, v in k.args.items() if v is not None}
    return out


def seg_json(s: Seg, prec: float = 0.001, rounding: bool = True, with_name: bool = True) -> dict:
    P = lambda p: [_r(p[0], prec, rounding), _r(p[1], prec, rounding)]
    out: dict = {"type": s.type, "from": P(s.p0), "to": P(s.p1)}
    if s.type == "arc":
        out["center"] = P(s.center)
        out["ccw"] = bool(s.ccw)
    elif s.type == "bezier":
        out = {"type": "bezier", "from": P(s.p0), "c1": P(s.c1), "c2": P(s.c2), "to": P(s.p1)}
    if with_name and s.name:
        out["name"] = s.name
    if isinstance(s.kind, Kind):
        out["kind"] = kind_json(s.kind)
    return out


def piece_json(ev: "Evaluator", piece: "Piece", rounding: bool = True) -> dict:
    prec = float(ev.drawing.get("precision", 0.001))
    S = lambda s: seg_json(s, prec, rounding)
    out: dict = {"name": piece.name}
    if piece.title is not None:
        out["title"] = piece.title
    if piece.material:
        out["material"] = piece.material
    if piece.covers:
        out["covers"] = piece.covers
    bb = piece.bbox()
    out["bbox"] = [_r(v, prec, rounding) for v in bb]
    panels = []
    hole_names = set()
    for p in piece.live_panels():
        pj: dict = {"name": p.name}
        if p.role:
            pj["role"] = p.role
        pj["outline"] = [S(s) for s in p.outline]
        if p.holes:
            pj["holes"] = [[S(s) for s in h] for _, h in p.holes]
            hole_names.update(n for n, _ in p.holes)
        pj["area"] = _r(p.area(), prec, rounding)
        attrs = {k: json_value(v) for k, v in p.attrs.items() if k.startswith("x_")}
        if attrs:
            pj["attributes"] = attrs
        pj["frame"] = {"origin": [_r(p.frame.origin[0], prec, rounding), _r(p.frame.origin[1], prec, rounding)],
                       "rotate": _r(p.frame.rotation, prec, rounding), "mirrored": p.frame.mirrored}
        panels.append(pj)
    out["panels"] = panels
    hinges = []
    for h in piece.hinges:
        hj: dict = {"name": h.name, "panels": list(h.panels), "kind": kind_json(h.kind),
                    "segments": [seg_json(s, prec, rounding, with_name=False) for s in h.segs]}
        if h.curved:
            hj["curved"] = True
        if "angle" in h.attrs:
            hj["angle"] = json_value(h.attrs["angle"])
        if "relief" in h.attrs:
            hj["relief"] = json_value(h.attrs["relief"])
        extra = {k: json_value(v) for k, v in h.attrs.items() if k not in ("angle", "relief")}
        if extra:
            hj["attributes"] = extra
        hinges.append(hj)
    out["hinges"] = hinges
    lines = []
    for ln in piece.lines:
        if ln.removed and ln.name not in hole_names:
            continue
        lj: dict = {"name": ln.name, "kind": kind_json(ln.kind), "closed": ln.closed,
                    "segments": [seg_json(s, prec, rounding) for s in ln.segs]}
        if ln.panel:
            lj["panel"] = ln.panel
        if ln.attrs:
            lj["attributes"] = {k: json_value(v) for k, v in ln.attrs.items()}
        lines.append(lj)
    out["lines"] = lines
    if piece.nicks:
        out["nicks"] = [{"at": [_r(n.at[0], prec, rounding), _r(n.at[1], prec, rounding)], "width": n.width,
                         **({"on": n.on} if n.on else {})} for n in piece.nicks]
    if piece.texts:
        texts = []
        for t in piece.texts:
            tj = {"name": t.name, "string": t.string.to_json(),
                  "at": [_r(t.at[0], prec, rounding), _r(t.at[1], prec, rounding)], "height": t.height}
            if t.panel:
                tj["panel"] = t.panel
            if abs(t.rotate) > 1e-9:
                tj["rotate"] = _r(t.rotate, prec, rounding)
            if t.anchor:
                tj["anchor"] = t.anchor
            if t.valign is not None:
                tj["valign"] = t.valign
            if t.mirrored:
                tj["mirrored"] = True
            if t.face:
                tj["face"] = t.face
            if t.attrs:
                tj["attributes"] = {k: json_value(v) for k, v in t.attrs.items()}
            texts.append(tj)
        out["texts"] = texts
    if piece.dims:
        dims = []
        for d in piece.dims:
            dj = {"name": d.name, "from": [_r(d.p0[0], prec, rounding), _r(d.p0[1], prec, rounding)],
                  "to": [_r(d.p1[0], prec, rounding), _r(d.p1[1], prec, rounding)]}
            if d.offset is not None:
                dj["offset"] = d.offset
            if d.label is not None:
                dj["label"] = d.label
            if d.along:
                dj["along"] = d.along
            if d.decimals is not None:
                dj["decimals"] = d.decimals
            if d.unit is not None:
                dj["unit"] = d.unit
            if d.attrs and ev.annotation_format:
                dj["attributes"] = {k: json_value(v) for k, v in d.attrs.items()}
            dims.append(dj)
        out["dimensions"] = dims
    if "count" in piece.attrs:
        out["count"] = int(json_value(piece.attrs["count"]))
    if "grain_axis" in piece.attrs:
        out["grain_axis"] = json_value(piece.attrs["grain_axis"])
    extra = {k: json_value(v) for k, v in piece.attrs.items() if k.startswith("x_")}
    if extra:
        out["attributes"] = extra
    return out


def result_json(ev: "Evaluator", valid: bool) -> dict:
    design: dict = {"name": ev.design_name or "design"}
    if ev.design_title is not None:
        design["title"] = ev.design_title.to_json()
    if ev.meta:
        design["meta"] = {k: json_value(v) for k, v in ev.meta.items()}
    drawing = {k: json_value(v) for k, v in ev.drawing.items()}
    design["drawing"] = drawing
    if ev.param_info:
        design["parameters"] = {k: {kk: vv for kk, vv in v.items() if not kk.startswith("_")}
                                for k, v in ev.param_info.items()}
    if ev.outputs:
        design["outputs"] = ev.outputs
    out: dict = {"odl": ev.version, "design": design, "valid": bool(valid)}
    mats = []
    for name, m in ev.materials.items():
        mj = {"name": name, "class": m["_class"]}
        for k, v in m.items():
            if k.startswith("_"):
                continue
            mj["trade_name" if k == "name" else k] = json_value(v)
        mj.setdefault("caliper", 0.0) if False else None
        mats.append(mj)
    if mats:
        out["materials"] = mats
    out["pieces"] = []
    for p in ev.pieces:
        try:
            out["pieces"].append(piece_json(ev, p))
        except Exception as err:  # pragma: no cover - a broken partial piece must not hide the diagnostic
            ev.diagnostics.append({"code": "E240", "severity": "error", "message": f"piece `{p.name}`: {err}"})
    if ev.foldings:
        out["foldings"] = ev.foldings
    if ev.process:
        out["process"] = {k: json_value(v) for k, v in ev.process.items()}
    out["diagnostics"] = ev.diagnostics
    return out
