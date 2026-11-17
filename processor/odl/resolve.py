"""The resolved dieline as JSON (11.2, 11.3) and the public `resolve` function."""
from __future__ import annotations

from . import kinds as K
from . import values as V
from .diagnostics import OdlError
from .evaluate import Evaluator
from .geometry import segs_bbox
from .parse import parse


def _pt(ev, p):
    return [ev.rnd(p[0]), ev.rnd(p[1])]


def seg_json(ev, s, name=None, kind=None):
    if s.type == "line":
        out = {"type": "line", "from": _pt(ev, s.p0), "to": _pt(ev, s.p1)}
    elif s.type == "arc":
        out = {"type": "arc", "from": _pt(ev, s.p0), "to": _pt(ev, s.p1), "center": _pt(ev, s.c), "ccw": bool(s.ccw)}
    else:
        out = {"type": "bezier", "from": _pt(ev, s.p0), "c1": _pt(ev, s.c1), "c2": _pt(ev, s.c2), "to": _pt(ev, s.p1)}
    if name:
        out["name"] = name
    if kind is not None:
        out["kind"] = kind.to_json()
    return out


def _start_index(segs):
    """Index of the segment that starts at the vertex with the smallest y, then the smallest x."""
    best, key = 0, None
    for i, s in enumerate(segs):
        k = (round(s.p0[1], 6), round(s.p0[0], 6))
        if key is None or k < key:
            best, key = i, k
    return best


def panel_json(ev, p):
    parts = ev.outline_parts(p)
    i0 = _start_index([x[0] for x in parts])
    parts = parts[i0:] + parts[:i0]
    outline = []
    for seg, on, tooled in parts:
        name = seg.name
        if name is None and seg.edge is not None:
            name = p.edges[seg.edge].name
        kind = None if (on is not None or not tooled) else (seg.kind or K.CUT)
        outline.append(seg_json(ev, seg, name, kind))
    out = {"name": p.name}
    if p.role:
        out["role"] = p.role
    out["outline"] = outline
    if p.holes:
        out["holes"] = [[seg_json(ev, s) for s in h] for h in p.holes]
    out["area"] = round(p.area(), 4)
    if p.attrs:
        out["attributes"] = p.attrs
    o = p.frame.apply((0.0, 0.0))
    out["frame"] = {"origin": _pt(ev, o), "rotate": round(p.frame.rotation_deg, 6)}
    return out


def piece_json(ev, piece):
    out = {"name": piece.name}
    if piece.title is not None:
        out["title"] = piece.title.to_json()
    if piece.material is not None:
        out["material"] = piece.material.name
    box = piece.bbox()
    if box is not None:
        out["bbox"] = [ev.rnd(v) for v in box]
    out["count"] = piece.count
    grain = piece.grain_axis
    if grain is None and piece.material is not None:
        g = V.as_word(piece.material.attrs.get("grain", V.Word("none")))
        grain = g if g in ("x", "y") else "any"
    out["grain_axis"] = grain or "any"
    out["panels"] = [panel_json(ev, p) for p in piece.panels]
    hinges = []
    for h in piece.hinges:
        j = {"name": h.name, "panels": [h.a.name, h.b.name], "kind": h.kind.to_json(),
             "segments": [seg_json(ev, s) for s in h.segs], "curved": h.curved}
        if h.angle is not None:
            j["angle"] = round(h.angle, 6)
        if h.relief:
            j["relief"] = ev.rnd(h.relief)
        if h.attrs:
            j["attributes"] = h.attrs
        hinges.append(j)
    out["hinges"] = hinges
    lines = []
    for ln in piece.lines:
        if ln.removed in ("notch", "none"):
            continue                     # a notch is part of the outline; a cut that removed nothing is dropped
        j = {"name": ln.name, "kind": ln.kind.to_json()}
        if ln.panel is not None:
            j["panel"] = ln.panel.name
        j["closed"] = bool(ln.closed)
        j["segments"] = [seg_json(ev, s, s.name, s.kind) for s in ln.segs]
        if ln.attrs:
            j["attributes"] = ln.attrs
        lines.append(j)
    out["lines"] = lines
    out["nicks"] = [dict(at=_pt(ev, n.at), width=ev.rnd(n.width), **({"on": n.on} if n.on else {}))
                    for n in piece.nicks]
    texts = []
    for t in piece.texts:
        j = {"name": t.name, "string": t.string.to_json()}
        if t.panel is not None:
            j["panel"] = t.panel.name
        j.update({"at": _pt(ev, t.at), "rotate": round(t.rotate, 6), "height": ev.rnd(t.height), "anchor": t.anchor})
        if t.face:
            j["face"] = t.face
        if t.attrs:
            j["attributes"] = t.attrs
        texts.append(j)
    out["texts"] = texts
    dims = []
    for d in piece.dims:
        j = {"name": d.name, "from": _pt(ev, d.p0), "to": _pt(ev, d.p1)}
        if d.offset is not None:
            j["offset"] = ev.rnd(d.offset)
        if d.label is not None:
            j["label"] = d.label.to_json()
        j["along"] = d.along or "direct"
        if d.attrs:
            j["attributes"] = d.attrs
        dims.append(j)
    out["dimensions"] = dims
    if piece.attrs:
        pass
    return out


def build(ev):
    design = {"name": ev.design.ch[0] if ev.design is not None else "unknown"}
    if getattr(ev, "title", None) is not None:
        design["title"] = ev.title.to_json()
    if ev.meta:
        design["meta"] = ev.meta
    drawing = {"units": "mm", "drawn_side": ev.drawn_side, "precision": ev.precision, "tolerance": ev.tol}
    drawing.update(getattr(ev, "drawing_extra", {}))
    design["drawing"] = drawing
    design["parameters"] = ev.params_out
    design["outputs"] = ev.outputs_out
    materials = []
    for m in ev.materials.values():
        j = {"name": m.name, "class": m.klass}
        for k, v in m.attrs.items():
            if k not in ("name", "class"):
                j[k] = ev.to_json(v)
            elif k == "name":
                j["trade_name"] = ev.to_json(v)
        materials.append(j)
    try:
        pieces = [piece_json(ev, p) for p in ev.pieces]
    except Exception:                                    # geometry left half-built by an error
        if not ev.failed:
            raise
        pieces = []
    diags = [d.to_json() for d in ev.diags]
    valid = not ev.failed and not any(d["severity"] == "error" for d in diags)
    return {"odl": ev.version, "design": design, "valid": valid, "materials": materials, "pieces": pieces,
            "foldings": ev.foldings_out, "process": {k: ev.to_json(v) for k, v in ev.process.items()},
            "diagnostics": diags}


def resolve(source, params=None, design=None, base_path=None, filename=None):
    """Evaluate an ODL source text. Returns the resolved dieline as a dict (11.3).

    `params` overrides parameters: numbers are in mm, degrees or seconds; a string such
    as "120mm" carries its unit. `design` picks a design by name; the first one is the
    default. `base_path` is the directory imports would be read from (imports are not
    supported yet).
    """
    try:
        root = parse(source)
    except OdlError as exc:
        d = exc.diagnostic
        d.file = filename
        return {"odl": "0.3", "design": {"name": "unknown", "drawing": {"units": "mm", "drawn_side": "inside",
                                                                       "precision": 0.001, "tolerance": 0.01}},
                "valid": False, "materials": [], "pieces": [], "foldings": [], "process": {},
                "diagnostics": [d.to_json()]}
    ev = Evaluator(root, source, params, design, filename)
    ev.base_path = base_path
    ev.run()
    return build(ev)
