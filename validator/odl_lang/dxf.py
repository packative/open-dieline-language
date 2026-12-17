"""DXF export of a resolved dieline.

Writes an ASCII DXF (AutoCAD R12 entities, readable by every CAD and die-making system)
with one layer per line kind. Arcs stay arcs; Bezier segments are written as short
straight lines. Several pieces are laid out left to right with a gap between them.

    from odl_lang import resolve, to_dxf
    text = to_dxf(resolve(source))
"""
from __future__ import annotations

import math
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable

from . import geometry as g
from .geometry import Seg
from .tooling import tooling_of_piece

#: Layer name and AutoCAD colour index per line kind.
LAYERS: dict[str, tuple[str, int]] = {
    "cut": ("CUT", 1),                  # red
    "crease": ("CREASE", 5),            # blue
    "score": ("SCORE", 4),              # cyan
    "perf": ("PERF", 30),               # orange
    "perf_crease": ("PERF_CREASE", 3),  # green
    "half_cut": ("HALF_CUT", 6),        # magenta
    "kiss_cut": ("KISS_CUT", 211),
    "untooled": ("UNTOOLED", 9),
    "glue_area": ("GLUE_AREA", 2),      # yellow
    "grain_mark": ("GRAIN_MARK", 34),
    "annotation": ("ANNOTATION", 8),
    "construction": ("CONSTRUCTION", 252),
    "text": ("TEXT", 7),
    "dimension": ("DIMENSION", 140),
    "nick": ("NICK", 1),
}

#: Kinds that are never written to a manufacturing file (6.3).
NOT_EXPORTED = {"construction"}


def layer_of(kind: str) -> tuple[str, int]:
    if kind in LAYERS:
        return LAYERS[kind]
    return (kind.upper()[:31], 7)


class _Writer:
    def __init__(self) -> None:
        self.out: list[str] = []

    def pair(self, code: int, value) -> None:
        if isinstance(value, float):
            value = f"{value:.6f}".rstrip("0").rstrip(".") if not math.isnan(value) else "0"
            if value in ("-0", ""):
                value = "0"
        self.out.append(f"{code:>3}")
        self.out.append(str(value))

    def text(self) -> str:
        return "\n".join(self.out) + "\n"


def _seg_entities(w: _Writer, s: Seg, layer: str, dx: float) -> None:
    if s.type == "line":
        w.pair(0, "LINE")
        w.pair(8, layer)
        w.pair(10, s.p0[0] + dx); w.pair(20, s.p0[1]); w.pair(30, 0.0)
        w.pair(11, s.p1[0] + dx); w.pair(21, s.p1[1]); w.pair(31, 0.0)
        return
    if s.type == "arc":
        a0 = math.degrees(math.atan2(s.p0[1] - s.center[1], s.p0[0] - s.center[0]))
        a1 = math.degrees(math.atan2(s.p1[1] - s.center[1], s.p1[0] - s.center[0]))
        if not s.ccw:
            a0, a1 = a1, a0
        full = g.same(s.p0, s.p1)
        if full:
            w.pair(0, "CIRCLE")
            w.pair(8, layer)
            w.pair(10, s.center[0] + dx); w.pair(20, s.center[1]); w.pair(30, 0.0)
            w.pair(40, s.radius)
            return
        w.pair(0, "ARC")
        w.pair(8, layer)
        w.pair(10, s.center[0] + dx); w.pair(20, s.center[1]); w.pair(30, 0.0)
        w.pair(40, s.radius)
        w.pair(50, a0 % 360.0)
        w.pair(51, a1 % 360.0)
        return
    pts = s.flatten(32)
    for i in range(len(pts) - 1):
        _seg_entities(w, g.line(pts[i], pts[i + 1]), layer, dx)


def _text(w: _Writer, x: float, y: float, h: float, s: str, layer: str, rot: float = 0.0,
          align: int = 1, vertical: int = 2, mirrored: bool = False) -> None:
    w.pair(0, "TEXT")
    w.pair(8, layer)
    w.pair(10, x); w.pair(20, y); w.pair(30, 0.0)
    w.pair(40, h)
    w.pair(1, s.replace("\n", " "))
    if rot:
        w.pair(50, rot)
    if mirrored:
        w.pair(71, 2)       # backwards in the local text frame
    if align or vertical:
        w.pair(72, align)
        w.pair(73, vertical)
        w.pair(11, x); w.pair(21, y); w.pair(31, 0.0)


def _string(v) -> str:
    if isinstance(v, dict):
        return str(v.get("text", ""))
    return "" if v is None else str(v)


def piece_offsets(resolved: dict, gap: float = 20.0) -> list[float]:
    """x offsets that lay the pieces out left to right, `gap` mm apart."""
    offs, x = [], None
    for p in resolved.get("pieces", []):
        bb = p.get("bbox") or [0, 0, 0, 0]
        if x is None:
            offs.append(0.0)
            x = bb[2]
        else:
            dx = x + gap - bb[0]
            offs.append(dx)
            x = bb[2] + dx
    return offs


def to_dxf(resolved: dict, *, annotations: bool = True, gap: float = 20.0,
           pieces: Iterable[str] | None = None) -> str:
    """Write a resolved dieline (the JSON form of 11.3) as DXF text."""
    want = set(pieces) if pieces is not None else None
    items: list[tuple[str, Seg, float]] = []
    extras: list[tuple] = []
    offsets = piece_offsets(resolved, gap)
    used_layers: dict[str, int] = {}
    for p, dx in zip(resolved.get("pieces", []), offsets):
        if want is not None and p["name"] not in want:
            continue
        for kind, s in tooling_of_piece(p):
            if kind in NOT_EXPORTED or (not annotations and kind in ("annotation", "grain_mark", "glue_area")):
                continue
            layer, colour = layer_of(kind)
            used_layers[layer] = colour
            items.append((layer, s, dx))
        if annotations:
            for t in p.get("texts", []):
                extras.append(("text", t, dx))
                used_layers[LAYERS["text"][0]] = LAYERS["text"][1]
            for d in p.get("dimensions", []):
                extras.append(("dim", d, dx))
                used_layers[LAYERS["dimension"][0]] = LAYERS["dimension"][1]
        for n in p.get("nicks", []):
            extras.append(("nick", n, dx))
            used_layers[LAYERS["nick"][0]] = LAYERS["nick"][1]

    xs, ys = [], []
    for _, s, dx in items:
        b = s.bbox()
        xs += [b[0] + dx, b[2] + dx]
        ys += [b[1], b[3]]
    if not xs:
        xs, ys = [0.0], [0.0]

    w = _Writer()
    w.pair(999, f"ODL {resolved.get('odl', '')} - {resolved.get('design', {}).get('name', '')}")
    w.pair(0, "SECTION"); w.pair(2, "HEADER")
    w.pair(9, "$ACADVER"); w.pair(1, "AC1009")
    w.pair(9, "$INSUNITS"); w.pair(70, 4)            # millimetres
    w.pair(9, "$MEASUREMENT"); w.pair(70, 1)         # metric
    w.pair(9, "$EXTMIN"); w.pair(10, min(xs)); w.pair(20, min(ys)); w.pair(30, 0.0)
    w.pair(9, "$EXTMAX"); w.pair(10, max(xs)); w.pair(20, max(ys)); w.pair(30, 0.0)
    w.pair(0, "ENDSEC")
    w.pair(0, "SECTION"); w.pair(2, "TABLES")
    w.pair(0, "TABLE"); w.pair(2, "LTYPE"); w.pair(70, 1)
    w.pair(0, "LTYPE"); w.pair(2, "CONTINUOUS"); w.pair(70, 0); w.pair(3, "Solid line")
    w.pair(72, 65); w.pair(73, 0); w.pair(40, 0.0)
    w.pair(0, "ENDTAB")
    w.pair(0, "TABLE"); w.pair(2, "LAYER"); w.pair(70, len(used_layers) + 1)
    w.pair(0, "LAYER"); w.pair(2, "0"); w.pair(70, 0); w.pair(62, 7); w.pair(6, "CONTINUOUS")
    for name, colour in used_layers.items():
        w.pair(0, "LAYER"); w.pair(2, name); w.pair(70, 0); w.pair(62, colour); w.pair(6, "CONTINUOUS")
    w.pair(0, "ENDTAB")
    w.pair(0, "ENDSEC")
    w.pair(0, "SECTION"); w.pair(2, "ENTITIES")
    for layer, s, dx in items:
        _seg_entities(w, s, layer, dx)
    styled = resolved.get("odl") == "0.6"
    for kind, e, dx in extras:
        if kind == "text":
            h = float(e.get("height", 3.0))
            _text(w, e["at"][0] + dx, e["at"][1], h, _string(e.get("string")), LAYERS["text"][0],
                  float(e.get("rotate", 0.0)),
                  {"start": 0, "end": 2}.get(e.get("anchor"), 1) if styled else 1,
                  {"bottom": 0, "top": 3}.get(e.get("valign"), 2), e.get("mirrored", False))
        elif kind == "dim":
            _dimension(w, e, dx, styled)
        elif kind == "nick":
            x, y = e["at"]
            r = float(e.get("width", 0.4)) / 2
            w.pair(0, "CIRCLE"); w.pair(8, LAYERS["nick"][0])
            w.pair(10, x + dx); w.pair(20, y); w.pair(30, 0.0); w.pair(40, max(r, 0.05))
    w.pair(0, "ENDSEC")
    w.pair(0, "EOF")
    return w.text()


def _measurement(d: dict) -> str:
    """Measure the resolved endpoints before layout. Round only in the display unit."""
    unit = d.get("unit")
    x, y = (Decimal(str(b)) - Decimal(str(a)) for a, b in zip(d["from"], d["to"]))
    along = d.get("along")
    length = abs(x) if along == "x" else abs(y) if along == "y" else (x * x + y * y).sqrt()
    if unit in ("pt", "in"):
        length = length * (72 if unit == "pt" else 1) / Decimal("25.4")
    elif unit in ("cm", "m"):
        length /= 10 if unit == "cm" else 1000
    digits = d.get("decimals")
    if digits is None:
        number = f"{length:.1f}".rstrip("0").rstrip(".")
    else:
        number = format(length.quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP), "f")
    return f"{number} {unit}" if unit else number


def _dimension(w: _Writer, d: dict, dx: float, styled: bool) -> None:
    """A dimension as plain lines and a text: extension lines, the dimension line, the value."""
    layer = LAYERS["dimension"][0]
    p0 = (d["from"][0] + dx, d["from"][1])
    p1 = (d["to"][0] + dx, d["to"][1])
    along = d.get("along", "direct")
    if along == "x":
        p1m = (p1[0], p0[1])
    elif along == "y":
        p1m = (p0[0], p1[1])
    else:
        p1m = p1
    v = g.sub(p1m, p0)
    L = g.norm(v)
    if L <= 1e-9:
        return
    n = g.perp(g.unit(v))
    off = float(d.get("offset", 10.0))
    a, b = g.add(p0, g.mul(n, off)), g.add(p1m, g.mul(n, off))
    for s in (g.line(p0, a), g.line(p1, b), g.line(a, b)):
        _seg_entities(w, s, layer, 0.0)
    label = d.get("label")
    if styled:
        txt = _string(label) if label is not None else _measurement(d)
    else:
        value = f"{L:.1f}".rstrip("0").rstrip(".")
        txt = f"{_string(label)} {value}" if label else value
    m = g.lerp(a, b, 0.5)
    ang = math.degrees(math.atan2(v[1], v[0]))
    if ang > 90 or ang < -90:
        ang += 180
    _text(w, m[0] + n[0] * 2.5, m[1] + n[1] * 2.5, 3.0, txt, layer, ang % 360)
